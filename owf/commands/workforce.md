---
description: The upstream name for the dispatcher: audit, hire, roster, update and the rest, routed exactly as /owf
---

`/workforce` is the name claude-workforce uses for this dispatcher. `/owf` is this port's shorter
name for the same entry, and the procedure lives in one place only, so it is not copied here and
cannot drift: the installed `owf.md` beside this file.

Read that file and follow it exactly as written, with these same `$ARGUMENTS`:

```bash
cat "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/commands/owf.md"
```

With no arguments, run `owf` and report the subcommand list it prints, with one line saying that
`/owf` and `/workforce` are the same entry.
