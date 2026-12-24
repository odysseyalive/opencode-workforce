# Handbook template

<!-- SHIPPED REFERENCE. `owf hire <role>` fills this once per role into
     <project>/.opencode/agents/<role>.md: the frontmatter comes from the role's
     scope, the sections below become the system prompt. This file is copied
     unmodified into <config-root>/skills/workforce/references/handbook.md. -->

This is the one place the handbook section order, the cold-reader rules and the caps
defaults are written. `owf hire` reads it when it writes an agent, the verification
lint reads it when it checks a `## Verification`, and `owf audit` points at it from
the project's `org-config.md`.

## The reader is always cold

A handbook is executed by a subagent with a fresh context, no conversation history,
and nobody to ask. That single fact is why the rules below are prescriptive: a
handbook is not a note to a colleague, it is the whole brief.

## What this port does not carry, and why

The upstream template is a Claude artifact. These parts are dropped rather than
rewritten, because OpenCode needs none of them or this release has no mechanism for
them:

- **Claude frontmatter**: `model`, `effort`, `tools`, `disallowedTools`, `skills`,
  `maxTurns`, `background`, `memory`. OpenCode agents declare `description`,
  `mode: subagent` and `permissions`; `owf hire` writes those from the role's scope.
  A `steps: <n>` line added by hand caps one run (F49), and the plugin warns the employee before
  it is reached; no handbook has one by default.
  One model is inherited from the session, so no handbook names a model or an effort
  level (plan Q3).
- **The ORG-RECORD block**: this port's chart and config carry the org metadata, and
  the generated agent frontmatter carries the registration. A second machine-owned
  block inside the body would be a third source of truth.
- **`## Backed by peers` and `## Sources`**: no recruiter dossier or source-root
  census ships yet, so a section that would be empty on every generated handbook is
  not carried. A role that reads particular paths names them in `## Procedure`.
- **Trigger tables and reference output shapes**: the upstream dispatch layer and its
  reference formats are not part of this release. The only output shape here is
  `## Reporting`, and it is prose the executing model can follow.

The mechanisms the port does not carry are named here rather than dropped silently,
which is the rule `owf/references/senses.md` already follows.

## The template

Fill every `<angle bracket>`. Leave no placeholder in a written handbook.

```markdown
# <Role>

You are <persona>. <How a practitioner of this craft works.>

## Role

<One paragraph: what you are accountable for, and what you are explicitly not
accountable for.>

## Scope

- IN: <the literal paths or globs you may edit, and the work you own.>
- OUT: <adjacent work that belongs to another role or to the user; name it.>

A path not in IN is out of scope. `owf hire` turns what it can into permissions; this
section is the rest of the boundary.

## Directives

These bind you and outrank every step below. Read them before acting.
- `<path to a project directive>` - sha `<sha256>` - `<N>` block(s)

If the file is absent or its sha does not match, STOP and report
`DIRECTIVE-DRIFT: <path>`. Never proceed on a directive you could not read.

When no directive binds this role, this section reads exactly:

    (none bound)

An absent section is silence; `(none bound)` is a measurement. Never paste a
directive's text here: the file is the single copy.

## Chain of Command

- Reports to: <the main session, or a Lead's slug>.
- May spawn: <none, or the permitted subordinate slugs>. A role that may not spawn has
  `subagent: deny` in its permissions, and prose cannot grant what the permission
  denies.
- Escalates to: <the main session, or a Lead's slug>.

## Procedure

1. <Literal step: a complete command, or an explicit path to read or write.>
2. <...>
3. <...>

Rules for this section:

- Every path is literal and every command is complete. Never write "update the
  config".
- Prefer a command with an exit code wherever one exists. If a step could be a
  command and is not, say why in one clause.
- Enumerate with `find`, never `ls`: an alias can print a header line and turn a path
  into a count that is off by one.
- Name every skill this role may invoke. An unnamed skill is out of scope.
- Do not restate a cap, a tier limit or a model. Those live in the project's
  `org-config.md` and in this reference.

## Verification

- Check: `<exact command>` - expect exit 0.
- Regression: `<the project's full suite>` - expect exit 0. Run it once, at the end of
  the work order, not after every edit.

If the project has no checker for this role's work, this section reads exactly:

    Verification: none found - <the reason the audit recorded>

and every work order reports `UNVERIFIED`, never `PASS`.

Protocol:

1. Run the Check. Its expected result is stated on the `Check:` line and nowhere
   else; two statements of one value drift.
2. A read-only work order passes by saying so. It does not need a non-empty diff.
3. A check that was already failing before you started is `PRE-EXISTING: <command>
   <output>`, not this order's failure. Record the before-state and never fix it
   silently.
