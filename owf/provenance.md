# Provenance, what this project imported, and why

Every file carried from `claude-workforce` gets one row here. The rule is the project's stopping
rule (`plan/conversion-inventory.md` § The stopping rule):

> **The unit of conversion is the rule, not the file.** A row names the defect the file exists to
> prevent. A file whose rule cannot name its defect does not cross.

A row is written when the file is carried, in the same commit, so this table can never describe a
file that does not exist here.

## Schema

| Column | Meaning |
|---|---|
| `source` | path relative to the `claude-workforce` repository root |
| `commit` | the source commit the row was taken from |
| `sha256` | hash of the source file at that commit, so a re-read can prove it is the same text |
| `carried as` | the path here, or the tracker item that reproduces it as code |
| `defect it prevents` | what went wrong that made the file exist. Not what it does, what it stops. |

`sha256` is of the **source** bytes, not the carried file. The carried file is edited for OpenCode,
so its hash would prove nothing about the import. Where the carried text is a rewrite, the row says
so and the mechanic is a tracker item rather than a path.

## Rows

The `UPSTREAM-REVIEWED` commit below is the last one at which the whole upstream tree was read
(`plan/conversion-inventory.md`). `owf checksums` lists every upstream file added or changed after it.
Each needs a row here or a decision under § Reviewed and not carried. Move the line only after
reading the whole tree again: moving it hides everything between the two commits.

UPSTREAM-REVIEWED: febaa8f0

