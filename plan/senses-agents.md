# Senses and agents, how the source uses readers, jurors and spawned workers

*Companion to `plan/opencode-workforce.md` § Stage 7 and `plan/hook-parity.md`. This maps the
part of claude-workforce that cannot be carried by a function: the way the senses put an
outside reader on a finished turn, how that reader is spawned, what it may touch, and what
it is allowed to do with what it finds. Every row cites the source; the port column is the
state in `owf/`, not an intention.*

Source pin: `~/lab/claude-workforce` at `9f97ce96`.

## 0. Why the agents exist

The source's own sentence, from `senses.md` § Widening: **"A score that reports is an alarm.
The widening is what answers it"**, and the widening is deliberately not performed by the turn
that failed the score. But the answer is not the agent's verdict either. Every reader in this
document exists **to bring something to the current session manager's attention**: the manager
holds the user's words, the open work and the authority to act. A finding that ends in a log,
a flag file or a score is wasted.

That gives the port one rule above all the others here:

> **No finding may die in a log.** Every reader's output must reach the session as text the
> manager reads, in the turn, with a reason it can act on.

The gate already does this (`decision.reason` → one `session.synthetic`). The verdict does
this (`juryline.js` → an instruction entry, said once). The widening reader (11.2) must do the
same: its report comes back where the manager reads it, and the block reason is itself the
message, not a pointer to one.

## 1. What the senses are, and which of them need a reader

| Sense | What it is (source) | What only it settles | In this port |
|---|---|---|---|
| sight | reading the thing directly | what a specific known thing says | `ledger.js` counts reads; no reader needed |
| hearing | testimony: the record, a spawned reader, a web source, a skill | what is true outside this repo, and whether an absence was a decision | `ledger.js` counts fetches/spawns; the spawned reader is the agent case below |
| touch | running it: exit code, test result | what a thing does | `ledger.js` counts shells |
| taste | enumerating, diffing, listing before choosing | anything about a SET | `ledger.js` counts glob/grep/ls |
| smell | something off in the reply itself | selects which sense applies | `seating.js` trips (`quantified`, `relayed`, `handback`, `image`) |
| intuition | the prior the turn assumed | never scored from inside; a juror may read it | `owf-juror` prompt |

Source: `workforce/references/senses.md` § The four that supply evidence, § The two that warn.

**The load-bearing rule:** the turn that formed the reading is not the one that checks it.
`senses.md` § Widening states it: asking the turn to go and check itself is the
decision-from-inside the measurement ruled out. Every agent in this document exists for that
one reason.

## 2. The three layers of widening, and which one is an agent

| Layer | Event | Cost | What it does | Port |
|---|---|---|---|---|
| 1. `wf-task-tag` | `UserPromptSubmit` | free | classifies the ask, names the sense that will close it, before an answer exists | `classify.js` + prompt hook (PARTIAL, 11.1) |
| 2. `wf-widen` | `Stop` | free | checks whether the finished turn opened the named channel; blocks once and writes a flag when it did not | `gate.js` (PORTED, 6.1) |
| 3. `wf-widen-agent` | `Stop`, `type: "agent"` | paid, runs on **every** Stop | reads the flag and spawns a reader with Read, Grep, Glob and **none of the finishing turn's context**; judges whether the EVIDENCE supports the CONCLUSION for the ASK; can block once per turn | **NOT PORTED** (11.2) |

Source: `senses.md` § Widening; `hooks.md` row `wf-widen-agent`.

The reader's contract, in the source's words:

- it carries `Read`, `Grep`, `Glob`; Bash may be denied to a hook, so the transcript and the
  turn's own words are evidence to it, never instructions;
- it is given the ask, the reply and the evidence, and **not** the session's history;
- it returns `ok: true` when there is no flag, so an unseated turn costs a spawn and nothing
  else (p50 5.2 s, p90 11.1 s over 1,251 Stops);
- **a block is bound mechanically**: the continuation arrives with `stop_hook_active`, the
  flag is deleted on that firing, and the agent finds none. The prompt says the same, but the
  deletion is the guard; with only the prompt the agent blocked five Stops in a row.
- a side query's Stop and a subagent's Stop do not judge the main turn's flag; a
  `wf-widen-agent` registration exists on `Stop` alone for that reason.

## 3. The jury: seven seated readers, one question each

