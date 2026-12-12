# Platform Facts: OpenCode

Everything in this project rests on how OpenCode actually behaves. This file records what is
**MEASURED** and what is merely **DOCUMENTED**, and never lets the two blur. A fact that has not
been measured may be written here as DOCUMENTED, and a DOCUMENTED fact may not gate anything
(invariant I7, `plan/opencode-workforce.md`).

These are properties of a moving harness, not laws. OpenCode changes; a fact measured on 2.4.6 is
a fact about 2.4.6.

## Header: the constants, stated once

```
MEASURED-ON:  OpenCode v2.4.6
MEASURED-AT:  2026-12-11
PYTHON-FLOOR: 3.6        <- oldest python3 every shipped script must run on
```

**`PYTHON-FLOOR` is inherited, not re-measured here, and it is deliberately conservative.** It is
the floor `claude-workforce` holds and states its reason for: RHEL 8's system `python3` is 3.6 and
RHEL 8 is supported to 2029, where three 3.7+ calls in shipped scripts cost two crashes and one
check that quietly stopped working (`claude-workforce/workforce/references/platform.md:14-19`).
This host runs 3.14.10, so nothing here would notice a 3.7 feature until it reached a RHEL 8 box.
Raising the floor is a one-line edit here plus a test on the oldest supported host.

`MEASURED-ON` and `MEASURED-AT` name the version the admitted facts came from. A fact enters only
with the probe or command that produced it. The first three were admitted during Stage 2, because
the payload could not be proven without them.

## Facts

