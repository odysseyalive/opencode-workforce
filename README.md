# opencode-workforce

*A prompt asks a model for work. A company makes it prove the work happened.*

The same discipline `claude-workforce` gives Claude Code, written natively against OpenCode's
plugin API. Evaluators that grade work against a catalog. A turn that has to open the evidence
channel its own question needs. A company of agent employees with handbooks and enforced scope.

![A conductor standing before a diverse orchestra in a warm-lit hall, hands raised mid-gesture, directing many specialists](assets/images/conductor.png)

**The company exists.** `owf audit` reads the project and proposes departments, roles and the
command that proves each role's work; `--execute` writes the chart. `owf hire` writes one agent
per role: the handbook as its system prompt, its Scope as an enforced permission list. `owf hire
--probe` then runs that handbook in a fresh subagent and says whether it could act. `owf org` and
`owf roster` reconcile the chart against the files on disk, and `owf lint` refuses a Verification
nobody can run. The senses runtime is on: a reply that claims work it did not do is flagged once
and continued, and the jury reads the evidence and records a verdict with its reason.

## Read this first

| File | What it is |
|---|---|
| `plan/opencode-workforce.md` | The build tracker. Ten stages, human gates G1 to G5, invariants I1 to I7, and what "done" means for v1. |
| `plan/conversion-inventory.md` | What happens to each of the 254 files `claude-workforce` ships. Carried, dropped with a reason, or deferred. |
| `AGENTS.md` | What a fresh session reads before touching anything. |

## What this is not

`codex-workforce` tried the adapter path. 15,706 lines of new Python, 9,561 lines of tests, each
one translating Codex into a shape Claude Code understands, and its own handoff still opens with
*"The overall conversion remains incomplete"* (`codex-workforce/RESUME.md:4`). That is the cost of
keeping one host's runtime and pretending it runs on another.

This project takes the opposite trade. It imports **knowledge** (the doctrine, the evaluator
catalogs, the six-sense evidence model) and writes its own **runtime**. Where OpenCode differs,
the difference is used rather than shimmed.

| | Claude Code | OpenCode | What it changes here |
|---|---|---|---|
| Scope | advisory `allowed-tools` | enforced `permissions` per agent | a handbook's Scope section becomes a rule the runtime applies |
| Models | Anthropic IDs and effort rungs | one model, whatever the session chose | no lane table, no effort rung, no audit question about either |
| Events | five hook types | server plugin hooks over every turn | the sense ledger reads real tool calls, not a transcript |
| Delegation | three-tier ceiling | a permission | depth is a choice, not a measured limit |

## The two halves

A company needs people, and it needs proof.

![A forest path where breadcrumbs are being eaten by woodland creatures, but ahead the path leads to a warmly lit village of distinct workshops](assets/images/from-breadcrumbs-to-company.png)

The org engine reads your project and writes the chart. Departments, roles, a handbook for each,
and a scope the employee may not leave. It runs first because it needs nothing from the host but
files, and because the project is named after the company.

![A craftsperson holding a finished piece up to a measuring gauge on the wall that reads PASSED, with completed items tagged green in a row on the bench and one rejected piece tagged red set apart](assets/images/done-means-proven.png)

The senses runtime is the other half. An employee doesn't get to claim a result it never checked.
The reply has to arrive through the channel that can produce the claim, and the gate names the
channel that was missing.

## The one hard rule

`claude-workforce`'s **audit** converts and deletes. It relocates every instruction in your
`CLAUDE.md` into employees, then deletes the file (`claude-workforce/README.md:92`). It offers a
backup first, and `org index` is a separate path that edits nothing. The audit is the path this
project replaces.

This project doesn't. Its bridge only reads, and every write lands under `.opencode/`, which Claude
Code never opens. A project can carry both harnesses and the Claude install keeps working. The
proof is in the suite. The bridge runs against a fixture, and every file under `.claude/` plus
`CLAUDE.md` hashes identically before and after.

## Current state

| | |
|---|---|
| Version | 0.1.0 (a marker, not a release) |
| Stage | Stage 10 complete; 5.6, 5.8, 6.5 and the Stage 8 guards still open |
| Next | the unmeasured probes (4.3, 4.6, 4.8 to 4.10), then the guards and the release |
| Suite | `bash tests/run.sh` |

## Layout

```
bin/owf                  dispatcher: version, verify, doctor, audit, hire, org, roster, lint
owf/audit/               survey, design, chart, hire, probe, org, roster, lint
owf/plugin/              ledger, classify, gate, seating, jury
owf/skills/              the evaluator and page skills, installed at user scope
owf/agents/              the read-only subagents: juror, advisors
owf/commands/            the slash commands
owf/bridge/              census, convert, report: the read-only adoption
owf/platform.md          MEASURED OpenCode facts, F1 to F13
owf/provenance.md        one row per imported file, with the defect it prevents
manifest.txt             every file the installer ships, and its flag
plan/                    the tracker and the conversion ledger
tests/                   the suite and its fixtures
```

## License

MIT. See `LICENSE`. The doctrine, the evaluator catalogs, and the sixteen illustrations under
`assets/images/` come from
[`claude-workforce`](https://github.com/odysseyalive/claude-workforce), that project's own work,
MIT, and are carried unchanged from it.
