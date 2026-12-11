# Resume: opencode-workforce 0.1.0

Handoff updated 2026-12-11. **0.1.0 is a version marker, not a release.**

Stages 1–3 are complete: skeleton, payload, bridge. The payload is installed at user scope.
The runtime (senses, gate, jury) is not built yet; Stage 4's probes come first.

**Operating instruction for an unattended run: read this file to the end, then work exactly one
numbered item, then commit, then stop.** Every rule below exists because something already went
wrong once.

## Current state

| | |
|---|---|
| Stage | **3 of 10 complete** |
| Next open item | **10.1 — the org engine (`owf/data/org-config.md`)**, resequenced first 2026-12-11 |
| Probe track | **4.1 measured 2026-12-11**: F5/F6 in `owf/platform.md`; the next probe is 4.2 |
| Suite | `bash tests/run.sh` → 4 files, 44 assertions, green at the last commit |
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
7. **Stage 10 is in scope and runs FIRST.** G5 was reopened on 2026-12-11: the user expects
   *"a true port upon completion"*, and the org engine is the half the bridge did not replace. Work
   through 10.1–10.12 before returning to Stage 4. Do not add the amendment ledger, canaries, or
   discharge queue: they are named out of scope in the stage.
8. **Stop at 05:30 local.** If it is later than that, change nothing and leave this file accurate.
   A stopped run with a clean tree is a success; an unfinished commit is not.

## Work queue — the next items, in order

| Item | What it is | Gate before the next |
|---|---|---|
| **10.1–10.12** | **The org engine: config template, survey, design, audit, handbook, hire, org, verification lint, cold read, roster, fixture.** Runs first. | 10.11's fixture green |
| 4.1–4.10 | The nine probes (P1–P9) plus the fact register | each fact MEASURED with a command |
| 5.1–5.8 | Ledger: senses reference, task-kind table, classifier parity, per-turn counts | 5.3 parity test green |
| 6.1–6.7 | Gate: block once, continue once, kill switch | 6.7 fixture |
| 7.1–7.9 | Jury: prompt, nested run, seating, verdicts | 7.7 fixture |
| 8.1–8.6 | Guards: directives, heal, dispatch, chooser, timezone hook | 8.6 fixture each |
| 9.1–9.6 | Docs, images, `COMMANDS.md`, changelog, release command | suite green, § Definition of done re-run |

## Known hazards, measured

- **`opencode service set` restarts the background service** and kills an in-flight tool call
  (F3, `owf/platform.md`). Do not run it while a test that depends on this session is mid-flight.
- **Config and skills hot-reload.** A plugin written into `~/.config/opencode/plugins/` takes
  effect without a restart, and a bad plugin can break the running session. Write plugins into
  this repo first; install them only behind a `--dry-run` and a rollback note.
- **`opencode api get /api/skill` ignores the working directory** and reports the home directory
  (observed 2026-12-11). Project-scope discovery must be tested through a real session.
- **The subagents have not been observed doing a tool call.** F4 is DOCUMENTED. P2/P3 settle it.
- **`port_skill.py` overwrites hand edits** unless you pass `--rebuild`. Do not re-run it to "sync".

## Where the plan lives

- `plan/opencode-workforce.md` — stages, gates, invariants, delegated decisions.
- `plan/conversion-inventory.md` — what happens to every source file.
- `AGENTS.md` — the five rules that must survive a lost context.

If this file and the tracker disagree about what is done, this file is right, and the tracker's
§ Status is corrected in the same commit.
