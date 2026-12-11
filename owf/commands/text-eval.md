---
description: Evaluate prose for AI-generation tells and register drift
---

Load the `text-eval` skill and follow it exactly.

Target: `$ARGUMENTS` when given (a path or a pasted passage). Otherwise evaluate the prose most
recently written or edited in this session, and say which text you evaluated.

Run the bundled character scan first, from the skill's own directory:

```bash
TS="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills/text-eval/bin/wf-text-scan"
"$TS" --root "${OWF_PROJECT_DIR:-$PWD}" <file>
```

Report every **[hard]** row with no cap, and hold SHOULD FIX plus CONSIDER to 3–5 combined. Quote
the scan's output rather than summarizing it. This command reports and never rewrites the text.
