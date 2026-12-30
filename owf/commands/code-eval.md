---
description: Review code for dead code, duplication, and complexity
---

Load the `code-evaluator` skill and follow it.

Mode: `$ARGUMENTS`. With no argument, review the diff this session produced. With `sweep`, report
over the whole tree and change nothing.

Before flagging anything as dead, read the skill's `references/guards.md`. Before applying any
fix, read `references/cross-file-detection.md`. Findings carry HIGH / MEDIUM / LOW, and only
HIGH-confidence guard-cleared dead code is eligible for an automatic fix.

After the review, name the commit gates the project wires, as the skill's § Review gates says:

```bash
WF="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/bin"
"$WF/wf-code-eval"
```

A gate runs in Claude Code, and this review does not open it.
