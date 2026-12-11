# opencode-workforce

A workforce for OpenCode.

The same discipline `claude-workforce` gives Claude Code — evaluators that grade work against a
catalog, a turn that must open the evidence channel its own question needs, a company of agent
employees with handbooks and enforced scope — written natively against OpenCode's plugin API
instead of translating one host into another.

**Status: stage 3 of 10.** The evaluators are installed at user scope and the read-only bridge
works: point it at a Claude Code project and it adopts it without changing a byte. The org engine
(the audit that writes an org chart and hires employees) is next, then the senses runtime that makes
an employee prove its work.

## Read this first

| File | What it is |
|---|---|
| `plan/opencode-workforce.md` | The build tracker. Ten stages, human gates G1–G5, invariants I1–I7, and what "done" means for v1. |
| `plan/conversion-inventory.md` | What happens to each of the 254 files `claude-workforce` ships: carried, dropped with a reason, or deferred to the org-engine wave. |
| `AGENTS.md` | What a fresh session reads before touching anything. |

## What this is not

Not a wrapper, not a fork, not a vendor drop.

`codex-workforce` tried the adapter path: 15,706 lines of new Python and 9,561 lines of tests, each
one translating Codex into a shape Claude Code understands, and its own handoff still opens with
*"The overall conversion remains incomplete"* (`codex-workforce/RESUME.md:4`). That is the cost of
keeping one host's runtime and pretending it runs on another.

This project takes the opposite trade. It imports **knowledge** — the doctrine, the evaluator
catalogs, the six-sense evidence model — and writes its own **runtime**. Where OpenCode differs,
the difference is used rather than shimmed:

| | Claude Code | OpenCode | What it changes here |
|---|---|---|---|
| Scope | advisory `allowed-tools` | enforced `permissions` per agent | a handbook's Scope section becomes a rule the runtime applies |
| Models | Anthropic IDs and effort rungs | one model, whatever the session chose | no lane table, no effort rung, no audit question about either |
| Events | five hook types | server plugin hooks over every turn | the sense ledger reads real tool calls, not a transcript |
| Delegation | three-tier ceiling | a permission | depth is a choice, not a measured limit |

## The one hard rule

`claude-workforce` builds a company by **converting and deleting**: it relocates every instruction
in your `CLAUDE.md` into employees, then deletes the file (`claude-workforce/README.md:92`).

This project does not. Its bridge only reads. Every write lands under `.opencode/`, which Claude
Code never opens, so a project can carry both harnesses and the Claude install keeps working. The
proof is a fixture: run the bridge, then `git diff --exit-code -- .claude CLAUDE.md` must be clean.

## Current state

| | |
|---|---|
| Version | 0.1.0 (a marker, not a release) |
| Stage | 3 of 10 complete — skeleton, payload, bridge |
| Next | Stage 10 — the org engine: `owf audit`, the org chart, `owf hire` |
| Suite | `bash tests/run.sh` |

## Layout

```
bin/owf                  dispatcher: version, verify, doctor, bridge
owf/platform.md          MEASURED OpenCode facts; empty until Stage 4 probes it
owf/provenance.md         one row per imported file, with the defect it prevents
manifest.txt             every file the installer ships, and its flag
plan/                    the tracker and the conversion ledger
tests/                   the suite and, from Stage 3, the fixtures
```

## License

MIT. See `LICENSE`. The doctrine and evaluator catalogs imported from
[`claude-workforce`](https://github.com/odysseyalive/claude-workforce) are that project's own work,
MIT, and are cited file by file in `owf/provenance.md`.
