# OpenCode Workforce

*A skill tells an AI what to do. An employee knows what to do, refuses to do anything else, and can prove it did the job.*

> **ALSO AVAILABLE FOR:** [Claude Code](https://github.com/odysseyalive/claude-workforce) and [Pi](https://github.com/odysseyalive/pi-workforce).

You use one AI assistant for everything. It writes the copy, debugs the build, reviews the design. It does all of it, and none of it well enough. You've probably noticed already: you switch models in the middle of a session without thinking about it, because the coder can't write and the writer can't debug.

OpenCode Workforce turns that instinct into a company. One command reads your project, writes a handbook for every role, and gives you a team you talk to instead of a single assistant. Each employee stays inside a scope it won't leave and proves its work with a check that actually passes or fails. Not "looks good." Passes or fails.

> **PAIRS WELL WITH:** [e2e-proof-mcp](https://github.com/odysseyalive/e2e-proof-mcp) (formerly playwright-mcp). Web-facing employees are the hardest to hire, because clicking around a page rarely leaves behind a clean pass-or-fail signal the way finished code does. This tool records you logging into a site once, then turns that recording into a repeatable test the employee can run, so the proof is a test that passes, not a model's say-so. It also handles fetching web pages, which these employees otherwise can't do on their own.

> [!TIP]
> 😎 **If OpenCode Workforce is part of your workflow, [give it a star](https://github.com/odysseyalive/opencode-workforce).** It helps other people find the project.
>
> [![GitHub stars](https://img.shields.io/github/stars/odysseyalive/opencode-workforce?style=social)](https://github.com/odysseyalive/opencode-workforce)

![A conductor standing before a diverse orchestra in a warm-lit hall, hands raised mid-gesture, directing many specialists](assets/images/conductor.png)

## Contents

- [Install](#install)
- [Uninstall](#uninstall)
- [Why This Exists](#why-this-exists)
- [Known limits](#known-limits)
- [The Full Theory](#the-full-theory)
- [Standing on Shoulders](#standing-on-shoulders)
- [License](#license)

## Install

One command, and the same one updates it later.

```bash
git clone https://github.com/odysseyalive/opencode-workforce
bash opencode-workforce/install --user
```

`--user` writes `~/.config/opencode/` and serves every project on this machine; `--project`
writes `./.opencode/` so the payload travels with a clone. `--dry-run` prints every write and
touches nothing. The install refuses (exit 3) when Claude's workforce sits beside this one and
nothing excludes it, and prints the one line that settles it:
`opencode service set env OPENCODE_DISABLE_CLAUDE_CODE 1`.

### Quick start

A running OpenCode server picks up the new plugin within a few seconds, so there is nothing to restart. `owf doctor` reports the host version, the
skill and agent roots, and any duplicate skill IDs.

The install ships fifteen skills you can use at once: a text evaluator, a code evaluator, a
security reviewer, a UI design reviewer, a house style for shared pages, a clickable app demo, a
plan writer, a decompiler for old executables, and the rest of the catalog. It also adds six
general-purpose agents (coder, designer, writer, worker, coordinator and advisor) for a project
that has not hired anyone yet. If you already have an agent with one of those names, or you edit one of these, yours is kept. The org engine is in the same payload: `owf audit` proposes roles from the
project's own evidence, `owf hire` writes one agent per role with its handbook and its Scope as
permissions, and `owf roster` reconciles chart and files.

```
/owf audit
/owf hire engineering
```

## Uninstall

The install keeps a record of every file it wrote. These two lines remove those files and nothing else:

```bash
cut -f3 ~/.config/opencode/workforce/installed.tsv | grep '^/' | tr '\n' '\0' | xargs -0 rm -f
rm -rf ~/.config/opencode/workforce ~/.local/bin/owf
```

Then restart the OpenCode server. To drop one of the generic agents (`workforce-coder` and the other five), delete its file from `~/.config/opencode/agents/`. Later installs leave it out, and `bash install --user --restore-agents` brings back any you deleted. To let one employee go instead, run `owf retire <role>` in the project. Each project's records stay in its own `.opencode/workforce/` until you delete that folder.

## Why This Exists

### One brain can't do every job

![An overwhelmed craftsperson at a cluttered workbench trying to do too many trades at once, while through doorways behind them specialists each work calmly at their own station](assets/images/one-brain-every-job.png)
*The people who actually do those jobs are one room away. We keep handing everything to the one person we already have.*

You ask your AI assistant to write homepage copy, then debug the checkout flow, then review a design comp. It does all three. The copy reads like a machine wrote it because the model that was running is built to write code, not sentences. The design review says "looks good" when the hero image is missing because a code model doesn't know what to look for in a layout. And the debug takes three passes because it's running on a model optimized for prose.

That isn't a broken tool. That's one employee being asked to do marketing, engineering, and QA at the same time. Nobody is good at all three of those things.

### Different brains for different work

We spent two years asking which model was best. [The answer turned out to be a routing problem, not a ranking one.](https://odysseyalive.com/focus/two-brains) The model that writes the strongest prose can't debug a callback. The one that untangles code can't write a sentence a person would say out loud. They are specialties, the same way a surgeon and a plumber both do excellent work and neither can do the other's job.

You already knew this. You switch models by feel. That instinct is right. But managing it by hand means remembering which model is good at what, swapping at the right moment, and hoping you don't forget.

### Instructions fade, structure doesn't

There is a second problem, and it compounds the first. Instructions you give at the start of a conversation lose their grip as the conversation grows. Nelson Liu and colleagues [measured this](https://aclanthology.org/2024.tacl-1.9/) (TACL, 2024) and named it "lost in the middle." A model retrieves worst from the middle of a long input and best from its edges. So the rules you wrote at the top are loudest before any work has happened, and faintest by the time the session is making the decisions that actually matter.

Managing by hand works until it doesn't, and the failure is invisible. The assistant stops following a rule it was given an hour ago, and you don't notice because it doesn't announce that it forgot.

![A forest path where breadcrumbs are being eaten by woodland creatures, but ahead the path leads to a warmly lit village of distinct workshops](assets/images/from-breadcrumbs-to-company.png)
*The crumbs get eaten along the way. The workshops don't go anywhere.*

### Name an owner, a scope, a check

The fix is structure, borrowed from how real companies already work.

**Name the owner.** Now someone is responsible. **Name the scope.** Now they won't wander into someone else's job. **Name the check.** Now they have to prove they did the work instead of just claiming it.

A set of instructions with those three things is an employee. A set of employees is a company you can talk to. The audit builds that company for your project: a CEO (your session) and one individual contributor per department to do the actual work. Each follows a handbook. Each stays inside a lane.

### Breaking out of the tunnel vision

![A craftsperson hunched over a workbench peering through a magnifying loupe at a tiny mechanism, completely absorbed, while the wall behind them has a large obvious crack. Through an open window, a second figure outside points directly at the crack the focused worker cannot see](assets/images/tunnel-and-outside-eye.png)
*You look through the loupe long enough, you stop seeing the crack in the wall. Someone who just walked up sees it right away.*

A model deep in a task locks onto its first reading and stops questioning it. Kumaran et al. [measured it](https://www.nature.com/articles/s42256-026-01217-9) in *Nature Machine Intelligence* (2026): when a model can see its own first answer, the odds that it changes its mind drop by 71%. Sharma et al. at Anthropic [documented sycophancy](https://arxiv.org/abs/2310.13548), models telling users what they want to hear, and Perez et al. [found it gets worse](https://arxiv.org/abs/2212.09251) as models get bigger. Jhaveri et al. [showed confirmation bias](https://arxiv.org/abs/2604.02485) in hypothesis exploration. Put those together and you get a model that walks confidently in the wrong direction.

We measured it on this project. Ten tunnels, ten wrong readings. Nine of the ten escapes came from outside the turn that formed the reading. Zero came from the model noticing on its own.

So the fix is never "look again." The widening mechanism classifies each ask before the turn starts, what kind of evidence would settle it, and checks whether that evidence was actually gathered when the turn finishes. If it wasn't, a fresh reader spawns in its own context with none of the original reasoning. That reader looks at what the turn concluded versus what the repository actually says. It never edits. The finding is the whole deliverable, and a perspective that sends you somewhere you weren't looking has done its job even when its own conclusion turns out wrong.

### "Done" means proven

![A craftsperson holding a finished piece up to a measuring gauge on the wall that reads PASSED, with completed items tagged green in a row on the bench and one rejected piece tagged red set apart](assets/images/done-means-proven.png)
*You can think it's ready all day. It still has to pass the gauge.*

This is the part that separates the system from a prompt template. Every employee names something that proves the work is finished: a command that returns successful, a set of tests that pass, a file that has to exist. Work that can't be checked by a command gets checked against a written catalog, a list of specific tells a reviewer grades against. *"Does this read as machine-written?"* is a matter of opinion. *"Does this trip three of these twelve specific tells?"* is close to mechanical.

No employee is allowed to call the job finished without its check clearing. A role whose check can't be named gets reported as unstaffed, not quietly hired with no bar to clear. An honest "not proven yet" beats a department that rubber-stamps itself.

## Known limits

This is a port of Claude Workforce, and some checks are not carried yet or are only partial.

**Sense and juror gaps**

- There is no `SubagentStart` ledger link and no inherited dockets for hand-backs.
- Cross-session, teammate and `[agent-msg ...]` messages are not classified. The injected filter does not yet carry the `[agent-msg` prefix.
- There is no silent-agent watch, no `queued_command` rows and no task-notification turns.
- Passing turns whose docket a claim trip raised get no 1-in-5 audit.
- The classifier thresholds and false-positive rates come from the upstream Claude prompt corpora (1,909 and 1,212 prompts) and have not been re-measured on OpenCode traffic.

**Work-list spawn tracking is partial**

- Only `subagent`, `task` and `agent` tool launches are recorded as spawn rows on the current issue.
- Each issue keeps at most 8 agent rows (`MAX_SPAWNS`). Once full, the oldest returned rows are dropped.
- A spawn whose order names no work-list row is shown beside every open row on that issue.
- The order text used to compare a child's hand-back is held in memory only. After a plugin or server restart the report comparison is skipped, though the child row still updates from the child's end event.

**Heavy jobs**

The heavy-job queue runs one heavy shell job at a time on a machine running one local model (`WORKFORCE_HEAVY_JOBS` unset). At most two are allowed, and only beside Claude Code's held browser place.

## The Full Theory

Everything behind these ideas is written out in the [Claude Workforce doctrine](https://github.com/odysseyalive/claude-workforce/blob/main/DOCTRINE.md), the project this one was ported from: the document hierarchy borrowed from Sam Carpenter's *Work the System*, the minimal instruction shape Boris Cherny argues modern models need, the measurement that set the three-tier ceiling before a line of code was written, the evaluators that grade against a written catalog instead of taste, and the honest parts stated without cushioning.

It is written for Claude Code, and two things work differently here. Every employee runs on the model your session already uses, so its advice on picking a model for each tier does not apply. And your `CLAUDE.md` is never edited or deleted.

### Further Reading

- [Two Brains: Why Dynamic Model Routing Beats Picking One AI](https://odysseyalive.com/focus/two-brains). The routing insight underneath this project.
- [Context Is the Interface](https://odysseyalive.com/focus/context-is-the-interface). Why what you show a model before you speak matters more than what you say.
- [Your AI Has Amnesia](https://odysseyalive.com/focus/your-ai-has-amnesia). Why assistants forget instructions, and why a cold reader can test a handbook its author can't.

## Standing on Shoulders

This project has two intellectual parents, and they disagree on almost everything.

**Sam Carpenter** wrote [*Work the System*](https://www.workthesystem.com), and the document hierarchy holding this project together is his: Strategic Objective at the top, operating principles underneath, working procedures at the bottom. Every decision conforms to the layer above it. So is his conviction that a procedure must be written for someone who has never seen the job, and that when work goes wrong the document is at fault.

**Boris Cherny** built [Claude Code](https://docs.anthropic.com/en/docs/claude-code), and his argument runs the other direction: modern models need the task, the guardrails, and the exit criteria, nothing more. Over-specifying steps is how experienced engineers hobble models that are already smarter than the instructions they're being given.

Both are right, for different readers. Carpenter is right for workers executing cold, with no history and nobody to ask. Cherny is right for coordinators reasoning about how to get something done. That disagreement settled the shape of the handbooks: ICs get procedures, leads get charters, and neither side had to win.

### People

Special thanks to **Joe Loudermilk**, who helped me understand why giving an LLM a second opinion opens doors. That conversation started everything the agent system became. There is a direct line from that moment to the adversarial panels the audit runs today.

Special thanks to **Wouter Dieters**, who helped me connect organizational theory to agency. An agent behaves differently once it has a role, a scope it won't leave, a check to pass, and someone it answers to. That observation is the design.

Thanks to **Sjoerd Tiemensma**, who convinced me to toss CLAUDE.md in favor of more agency. Thanks to **Jeff Polack**, who pointed out that this should support a personal install. Thanks to **Goda Go**, who never stops saying *save everything*. Thanks also to [**Autonomee**](https://www.skool.com/autonomee/about?ref=ab20c334980842ac864a041f7c84f88c) for hooking together some of the sharpest minds in the business.

## License

MIT. See [LICENSE](LICENSE).