| ID | Claim | State | Evidence | Gates |
|---|---|---|---|---|
| F1 | An agent definition at `~/.config/opencode/agents/<name>.md` with `mode: subagent` is listed by the running server as a subagent | MEASURED | `opencode api get /api/agent` → `code-design-advisor`, `deadcode-gardener`, `owf-juror`, each `mode: subagent`, after `install --user` on 2026-12-11 | 2.9 |
| F2 | A skill installed at `~/.config/opencode/skills/<id>/` replaces a `~/.claude/skills/<id>/` copy of the same ID in the live session, without a restart | MEASURED | Recorded 2026-12-11. After `install --user`, the session reported `handoff`, `reconcile-memory` and `timezone` "changed … replaces the previously listed skill with the same ID" | Q1, 2.2 |
| F3 | `opencode service set` restarts the background service and interrupts an in-flight tool call | MEASURED | Recorded 2026-12-11. `opencode service set env OWF_PROBE_TZ probe-value` returned `Tool execution interrupted`; the server restarted; `opencode service get env` returned `{}` afterwards | timezone skill, 8.5 |
| F4 | A permission list that denies `*` first and then allows `read`, `grep`, `glob`, `shell` leaves the agent able to read and to run a shell command | MEASURED | `python3 tests/probes/p10_cold_read.py` on 2026-12-11, v2.4.6: a project agent with exactly that ordered list completed a `read` (evidence `tests/probes/evidence/p10_cold_read.json`); F11's juror ran a shell under the same shape. Upgraded from DOCUMENTED by 10.9 | 2.3, 10.9 |
| F5 | Appending to `event.prompt.text` in `ctx.session.hook("prompt", …)` reaches the model: the edit is in the outgoing `context` hook's user message and in the persisted user message, and a control turn without the append has neither | MEASURED | `python3 tests/probes/p1_prompt.py` on 2026-12-11, v2.4.6: `prompt-append` and `prompt-control` both pass; evidence `tests/probes/evidence/p1_prompt.json` | 5.2 |
| F6 | A command submitted through `/api/session/{id}/command` runs the prompt hook, and the hook sees the expanded command body rather than the `/name` text; an append there survives expansion into the model call | MEASURED | Same probe, `command-append`: the hook's `before` is the command body, `after` adds the codeword, and the persisted user message and outgoing context both carry it | 5.2 |
| F7 | `ctx.tool.hook("execute.before")` and `("execute.after")` fire once each per tool call. The event carries `sessionID`, `messageID`, `id`, `agent`, `codemode`, `tool`, and `input`; `after` adds `status` and `result` (`content`, `metadata`, `output`). A nonzero shell exit is still `status: "completed"` with `result.metadata.exit` and `result.output.exitCode` set; a failed read is `status: "error"` with `error.message` set | MEASURED | `python3 tests/probes/p2_tool.py` on 2026-12-11, v2.4.6: shell-ok, read-ok, shell-fail (`exit 7` in metadata and output) and read-fail (`status: error`) all pass; evidence `tests/probes/evidence/p2_tool.json` | 5.5, 6.1 |
| F8 | A local plugin directory at `~/.config/opencode/plugins/owf/` with a `package.json` (`exports: "./index.js"`) loads in the running server; its prompt and tool hooks append JSONL to `<project>/.opencode/workforce/ledger/<sessionID>.jsonl`, and `bin/owf ledger` reads that file | MEASURED | Installed 2026-12-11; the server log records `loading plugin id=.../plugins/owf`; after one shell call the session file existed with `taste` and `touch`; `python3 tests/probes/p5_ledger.py` passes in a throwaway project (one turn, two tools, no file content copied) | 5.5, 5.6, 5.7 |
| F9 | **The turn-end event is `session.execution.succeeded`, not `session.idle`.** On v2.4.6 a plugin's `ctx.event.subscribe` delivered `session.execution.started/succeeded`, `session.step.*`, `session.text.*` and `session.inbox.*`; `session.idle` and `session.status` never arrived, although the transcript carries an `idle` message. `ctx.session.synthetic` starts a turn: the second marker was answered, the prompt hook did not run for it, and two turns produced two `execution.succeeded` events with one synthetic | MEASURED | `python3 tests/probes/p4_idle.py` on 2026-12-11, v2.4.6: idles=2, synthetics=1, prompt_hooks=1, second_marker=1; evidence `tests/probes/evidence/p4_idle.json` | 6.1, 6.2 |
| F10 | At `session.execution.succeeded`, `ctx.session.context({sessionID})` returns the turn's messages, including the final assistant text and one `tool` part per call with `name`, `state.status`, `state.input` and `state.output`. The gate and jury can read the reply and the calls from the session's own record | MEASURED | `python3 tests/probes/p5_context.py` on 2026-12-11, v2.4.6: 4 messages, tool parts `read` and `shell`, both `completed` with input, reply text `P5-DONE` present; evidence `tests/probes/evidence/p5_context.json` | 6.1, 7.1 |
| F11 | `opencode run --agent owf-juror --archived --format json` runs the read-only juror, exits 0, and prints a JSON stream whose text event carries `ok: \| no \| abstain`, `reason:` and `notes:`. The plugin writes no ledger for that session because the session's agent is `owf-juror`. **`OWF_NESTED=1` in the client does not reach a shared server's plugin process**, so the agent id is the guard that holds | MEASURED | `python3 tests/probes/p7_nested.py` on 2026-12-11, v2.4.6: exit 0, tool `shell`, verdict `ok: no` with a reason, README unchanged, no ledger file; evidence `tests/probes/evidence/p7_nested.json` | 7.2 |
| F12 | A project-scope agent at `<project>/.opencode/agents/<slug>.md`, with `mode: subagent` and a list-form `permissions` block, is discovered by `opencode run --standalone --agent <slug> --archived --format json` run from the project root: the session uses the `read` tool and replies with the fixture's token, exit 0 | MEASURED | `python3 tests/probes/p10_cold_read.py` on 2026-12-11, v2.4.6: `could_act=True`, one `read` completed, reply `ORANGE-7413`; evidence `tests/probes/evidence/p10_cold_read.json` | 10.9 |
| F13 | An agent whose `permissions:` is written as a map (`read: allow`) instead of a list of `{action, resource, effect}` is not discovered at all: `opencode run --agent <slug>` exits 1 with `Agent not found`, while the identical file with the list form is found. A wrong shape makes the agent vanish, not degrade | MEASURED | Same probe, case `map_form`: exit 1, `Agent not found: "mapform"`; evidence `tests/probes/evidence/p10_cold_read.json` | 10.9 |
| F14 | A turn end (`session.execution.succeeded`) never arrives while that session's own tool part is still `running`. On a turn that called `task` (a subagent) and then a slow `shell`, the main turn end carried both parts `completed`, no part `running`, and the child's end arrived separately with a `parentID` | MEASURED | `python3 tests/probes/p6c_background.py` on 2026-12-11, v2.4.6: 2 turn ends (1 main, 1 child), main tools `subagent` and `shell`, running count 0, no flag for the main turn; evidence `tests/probes/evidence/p6c_background.json` | 6.5 |
| F15 | `ctx.permission.hook("evaluate", …)` runs for an `allow` decision: a hook that sets `effect = "deny"` and a `message` rejects the call, and the message reaches the model, which reports it. The file is not read | MEASURED | `python3 tests/probes/p3_permission.py` on 2026-12-11, v2.4.6: the hook saw `action: read, resources: ["notes.md"], effect: allow`, the read was refused, the reply carried `P3-DENIED`, and the fixture token never surfaced; evidence `tests/probes/evidence/p3_permission.json` | 4.3, 8.1 |
| F16 | A configured `deny` in an agent's `permissions` is final for that call and the `evaluate` hook is **not** invoked for it. The rule's resource must match the path as the tool passes it: `blocked.md` matched and denied; `**/blocked.md` did not | MEASURED | Same probe, case `config`: no `evaluate` event for the denied read, the file stayed unread, and the reply reported the denial; evidence `tests/probes/evidence/p3_permission.json` | 4.3, 8.1 |
| F17 | A resource glob of the form `**/x` covers a file one directory down (`src/app.py`) but **not** `x` at the project root (`app.py`); the bare form `x` covers the root. So `owf hire`'s `**/*.py` allow denied a root-level `app.py` the Scope named | MEASURED | Same probe, cases `glob_root` and `glob_nested`: no `evaluate` event (hence the catch-all deny) for `app.py`, and one for `src/app.py`; `hire.permissions()` now also allows the bare form (`*.py`); evidence `tests/probes/evidence/p3_permission.json` | 4.3, 10.6 |
| F18 | A plugin can create a session form (`ctx.session.form.create`), list it for that session, read its state, `reply` an answer, and `cancel` a second one. States arrive as objects: `{status: "pending"}`, `{status: "answered", answer}`, `{status: "cancelled", message}`. The server announces `form.created`, `form.replied` and `form.cancelled` to `ctx.event.subscribe`. Creating a form inside the prompt hook does not block admission | MEASURED | `python3 tests/probes/p6_form.py` on 2026-12-11, v2.4.6: 7 checks pass, the admission case's turn started and its form was created, and the three `form.*` events were observed; evidence `tests/probes/evidence/p6_form.json` | 4.6, 8.4 |
| F19 | The `context` hook exposes the outgoing system prompt as `event.system`, alongside `sessionID`, `model`, `messages`, `options`, `agent` and `tools`. A plugin can read exactly what the model was told, not only the user message | MEASURED | `python3 tests/probes/p9_instructions.py` on 2026-12-11, v2.4.6: the logged keys are exactly those seven and the system text carries the injected instructions; evidence `tests/probes/evidence/p9_instructions.json` | 4.9, 8.1 |
| F20 | `AGENTS.md` wins when both it and `CLAUDE.md` sit in a directory; `CLAUDE.md` alone is read as the fallback; `"instructions": ["CLAUDE.md"]` in a project-root `opencode.json` restores it; `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` suppresses the fallback. A relative instructions path resolves against the config file's own directory, so the same key in `.opencode/opencode.json` pointed at `.opencode/CLAUDE.md` and injected nothing | MEASURED | Same probe: the system prompt carries the AGENTS token with both files, the CLAUDE token with the instructions key at the root, the CLAUDE token when alone, and neither with the flag; the `.opencode/opencode.json` variant was tried first and failed for the path reason; evidence `tests/probes/evidence/p9_instructions.json` | 4.9, 3.4 |
| F21 | A project's `.claude/skills/<id>/SKILL.md` is discovered by OpenCode with no connector: after the first session in the project, `ctx.skill.list()` returns it with a path under the project's `.claude/skills`. Discovery happens when the location loads: at plugin `setup` the list held 2 built-in skills, and after the session 59 | MEASURED | `python3 tests/probes/p8_project_scope.py` on 2026-12-11, v2.4.6: `probe-skill` listed with `/tmp/.../.claude/skills/probe-skill/SKILL.md`; evidence `tests/probes/evidence/p8_project_scope.json` | 4.8, 3.2 |
| F22 | The TUI renders a session form created by a plugin | DOCUMENTED | the API reference describes forms as the structured input path and F18 shows the `form.created` event, but no terminal capture was taken | nothing |
| F23 | An `edit` or `write` permission evaluation carries `metadata.files[]`, each `{file, patch, status, additions, deletions}`, where `patch` is a unified diff against the current file. A hook that sets `effect = "deny"` on that event refuses the write, the message reaches the model, and the file stays byte-identical. A full-file `write` overwriting an immutable block arrives as a normal deletion patch, so the block is visible in it | MEASURED | `python3 tests/probes/p11_directives.py` on 2026-12-11, v2.4.6: the probe hook denied (file unchanged, `P11-DENIED` in the tool error) and the shipped guard denied the same write through `owf/plugin/directives.js` (file unchanged, `immutable` in the error); evidence `tests/probes/evidence/p11_directives.json` | 8.1 |
| F24 | `ctx.session.instructions.entry.put({sessionID, key, value})` reaches the outgoing system prompt: the entry's text appears in `event.system` on the same turn, for that session only | MEASURED | `python3 tests/probes/p13_heal.py` on 2026-12-11, v2.4.6: the reminder text was in the system prompt of the session that put it, the workforce tree existed afterwards, and the contexts carried one session; evidence `tests/probes/evidence/p13_heal.json` | 8.2 |
| F25 | A prompt-hook append reaches the persisted user message for a prose dispatch line as it does for F5, and a chart is the fact the line is built from: with `.opencode/workforce/org-chart.md` carrying the audit marker and a Roles table, the line names the roles and the subagent tool | MEASURED | `python3 tests/probes/p14_dispatch_tz.py` on 2026-12-11, v2.4.6: the persisted user text carried `workforce org` and `engineering`; evidence `tests/probes/evidence/p14_dispatch_tz.json` | nothing (the append path put the plugin’s words in the user’s message; 8.3 moved to F29) |
| F26 | `shell.hook("create.before")` can set `TZ` on the shell's environment: with `"timezone": "Asia/Tokyo"` in `.opencode/opencode.json`, `date +%Z` inside a session shell printed `JST`. A `TZ` the command already carries is preserved | MEASURED | Same probe: the assistant reported `JST` from `date +%Z`; evidence `tests/probes/evidence/p14_dispatch_tz.json` | 8.5 |
| F27 | **A turn whose reply parks on the user does not end.** With a prompt that asks the model to ask a question and stop, `POST /api/experimental/session/{id}/wait` did not return within 90 s, no `session.execution.succeeded` fired, no `session.text.*` event arrived, and no assistant text persisted. The state 8.4's chooser waits for does not occur at the turn end on this host | MEASURED | `python3 tests/probes/p15_chooser.py` on 2026-12-11, v2.4.6: `wait_returned: false`, 0 turn-end events, 0 text events after 90.1 s; evidence `tests/probes/evidence/p15_chooser.json` | nothing (8.4 is not carried) |
| F28 | The spawn tool is **`subagent`** (`task` and `agent` are accepted by name, but this host called `subagent`). Its input is `{agent, description, prompt}`. `execute.after` carries `result = {output: {sessionID, status, output}, content: [{type: "text"}], metadata: {sessionID, status}}`; `result.metadata.sessionID` is the child session, which carries the parent's id as `parentID`. The hand-back arrives in the same event with `status: "completed"`, so a foreground spawn is born and closed in one turn | MEASURED | `python3 tests/probes/p16_spawn.py` on 2026-12-12, v2.4.6: tool `subagent`, input keys `agent/description/prompt`, child `ses_...` from `metadata.sessionID`, child session with `parentID`, and the issue record carrying a `spawn` row with `state: done`; evidence `tests/probes/evidence/p16_spawn.json` | 5.9 |
| F29 | The dispatch line reaches the model through `session.instructions.entry.put` and the user’s text is left byte-identical: with a chart in the project, the outgoing system prompt carries the line and the chart’s role, and the persisted user message is exactly what the user typed. Appending the same line to `prompt.text` instead put the plugin’s sentence in the user’s own message, which is the defect reported on 2026-12-11 | MEASURED | `python3 tests/probes/p14_dispatch_tz.py` on 2026-12-12, v2.4.6: context records `hasLine: true`, `hasRole: true` at 100,133 system chars, and `user_text == prompt`; evidence `tests/probes/evidence/p14_dispatch_tz.json` | 8.3 |
| F30 | `ctx.session.instructions.entry.put` publishes the work list (5.10) and the last juror verdict (5.11) into the system prompt for the next turn, and leaves the user’s text alone: with a seeded open issue and a seeded verdict record, the system prompt carried “Open work for this session” with the owed item and “Last juror pass” with the reason, and the user message was exactly the prompt. Publishing an empty value clears the previous entry, which is how a verdict is shown once | MEASURED | `python3 tests/probes/p18_worklist_jury.py` on 2026-12-12, v2.4.6: all five checks passed, including `user_text == prompt`; evidence `tests/probes/evidence/p18_worklist_jury.json` | 5.10, 5.11 |

