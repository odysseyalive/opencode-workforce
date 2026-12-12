# Resume: opencode-workforce 0.3.0

Handoff updated 2026-12-11. **0.3.0 is the current release; `0.2.0` was the first cut and `0.1.0` a marker.**

**Stages 1 to 10 are complete and every item is ticked with evidence.** 8.4 is ticked as
closed and not applicable: the host's native question tool creates the form and waits for the
answer (F31), so a plugin chooser would duplicate it. `owf update` closed the last promised-but-absent surface that
`tools/audit_surfaces.py` reported. The open work is now the wave-4 set (see § Open work) and the user's own gestures
(push and tag).

**Operating instruction for an unattended run: read this file to the end, then work exactly one
numbered item, then commit, then stop.** Every rule below exists because something already went
wrong once.

## Current state

| | |
|---|---|
| Stage | **All stages complete; 8.4 closed as not applicable (F31: the host's question tool does it)** |
| Next open item | **none in the tracker.** Next: the wave-4 set, then the next release |
| Probe track | **Stage 4 complete, F15 to F30**: permission hook and glob semantics (F15-F17), forms (F18), the system prompt and instruction precedence (F19/F20), project `.claude/skills` (F21), TUI forms as DOCUMENTED (F22), the guard probes (F23-F26), F27 the chooser's blocker, F28 the spawn shape, F29 the dispatch channel, F30 work list and verdict visibility, F31 the native question tool, F32 rendering the list and the verdict |
| Suite | `bash tests/run.sh` → 25 files, 325 Python checks; `node --test tests/*.test.mjs` → 145 JS rules, green |
| Install | `~/.config/opencode/`: 13 skills, 4 subagents, 6 commands, the dispatcher on PATH, 112 install rows verified |
| Surfaces | `python3 tools/audit_surfaces.py` → OK: 252 upstream paths, 0 unclassified, 0 promised but absent |
| Repo | `main`, clean |
| Conversation | the work list and the last verdict are published as instruction entries, so they appear in the reply; the dispatch line is context, never the user's text |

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
| amend / defect | **OPEN, trigger: the first amendment or defect someone records.** `owf issues` already keeps asks alive; a ledger with no entries would be dormant. | a real entry to operate on |
| discharge / sweep / disband | **OPEN, trigger: the first company whose work leaves a role.** Needs a hire history that outlives one session. | a departure to process |
| split / review | **OPEN, trigger: a role whose Scope spans two owners, or a recorded review cadence.** `owf hire` covers the hire half. | evidence the role is too big or too stale |
| recruiter / staging doctrine | **OPEN, trigger: designing a role from a description rather than from survey evidence.** | that design path to be wanted |
| content-classifier | **OPEN, trigger: an audit panel that reads third-party content.** It classifies content for conversion, which the bridge does not do. | a panel to seat it on |

Everything else in wave 4 is closed, not deferred: `checksums`, `preflight`, `hooks`, `retire` and
`doctrine-auditor` are carried; `model-map`, `principles`, `backup/restore/rollback`, the
`wf-org-sync` write half, `handbook-cold-reader`, `provenance-analyst`, `headcount-skeptic` and
`conversion-auditor` are not applicable with their reasons. The tracker's § Wave 4 has the row for
each, and `tools/audit_surfaces.py` now reads them as carried or not-carried rather than deferred.

## Waiting on the user

- **Push and tag.** The release commits are local on `main`; `origin` is
  `https://github.com/odysseyalive/opencode-workforce.git`. Push and tag are the user's gestures.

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
