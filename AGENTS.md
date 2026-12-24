# opencode-workforce: session start

This repository holds a **plan**, not yet a build. Read these two files, in this order, before
doing anything else:

1. `/home/francis/lab/opencode-workforce/plan/opencode-workforce.md`, the build tracker.
   Read **§ Status** first, then **§ Resume**, then the current stage.
2. `/home/francis/lab/opencode-workforce/plan/conversion-inventory.md`, the conversion ledger.
   Read it when the question is "what happens to `<file>`" or "did we forget `<mechanism>`".

Then work the current stage's open items in order, stopping at any human gate before it.

## Rules that must survive a lost context

- **Native, not a wrapper.** No Claude-shaped payload is synthesized at runtime. No transcript
  conversion, no `.claude` path patching. `claude-workforce` is a library read for content and
  provenance, never an engine this project imports or executes.
- **`.claude/` is read-only, everywhere.** Never write under `.claude/`. Never create, edit, or
  delete `CLAUDE.md`. In a project that already has `AGENTS.md`, do not edit it either; put
  `"instructions": ["CLAUDE.md"]` in `.opencode/opencode.json` instead.
- **No gate without a measured fact.** A rule ships only after a probe records the host behavior
  it depends on in `owf/platform.md`. An unmeasured fact is written as DOCUMENTED and may not gate.
- **Verification outranks turn latency.** A seated jury or gate may hold the turn open; that wait
  is intended. The work list yields to a seated jury and runs only after its verdict, because
  redoing a turn costs more than waiting. Do not move the jury to the background to keep the loop
  fast.
- **All shell scripts run in the background, except a workforce function whose confirmation gates
  the next step.** Every script run (install, tests, e2e, probes, audits) starts detached with its
  output captured; the session keeps working and answering while it runs, and reads the result when
  it lands. A script that belongs to a workforce function and whose result must be confirmed before
  the work can proceed is waited on: `owf verify` after an install, `owf audit --execute`, a hire or
  convert that writes the project. A script that holds the turn without gating the next step is the
  defect this rule prevents. A script file is never edited while a run of it is in flight: bash
  re-reads the file as it goes, so the edit changes the running program and the proof dies mid-file.
  Copy it, or wait for the run to finish.
- **The work list is data, printed by the script.** Every task carries its `status` on the
  issue record (`open`, `working`, `blocked`, `standing`, or a closed word), and the
  renderer (`owf/plugin/asks.js` `render`) prints every non-closed row, one per line, with
  its label. The reply relays that output verbatim. Do not carry the display's rules in
  prose or in memory: a rule can be forgotten, the row and the renderer cannot.
- **Every reply ends with the work list block.** Open items with their status changes, the last
  gate or jury verdict, and the next action. The block is how the user sees what is being worked
  on and where the direction changed; a reply without it hides the loop.
- **The unit of conversion is the rule, not the file.** Every carried script gets a provenance row
  naming the defect it exists to prevent. A rule that cannot name its defect does not cross.
  A new or changed upstream file needs a row or a recorded decision in `owf/provenance.md`;
  `owf checksums` names the ones that have neither.
- **A handoff or a plan becomes one row per entry.** Picking one up puts every `## Open items`,
  every `## Waiting on the user` entry and every open step on the work list as its own row
  (`owf/references/work-list.md`). One generic row such as `continue the handoff` hides what is
  next, cannot be ticked, and leaves a continuation with nothing to name: it is the defect this
  rule prevents, measured on 2026-12-12.
- **A handoff is a projection of the work list.** Every `## Open items` and `## Waiting on the
  user` entry is on the list; a new handoff is written from the current list and the tree, the
  open handoff is folded into it, and no older handoff is left open. An orphaned or unupdated
  handoff list is the defect this rule prevents.
- **A blocked row is re-checked against the current schema or docs before it is believed.**
  Fetch the config schema or the page, quote the key and its offset or line, and correct the
  row when the doc disagrees with the note. An old note naming a key the host no longer uses
  is the defect this prevents: on 2026-12-13 `maxTurns` turned out to be `agents[].steps`
  (`https://opencode.ai/config.json`, offset 37393), and two pre-call rows were settled as
  ABSENT by quoting the plugin docs' `execute.before` line.
- **One writer per repo.** The writer is the session below; another session may read, propose
  and report, but does not commit. Ownership moves only by a written handoff row naming the
  new writer. The source's T2 says the same at the task level: never two agents on one tree.
  Writer from 2026-12-13: `ses_d94569324ffeVXcmc0ETPDlBnh` (user's choice, after
  `ses_d9342bcf` and this session both committed here within the same hour).
  Writer from 2026-12-23: Claude Code session `c59cfe81` (the user's go-ahead on Stage 13), until
  Stage 13 closes or the user names another.
- **Tick an item only with evidence**, and rewrite **§ Status** when a stage closes. An unticked
  item with a note beats a ticked item with no proof.
- **Run text-eval on every README and docs change before committing.** The character scan is a
  MUST FIX gate on its own (`wf-text-scan` exits 1 on a hard row), so run it even when no
  judgment pass follows. Em-dashes and en-dashes are the usual offender.

## What a fresh session should not do

- Do not restart the analysis. Both plan files already carry the measurements, with the commands
  and line numbers that produced them.
- Do not "clean up" a deferred row into a cancelled row. Deferred means assigned to wave 4 and
  gated on G5 (`conversion-inventory.md` § the waves).
- Do not decide a human gate (G1 to G5) on the user's behalf. Ask.
