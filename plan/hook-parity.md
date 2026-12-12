# Hook parity, claude-workforce's registrations on OpenCode

*Companion to `plan/opencode-workforce.md` § Stage 11 and `plan/mechanism-manifest.md`. The
source wires 18 registrations across 7 events (`workforce/references/procedures/hooks.md` §
What is wired). This file maps each one to the OpenCode surface that carries it here, and
records what is ported. A row is not `PORTED` because a similar hook exists: it is `PORTED`
when the mechanism's behaviour is in the port and a test fails without it.*

Source pin: `~/lab/claude-workforce` at `9f97ce96`. OpenCode target: v2.4.6.

| # | Source hook | Source event | What it does (source's own guard) | OpenCode surface here | State |
|---|---|---|---|---|---|
| 1 | `wf-protect-directives` | `PostToolUse` (`Edit\|Write`) | byte-level drift in user-immutable blocks | `ctx.permission.hook("evaluate")` before the write (F23 measured the metadata patch) | PORTED (`owf/plugin/directives.js`) |
| 2 | `wf-turn-ledger` | `Stop` | counts the reads a turn made, prints `GROUNDING n reads`; reports, never checks | `session.execution.succeeded` + `tool.execute.after` | PORTED (`owf/plugin/ledger.js`, F7) |
| 3 | `wf-turn-ledger` | `SubagentStop` | the same ledger on a spawned employee | child session's end event; **not measured** | OPEN (11.2) |
| 4 | `wf-widen` | `Stop` | blocks the turn once when a needed sense was never opened; prints `ISSUES`; hands the list and reply to a widening reader | `session.execution.succeeded` → gate + jury | PARTIAL: the gate and jury are ported; the `ISSUES`/ISSUES-line and the reader handed the list are OPEN (11.1, 11.2) |
| 5 | `wf-widen` | `SubagentStop` | the same widen on the agent's own work order | child end; **not measured** | OPEN (11.2) |
| 6 | `wf-chooser` | `Stop` | blocks a turn parked on a decision in prose while no chooser was used | F27 measured that a parking turn does not end, so `Stop` never fires | NOT-APPLICABLE (F27; F31: the host's question tool) |
| 7 | `wf-task-tag` | `UserPromptSubmit` | classifies the ask, injects the settling sense, opens the per-message asks checklist with carried rows, never blocks | `session.hook("prompt")` | PARTIAL: classify + instruction entry + checklist file + carried rows ported (`asks.js`); the source's full `start_checklist` (carry-only lists, `titles`, partition line, repeat/continued issues, peer lines) OPEN (11.1) |
| 8 | `wf-task-tag` | `SubagentStart` | gives a spawned agent the user-words rule, cleanup and scope rules, opens the agent's tag | child `session.created` / spawn result (F28 measured the child id) | OPEN (11.2) |
| 9 | `wf-code-origin` | `PreToolUse` (`Edit\|Write\|…`) | reports which lines are human, AI or unknown from git history | `tool.execute.before` reads input; a deny is the permission hook | OPEN (11.2) |
| 10 | `wf-bash-stdin` | `PreToolUse` (`Bash`) | warns once about a heredoc/redirect that leaves stdin on an open socket | `ctx.shell.hook("create.before")` can add env; stdin is the host's | OPEN (11.2) |
| 11 | `wf-bash-stdin@background` | `PostToolUse` (`Bash`) | names a backgrounded shell with an open stdin; starts `wf-bg-watch` | `tool.execute.after` sees the result; background id is in the result | OPEN (11.2) |
| 12 | `wf-webfetch-guard` | `PreToolUse` (`WebFetch`) | denies WebFetch where `e2e-proof-mcp` is configured, naming `web_fetch` | permission hook on the fetch tool; the equivalent is `e2e-proof-mcp`'s `web_fetch` | OPEN (11.2) |
| 13 | `wf-dispatch-guard` | `PreToolUse` (`Bash\|Edit\|Write\|…`) | refuses the two calls that hold the main session: a long foreground Bash and a project edit before any dispatch | permission hook (`evaluate`) for edits; Bash timeout is input-readable | OPEN (11.2) |
| 14 | `wf-memory` | `PostToolUse` (`Edit\|Write\|…`) | a rule saved to memory is applied in the project | `tool.execute.after` on writes under the config root | OPEN (11.2; inventory named a carrier that does not exist) |
| 15 | `wf-memory` | `SessionStart` | names every uncarried memory rule for this project | plugin load / first prompt; the config root is readable | OPEN (11.2) |
| 16 | `wf-artifact-style` | `PreToolUse` (`Artifact\|mcp__.+[Dd]ocs__batch`) | the house style before a shareable page; denies a Docs birth | no Artifact tool on this host; the equivalent is the shared-artifact skill, advisory | OPEN (11.2) |
| 17 | `wf-widen-agent` | `Stop` | a reader agent opens the flagged sense and returns what it found | `runJuror` (Stage 7) | PARTIAL: the juror runs; it judges the turn's claim, not the unopened sense (11.2) |
| 18 | `wf-heal` | `SessionStart` | settings heal, job folders, audit-due line | `setup()` + `ensureDirs` | PARTIAL: the tree and the directive reminder are ported; the job-folder and audit-due lines are OPEN (8.2, 9.9) |
| 19 | `wf-org-sync` | `PostToolUse` + `SessionStart` | keeps an existing chart in step with agents/skills on disk | `tool.execute.after` on agent/skill writes | OPEN (11.2) |
| 20 | `wf-turn-budget` | `PostToolUse` (`*`) | warns a capped agent once at 80% and again at cap−3; shows the checklist when the session writes it | `tool.execute.after`; the count comes from the child session's own transcript | OPEN (11.2; 1,373 lines, owns `handoff`) |
| 21 | `wf-turn-budget` | `PreToolUse` (`Agent\|Artifact\|AskUserQuestion`) | hands an agent/page/chooser the open issue's user words; refuses a fresh agent where a `handoff` one should be resumed | permission hook / tool input | OPEN (11.2) |

## What the mapping changes in this port

1. **Neither `entry.put` nor the tool result carries an injection mid-turn.** F33 measured
   that an entry put mid-turn does not reach the same turn's later requests, and F34 measured
   that a mutation of `event.result` does not reach the stored transcript (only `metadata`
   does). F35 later measured the equivalent: a part pushed onto `event.system` from a
   `context` hook on a later request IS seen by the model. The display and the advisory
   guards ride that carrier; the entry still serves the next prompt. Rows 7, 9, 10, 11, 14
   and 20 depend on this.
2. **A denying `PreToolUse` has no direct hook.** `tool.execute.before` can inspect and
   rewrite but not refuse; refusal is the permission hook (F15-F17 measured it for
   edit/write). Rows 9, 10, 12, 13, 16 and 21 are guards, so each needs its own measured
   permission-hook fact before it ships. Until then they are OPEN, not "ported by analogy".
3. **`Stop` is `session.execution.succeeded`.** The chooser (row 6) is not portable for the
   reason F27 measured, and that is recorded as NOT-APPLICABLE rather than dropped quietly.
4. **`SubagentStart`/`SubagentStop` are not registered hooks in this port.** The child session
   is known (F28: `result.metadata.sessionID`), but no probe has measured a child-session
   start/end event pair. Rows 3, 5, 8, 20 rest on that measurement, which is why they are
   OPEN.

## The rule this table enforces

No row may be `PORTED` on the strength of a similarly named hook. A row becomes `PORTED` when
the mechanism's behaviour is present and a test fails without it; a row whose host fact is
unmeasured is `OPEN` and names the probe it waits on.
