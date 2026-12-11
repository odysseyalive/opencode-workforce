# Platform Facts — OpenCode

Everything in this project rests on how OpenCode actually behaves. This file records what is
**MEASURED** and what is merely **DOCUMENTED**, and never lets the two blur. A fact that has not
been measured may be written here as DOCUMENTED, and a DOCUMENTED fact may not gate anything
(invariant I7, `plan/opencode-workforce.md`).

These are properties of a moving harness, not laws. OpenCode changes; a fact measured on 2.4.6 is
a fact about 2.4.6.

## Header — the constants, stated once

```
MEASURED-ON:  (none yet) — target host OpenCode v2.4.6
MEASURED-AT:  —
PYTHON-FLOOR: 3.6        <- oldest python3 every shipped script must run on
```

**`PYTHON-FLOOR` is inherited, not re-measured here, and it is deliberately conservative.** It is
the floor `claude-workforce` holds and states its reason for: RHEL 8's system `python3` is 3.6 and
RHEL 8 is supported to 2029, where three 3.7+ calls in shipped scripts cost two crashes and one
check that quietly stopped working (`claude-workforce/workforce/references/platform.md:14-19`).
This host runs 3.14.10, so nothing here would notice a 3.7 feature until it reached a RHEL 8 box.
Raising the floor is a one-line edit here plus a test on the oldest supported host.

`MEASURED-ON` and `MEASURED-AT` carry `(none yet)` and `—` because **no fact has been admitted
yet**. Stage 4 replaces both when the first probe records a result. A fact enters only with the
probe that produced it.

## Facts

*Empty by design.* Nine probes (P1–P9, `plan/opencode-workforce.md` § Stage 4) fill this table. A
row here has this shape:

| ID | Claim | State | Evidence | Gates |
|---|---|---|---|---|

`State` is `MEASURED` or `DOCUMENTED`. `Gates` names the tracker item the fact is allowed to
decide; a DOCUMENTED row's `Gates` cell reads `nothing`.

## DOCUMENTED — read from the published docs, may not gate

Recorded so the research is not lost and so a later reader can tell it apart from a measurement.
Every row cites the page it came from. None of these may decide behaviour until a probe confirms
it.

| Claim | Source |
|---|---|
| Skills are discovered from global `~/.config/opencode/skills`, compatibility `~/.claude/skills` and `~/.agents/skills`, and project `.opencode/skills`, `.claude/skills`, `.agents/skills`, searched from the working directory to the filesystem root, six levels deep | `/docs/skills` |
| A directory containing `SKILL.md` is one skill, and OpenCode does not search inside it for more | `/docs/skills` |
| Extra skill roots can be added with the `skills` array in any `opencode.json(c)`, including HTTP catalogs | `/docs/skills` |
| Agents are discovered from `~/.config/opencode/agents/<name>.md` and `.opencode/agents/<name>.md`; a nested path becomes part of the ID; a frontmatter `name` overrides the path-derived ID | `/docs/agents` |
| `mode` is `primary`, `subagent`, or `all`; a subagent runs in a fresh child session | `/docs/agents` |
| Frontmatter accepts the same fields as an `agents` config entry: `description`, `mode`, `model`, `permissions`, and optional `name` | `/docs/agents` |
| Instructions load `~/.config/opencode/AGENTS.md`, then every `AGENTS.md` from the workspace directory toward home; a directory's `AGENTS.md` always beats its `CLAUDE.md` | `/docs/rules` |
| In a directory with no `AGENTS.md`, OpenCode reads `CLAUDE.md`; without a global `AGENTS.md` it reads `~/.claude/CLAUDE.md` | `/docs/rules` |
| The `instructions` array adds files or URLs after the discovered `AGENTS.md` files | `/docs/rules` |
| `OPENCODE_DISABLE_CLAUDE_CODE=1` stops `.claude` skill discovery; `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` stops the `CLAUDE.md` fallback. The server reads both at start; persist with `opencode service set env` | `/docs/rules` |
| Server plugins hook `session`, `tool`, `shell`, `permission`, `event`, `agent`, and `command`, and expose `ctx.session.prompt`, `generate`, `command`, and `synthetic` | `/docs/build/plugins/server` |
| `ctx.session.synthetic` sends a synthetic message; `ctx.session.form` asks the user for structured input, and its answers are checked against the form's fields | `/docs/build/plugins/server` |
| `ctx.session.instructions.entry.put` renders a keyed `<context>` block at the next step boundary | `/docs/build/plugins/server` |
| Config changes apply live; agents, commands, skills, MCP servers, and plugins reload on save | built-in `opencode` skill, `/docs/config` |

### Observations that are not probes

- **Observed 2026-12-11, this machine, one session:** both `text-eval` (from `~/.claude/skills`) and
  `cwf-text-eval` (from `~/.agents/skills`) are advertised, which is consistent with the two
  compatibility roots being read. It is an observation of a session, not a controlled probe, and it
  is recorded here only so the claim above has a witness.
- **Observed 2026-12-11:** `opencode api get /api/skill` reports `location.directory` as `/home/francis`
  regardless of the working directory or a `directory` parameter. Project-scope discovery therefore
  **cannot** be tested through that endpoint; P8 and P9 must run through a real session. This is the
  first fact that changes how the probes are written, and it is why it is written down before the
  probes exist.
- **Observed 2026-12-11, first run of `bin/owf doctor`:** two skill IDs exist in all three global
  roots at once — `playwright-mcp-migrate` and `use-railway`, each present in
  `~/.config/opencode/skills`, `~/.claude/skills`, and `~/.agents/skills`. Counts that run:
  `~/.config/opencode/skills` 2, `~/.claude/skills` 38, `~/.agents/skills` 12. That is a fact about
  this machine's filesystem, **not** a precedence measurement; which copy wins is DOCUMENTED only.
  It matters for the payload (Q1 in the tracker: bare IDs override compat copies by ID), and it is
  the first thing `doctor` earned its place by finding.

## Staleness

A fact measured on one version is a fact about that version. On a host upgrade, `owf doctor` prints
the installed version beside `MEASURED-ON`; a major-version difference is reported as unmeasured,
and every gate resting on a fact from the older version is reported as unverified rather than
assumed. Nothing deletes a fact automatically: a stale fact is corrected, with its old value kept
in `plan/` so the reason for a gate is never lost.
