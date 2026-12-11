---
description: Review code for dead code, duplication, and complexity
---

Load the `code-evaluator` skill and follow it.

Mode: `$ARGUMENTS`. With no argument, review the diff this session produced. With `sweep`, report
over the whole tree and change nothing.

Before flagging anything as dead, read the skill's `references/guards.md`. Before applying any
fix, read `references/cross-file-detection.md`. Findings carry HIGH / MEDIUM / LOW, and only
HIGH-confidence guard-cleared dead code is eligible for an automatic fix.

The review stamp is written through the bundled helper:

```bash
WF="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/bin"
"$WF/wf-code-eval" --active on
"$WF/wf-code-eval" --active off
```

A project with no commit gate wired has nothing to stamp; the commands exit 0 and the review is
still complete. Never stamp a review that left an outstanding HIGH finding.
