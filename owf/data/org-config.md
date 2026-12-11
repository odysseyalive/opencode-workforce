# Org Config

<!-- SHIPPED TEMPLATE. `owf audit --execute` instantiates this ONCE into
     <project>/.opencode/workforce/org-config.md and never clobbers that copy.
     The template ships with the release; the project copy is the user's file and is not
     refreshed by an update. One installed template serves every project on the machine,
     while a project copy must record what THIS project chose. -->

This is **your** file. Edit it freely: department names, caps, markers. `owf audit` reads it,
proposes against it, and `--execute` writes the parts it created. A value you have already
written is reported as drift, never silently replaced (hard invariant I4).

The one thing this file does not carry is a model or an effort level. That is deliberate, and
it is the next section.

## One model, inherited

Every role in this org, in every tier, runs on the model the session already chose. There is no
per-role model, no per-lane model, and no effort ladder. `owf doctor` reports the model in use;
nothing here names one.

The reason is the machine this project serves: a local install loads one model at a time, so a
lane table would be a second source of truth beside a fact the session already holds. The
upstream template's model pool, effort ladder, budget questions, lane table and per-employee
pins were dropped for that reason (`plan/opencode-workforce.md`, open question 3). Nothing may
add a per-role model or effort field without reopening that question.

## Tiers

Three tiers, and no fourth. A fourth is not seniority: it is one more paid spawn between the
ask and the work.

| Tier | Shape | May spawn | Writes | Proves its work by |
|---|---|---|---|---|
| 1 (Chief) | the seat the user talks to | Leads | no department work | every dispatched order returned a verdict and an artifact that exists |
| 2 (Lead) | one per department | ICs | its own reporting directory, and its ICs' handbooks through the amendment procedure | the integrated result against the order's acceptance criteria |
| 3 (IC) | does the work | nothing | only inside its `## Scope` | the literal command in its handbook's `## Verification` |

A one-department org has no Tier 2: that department's ICs report to the seat the user talks to.
A Tier 1 seat with one report is a wasted hop, so do not hire one.

Tier is a shape, not a rank. It decides who may spawn whom, and `owf hire` encodes it in the
generated agent's permissions: a tier that spawns gets the spawn permission, a terminal tier
does not. Prose alone cannot stop a spawn; the permission can.

## Role shapes

Decide the shape before hiring. A deterministic job belongs in a command row, not in an
employee. An employee is a document to maintain, a probe to run after every amendment, and a
spawn to pay for on every dispatch.

| Shape | Is it a hire? | What it is | How it is captured |
|---|---|---|---|
| Chief | yes, when the org has two or more departments | routes cross-department work and conflicting priorities | an agent at tier 1 |
| Lead | yes, when a department has more than one IC | decomposes the department's orders and integrates what comes back | an agent at tier 2 |
| IC | yes, when the work needs judgment | owns one craft and proves each job with a literal check | an agent at tier 3 |
| Mechanic | no | a deterministic command: test, lint, build, format, generate | a row in the chart's `## Mechanicals` table |
| Orchestrator | no | a named multi-step flow that dispatches to employees | a skill, named in the chart's `## Orchestrators` table |

**If the whole job is one command, it is a Mechanic.** Wrapping it in a handbook adds a spawn, a
prompt, a probe and a verification section, and the org is slower at the same output. The
converse holds too: if running the work needs a decision the text does not supply, it is an
employee, and writing it as a skill hides that judgment where no probe will read it.

## Departments

A department exists when its work has a distinct output, a distinct notion of done, and a
distinct way of being wrong. A different directory is not a department. A different verification
command is.

| Department | Owns (the output) | Evidence | Lead | Headcount | Parallel cap |
|---|---|---|---|---|---|
| | | | | | |

Two to four departments is the normal answer. One means the whole project is one job, and the
Chief tier is unnecessary. Five or more meets the concurrency wall that the spawn budget exists
to hold.

Every department row cites evidence: the manifest, directory, test command or history that
warrants it. A roster the user cannot check is a roster the user cannot correct.

## Caps

A blank cell means the default, never "no cap". Defaults are defined once in the handbook
reference (`owf/references/handbook.md`), and this table overrides one downward only, with a
reason written beside it. Raising a cap past a measured limit does not raise the limit.

| Setting | Value | Reason for an override |
|---|---|---|
| Max departments | | |
| Max direct reports per Lead | | |
| Handbook length ceiling | | |

## Per-project markers

These are the markers that identify a governed tree. `owf audit` writes them; hand-edit one and
the audit reads what you wrote. Deleting a marker resets it to `unset`.

```
<!-- org-setup: unset | configured | declined -->
<!-- org-config-version: unset | <the owf VERSION that wrote this file> -->
```

| Marker | States | Meaning |
|---|---|---|
| `org-setup` | `unset` \| `configured` \| `declined` | Whether this project uses a workforce org. `declined` silences `owf audit` on every run until the marker is changed |
| `org-config-version` | `unset` \| a version | The release that last wrote this file. A version older than the running `owf version` means the org predates the release; a version newer than it means this copy of `owf` was downgraded under a newer org, which is reported and never re-indexed |

The chart carries its own dated header and version stamp (item 10.4). This file's stamp answers
the same question one step earlier, because an audit reads the config before it reads the chart.

## What `owf audit` writes back

- **Review mode, the default**, prints the proposed chart and writes nothing.
- **`--execute`** creates this file from the template when it is absent, fills the Departments
  and Caps tables from the design it just showed, sets `org-setup: configured` and
  `org-config-version`, then writes `org-chart.md` beside it. On a later run it never rewrites a
  value already present here; it reports the difference as drift.
- It writes no model and no effort, because there is nothing to choose (see One model,
  inherited).
