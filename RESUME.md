# Resume: opencode-workforce 0.1.0

Handoff updated 2026-12-11. **0.1.0 is a version marker, not a release.** No changelog, no tag,
no published artifact.

Stages 1 and 2 are complete. The payload is installed on this machine at user scope.

## Current state

| | |
|---|---|
| Stage | **2 of 10 complete** — skeleton and payload |
| Installed | `~/.config/opencode/` — 13 skills, 3 subagents, 5 commands, 3 helpers |
| Next open item | 3.1 — the read-only bridge |
| Suite | `bash tests/run.sh` → 3 files, 34 assertions |
| Repo | `main`, clean |

What exists:

| Artifact | State |
|---|---|
| `manifest.txt` | 52 rows, all resolving; seven flags |
| `owf/skills/` | 13 skills, edited for OpenCode, no `.claude/` path |
| `owf/agents/` | `code-design-advisor`, `deadcode-gardener`, `owf-juror` — read-only subagents |
| `owf/commands/` | `owf`, `text-eval`, `code-eval`, `ui-design`, `blueprint` |
| `owf/bin/` | `wf-map`, `wf-memory`, `wf-code-eval` |
| `owf/provenance.md` | 46 imported rows with source hashes, 1 authored row |
| `owf/platform.md` | 3 MEASURED facts, 1 DOCUMENTED, and the docs ledger |
| `install` | `--user`, `--project`, `--dry-run`, `--prefix`; refuses any write under `.claude/` |
| `tools/` | `port_skill.py`, `port_agents.py`, `gen_provenance.py` — re-runnable, not one-shot |

## Evidence and limits

Re-run rather than trusted:

- `bash tests/run.sh` → `OK: 3 passed`.
- `bin/owf verify` → `52 manifest rows`, `verify: OK`.
- `opencode api get /api/agent` → `code-design-advisor`, `deadcode-gardener`, `owf-juror`,
  each `mode: subagent`.
- The live session reported `handoff`, `reconcile-memory` and `timezone` replaced by ID after
  install. That is F2 in `owf/platform.md`, and it settles Q1 empirically: bare IDs win over the
  compatibility copies, with no duplicates advertised.

Limits, stated so a later session does not over-read the evidence:

- **The subagents have not been observed doing a tool call.** F4 in `owf/platform.md` is
  DOCUMENTED: the deny-all-then-allow pattern is copied from the built-in `explore` agent, and
  nobody has watched `owf-juror` read a file. P2/P3 must observe it before a gate rests on it.
- **`opencode service set` restarts the service.** Measured the hard way: a probe call was
  interrupted and the server restarted (F3). The timezone skill warns about this, and its `set`
  flag order is DOCUMENTED rather than measured. Do not re-probe it mid-session.
- **`wf-memory` and `wf-code-eval` still read Claude-shaped inputs.** `wf-memory` scans
  `~/.claude*` memory and `.opencode/workforce/` ledgers; `wf-code-eval` looks for a project gate
  it will not find in an OpenCode project and correctly exits 0. Both run, both are honest about
  finding nothing. Neither is verified against a live gate yet.
- **The bridge does not exist.** `bin/owf bridge` exits 2 with the reason. Stage 3 builds it.

### Decisions taken in Stage 2

1. **`model` is omitted from all three subagents.** Translating `claude-opus-5-5` to
   `anthropic/claude-opus-5-5#high` guesses a provider ID; a wrong ID fails at load or resolves to
   the wrong model. They inherit the session's model until Q3's lane table is filled from
   `opencode models`.
2. **`install.ps1` is deliberately absent.** The source's PowerShell port never ran on Windows,
   by its own record. A second unmeasured implementation is the dormant-mechanism defect this
   project exists to avoid. It ships when a Windows host exists to run it.
3. **`timezone` was rewritten, not ported.** Its mechanism was a span parser writing `env.TZ` into
   `settings.json`; here the host owns that key (`opencode service set env TZ`), and a second
   writer for one key is the defect. Its `bin/wf-timezone` does not ship.
4. **Bare skill IDs** (`text-eval`, not `owf-text-eval`), confirmed by F2.

## Remaining work and next session

**Next: Stage 3.1.** Read `plan/opencode-workforce.md` § Stage 3 and build the read-only bridge:
`owf/bridge/census.py`, then agents, commands, policy, and the report. Nothing in Stage 3 needs a
probe, but 3.10's coexistence fixture is the proof: after a bridge run,
`git status --porcelain` must show nothing outside `.opencode/`.

Two checks before starting:

- `owf/skills` and `manifest.txt` must still agree. `tests/test_payload.py` fails if a file ships
  without a row; run it before and after any hand edit to a skill.
- Re-read `plan/opencode-workforce.md` § "Living beside Claude Code in one project" (N1–N5). The
  bridge writes only under `.opencode/`, never creates `AGENTS.md` where `CLAUDE.md` exists, and
  reports rather than resolves a precedence conflict.

Do not start Stage 5 before Stage 4's probes.
