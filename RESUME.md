# Resume: opencode-workforce 0.1.0

Handoff updated 2026-12-11. **0.1.0 is a version marker, not a release.**

Stages 1 to 3 are complete: skeleton, payload, bridge. Stage 10.1 to 10.10 are done (the org
template, survey, design, audit, handbook, hire, org drift, the verification lint, the cold read
and the roster), the ledger and gate are online, and the jury is complete: on by default at G3,
seated from the ask and the reply's claims, recording verdicts with reasons, and sending one
continuation on a verified `no`. Stage 6's background half (6.5), 5.6 and 5.8 remain open.
Stage 4's probes are done except 4.3, 4.6, 4.8 to 4.10.

**Operating instruction for an unattended run: read this file to the end, then work exactly one
numbered item, then commit, then stop.** Every rule below exists because something already went
wrong once.

## Current state

| | |
|---|---|
| Stage | **Stage 10 in progress: 10.1 to 10.10 done; next 10.11** |
| Next open item | **10.11: the auditable fixture** |
| Probe track | **10.9 measured 2026-12-11**: F12 project-scope discovery, F13 the map-form permissions vanish; F4 upgraded to MEASURED. F5 to F11 from the earlier probes |
| Suite | `bash tests/run.sh` → 18 files, 247 Python checks + 75 JS rules, green |
| Install | `~/.config/opencode/` — 13 skills, 3 subagents, 5 commands, 3 helpers |
| Repo | `main`, clean |

## The unattended protocol

1. **Start from a clean tree.** `git status --porcelain` must be empty. If it is not, the previous
   run did not finish: report what is uncommitted and stop. Do not "clean up" someone else's work.
2. **One item per run.** Read § Status in the tracker, take the next open item, finish it, commit.
   Two items in one run is how a half-built stage gets committed.
3. **A checkpoint is green or it is not committed.** `bash tests/run.sh` passes, `bin/owf verify`
   passes, and the item's own evidence command has been run. If the item touched `README.md` or any
   docs prose, run `wf-text-scan` on the file first; a hard row (an em-dash, an invisible character)
   blocks the commit. If you cannot get there, revert your
   working changes, write what blocked you into § Blockers of this file, and stop.
4. **Never write under `.claude/`.** Never create, edit, or delete `CLAUDE.md` or `AGENTS.md`.
   Never write outside this repo except `~/.config/opencode/` via `install`, and only with
   `--dry-run` first.
5. **Tick with evidence or do not tick.** An item is `[x]` only when a command in its evidence line
   was run and passed. "Implemented" is not evidence; a command output is.
6. **A probe that fails is a finding, not a setback.** Record the measured behavior, adjust the
   design, and note which tracker items it changes. Do not make the gate pretend.
7. **The senses runtime runs FIRST, then the gate, then Stage 10.** 10.1 is done. On 2026-12-11 the
   user redirected twice: *"the senses code is probably the first thing you should implement"*, then
   *"if you think that you'd get immediate benefit by getting the gate done sooner, please rearrange
   the todo items order at your will."* The ledger and classifier are online (5.2–5.5). P4 and P5
   (4.4, 4.5) and Stage 6 now run before 5.1, 5.6, 5.7 and P3. Return to 10.2–10.12 once the gate is
   green. Do not add the amendment ledger, canaries, or discharge queue: they are out of scope.
8. **Stop at 05:30 local.** If it is later than that, change nothing and leave this file accurate.
   A stopped run with a clean tree is a success; an unfinished commit is not.

## Work queue — the next items, in order

| Item | What it is | Gate before the next |
|---|---|---|
| **10.11 to 10.12** | **The rest of the org engine: fixture, README paragraph.** | 10.11's fixture green |
| 5.6, 5.8, 6.5's background half | The issues file, the classifier fixture, and the waiting-on-child probe | 6.5 measured, 5.3 parity already green |
| 4.3, 4.6, 4.8–4.10, then 8.1–8.6 | Permission deny, form, project scope, instructions, then the housekeeping guards | each fact MEASURED, 8.6 fixture |
| 9.1–9.8 | Docs, images, `COMMANDS.md`, changelog, release command, packaging | suite green, § Definition of done re-run |

## Known hazards, measured

- **`opencode service set` restarts the background service** and kills an in-flight tool call
  (F3, `owf/platform.md`). Do not run it while a test that depends on this session is mid-flight.
- **Config and skills hot-reload.** A plugin written into `~/.config/opencode/plugins/` takes
  effect without a restart, and a bad plugin can break the running session. Write plugins into
  this repo first; install them only behind a `--dry-run` and a rollback note.
- **The jury is on by default (G3).** Every docketed turn and claim trip runs one nested juror
  (measured 5 to 36 s), and a verified `no` sends one continuation. `OWF_JURY=off` or a project
  `"jury": false` silences it.
- **`opencode api get /api/skill` ignores the working directory** and reports the home directory
  (observed 2026-12-11). Project-scope discovery must be tested through a real session.
- **A project agent's `permissions:` must be a list of `{action, resource, effect}`.** A map form
  (`read: allow`) makes the host drop the agent entirely: `opencode run --agent <slug>` says
  `Agent not found` (F13). `owf hire --probe` refuses the shape before spending a run; nothing
  else checks it yet.
- **`shell: allow` on `*` outruns `edit`/`write` denies.** The 10.9 cold read watched a generated
  engineering agent write a path its `edit`/`write` rules denied, by using `shell`. Permissions
  scope the tools, not the bytes; P3 (4.3) is the probe that can say how far that goes.
- **`port_skill.py` overwrites hand edits** unless you pass `--rebuild`. Do not re-run it to "sync".

## Where the plan lives

- `plan/opencode-workforce.md` — stages, gates, invariants, delegated decisions.
- `plan/conversion-inventory.md` — what happens to every source file.
- `AGENTS.md` — the five rules that must survive a lost context.

If this file and the tracker disagree about what is done, this file is right, and the tracker's
§ Status is corrected in the same commit.
