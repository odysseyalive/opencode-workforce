# Resume: opencode-workforce 0.1.0

Handoff updated 2026-12-11. **0.1.0 is a version marker, not a release.** Nothing ships, no host
has been written to, and no file outside this repository has been created or changed.

The conversion is planned and scaffolded. It is not built.

## Current state

Stage 1 (skeleton, provenance, state) is complete: items 1.1–1.7, each ticked with evidence in
`plan/opencode-workforce.md` § Stage 1.

| Artifact | State |
|---|---|
| `README.md`, `LICENSE`, `.gitignore`, `plan/` | present; repo on `main` |
| `manifest.txt` | the flag contract, **zero rows** because nothing ships yet |
| `VERSION` | `0.1.0` |
| `owf/platform.md` | header present, **no measured facts**; a DOCUMENTED ledger that may not gate |
| `owf/provenance.md` | schema and source pins; **no imported files yet** |
| `bin/owf` | `version`, `verify`, `doctor` work; `bridge` refuses with exit 2 |
| `tests/` | `run.sh` plus 22 assertions across two files, all passing |

`bash tests/run.sh` is the single command that says whether this repository is still sound.

## Evidence and limits

Evidence, re-run rather than trusted:

- `bash tests/run.sh` → `OK: 2 passed` (14 shape assertions, 8 CLI assertions).
- `bin/owf verify` → `verify: 0 manifest rows`, `verify: OK`. Zero rows is correct at this stage
  and is printed as such instead of reported as a success with nothing behind it.
- `bin/owf doctor` → `host opencode v2.4.6`, `python 3.14.10`, and the six skill roots with counts.

Limits, stated so a later session does not over-read the evidence:

- **No probe has run.** `owf/platform.md` records `MEASURED-ON: (none yet)`. Every host claim in
  it is DOCUMENTED from `/docs/` and barred from gating (I7). P1–P9 are Stage 4.
- **`bridge` is unimplemented, on purpose.** It exits 2 with the reason. A stub exiting 0 would
  be a dormant mechanism, the defect `claude-workforce` documents at `manifest.txt:70-74`.
- **`doctor` found a real duplicate on this machine**, first run: `playwright-mcp-migrate` and
  `use-railway` each exist in all three global roots (`~/.config/opencode/skills`,
  `~/.claude/skills`, `~/.agents/skills`). That is an observation of the filesystem, not a
  measurement of which copy wins; precedence is DOCUMENTED, not measured. Recorded in
  `owf/platform.md` § Observations.
- **Project-scope discovery cannot be tested through the HTTP API.** `opencode api get /api/skill`
  reports `location.directory` as the home directory regardless of the working directory or a
  `directory` parameter. P8/P9 must drive a real session.

### Decisions taken this stage, and why

1. **`hook` was added to the manifest flag set.** `plan/opencode-workforce.md` item 1.2 lists six
   flags and omits `hook`. OpenCode plugins are loaded by the host without being invoked, which is
   exactly the distinction upstream keeps between `hook` and `exec` (`manifest.txt:54-58`). Folding
   plugin rows under `exec` would reintroduce "a mechanism shipping unwired enforces nothing and
   looks like it does" (`manifest.txt:70-74`). The reasoning is written at the head of
   `manifest.txt`, and `tests/test_repo_shape.py` fails if `bin/owf` and the manifest header ever
   disagree about the flag set.
2. **`PYTHON-FLOOR` is 3.6, inherited rather than re-measured.** This host runs 3.14.10, so nothing
   here would notice a 3.7 feature until it reached a RHEL 8 host, where upstream measured two
   crashes and one check that quietly stopped working (`platform.md:14-19`). All shipped Python is
   written to the 3.6 floor.
3. **`.gitignore` anchors every directory pattern.** A bare `.claude/` matches at every depth and
   swallowed twelve upstream fixtures, which were committed as a description of content that was
   never in the repository. This repository's fixtures will contain `.claude/` and `.opencode/`
   trees, so `/.claude/` is anchored and the fixture paths are re-attached explicitly.

## Remaining work and next session

**Next: Stage 2.1.** Read `plan/opencode-workforce.md` § Stage 2 and work items 2.1–2.9 in order.
Nothing in Stage 2 needs a probe — it is the payload rollout the user named first: the 13 sibling
skills, two evaluator subagents, five commands, and `install` for both scopes.

Two things to check before starting, neither of which blocks:

- `conversion-inventory.md` §5 lists the 13 skills with line counts. Verify that list against
  `claude-workforce/workforce/skills/` at `9f97ce96` before copying, because a skill added
  upstream after that pin would otherwise go unnoticed.
- The `hook` flag exists but no hook row ships until Stage 5. `owf verify` handles `hook` rows
  today, so the first plugin row will not need a change to the verifier.

Do not start Stage 5 before Stage 4's probes. A gate written against a documented fact is the
failure mode `owf/platform.md` exists to prevent.