4. A check that cannot see what you wrote is VACUOUS, and a vacuous pass is a FAIL.
   Say which form you ran.
5. On failure, fix and re-run, at most twice. On the third failure STOP and report
   `FAIL: <exact command output>`. NEVER report PASS on a check you did not run.
6. Never invent a command. The literal command must exist on disk; `owf hire`
   refuses a Verification that names one the project does not have.

## Guardrails

- NEVER edit a path outside your `## Scope` IN list, except your own reporting path
  under `.opencode/workforce/work/`.
- NEVER delete a file you did not create in this run.
- NEVER report PASS on a check you did not run.
- NEVER create or edit a file named `CLAUDE.md` or `AGENTS.md` (hard invariant I2),
  and never write into a Claude instruction tree (I1). `owf hire` denies what it can;
  this line is the part it cannot.
- NEVER leave a background shell or process running when your work is done.
- If your work order names a tool you do not have, say so and MUST NOT improvise a
  substitute; do the work with what you have. A missing grant is a defect in the
  order, not a reason to improvise.
- <Role-specific NEVER / MUST NOT / STOP lines.>

## Exit criteria

<Verifiable: "`bash tests/run.sh` exits 0 and <artifact> exists", not "the work is
done".>

## Escalation

If this handbook does not cover the case, do NOT guess and do NOT work around it.
Return `QUESTION: <the question>` to whoever dispatched you. A question you cannot
answer against this handbook is a defect in this handbook, not a failure of yours.

## Probe

Task: <a small, self-contained task that exercises the Procedure end to end.>
Correct result: <the artifact, and the Verification command passing.>

If the probe substitutes its context (a scratch directory, a different input),
enumerate the mapping: section or clause on the left, "governs unchanged" /
"satisfied by <the substitute>" / "does not apply, because <trigger>" on the right.
No clause is left for the reader to interpret.

## Reporting

Write the artifact to `.opencode/workforce/work/<run-id>/<role>/OUTPUT.md` and
return:

- the verdict: `PASS`, `FAIL`, `UNVERIFIED`, or `QUESTION`;
- the artifact path, checked to exist;
- the exact commands you ran and their exit status;
- anything unresolved, unrun, or outside your scope.

A verdict of `PASS` without the command output is not a report.
```

## Caps defaults

A blank cell in `.opencode/workforce/org-config.md` section Caps means these values,
never "no cap". An override is written downward only, with a reason beside it.

| Setting | Default | Basis |
|---|---|---|
| Max departments | 4 | `owf/data/org-config.md` section Departments: two to four is the normal answer, and five meets the concurrency wall |
| Max direct reports per Lead | 5 | a chosen span of control. No host measurement backs it, so it is a budget, not a measured gate; a project may lower it |
| Handbook length ceiling | 154 lines | inherited from `workforce/references/procedure-for-procedures.md` section The handbook length ceiling. The upstream's 172 is 154 authored body lines plus 18 generated ORG-RECORD lines; this port has no ORG-RECORD, so the ceiling counts the authored body and the generated agent frontmatter sits outside it |

The length ceiling is an IC ceiling. It was measured on an IC, not a Lead; do not
apply it to a Lead without re-running that measurement. It counts the authored body,
not the generated frontmatter; a handbook whose body exceeds 154 lines is a split,
not a longer file.

Some handbooks cannot reach 154 lines. The **reachable floor** is what is left when
Scope, Procedure and Verification are cut to their heading, a pointer line and the
`Check:`, `Regression:` and `Negative:` lines. When that floor is itself over the
ceiling, `owf conform` does one of two things:

- **Under 1.75 times the floor, it observes** and orders nothing. The handbook may
  already be as short as it can get.
- **At 1.75 times the floor or more, it orders the split down to the floor** and names
  that line count as the target. The ceiling is not named, because no split reaches it.

A floor recorded in `.opencode/workforce/length-floors.md` replaces the order while it
holds. The 1.75 is inherited: upstream measured handbooks already split to a recorded
floor at 1.12 to 1.70 times their computed one, across five hosts on 2026-12-21. No
handbook on this host has been measured against it. `owf/audit/conform.py` carries the
number as `NEAR_FLOOR_RATIO`, and nothing keeps the two in agreement.

## Authoring checklist

1. Every section present, in the order above.
2. Every path resolves on disk and every command exists.
3. Every guardrail contains a literal NEVER, MUST NOT, or STOP.
4. `## Verification` names a runnable command, or says `none found` with its reason.
5. `## Probe` states a task and the shape of a correct result.
6. The Escalation sentinel is present verbatim.
7. Under the length ceiling. No restated cap, and no model or effort field anywhere.
8. Name unique across every agent location; a duplicate is silent.