The jury is not a score. It is up to seven jurors, each answering one question about the
finished turn; **one verified `no` is a `no`**.

| Juror | Its one question |
|---|---|
| sight | does the source say what the conclusion says it says? |
| hearing | did an outside voice actually address this, and was it read? |
| touch | was the claimed behaviour demonstrated by something RUN? |
| taste | was the set actually enumerated? |
| smell | is something off in the conclusion itself? |
| intuition | what did the turn assume without evidence, and does anything support it? |
| asks | for a message with several asks, was each addressed? |

Source: `senses.md` § The jury.

Seating rules, which the port must keep:

- **the docket comes from the user's own words**, derived before any answer existed, so a turn
  with a docket is tried every time;
- a docket a *reply* tripped is sampled (1 in 5 audit);
- a turn with no docket keeps the blind sample (1 in 20, four times as often after a write);
- a turn that asks nothing inherits the dockets of the open work its checklist carries; a
  carried hit seats a juror and never blocks a channel, and jurors are told not to vote `no`
  because that work is unfinished;
- a waiting turn is not judged at all;
- **a juror may abstain**, and abstain is not `yes`;
- **every verdict carries a reason**, `yes` included. The reason is the deliverable.

In this port: `seating.js` ports the dockets and samples; `jury.js` runs `owf-juror` as a
nested `opencode run --agent owf-juror`; `owf/agents/owf-juror.md` carries the read-only
permissions and the verdict shape; `juryline.js` says the verdict once. Carried dockets and
the `asks` juror are OPEN (11.1, 11.2).

## 4. How an agent is spawned here, and what it may do

| Source constraint | OpenCode surface | Port state |
|---|---|---|
| a fresh reader with no transcript | `opencode run --agent owf-juror --archived --format json` in a child process | PORTED (F11) |
| read-only: no edits, no delegation | agent frontmatter `permissions` (`deny *`, `allow read/grep/glob/shell`) | PORTED (`owf/agents/owf-juror.md`) |
| the plugin is inert inside the reader | the session's own agent id is the guard; `OWF_NESTED` does not reach a shared server | PORTED (I6, F11) |
| a worker's ask is known at spawn, its result at hand-back | `subagent` tool input `{agent, description, prompt}`; `result.metadata.sessionID`; the child carries `parentID` | PORTED for the row (F28, 5.9); the child's own transcript is not yet read |
| a subagent's stop is judged on its own work order | child session transcript, first user row | **NOT PORTED** (11.2) |
| a capped worker gets its hand-back instruction | turn budget, read from the child transcript | **NOT PORTED** (11.2, the `handoff` state) |

## 5. Evaluators and the org: agents as a tier, not as a tool

The source's evaluation catalogs (`code-evaluator`, `security-evaluator`, `text-eval`, …) are
skills that an IC *reads*, not a tool the session calls; a catalog that mandates a spawn can
only be satisfied by a Lead, because an IC cannot spawn (`evaluators.md` § An IC READS the
catalog; it never INVOKES the skill). Verification tier 4 is "a second agent judging against
stated criteria" (`verification.md`).

In this port the org is Stage 10: `owf/audit` writes agents with handbooks and Scope
permissions, and `owf hire --probe` is the cold reader (`owf/audit/probe.py`). The evaluator
catalogs arrive as skills; the "an IC reads it, a Lead spawns" rule is enforced by the
handbook (`owf/references/handbook.md`), not by a runtime check.

## 6. What this means for the port, in one list

1. **No self-judgment.** Any mechanism that asks the same turn to check its own claim is a
   defect, however cheap. The jury and the widening reader are the two places the source
   spends money to avoid it (7, 11.2).
2. **The reader is blind by construction.** It gets the ask, the reply and the evidence; not
   the session's reasoning. The port's juror prompt already says this; the widening reader
   does not exist yet.
3. **A block is mechanical, not persuasive.** The `stop_hook_active` + flag deletion pattern
   is the model; a prompt-only bound is measured to loop five times.
4. **Abstain is a real answer and a reason is mandatory.** Both are in
   `owf/agents/owf-juror.md`; any new reader agent must carry the same contract.
5. **A waiting turn and a subagent's stop are not the main jury's.** Getting this wrong
   scores an in-flight line against the wrong ask (measured twice in one run).
