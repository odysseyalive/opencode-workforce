---
description: Author an implementation plan as a file, without building it
---

Load the `blueprint` skill and follow it.

Target: `$ARGUMENTS`. Modes are the skill's own: a plan, `track` for a living tracker, `revise`
for an existing plan.

Write the plan to a file and report its path. Do not build, refactor, or start the work the plan
describes, and do not enter plan mode: this is a file in whatever permission mode the session is
already in.

Every factual claim in the plan cites a file and line, a command that was run, or a URL that can
be fetched again. A claim nothing on disk supports is labeled unverified rather than asserted.