| source | commit | sha256 | carried as | defect it prevents |
|---|---|---|---|---|
| `workforce/skills/blueprint/SKILL.md` | `870e4c79` | `2682e2d1c1dbc7cd…` | `owf/skills/blueprint/SKILL.md` | a plan written as prose in chat, gone at the next compaction, with no file anyone can resume from |
| `workforce/skills/build-as-you-go/scripts/check.py` | `870e4c79` | `275585cc5dc5d524…` | `owf/skills/build-as-you-go/scripts/check.py` | a page built in one burst and republished blind, so the user never shapes it |
| `workforce/skills/build-as-you-go/SKILL.md` | `870e4c79` | `5bd25069b51a7254…` | `owf/skills/build-as-you-go/SKILL.md` | a page built in one burst and republished blind, so the user never shapes it |
| `workforce/skills/code-evaluator/agents/code-design-advisor/AGENT.md` | `fcb1c1af` | `627a261922124595…` | `owf/skills/code-evaluator/agents/code-design-advisor/AGENT.md` (bundled definition) | dead code, duplication and complexity merged because nothing checked for them |
| `workforce/skills/code-evaluator/agents/deadcode-gardener/AGENT.md` | `fcb1c1af` | `5226786c16494545…` | `owf/skills/code-evaluator/agents/deadcode-gardener/AGENT.md` (bundled definition) | dead code, duplication and complexity merged because nothing checked for them |
| `workforce/skills/code-evaluator/references/additions.md` | `febaa8f0` | `5080bd5164b047b4…` | `owf/skills/code-evaluator/references/additions.md` | dead code, duplication and complexity merged because nothing checked for them |
| `workforce/skills/code-evaluator/references/cross-file-detection.md` | `870e4c79` | `20262ddac56d01c6…` | `owf/skills/code-evaluator/references/cross-file-detection.md` | dead code, duplication and complexity merged because nothing checked for them |
| `workforce/skills/code-evaluator/references/gotchas.md` | `870e4c79` | `bb2d130977f2dde9…` | `owf/skills/code-evaluator/references/gotchas.md` | dead code, duplication and complexity merged because nothing checked for them |
| `workforce/skills/code-evaluator/references/guards.md` | `870e4c79` | `d5edee90154cca98…` | `owf/skills/code-evaluator/references/guards.md` | dead code, duplication and complexity merged because nothing checked for them |
| `workforce/skills/code-evaluator/references/mistake-taxonomy.md` | `870e4c79` | `6e527e9709ef6e5a…` | `owf/skills/code-evaluator/references/mistake-taxonomy.md` | dead code, duplication and complexity merged because nothing checked for them |
| `workforce/skills/code-evaluator/references/native-tool-map.md` | `870e4c79` | `eb373d95b5109bf8…` | `owf/skills/code-evaluator/references/native-tool-map.md` | dead code, duplication and complexity merged because nothing checked for them |
| `workforce/skills/code-evaluator/references/version.md` | `870e4c79` | `49b4dfb3ce1ccefe…` | `owf/skills/code-evaluator/references/version.md` | dead code, duplication and complexity merged because nothing checked for them |
| `workforce/skills/code-evaluator/SKILL.md` | `870e4c79` | `4967156d57545d41…` | `owf/skills/code-evaluator/SKILL.md` | dead code, duplication and complexity merged because nothing checked for them |
| `workforce/skills/handoff/SKILL.md` | `30a2aa3c` | `f09fccd8a4ac1aa3…` | `owf/skills/handoff/SKILL.md` | work that dies at a session boundary with no record of where it stopped |
| `workforce/skills/notebooklm-prep/references/copy-boxes.html` | `870e4c79` | `9b45b4d31d597119…` | `owf/skills/notebooklm-prep/references/copy-boxes.html` | material prepped by hand each time, in a different shape each time |
| `workforce/skills/notebooklm-prep/SKILL.md` | `870e4c79` | `cb0759ffc8142f27…` | `owf/skills/notebooklm-prep/SKILL.md` | material prepped by hand each time, in a different shape each time |
| `workforce/skills/reconcile-memory/SKILL.md` | `870e4c79` | `9711ba3ce8cc9eac…` | `owf/skills/reconcile-memory/SKILL.md` | a rule saved in one place that never reaches the project that needs it |
| `workforce/skills/records-code-map/SKILL.md` | `870e4c79` | `fbe9982d095a8d80…` | `owf/skills/records-code-map/SKILL.md` | a search that re-reads the tree on every call instead of reading the map the files already hold |
| `workforce/skills/security-evaluator/references/cross-file-detection.md` | `870e4c79` | `7edef0b81d851047…` | `owf/skills/security-evaluator/references/cross-file-detection.md` | an input-to-sink flaw reviewed by eye, once, with no catalog |
| `workforce/skills/security-evaluator/references/guards.md` | `870e4c79` | `c82edb2fa5c4186d…` | `owf/skills/security-evaluator/references/guards.md` | an input-to-sink flaw reviewed by eye, once, with no catalog |
| `workforce/skills/security-evaluator/references/native-tool-map.md` | `870e4c79` | `1f9213ff7132d76c…` | `owf/skills/security-evaluator/references/native-tool-map.md` | an input-to-sink flaw reviewed by eye, once, with no catalog |
| `workforce/skills/security-evaluator/references/security-taxonomy.md` | `870e4c79` | `62ba214e9ff8077c…` | `owf/skills/security-evaluator/references/security-taxonomy.md` | an input-to-sink flaw reviewed by eye, once, with no catalog |
| `workforce/skills/security-evaluator/references/version.md` | `870e4c79` | `69e08c4f9c15e605…` | `owf/skills/security-evaluator/references/version.md` | an input-to-sink flaw reviewed by eye, once, with no catalog |
| `workforce/skills/security-evaluator/SKILL.md` | `870e4c79` | `66dcbb4859433d1c…` | `owf/skills/security-evaluator/SKILL.md` | an input-to-sink flaw reviewed by eye, once, with no catalog |
| `workforce/skills/shared-artifact/references/house-style.md` | `870e4c79` | `296519d55a7ffde9…` | `owf/skills/shared-artifact/references/house-style.md` | an artifact that misses the house style on every publish, one page at a time |
| `workforce/skills/shared-artifact/references/template.html` | `febaa8f0` | `7aa8c65595e1756f…` | `owf/skills/shared-artifact/references/template.html` | an artifact that misses the house style on every publish, one page at a time |
| `workforce/skills/shared-artifact/SKILL.md` | `df0de899` | `6357c61cc0b53d67…` | `owf/skills/shared-artifact/SKILL.md` | an artifact that misses the house style on every publish, one page at a time |
| `workforce/skills/text-eval/bin/wf-text-scan` | `870e4c79` | `7120bcce5d3e624f…` | `owf/skills/text-eval/bin/wf-text-scan` | prose that reads as generated and ships because nobody scanned it |
| `workforce/skills/text-eval/references/additions.md` | `febaa8f0` | `6c0bdf6c2bf97a93…` | `owf/skills/text-eval/references/additions.md` | prose that reads as generated and ships because nobody scanned it |
| `workforce/skills/text-eval/references/human-markers.md` | `870e4c79` | `be95db93e037a05b…` | `owf/skills/text-eval/references/human-markers.md` | prose that reads as generated and ships because nobody scanned it |
| `workforce/skills/text-eval/references/text-tells.md` | `870e4c79` | `9e91d5f71b58351f…` | `owf/skills/text-eval/references/text-tells.md` | prose that reads as generated and ships because nobody scanned it |
| `workforce/skills/text-eval/references/version.md` | `febaa8f0` | `a0f168cea3bbc41b…` | `owf/skills/text-eval/references/version.md` | prose that reads as generated and ships because nobody scanned it |
| `workforce/skills/text-eval/SKILL.md` | `870e4c79` | `d52b3a0aace8d81f…` | `owf/skills/text-eval/SKILL.md` | prose that reads as generated and ships because nobody scanned it |
| `workforce/skills/timezone/SKILL.md` | `870e4c79` | `cd9694cfa916dc2f…` | `owf/skills/timezone/SKILL.md` | timestamps in the wrong zone on a UTC server, argued about instead of set |
| `workforce/skills/ui-design/references/design-quality-catalog.md` | `870e4c79` | `8700646d693ed2d1…` | `owf/skills/ui-design/references/design-quality-catalog.md` | an interface graded by taste, after it shipped, with no direction set before it was built |
| `workforce/skills/ui-design/references/direction.md` | `870e4c79` | `13c0a747da0b0f00…` | `owf/skills/ui-design/references/direction.md` | an interface graded by taste, after it shipped, with no direction set before it was built |
| `workforce/skills/ui-design/references/ergonomics-catalog.md` | `870e4c79` | `85fabeb6a050a9f7…` | `owf/skills/ui-design/references/ergonomics-catalog.md` | an interface graded by taste, after it shipped, with no direction set before it was built |
| `workforce/skills/ui-design/references/rendered-checks.md` | `870e4c79` | `1b073018440271c8…` | `owf/skills/ui-design/references/rendered-checks.md` | an interface graded by taste, after it shipped, with no direction set before it was built |
| `workforce/skills/ui-design/references/version.md` | `870e4c79` | `45965d8289d041e2…` | `owf/skills/ui-design/references/version.md` | an interface graded by taste, after it shipped, with no direction set before it was built |
| `workforce/skills/ui-design/SKILL.md` | `870e4c79` | `10aa8ba15150e62a…` | `owf/skills/ui-design/SKILL.md` | an interface graded by taste, after it shipped, with no direction set before it was built |
| `workforce/skills/working-files/SKILL.md` | `870e4c79` | `77eb53e8253ad3a7…` | `owf/skills/working-files/SKILL.md` | scratch files in the repo root that nobody can tell from the deliverable |
| `workforce/skills/decompile/SKILL.md` | `828d8f68` | `2d0200c18e7c5094…` | `owf/skills/decompile/SKILL.md` | a plan that names a packer or compiler nobody checked, and code read before any index exists, so a decompile spends days on the wrong problem |
| `workforce/skills/decompile/references/method.md` | `828d8f68` | `5e39238d6fc7ed28…` | `owf/skills/decompile/references/method.md` | a plan that names a packer or compiler nobody checked, and code read before any index exists, so a decompile spends days on the wrong problem |
| `workforce/skills/decompile/references/traps.md` | `828d8f68` | `2b1b6690ae299fd5…` | `owf/skills/decompile/references/traps.md` | a plan that names a packer or compiler nobody checked, and code read before any index exists, so a decompile spends days on the wrong problem |
| `workforce/skills/decompile/references/fingerprints.md` | `828d8f68` | `775f989d2a425304…` | `owf/skills/decompile/references/fingerprints.md` | a plan that names a packer or compiler nobody checked, and code read before any index exists, so a decompile spends days on the wrong problem |
| `workforce/skills/decompile/references/project-layout.md` | `828d8f68` | `80f0a5d2fd0899be…` | `owf/skills/decompile/references/project-layout.md` | a plan that names a packer or compiler nobody checked, and code read before any index exists, so a decompile spends days on the wrong problem |
| `workforce/skills/decompile/bin/wf-decompile-id` | `828d8f68` | `c240404dce0f712c…` | `owf/skills/decompile/bin/wf-decompile-id` | a plan that names a packer or compiler nobody checked, and code read before any index exists, so a decompile spends days on the wrong problem |
| `workforce/skills/decompile/scripts/index_starter.py` | `828d8f68` | `fa8669c9402d4871…` | `owf/skills/decompile/scripts/index_starter.py` | a plan that names a packer or compiler nobody checked, and code read before any index exists, so a decompile spends days on the wrong problem |
| `workforce/skills/decompile/scripts/check_anchors_template.py` | `828d8f68` | `b82e32e30342ecd2…` | `owf/skills/decompile/scripts/check_anchors_template.py` | a plan that names a packer or compiler nobody checked, and code read before any index exists, so a decompile spends days on the wrong problem |
| `workforce/skills/code-evaluator/agents/code-design-advisor/AGENT.md` | `fcb1c1af` | `627a261922124595…` | `owf/agents/code-design-advisor.md` (rewritten by `tools/port_agents.py`; registration, not a copy) | an abstraction added before anyone asked whether it already exists or will rot |
| `workforce/skills/code-evaluator/agents/deadcode-gardener/AGENT.md` | `fcb1c1af` | `5226786c16494545…` | `owf/agents/deadcode-gardener.md` (rewritten by `tools/port_agents.py`; registration, not a copy) | dead code kept because deleting it needed a second, unbiased reader |
| `workforce/bin/wf-code-eval` | `febaa8f0` | `c57c458cf40b2068…` | `owf/bin/wf-code-eval` | a review gate that stays closed after a review, or whose script is gone, with nobody told |
| `workforce/bin/wf-map` | `febaa8f0` | `066c687fa04e4a0c…` | `owf/bin/wf-map` | answering 'where in the code' by searching again rather than reading the map the files already hold |
| `workforce/bin/wf-memory` | `febaa8f0` | `be93c668472ee059…` | `owf/bin/wf-memory` | a rule kept only in a config store, invisible to the project and to every other session |
| `workforce/references/org-config.template.md` | `df0de899` | `97bc8d8dc21791e4…` | `owf/data/org-config.md` (rewritten: model pool, effort ladder, budget questions, lane table and employee overrides dropped; departments, tiers, role shapes, caps and markers kept) | a project config that becomes its own source of truth, so a re-audit reads a stale copy back and proposes a model pool the shipped template no longer offers |
| `workforce/bin/wf-task-tag` | `febaa8f0` | `8adacb8853a33feb…` | `owf/data/task-kinds.json` (generated by `tools/extract_task_kinds.py`: the seven KINDS, HEAD/HEAD_ONLY/JURY_ONLY and the ASKING/INJECTED/NOTIFICATION filters, patterns read from the compiled source) | seven regular expressions re-typed into another language drift at one `\b`, and a changed boundary is a silent classification difference |
| `workforce/bin/wf-heavy` | `e3fc57a8` | `8b0c07f8aa55d346…` | `owf/bin/wf-heavy` (rewritten: the owner is the OpenCode server, a job is a process group, and a shell is found by a mark in its environment; the detector and the lane are the source's) | every session's suites and browser runs at once, driving one machine to a load of 68 |
| `workforce/bin/wf-dispatch-guard` | `febaa8f0` | `e951ace61705b01d…` | `owf/plugin/precall.js` (rewritten in JavaScript on `execute.before`; the design-model guard is not carried, Q3) | a main session that does every edit itself and waits in the foreground while the user is queued |
| `workforce/bin/wf-turn-budget` | `febaa8f0` | `1c7d44a9a422bd16…` | `owf/plugin/turn-budget.js` (rewritten: the host counts the steps, so the rules are carried and the transcript arithmetic is not; the model set on an unpinned spawn is not carried, Q3) | a capped employee cut off before it had written down what it finished |
| `workforce/bin/wf-handoff-items` | `30a2aa3c` | `a2b292562c52e464…` | `owf/audit/handoff.py` (written here first to the agreed version 1 shape, then given the source's checks: titles, circles, resume lines, and the open rows no entry covers) | a handoff picked up as one line, its bundled bullets as one row each and its stopped jobs as none |
| `workforce/bin/wf-widen` | `febaa8f0` | `e2cad10dcc14d257…` | `owf/plugin/gate.js`, `owf/plugin/jury.js`, `owf/plugin/turn-end.js` (rewritten; the mechanisms are in `owf/data/mechanisms.tsv`) | a turn that ends with the channel its ask needed never opened |
| `workforce/bin/wf-settings-apply` | `febaa8f0` | `d0f6197095df2f0a…` | `owf/references/juror-prompt.md` (rewritten: the flag-file and transcript protocol replaced by `ctx.session.context`; read-only stated as the agent's permissions) | a juror that judges the turn from its own account, or can edit the thing it judges |
| `workforce/references/senses.md` | `febaa8f0` | `a1f701804e0f4d2d…` | `owf/references/senses.md` (rewritten: Claude tool and hook names replaced with OpenCode's; the mechanisms this port does not carry are named in the file rather than dropped) | a sense layer that tells a model to open a channel with a tool the host does not have, or judges a turn against a mechanism that was never wired |
| `workforce/references/org-config.template.md` | `df0de899` | `97bc8d8dc21791e4…` | `owf/data/org-config.md` (rewritten: model and effort tables removed for plan Q3) | an org whose departments, caps and markers live only in prose, so a re-audit cannot tell a configured tree from a fresh one and proposes a roster over the user's edits |
| `workforce/agents/doctrine-auditor/AGENT.md` | `df0de899` | `8282b875f684196b…` | `owf/agents/doctrine-auditor.md` (rewritten: the classes point at this repository's own invariants, tests and probes) | a rule written correctly and enforced nowhere, which its own author cannot see on a re-read |
| `workforce/agents/workforce-advisor/AGENT.md` | `df0de899` | `8c3f41135a95ff73…` | `owf/agents/workforce-advisor.md` (rewritten by `tools/port_agents.py`: no model or effort, and the tool list becomes enforced permissions) | a costly decision judged only by the session that already believes in it |
| `workforce/agents/workforce-coder/AGENT.md` | `df0de899` | `822a0a4f6ea1faa5…` | `owf/agents/workforce-coder.md` (rewritten by `tools/port_agents.py`: no model or effort, and the tool list becomes enforced permissions) | code handed to an agent with no order to run it, review it or stop its processes, in a project that hired nobody |
| `workforce/agents/workforce-designer/AGENT.md` | `df0de899` | `6cb78d2cb258f82d…` | `owf/agents/workforce-designer.md` (rewritten by `tools/port_agents.py`: no model or effort, and the tool list becomes enforced permissions) | visual work done by whoever was free, with no look at the project's own tokens or at the rendered result |
| `workforce/agents/workforce-lead/AGENT.md` | `df0de899` | `09e1af23cf67b336…` | `owf/agents/workforce-lead.md` (rewritten by `tools/port_agents.py`: no model or effort, and the tool list becomes enforced permissions) | a job that spans several kinds of work done in one context, or split between two agents editing one file |
| `workforce/agents/workforce-worker/AGENT.md` | `df0de899` | `da9a39a14d37a1d2…` | `owf/agents/workforce-worker.md` (rewritten by `tools/port_agents.py`: no model or effort, and the tool list becomes enforced permissions) | research reported from an unlisted set, on the word of what it was reading |
| `workforce/agents/workforce-writer/AGENT.md` | `df0de899` | `c278eff0a833f9db…` | `owf/agents/workforce-writer.md` (rewritten by `tools/port_agents.py`: no model or effort, and the tool list becomes enforced permissions) | prose shipped with invented facts and machine tells because no one was told to check it |
| `workforce/skills/app-demo/SKILL.md` | `febaa8f0` | `dfaa4c3727a9e5ae…` | `owf/skills/app-demo/SKILL.md` (edited: a local HTML file, no publish step, the floor checked by hand) | a request for a clickable mock-up answered with a page people read about it |
| `workforce/skills/app-demo/references/demo-style.md` | `febaa8f0` | `0ade49a20bb1afc3…` | `owf/skills/app-demo/references/demo-style.md` | a request for a clickable mock-up answered with a page people read about it |
| `workforce/skills/app-demo/references/template.html` | `df0de899` | `9f596bc283723930…` | `owf/skills/app-demo/references/template.html` (edited: a whole document with its own doctype, charset and viewport) | a request for a clickable mock-up answered with a page people read about it |
| `workforce/bin/wf-conform` | `febaa8f0` | `7934af62a7d0ba10…` | `owf/audit/conform.py` (rewritten; what it leaves out is listed at the head of that file) | a section reporting clean because it could not read its body |
| `workforce/references/procedure-for-procedures.md` | `febaa8f0` | `6178a616707f4c6b…` | `owf/references/handbook.md` (rewritten: the file shape, the rules and the length ceiling) | a handbook only its author can follow, and one ordered down to a length it cannot reach |
| `workforce/bin/wf-heal` | `febaa8f0` | `0981515d343eac92…` | `owf/plugin/heal.js` (rewritten: the record folders, the directive reminder and the job notes) | a record written into a folder nobody made, and a rule lost at the first compaction |
| `workforce/references/procedures/audit/step-1-survey.md` | `df0de899` | `20ad1cb00a7a69a7…` | `owf/audit/survey.py` (rewritten as a read-only module) | an org designed from a guess about the project |
| `workforce/references/procedures/audit/step-2-design.md` | `df0de899` | `59c5fb6b4325235b…` | `owf/audit/design.py` (rewritten: departments, roles and checks as a function of the survey) | a role hired with no check that could fail it |
| `workforce/references/procedures/audit/modes.md` | `df0de899` | `3c3fba974710829e…` | `owf/audit/cli.py` (rewritten: review by default, `--execute` to write) | a review that creates state |
| `workforce/references/procedures/wrap.md` | `febaa8f0` | `d9b42bd104b28b38…` | `owf/commands/wrap.md` (rewritten) | a release whose note was recalled instead of read from the commits |

| `workforce/references/evaluators.md` | `febaa8f0` | `80a358a59a48d383…` | `owf/references/evaluators.md` (edited: quarantined historical reference; Claude Code paths and unported `wf-*` tools kept for provenance only) | code, text and security work reviewed by taste instead of against a recorded catalog |
| `workforce/references/verification.md` | `febaa8f0` | `dc47032b1169fe02…` | `owf/references/verification.md` (edited: quarantined historical reference) | a verification section that names no check, or a check never observed failing |
| `workforce/references/enforcement.md` | `febaa8f0` | `7433c8f4f8943e2f…` | `owf/references/enforcement.md` (edited: quarantined historical reference) | a rule that exists only in prose, enforced nowhere |

### Authored here, not imported

These ship but claim no source hash, because there is no source file to hash. A file rewritten from
one source file also has a row above, so a later change to that source shows as stale.

| carried as | provenance | hash | note |
|---|---|---|---|
| `owf/agents/owf-juror.md` | authored here | n/a | prompt ported from `workforce/bin/wf-settings-apply:329-430` (`AGENT_HOOKS["wf-widen-agent"]`), including the four incident jurors; Read, Grep and Glob only, no shell |
| `owf/plugin/record.js` | authored here | n/a | idea and rules from claude-workforce 1.126.1 (`wf-widen` `record_digest`, the prompt in `wf-settings-apply`) and pi-workforce 1.4.1 (`recordSection`); the file of cut items is this host's, because the juror has no shell | a claim proven in an earlier turn refused as never run, and a long turn whose proof was cut off |
| `owf/plugin/files.js` | authored here | n/a | the rule is pi-workforce's (`pwf/plugin/state.ts`, `atomicBytes` and `appendOwnedJsonl`): a whole file by rename, an append with O_NOFOLLOW | a link a clone brings, through which the plugin wrote its state over a file of the user's; and a pipe or a device at the name of a file the plugin reads, which held the server or filled the memory |
| `owf/audit/gitsafe.py` | authored here | n/a | the switches, the environment and the limit of `owf/plugin/git.js`, for the Python side | a prepared `.git` starting a program, or taking all the memory, when a command here asks git |
| `owf/audit/publish.py` | authored here | n/a | port of `pwf/bin/release_engine.py` of pi-workforce at `207d167`, with the census and the note that `bin/owf` held before. Changed for this host: a project without a version tag gets the bare version and no `v`, a whole status line can be replaced, git is asked through `gitsafe.py`, a release file behind a link is refused when a commit follows, the release commit is compared with the files and the message that were written, and the push is held to the branch, target, remote and repository that were shown, only the draft that was shown is written, and a command that the report gives the user is one that loses none of his work | a half-done release that a second `/wrap` called nothing to release, a tag left by a refused push and published later, commits and tags going online that nobody was shown, and a missing login or a taken tag noticed only after the push. Since 2026-12-30 also a hook, an amend, a change that `git status` hides, a local tag with other words or a switched branch or address, which put online what nobody was shown |
| `owf/plugin/git.js` | authored here | n/a | the settings `owf/map/cli.py` already gave git, those that stop a signature check and the fetch of a missing object, and a limit of 1 GiB on the process | a project's own git config starting a program after every edit; a prepared `.git` making git take all the memory at a prompt |
| `owf/plugin/jury.js` | authored here | n/a | runner pattern read from `codex-workforce/cwf/lib/cwf_juror.py:87-115` (nested, read-only, parse the last verdict); the payload composes the four blocks from `ctx.session.context` instead of reading the upstream flag file, and the verdict is the contract's text, not that adapter's JSON |
| `owf/references/cost.md` | authored here | n/a | the jury had no measured price on this host, so shipping it on would have been a spend argued from adjectives; the page records three live samples and how each record carries its own numbers |
| `owf/audit/survey.py` | authored here | n/a | rewrite of `workforce/references/procedures/audit/step-1-survey.md` § Step 1 and `workforce/bin/wf-census:677-729`: the survey list and the declared `.censusignore` rule as a read-only module that returns languages, manifests, declared commands, skills, agents, docs, instructions and git history, and runs none of the project's code. The defect is an org sized from a hand count or a guess, and a census that counts its own fixtures because exclusions were inferred instead of declared |
| `owf/audit/design.py` | authored here | n/a | rewrite of `workforce/references/procedures/audit/step-2-design.md` and `workforce/references/org-design.md`: the department, role and verification rules as a deterministic function of the survey. A role with no check says `Verification: none found`; a command is a Mechanic, not a hire; the 3 to 8 range is a bound, not a quota. The defect is a plausible-looking check nobody declared, and a roster padded from a directory name |
| `owf/audit/chart.py` | authored here | n/a | rewrite of `workforce/references/org-chart-format.md` § Chart layout and `workforce/bin/wf-org-chart`'s owned-write rule: the dated header, chain of command, departments, roles and Mechanicals table, and an ownership record that refuses to overwrite a hand-edited chart. The defect is a generated chart that replaces a user's edit, and a project config that a second audit rewrites under the user |
| `owf/audit/cli.py` | authored here | n/a | rewrite of the audit's review/execute fork (`workforce/references/procedures/audit/modes.md`): review prints the chart and writes nothing; execute writes the config once and regenerates the chart; a `declined` marker silences both. The defect is a review mode that creates state, and an execute that turns a user's config into a generated file |
| `owf/audit/hire.py` | authored here | n/a | rewrite of `workforce/references/handbook-templates.md` (IC template) and `workforce/references/procedures/hire.md`: the handbook body filled from the role, the frontmatter and permissions derived from Scope, and the owned write under `.opencode/agents/`. The defect is a handbook that ships with its scope as prose, an IC that can spawn because nothing denied it, and a generated agent overwritten after a hand edit |
| `owf/audit/org.py` | authored here | n/a | rewrite of `workforce/references/org-chart-format.md` section Chart layout and `workforce/references/procedures/org.md` section Mode: index: the chart is a derived cache and the files are the source of truth, so the read reports both directions of disagreement. The defect is a chart that lists a role nobody hired, and an agent that exists with no chart entry, both of which read as a complete org |
| `owf/audit/lint.py` | authored here | n/a | rewrite of `workforce/references/verification.md` § The rule (`:17-29`) and § What this does NOT relax (`:120-123`): every generated agent's `## Verification` must name a literal command whose executable is on PATH or whose script exists under the project, or say `none found` with the reason. The defect is the tier table's own rejected row, `"Review the output for quality"`, written into a handbook and read back as verification |
| `owf/audit/probe.py` | authored here | n/a | rewrite of `workforce/references/handbook-templates.md` § The cold reader and `workforce/bin/wf-handbook-cold-reader`: one real ask through `opencode run --standalone --agent <role> --archived --format json`, and the verdict is a completed tool call, not a score. It runs with a config copy that holds `opencode.json` and `cli.json` and no plugin, so the probe turn is not docketed or juried, and it refuses a map-form `permissions` block before spending a run. The defect is a handbook that reads plausibly and stops to ask, and an agent file the host cannot find at all (F13) |
| `owf/plugin/dispatch.js` | authored here | n/a | rewrite of `workforce/bin/wf-task-tag`'s `DISPATCH_LINE` (`:4208-4235`): one prose line appended to the prompt, naming the chart's roles and the `task` tool, or saying the project has no org. The chart is read by marker and capped; agent files alone are not an org. Prose, never a gate, because a hook has no model. The defect is a session that does the work itself while a hired employee sits idle, and a project with agent files read as a company it does not have |
| `owf/plugin/tz.js` | authored here | n/a | rewrite of the timezone skill's service-environment write: the project's zone is read from `.opencode/workforce/timezone` or a `"timezone"` key, and `shell.hook("create.before")` puts it on the shell's env. A shell that already carries `TZ` keeps it, and a malformed zone is refused rather than passed through. The defect is a project in one zone whose commands ran in another, with a bad `TZ` printing UTC as if it worked |
| `owf/commands/wrap.md` | authored here | n/a | rewrite of `workforce/references/procedures/wrap.md`: the session's commits become one version, the census is derived from git rather than recalled, the note is written from the commit subjects (`owf release --bump`), and the two prose sections a commit cannot supply are filled from what the session measured. The upstream question (roll every per-commit bump into one) becomes a bump-level question, because this port never bumps per commit. The defect is twelve version numbers from one session with no change record, which the upstream measured on 2026-09-10. Since 2026-12-27 it also commits, pushes and publishes, by the user's direction; the upstream stops at a local tag. Since 2026-12-30 the steps are those of pi-workforce at `207d167`: it looks first, shows every commit and file that goes online, and finishes a release that is only half online |
| `owf/plugin/heal.js` | authored here | n/a | rewrite of `workforce/references/procedures/session-start.md` § the record tree and the directive reminder: the four bookkeeping directories are created when the location loads, and one session instruction (`owf.directives`) names the immutable-block rule so a compaction cannot summarize it away. The defect is a plugin that fails on its first write because its directory is missing, and a directive rule that lived only in a transcript a summary replaced |
| `owf/plugin/directives.js` | authored here | n/a | rewrite of `workforce/bin/wf-protect-directives`: the guard runs in the permission hook, before the write, and judges the edit's own patch (`metadata.files[].patch`, F23) against the lines inside `<!-- origin: user \| immutable: true -->`. A change inside a block is refused with a message the model reads; a change around it is allowed. The upstream runs after the write against a stored hash and can only report drift, and its column-0 marker rule is kept because an indented marker is documentation. The defect is a user's immutable paragraph quietly rewritten by an employee, reported only after the fact |
| `owf/plugin/issues.js` | authored here | n/a | rewrite of the issue ledger in `workforce/bin/wf-task-tag:960-4433` (`THE ISSUE LEDGER`, the checklist, `add_issue`, `absorb_items`, `carry_forward`): one file per session under the project, one issue per admitted ask, the ask's own text and title (the list the user reads), a fallback item for a message the session never itemized, the session's rows and the gate's channel debt, a closure with `state: closed` and `closed_at`, and the project index. `index.json` and the display are carried in `owf/plugin/asks.js`; the mechanism rows are `owf/data/mechanisms.tsv`. `track_message`, `judge_issue`, the `stale_*` heal, `restore_carried` and `late_marks` remain OPEN there. The defect is an issue erased by the next message, so work handed back after its turn arrived with nothing left to judge it against |
| `owf/plugin/worklist-continue.js` | authored here | n/a | user direction 2026-12-12, deliberately against `wf-widen`'s "the asks checklist never blocks" (ef16aca): a turn that ends with session-written rows still open is sent one message naming them, bounded by five per user turn, with standings, questions, and running children exempt. The defect is a session that stops halfway through a list the user can see. The cap is the guard: without it this is the runaway whose removal produced the source's rule |
| `owf/plugin/worklist-continue.js` (guard) | authored here | n/a | the same file's test: a row that cannot close (standing) never triggers, a question is a handoff, and the cap ends the loop with `exhausted` named |
| `owf/plugin/asks.js` | authored here | n/a | rewrite of `workforce/bin/wf-task-tag`'s checklist half: the per-message file the session writes (`checklist_items`, `checklist_titles`, `checklist_head`), the status words (`status_word`, `item_done`, `DONE_STATUSES`), the absorb (`absorb_items`, `absorb_carried`, `absorb_titles`), the carry (`carry_forward`, `untitled_issues`), the index (`refresh_index`, `indexRows`), the labels (`working_label`, `shown_status`) and the display (`SHOW_LIST`, `render`). The defect it prevents is the one the user reported: a work list that could not say what the turn was working on, because the ask was stored as a digest and the issue had no rows of its own. P21 measured the tool result's shape and P22 the lifecycle; the display instruction rides the prompt entry because F33 measured that an entry put mid-turn does not reach the same turn |
| `owf/plugin/asks.js` (`held`) | authored here | n/a | the first step of the held row of pi-workforce 1.6.0 (`pwf/references/work-list.md` § A held row): the status, its display, and every place that plans, orders or counts open rows. The check of the user's quote and the freeing by the plugin on a typed go are not carried; the session frees the row. The defect is "wait with the deploy until I say go": no status meant that, so the row stayed open and the plugin planned the deploy and then ordered it |
| `owf/audit/roster.py` | authored here | n/a | rewrite of `workforce/references/procedures/roster.md`: the company reconciled from the chart and `.opencode/agents/**`, never from the chart alone, with every disagreement as a row. The budget and lane blocks are dropped (one model inherited, Q3), `Released` and `Loadable` are dropped as claims this release cannot make, and a map-form permissions file is named unloadable (F13). The defect is a roster that lists ghosts as employed, or that silently drops what it could not parse |
| `owf/references/handbook.md` | authored here | n/a | rewrite of `workforce/references/handbook-templates.md` (IC template) and `workforce/references/procedure-for-procedures.md` sections File shape, Directives, The rules and The handbook length ceiling: the section order, the cold-reader rules, the verification protocol and the caps defaults, with the Claude frontmatter, ORG-RECORD, Backed by peers, Sources and trigger/reference output shapes removed. The defect is a handbook that reads plausibly but cannot be executed cold: a check nobody declared, a guardrail no one can quote, or a role that cannot tell where its artifact goes |

| `owf/audit/ratchet.py` | authored here | n/a | rewrite of `workforce/bin/wf-ratchet`: findings-keyed baseline, the four verdicts (improved, carried, inherited, regression), capture that preserves the human state/why columns with an escaped pipe, exit 1 only on a regression. The detector is a parameter; this port feeds it `owf preflight`. The defect is a count that cannot tell "fixed one, introduced one" from "nothing changed" |
| `owf/audit/skill_match.py` | authored here | n/a | rewrite of `workforce/bin/wf-skill-match`: frontmatter/heading parsing, the stoplist and stem rule, a name hit weighted over description hits, exclusion rather than recognition, a deterministic candidate list with `why_matched`. The defect is four skills that existed on the host and were never matched to the role that needed them |
| `owf/audit/apply.py` | authored here | n/a | rewrite of the contract in `workforce/bin/wf-apply`: the six preconditions as declared fields, display by default, `--execute` as consent, one reversal artifact written before any edit, revert, and the canary record writer. The `claude -p --agents` runner is a named gap. The defect is a detector with no remedy, and an auto-applied edit with no way back |
| `owf/audit/census.py` | authored here | n/a | rewrite of `workforce/bin/wf-census`: computed registry/marker/hook counts, collisions and unreadable trees exit 2, a display-by-default manifest. The defect is a hand-derived count that was wrong three times, and a validator exiting 0 on a tree it could not read |
| `owf/audit/passages.py` | authored here | n/a | rewrite of `workforce/bin/wf-passages`: IDs from headings, the record line, the legacy stamp floor, current/stale/missing/unknown matching, add-only. Template and history are parameters. The defect is a whole-file stamp sending a current handbook to audit, and an audit restamping everything for one paragraph |
| `owf/audit/checkrun.py` | authored here | n/a | rewrite of `workforce/bin/wf-checkrun`: RESOLVED/DEAD by file existence, the DECLARED Check:/Negative: rule, masked illustrations, nothing executable. The defect is a handbook naming a check that does not exist, and a tool that ran `rm -rf` out of a DO-NOT-RUN illustration |
| `owf/audit/org_chart.py` | authored here | n/a | rewrite of `workforce/bin/wf-org-chart`: parse, validate markers/duplicate rows/ghosts, query by department and tier, transform only through the ownership record. The defect is a chart nobody can read, and a header restamped over a hand edit |
| `owf/audit/ledger.py` | authored here | n/a | rewrite of `workforce/bin/wf-ledger`: the personnel record store, index, consult, accept/supersede and check; one unreadable record is named rather than taking the check down. The defect is a record store whose history a rewrite erases |

| `owf/audit/companion.py` | authored here | n/a | rewrite of `workforce/bin/wf-companion`: generate, migrate and refresh a role's companion files, proving each moved passage, preserving customized text and pinning the directives mirror. The shipped doctrine it reads is absent here, so the builders report `UNREADABLE` and tests build a fixture tree |
| `owf/audit/stamp.py` | authored here | n/a | rewrite of `workforce/bin/wf-stamp`: the stamp line, the contract digest, release states, staged paths, the audit gate and `--versions`. Inputs written by other wave-4 scripts are parameters. The defect is a stamp written without evidence, and a downgrade accepted |
| `owf/audit/verdicts.py` | authored here | n/a | the write half of `workforce/bin/wf-org-chart`'s `_table_rows` reader (source 325-345) and the `probe-verdicts.tsv` record `org-chart-format.md` § What `wf-org-chart` writes names. The defect is a probe verdict that exists only in a terminal, so no role can chart it and `wf-stamp --released` has no record to release against |
| `owf/audit/release.py` | authored here | n/a | rewrite of `workforce/bin/wf-org-chart`'s `collect_verdicts`, `latest_verdicts`, `release_line` and `release_states` (source 256-582, 776-784): the four verdict records, the interval rule that orders them, and the refusal to resolve a conflict toward PASS. The EMP read is the simple table row. The defect is a release claimed in prose while a later FAIL sits on disk, and an open probe read as a pass |
| `owf/audit/conform.py` | authored here | n/a | rewrite of `workforce/bin/wf-conform`: validate agents, skills, chart, markers and handbooks section by section, reusing the port's parsers, with the exit contract (0 clean, 1 findings, 2 unreadable). The defect is a section reporting clean because it could not read its body |

## Source pins

| Repository | Commit | Date | Version |
|---|---|---|---|
| `claude-workforce` | `870e4c79` | 2026-12-08 | 1.110.0 |
| `claude-workforce` (decompile only) | `828d8f68` | 2026-12-20 | 1.113.0 |
| `claude-workforce` (rows re-read on 2026-12-23) | `df0de899` | 2026-12-23 | 1.118.0 |
| `claude-workforce` (`wf-settings-apply` only) | `05c9196b` | 2026-12-23 | 1.119.0 |
| `claude-workforce` (the work list and the handoff) | `30a2aa3c` | 2026-12-24 | 1.121.0 |
| `claude-workforce` (`wf-heavy`, `wf-dispatch-guard`) | `e3fc57a8` | 2026-12-24 | 1.122.0 |
| `claude-workforce` (history rewritten; 1.122.1) | `febaa8f0` | 2026-12-24 | 1.122.1 |
| `codex-workforce` | `e3f0b52` |, | 0.1.57 (read for the adapter precedent, nothing imported) |

`codex-workforce` is not a source of files. It is cited because it is the measured cost of the
road not taken: an adapter that translates a host instead of using it, still incomplete after
15,706 lines of new Python (`codex-workforce/RESUME.md:4`).

## What is deliberately not imported

`plan/conversion-inventory.md` §2 records every drop with the host fact that makes it needless.
Two are worth repeating here because they look like omissions until the reason is read:

- **`workforce/references/platform.md`**, 801 lines of measured Claude Code facts. Its *method* is
  the model for `owf/platform.md`; its *facts* are about a host this project is leaving. Importing
  them would make every gate rest on a measurement of something else.
- **`workforce/bin/wf-settings-apply`**, 3,741 lines whose job is to write `.claude/settings.json`
  surgically. There is no such file here; `install` writes `opencode.json`, which is JSON, reloads
  live, and needs no span parser.

### The re-pin of 2026-12-21, `870e4c79` to `fcb1c1af`

Ten rows, seven source files. What changed upstream in each, and what was carried:

| Source | Changed upstream | Carried |
|---|---|---|
| `wf-task-tag` | a closed issue reopens when its list gains open work | yes, `absorbFile` in `owf/plugin/asks.js` |
| `wf-task-tag` | the dispatch line names the shipped designer and advisor agents | no, neither agent ships here. The seven kinds are unchanged |
| `org-config.template.md` | model lanes, effort levels, the advisor's model | no, one model is inherited (Q3) |
| `code-design-advisor`, `deadcode-gardener` | the `model:` line | no, same reason |
| `handoff/SKILL.md` | a stopped audit resumes from its own record | no, `owf audit` has no run to resume |
| `shared-artifact/SKILL.md` | clickable demos go to the `app-demo` skill | no, `app-demo` does not ship here |
| `wf-settings-apply` | two comments about Claude Code hooks | no |

Only these rows were compared. What was new upstream in that range is decided in § Reviewed and not
carried.

### The re-pin of 2026-12-23, `fcb1c1af` to `df0de899`

| Source | Changed upstream | Carried |
|---|---|---|
| `shared-artifact/SKILL.md` | clickable demos go to the `app-demo` skill | yes, the skill ships here now |
| `org-config.template.md` | the built-in advisor setting is retired, and its model moves to an agent's pin | no, one model is inherited (Q3) |
| `wf-settings-apply` | hooks for `wf-heavy`, the `advisorModel` key removed, `idleCompaction` turned off (1.119.0) | no, all three edit Claude Code's `settings.json`. The juror prompt it is cited for did not change |
| `doctrine-auditor/AGENT.md` | the two classes for an amendment | no, see `amend.md` below |
| `wf-conform`, `procedure-for-procedures.md` | an IC far above its reachable floor is ordered down to it | yes, `NEAR_FLOOR_RATIO` in `owf/audit/conform.py` |
| `wf-heal` | the CPU share, and the advisor setting removed | no, see `wf-cpu-share` below and `wf-settings-apply` |
| `wrap.md` | a release is a pushed tag with a published GitHub release | in part: since 2026-12-30 `owf update --check` asks the tree's remote for a newer version tag. `owf update` still pulls the source tree and reads no GitHub release |
| `step-1-survey.md`, `step-2-design.md`, `modes.md` | reasons reworded, history moved out, the run record named | no, no rule changed |

### The re-pin of 2026-12-24, `05c9196b` to `6b555140` (1.120.0)

| Source | Changed upstream | Carried |
|---|---|---|
| `wf-heavy` | a browser started through other files is heavy, and a job holding the graphics chip is reported while it runs | yes. The plugin sends the report itself, because it lives in the server |
| `wf-bg-watch` | the same reading for background commands the detector missed | yes, as `wf-heavy --watch`; the rest of the script is below |
| `wf-task-tag` | hands the report over at the next message | no, the plugin does not wait for one. The seven kinds are unchanged |

### Taken from 1.126.1 (`5f10ab24`) on 2026-12-29, without a re-pin

| Source | Changed upstream | Carried |
|---|---|---|
| `wf-handoff-items` `origin`, `wf-task-tag` `git_holders` | a handoff counts as written here only when every repository that holds it answered and none tracks it | yes, in `owf/audit/handoff.py`, with `owf handoff origin` for the skill's own step. The other changes since the pin were not read, so the pin stays where it is |

### The re-pin of 2026-12-24, `e625472f` to `30a2aa3c` (1.121.0)

| Source | Changed upstream | Carried |
|---|---|---|
| `wf-handoff-items`, `handoff/SKILL.md` | a handoff's items as data, loaded one row each | yes, in the shape both projects agreed. A decision loads as `blocked` here, because an open row makes the plugin continue the turn |
| `wf-task-tag` | an order whose item numbers match nothing marks no row; the reply sentence is known by its command; forty carried rows, not twenty, and a count of the ones cut | yes, except the count: this list cuts nothing |
| `wf-widen` | the end-of-turn board lists a pick-up's rows | no, the list here has always shown every row |
| `wf-turn-budget`, `wf-settings-apply` | the list is shown after a failed shell call, through a second hook | no, one hook fires for both here (F53) |

### The re-pin of 2026-12-24, `30a2aa3c` to `e3fc57a8` (1.122.0)

| Source | Changed upstream | Carried |
|---|---|---|
| `wf-heavy` | one more place in the queue for the browser runs of one named session, and a heat stop for whichever job starts second | half, by the user's choice: a job here respects that place, the limit of two and the heat stop. No OpenCode session can hold the place |
| `wf-dispatch-guard` | its header names the new setting | no, nothing else changed |

### The re-pin of 2026-12-25, `e3fc57a8` to `febaa8f0` (1.122.1)

Upstream rewrote its public history on 2026-12-24 and released 1.122.1 to remove
project-specific names from the public files. Commit ids cited before this point were
remapped to the rewritten history: `9f97ce96` became `870e4c79`, `2670d1d8` became
`828d8f68`, `a46518fc` became `fcb1c1af`, `4af850a5` became `df0de899`, `48e5f8d2`
became `05c9196b`, `10ef607a` became `6b555140`, `ae14f626` became `e625472f`,
`16849be7` became `30a2aa3c`, and `7c0f438e` became `e3fc57a8`. The sha256 prefixes
for rows whose source text was scrubbed are re-read at `febaa8f0`.

| Source | Changed upstream | Carried |
|---|---|---|
| `workforce/bin/wf-task-tag` and the other eighteen rows named stale by `owf checksums` | project names in comments and references replaced with plain descriptions; behaviour unchanged | no rule changed. The pinned task-kind table still regenerates byte for byte from the pinned source content |

The whole watched tree was read through `febaa8f0`; no new watched file appeared under `workforce/bin`, `workforce/agents`, `workforce/skills`, `workforce/references` or `workforce/commands` beyond the rows and dispositions already listed.

## Reviewed and not carried

Upstream files that changed after the `UPSTREAM-REVIEWED` commit and have no row above, each with the
reason it is not here. `not carried` means the rule has no subject on this host. `deferred` means it
would be useful here and waits on something, which the reason names. Write every path out: a family
covered by a wildcard would hide the next file added to it. Read through `febaa8f0` (1.122.1).

| source | decision | reason |
|---|---|---|
| `workforce/bin/wf-model-lanes`, `workforce/references/procedures/model-map.md` | not carried | one model is inherited by every agent (Q3), so there is no lane, no pin and no superseded model to move |
| `workforce/bin/wf-audit` | not carried | it resumes an audit that stopped partway. `owf audit` is one short command with the same output every time, so there is no run to resume |
| `workforce/references/procedures/audit.md`, `workforce/references/audit-setup.md`, `workforce/references/procedures/audit/step-0-setup-gates.md`, `workforce/references/procedures/audit/step-1b-census.md`, `workforce/references/procedures/audit/step-1c-objective.md`, `workforce/references/procedures/audit/step-3-dispositions.md`, `workforce/references/procedures/audit/step-4-chain-of-command.md`, `workforce/references/procedures/audit/step-4b-canary.md`, `workforce/references/procedures/audit/step-5-author.md`, `workforce/references/procedures/audit/step-5-iface.md`, `workforce/references/procedures/audit/step-5-stamp.md`, `workforce/references/procedures/audit/step-5c-recruit-remediate.md`, `workforce/references/procedures/audit/step-5d-doctrine-refresh.md`, `workforce/references/procedures/audit/step-5g-edges.md`, `workforce/references/procedures/audit/step-5h-pre-simplification-heal.md`, `workforce/references/procedures/audit/step-6-e-evaluator-seed.md`, `workforce/references/procedures/audit/step-6-execute.md`, `workforce/references/procedures/audit/step-6-f-evaluator-retire.md`, `workforce/references/procedures/audit/step-6-g-pin-guard-retired.md`, `workforce/references/procedures/audit/step-6-h-hooks.md`, `workforce/references/procedures/audit/step-6-m-model-pins.md`, `workforce/references/procedures/audit/step-6-s-reduce-and-stage.md`, `workforce/references/procedures/audit/step-6a-canary-reattempt.md`, `workforce/references/procedures/audit/step-6b-discharge.md`, `workforce/references/procedures/audit/step-6c-sweep.md`, `workforce/references/procedures/audit/step-6p-prune.md`, `workforce/references/procedures/audit/step-7-close.md` | not carried | the steps of the upstream's model-driven audit. `owf audit` replaces them with code, and the changes in this range are run-record bookkeeping, model questions and history moved to another file |
| `workforce/references/invariants.md` | not carried | the `INV-` lines that audit prints at its close. This project's invariants are in `plan/opencode-workforce.md` § Hard invariants |
| `workforce/bin/wf-artifact-style` | not carried | it guards the `Artifact` tool, which this host does not have (F31). The `app-demo` skill routes by its description instead |
| `workforce/bin/wf-due` | not carried | it asks whether an update leaves a project owing an audit, and there is no convert-then-audit cadence here |
| `workforce/bin/wf-prune` | not carried | what a finished run leaves behind is the `working-files` skill's job here, and `owf audit` makes no run folder to prune |
| `workforce/bin/wf-bg-watch` | deferred | it reports a background shell that has hung. Its graphics reading is carried in `owf/bin/wf-heavy`; the hung-shell report has no equivalent here, and `--watch` is where it would go |
| `workforce/bin/wf-cpu-share` | deferred | it pins the process tree of one Claude session to a share of the CPU. Every OpenCode session runs under one shared server, so the same act would confine them all. It needs a design that limits each shell call |
| `workforce/references/procedures/amend.md` | deferred | the two classes the second reader sorts an amendment into. There is no `amend` command here, so nothing would send the auditor an amendment; the carried `doctrine-auditor` leaves the same section out |
| `workforce/references/procedures/review.md` | deferred | one sentence, naming the line count a split goes down to. `owf conform` prints that count; there is no `review` command to repeat it |
| `workforce/references/procedures/disband.md` | deferred | there is no `disband` command here. The change is about two Claude Code settings its installer writes |
| `workforce/references/procedures/hooks.md` | not carried | a table of Claude Code hook registrations. `owf hooks` reads the plugin files instead of a table |
| `workforce/references/procedures/update.md`, `workforce/references/procedures/verify.md` | not carried | both describe the upstream installer and the Claude Code settings keys it writes and removes. `owf update` and `owf verify` have no settings file to manage |
| `workforce/references/platform.md` | not carried | measured facts about Claude Code. This host's facts are in `owf/platform.md` |
| `workforce/references/version.md` | not carried | the upstream's own version number and release checklist |
| `workforce/bin/wf-account-sync`, `workforce/bin/wf-apply`, `workforce/bin/wf-bash-stdin`, `workforce/bin/wf-catalog`, `workforce/bin/wf-census`, `workforce/bin/wf-checkrun`, `workforce/bin/wf-chooser`, `workforce/bin/wf-claude-md`, `workforce/bin/wf-code-origin`, `workforce/bin/wf-companion`, `workforce/bin/wf-ledger`, `workforce/bin/wf-org-chart`, `workforce/bin/wf-org-sync`, `workforce/bin/wf-passages`, `workforce/bin/wf-permissions`, `workforce/bin/wf-protect-directives`, `workforce/bin/wf-ratchet`, `workforce/bin/wf-remainder`, `workforce/bin/wf-seed`, `workforce/bin/wf-stamp`, `workforce/bin/wf-turn-ledger`, `workforce/bin/wf-upstream`, `workforce/bin/wf-web-grant`, `workforce/references/claude-md.md`, `workforce/references/conversion-taxonomy.md`, `workforce/references/deferred.md`, `workforce/references/directives.md`, `workforce/references/legacy-markers.md`, `workforce/references/org-design.md`, `workforce/references/passes.md`, `workforce/references/principles-history.md`, `workforce/references/prior-art.md`, `workforce/references/procedures/checksums.md`, `workforce/references/procedures/discharge.md`, `workforce/references/procedures/hire.md`, `workforce/references/procedures/org.md`, `workforce/references/procedures/sweep.md`, `workforce/references/recruiter.md`, `workforce/references/staging.md`, `workforce/references/templates.md` | not carried | 1.122.1 only rewrites project names in comments and references. These scripts and reference pages are not carried as upstream source text; the rules among them that ship are rewritten under `owf/` (see § Authored here, not imported), and their behaviour is unchanged |

## How a row is checked

```sh
# the source text still hashes to what the row claims
git -C ~/lab/claude-workforce show febaa8f0:workforce/skills/blueprint/SKILL.md | sha256sum
```

A row whose hash no longer matches is a stale citation, not a silent import. `owf checksums` reports
the mismatches rather than repairing them, because a rewritten source is a decision, not a typo.
