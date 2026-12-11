---
description: Design-review a rendered interface, or set its direction before building
---

Load the `ui-design` skill and follow it.

Mode: `$ARGUMENTS` when it names `direct`, `review`, or `sweep`, plus a path. With no argument,
ask which of the three is wanted rather than assuming: `direct` runs before the first build on a
surface, `review` grades what shipped, `sweep` grades every surface.

A `review` with any BLOCK finding fails the gate. Report findings as
`{rule ID, pass/fail, severity, evidence}`, each keyed to a row in the skill's catalogs, and quote
the rendered evidence rather than describing it.

The design record this skill reads and writes lives at `.opencode/design/direction.md` in the
project. If it is absent on a `review`, say so and continue: an absent record is a finding, not a
reason to skip the review.
