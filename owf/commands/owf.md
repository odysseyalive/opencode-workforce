---
description: Report the workforce install, route a skill, or run the org commands
---

Report the state of the opencode-workforce install, route the request, or run an org
subcommand.

If `$ARGUMENTS` starts with `audit`, `org`, `hire`, `roster`, `lint`, `retire`, `preflight`,
`checksums`, or `hooks`, run that subcommand and report its output. Do not run doctor first and do not load a skill:

- `audit` → `owf audit`. Review is the default and writes nothing; add `--execute` only when
  the user asked to write, and report the two files it wrote. A bare project gets the
  charter-first note, not an invented org.
- `org` → `owf org`. Report every drift line. Exit 1 means the chart and the agent files
  disagree, not that the command crashed.
- `hire <role>` → `owf hire <role>`. Report the file, its check and whether it may spawn. A
  role the chart does not list is refused; re-run `owf audit --execute` first if the chart is
  stale. `owf hire --probe <role>` runs the drafted handbook in one fresh subagent and
  reports whether it could act; exit 1 means it could not, and the handbook is not accepted.
  `--record` also writes the verdict to `work/<run-id>/probe-verdicts.tsv`, the record the
  org chart reads; without it the probe writes nothing in the project.
- `roster` → `owf roster`. One line per chart role with its check, spawn bit and last
  release state, then every finding. Exit 1 means a ghost, an orphan, or a check that
  disagrees with the chart.
- `lint` → `owf lint`. Report every finding with its agent file and reason.
  Exit 1 means a generated Verification cannot run, not that the command crashed.
- `retire <role>` → `owf retire <role>`. Report the agent file and chart row it removed. Exit 1
  means the file was edited or is not owned; nothing was deleted.
- `preflight` → `owf preflight`. Report each finding. Exit 1 means the host would drop or ignore
  something silently, which is exactly what this checks for.
- `checksums` → `owf checksums`. Report stale and missing rows, and every `UNREVIEWED` upstream
  file by name; `UNCHECKED` means no upstream checkout was available, not that the row passed.
- `hooks` → `owf hooks`. Report the hook points and any plugin file that registers none. An
  `ORPHAN` module ships and never runs.
- `update` → `owf update`. Run it only when the user asked to update. `owf update --check`
  writes nothing and says whether the install matches the tree and whether a newer release is
  out on the tree's remote; the default pulls the source tree and reinstalls, and stops before
  the install when the tree is dirty or the pull cannot fast-forward. Report which of those
  three happened.

For any other request, run:

```bash
owf doctor
owf verify
owf update --check
```

Summarize in four lines or fewer: version, host version, how many skills and agents are installed,
and anything doctor flagged (duplicate skill IDs, a missing executable bit, a manifest row with no
file). An `update --check` that exits 1 means the install differs from this checkout or a newer
release is out; say which as a fact, not as a failure of the install. When it says that it compared
with the local checkout only, say that too: a newer release may be out.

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
- a clickable demo or prototype of an app → `app-demo`
- material for NotebookLM → `notebooklm-prep`
- a code map before searching → `records-code-map`
- rules kept outside the project → `reconcile-memory`
- the time zone times are shown in → `timezone`

If nothing matches, say what the install can do and stop. Do not invent a capability the manifest
does not list.
