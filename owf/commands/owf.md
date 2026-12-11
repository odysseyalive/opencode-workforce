---
description: Report the workforce install and route to the right skill
---

Report the state of the opencode-workforce install, then route the request.

Run:

```bash
owf doctor
owf verify
```

Summarize in four lines or fewer: version, host version, how many skills and agents are installed,
and anything doctor flagged (duplicate skill IDs, a missing executable bit, a manifest row with no
file).

If `$ARGUMENTS` names a task rather than asking for status, do not summarize further. Load the
skill that owns it and follow that skill:

- prose, copy, docs, AI-tells review → `text-eval`
- code review, dead code, duplication, complexity → `code-evaluator`
- security review of a change → `security-evaluator`
- a page's look and accessibility → `ui-design`
- an implementation plan as a file → `blueprint`
- where a scratch file goes, or a job folder → `working-files`
- handing work to a later session → `handoff`
- a page built with the user, piece by piece → `build-as-you-go`
- a shareable artifact's house style → `shared-artifact`
- material for NotebookLM → `notebooklm-prep`
- a code map before searching → `records-code-map`
- rules kept outside the project → `reconcile-memory`
- the time zone times are shown in → `timezone`

If nothing matches, say what the install can do and stop. Do not invent a capability the manifest
does not list.
