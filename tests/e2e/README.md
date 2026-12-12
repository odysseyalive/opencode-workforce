# The e2e suite

End-to-end checks that drive the product the way a person does: `install`, the dispatcher, and
(for the live tier) a real `opencode serve`. It follows e2e-proof-mcp's methodology: a sandbox,
one case per feature area, a report `suite_audit` can read, an inventory, and live checks for
every feature that parses another program's output.

## Run it

```bash
bash tests/e2e/run.sh           # fast tier: install, dispatcher, bridge, org, integrity
bash tests/e2e/run.sh --live    # plus every probe that needs a model
scripts/...                     # none: no wrapper script, this is the entry point
```

The runner prints `N passed, M failed` and writes the same report to `tests/e2e/last-run.log`
(or `$E2E_PROOF_REPORT` when the e2e-proof loop sets it). `suite_audit({ reportPath:
"tests/e2e/last-run.log" })` reads it; `proof_run` runs the fast tier through the machine-wide
slot and files the proof under `.e2e-proof/proof/`.

A skipped check is never a pass. A live case with no runnable check prints `SKIPPED` and exits 3,
and a `--live` run where every live check skipped is not green: the contract was not proven.

## What each case covers

| Case | Features |
|---|---|
| `cases/00-install.sh` | `install --user`, the installed `verify` from its record, a missing file, `update --check` (version and same-version byte drift), `update`, `doctor` |
| `cases/01-host.sh` | `version`, the usage surface, `release --review`/`--bump` in a throwaway git repo, the kept note, a refusal |
| `cases/02-bridge.sh` | `bridge` review writes nothing, `--execute` writes under `.opencode/` and leaves the Claude tree byte-identical, idempotence, a conflict |
| `cases/03-org.sh` | `audit` review and `--execute`, `hire` three roles, `org` drift, `roster`, `lint`, `retire` from both places, a hand-edited agent refused, an unknown role refused |
| `cases/04-integrity.sh` | `preflight` (including the F13 map-form finding), `checksums` against the pinned upstream, `hooks`, `tools/audit_surfaces.py` |
| `cases/05-plugin-live.sh` | the probes: ledger, gate, jury, seating, nested inertness, directives, heal, dispatch/time zone, spawn, the host's question tool, work-list/verdict visibility, the cold read |

## The rules a case follows

- **Nothing real is touched.** `lib/harness.sh` gives every case a temporary `HOME` and a
  temporary `XDG_*` root; the repo's working tree is read, never written. Live cases restore the
  real `HOME`/`XDG_CONFIG_HOME` because a probe needs the host's model config; the probes
  themselves make throwaway projects.
- **No `set -e`.** `check_code` reads the last command's exit code (`$CODE`) and output (`$OUT`).
  A failing assertion is a `FAIL` line, not a killed case.
- **`owf update` runs against a git-less copy of the shipped tree.** The real command refuses a
  checkout with uncommitted changes, and the suite's own files are uncommitted while it runs. The
  copy exercises the "local tree is the source" path; `tests/test_update.py` exercises the pull.
- **A case prints only `pass`/`FAIL`/`SKIPPED` lines.** The runner owns the footer.

## The inventory

`e2e-features.json` at the repository root maps each working feature to the tests that cover it,
including the unit tests and the live probes. `suite_select` reads it to answer "which tests does
this change select?"; the guidance for keeping it current is e2e-proof-mcp's
`suite_methodology { topic: "inventory" }`. `dev` checks passed when this file was written; a new
test file must be placed in it or named under `unmapped`.

## Adding a feature

1. Add a `cases/NN-name.sh` that sources the harness and asserts the user-visible behaviour.
2. Add the feature (and the case) to `e2e-features.json`.
3. If the feature parses output from a program this project does not own, mark it
   `foreignInput` and give it a `live: true` probe.
4. Run `bash tests/e2e/run.sh` and, before a release, `--live`.
