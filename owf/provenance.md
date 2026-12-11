# Provenance — what this project imported, and why

Every file carried from `claude-workforce` gets one row here. The rule is the project's stopping
rule (`plan/conversion-inventory.md` § The stopping rule):

> **The unit of conversion is the rule, not the file.** A row names the defect the file exists to
> prevent. A file whose rule cannot name its defect does not cross.

A row is written when the file is carried, in the same commit, so this table can never describe a
file that does not exist here.

## Schema

| Column | Meaning |
|---|---|
| `source` | path relative to the `claude-workforce` repository root |
| `commit` | the source commit the row was taken from |
| `sha256` | hash of the source file at that commit, so a re-read can prove it is the same text |
| `carried as` | the path here, or the tracker item that reproduces it as code |
| `defect it prevents` | what went wrong that made the file exist. Not what it does — what it stops. |

`sha256` is of the **source** bytes, not the carried file. The carried file is edited for OpenCode,
so its hash would prove nothing about the import. Where the carried text is a rewrite, the row says
so and the mechanic is a tracker item rather than a path.

## Rows

*Empty at Stage 1 by design: nothing has been carried yet.* Stage 2 opens the table with the 13
sibling skills, and Stage 5–8 adds the doctrine the runtime cites.

| source | commit | sha256 | carried as | defect it prevents |
|---|---|---|---|---|

## Source pins

| Repository | Commit | Date | Version |
|---|---|---|---|
| `claude-workforce` | `9f97ce96` | 2026-12-08 | 1.110.0 |
| `codex-workforce` | `e3f0b52` | — | 0.1.57 (read for the adapter precedent, nothing imported) |

`codex-workforce` is not a source of files. It is cited because it is the measured cost of the
road not taken: an adapter that translates a host instead of using it, still incomplete after
15,706 lines of new Python (`codex-workforce/RESUME.md:4`).

## What is deliberately not imported

`plan/conversion-inventory.md` §2 records every drop with the host fact that makes it needless.
Two are worth repeating here because they look like omissions until the reason is read:

- **`workforce/references/platform.md`** — 801 lines of measured Claude Code facts. Its *method* is
  the model for `owf/platform.md`; its *facts* are about a host this project is leaving. Importing
  them would make every gate rest on a measurement of something else.
- **`workforce/bin/wf-settings-apply`** — 3,741 lines whose job is to write `.claude/settings.json`
  surgically. There is no such file here; `install` writes `opencode.json`, which is JSON, reloads
  live, and needs no span parser.

## How a row is checked

```sh
# the source text still hashes to what the row claims
git -C ~/lab/claude-workforce show 9f97ce96:workforce/skills/blueprint/SKILL.md | sha256sum
```

A row whose hash no longer matches is a stale citation, not a silent import. `owf verify` reports
the mismatches rather than repairing them, because a rewritten source is a decision, not a typo.
