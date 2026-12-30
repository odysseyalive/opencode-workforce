# Command surface

Everything this install adds to OpenCode, from the dispatcher to the subagents. The upstream
called its dispatcher `/workforce`. Here the short name is `/owf`, because the package is
`opencode-workforce`. Both names run the same procedure, so a project written for the upstream
keeps working.

## The dispatcher

| Command | What it does |
|---|---|
| `/owf` | Reports the install, including the version, host version, skills, agents, and anything `owf doctor` flagged. It routes `audit`, `org`, `hire`, `roster` and `lint` when the request starts with that word. |
| `/workforce` | The upstream name for the same entry, so `workforce update`, `workforce audit` and the rest work as typed in claude-workforce. It routes to `/owf` and does not hold a second copy of the procedure. With no arguments it lists what can be run. |
| `owf version` | Shows the version installed here. |
| `owf verify` | Checks that every manifest row is present and repairs a lost executable bit. On an installed host it reads the install record instead. |
| `owf update [--check]` | Pulls the source tree (`--ff-only`) and runs its install again. It updates the copy it was started from, the project's or the user's; `--user` chooses the user's copy, and `--project` the current folder's `.opencode`. With both installed, the user copy's plugin is the one that runs. `--check` compares the install with the tree, asks the tree's git remote for a newer release and writes nothing, with exit 0 for up to date, 1 for differs or a newer release, and 2 for cannot check. It waits at most 20 seconds for the remote, and without an answer it says that it compared with the local checkout only. `--source DIR` is required on an installed host. A dirty tree or a failed pull stops it before the install. |
| `bash install` | Refuses with exit 3 when Claude's workforce is installed beside this one and nothing excludes it, and prints `opencode service set env OPENCODE_DISABLE_CLAUDE_CODE 1`. A dry run reports the halt and still writes nothing. |
| `owf doctor` | Shows the host version, discovery roots and duplicate skill IDs. |
| `owf ledger [--session ID]` | Shows the last turn's tag, the four channel counts, the calls and what each call returned. |
| `owf flags` | Lists the gate's flags, with the reason each was written. |
| `owf jury --last` | Prints the last seated turn's verdict, reason and notes, the model the juror was asked to run on and the one that ran. The newest verdict is also said in the conversation once, on the following turn. |
| `owf issues [--session ID]` | Shows the issue record, with one ask per issue, the channels it still owes, and each spawn linked to the child it handed back from. |
| `owf bridge` | Adopts a Claude project without modifying it. Review is the default, `--execute` writes under `.opencode/`, and it converts agents, commands, skills and `settings.json` permissions. |
| `owf convert` | Does the same as `owf bridge` under the name of what it does. A project skill is copied file by file into `.opencode/skills/<id>/`, each file its own ownership-record row, so a host with `.claude` discovery disabled (F39) still has the skills. A copied script that names a Claude path is reported, never rewritten. |
| `owf audit` | Proposes an org from the project's evidence. Review is the default and `--execute` writes the chart and config. |
| `owf hire <role>` | Writes `.opencode/agents/<role>.md` from the chart and the handbook. |
| `owf hire --probe <role>` | Runs the drafted handbook in one fresh subagent and reports whether it could act. |
| `owf org` | Reports drift between the chart and the agent files. |
| `owf roster [--write]` | Shows who works here, one line per role, reconciled against the chart. |
| `owf lint` | Checks every generated agent's Verification command. |
| `owf handoff check\|render <folder>` | Checks a handoff's `items.json`, or writes JOB.md's three work sections from it. |
| `owf handoff load <folder> --asks <file>` | Puts one row per entry on this message's list. Loading twice adds nothing, and a handoff that git tracks, or that git cannot answer for, waits for your yes. |
| `owf handoff origin <folder>` | Says whether a session here wrote the handoff: `HERE`, or `NOT FROM HERE` with the reason (exit 3). It wants the folder itself: for a file in it, or a path that does not exist, it gives no answer (exit 2). A project in no git repository always reads as `HERE`. |
| `owf retire <role>` | Removes a role's agent file and its chart row, only while the ownership record still matches. `--dry-run` prints the plan. |
| `owf preflight` | Refuses the config that fails silently before a run, including invalid JSON, a map-form `permissions` block the host drops (F13), a skill directory with no `SKILL.md`, and a chart with no audit marker. |
| `owf checksums` | Re-hashes every provenance row against the pinned source and checks each carried file exists. Then names every upstream file added or changed since the last review that nobody has decided on (`UNREVIEWED`, exit 1). Takes `--upstream DIR` and `--json`. |
| `owf hooks` | Lists every plugin file and the hook points it registers, including the files that register none and any module nothing imports (`ORPHAN`). |
| `owf release --bump <level>` | Cuts a version in the current folder, writing `VERSION` and the note from the commit subjects. `--review` prints the census and writes nothing. `--state` asks the remote and `gh` how the last release stands, what a push would publish and what is in the way. |

