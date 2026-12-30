# opencode-workforce, build tracker

Started 2026-12-10. Target host: OpenCode v2.6.6 (`opencode --version`); early stages measured
v2.4.6 and F1 to F53 were re-measured on v2.6.6.

This is a native OpenCode project. It imports `claude-workforce`'s **knowledge**, doctrine,
catalogs, the sense model, and writes its own **runtime** against OpenCode's plugin API. It is
not a wrapper, and it does not modify any `.claude/` tree anywhere. Every factual claim below
cites a file and line, a command, or a documentation URL that can be re-run or re-fetched.

`claude-workforce` citations are relative to `~/lab/claude-workforce` at commit `febaa8f0`
(2026-12-24, 1.122.1), after the public history rewrite; the earlier pins and their rewritten
equivalents are recorded in `owf/provenance.md` § Source pins. `codex-workforce` citations are
relative to `~/lab/codex-workforce` at `e3f0b52`.

**Scope.** This tracker plans **v1** and **stops at Stage 10** (the org engine, deferred). The
file-level disposition of *every* surface the source ships, including everything Stage 10 holds
back, is in `plan/conversion-inventory.md`. Read it before concluding that a mechanism has been
forgotten: it is either carried, dropped with a reason, or open with an owner.

---

## Status

| | |
|---|---|
| Last updated | 2026-12-30 (0.9.1: work the user put on hold is no longer handed out) |
| Current stage | **Stage 13 open: 13.1 to 13.5, 13.8 to 13.11, 13.13 and 13.14 are done; 13.6, 13.7, 13.12 and 13.15 remain open.** 12.7 is done. Stage 11 closed 2026-12-13: 125 mechanism rows: 109 PORTED, 9 PARTIAL (each on a named host fact), 0 OPEN, 7 not-applicable. The five boxes 11.1 to 11.4 and 11.6 are ticked with their evidence; 11.8 (the jury loop) is in the tree and waits on its first live round |
| Next open item | **13.12**, the real-model split of a bundle into `items.json`; then the decisions 13.6 and 13.7. 13.15 is not asked for |
| Probe track | **F1 to F53; F1 to F47 re-measured on v2.6.6 on 2026-12-21, F48 to F53 measured on 2026-12-23 and 24** (`tests/probes/run_scripted.py`), plus F59 (P57: two installed copies, 2026-12-29), F54 to F58 on v2.6.7 (P56: a compaction, a fork, a revert and the juror's session file, 2026-12-29), P54 (32 concurrent background shells, 2026-12-25) and P55 (jury, probe and canary pin the session model, 2026-12-25). F33 and F34 are negatives (an entry and a tool result do not reach the same turn); F35 is the carrier that does (a `context`-hook system part on the next request), and the display, guards and memory notes ride it; F43 is the background-PID shape the gate reads (`state.metadata.pid`) |
| Blockers | none. 8.4 is closed as not applicable: the host's native question tool creates the form and waits (F31) |
| Release | **`0.9.1` is current (`VERSION`, `owf version`), cut 2026-12-30: a row marked `held` is not planned or ordered (`owf/plugin/asks.js`), `/wrap` and `owf release` (`owf/audit/publish.py`), `owf update --check` asks the source's remote, and the jury reads the newest 16 MB of a session (`owf/plugin/record.js`)** |
| Definition of done | **Re-run 2026-12-13.** (1) `bash install --user` wrote 173 rows; (2) `owf verify` OK on 173 rows; (3) `/api/agent` lists `code-design-advisor`, `deadcode-gardener`, `owf-juror`; (4) the skill list carries all 13 by our IDs, and `workforce` is absent because discovery of `.claude` is off by the user's own exclusion (F39); the `cwf-*` entries come from a separate Codex install; (5) `grep -rn '\.claude' owf/ install` hits only readers and historical citations; (6) `tests/test_bridge.py` in the green suite; (7) `tests/probes/p6_gate.py` re-run after the loop change; (8) P7c's seating record from the 15:22 handoff (the four probes green); (9) P7's nested run writes no ledger (F11) |
| Conversion ledger | `plan/conversion-inventory.md`: 254 manifest rows, classified at file level. `tools/audit_surfaces.py` counts files, so it reported 0 promised-but-absent while a carried file had lost most of its mechanism; Stage 11 adds the mechanism rows |
| Repo | git, branch `main` |
| Resume trigger | `AGENTS.md` at the repo root names both plan files and the rules that must survive a lost context |
| State record | The newest handoff under `.opencode/workforce/jobs/` owns the session handoff; where it and Status disagree, the handoff is right. `RESUME.md` was deleted 2026-12-12 as a superseded artifact |
| Installed payload | The tree ships 15 skills, 10 subagents, 18 commands and 197 install rows. Installed at `~/.config/opencode/` on 2026-12-24: 198 rows, `owf verify` OK, and `/api/agent` lists the six new agents |
| Suite | `bash tests/run.sh` -> 53 files (Python + shell); `node --test tests/*.test.mjs` -> 483 JS rules; `bash tests/e2e/run.sh` -> the live tier is the proof (15 passed, 0 failed on 2026-12-25, `tests/e2e/last-run.log`), `--fast` -> 121 smoke checks that exit 4 and are never proof; `python3 tools/audit_rules.py` -> 130 mechanism rows, 119 ported / 6 partial / 0 open / 5 not-applicable |
| E2E suite | `tests/e2e/` follows e2e-proof-mcp's methodology; `e2e-features.json` maps every working feature to its tests; the live tier (15 probes) is the only proof, the fast tier is a smoke check that exits 4; a skip is never a pass. Last live proof: 2026-12-25, 15 passed, 0 failed, `tests/e2e/last-run.log` |
| Model policy | **one model, inherited**, no agent, skill, command, or audit question names a model or an effort level (Q3 resolved 2026-12-11) |
| Continuation | the 2026-12-11 unattended loop is complete; it closed every stage and left `owf update` as 9.9 |

## State record

`VERSION` owns the release number and the newest handoff under `.opencode/workforce/jobs/`
owns the session state; this tracker owns the work plan. Where the handoff and Status disagree
about what is done, the handoff is right and Status is corrected. `RESUME.md` was a duplicate
state record and was deleted on 2026-12-12; nothing recreates it.

## What this project is, and what it refuses to be

| Decision | Consequence |
|---|---|
| Native, not a wrapper | No Claude-shaped payload is synthesized at runtime. No transcript conversion, no `.claude` path patching. |
| `claude-workforce` is a library, not a dependency | Its files are read at build time for content and provenance; nothing imports or executes it at runtime. |
| `.claude/` is read-only, everywhere | The installer writes `~/.config/opencode/`. The audit writes `.opencode/`. Neither touches a `.claude/` tree or `CLAUDE.md`. |
| One install, all projects | The personal scope covers every project; project scope exists for trees that must travel with a clone. |
| Enforcement is measured | A gate ships only after a probe records the host behavior it depends on, in `owf/platform.md`. |
| **One model, inherited** | No agent, skill, command, or audit question names a model or an effort level. Everything runs on the model the session already chose, the only one loaded when the host is a local model. |

Why not a wrapper: `codex-workforce` is the receipt. It carries 15,706 lines of new Python and
9,561 lines of tests, and its own handoff still says *"The overall conversion remains
incomplete"* (`codex-workforce/RESUME.md:4`). Its adapter patches upstream path constants at
import (`codex-workforce/cwf/lib/cwf_codex.py:672`) and rewrites host rollouts into Claude-shaped
JSONL (`.../cwf_codex.py:220`) so 52,230 lines of `claude-workforce/workforce/bin` can run
unchanged. That is the cost of translating a host you are not on.

---

## Living beside Claude Code in one project

The question this answers: how do two harnesses share a repo without breaking each other?

They already do, because they were designed to different names. The discovery tables are
published (`/docs/skills`, `/docs/agents`, `/docs/rules`), and only one row overlaps:

| Surface | Claude Code uses | OpenCode uses | Overlap |
|---|---|---|---|
| Instructions | `CLAUDE.md` | `AGENTS.md`, else `CLAUDE.md` in that directory | **shared name, one winner** |
| Skills | `.claude/skills` | `.opencode/skills`, **plus** `.claude/skills` and `.agents/skills` (compat) | **OpenCode reads Claude's tree** |
| Agents | `.claude/agents` | `.opencode/agents` | none |
| Commands | `.claude/commands` | `.opencode/commands` | none |
| Policy | `.claude/settings.json` | `opencode.json`, `.opencode/opencode.json` | none |
| Hooks | `settings.json` hook entries | plugin files | none |
| MCP | `.mcp.json` | `mcp` in `opencode.json` | none; duplicate servers if both declare |

So the discipline is naming, not coordination:

- **N1. `.opencode/` is the only place the bridge writes.** Claude Code does not read it, so
  writing there cannot affect Claude, whatever it contains. This is the structural guarantee
  behind I1, not a promise.
- **N2. Never create `AGENTS.md` in a project that has `CLAUDE.md`.** OpenCode falls back to
  `CLAUDE.md` on its own (`/docs/rules`), so a Claude project needs no file at all for OpenCode to
  read its instructions. Creating `AGENTS.md` would shadow `CLAUDE.md` and split the truth.
- **N3. If the project already has an `AGENTS.md`** (Codex writes one), do not edit or delete it.
  Put `"instructions": ["CLAUDE.md"]` in `.opencode/opencode.json` so both load, and report it.
  The entry lives in an OpenCode-only file; Claude's side is untouched.
- **N4. Skills are read-through for other people's skills, owned for ours.** `~/.config/opencode/skills`
  wins by ID and serves every project; a project's `.claude/skills` is Claude-owned and is allowed
  to change under us. The one consequence to state in the report: if a Claude-side audit rewrites
  or deletes a skill, OpenCode's behaviour changes with it, and that is a fact about the project,
  not a bug in the bridge.
- **N5. Escape hatch, measured before use:** `OPENCODE_DISABLE_CLAUDE_CODE=1` stops OpenCode reading
  `.claude` skills at all; `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` stops the `CLAUDE.md` fallback.
  Neither is set by default. Both are recorded in `owf/platform.md` as documented, and Stage 4's P9
  measures the fallback they turn off.
- **N6. The installer refuses the two-engine overlap (user direction, 2026-12-12).** When a Claude
  workforce sits under the Claude config directory and nothing excludes it, `install` stops before
  the first write, exits 3, and prints `opencode service set env OPENCODE_DISABLE_CLAUDE_CODE 1`.
  The exclusion is read from the installing shell's environment, from `service.json` (F39), and
  best effort from a running server's own environ. A dry run reports the same halt and still writes
  nothing. F2 is the reason the warning is not enough: the config copy wins by ID, so the port looks
  installed while the Claude copy is what the model reads.

What this buys: an audited project keeps a working Claude install, and OpenCode gets agents,
commands, permissions, and skills without a single byte under `.claude/` or `CLAUDE.md` changing.
What it does not buy: one shared roster. Two hosts, two agent lists, kept in step by the bridge's
ownership record rather than by a shared file.

---

## Definition of done for v1

All of these run on a clean machine and can be re-run by anyone:

1. `bash install --user` writes the payload under `~/.config/opencode/` and prints what it wrote.
2. `owf verify` reports every `manifest.txt` row present, and repairs a missing executable bit.
3. `opencode api get /api/agent` lists both shipped subagents with their permissions.
4. The built-in skill list shows the 13 evaluators plus `workforce`; no `cwf-` duplicates.
5. `grep -rn '\.claude' owf/ install` returns only the read-only readers (the bridge, the audit
   survey, `wf-memory`) and the files that cite a Claude path historically (provenance, platform,
   the skills that name one in a sentence).
6. Bridge fixture: `git diff --exit-code -- .claude CLAUDE.md` is clean after a bridge run.
7. Gate fixture: a reply claiming a result that ran nothing gets exactly one synthetic feedback
   and one continuation, then stops.
8. Jury fixture: a `judgment` ask with no outside voice seats the hearing juror, and the verdict
   with its reason lands in the ledger.
9. `OWF_NESTED=1 opencode run ...` writes nothing to the ledger (no recursion).

---

## Hard invariants

- **I1. Never write under `.claude/`.** Any scope, any mode, including `--force`.
- **I2. Never delete or edit `CLAUDE.md` or `AGENTS.md`.** Report precedence conflicts instead
  (OpenCode gives a directory's `AGENTS.md` priority over its `CLAUDE.md`).
- **I3. No shipped runtime file mentions `.claude`.** Stage 2.7 enforces it by grep; the bridge
  reader and the provenance docs are the only allowlisted exceptions.
- **I4. Every generated file is owned.** A record holds the source path and hash; a re-run
  rewrites a file only while its bytes still match the record. A hand edit is a conflict to
  report, never a file to overwrite.
- **I5. A gate blocks at most once per turn,** and never on the continuation it caused.
- **I6. Nested juror runs are inert.** A session whose agent is `owf-juror` writes no ledger and raises no gate (F11). `OWF_NESTED=1` also silences the plugin on a private server, but the env does not reach a shared server's process, so it is not the guard.
- **I7. No enforcement claim without a measured fact.** Each gate names the `platform.md` fact it
  rests on. A fact that cannot be measured is written as DOCUMENTED and may not gate.
- **I8. Verification outranks turn latency** (user, 2026-12-12). A seated jury or gate may extend
  the turn. The work-list loop yields to a seated jury and runs only after its verdict, and a
  correction already fired preempts it. The measured cost is the jury's own: 49 records, median
  110 s, cap 300 s, and redoing the turn costs more. The jury is never backgrounded to keep the
  loop fast.

---

## Resume

A fresh session does these, in order:

1. Read **Status** and the newest handoff under `.opencode/workforce/jobs/`. Where they
   disagree, the handoff wins; fix Status.
2. Re-check the evidence on the most recently ticked items; untick any whose evidence no longer
   holds.
3. Put the current stage's open items on this session's Work list. Work them in order, stopping
   at any human gate before it. One row per item, never one row for the stage
   (`owf/references/work-list.md`).
4. When the stage's last item is done, tick it with evidence, rewrite **Status**, then tell the
   user to start a fresh session and resume from this file.

**Resume state, 2026-12-25:** 12.7 is ticked with a full live e2e run (`15 passed, 0 failed`,
`tests/e2e/last-run.log`) on the selected session model; the local Krull endpoint the plan names
was not running. Stage 13 still has four open items: 13.12 needs a real-model probe writing
`items.json`, 13.6 is three PARTIAL sandbox decisions for the user, 13.7 (`wf-cpu-share`) needs a
per-shell design, and 13.15 (an OpenCode browser place) was not asked for. The rest of the port
review work is closed: `bash tests/run.sh` passed 50 files twice in a row, `owf checksums` is OK
(84 rows, 81 checked, 0 stale at `febaa8f0`), and `owf verify` is OK on 198 rows.

---

## Human gates

| Gate | Where | What must be decided |
|---|---|---|
| **G1** | after Stage 4 | How a turn ends. The probes decide whether an idle-time synthetic message continues the turn. If it does not, the gate either carries to the next turn or does not exist; the user picks. |
| **G2** | before Stage 5 items 5.4+ | Whether the classifier's measured false-positive budgets and the blind-sample default carry over unchanged (`senses.md:273`). |
| **G3** | before Stage 7 | Whether the jury ships on by default, and its sample rate. **Decided 2026-12-11: on by default, matching `claude-workforce`** (see § Delegated decisions). |
| **G4** | before Stage 9 | Public README identity, name, and which images ship. |
| **G5** | before any work on Stage 10 | Whether the org engine (design, hire, roster) is wanted at all. |

### Delegated decisions, 2026-12-11

The user asked for the conversion to continue *"without my intervention"* for six hours. That
delegation is recorded here with the choice taken, so a later reader can see what was decided
unattended and on whose authority.

| Gate | Decision | Basis |
|---|---|---|
| **G1** | Decide by measurement: if P4 shows a synthetic message continues the turn, the gate uses it; if not, the flag carries to the next prompt and says so. No third path. **P4 passed 2026-12-11 (F9): the gate uses `session.execution.succeeded` plus one synthetic.** | The plan already frames this as a measured choice; choosing the fallback now would ship a weaker product for a guess. |
| **G2** | Carry the upstream classifier budgets unchanged, with the blind-sample default, and record them as inherited rather than re-measured. | They were measured on Claude traffic; re-measuring on OpenCode traffic is a Stage 5.3 parity job, not a gate. |
| **G3** | **Reopened and answered 2026-12-11 by the user: mimic `claude-workforce`.** The jury ships on by default; the blind sample stays 1 in 20 (1 in 5 after a write); any verified `no` sends one continuation, as `wf-widen-agent` does. | The user asked how the source behaves and chose to match it, after the cost was measured (7.8). The earlier delegated answer (off) was based on unmeasured cost. |
| **G4** | Keep the name `opencode-workforce`, the current identity, and ship the 16 upstream images in the README with host claims rewritten. | The user owns both projects and asked for a clone; identity questions are answered by that. |
| **G5** | **Reopened and answered YES, 2026-12-11.** The user, on reading that employees and an org file were deferred: *"I expect to see a true port upon completion."* Stage 10 is in scope and is now the next stage rather than the last. | The earlier answer (defer) treated the engine as a converter. It is also the creator, and the project is named after it. The bridge replaces the destructive half, not the design half. |
| **P (priority)** | **Senses first, then the gate, 2026-12-11.** The user: *"the senses code is probably the first thing you should implement, along with the hooks that operate it"*, and then *"if you think that you'd get immediate benefit by getting the gate done sooner, please rearrange the todo items order at your will."* The ledger and classifier are online; P4/P5 and Stage 6 now run before 5.1, 5.6, 5.7 and P3. | The gate is the layer that changes a turn while it is still running. The reference import and the issues file can wait; an unused ledger is an observation, not a sense. |

---

## The sense runtime, in one page

This is the part that must survive the port intact. `claude-workforce` defines six senses and
uses four as evidence channels (`senses.md:13-21`), two as warnings, and one jury of seven
(`senses.md:137`, with `asks` as the seventh), plus four incident jurors when the ask is a
diagnosis or a fix. A turn is tagged before any answer exists
(`senses.md:78`), counted at the end, and only then judged. The gate is deliberately cheap;
the jury is the expensive layer (`senses.md:193-200`).

Native mapping:

| Claude mechanism | OpenCode mechanism | Note |
|---|---|---|
| `UserPromptSubmit` → `wf-task-tag` (`workforce/bin/wf-task-tag:52`) | `ctx.session.hook("prompt", …)` | Mutable draft before admission; may append context to `prompt.text`. |
| Transcript scan at `Stop` → `wf-turn-ledger` | `ctx.tool.hook("execute.after", …)` accumulated per turn | The plugin sees each call, its status and its result. No transcript is parsed. |
| `PreToolUse` deny | `ctx.permission.hook("evaluate", …)` | Runs after configured rules, may set `effect: "deny"` with a message. A configured deny is final and skips the hook. |
| `Stop` `decision: "block"` (`workforce/bin/wf-widen:1322`) | `ctx.session.synthetic` on `session.execution.succeeded` | **Measured (F9)**: a synthetic message starts a turn. `session.idle` never arrived on v2.4.6. |
| `type: "agent"` Stop hook (`workforce/bin/wf-settings-apply:329`) | `opencode run --agent owf-juror --archived --format json` with `OWF_NESTED=1` | Same pattern `cwf_juror.py` uses with `codex exec`, and `--agent` exists (`opencode run --help`). |
| `AskUserQuestion` (`workforce/bin/wf-chooser:32`) | `ctx.session.form.create` | A form the user answers; the plugin can also cancel it. |
| `SessionStart` heal (`wf-heal`) | `session.created` event | Plus `ctx.storage` for the once-per-session marker. |
| Post-compaction reminder (skill frontmatter `hooks: PostCompact`) | `ctx.session.hook("compaction")` or `instructions.entry.put` | Keyed entries render as `<context>` at the next step boundary. |

Sense to signal, kept honest:

| Sense | Counts as opened when the turn |
|---|---|
| sight | read a file that the reply's claim is about (`read`, or a `grep` whose hit was then read) |
| hearing | fetched a page, searched the web, spawned a reader, or read a record written to record a decision (a changelog, decision note, `git log`), `senses.md:34-44` |
| touch | ran something and got a result: a `shell` call that completed, a test, a build |
| taste | enumerated a set: `glob`, a recursive listing, a diff, a counted grep |
| smell | never counted; it selects which sense applies. In practice the claim trips do this work (`senses.md:289-327`). |
| intuition | never counted; seated as a juror that reads what the turn assumed |

The counting rules are not invented here: `wf-turn-ledger` holds them, including the exclusions
that stop it counting a `read` as hearing (`workforce/bin/wf-turn-ledger:91`). Stage 5 ports the
rules, not the transcript.

---

## Stage 1, Skeleton, provenance, state

**Goal:** a repo that can hold the work and prove what it imported.

- [x] 1.1 `~/lab/opencode-workforce/` becomes a git repo with `README.md`, `LICENSE` (MIT),
      `.gitignore`, and `plan/` already present (`plan/opencode-workforce.md`).
      *Evidence: `git branch --show-current` → `main`; `git ls-files` lists README.md, LICENSE,
      .gitignore, plan/*, AGENTS.md, bin/owf, manifest.txt, owf/*, tests/*.
      `.gitignore` anchors `/.claude/` and re-attaches `tests/fixtures/**` (test_repo_shape).*
- [x] 1.2 `manifest.txt` with the flag vocabulary the upstream uses (`manifest.txt:12-45`):
      `keep`, `exec`, `agent`, `command`, `skill`, `retired`. Header states that both installers
      branch on every flag.
      *Evidence: header present; `bin/owf verify` parses it. **Amended:** seven flags, not six -
      `hook` was added back because OpenCode loads plugins unprompted, the exact distinction
      upstream keeps between `hook` and `exec` (`manifest.txt:54-58`). Reason in the header;
      `tests/test_repo_shape.py::test_every_flag_in_owf_is_documented` fails if the flag tuple
      and the header disagree. Zero rows, because nothing ships yet.*
- [x] 1.3 `VERSION` at `0.1.0`; `RESUME.md` with the current-state, evidence, and next-slice
      sections the upstream handoff uses (`codex-workforce/RESUME.md`).
      *Evidence: `bin/owf version` → `owf 0.1.0`; RESUME.md had § Current state, § Evidence and
      limits, § Remaining work and next session, plus the decisions taken and their reasons.
      **Amended 2026-12-12:** RESUME.md was deleted as a duplicate state record; the newest
      handoff under `.opencode/workforce/jobs/` owns it now.*
- [x] 1.4 `owf/platform.md` created with the header the upstream keeps (`platform.md:7-12`):
      `MEASURED-ON`, `MEASURED-AT`, `PYTHON-FLOOR`; empty fact list until Stage 4 fills it.
      *Evidence: `bin/owf doctor` → `facts  no measured facts yet (Stage 4)`; header reads
      `MEASURED-ON: (none yet)`, `MEASURED-AT: -`, `PYTHON-FLOOR: 3.6`. A DOCUMENTED ledger
      below the empty fact table records the docs and is barred from gating (I7).*
- [x] 1.5 `owf/provenance.md`, one row per imported file: source path, source commit, sha256,
      and the defect it exists to prevent. A row with no stated defect does not ship.
      *Evidence: schema plus source pins (`9f97ce96`, 1.110.0) present; table empty because no
      file has been carried. Stage 2 opens it.*
- [x] 1.6 `tests/` with a runner and one passing placeholder, so the suite is never "not yet a
      test".
      *Evidence: `bash tests/run.sh` → `OK: 2 passed`. 22 assertions, not a placeholder: repo
      shape (semver, flag agreement, manifest resolution, I3 grep, anchored ignore rules, plan
      presence) and CLI behavior (`bridge` exits 2). The runner fails when it finds no tests.*
- [x] 1.7 `bin/owf` dispatcher (`doctor`, `verify`, `bridge`, `version`) with the subcommand
      list printed on no args.
      *Evidence: `bin/owf` with no args prints all four; `verify` → `0 manifest rows … OK`,
      exit 0; `doctor` prints host, python, six skill roots, agent/command roots and duplicate
      IDs; `bridge` exits 2 with the Stage 3 reason.*

## Stage 2, The payload (the rollout)

**Goal:** every project on the machine gets the evaluators, the agents, and the commands under
OpenCode. This is the deliverable the user asked for first, and it needs no probe.

- [x] 2.1 `owf/skills/` receives the 13 shipped skills from
      `claude-workforce/workforce/skills/`: `blueprint`, `build-as-you-go`, `code-evaluator`,
      `handoff`, `notebooklm-prep`, `reconcile-memory`, `records-code-map`,
      `security-evaluator`, `shared-artifact`, `text-eval`, `timezone`, `ui-design`,
      `working-files` (`manifest.txt` sibling rows).
      *Evidence: `ls owf/skills | wc -l` → 13; 41 manifest `skill` rows; carried by
      `tools/port_skill.py`, which is idempotent.*
- [x] 2.2 Each `SKILL.md` is edited for OpenCode: `allowed-tools` dropped (OpenCode does not
      read it), `Task`/`Read`/`Grep`/`Glob`/`Bash` prose mapped to `subagent`/`read`/`grep`/
      `glob`/`shell`, and each `/skill-name` invocation replaced with `@skill-name` or the
      skill tool. Recorded per file in `owf/provenance.md`.
      *Evidence: `python3 tools/port_skill.py` reports 0 leftover host paths; the porter's
      six semantic exceptions were fixed by hand (blueprint ×3, handoff's account scan,
      reconcile-memory ×2, timezone rewritten entirely). `owf/provenance.md` carries 46
      imported rows with source hashes plus 1 authored row. Remaining `.claude`/`CLAUDE`
      strings are historical citations, one per file, allowlisted in
      `tests/test_payload.py::test_no_claude_path_in_a_skill` (it forbids `.claude/`, not the
      word).*
      **Amended 2026-12-12:** a live session read a handoff in full and put one row on the
      work list, `continue from the last handoff`, against the rule the handoff skill
      already stated. `owf/references/work-list.md` now says one row per entry and never
      one for the block; `handoff` step 5, `blueprint` Resume 3 and its "How to run" line
      state the ban where the intake happens, and `AGENTS.md` carries it as a rule that
      must survive a lost context. `tests/test_worklist_skills.py` pins all four.
- [x] 2.3 `owf/agents/` receives `code-design-advisor` and `deadcode-gardener` from
      `workforce/skills/code-evaluator/agents/*/AGENT.md`, rewritten: `tools: Read, Bash` becomes
      `permissions` allowing `read` and `shell` and denying `edit`; `disallowedTools: Agent`
      becomes a deny on `subagent`. **No `model` and no `effort` field:** everything runs on the
      model the session already chose (Q3, resolved).
      *Evidence: `tools/port_agents.py`; deny-all then allow `read`/`grep`/`glob`/`shell`.
      One model for every task, no lane table, no translated provider ID, nothing to drift.*
- [x] 2.4 `owf/agents/owf-juror.md`, a read-only subagent (`read`, `grep`, `glob`, `shell`
      limited to read commands; no `edit`, no `subagent`) used in Stage 7.
      *Evidence: present; `opencode api get /api/agent` lists it as `mode: subagent`. The
      prompt is ported from `workforce/bin/wf-settings-apply:329`, not copied from a file.*
- [x] 2.5 `owf/commands/` gets `owf.md` (the dispatcher and task-skill router), `text-eval.md`,
      `code-eval.md`, `ui-design.md`, `blueprint.md`.
      *Evidence: five files, each with a `description`; `owf.md` runs `owf doctor` and routes
      by skill rather than pretending the org engine exists.*
- [x] 2.6 `install` and `install.ps1` with two scopes: `user` writes
      `~/.config/opencode/{skills,agents,commands}`; `project` writes
      `./.opencode/{skills,agents,commands}`. `--dry-run` prints the plan.
      *Evidence: `install` ships with `--user`, `--project`, `--dry-run`, `--prefix`,
      `--quiet`; every destination is checked against the root and refused if it lands under
      `.claude/`. **Amended:** `install.ps1` is deliberately not shipped. The source's
      PowerShell port is recorded in its own CLAUDE.md as never having run on a Windows host,
      and shipping a second unmeasured implementation is the dormant-mechanism defect this
      project refuses. It appears when there is a Windows host to run it on.*
- [x] 2.7 `bin/owf verify` walks `manifest.txt`, reports missing rows, and repairs a lost
      executable bit; `bin/owf doctor` reports the OpenCode version, the skill and agent
      discovery roots, and duplicate skill IDs.
      *Evidence: `bin/owf verify` → `52 manifest rows … OK`; `doctor` → host v2.4.6, six skill
      roots, duplicate IDs (it found `playwright-mcp-migrate` and `use-railway` on the first
      run), agent and command roots.*
- [x] 2.8 `tests/test_manifest.py`, every runtime file is in `manifest.txt`; no shipped path
      contains `.claude`.
      *Evidence: shipped as `tests/test_payload.py`, 12 assertions: no undeclared file, no
      dangling row, 13 skills, no dropped frontmatter field, no `.claude/` path in a skill,
      three read-only subagents, no guessed model, five commands, dry-run writes nothing.*
- [x] 2.9 Payload proof: on this machine, OpenCode's agent list shows both subagents and the
      skill list shows the 13, with no duplicate IDs.
      *Evidence: `opencode api get /api/agent` → `code-design-advisor`, `deadcode-gardener`,
      `owf-juror`, all `mode: subagent`. The session reported `handoff`, `reconcile-memory`
      and `timezone` replaced by ID, which is the bare-ID choice (Q1) working live. Installed
      at `~/.config/opencode/`; `opencode service` untouched. Recorded as F1/F2 in
      `owf/platform.md`.*
- [x] 2.10 `decompile`, added at source in claude-workforce 1.113.0 (2670d1d8) and handed over by
      the peer session cw-dev on 2026-12-21, is carried as the fourteenth skill with its
      `/decompile` command. Its ledger is
      `${XDG_DATA_HOME:-$HOME/.local/share}/opencode-workforce/decompile/ledger.md`, its own
      and not the Claude install's (user's decision, 2026-12-21: some people do not use Claude Code).
      *Evidence: `python3 tools/port_skill.py --skill decompile` → 0 leftover host references
      (the importer gained a one-skill mode and the ledger substitution); 8 `skill` rows and 1
      `command` row in `manifest.txt`; 8 provenance rows pinned to `2670d1d8`;
      `tests/test_decompile_id.py` runs the 11 source fixtures (regenerated byte-identical by
      `tests/fixtures/decompile-id/make.py`) and passes; `bash tests/run.sh` → 46 passed;
      `bash install --user` → 9 written, `owf verify` → 185 rows OK; `opencode api get
      /api/skill` lists `decompile` at `~/.config/opencode/skills/decompile/SKILL.md` and
      `/api/command` lists `decompile`; on the two real samples
      (`~/DOS/mach/MPS/PRINCE/MACH_V11.EXE`, `INSTALL.EXE`) `wf-decompile-id` names PKLITE and
      LZEXE 0.91, exit 0 each.*

## Stage 3, The bridge: adopt a Claude project without touching it

**Goal:** an audit that leaves Claude fully usable in a project and gives OpenCode the connectors
it needs. This is the requirement that has no upstream equivalent: the upstream audit converts
and deletes (`README.md:92`, "relocates every instruction in your `CLAUDE.md` ... then deletes
the file"). The bridge only reads.

Skills need no connector: OpenCode already discovers a project's `.claude/skills` (docs,
`/docs/skills`). What a project actually needs is agents, commands, policy, and an honest report
of what a hook loses. Every write lands under `.opencode/` (N1); the instruction rule is N2/N3.

- [x] 3.1 `owf/bridge/census.py`, read-only enumeration of a project: `.claude/agents/*.md`,
      `.claude/commands/*.md`, `.claude/skills/*`, `.claude/settings.json` hooks and permissions,
      `CLAUDE.md`/`AGENTS.md` presence.
      *Evidence: `owf/bridge/census.py`; the fixture census returns 1 agent, 1 command, 1 skill,
      2 hook events. It opens files read-only and has no write path.*
- [x] 3.2 Agent conversion, `.claude/agents/<id>.md` to `.opencode/agents/<id>.md`:
      frontmatter to `description`, `mode: subagent`, `permissions`.
      *Evidence: `owf/bridge/convert.py::render_agent`; test asserts `mode: subagent`, allows
      `read`/`shell`, denies `subagent`, and no `model:` survives.*
      **Amended:** shipped as `convert.py`, not `agents.py`, because agents, commands, and policy
      share one ownership-and-write path and splitting them would triplicate it (`bin/owf bridge`
      is the only entry point). **A model is dropped, not mapped**, one model is inherited (Q3).
- [x] 3.3 Command conversion, `.claude/commands/<id>.md` to `.opencode/commands/<id>.md`,
      preserving `$ARGUMENTS`, `$1..$n`, and frontmatter `description`/`agent`.
      *Evidence: `convert.py::render_command`; test asserts `$ARGUMENTS` survives and
      `allowed-tools` does not. A nested command is flattened and reported, never silently.
- [x] 3.4 Policy, `.opencode/opencode.json` with `permissions` derived from the project's
      `.claude/settings.json` allow/deny lists. Never the root `opencode.json`, never
      `.claude/settings.json`. When an `AGENTS.md` already exists, add
      `"instructions": ["CLAUDE.md"]` (N3).
      *Evidence: `convert.py::build_policy`; test maps `Bash(npm test:*)`→`shell/npm test`,
      `Read(src/**)`→`read`, `WebFetch(domain:…)`→`webfetch`, denies `Bash(rm -rf:*)`, and reports
      `Unknown(x)`. **No plugin entry is added:** no plugin ships until Stage 5, and a config key
      naming a file that does not exist is the dormant-mechanism defect.
- [x] 3.5 `owf/bridge/report.py`, which Claude hooks have an OpenCode equivalent, which are lost
      (`type: "agent"` Stop hooks are the known loss; `workforce/bin/wf-settings-apply:329`),
      whether `AGENTS.md` shadows `CLAUDE.md` in this tree and what N3 did about it, and every
      `.claude/skills` entry OpenCode will inherit read-through (N4).
      *Evidence: `owf/bridge/report.py`; written to `.opencode/workforce/bridge-report.md` on
      execute, printed on review. Test asserts the read-through skill, both hook events, and the
      "no equivalent" line for `Stop`.
- [x] 3.6 `.opencode/workforce/bridge.json`, the ownership record (I4): generated path and its
      hash.
      *Evidence: written on execute; test reads it back. Source path and source hash are carried by
      `owf/provenance.md` for the payload; for a project's own files the generated hash is what
      makes a re-run safe.*
- [x] 3.7 `bin/owf bridge --review` prints the plan; `--execute` writes; both refuse to leave
      `.opencode/` and the record.
      *Evidence: review is the default and creates nothing (`test_review_writes_nothing`);
      `inside_open_code()` refuses any destination outside `.opencode/`.
- [x] 3.8 Fixture `tests/fixtures/claude-project/` with an agent, a command, a skill, a
      `settings.json`, and a `CLAUDE.md`. Test: bridge, then the tree is unchanged (I1, I2).
      *Evidence: `tests/test_bridge.py::test_execute_leaves_the_claude_tree_untouched` compares
      sha256 for every file under `.claude/` and for `CLAUDE.md` before and after. That is
      stronger than `git diff`, which cannot see an untracked change in a fixture.*
- [x] 3.9 Fixture re-run test: a hand-edited generated file is reported as a conflict, not
      overwritten (I4).
      *Evidence: `test_hand_edit_is_a_conflict_not_an_overwrite` appends a line, re-runs, asserts
      exit 1, asserts the file is byte-identical afterwards. `test_second_run_is_idempotent`
      asserts a clean re-run changes nothing.*
- [x] 3.10 Coexistence test: `CLAUDE.md`, `AGENTS.md` with a different marker, `.claude/skills/`,
      `.claude/settings.json`. Tests: the bridge writes only under `.opencode/`; nothing outside it
      changes; the report names the shadowing and the read-through skills.
      *Evidence: `test_agents_md_does_not_shadow_claude_md` (both instruction files load, no
      `.opencode/AGENTS.md` is created, `AGENTS.md` is untouched) plus the hash comparison in 3.8.
      **Amended:** a second fixture tree was not created; the test writes `AGENTS.md` into a copy of
      the one fixture, which covers the same two-host shape with less duplication. The N5 env vars
      are unset on this machine and are not set by anything here.

## Stage 4, Measure the platform

**Goal:** replace every assumption with a fact in `owf/platform.md`.

Each probe is a script under `tests/probes/`, a recorded fact with conditions, and the decision it
gates.

- [x] 4.1 **P1 prompt**, does appending to `event.prompt.text` reach the model as context, and
      does the hook fire for a command-submitted prompt? Gates 5.2.
      *Evidence: `python3 tests/probes/p1_prompt.py` → three cases pass on v2.4.6 (2026-12-11).
      The append is in the outgoing `context` hook's user message and in the persisted user
      message; a control turn without the append has neither. `/api/session/{id}/command` runs
      the prompt hook with the expanded command body (not `/name`), and the append survives
      expansion. Recorded as F5/F6 in `owf/platform.md`; evidence
      `tests/probes/evidence/p1_prompt.json`. The model declined to restate an appended line in
      one manual variant, so delivery is measured at the model call, not from obedience.*
- [x] 4.2 **P2 tool**, what `tool.hook("execute.after")` carries: tool id, input, status,
      result, error. Does a `shell` result expose the exit code? Gates 5.5.
      *Evidence: `python3 tests/probes/p2_tool.py` → four cases pass on v2.4.6 (2026-12-11):
      shell-ok, read-ok, shell-fail and read-fail. Every call fired one `execute.before` and one
      `execute.after`. The event carries `sessionID`, `messageID`, `id`, `agent`, `codemode`,
      `tool` and `input`; `after` adds `status` and `result` (`content`, `metadata`, `output`);
      an invocation error adds `error.message`. **A nonzero shell exit is still `completed`**:
      `sh -c 'exit 7'` reports `result.metadata.exit = 7` and `result.output.exitCode = 7`, so
      the ledger must read the exit code, never `status`. A failed read is `status: "error"`.
      Recorded as F7 in `owf/platform.md`; evidence `tests/probes/evidence/p2_tool.json`.*
- [x] 4.3 **P3 permission**, can `permission.hook("evaluate")` deny one call with a message the
      model sees? Does a configured deny skip the hook? Gates 8.1.
      *Evidence: `python3 tests/probes/p3_permission.py` -> 7 checks, all measured on v2.4.6. The
      hook runs for an `allow` decision (`action: read, resources: ["notes.md"], effect: allow`); a
      hook-set `deny` with a message refuses the call, the reply carries `P3-DENIED`, and the
      fixture token never surfaces (F15). A configured agent rule denying `blocked.md` is final and
      the hook is not invoked for it; the file stays unread (F16). The rule's resource must match
      the path the tool passes: `blocked.md` matched, `**/blocked.md` did not. And the same probe
      measured that `**/*.py` covers `src/app.py` but not root-level `app.py` (F17), which exposed
      a real defect in `owf hire`: every Scope IN of `**/*.py` denied the root file it named.
      `permissions()` now also allows the bare form, with `tests/test_audit_hire.py` at 22 checks.
      Evidence `tests/probes/evidence/p3_permission.json`. `bash tests/run.sh` -> 19 files, 257
      Python checks; `bin/owf verify` -> 77 rows.*
- [x] 4.4 **P4 idle**, does `session.idle` fire once per turn, and does a `session.synthetic`
      sent on idle start a turn? Does the synthetic re-run the prompt hook (docs say no)? Gates
      Stage 6 entirely.
      *Evidence: `python3 tests/probes/p4_idle.py` → idles=2, synthetics=1, prompt_hooks=1,
      second_marker=1 on v2.4.6 (2026-12-11). **The documented `session.idle` did not arrive**;
      the turn-end event is `session.execution.succeeded`. `ctx.session.synthetic` starts a turn,
      the synthetic does not run the prompt hook, and no storm followed. Recorded as F9;
      evidence `tests/probes/evidence/p4_idle.json`. Stage 6's trigger is corrected to
      `session.execution.succeeded`.*
- [x] 4.5 **P5 context**, does `ctx.session.context` expose the turn's assistant text and tool
      calls well enough to confirm the reply and count channels? Gates 6.1.
      *Evidence: `python3 tests/probes/p5_context.py` → 4 messages at the turn end, tool parts
      `read` and `shell`, both `completed` with their input, and the final reply text present.
      Recorded as F10; evidence `tests/probes/evidence/p5_context.json`.*
- [x] 4.6 **P6 form**, does `session.form.create` surface in the TUI, and can the plugin settle
      it? Gates 8.4.
      *Evidence: `python3 tests/probes/p6_form.py` -> 7 checks. A plugin creates a form at a turn
      end and inside the prompt hook; `form.list` returns it for the session; `form.get` shows
      `{status: "pending"}` with its fields; `form.reply` settles it to `{status: "answered",
      answer: {...}}`; a second form is `{status: "cancelled", message}`; and the server announces
      `form.created`, `form.replied` and `form.cancelled` to `ctx.event.subscribe`, which is the
      path a TUI renders from (F18). Creating a form during prompt admission did not block the
      turn. **TUI rendering is DOCUMENTED, not observed**: no screenshot or terminal capture was
      taken, so 8.4 rests on the session and the event, never on a claim about pixels. Evidence
      `tests/probes/evidence/p6_form.json`. `bash tests/run.sh` -> 19 files, 257 Python checks.*
- [x] 4.7 **P7 nested**, does `opencode run --agent owf-juror --archived --format json` work
      read-only, and does `OWF_NESTED=1` keep the plugin inert? Gates 7.2.
      *Evidence: `python3 tests/probes/p7_nested.py` → exit 0, tool `shell` only, verdict
      `ok: no` with a reason, README unchanged, and no ledger file for the juror session.
      **`OWF_NESTED=1` does not reach a shared server's plugin process**; the plugin now skips a
      session whose agent is `owf-juror`, which is the guard that holds. Recorded as F11;
      evidence `tests/probes/evidence/p7_nested.json`.*
- [x] 4.8 **P8 project scope**, does a project `.claude/skills` appear in OpenCode without any
      connector? Gates 3.2's "no connector needed" claim.
      *Evidence: `python3 tests/probes/p8_project_scope.py` -> the plugin context lists
      `probe-skill` with the path `<project>/.claude/skills/probe-skill/SKILL.md` and no connector,
      a skill file written only under `.claude/` (F21). `ctx.skill.list()` returns
      `{location, data}`, and discovery happens when the location loads: 2 built-in skills at
      plugin setup, 59 after the session, the project skill among them. Evidence
      `tests/probes/evidence/p8_project_scope.json`. `bash tests/run.sh` -> 19 files, 257 Python
      checks.*
- [x] 4.9 **P9 instructions**, in a directory holding both, is `CLAUDE.md` really unread when
      `AGENTS.md` exists, and does `"instructions": ["CLAUDE.md"]` restore it? Does
      `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` suppress the fallback? Gates N2/N3 and 3.4.
      *Evidence: `python3 tests/probes/p9_instructions.py` -> 6 checks, judged on the system prompt
      itself, which the `context` hook exposes as `event.system` beside `sessionID`, `model`,
      `messages`, `options`, `agent` and `tools` (F19). With both files the system carries the
      AGENTS token and not the CLAUDE one; with `"instructions": ["CLAUDE.md"]` at the project root
      the CLAUDE token is present; `CLAUDE.md` alone is the fallback; and
      `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` leaves neither (F20). The first attempt put the
      instructions key in `.opencode/opencode.json` with a relative path and injected nothing,
      because a relative instructions path resolves against the config file's directory. Evidence
      `tests/probes/evidence/p9_instructions.json`. `bash tests/run.sh` -> 19 files, 257 Python
      checks.*
- [x] 4.10 Every fact written to `owf/platform.md` with version, date, conditions, and evidence
      path; anything unmeasured written as DOCUMENTED and barred from gating (I7).
      *Evidence: `python3 tests/test_platform.py` passes 7 checks over the table itself: the header
      states MEASURED-ON, MEASURED-AT and PYTHON-FLOOR; every row has five cells; the IDs are
      unique and sequential F1 to F22; every state is MEASURED or DOCUMENTED; **a DOCUMENTED row
      names no gate** (I7); every MEASURED row's evidence carries a date and a command; and every
      `tests/probes/evidence/*.json` a row cites exists. F22, the TUI's rendering of a form, is the
      single DOCUMENTED row, with `nothing` in its Gates cell. `bash tests/run.sh` -> 20 files, 265
      Python checks; `bin/owf verify` -> 77 rows.*

## Stage 5, The ledger: tag the ask, count the channels

**Goal:** the turn knows what kind of proof would settle it, and what it actually did.

**Shipped as `.js`, not `.ts`.** The host loads a local plugin directory directly (F8), and this
repository has no TypeScript build step. A `.ts` file would add a transpiler to the install for
no behavior. Stage 6 and 7 follow the same rule; the file names in those items are read as `.js`.

- [x] 5.1 `owf/references/senses.md` imported from `workforce/references/senses.md` with a
      provenance header and only the Claude-specific passages rewritten.
      *Evidence: the file carries the four channels, the two warners, the seven task kinds, the
      gate and the jury plan, with OpenCode tool names. The mechanisms this port does not carry
      are named at the end, not dropped. `wf-text-scan` reports no MUST FIX row. Provenance row
      added; `bin/owf verify` reports 61 rows and OK.*
- [x] 5.2 `owf/data/task-kinds.json` extracted from `workforce/bin/wf-task-tag:52` by a generator
      in `tools/extract_task_kinds.py`; patterns byte-identical.
      *Evidence: `python3 tools/extract_task_kinds.py` writes 7 kinds in source order
      (history, world, behaviour, judgment, existence, incident, work), the three filters, and
      HEAD 400 with `incident`/`work` head-only and `work` jury-only. `python3
      tests/test_task_kinds.py` passes 8 checks, including regeneration byte-for-byte from the
      pinned source (`9f97ce96`, sha256 `58505701…`) and `re.compile` on every pattern.
      `bin/owf verify` reports 57 rows and OK; the dry run writes
      `skills/workforce/data/task-kinds.json`. Provenance row added.*
- [x] 5.3 `owf/plugin/classify.js` matches the JSON table; parity test against the Python
      source on a fixture prompt set (same kinds, same senses).
      *Evidence: `python3 tests/parity_task_kinds.py` → 12 prompts, 12 match against the real
      `classify` in `wf-task-tag`, including two kinds at once, an injected preamble, `world`
      asked and stated, and the head-only cut at 400 characters. `node --test
      tests/ledger.test.mjs tests/classify.test.mjs` → 17 pass. `python3
      tests/probes/p5_ledger.py` → the turn record now carries `ask` (existence and work on
      its prompt). `bash tests/run.sh` → 7 files; `bin/owf verify` → 58 rows, OK. Installed
      at user scope and loaded; the next real prompt is tagged.*
- [x] 5.4 Gate G2, then set the false-positive budgets and the blind sample in
      `owf/data/thresholds.json`.
      *Decision, 2026-12-11: carry the upstream budgets and the blind-sample default unchanged,
      recorded as inherited and not measured here. `tests/test_thresholds.py` passes 5 checks:
      state inherited, blocking 1.5% with the 0.5% reply-claim level kept apart, audit 1 in 5,
      blind 1 in 20, jury off.*
      *Measured before the gate: on the ledger probe's prompt, the clause "Do not use any other
      tool" matched `existence`, so the docket asked for taste on a turn that did not enumerate.
      No gate is live, so nothing blocked; the 1.5% budget must absorb this class.*
- [x] 5.5 `owf/plugin/ledger.js`, per-turn accumulator from `execute.after`: tool id, input
      digest, status, and the channel it opens. Rules ported from `wf-turn-ledger`, each with
      the exclusion that stops a false count (`wf-turn-ledger:91`).
      *Evidence: `node --test tests/ledger.test.mjs` → 11 rules pass, including "a failed shell
      still opens touch" and "edit and write are not senses". `python3 tests/probes/p5_ledger.py`
      → one turn, two tools, `sight` and `touch`, no file content copied. The plugin is installed
      with `bash install --user` (after a dry run) and the running server logs `loading plugin
      id=.../plugins/owf`; `bin/owf ledger --session $OPENCODE_SESSION_ID` prints the live turn.
      `bash tests/run.sh` → 6 files green; `bin/owf verify` → 56 rows, OK. The live first record
      is `source tool-without-prompt` because the plugin loaded mid-turn; the probe proves the
      prompt-to-turn path.*
- [x] 5.6 `owf/plugin/issues.ts`, the issue record and asks checklist under
      `.opencode/workforce/issues/`, one file per session, matching the upstream's per-session
      shape (`wf-task-tag:993`). **Corrected 2026-12-12:** this item was ticked against a
      narrower record than the source ships. The ask is kept as text, because the work list is
      what the user reads; the turn ledger keeps only the digest. Agent states, `index.json` and
      the checklist file are no longer dropped; they are ported in `owf/plugin/asks.js` and
      tracked by `owf/data/mechanisms.tsv` (Stage 11).
      *Evidence: shipped as `owf/plugin/issues.js` and `owf/plugin/asks.js`. One JSON file per
      session at `.opencode/workforce/issues/<sessionID>.json`; one issue per admitted ask,
      carrying the ask's text (cut), a title, the fallback item and the session's rows. The
      turn ledger at `ledger/` keeps only the digest and length. Channel debt remains the
      gate's fallback (`open <channel>`). A repeated prompt opens a new issue, as the source's
      `add_issue` does; `opens_issue` refuses injected text and chatter under twelve words. A
      later turn that opens the channel closes its item and then the issue (`state: closed`,
      `closed_at`). A malformed file reads as empty; the 40-issue cap keeps open issues.
      `index.js` opens the issue in the prompt hook and absorbs every turn end (gate on or
      off, kill switch `OWF_ISSUES=off`). `node --test tests/issues.test.mjs
      tests/asks.test.mjs` passes 60 rules; `python3 tests/test_cli.py` covers `owf issues`.
      `tools/audit_rules.py` binds the ported mechanism rows to code and tests.*
- [x] 5.7 `bin/owf ledger --session <id>` prints the last turn's tag, counts, and docket.
      *Evidence: `bin/owf ledger --session $OPENCODE_SESSION_ID` prints the ask kind and sense,
      the four channel counts, the targets, the calls and each call's outcome; `tests/test_cli.py`
      exercises the `--root` path with a fixture turn. The default (no `--session`) reads the
      most recently written session file.*
- [x] 5.8 Fixture: five prompts that are each one task kind; the classifier returns the kind and
      the sense the upstream returns.
      *Evidence: `tests/fixtures/classifier-prompts.json` holds five prompts, one per kind
      (history, world, behaviour, judgment, existence), each with the kind and sense the upstream
      returns and the commit it was read from (`9f97ce96`, table sha256 `58505701...`). The
      expected values are not inferred from the table: `python3 tests/parity_task_kinds.py` runs
      the real `classify` from `wf-task-tag` on the same five and prints `fixture: 5 prompts, 5
      match the upstream classifier`, alongside its existing `12 prompts, 12 match`. `node --test
      tests/classify_fixture.test.mjs` passes 7 rules: each prompt yields exactly one kind and its
      sense, the fixture names its commit and covers five distinct kinds, and no prompt reads as an
      injected preamble. The JS classifier is at 94 rules. `bash tests/run.sh` -> 19 files, 257
      Python checks.*
- [x] 5.9 **Spawn rows on the work list.** The issue record now links a `subagent`/`task` spawn to
      the issue that asked for it and tracks it until it hands back, which is the upstream's
      sentence (`wf-task-tag`, `DISPATCH_LINE`) and was the last partial capability
      `tools/audit_surfaces.py` named.
      *Evidence: `python3 tests/probes/p16_spawn.py` -> 8 checks: the tool is `subagent`, its input
      is `{agent, description, prompt}`, `result.metadata.sessionID` is the child, the child carries
      `parentID`, the hand-back arrives in the same `execute.after` as `completed`, and the live
      issue file carries a `spawn` row (`state: done`, the child id, the description's sha256, never
      its words). Recorded as F28. A row that errored stays open and keeps its issue open: that is
      the work worth remembering, and `absorb` closes an issue only when no item is open. A retry of
      the same job (same description digest and agent) updates the row instead of opening a twin;
      `MAX_SPAWNS` (8) keeps open rows and drops the oldest done ones. `node --test
      tests/issues.test.mjs` -> 17 rules, 5 on spawns. `owf issues` prints the row as
      `spawn <agent> <child> <outcome>`, so the command a person reads needed no new flag.*
- [x] 5.10 **The work list is said to the user.** The record existed and nothing showed it, which is
      the gap the user reported: no work list in the conversation. `owf/plugin/worklist.js` renders
      one row per open issue (`i6  judgment,work  owes hearing,touch`) and the prompt hook publishes
      it as the instruction entry `owf.worklist`, with an empty value when nothing is owed so a
      previous turn's rows cannot linger. A plugin reload also drops the in-memory turn state, so a
      `sweep` now closes any open issue that owes nothing before the new issue opens; the five empty
      open issues this session left behind are that defect.
      *Evidence: `node --test tests/worklist.test.mjs` -> 5 rules (nothing owed renders nothing, a
      row names kinds and what it owes, a spawn row keeps its label, the cap keeps the newest and
      says how many it hid, a malformed ledger renders nothing). `node --test
      tests/issues.test.mjs` -> 19 rules, 2 on the sweep. Live: `python3
      tests/probes/p18_worklist_jury.py` -> the system prompt carries "Open work for this session"
      and the seeded `open taste`, and the user message is exactly the prompt (F30). Rendering
      measured too: the reply opens with the `WORK LIST` block and its row (F32), but only after
      the entry asked for it verbatim; an earlier wording saw the model paraphrase it, so the
      rendering is a measured sample of compliance, not a plugin guarantee.*
- [x] 5.11 **The junor's verdict is said to the user once.** The record was written and never read
      back: a `yes` was silent, and this session's one live juror run timed out after 180 s with
      nothing said. `owf/plugin/juryline.js` turns the newest record into one sentence (`supported`,
      `did NOT support`, `abstained`, or the diagnostic when there is no verdict) and the prompt hook
      publishes it as `owf.juryline` on the next turn, then clears it, so a verdict is shown once.
      *Evidence: `node --test tests/juryline.test.mjs` -> 9 rules (yes, no, abstain, timeout, a
      missing reason, the clip, no record, and `parseLast` skipping a torn tail). Live:
      `python3 tests/probes/p18_worklist_jury.py` -> the system prompt carries "Last juror pass" and
      the seeded reason (F30). Rendering needed one fix: the entry was delivered and the model
      ignored it until `juryline.js` asked for the sentence, so every verdict line now ends
      "Report this to the user in one line, after the work list"; the reply then carried it (F32).
      The timeout is visible now instead of silent: `owf jury --last` still prints the diagnostic,
      and the conversation carries it too.*

## Stage 6, The gate: block once, then continue

**Goal:** the cheapest layer, it names an unopened channel and makes the turn open it, once.

Contingent on G1 and P4. Both are measured 2026-12-11 (F9); the gate uses `session.execution.succeeded` and one synthetic.

- [x] 6.1 `owf/plugin/gate.js`, on `session.execution.succeeded` (F9; `session.idle` never
      arrived on v2.4.6), compare the docket (`ask.senses`) with the ledger's counts; a missing
      channel writes a flag. The flag goes to `.opencode/workforce/flags.jsonl` and to
      `ctx.storage` under `gate.fired.<sessionID>.<turn>.<cycle>`, where `cycle` advances
      when a synthetic continuation is consumed (F39: a continuation does not reach the prompt
      hook, so `turn` alone would share one key across every plan of one message).
      *Evidence: `python3 tests/probes/p6_gate.py` → the gate-on case wrote exactly one flag,
      `missing: ["taste"]`, `kinds: ["existence"]`, with the live counts at zero. Unit rules in
      `tests/gate.test.mjs` (16 checks, 2 on the set-claim trip kind).*
- [x] 6.2 P4 passed, so the gate sends one `session.synthetic` naming the untouched channel.
      *Evidence: the same fixture: the synthetic is in the transcript, and the continuation
      enumerated the set with `glob` and `ls`, then corrected a wrong "NO".*
- [x] 6.3 Once-per-turn guard (I5): the storage key plus an in-memory continuation flag; a
      continuation is never gated.
      *Evidence: the fixture's continuation ended with one flag still on disk, not two; the
      gate-off case wrote none. `tests/plugin-gate.test.mjs` drives the real turn-end event:
      the work list runs after a gate continuation, and the next plan is judged under the
      advanced `cycle` key.*
- [x] 6.4 Kill switch: `OWF_GATE=off` and a per-project `"gate": false` in `opencode.json`.
      *Evidence: the gate-off fixture case wrote zero flags. `OWF_GATE=off` is read at setup;
      the project switch is re-read on every turn.*
- [x] 6.5 A gate never fires on a turn waiting on background work, and never on a subagent's own
      stop (both are upstream-measured exemptions, `senses.md:241-260`).
      *Evidence, both halves. **Subagent:** `python3 tests/probes/p6b_subagent.py` -> one child
      session with a `parentID`, an existence/taste docket and no tools, zero flags for it; the
      main turn also wrote zero. **Background work:**
      `python3 tests/probes/p6c_background.py` -> a turn that called `task` and then `sleep 3 &&
      printf done` produced 2 turn ends (1 main, 1 child); the main turn end carried both parts
      `completed` and none `running`, and the main turn wrote no flag. So the waiting state did not
      occur at the event the gate uses: `session.execution.succeeded` is per session and arrives
      after the tool parts settle (F14). The skip is therefore a defensive no-op rather than a rule
      doing work, and that is stated rather than implied. It lives in `gate.js` as
      `waitingOnParts(messages)`, called by both the gate and the jury path, and `node --test
      tests/gate.test.mjs` passes 14 rules, 4 of them on it (a running `subagent` is a wait; a
      completed one is not; a running `shell` is not; a running part in any message is). The
      upstream's second path, a `task-notification` that opened the turn, has no analogue on this
      host and is not carried. The unclosed background shell the upstream still flags is not
      visible at a turn end, because the shell part completes while its process lives; that is a
      housekeeping guard (Stage 8), not this exemption. `bash tests/run.sh` -> 19 files, 257 Python
      checks; `node --test tests/*.test.mjs` -> 98 JS rules; `bin/owf verify` -> 77 rows.*
- [x] 6.6 `bin/owf flags` prints open flags and their reasons.
      *Evidence: `tests/test_cli.py` → two checks, one with a flag and one with none; the
      command prints session, turn, missing channel, kinds and counts.*
- [x] 6.7 Fixture: a reply claiming a result that ran nothing gets exactly one block and one
      continuation; a second claim in the same turn does not block again.
      *Evidence: `python3 tests/probes/p6_gate.py` → gate-on: 1 flag, 1 synthetic, a second
      assistant reply, one turn record and two continuation tools; gate-off: 0 flags. Evidence
      `tests/probes/evidence/p6_gate.json`.*
- [x] 6.8 The pre-work gate: a `work` ask is jury-only, so its sense docket is empty and the plan
      turn would pass with nothing judged. `planCheck(plan, ask)` in `owf/plugin/gate.js` requires
      the plan to name the ask and say what it will do for it; a plan that does neither is one
      continuation, and a failed plan clears `plannedRow` so the work list plans again rather than
      starting the work. It runs in the work-list stage, after the jury, so it reads the context
      the jury read; a blocking docket still keeps its priority, and it is not silenced by
      `OWF_GATE` because it is not the sense gate.
      *Evidence: `node --test tests/gate.test.mjs tests/plugin-gate.test.mjs` -> 27 checks, 4 on
      `planCheck`, 1 on the gate line and 1 on the turn-end cycle (a bad plan is re-planned, a
      good plan is followed by the work). `node --test tests/*.test.mjs` -> 310 rules. Live:
      `tests/probes/p31_cadence.py` -> 5 of 5 checks, the gate blocked the user turn, the work
      list planned the ask after that continuation, the plan turn was judged under a new key,
      and the work turn followed, in 10.8 s on opencode v2.4.6; evidence
      `tests/probes/evidence/p31_cadence.json`.*

## Stage 7, The jury: seat, judge, report

**Goal:** an outside voice that was not part of the turn reads the claim and the evidence.

- [x] 7.1 `owf/references/juror-prompt.md` ported from
      `workforce/bin/wf-settings-apply:329` (`AGENT_HOOKS["wf-widen-agent"]`), with Claude tool
      names replaced and the read-only constraint stated as a permission.
      *Evidence: the seating contract carries the four input blocks, the verdict schema, the
      per-sense questions and the read-only rule, with the system prompt kept in one place at
      `owf/agents/owf-juror.md`. `wf-text-scan` reports no MUST FIX row; provenance row added;
      `bin/owf verify` reports 62 rows and OK.*
- [x] 7.2 `owf/plugin/jury.ts` runs the juror through `opencode run --agent owf-juror
      --archived --format json` with `OWF_NESTED=1` (pattern: `cwf/lib/cwf_juror.py`).
      *Evidence: shipped as `.js` (Stage 5 note). `node --test tests/jury.test.mjs` -> 18
      checks: the four blocks composed from the measured F10 shape, the last turn's evidence
      only, the reply never taken from the user's words, `ok: yes|no|abstain` with a required
      reason, and `OWF_NESTED=1` on the spawn. `node tests/probes/p7b_jury.mjs` -> the live
      runner returned `ok: no` with a reason and notes, README unchanged and no ledger for the
      juror session in 5.7s; evidence `tests/probes/evidence/p7b_jury.json`.*
- [x] 7.3 Seating rules ported: a docket from the user's words is always tried; claim trips
      `absence` and `universal` (a claim about a whole set, "there is no other hook") seat AND
      gate on taste, at the source's measured 0.5% and 1.5% false-positive rates; `quantified`,
      `relayed`, `handback` and `image` seat and never block; the blind sample covers the rest
      (`senses.md:289-327`, `senses.md:330-345`).
      *Evidence: `owf/plugin/seating.js` ports the patterns from `wf-widen:2422-2508` and
      `wf-turn-ledger:244-253`. The first port carried only the four seat-only trips, so a
      reply claiming "no other hook" neither seated nor blocked; added 2026-12-12 with
      `gateTrips` and wired into the Stop gate (`owf/plugin/index.js`). `node --test
      tests/seating.test.mjs` -> 22 checks: a docket always seats; absence and universal gate
      on taste while the four seat-only trips never add a gate kind; a quoted set claim trips
      absence but not universal; question-only and hold-only replies do not become hand-backs;
      image work is read off the tool calls, never the prose; and the blind sample is 1 in 20,
      four times as often on a turn that wrote to the tree, using `samples.blind` from
      `owf/data/thresholds.json`. `node --test tests/gate.test.mjs` -> 16 checks, 2 of them on
      the set-claim trip kind blocking at zero taste and passing at one.*
- [x] 7.4 Verdict schema `{ok, reason, notes}` with abstain; a reason is required for every
      verdict, including yes (`senses.md:174-180`).
      *Evidence: `verdictRecord` writes one record per seated turn under
      `.opencode/workforce/jury/<sessionID>.jsonl`; abstain stays a third state, and an invalid
      or absent verdict is recorded as a diagnostic, never as a pass. `node --test
      tests/jury.test.mjs` -> 23 checks (5 on the record). The turn-end wiring in `index.js`
      seats, runs and records only when the jury is enabled (`OWF_JURY=on`, a project
      `"jury": true`, or `jury.enabled` in `owf/data/thresholds.json`, still false); with it
      off, `python3 tests/probes/p6_gate.py` still passes (gate-on 1 flag, gate-off 0). The
      live end-to-end case is 7.7.*
- [x] 7.5 A `no` sends one synthetic with the reason, capped by the same once-per-turn guard.
      **Amended at G3 (2026-12-11, user decision):** any verified `no` continues, not only one
      that coincides with an unopened channel, matching `wf-widen-agent`; a blind or
      claim-trip `no` acts too.
      *Evidence: `shouldContinue` accepts any `no`; `continuationReason` names the channel
      when the gate found one and the unsupported claim when it did not. `node --test
      tests/jury.test.mjs` -> 29 checks, 5 on the continuation. The shared
      `gate.fired.<sessionID>.<turn>.<cycle>` key and the in-memory continuation still cap a
      turn at one. `python3 tests/probes/p6_gate.py` passes (gate-on 1 flag, gate-off 0). The live
      seat-only `no` was attempted in P7c and the main model refused to emit a knowingly false
      claim, so that rule is unit-tested; P7b proves a live juror `no`, and the synthetic
      plumbing is the gate's measured path.*
- [x] 7.6 `bin/owf jury --last` prints each juror's verdict and reason.
      *Evidence: `python3 tests/test_cli.py` -> 16 checks, 4 on the jury: the last seated
      turn's seats, verdict, reason and notes; only the last turn; `--json`; and a missing
      record reported with exit 1. The command reads
      `.opencode/workforce/jury/<sessionID>.jsonl`. This port sends one call carrying every
      seated sense, so it prints the seats that sat beside the one verdict.*
- [x] 7.7 Fixture: a `judgment` ask answered with no outside voice seats hearing; a `work` ask
      whose result was never run seats touch.
      *Evidence: `python3 tests/probes/p7c_seating.py` -> both cases pass on v2.4.6. The
      judgment ask (no tool calls) recorded `seats: ["hearing"]`, `docket: ["hearing"]` and a
      gate flag naming hearing; the work ask recorded `seats: ["touch"]`, `docket: ["touch"]`
      and zero gate flags, which is the jury-only seat that is recorded and never acted on
      (7.5). Each record carried a verdict with a reason. Evidence
      `tests/probes/evidence/p7c_seating.json`.*
- [x] 7.8 Cost record: tokens and wall time per juror, one page in `owf/references/cost.md`.
      *Evidence: `runJuror` sums the `step_finish` usage into `tokens` and `cost`, and the
      verdict record carries both. P7b measured 5.5 s, 2,781 input, 113 output, 124 reasoning,
      2,432 cache read, cost 0. P7c measured 9.8 s (hearing) and 29.7 s (touch), with 3,587 and
      5,177 input. `owf/references/cost.md` states the samples, the host and model conditions,
      the seating bounds and what is not measured (the continuation turn and a per-sense
      split). `node --test tests/jury.test.mjs` -> 28 checks, 2 on usage.*
- [x] 7.9 Gate G3 before this ships on by default.
      *Decision, 2026-12-11 (user): mimic `claude-workforce`. The jury ships on by default;
      the blind sample stays 1 in 20 (1 in 5 after a write); any verified `no` sends one
      continuation. Recorded in `owf/data/thresholds.json` § jury and in
      `owf/references/cost.md`. Evidence: `python3 tests/test_thresholds.py`; `node --test
      tests/jury.test.mjs tests/seating.test.mjs`; P7c still seats hearing and touch.*

## Stage 8, Housekeeping gates

**Goal:** the small, mechanical guards that pay for themselves everywhere.

- [x] 8.1 `owf/plugin/directives.ts`, a permission gate on `edit`/`write` whose target contains
      an `<!-- origin: user | immutable: true -->` block that the write would change. Ported from
      `workforce/bin/wf-protect-directives`.
      *Evidence: shipped as `owf/plugin/directives.js` (Stage 5 note), wired to
      `ctx.permission.hook("evaluate")`. The evaluation's `metadata.files[].patch` is a unified
      diff (F23), so the guard judges the exact lines: a replacement of line 4 inside the block is
      a hit, a change below the block is not, an indented marker is documentation, an unclosed
      block protects nothing, and a file it cannot read is skipped rather than guessed. A hit sets
      `effect: deny` with the line numbers and "Do not retry this edit"; kill switches are
      `OWF_DIRECTIVES=off` and a project `"directives": false`. `node --test
      tests/directives.test.mjs` passes 11 rules. Live (`python3 tests/probes/p11_directives.py`):
      a `write` that would delete the block is refused by the shipped guard, the model's tool
      error carries the reason, and `notes.md` is byte-identical afterwards. The probe runs with a
      sanitized config directory because a project copy of the plugin shares its id with the
      installed one and is otherwise shadowed. `bin/owf verify` -> 78 rows; `node --test
      tests/*.test.mjs` -> 109 rules; `bash tests/run.sh` -> 20 files, 265 Python checks.*
- [x] 8.2 `owf/plugin/heal.ts`, on `session.created`, ensure `.opencode/workforce/` exists and
      re-inject the directive reminder after compaction (`instructions.entry.put`).
      *Evidence: shipped as `owf/plugin/heal.js`. The four directories (`ledger`, `jury`,
      `issues`, `work`) are created when the location loads, and the first prompt of each session
      puts one instruction entry at `owf.directives` naming the immutable-block rule, so a
      compaction cannot summarize it away. `node --test tests/heal.test.mjs` passes 5 rules (only
      the missing directories are made; the reminder names marker, closer and rule).
      `python3 tests/probes/p13_heal.py` runs the repository's own plugin in a project with no
      `.opencode/workforce/`: all four directories exist afterwards, and the reminder text is in
      the outgoing system prompt, which the `context` hook exposes (F24, with F19). The session is
      the one that put it. A project copy runs with a sanitized config directory, because a copy
      shares its plugin id with the installed one. `bin/owf verify` -> 79 rows; `node --test
      tests/*.test.mjs` -> 114 rules.*
- [x] 8.3 `owf/plugin/dispatch.ts`, the dispatch line, prose only, never a gate (the upstream
      keeps it prose because a hook has no model: `wf-task-tag`).
      *Evidence: shipped as `owf/plugin/dispatch.js`, appended in the prompt hook when the
      project has a chart (marker-checked, capped at 64 KB, role names only) and a no-org line
      when it has none. `node --test tests/dispatch_tz.test.mjs` passes 11 rules across 8.3 and
      8.5. Live (`python3 tests/probes/p14_dispatch_tz.py`): the persisted user text carries the
      line and the role name `engineering` (F25). Kill switches `OWF_DISPATCH=off` and a project
      `"dispatch": false`. It decides nothing; `owf audit` and `owf hire` remain the only creators
      of an org.
      **Amended 2026-12-12 after the user reported the line in their own message:** the append put
      the plugin's sentence in the user's text, which is not what the upstream does. The line now
      rides `session.instructions.entry.put` under `owf.dispatch`, so the model reads it as context
      and the user's message is byte-identical to what they typed. `p14` was rewritten to check
      both halves: system prompt carries the line and the role, user text does not (F29).*
- [x] 8.4 `owf/plugin/chooser.ts`, **closed as not applicable: the host already does it.**
      The upstream adds a form when a reply parks on the user in prose. On v2.4.6 the model has a
      native question tool: a prompt that asks for a question makes it call that tool with
      `input.questions[]`, and the HOST emits `form.created` carrying `metadata.kind: "question"`
      and the tool id, then waits for the answer. That is the chooser's output, produced without a
      plugin, so shipping one would duplicate a host mechanism and could double-ask.
      *Evidence: `python3 tests/probes/p17_parked_events.py` on 2026-12-12, v2.4.6, with no OWF
      plugin loaded: 31 events and 0 turn ends in 60 s (F27 stands: a parking turn still does not
      end), `session.tool.called` with `input.questions`, and `form.created` with
      `metadata.kind: question` and `metadata.tool` pointing at the call (F31). The first blocker
      note said "no host event fires while a turn waits"; P17 corrected that as well, and the
      events that do fire carry reasoning and tool input, not the assistant's reply. The earlier
      choice not to ship an unwired mechanism stands; what changed is the reason, from "cannot"
      to "must not".*
- [x] 8.5 `owf/plugin/timezone.ts`, `shell.hook("create.before")` sets `TZ` from the project
      record (OpenCode does not read a settings file for env).
      *Evidence: shipped as `owf/plugin/tz.js`, wired to `ctx.shell.hook("create.before")`. The
      zone comes from `.opencode/workforce/timezone` or a `"timezone"` key in the project config;
      a shell that already carries `TZ` keeps it, and a zone that does not match the region pattern
      is refused rather than passed through (a bad `TZ` silently prints UTC). Live
      (`python3 tests/probes/p14_dispatch_tz.py`): with `"timezone": "Asia/Tokyo"`, `date +%Z`
      printed `JST` (F26). Kill switches `OWF_TZ=off` and a project `"timezone": false`. Unit rules
      in `tests/dispatch_tz.test.mjs`.*
- [x] 8.6 Fixture per gate; each names the `platform.md` fact it rests on.
      *Evidence: `tests/fixtures/gates.json` lists 8.1 to 8.5 with the fixture and the facts
      each rests on: 8.1 -> `tests/probes/p11_directives.py` (F23), 8.2 -> `p13_heal.py` (F24,
      F19), 8.3 -> `p14_dispatch_tz.py` (F29), 8.5 -> the same probe (F26), and 8.4 -> no fixture,
      `carried: false`, F31, the host mechanism that makes a plugin unnecessary. `python3 tests/test_gates.py` passes
      4 checks: every Stage 8 item is listed, every carried gate's fixture exists, every named
      fact is in `owf/platform.md`, and an uncarried gate names no fixture and says why.
      `bash tests/run.sh` -> 21 files, 273 Python checks; `node --test tests/*.test.mjs` -> 124
      JS rules; `bin/owf verify` -> 81 rows.*

## Stage 9, Docs, assets, release

**Goal:** the same product, told in OpenCode's terms.

- [x] 9.1 `README.md` keeps the upstream narrative and images from
      `claude-workforce/assets/images/` (16 files, MIT, this user's own project), with the host
      claims rewritten. The senses passage (`README.md:77-83`) is the template.
      *Evidence: all sixteen images are referenced once (four from Stage 3, twelve added in the
      org, senses and getting-started sections), each with its own description. The host claims
      are this port's: one model inherited, permissions enforced, plugins over turns. Text scan:
      `wf-text-scan README.md` -> no MUST FIX row.*
- [x] 9.2 `COMMANDS.md`: the command surface, with `/workforce` renamed to `/owf` or kept.
      *Evidence: `COMMANDS.md` lists the dispatcher and its fifteen subcommands, the five
      commands, the thirteen skills and the three subagents, with `/workforce` renamed to `/owf`
      and the reason stated. Every subcommand it names exists in `bin/owf` (`tests/test_cli.py`
      asserts the usage line lists them).*
- [x] 9.3 `owf/references/` receives the catalogs actually cited by the runtime: `verification`,
      `enforcement`, `evaluators`, `conversion-taxonomy`, with provenance rows.
      *Evidence: `verification.md`, `enforcement.md` and `evaluators.md` are carried verbatim from
      `claude-workforce` `9f97ce96` with a header naming the source and its sha256, three manifest
      rows and three provenance rows. **`conversion-taxonomy.md` is not carried**: the inventory
      drops it (the bridge converts nothing, so a catalog of conversions has no reader), and the
      same rule that stops a dormant mechanism stops a dormant catalog. Recorded here rather than
      silently omitted. `bin/owf verify` -> 104 rows on the installed host.*
- [x] 9.4 `changes/` changelog convention from the upstream, starting at `0.1.0`.
      *Evidence: `changes/README.md` states the three questions a note answers and why a note
      written from memory is not one; `changes/0.1.0.md` describes what is here, what is not (the
      chooser, with F27 named), and what was measured (27 facts, one DOCUMENTED). The upstream
      names its notes by version the same way.*
- [x] 9.5 `bin/owf release` writes `VERSION` and a changelog entry.
      *Evidence: `bin/owf release <version> [--root DIR] [--dry-run]` writes `VERSION`, creates
      `changes/<version>.md` from a three-question stub only when it does not exist. `python3
      tests/test_release.py` passes 10 checks: a dry run writes nothing (and creates no
      `changes/`), a real run writes both files and does not create `RESUME.md`, an existing note
      is kept with `keep` printed, a malformed version exits 2 without touching `VERSION`, and the
      dispatcher's help lists the command. **Amended in 9.5 after the user's correction:** the
      upstream's `wrap` incremented the version and wrote the update information, and a stub was
      not that. `owf release --bump patch|minor|major` increments `VERSION` itself, and the note is
      built from the commit subjects since the last commit that touched `VERSION` (git-derived, so
      nothing is authored twice); `--review` prints the census and the note and writes nothing.
      `/wrap` (`owf/commands/wrap.md`) is the model-driven procedure: census, one bump-level
      question, `owf release --bump`, fill the two prose sections from what the session measured,
      run both suites, report, and never push or tag. `python3 tests/test_release.py` passes 10
      checks, including each bump level and a note written from a temporary repository's commits.*
- [x] 9.6 Full suite green; Definition of done re-run on a clean directory.
      *Evidence: `bash tests/run.sh` -> 23 files, 293 Python checks, green; `node --test
      tests/*.test.mjs` -> 124 rules, green. Definition of done re-run: (1) `bash install --user`
      wrote 42 changed files and linked `~/.local/bin/owf`; (2) `owf verify` -> `104 install rows`,
      OK; (3) `opencode api get /api/agent` lists `code-design-advisor`, `deadcode-gardener` and
      `owf-juror` beside the host's own; (4) the install adds thirteen skills plus `workforce` and
      no `cwf-` duplicate (the host's `cwf-*` skills come from a separate codex-workforce install,
      which this project does not touch); (5) `grep -rln '\.claude' owf/ install` returns the
      bridge, the survey, `wf-memory`, the text-eval scanner, the three carried catalogs and the
      two files that document history (provenance, platform), all allowed by the row; (6) a bridge
      run against `tests/fixtures/claude-project` leaves every `.claude` file and `CLAUDE.md`
      byte-identical and writes only `.opencode/`; (7) to (9) are the fixtures already recorded:
      `p6_gate.py` (one flag, one synthetic), `p7c_seating.py` (hearing and touch seat, verdict
      with a reason) and `p7_nested.py` (no ledger for the nested run).*
- [x] 9.7 **`install` puts `owf` on the PATH.** Today it ships the payload but not the dispatcher, so
      the command lives only in the repo and `~/.local/bin/owf` is a hand-made symlink from
      2026-12-11. That symlink is temporary and this item retires it.
      Three things have to move together: `owf/bridge/**` ships as package rows so
      `from owf.bridge import cli` resolves from `<config-root>/`, `bin/owf` ships as an `exec` row
      to `<config-root>/bin/owf`, and the PATH entry is either a symlink into an existing
      `~/.local/bin` or a printed instruction when no such directory is writable. Never silently
      modify a shell profile.
      *Evidence: the manifest gains `exec bin/owf`, `keep VERSION`, eighteen `package` rows for
      `owf/bridge/**`, `owf/audit/**` and `owf/data/**`, and the three carried catalogs; the
      `package` flag is documented in the header and known to `FLAGS`. `install` writes them to
      `<config-root>/owf/`, links `~/.local/bin/owf` when that directory is writable, and prints a
      PATH instruction when it is not, editing no profile. **A defect found on the way:** the
      install record was header-only since Stage 2, because `record_line` appended before
      `mkdir -p` and every append failed silently; the record is now rebuilt each run from the
      manifest. `python3 tests/test_install.py` passes 7 checks against a temporary config root and
      HOME: a dry run writes nothing and names `bin/owf`, the real run ships the dispatcher plus
      `owf/bridge/cli.py` and `owf/audit/probe.py`, the symlink is made when `~/.local/bin` is
      writable and a message printed when it is not, the installed `owf verify` reads the record,
      a deleted file is reported `MISSING`, and the installed dispatcher runs `owf version`.
      On this host: `bash install --user` linked `/home/francis/.local/bin/owf ->
      /home/francis/.config/opencode/bin/owf`, and `owf version` prints `owf 0.1.0`.*
- [x] 9.8 **Decide what `owf verify` means on an installed host.** It walks `manifest.txt`, which the
      host does not have: shipping the file makes the source tree's list the host's truth, while
      reading `installed.tsv` makes the host's own install the truth. Recommend the latter, with the
      manifest used at install time only. Record the choice in `owf/platform.md` if it turns on a
      host behaviour.
      *Decision: the install record is the host's truth. `parse_manifest()` falls back to
      `parse_record()` when `manifest.txt` is absent, so `owf verify` reports `N install rows` and
      checks the destinations the install actually created. The manifest is not shipped. The
      choice turns on no host behaviour (it is a file this project writes), so it is recorded here
      and in `COMMANDS.md`, not in `platform.md`. `tests/test_install.py` covers the installed
      verify and a deleted-file report; on this host `~/.config/opencode/bin/owf verify` prints
      `verify: 104 install rows` and OK.*

- [x] 9.9 **`owf update`**, promised by `plan/conversion-inventory.md` §4 ("`update`/`verify`/`version`
      become `owf update/verify/version`") and absent until now: `tools/audit_surfaces.py` reported
      it as the one surface promised and not shipped.
      *Evidence: `bin/owf update [--source DIR] [--check] [--dry-run] [--user|--project]`. `--check`
      writes nothing and answers the real question: a version match is not proof the bytes agree, so
      it runs the install's own dry run and counts the `would write` lines; exit 0 is up to date, 1
      differs or not installed, 2 cannot check. The default pulls with `git pull --ff-only` and
      re-runs the tree's `install`; a dirty tree or a failed pull stops before the install, so a
      half-updated host is not reachable. A tree with no remote is installed as it is (the
      development checkout), and an installed host needs `--source` because it has no tree.
      `python3 tests/test_update.py` passes 13 checks against a temporary HOME and config root: not
      installed, a version difference, a real install checking clean, a hand-edited installed file
      caught under an unchanged version, `--check` changing no file size, a local bare-repository
      fast-forward landing the new version, a dirty tree and a diverged pull each leaving the install
      unrun, `--dry-run` pulling and installing nothing, and the three refusals. The live host caught
      its own drift with it (`owf update --check` reported `1 file(s) would change` after the
      dispatcher edit). `python3 tools/audit_surfaces.py` -> OK, 0 promised but absent.
      `bash tests/run.sh` -> 24 files, 303 Python checks; `node --test tests/*.test.mjs` -> 124 JS
      rules; `bin/owf verify` -> 105 rows.*

## Stage 10, The org engine: audit, chart, hire

**Resequenced to run FIRST.** G5 was reopened on 2026-12-11 and answered yes. The reason is
narrow: the bridge replaces the destructive half of the upstream audit (convert and delete), but
it never replaced the creative half, and the project is named after the company. Everything in
this stage runs on doctrine already imported and subagents already installed; it needs no probe.

What is ported is the audit's *judgment*, not its 36k lines of machinery. The upstream converter,
amender, canary and discharge queue stay out until a real need names them.

- [x] 10.1 `owf/data/org-config.md`, the shipped template, with the model and effort tables
      **removed** (one model, inherited). Departments, tiers, role shapes, and the project markers
      that identify a governed tree.
      *Evidence: `python3 tests/test_org_config.py` passes 16 checks: the six required sections,
      three tiers, five role shapes (Chief, Lead, IC, Mechanic, Orchestrator), both markers, no
      model ID, no model or effort assignment, no effort rung, no dash, no invisible Unicode, no
      `.claude` path, and the manifest and provenance rows. `bin/owf verify` reports 53 rows and
      OK. `bash install --user --dry-run` prints `would write .../skills/workforce/data/org-config.md`
      and writes nothing. The `workforce` flag was added to `install`, `FLAGS` and the manifest
      header together. Text scan: no MUST FIX row.*
- [x] 10.2 `owf/audit/survey.py`: read a project and report what would justify each role: languages
      and manifests, test and build commands actually present, existing skills and agents, docs and
      instruction files, git history size. Evidence, not inference.
      *Evidence: `python3 -m owf.audit.survey --root .` reports 151 files, four languages, the
      `tests/run.sh` runner as `bash tests/run.sh`, `AGENTS.md` at 37 lines, `README.md` at 96, and
      names every absent category. `python3 tests/test_audit_survey.py` passes 18 checks: a declared
      script is the command, a `tests/` directory with no runner invents none, `.censusignore`
      excludes and a dead pattern is named, skill discovery honors the same declaration, a
      subdirectory of a parent repository is reported as such, and the tree is byte-identical after
      a survey. Run against `~/lab/claude-workforce`: 4,577 declared fixture files excluded, its
      five skills still reported, and the same run caught the skill walk ignoring `.censusignore`
      before the fix. `bash tests/run.sh` -> 10 files green; `bin/owf verify` -> 67 rows. The module
      ships as `workforce` rows and `test_payload.py` now requires every file under `owf/audit/` to
      be declared.*
- [x] 10.3 `owf/audit/design.py` proposes 3 to 8 roles from that survey. Each proposal names the
      scope (IN/OUT), the work it owns, and the literal command its Verification will run. A role
      with no checker in the project is proposed with `Verification: none found` and a stated
      reason, never a plausible-looking command.
      *Evidence: `python3 -m owf.audit.design --root .` proposes Engineering, Quality and
      Documentation, each with scope IN/OUT and a verification; Engineering and Quality run
      `bash tests/run.sh`, Documentation says `none found` with its reason. `python3
      tests/test_audit_design.py` passes 17 checks: a bare project proposes none, a declared
      script is the literal check, a test directory without a runner is not a check, a
      plausible command is never invented, a command is a Mechanic not a hire, style files in a
      payload or reference area propose no Design role, `.claude` skills are named and not
      owned, a rich project lands inside the 3 to 8 range, and the tree is byte-identical after
      a design. `bash tests/run.sh` -> 11 files green; `bin/owf verify` -> 68 rows.*
- [x] 10.4 `owf audit`: review mode by default: prints the chart and writes nothing. `--execute`
      writes `.opencode/workforce/org-config.md` and `org-chart.md` (with a Mechanicals table and a
      dated header, per `references/org-chart-format.md`).
      *Evidence: `bin/owf audit --root <fixture>` prints the chart (dated header, departments,
      roles, Mechanicals) and leaves the tree byte-identical; `--execute` writes the config from
      the shipped template with `org-setup: configured`, `org-config-version: 0.1.0` and one row
      per department, then writes the chart under `.opencode/workforce/audit.json`. A second run
      reports the chart `same` and the config untouched; a config with a user note is not
      rewritten and the new Design department is named as drift; a hand-edited chart is a
      conflict and is not overwritten; `org-setup: declined` silences both modes; a bare project
      refuses to write an empty org. `python3 tests/test_audit_cli.py` passes 12 checks, including
      the `bin/owf` dispatcher and the no-`.claude` guard. `bash tests/run.sh` -> 12 files green;
      `bin/owf verify` -> 70 rows.*
- [x] 10.5 `owf/references/handbook.md`: the handbook template, ported from
      `workforce/references/handbook-templates.md` and `procedure-for-procedures.md`. Sections: Role,
      Scope, Directives, Chain of Command, Procedure, Verification, Guardrails, Exit criteria,
      Escalation, Probe, Reporting. Trigger and reference output shapes removed.
      *Evidence: `python3 tests/test_handbook.py` passes 23 checks: the eleven sections are present
      in order with no fourth, the cold-reader rule is stated, `## Chain of Command` encodes
      `subagent: deny`, Directives is a pointer with `(none bound)`, Verification names a literal
      Check or `none found` with `UNVERIFIED`, an unrun PASS and a vacuous check are forbidden, every
      guardrail carries NEVER/MUST NOT/STOP, no Claude frontmatter or model ID survives, the Caps
      defaults are 4, 5 and 154 authored body lines with the unmeasured one labelled, and the
      manifest and provenance rows resolve. `bash tests/run.sh` -> 13 files green; `bin/owf verify`
      -> 71 rows. Text scan on the new file: no MUST FIX row. **Amended in 10.6:** the first generated
      handbook carried a 71-line frontmatter, so the inherited ceiling is stated as the upstream's
      154 authored body lines, not the 172 total, which included 18 generated ORG lines this port
      does not have.*
- [x] 10.6 `owf hire <role>`: write `.opencode/agents/<role>.md`: the handbook as the system
      prompt, `mode: subagent`, and `permissions` derived from the role's Scope. A role that must not
      edit gets `edit: deny`; one that may spawn gets `subagent: allow`. Scope stops being prose.
      *Evidence: `bin/owf hire engineering --root <fixture>` writes the agent with `mode: subagent`,
      the eleven-section handbook body, `edit`/`write` allowed on `**/*.py` and `**/*.sh`, `tests/**`
      denied after the allow, and `subagent` denied. `owf hire documentation` writes
      `Verification: none found` with `UNVERIFIED`. A hand-edited agent is a conflict and is not
      overwritten; a second hire is `same`; a project with no executed audit, a declined config, or a
      slug not in the chart is refused. `python3 tests/test_audit_hire.py` passes 20 checks, including
      the read-only and spawning permission branches. The generated body is 114 lines, under the
      154-line authored ceiling. `bash tests/run.sh` -> 14 files green; `bin/owf verify` -> 72 rows.
      Text scan: no MUST FIX row. **Amended in 10.9:** the cold read watched the generated
      engineering agent get told by its own `## Reporting` to write under
      `.opencode/workforce/work/...` while the derived `.opencode/**` deny forbade exactly that, and
      the agent escaped through `shell`. `permissions()` now appends an `edit`/`write` allow for
      `.opencode/workforce/work/**` after the deny; `python3 tests/test_audit_hire.py` passes **21**
      checks, one of them asserting the carve-out follows the deny.*
- [x] 10.7 `/owf audit`, `/owf org`, `/owf hire` commands. `org` reads the chart back and reports
      drift between chart and files on disk (a role in the chart with no agent file, or the reverse).
      *Evidence: `owf/commands/owf.md` routes the three subcommands and says exit 1 means drift.
      `bin/owf org --root <fixture>` reports `drift none` with 3 chart roles and 3 agent files;
      deleting `quality.md` reports `chart lists quality, no agent file`; adding `sales.md` reports
      `agent sales has no chart role`; no chart exits 2; the command writes nothing.
      `python3 tests/test_audit_org.py` passes 11 checks, including the `bin/owf` dispatcher.
      `bash tests/run.sh` -> 15 files green; `bin/owf verify` -> 73 rows. Text scan: no MUST FIX
      row.*
- [x] 10.8 Verification lint, every generated handbook's Verification must name a literal command
      that exists in the project, or say `none found`. This is the rule the upstream learned by
      shipping `"Review the output for quality"` as a check.
      *Evidence: `bin/owf lint [--root DIR]` reads every `.opencode/agents/*.md`, finds its
      `## Verification`, and requires either `- Check: \`<command>\`` (executable on PATH, or a
      script that is a real file under the project, a `cd` target that exists, no placeholder, no
      wildcard, no escaping path) or `Verification: none found - <reason>`. On a 3-agent fixture it
      prints `agents 3 checked`, `ok` for engineering and quality on `bash tests/run.sh`, `ok` for
      documentation on `none found - no documentation check command was found ...`, `lint: OK`,
      exit 0. Replacing engineering's check with `Review the output for quality` prints
      `not on PATH: Review` and exits 1 with `lint: FAILED (1 finding(s))`; `bash missing.sh` prints
      `does not exist: missing.sh`, and the same command in a `- Regression:` line is the same
      finding; `cd nowhere && ...` prints `cd target does not exist: nowhere`; `<exact command>`
      prints `placeholder`; an empty backtick prints `no literal Check command`; stripping the
      reason off the documentation line prints `without the reason that justifies it`; a file with
      no `## Verification` prints `no ## Verification section`; a project with no agents prints
      `agents 0 checked` and exits 0; `--root` pointing at no directory exits 2. It writes nothing
      (snapshot before and after). `python3 tests/test_audit_lint.py` passes 17 checks, including
      the `bin/owf` dispatcher. `owf lint` is routed in `owf/commands/owf.md`; provenance row added
      to `owf/provenance.md`. `bash tests/run.sh` -> 16 files, 201 Python checks + 75 JS rules;
      `bin/owf verify` -> 74 rows. Text scan: `owf/commands/owf.md` has no MUST FIX row.*
- [x] 10.9 Cold read: `owf hire --probe <role>` runs the drafted handbook in a fresh subagent
      against one real ask and reports whether it could act. The handbook is accepted only if it
      could; the upstream's `handbook-cold-reader` idea, at one probe instead of a panel.
      *Evidence: the ask is the role's own `## Probe` task; `--ask` replaces it. A probe with no
      `## Probe`, a template placeholder task, a map-form `permissions` block (F13), a mode other
      than `subagent`, or no Scope IN is refused before a model is spent. The run is
      `opencode run --standalone --agent <role> --archived --format json` in a staged copy of the
      project, with a config copy holding `opencode.json` and `cli.json` and no plugin, so the
      probe turn is not docketed or juried and the project is never edited; `--in-place` opts out.
      Could act means a completed `read`/`grep`/`glob`/`edit`/`write`/`patch` reached a path in the
      role's Scope IN. Two weaker rules were measured and discarded: a bare tool call passed an
      agent that only explored, and exempting the report path passed one that wrote its `OUTPUT.md`
      through `shell`. Live on a throwaway project (`src/app.py`, `tests/run.sh`, `README.md`,
      audited and hired in place): engineering ->
      `tools read, shell, read, read, read, shell, shell, edit, shell, write, shell`, `wrote
      src/app.py`, reply `PASS`, `probe: could act`, exit 0, 21.2 s, cost 0, project unchanged;
      a hand-written `asker` whose Probe task says to ask -> reply `Which file should I modify?`,
      `probe: COULD NOT ACT: nothing it completed touched a path in Scope IN`, exit 1.
      **The first live probe found a real contradiction** between `## Reporting`
      (`.opencode/workforce/work/...`) and the derived `.opencode/**` deny, which the agent escaped
      through `shell`; `permissions()` was amended under 10.6. `python3 tests/test_audit_probe.py`
      passes 27 checks with a fake `opencode`, so the suite spends no model call.
      `python3 tests/probes/p10_cold_read.py` measures F12 and F13 live and writes
      `tests/probes/evidence/p10_cold_read.json`. F4 upgraded to MEASURED on the same run.
      `bash tests/run.sh` -> 17 files, 229 Python checks + 75 JS rules; `bin/owf verify` -> 75
      rows. Text scan: the added prose carries no MUST FIX row.*
- [x] 10.10 `owf roster`: one line per role with its chart status, written to the project.
      `owf ledger` stays out: it exists to record amendments nobody is making yet.
      *Evidence: the page is generated into the project at `.opencode/workforce/roster.md`, and
      the repo ships no static copy: every value on it is derived, so a template would be a
      dormant file. `owf roster --root <fixture>` prints `chart ... (3 role(s))`, one row per chart
      role with tier, department, check and spawn bit, and `roster: OK` at exit 0. Deleting
      `quality.md` makes that row `no agent file` and adds `- **ghost** `quality``; adding
      `sales.md` adds `orphan`; a map-form `permissions` block adds `unloadable` (F13); pointing
      engineering's Check at `bash tests/other.sh` prints `chart says `bash tests/run.sh`, the agent
      runs `bash tests/other.sh``. Every one of those is a row in the page, never an omission.
      `--write` prints `written`, a second run `same`, and a hand edit `conflict` with exit 1 and
      the file untouched; without the flag the tree is byte-identical before and after. The page
      opens with the auto-generated marker and closes with a `## Not claimed here` list: no stored
      probe state, no live-server check, no budget or lane table (Q3). `python3
      tests/test_audit_roster.py` passes 18 checks, including the `bin/owf` dispatcher.
      `bash tests/run.sh` -> 18 files, 247 Python checks + 75 JS rules; `bin/owf verify` -> 76
      rows. Text scan: the added prose carries no MUST FIX row.*
- [x] 10.11 Fixture `tests/fixtures/auditable-project/`, a tiny repo with a real test command.
      Test: `owf audit` proposes roles with that command in Verification; `--execute` writes the
      chart; `owf hire` writes agents whose permissions match their scope; a hand-edited agent is a
      conflict, not an overwrite; `owf org` reports drift after one file is deleted.
      *Evidence: the fixture is `README.md`, `src/greeter.py`, `tests/test_greeter.py` and
      `tests/run.sh`; `bash tests/run.sh` prints `fixture-check ok` and exits 0. `python3
      tests/test_audit_e2e.py` passes 10 checks, copying the fixture before each run: review exits
      0 and leaves no `.opencode/`; the chart lists engineering, quality and documentation with
      `bash tests/run.sh` in Verification; `--execute` writes the chart and the config; `hire
      engineering` writes `mode: subagent`, `**/*.py` allowed, `tests/**` denied after the allow,
      `subagent` denied, and `- Check: `bash tests/run.sh``; a hand-edited agent makes the next hire
      exit 1 with `was edited since the hire wrote it` and the bytes unchanged; deleting
      `quality.md` makes `owf org` print `chart lists quality, no agent file` at exit 1; a hand-made
      `sales.md` prints `agent sales has no chart role`; the roster names the ghost, writes its page,
      and returns to `roster: OK` once the role is re-hired; `owf lint` reports `agents 3 checked`
      and `lint: OK`; the whole sequence ends with `drift none`, a clean lint and
      `Findings: none.` on the page. `bash tests/run.sh` -> 19 files, 257 Python checks + 75 JS
      rules; `bin/owf verify` -> 76 rows. Text scan: no prose was added outside the fixture README,
      which carries no MUST FIX row.*
- [x] 10.12 `README.md` states the company in one paragraph, with the images already carried.
      *Evidence: the Stage 3 paragraph is replaced by "The company exists": `owf audit` proposes
      and `--execute` writes the chart, `owf hire` writes one agent per role with its handbook and
      its Scope as permissions, `owf hire --probe` runs it cold, `owf org` and `owf roster`
      reconcile, `owf lint` refuses a Verification nobody can run, and the senses runtime is on.
      The Current state table now reads "Stage 10 complete; 5.6, 5.8, 6.5 and the Stage 8 guards
      still open"; the Layout block lists `owf/audit/`, `owf/plugin/`, `owf/skills/`,
      `owf/agents/` and `owf/commands/`. The sixteen carried images are untouched (G4). Text scan:
      `wf-text-scan README.md` -> no MUST FIX row. **Stage 10 closes here.***

**What this stage does not include, and why:** amendment ledger, cure/defect loop, canaries,
discharge queue, split/retire transactions, calibration against recorded verdicts. Each is a
mechanism for maintaining a company over months. Building them before the first company exists
would repeat a mistake the source measured: a mechanism that ships unwired enforces nothing.

## Stage 11, Rule-level port reconciliation

**Goal:** make "carried" mean a mechanism exists, is bound to an implementation and a test, and
behaves like the source's. The defect this stage answers was found on 2026-12-12: the inventory
marked `wf-task-tag` CARRIED and the tracker ticked 5.6 and 5.10, while the issue ledger's
checklist, titles, `index.json`, agent states and display had been dropped inside the ported
file. `tools/audit_surfaces.py` counts files, so every sensor agreed with a false statement.

**Rule for this stage:** one row per source mechanism, in `plan/conversion-inventory.md`
§ Mechanism rows. A row may be `PORTED` only when it names the port symbol and a test that fails
when the mechanism is removed; `OPEN` rows carry the source line range and the defect.

- [x] 11.1 **`wf-task-tag`'s issue ledger** (`workforce/bin/wf-task-tag:970-4433`). Port by
      function, in the source's own names, with the source's docstring rationale as the comment.
      Order: the checklist file (`checklist_items`, `checklist_titles`, `checklist_title`), the
      words (`status_word`, `item_done`, `DONE_STATUSES`), the record (`close_issue`,
      `stamp_item`, `item_key`, `mark_item`, `reopen_issue`, `open_issues`, `current_issue`),
      the open (`add_issue`, `fallback_item`, `opens_issue`), the absorb (`absorb_items`,
      `carry_forward`, `untitled_issues`, `absorb_titles`, `carried_items`, `absorb_carried`),
      the labels (`working_label`, `see_label`, `shown_status`), the index (`refresh_index`,
      `earlier_sessions`, `carry_elsewhere`, `open_elsewhere`), the display (`start_checklist`,
      `checklist_display`, `sync_list`, `_show_checklist`, `checklist_head`, `earlier_lines`),
      the lifecycle (`track_message`, `judge_issue`, `close_finished`, `stale_empty`,
      `stale_notice`, `heal_empty`).
      *Progress on 2026-12-12: `owf/plugin/asks.js` carries the checklist file, the status words,
      the absorb (with the fallback rule and `continues` links), titles, carried rows,
      `index.json`, the index rows and the display render; `owf/plugin/issues.js` carries the
      open/absorb/closure half; the tool write to the checklist is absorbed and the prompt hook
      seeds the file. Tests: `tests/asks.test.mjs`, `tests/worklist.test.mjs`,
      `tests/issues.test.mjs`. `python3 tests/probes/p19_midturn_entry.py` measured F33: the
      display cannot ride an entry mid-turn, so the turn is told to print the file it wrote.
      Evidence of divergence: the juror's list on this date (kept below as the porting
      checklist). Since then: `track_message`, `judge_issue`/`close_finished`, the
      `stale_*`/`heal_empty` lifecycle, `current_issue`, the `agents` array and the `continues`
      field are ported; `repeat_of` folds on this host's tmux sender and body; `see_label` is
      rendered. What remains is in § Blocked on the host (a measured fact per row) or the
      wave-4 set gated on G5.*
      **Defect recorded 2026-12-12, user report, not yet fixed:** an instruction that points
      at a handoff becomes a standing work row of its own. `i1` in
      `.opencode/workforce/issues/ses_d94569324ffeVXcmc0ETPDlBnh.json` was opened at
      `2026-12-12T19:09:55Z` with the single item `continue from the last handoff`, and it is
      still there after the handoff's own entries were written as rows. OPENING THE ISSUE IS
      THE SOURCE'S BEHAVIOUR, not a port slip: `wf-task-tag:3489-3497` (`opens_issue`) makes a
      pick-up exempt from the twelve-word rule because the carried rows need a checklist to
      land in, and `owf/plugin/asks.js:86,111-118` carries that rule. The defect is that the
      POINTER ROW never closes: it duplicates every row the handoff carries and outlives the
      file it names. Fix in one sentence: the fallback item is not seeded, or is closed, when
      the checklist written this turn holds rows imported from a handoff or a plan. Test: a
      pick-up prompt whose file gains imported rows ends with no open pointer row, and a
      pick-up prompt whose handoff was already cleared keeps the pointer row.
      **Defect measured 2026-12-13 (work-list render):** another session's index rows go stale.
      `ses_d9407fc6` holds one open item each on `i30`, `i33` and `i37` in its issue ledger, while
      `issues/index.json` records `items_open: 0` for all three, so the work list rendered none of
      them. The index is refreshed for the session that writes; nothing re-reads a sleeping session's
      items. A reader that trusts `items_open` over the issue file inherits the gap.
      **FIXED 2026-12-13:** `closePointer` (`owf/plugin/asks.js`) closes the fallback row on
      the landing that brings real rows into the same issue, so the issue opens (the source's
      rule) and the pointer does not outlive it. Tested in `tests/asks.test.mjs`.
      **Amended 2026-12-13 (user direction): a written checklist APPENDS.** `absorbFile`
      keeps every existing row and takes the file's word only for the rows it names, so work
      added later cannot erase work that is still open. The source rebuilt the issue from the
      file, which is how a row vanished when a later message's file omitted it. Tests:
      `tests/asks.test.mjs` (a file that omits a row cannot erase it; a named row takes the
      file's word; rows append).
      **Amended 2026-12-13 (user direction): the cross-session half is REMOVED.**
      `earlier()`, the head clause that named other sessions, the `OPEN FROM EARLIER SESSIONS`
      block and both call sites are gone: another session's rows are no longer carried into a
      checklist or rendered in a list. The source's `earlier_sessions`, `carry_elsewhere` and
      `open_elsewhere` are a feature the user does not want, because two sessions working one
      list is how two writers reach one tree. `tests/asks.test.mjs` pins it: `carry()` returns
      this session's rows and nothing else.
      *Closed 2026-12-13: the ledger's functions are ported across `asks.js` and `issues.js`
      with their tests, the `blocked` status and `closePointers` landed today, and the rows that
      remain are the nine PARTIAL host facts, each named in § Blocked on the host. `tools/audit_rules.py`
      binds every PORTED row to a symbol and a test.*
- [x] 11.5 **The work-list continuation (user direction, 2026-12-12).** The source's rule is
      that "the asks checklist never blocks" (`wf-widen`, ef16aca). The user asked for the
      opposite here: a turn that ends with rows still open is sent one message naming them and
      told to continue. `owf/plugin/worklist-continue.js` carries the guard that makes it a loop
      rather than a runaway: only session-written rows count, `standing` never counts, a
      question or an offer is a handoff, a running child is named rather than waited on, and at
      most 25 continuations per user turn (`MAX_CONTINUES`; `worklist_continue` in the project
      config, or 0 to disable). The cap does not stop silently: it sends one message that puts
      the continue-or-stop choice to the user.
      *Evidence: `node --test tests/worklist-continue.test.mjs` -> 12 rules: the 7 guards, and
      5 on the stale-file defect measured here on 2026-12-12 (a row finished through a later
      message's carried list was still `open` in its own file, and the Stop scan read that file
      and sent a continuation for finished work). `liveItems` now takes the ledger's word for
      any ask the ledger has finished, and never reopens a row the file closed.*
- [x] 11.6 **The wave-4 set, G5 decided by the user on 2026-12-12.** Port the org engine's
      deferred scripts in size order, each with its mechanism rows in
      `owf/data/mechanisms.tsv`, its tests, and its CLI: `wf-ratchet` (273, done),
      `wf-skill-match` (416), `wf-passages` (833, done), `wf-org-chart` (925, done), `wf-ledger` (982, done),
      `wf-apply` (1,180, done), `wf-checkrun` (1,255, done), `wf-census` (1,275, done), `wf-companion` (1,426, done),
      `wf-stamp` (2,997, done), `wf-conform` (4,939, done). A script whose detectors depend on another
      wave-4 script lands with the detector as a parameter and the token as PARTIAL, never
      faked.
      *Evidence, eight landed on 2026-12-12: `wf-ratchet` -> `owf/audit/ratchet.py`,
      `owf ratchet` (7 rules); `wf-skill-match` -> `owf/audit/skill_match.py`,
      `owf skill-match` (12 rules); `wf-passages` -> `owf/audit/passages.py`,
      `owf passages` (19); `wf-org-chart` -> `owf/audit/org_chart.py`, `owf chart` (20, and
      the chart `chart.py` writes is read back by both readers); `wf-apply` ->
      `owf/audit/apply.py`, `owf apply` (9; the registry is a named OPEN row);
      `wf-census` -> `owf/audit/census.py`, `owf census` (10); `wf-checkrun` ->
      `owf/audit/checkrun.py`, `owf checkrun` (21); `wf-ledger` -> `owf/audit/ledger.py`
      (`tests/test_ledger_records.py`). `python3 tools/audit_rules.py` OK.*
      *Remaining: `wf-companion` (1,426, done), `wf-stamp` (2,997, done), `wf-conform` (4,939, done at `f5247ba`). `wf-settings-apply` (114 mechanisms) is DROP, decided before G5.*
      *Closed 2026-12-13: all eleven scripts are ported, `wf-conform` last (`f5247ba`), each with its
      tests; `wf-settings-apply` stays DROP by the decision recorded before G5.*
- [x] 11.8 **The jury loops the current turn until it passes** (user direction, 2026-12-12). The
      source's widen agent blocks one Stop and `stop_hook_active` ends it there; the user's
      requirement is the loop instead: the jury re-seats on the same turn after each
      continuation until it returns yes (or abstains, or a cap ends it), and the work list
      waits for the loop to settle. THE WIDEN IS WHAT MAKES THE LOOP WORTH PAYING FOR: each
      round carries the instruments that were here and untouched (`owf/plugin/instruments.js`)
      and the juror's note on where to look (`continuationReason`), so the round widens the
      turn rather than asking it again.
      Design: `state.juryRounds` counts the rounds of one turn, capped by `jury_rounds` in the
      project config (default 3, measured cost per round: median 110 s in `owf/references/cost.md`);
      `gateTurnEnded` skips the gate but not the jury when the continuation was the jury's; the
      storage key becomes per round (`gate.fired.<session>.<turn>.jury.<n>`) so the gate and the
      work list cannot double a round; the cap ends the loop with `source: jury-cap` and its
      reason named, never silently. Tests: a `no` re-seats; a `yes` lets the work list run; the
      cap stops and reports; the gate never runs on a jury continuation; a timeout does not
      consume a round (it judges nothing).
      *Landed 2026-12-13: `juryRounds` (`jury.js`, default 3, `OWF_JURY_ROUNDS` or
      `jury_rounds`) and the `jury-cap` flag with its reason; `continuationState`
      (`turn-end.js`) clears the continuation flag and advances `cycle`, which fixes the
      measured dead end where the jury skipped its own continuation and no round followed
      the first `no`. Tests: `tests/turn-end.test.mjs` (the continuation is gate-skipped and
      jury-judged; the round count survives) and `tests/jury.test.mjs` (the cap and its two
      dials). **Proven live 2026-12-13 by `tests/probes/p31_jury_loop.py`:** a stubbed juror returned
      `no` on a private server with `OWF_JURY_ROUNDS=2`; the run recorded 2 verdicts on ONE turn, a
      `source: jury` continuation, and a `jury-cap` flag reading "the jury did not pass after 2
      round(s)" — all four checks pass, evidence `tests/probes/evidence/p31_jury_loop.json`.*
- [x] 11.7 **The mutation guard (proposed by the 2026-12-12 review of 4576723).** Ship it as
      `tools/audit_mutations.py`: cut a throwaway worktree at `HEAD`, rename each PORTED row's
      symbol at its definition, run the row's own test file, and exit 1 on a survivor. It is a
      release check, not the every-commit suite, because it runs one test file per row, and
      `owf/commands/wrap.md` step 5 now runs it.
      *Evidence: `python3 tools/audit_mutations.py` -> 88 PORTED rows, 88 killed, 0 survivors,
      0 errors. `python3 tests/test_audit_mutations.py` -> 8 checks: the rename hits the
      definition once, keeps the file parseable, and a symbol it cannot find is an error rather
      than a silent pass. The three rows the hand review found are fixed and the audit rule that
      let them through is closed (commit f29e562).*
- [x] 11.2 **`wf-turn-budget`** (`workforce/bin/wf-turn-budget`, 1,373 lines). Marked
      CARRIED-runtime in the inventory and absent from the plugin. It owns the `handoff` agent
      state, so the port cannot claim the third state until this lands.
      *Closed 2026-12-13: the module exists (`owf/plugin/turn-budget.js`, 877 lines,
      `tests/turn-budget.test.mjs`), so the item's premise that it was absent was stale; its row is
      PARTIAL on the missing cap signal and child carrier, both host facts.*
- [x] 11.3 **Mechanism rows and the audit.** Add § Mechanism rows to
      `plan/conversion-inventory.md`; extend `tools/audit_surfaces.py` (or add `tools/audit_rules.py`)
      so a mechanism row marked PORTED without a code binding and a test fails the audit, and a
      file-level CARRIED row whose mechanism rows are OPEN is reported as such. A file may no
      longer be "carried" while its mechanisms are not.
      *Closed: `tools/audit_rules.py` refuses a PORTED row with no binding in the file's own
      declaration syntax and with no test that names it (`tests/test_audit_rules.py`); the ledger now
      holds 125 rows with 0 OPEN.*
- [x] 11.4 **The rest of the split files.** `wf-widen` (3,959) → gate/jury: check every named
      mechanism, not only the gate. `wf-chooser` (446) → forms: the host does 8.4, so the row is
      NOT-APPLICABLE with F31, and nothing else in the file may be silently dropped.
      *Progress 2026-12-12: the order at a turn end is now one rule in `owf/plugin/turn-end.js`
      (`turnEnd`), the promise then the gate then the **awaited** jury then the work list, because
      a `no` landing after the list started sent a second continuation into a working turn
      (`wf-widen:3063-3083`, I8; `tests/turn-end.test.mjs`, 8 rules). The block reason now carries
      the registry the source makes the whole deliverable (`wf-widen:603-627`, `2382-2419`):
      `owf/plugin/instruments.js` reads the agents and the skills off the machine at the turn end
      (the host's own `ctx.skill.list`, F21, for skills) and subtracts what the turn spent, and
      both voices end with "On this machine, unused" naming them by name, or keep their own
      sentence when there is nothing to name (`tests/instruments.test.mjs`, 9 rules; the reason
      tests in `gate.test.mjs` and `jury.test.mjs`). Three mechanism rows: `instruments`,
      `widen_reason`, `stop block order`. What remains is the subagent half, on F37.
      *Added 2026-12-13: the juror is told that an output of `(none)` is a gap to read, never
      proof nothing ran (`composePrompt`), because a measured turn failed on exactly that. The
      turn number stays one user message by design; `state.cycle` counts the rounds.*
      *Added 2026-12-13 (user, i17): the source's per-turn `WIDEN` line is ported as
      `owf/plugin/widenline.js` (`describe`, row `widen line`): what kind of claim, which
      channels it needed, which opened, whether the turn was sampled, said once in the turn
      after, after the work list. It carries no count, because the decision is a missing
      channel, not a score.*

      *Closed 2026-12-13: the turn-end order, the instruments registry, the widen line and the jury
      loop all landed from the widen split; what remains is the subagent half, PARTIAL on F37.*
## Stage 12, The outage of 2026-12-13 to 2026-12-21, and OpenCode v2.6.6

**Goal:** the plugin runs in a project with more than one session, on the host that is installed.

- [x] 12.1 The prompt hook threw in every project whose index held a second session, from 8f49326
      on: `const path = path.join(...)` in `refreshIndex`. No turn was recorded, gated or judged.
      *Evidence: `issues/index.json` here stopped at 2026-12-13T11:58:57Z; `p44_stub_host.py` fails
      on ebe161c and passes now.*
- [x] 12.2 Replies were read in a shape the host never sends (F44), so the promise, ASKS, plan and
      hand-off checks were silent. The test's fake host had the same wrong shape.
      *Evidence: `tests/plugin-gate.test.mjs`, "a reply that asks the user a question is not
      continued".*
- [x] 12.3 v2.6.6 runs subagents in the background (F46); a row now closes on the child's own end
      event. Turn ends from other projects are ignored (F47), and mid-turn notes no longer change
      the system prompt (F45).
- [x] 12.4 Every probe re-run on v2.6.6 with a scripted model. F28, F36, F37 and F38 corrected.
      *Evidence: `tests/probes/evidence/scripted_v2.6.6.json`.*
- [x] 12.5 Ten provenance rows re-pinned to `a46518fc`; the reopen rule carried.
      *Evidence: `owf checksums` OK; `owf/provenance.md` § The re-pin of 2026-12-21.*
- [x] 12.6 The subagent half of the widening. Nothing was missing from the code: since v2.6.6 a
      child sends its own end event (F46), so the gate already ran for it, and nobody had checked.
      *Evidence: P50 `child_order_is_gated`: a child that answered a "how many" order with no
      evidence was continued once.*
- [x] 12.7 The live tier (`bash tests/e2e/run.sh`) with a real model on v2.6.6. It shares the
      machine's one local model, so it runs when no session is using it.
      *Evidence: 2026-12-25 `bash tests/e2e/run.sh` -> `15 passed, 0 failed`, recorded in
      `tests/e2e/last-run.log` on the selected session model; the local Krull endpoint on
      `localhost:4000` was not running. The first run caught P11's unmet isolation of the
      installed plugin (fixed in `tests/probes/p11_directives.py`) and one transient P18
      model-compliance miss; the rerun passed all 15.*

**The facts as they stood on v2.4.6**, kept because gates were built on them:

| ID | Then |
|---|---|
| F28 | the hand-back arrived in the spawn's own `execute.after` event, so a spawn opened and closed in one turn |
| F36 | a child ended with no `session.execution.succeeded`; its end was the spawn result |
| F37 | a marker added to the child's second request was not seen by the child |
| F38 | an observation, never probed: a running server kept the plugin code it started with |

## Stage 13, Catching up with claude-workforce 1.118.0 to 1.122.1

**Goal:** the eight upstream releases after 1.110.0 are each carried, or recorded as not carried
with a reason. Opened 2026-12-23 on the user's go-ahead, after a dry evaluation.

- [x] 13.1 The pre-call facts, measured with every field logged (F48). The old reading, that the
      permission event carries `action` and `resources` only, came from probes that logged only
      those. *Evidence: P49, 11 of 11.*
- [x] 13.2 `wf-dispatch-guard` and `wf-heavy`: `owf/plugin/precall.js` and `owf/bin/wf-heavy`. The
      queue uses the source's own lane, so OpenCode and Claude Code jobs wait for each other. A
      project turns either off with `"precall": false` or `"heavy": false`.
      *Evidence: P50, `tests/precall.test.mjs`, `tests/test_heavy.py`.*
- [x] 13.3 `turn-budget.js` is wired. It had been 877 lines nothing imported; what the host now
      counts itself is gone from it. *Evidence: P50, a child with `steps: 6` warned, marked
      `handoff` and resumed.*
- [x] 13.4 Six generic agents (no model or effort field), the `app-demo` skill, whose page is a
      local file because this host publishes nothing, and the handbook length target. The install
      no longer overwrites an agent file the user wrote or edited.
      *Evidence: `tests/test_install.py`, `tests/test_payload.py`, `tests/test_conform.py`; F51.*
- [x] 13.5 `owf checksums` names every upstream file that changed and has neither a provenance row
      nor a recorded decision, and `owf hooks` names a plugin module nothing imports. Both were the
      reason this stage was needed. *Evidence: `tests/test_wave4.py`; `owf checksums` OK on
      2026-12-25: 84 rows, 84 checked, 0 stale, 0 unreviewed at `febaa8f0` (1.122.1).*
- [ ] 13.6 Three PARTIAL rows can go further on F48 and were left as they are: `wf-webfetch-guard`
      could refuse, `wf-bash-stdin` and `wf-code-origin` could say their piece in a refusal. Each
      changes what a session may do, so each is a decision and not a port. **Still open, waiting
      on the user's decision.**
- [ ] 13.7 `wf-cpu-share`. It pins each session's own process tree, and here one server runs every
      session, so it needs another design. **Still open, waiting on a per-shell design.**
- [x] 13.8 Browser jobs that hold the graphics chip (asked for by the user, 2026-12-23; source
      1.120.0). The detector is the source's. The report comes from the plugin, which lives in the
      server and need not wait for a message or a shell call, and every background command gets a
      `wf-heavy --watch`. *Evidence: P51, 6 of 6, with a line set below zero; no graphics load was
      made, so a loaded chip has not been seen here or at source.*
- [x] 13.9 A generic agent the user deleted stays deleted. The install record keeps a `declined` row
      with no destination, `owf verify` calls it left out and not missing, and
      `install --restore-agents` brings it back. The juror and the evaluators still come back,
      because other parts call them by name. *Evidence: `tests/test_install.py`.*
- [x] 13.10 The detector from claude-workforce 1.120.1: a folder the script works out for itself, a
      constant holding the whole path, shell scripts the command runs, and a comment whose
      apostrophe hid the commands after it. *Evidence: `tests/test_heavy.py`; the port and the
      source gave the same answer on all 33 of the source's detector cases.*
- [x] 13.11 A handoff pick-up shows one row per thing. The writer splits the work into `items.json`
      (version 1, the shape agreed with claude-workforce on 2026-12-24) and `owf handoff load`
      copies it onto the list. Found by running it, and fixed with it: a list written by a shell
      command was never shown, one agent on one row marked every row as its work, a running agent
      read "did not hand back", and a peer's message was listed with its transport header.
      *Evidence: P52, 6 of 6; `tests/test_handoff.py`; `tests/peer-rows.test.mjs`.*
- [ ] 13.12 Whether a real model splits a bundle well when it WRITES `items.json`. P52 is scripted, so
      it says nothing about that. Goes with 12.7. **Still open: the live tier (12.7) passes, but no
      real-model probe has yet asked a model to write a bundle into `items.json`.**
- [x] 13.13 Compared with claude-workforce 1.121.0, which loads `tests/fixtures/handoff-bundled`
      unchanged. Taken from it: `render` names every open row no entry covers, a repeated title and
      a resume line that needs the old session are refused, the rows are loaded before the handoff
      is marked, and a replaced row closes in the session it belongs to.
      *Evidence: P52, 7 of 7; `tests/test_handoff.py`; `owf/provenance.md` § The re-pin of 2026-12-24.*
- [x] 13.14 The heat stop of claude-workforce 1.122.0 (the user's choice, 2026-12-24: the heat stop
      only). Claude Code can keep one more place in the shared queue for one session's browser runs.
      While it is held, a job here starts only as the second of two at most, and only below 80 C.
      The place was in use on this machine when this was written. *Evidence: `tests/test_heavy.py`,
      with fake sensors and a private lane; a hot computer has not been tried.*
- [ ] 13.15 The place itself for an OpenCode session. The source names the session by its tmux pane,
      and one server runs every session here, so it needs another way to say which. Not asked for.
      **Still open, not asked for.**
- [x] 13.16 The Work list lost requests (reported by claude-workforce, 2026-12-27, before its own fix
      was released). A typed message under twelve words opened no issue; the next message marked an
      unsplit one `superseded`; a returning agent or a pick-up closed one; the record cut open issues
      past forty; the index counted an unsplit message as zero; one handoff entry could close any
      number of rows. Now only the user or the session closes a typed request. The source's limit of
      200 items never existed here. *Evidence: `tests/asks.test.mjs`, `tests/issues.test.mjs`,
      `tests/plugin-asks.test.mjs`, `tests/worklist-continue.test.mjs`, `tests/test_handoff.py`, each
      new case failing on `0a00cb1`. Not yet tried in a live session, and not released.*
- [x] 13.17 `/wrap` publishes (the user's direction, 2026-12-27: a wrap "that not only makes sure
      everything is committed but that a new version is pushed online and released"). It commits
      first, runs the suites before any version is written, asks its one question with the publishing
      named in it, then pushes, tags and creates the GitHub release. This replaces "the push and the
      tag are the user's gestures"; the source's own `wrap` still stops at the tag. *Evidence:
      `tests/test_release.py`. No release has been published with it yet.*

## Blocked on the host

Each row is re-checked against the current config schema or docs before it is believed: the
check quotes the key and its offset, and corrects the row when the doc disagrees with the note
(2026-12-13: `maxTurns` was `agents[].steps`; the pre-call carrier was settled ABSENT by the
plugin docs' `execute.before` line). Every row below is a mechanism the source ships and this port cannot finish as written, because
an OpenCode measurement says the surface it needs does not exist or does not act. None is
silently open: each names the fact and the trigger that would unblock it.

| Mechanism | State | The measured host fact | What unblocks it |
|---|---|---|---|
| `continued_issue` | NOT-APPLICABLE | this host's tmux peer transport carries the sender (`from=`) and no pointer or original-message id | a measured pointer field in the peer envelope |
| `wf-code-origin` | PARTIAL | the report is delivered on the next request (F35), after the edit, not before it | a measured pre-call context carrier | **Cited 2026-12-13:** the server plugin docs' `execute.before` is *"Inspect or replace tool input before execution"* (`https://opencode.ai/docs/build/plugins/server`, offset 68024), input only, with a deny as the sole pre-call lever; no context reaches the model before the call. |
| `wf-bash-stdin` | PARTIAL | the warning is delivered after the call (F35), not before it | the same pre-call carrier | **Cited 2026-12-13:** the server plugin docs' `execute.before` is *"Inspect or replace tool input before execution"* (`https://opencode.ai/docs/build/plugins/server`, offset 68024), input only, with a deny as the sole pre-call lever; no context reaches the model before the call. |
| `wf-webfetch-guard` | PARTIAL | **Cited 2026-12-13:** the permissions doc lists `webfetch` with the requested URL as the resource and says a deny blocks the action (`https://opencode.ai/docs/permissions/`, offsets 1010 and 3286); P23 and P24 measured the opposite on this host. | a measured enforcing layer for `webfetch` |
| `repeat_of` | PARTIAL | **Researched 2026-12-13 (P31 report):** `session.prompt` takes a client `id` and is idempotent ("Sending the same ID again returns the original item"), the prompt hook receives `messageID`, and `session.inbox.enqueued/delivered` name an `inboxID`. | the peer posts with its own id and folds on `messageID` |
| `wf-heal` (audit-due line) | NOT-APPLICABLE | `wf-due` is DROP in the inventory: there is no convert-then-audit cadence here | none: the mechanism is not needed |
| `wf-artifact-style` | NOT-APPLICABLE | this host has no Artifact tool and no Docs connector (F31 tool catalog) | an Artifact or Docs tool on the host |
| `wf-chooser` | NOT-APPLICABLE | a parking turn does not end, so `Stop` never fires (F27); the host's question tool creates the wait (F31) | none: the mechanism is needless here |
| `wf-apply canary runner` | PARTIAL | **Researched 2026-12-13 (P31 report):** the child's own session events reach `ctx.event.subscribe`, and the model id is `session.step.started.data.model`; it is NOT in `run --format json`, whose `step_finish` carries `{reason, snapshot, cost, tokens}`. | the port takes the model from the step event |
| `wf-org-chart release half` | PARTIAL | the reader (`owf/audit/release.py`) and the detail-block writer now put the line on the chart, and `owf roster` shows the same state; `.spawn` edges and `released` events are still written by no ported surface, and `owf audit --execute` does not chain `owf chart --execute`, so an audited chart gains its blocks on the next `owf chart` run | a `.spawn`/`released` writer and the audit-to-chart chain |

## Wave 4: closed item by item

The inventory left ~36k upstream lines `DEFER`red to wave 4. "Deferred" is not a disposition
forever: each row below is now **CARRIED**, **NOT-APPLICABLE** with its host fact, or **OPEN**
with a named trigger. No row is left as "not yet looked at".

| Item | Disposition | Where it lives, or the fact that drops it |
|---|---|---|
| `checksums` | **CARRIED** | `owf checksums` (`owf/audit/checksums.py`): re-hashes every provenance row against the pinned source, checks each carried file exists. A ticket-only row is counted apart. No upstream checkout means `UNCHECKED`, never a pass |
| `preflight` | **CARRIED** | `owf preflight`: invalid JSON, the map-form `permissions` block the host drops (F13), a skill directory with no `SKILL.md`, a chart with no marker |
| `hooks` | **CARRIED** | `owf hooks`: every plugin file and its registered hook points, including the file that registers none |
| `retire` | **CARRIED** | `owf retire <role>`: removes the agent and the chart row, both only while the ownership record matches (I4). A hand edit is a conflict, not a delete |
| `intent-router` | **CARRIED** | `owf/commands/owf.md` routes by prefix; the routing table is the router |
| `model-map` | **NOT-APPLICABLE** | one model, inherited (Q3). There is no lane to map |
| `principles` | **NOT-APPLICABLE** | the operative rules are the hard invariants and each handbook's Guardrails; a second imported copy would be a catalog nothing cites |
| `backup` / `restore` / `rollback` | **NOT-APPLICABLE** | the bridge never mutates; `audit` and `hire` write under `.opencode/` with a conflict check, and the project's git is the rollback |
| `wf-org-sync`'s write half | **NOT-APPLICABLE** | the chart is generated by `owf audit` and the agents by `owf hire`; `owf org` reads drift. A third writer would disagree with both |
| amend / defect | **OPEN** (trigger: the first amendment or defect someone actually records) | a ledger with no entries would be dormant; `owf issues` already keeps asks alive |
| discharge / sweep / disband | **OPEN** (trigger: the first company whose work leaves a role) | needs a hire history that outlives one session |
| split / review | **OPEN** (trigger: a role whose Scope spans two owners, or a recorded review cadence) | `owf hire` one role at a time covers the hire half |
| recruiter / staging doctrine | **OPEN** (trigger: designing a role from a description rather than from survey evidence) | the survey and design modules are the observed half |
| `doctrine-auditor` | **CARRIED** | `owf/agents/doctrine-auditor.md`, read-only, output format preserved |
| `handbook-cold-reader` | **NOT-APPLICABLE** | `owf hire --probe` runs the handbook cold against a real ask (10.9); a separate reader would duplicate it |
| `provenance-analyst` | **NOT-APPLICABLE** | `owf checksums` and the provenance rows do the re-read |
| `headcount-skeptic` | **NOT-APPLICABLE** | `owf roster` names ghosts and orphans; `owf lint` refuses a Verification nobody can run |
| `content-classifier` | **OPEN** (trigger: an audit panel that reads third-party content) | it classifies content for conversion, which the bridge does not do |
| `conversion-auditor` | **NOT-APPLICABLE** | the bridge converts nothing, so there is no conversion to audit |

---

## The e2e suite (2026-12-12, after 0.3.0)

The unit suites prove the rules; the probes prove the host facts one at a time; neither is a
suite a change can be run against. `tests/e2e/` is that suite, built on e2e-proof-mcp's
methodology, with the scaffold written to `/tmp` and only driver-neutral files brought into the
repo: the scaffold writes `.claude/skills/`, and I1 forbids a byte there.

- **Fast tier** (`bash tests/e2e/run.sh`): five cases, 110 checks, no model call. Install and the
  installed verify, update against a git-less copy of the tree (the real command refuses a
  checkout with uncommitted changes, which the suite always is while it runs), release in a
  throwaway git repo, the bridge with a before/after digest of the Claude tree, the whole org
  sequence including retire and its two refusals, and preflight/checksums/hooks/surfaces.
- **Live tier** (`--live`): the 12 probes that drive a real `opencode serve`, run through the
  suite's own adapter. A probe with no `opencode` on PATH is `SKIPPED`; a `--live` run where
  every live check skipped exits 3, so a green run never means "nothing ran".
- **Inventory**: `e2e-features.json` places every test file, every probe and the suite's own
  files under an area and a feature. `suite_select` reads it (34 tests selected for the
  worktree change that added the suite); the scaffold's `inventory.mjs check` exits 0.
- **One product change came out of wiring it**: `p17` returned 1 on a run whose two facts held
  (the parked turn never ended, the host created the question form) because it also required a
  context event that a parked turn does not emit. Its exit now follows the facts it exists to
  establish.

## Files this plan will create

Stage 1: `README.md`, `LICENSE`, `.gitignore`, `manifest.txt`, `VERSION`,
`owf/platform.md`, `owf/provenance.md`, `bin/owf`, `tests/run.sh`.
Stage 2: `owf/skills/**`, `owf/agents/**`, `owf/commands/**`, `install`, `install.ps1`,
`tests/test_manifest.py`, `tests/test_payload.sh`.
Stage 3: `owf/bridge/*.py`, `bin/owf bridge`, `tests/fixtures/claude-project/**`,
`tests/test_bridge.py`.
Stage 4: `owf/platform.md`, `tests/probes/p1..p8.*`.
Stage 5: `owf/plugin/index.ts`, `owf/plugin/classify.ts`, `owf/plugin/ledger.ts`,
`owf/plugin/issues.ts`, `owf/plugin/asks.js`, `owf/data/task-kinds.json`,
`owf/data/thresholds.json`, `owf/data/mechanisms.tsv`, `tools/extract_task_kinds.py`,
`tools/audit_rules.py`, `tests/test_classify.py`, `tests/asks.test.mjs`.
Stage 6: `owf/plugin/gate.ts`, `tests/test_gate.py`.
Stage 7: `owf/plugin/jury.js`, `owf/plugin/seating.js`, `owf/references/juror-prompt.md`,
`owf/references/cost.md`, `tests/test_jury.sh`, `tests/jury.test.mjs`,
`tests/seating.test.mjs`, `tests/probes/p7b_jury.mjs`.
Stage 8: `owf/plugin/{directives,heal,dispatch,chooser,timezone}.ts`, `tests/test_guards.py`.
Stage 9: `README.md`, `COMMANDS.md`, `owf/references/**`, `changes/**`, `bin/owf release`.
Stage 10: `owf/audit/{survey,design,chart,cli,hire,org}.py`, `owf audit|hire|org`,
`owf/references/handbook.md`, `.opencode/workforce/roster.md` (generated per project),
`tests/fixtures/auditable-project/**`.

## Verification

Per stage, by command:

| Stage | Command | Passes when |
|---|---|---|
| 2 | `bash install --dry-run` then `bash install --user` | every manifest row written; `owf verify` clean |
| 2 | `opencode api get /api/agent` | both subagents listed with permissions |
| 2 | `grep -rn '\.claude' owf/ install` | allowlist only |
| 3 | `owf bridge --execute` in the fixture, then `git diff --exit-code -- .claude CLAUDE.md` | no diff |
| 4 | `tests/probes/run.sh` | eight facts recorded with evidence paths |
| 5 | `python3 tests/test_classify.py` | parity with the Python source on the fixture set |
| 6 | `tests/test_gate.py` | one block, one continuation, no second |
| 7 | `tests/test_jury.sh` | verdict with reason; abstain never counted as yes |
| 9 | `tests/run.sh` | whole suite green |
| 10 | `python3 -m owf.audit.survey --root <project>` | every category names its evidence; an absence is named, not omitted |
| 10 | `python3 -m owf.audit.design --root <project>` | every role names a literal check or says none found; no role is padded |
| 10 | `bin/owf audit`, then `--execute`, in the fixture | review writes nothing; execute writes the two files once |
| 10 | `python3 tests/test_handbook.py` | fixed section order; every check and guardrail is literal |
| 10 | `bin/owf hire <role>` in the fixture | the agent body is the handbook; permissions match the Scope |
| 10 | `bin/owf org` in the fixture | `drift none` clean; both directions are named |

## Open questions

1. **Skill IDs: bare or prefixed?** Bare (`text-eval`) overrides a `~/.claude/skills` copy by ID
   for OpenCode only, giving one advertised skill. Prefixed (`owf-text-eval`) coexists and
   duplicates the catalog. **Recommend bare**, with `--prefix` available.
2. **State directory.** `.opencode/workforce/` mirrors the upstream and sits with the rest of the
   host's config. `.owf/` is shorter and host-neutral. **Recommend `.opencode/workforce/`** so a
   reader finds every OpenCode artifact in one place.
3. **Model lanes, resolved 2026-12-11: there are none.** This install runs one model at a time
   (the user's choice: a local model, one loaded), so a lane table would be a second source of
   truth for a fact the session already holds. Every agent, skill, and command inherits the
   session's model; `owf doctor` reports what that is. `wf-model-lanes` does not come across, and
   the upstream's `org-config.template.md` lane table (`org-config.template.md:37-40`) is dropped
   with it. Nothing may reintroduce a `model:` or `effort:` field without reopening this row.
4. **Jury default.** On is expensive and unmeasured here; off is safe but the product's promise
   is the jury. **Recommend off in 0.1.0**, on by default at 0.2.0 after Stage 7.8's cost page.
5. **Version.** 0.1.0 matches the Codex port's honesty about completeness.
6. **Upstream pin.** Vendor `upstream/claude-workforce/` at `9f97ce96` for provenance and fixture
   replay, or a submodule. **Recommend vendor** so a clone builds without network.
7. **Destructive takeover.** The upstream's convert-and-delete audit has no place here.
   **Recommend not building it at all**; a project that wants it can run the Claude edition once.

## Risks

| Risk | If it is wrong | Mitigation |
|---|---|---|
| P4 fails: synthetic on idle does not continue the turn | The gate cannot block; the product loses its strongest claim | G1 fallback: carry the flag to the next prompt, report it in the reply. Ship the ledger and jury regardless. |
| Nested juror run re-enters the plugin | Infinite recursion, runaway cost | I6 agent-id guard (F11) plus a hard cap on nested runs per session. |
| Imported prose asserts Claude tools | The model calls a tool that does not exist | 2.2 edit pass, provenance row per file, and a grep gate in `tests/test_manifest.py`. |
| OpenCode V2 plugin API changes | The runtime stops loading after an upgrade | Pin the supported version in `owf/platform.md`; `owf doctor` refuses an unmeasured major. |
| Duplicate skill IDs | Two catalogs advertised, model picks either | Bare IDs (Q1) and the duplicate check in 2.7. |
| The 21k-line doctrine overstates host guarantees | A shipped rule is false on OpenCode | Import only what the runtime cites, each with a provenance row and a re-verification note. |
| Jury cost per turn | The gate becomes the tax it was meant to avoid | Sample default, cost page, G3. |
| Bridge overwrites a user's OpenCode agent | Lost work | I4 ownership record; conflicts reported. |

## Unverified

- Whether an idle-time `session.synthetic` starts a turn, **P4**.
- Whether `tool.execute.before` can abort a call (permission hooks are the documented path) -
  **P3**.
- Whether `session.execution.succeeded` fires for a subagent's own end, and how to tell it
  from the main session's, Stage 6.5. P4 measured two main-session turns with two events.
- Whether `shell` results expose an exit code to `execute.after`, **P2**.
- Whether a nested `opencode run` loads global plugins, **P7**.
- Juror latency and token cost on this machine, **7.8**.
- The upstream corpora (`wf-chooser:43-50`, 1,537 transcripts; `senses.md` measurements) were
  measured on Claude Code traffic, not OpenCode traffic. Their thresholds are inherited, not
  re-measured here; Stage 5.3's parity test covers the classifier, not the false-positive rate.
