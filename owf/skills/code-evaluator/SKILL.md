---
name: code-evaluator
description: 'Evaluate code to prevent common AI coding mistakes — dead code, duplication, complexity hotspots, reinvented helpers, leftover scaffolding. Two functions plus a pre-write advisor. Use after writing or editing code, when asked to review code quality, clean up the codebase, find unused code, find duplicates, check complexity, or evaluate what an AI just wrote. Commands: review (post-write), sweep (full codebase).'
code_eval_ref_version: 5
---

# Code Evaluator

Prevents and removes the mistakes an AI coder commonly makes. Language-agnostic:
uses ripgrep + native tools, no compiled analyzer required. Grounded in a strict
safety model — grep proposes candidates, the compiler and the test suite decide.

## Interface

| Row | Contract |
|---|---|
| `Invoke` | /code-eval [review\|sweep] |
| `Returns` | Findings on dead code, duplication, complexity hotspots, reinvented helpers, and leftover scaffolding, each with a confidence tier. Only HIGH-confidence guard-cleared dead code is auto-fix eligible. |
| `Fails` | No step declares an exit code. A review gate the project wires stays closed, and is named to the user. |

## Commands

| Command | Layer | Action |
|---------|-------|--------|
| `/code-eval review [path]` | L2 (post-write) | Evaluate a diff or path just written; tier findings; apply only HIGH-confidence, guard-cleared fixes |
| `/code-eval sweep` | L3 (full codebase) | Whole-tree dead-code / duplication / complexity / over-engineering report (report-only at scale) |

A third layer (**L1, pre-write**) is the `code-design-advisor` agent, spawned by
*other* skills at non-obvious code decisions.
It is not a user command — it advises before code is written.

## Workflow

### Steps

1. **Candidate set follows the mode.** `review` → the diff. `sweep` → the whole
   tree, report-only.
2. **Read the grounding files below before detecting anything.**
3. **Run the native-tool gate first**, then the ripgrep pipeline; reconcile every
   finding against `references/guards.md`.
4. **Tier every finding** HIGH / MEDIUM / LOW and display the plan before any
   change.
5. **Apply fixes one atomic change at a time through the safety cycle:** baseline
   → remove → build → full tests → revert on any failure. Report mode is the
   default; deletion requires an explicit `--execute`.
6. **Enforcement coordination** runs on every `review`, as the section below states.
7. **Agent fan-out.** The `deadcode-gardener` agent (L2) evaluates in a clean
   context; a full `sweep` fans out one agent per top-level directory and
   aggregates.

## Review gates

A project may wire a code-eval **commit gate**: a hook in Claude Code that blocks `git commit` until a
review has left a mark. OpenCode runs no hook from a settings file, so the gate does not act here, and
this skill sets no mark for it. After a review, name the gates the project has:

```bash
WF="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/bin"
"$WF/wf-code-eval"
```

When it lists one, tell the user that this review did not open it: it is opened where it runs, in
Claude Code, or by a command of its own, which the user looks up in the gate. Do not run a gate or
write its mark yourself. It exits 1 when the script of a registered gate is missing.

## Grounding

- [references/cross-file-detection.md](references/cross-file-detection.md) — detection procedure (read first)
- [references/guards.md](references/guards.md) — the 20 false-positive guards (read before flagging anything dead)
- [references/mistake-taxonomy.md](references/mistake-taxonomy.md) — what to look for
- [references/native-tool-map.md](references/native-tool-map.md) — per-language tool preference
- [references/gotchas.md](references/gotchas.md) — quick WRONG/CORRECT reminders