F4 was DOCUMENTED until 10.9: the pattern is the one the host's own agents use, and the
cold-read probe then watched a project-scope agent read and shell under it.

F5 and F6 come from one probe and one environment: a private server per case, a throwaway project
holding one plugin and one command, and the host's own admission API. Delivery is judged at the
`context` hook, which sees the exact messages of the outgoing model call, and at the persisted user
message read back through `/api/session/{id}/message`. The probe also recorded exactly one prompt
hook call per admission in all three cases.

F18 is the plugin half of the form question; whether the TUI draws the form is DOCUMENTED and
unobserved, so 8.4 may rest on the form reaching the session and the `form.created` event firing,
not on a screenshot. A turn whose own reply parks on the user is the case 8.4 exists for, and its
`wait` did not return until the probe's timeout in the first attempt; that is recorded in the
probe's notes, not claimed as a fact.

F14 answers the question the upstream's background-work exemption rests on. The upstream reads
`background_tasks` because its Stop hook fires while an agent is still out; this host's turn end is
per session and arrived after both parts completed, so the waiting state did not occur once in the
probe. The upstream's second path, a task notification that opened the turn, has no analogue here:
no `task-notification` prompt was ever observed, and the classifier's `notification` filter matches
a harness artifact this host does not emit.

F12 and F13 come from one probe in a throwaway project, and the two cases differ only in the
`permissions:` block. The probe runs through a private server (`--standalone`) with a config copy
holding `opencode.json` and `cli.json` and nothing else, so the workforce plugin does not docket the
probe turn and no global agent competes for the slug. Discovery is therefore judged at project
scope alone, and `--agent` resolving a project file is the fact 10.9 rests on.