## Commands

| Command | What it does |
|---|---|
| `/owf` | The dispatcher above. |
| `/wrap` | Commits the session's work, rolls it into one version with the note written from the commits, asks once, then pushes it and publishes the release. When an earlier release is only half online, it offers to finish that one first. `/wrap commit` only commits. |
| `/blueprint` | Writes an implementation plan as a file, without implementing it. |
| `/code-eval` | Reviews code for dead code, duplication and complexity hotspots. |
| `/text-eval` | Evaluates prose for AI-generation tells and register drift. |
| `/ui-design` | Sets a rendered interface's direction, or reviews what shipped. |
| `/build-as-you-go` | Builds one shareable page piece by piece, republishing on the same link. |
| `/handoff` | Writes a handoff a later session can pick up, or picks one up. |
| `/decompile` | Works out what an old executable does and rebuilds it from the evidence. |
| `/notebooklm-prep` | Prepares sources, checked links and an Audio Overview prompt for NotebookLM. |
| `/reconcile-memory` | Finds rules kept outside the project and applies them in the project's own files. |
| `/records-code-map` | Maps a file's sections, the files that mention a topic, and what covers a file. |
| `/security-evaluator` | Security-reviews a change for injection, XSS, SSRF, authz and deserialization. |
| `/app-demo` | Builds a clickable demo or prototype of an app as one local HTML file. |
| `/shared-artifact` | The house style for a shareable page, report or brief. |
| `/timezone` | Sets the time zone commands and turn times are shown in. |
| `/working-files` | Decides where a working file goes, and cleans up when the job ends. |

Every command carries a `description:`, because that line is what the command menu shows. A
command with no arguments names what its skill does and stops, so typing the name alone is a
safe way to discover it.

When the session needs an answer or a choice from you, it calls OpenCode's `question` tool so
the question chooser opens in front of you. Answer it there and the reply returns to the same
session.

## Skills

`app-demo`, `build-as-you-go`, `blueprint`, `code-evaluator`, `decompile`, `handoff`, `notebooklm-prep`,
`records-code-map`, `reconcile-memory`, `security-evaluator`, `shared-artifact`,
`text-eval`, `timezone`, `ui-design`, `working-files`.

## Subagents

| Agent | What it does |
|---|---|
| `workforce-coder`, `workforce-designer`, `workforce-writer`, `workforce-worker` | The generic agent for code, visual design, prose, and everything else, in a project with no employee that fits. A project's own employee comes first. They cannot spawn agents. |
| `workforce-lead` | Splits a job that spans several kinds of work, hands the parts out and checks them. The only one of these that may spawn. |
| `workforce-advisor` | A second opinion in a fresh context, before a decision that is hard to undo. Read-only, no shell. |
| `doctrine-auditor` | Reads a project's rules and names the ones nothing enforces. |
| `code-design-advisor` | Reviews a planned approach before code is written. Read-only. |
| `deadcode-gardener` | Reviews a diff for dead code, duplication and complexity, with confidence tiers. |
| `owf-juror` | Judges a claim against what the session said and ran, earlier turns included, under the jury's prompt. Read-only, seated by the plugin. While it runs, the session's text is in a file under `.opencode/workforce/jury/`, and part of it in the juror's command line. |
