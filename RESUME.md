# Resume: opencode-workforce 0.2.0

Handoff updated 2026-12-11. **0.2.0 is the first release; `0.1.0` was the marker.**

**Stages 1 to 10 are complete and every item is ticked with evidence**, except 8.4, which is
measured as not carried (F27: a turn that parks on the user does not end, so its trigger never
fires). `owf update` closed the last promised-but-absent surface that
`tools/audit_surfaces.py` reported. The open work is now outside the stage list: the work list's
spawn tracking (partial, see § Open work), and the user's own gestures (push and tag).

**Operating instruction for an unattended run: read this file to the end, then work exactly one
numbered item, then commit, then stop.** Every rule below exists because something already went
wrong once.

## Current state

| | |
|---|---|
| Stage | **All stages complete; 8.4 measured as not carried (F27)** |
| Next open item | **none in the tracker.** Next candidate: work-list spawn tracking (§ Open work) |
| Probe track | **Stage 4 complete, F15 to F27**: permission hook and glob semantics (F15-F17), forms (F18), the system prompt and instruction precedence (F19/F20), project `.claude/skills` (F21), TUI forms as DOCUMENTED (F22), the guard probes (F23-F26), and the chooser's blocker (F27) |
| Suite | `bash tests/run.sh` → 24 files, 303 Python checks; `node --test tests/*.test.mjs` → 124 JS rules, green |
| Install | `~/.config/opencode/`: 13 skills, 3 subagents, 6 commands, the dispatcher on PATH, 105 install rows verified |
| Surfaces | `python3 tools/audit_surfaces.py` → OK: 252 upstream paths, 0 unclassified, 0 promised but absent |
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
7. **Every stage is closed.** Do not reopen the senses runtime, the gate, the jury or the org
   engine to "polish" them; they carry measured facts and passing fixtures. New work starts from
   a named defect or a named promise, recorded as a row in the tracker, the way `owf update` did.
8. **Stop at 05:30 local.** If it is later than that, change nothing and leave this file accurate.
   A stopped run with a clean tree is a success; an unfinished commit is not.

## Open work

| Item | What it is | Gate before the next |
|---|---|---|
| Work-list spawn tracking | Partial. `owf/plugin/issues.js` keeps one issue per ask and the channels it owes, but a `task`/`subagent` spawn is not linked to an issue and is not tracked until it hands back. The upstream's Work list does (`wf-task-tag`, `DISPATCH_LINE:4208-4235`); F12/F13 and `tests/probes/p10_cold_read.py` are the facts it rests on. | A measured shape for a spawn in the turn record, then a fixture that shows an issue reopening when a child hands back |
| 8.4 chooser | Measured as not carried (F27). Reopen only when the host emits an event while a turn is waiting, or a form can be created from the model's own turn. | a new probe that observes one of those two |
| Wave 4 (deferred) | From the inventory: amend/defect, discharge/sweep/disband, retire/split/review, checksums, preflight, hooks, intent-router, model-map, principles, backup/restore/rollback, the recruiter/staging doctrine, `wf-org-sync`'s write half, and four evaluator-adjacent agents. | a real need names one |

## Waiting on the user

- **Push and tag.** The release commits are local on `main`; `origin` is
  `https://github.com/odysseyalive/opencode-workforce.git`. Push and tag are the user's gestures.
- **8.4** stays unbuilt until a host event exists to trigger it; that is a product decision, not a
  coding one.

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
- **An installed host has no source tree.** `owf update` needs `--source <dir>` there; only a
  checkout can pull. The install record, not `manifest.txt`, is an installed host's row list (9.8).

## Where the plan lives

- `plan/opencode-workforce.md`: stages, gates, invariants, delegated decisions.
- `plan/conversion-inventory.md`: what happens to every source file.
- `AGENTS.md`: the five rules that must survive a lost context.

If this file and the tracker disagree about what is done, this file is right, and the tracker's
§ Status is corrected in the same commit.