A row here has this shape: `ID | Claim | State | Evidence | Gates`. `State` is `MEASURED` or
`DOCUMENTED`. `Gates` names the tracker item the fact is allowed to decide; a DOCUMENTED row's
`Gates` cell reads `nothing`.
| F31 | **The host has a native structured ask, so 8.4 is not portable work but duplicate work.** A prompt that asks the model to ask the user a question makes it call a native tool with `input.questions[]`; the host then emits `form.created` whose form carries `metadata.kind: "question"` and `metadata.tool` pointing at that call, and the turn waits for the answer (which is why it never reaches `session.execution.succeeded`). No plugin is needed for a parked reply to become a form | MEASURED | `python3 tests/probes/p17_parked_events.py` on 2026-12-12, v2.4.6: 31 events, 0 turn ends, `session.tool.called` with `input.questions`, `form.created` with `metadata.kind: question` and the tool id, and the model has no `form` tool of its own; evidence `tests/probes/evidence/p17_parked_events.json` | nothing (8.4 is closed as not applicable: the host does it) |
| F32 | The model renders both entries in the asked order: the work list’s rows are the first text of the reply, and the juror sentence follows. Delivery is the plugin’s; the rendering is the model’s, and it needed the entry to ask for it: the verdict was delivered and silently ignored until `juryline.js` appended “Report this to the user in one line, after the work list”. One run on this host, so this is a sample of the model’s compliance, not a guarantee | MEASURED | `python3 tests/probes/p18_worklist_jury.py` on 2026-12-12, v2.4.6: the reply’s first line was `i1 existence — owes open taste` and the verdict sentence followed, with the user text byte-identical to the prompt; evidence `tests/probes/evidence/p18_worklist_jury.json` | 5.10, 5.11 |
| F33 | **An entry put mid-turn does not reach that turn’s later requests.** `ctx.session.instructions.entry.put` from `tool.execute.after` was accepted and the turn made four requests after the tool call, all with a byte-identical system prompt (101,349 chars) and none carrying the entry’s marker. The entry lands at the next prompt, which is how F24 and F30 read “same turn”. So a display that must appear before the work cannot ride an entry: the session has to print the checklist it wrote, and the plugin’s entry carries only what a later prompt needs. F35 later supplied a different mid-turn carrier | MEASURED | `python3 tests/probes/p19_midturn_entry.py` on 2026-12-12, v2.4.6: `a_tool_call_ran` and `it_arrived_within_the_turn` pass, `the_entry_reached_a_later_request` fails; evidence `tests/probes/evidence/p19_midturn_entry.json` | 5.12 (adapts the display) |
| F34 | **A tool result mutated in `execute.after` does not reach the stored transcript.** The result shape is `{output: {type, offset, content}, content, metadata}` (P21). Appending to `output.content`, or replacing `output`, left no marker in the transcript; only a `metadata` key landed. So the PostToolUse `additionalContext` carrier has no measured equivalent here, and the work list is printed by the session from the checklist file it wrote (F33, 5.12) | MEASURED | `python3 tests/probes/p21_result_shape.py` on 2026-12-12, v2.4.6: `metadata` PASS, `output_string`/`output_object`/`content_string` FAIL; `python3 tests/probes/p20_tool_result.py` reproduces it for the work list; evidence `tests/probes/evidence/p21_result_shape.json`, `p20_tool_result.json` | 5.12 |
| F35 | **A `context`-hook part pushed on a later request of a turn IS seen by the model.** The observer pushed `P25-MARK` on the second request of the turn; the model ran a shell and replied `P25 SEEN`. This is the mid-turn carrier F33 and F34 found absent for an entry and for a tool result, and the work list display, the stdin warning, the code-origin report and the memory note ride it | MEASURED | `python3 tests/probes/p25_context_hook.py` on 2026-12-12, v2.4.6: one check, PASS; evidence `tests/probes/evidence/p25_context_hook.json` | 5.12, 8.6-8.9 |
| F36 | **A spawned child has its own events and a readable transcript, but no `session.execution.succeeded`.** The child emitted `session.created` and `session.execution.started` with the parent id, then ended without a `succeeded` event; the parent’s `session.wait` can return before the child hands back. The child’s reply is readable through `ctx.session.context({sessionID: child})`, which is how P27 read `P27 NOT`. So a child stop is the spawn result, not a turn-end event | MEASURED | `python3 tests/probes/p26_child_events.py` and `p27_child_carrier.py` on 2026-12-12, v2.4.6: `a_child_was_spawned`, `the_child_has_its_own_events`, `an_event_names_the_parent` pass; `the_child_reached_a_turn_end` fails; evidence `tests/probes/evidence/p26_child_events.json`, `p27_child_carrier.json` | 11.2 |
| F37 | **The F35 carrier does not reach a spawned child.** A marker pushed onto `event.system` on the child’s second request was not seen: the child replied `P27 NOT` and named only path text. The turn budget’s mid-run notice and the widen-on-a-subagent have no measured carrier into a child | MEASURED | `python3 tests/probes/p27_child_carrier.py` on 2026-12-12, v2.4.6: one check, FAIL; evidence `tests/probes/evidence/p27_child_carrier.json` | 11.2 |
| F38 | **A running server does not re-import a changed plugin file.** Installs after commit 397d43e rewrote `~/.config/opencode/plugins/owf/index.js`, yet the live session still chose an older checklist file and used the pre-397d43e picker; `opencode api get /api/plugin` shows the plugin active from the path, and the process has run since 2026-12-11 00:33. P28 in a fresh process proves the same code fires the loop. Until the server restarts, only the code loaded at start is live. This is an observation, not a controlled probe | DOCUMENTED | P28 `tests/probes/p28_loop_fires.py` on 2026-12-12 (fresh process: `source: worklist` flag naming the row) vs the live session's stale pick; evidence `tests/probes/evidence/p28_loop_fires.json` | nothing |
| F39 | The environment overrides a server is started with are persisted in `<config-root>/opencode/service.json` under `env`; `opencode service set env` writes them and `opencode service get env` reads them back. With the key there, `/api/skill` stops listing the Claude workforce while the Claude skill file is still on the machine | MEASURED | On 2026-12-12, `~/.config/opencode/service.json` held `"env": {"OPENCODE_DISABLE_CLAUDE_CODE": "1"}` and `opencode service get env` printed the same object; `opencode api get /api/skill` listed 35 skills and no `workforce` row with `~/.claude/skills/workforce/SKILL.md` present | the install halt (user direction, 2026-12-12) |

## DOCUMENTED: read from the published docs, may not gate

Recorded so the research is not lost and so a later reader can tell it apart from a measurement.
Every row cites the page it came from. None of these may decide behaviour until a probe confirms
it.

| Claim | Source |
|---|---|
| Skills are discovered from global `~/.config/opencode/skills`, compatibility `~/.claude/skills` and `~/.agents/skills`, and project `.opencode/skills`, `.claude/skills`, `.agents/skills`, searched from the working directory to the filesystem root, six levels deep | `/docs/skills` |
| A directory containing `SKILL.md` is one skill, and OpenCode does not search inside it for more | `/docs/skills` |
| Extra skill roots can be added with the `skills` array in any `opencode.json(c)`, including HTTP catalogs | `/docs/skills` |
| Agents are discovered from `~/.config/opencode/agents/<name>.md` and `.opencode/agents/<name>.md`; a nested path becomes part of the ID; a frontmatter `name` overrides the path-derived ID | `/docs/agents` |
| `mode` is `primary`, `subagent`, or `all`; a subagent runs in a fresh child session | `/docs/agents` |
| Frontmatter accepts the same fields as an `agents` config entry: `description`, `mode`, `model`, `permissions`, and optional `name` | `/docs/agents` |
| Instructions load `~/.config/opencode/AGENTS.md`, then every `AGENTS.md` from the workspace directory toward home; a directory's `AGENTS.md` always beats its `CLAUDE.md` | `/docs/rules` |
| In a directory with no `AGENTS.md`, OpenCode reads `CLAUDE.md`; without a global `AGENTS.md` it reads `~/.claude/CLAUDE.md` | `/docs/rules` |
| The `instructions` array adds files or URLs after the discovered `AGENTS.md` files | `/docs/rules` |
| `OPENCODE_DISABLE_CLAUDE_CODE=1` stops `.claude` skill discovery; `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` stops the `CLAUDE.md` fallback. The server reads both at start; persist with `opencode service set env` | `/docs/rules` |
| Server plugins hook `session`, `tool`, `shell`, `permission`, `event`, `agent`, and `command`, and expose `ctx.session.prompt`, `generate`, `command`, and `synthetic` | `/docs/build/plugins/server` |
| `ctx.session.synthetic` sends a synthetic message; `ctx.session.form` asks the user for structured input, and its answers are checked against the form's fields | `/docs/build/plugins/server` |
| `ctx.session.instructions.entry.put` renders a keyed `<context>` block at the next step boundary | `/docs/build/plugins/server` |
| Config changes apply live; agents, commands, skills, MCP servers, and plugins reload on save | built-in `opencode` skill, `/docs/config` |

### Observations that are not probes

- **Observed 2026-12-11, this machine, one session:** both `text-eval` (from `~/.claude/skills`) and
  `cwf-text-eval` (from `~/.agents/skills`) are advertised, which is consistent with the two
  compatibility roots being read. It is an observation of a session, not a controlled probe, and it
  is recorded here only so the claim above has a witness.
- **Observed 2026-12-11:** `opencode api get /api/skill` reports `location.directory` as `/home/francis`
  regardless of the working directory or a `directory` parameter. Project-scope discovery therefore
  **cannot** be tested through that endpoint; P8 and P9 must run through a real session. This is the
  first fact that changes how the probes are written, and it is why it is written down before the
  probes exist.
- **Observed 2026-12-11, first run of `bin/owf doctor`:** two skill IDs exist in all three global
  roots at once: `playwright-mcp-migrate` and `use-railway`, each present in
  `~/.config/opencode/skills`, `~/.claude/skills`, and `~/.agents/skills`. Counts that run:
  `~/.config/opencode/skills` 2, `~/.claude/skills` 38, `~/.agents/skills` 12. That is a fact about
  this machine's filesystem, **not** a precedence measurement; which copy wins is DOCUMENTED only.
  It matters for the payload (Q1 in the tracker: bare IDs override compat copies by ID), and it is
  the first thing `doctor` earned its place by finding.
- **Observed 2026-12-11, a manual variant of P1's plain case:** the appended codeword was present in
  the outgoing model call, and the reply still declined to restate it, calling the appended line
  "embedded content rather than something I can treat as the answer". Delivery is certain and
  measured; acceptance is model-dependent. Stage 5 must not assume a model obeys an appended
  instruction, and the ledger and gate read structure, not the reply's cooperation.

## Staleness

A fact measured on one version is a fact about that version. On a host upgrade, `owf doctor` prints
the installed version beside `MEASURED-ON`; a major-version difference is reported as unmeasured,
and every gate resting on a fact from the older version is reported as unverified rather than
assumed. Nothing deletes a fact automatically: a stale fact is corrected, with its old value kept
in `plan/` so the reason for a gate is never lost.
