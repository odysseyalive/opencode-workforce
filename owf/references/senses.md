# The six senses

<!-- Ported from claude-workforce/workforce/references/senses.md at 9f97ce96. The doctrine is
     the same; the host names and the mechanisms this port does not carry are OpenCode's.
     What was left out is named at the end of this file, never silently dropped. -->

A tunnel is not too little evidence. It is all of the evidence through one aperture, and it
feels like thoroughness from inside, which is why noticing does not work.

The measurement this file rests on: in one working session with ten tunnels, **nine of the
ten escapes came from outside** the turn that formed the reading (six from the user, three
from a spawned reader). The tenth came from re-reading a tool's raw output. **None came from
noticing.** So the fix is not "look again". It is "open a channel this turn has not opened."

## The four evidence channels

| Sense | What it is | What only it can settle |
|---|---|---|
| **sight** | reading the thing directly: the file, the line, the source | what a specific known thing says |
| **hearing** | testimony: the record (`git log`, the changelog, decision notes), a fetched page, a search, a spawned reader, a skill. A voice that is not this turn's own reasoning | anything true of the world outside this repo, and whether an absence here was a decision |
| **touch** | running it: shell output, an exit code, a test, a build | what a thing does, as against what a document says it does |
| **taste** | discriminating between near-identical candidates: enumerating, diffing, listing before choosing | anything about a set: what is all of them, what is missing, what is only |

## The two that warn

**Smell** is something off in the reply itself, caught without re-reading the subject. It
selects which sense applies; it never scores one.

**Intuition** is the prior: what was asserted because it seemed right. It is never scored,
because scoring it means judging it from inside the faculty that is impaired. It is seated
as a juror instead, and it reads what the turn assumed.

## Rules that keep the count honest

**The record is testimony, and it is hearing.** A turn that reads `git log` for a decision
has heard a voice outside itself. A turn that reads a source file has used sight. The
difference is whether the thing read was written to record a decision. The counting rules
live in `owf/plugin/ledger.js`, not in this page.

**Match the channel to the claim, not to the effort.**

- "There is no X" or "X is the only one" goes to **taste**. A point read samples a set; more
  sight never closes a claim about the set.
- "X is deprecated" or "the current way is Y" goes to **hearing**. Local documents go stale,
  and a repository cannot know the world.
- "This script does X" goes to **touch**. Prose can describe a script in working detail that
  does not exist; a run can tell.
- "This file says X" goes to **sight**, and sight alone is enough.

**Two reads of two documents in the same repo are one channel, not two.** Corroboration
needs a different aperture, not a second sample through the same one.

**Widening means consulting something not yet consulted.** Restating the conclusion with more
confidence is the tunnel continuing, and it registers as work.

## The ask is tagged before the answer exists

A reply scan is reactive and it reads the turn's own prose, the same surface a tunnel is built
out of. The prompt hook runs before admission (F5/F6), classifies the ask, and writes the
docket the gate and jury read. The seven kinds are the ways work here has gone wrong, not a
taxonomy:

| Kind | The ask looks like | Closed by |
|---|---|---|
| `history` | why was this removed, should we restore it, was it deliberate | hearing |
| `world` | is it deprecated, what is current, still supported | hearing |
| `judgment` | should we, why not, is that a good idea, what do you think | hearing |
| `behaviour` | does it work, why does it fail, what does it return | touch |
| `existence` | is there any, how many, list every, anywhere else | taste |
| `incident` | what went wrong, why did it break, diagnose | hearing |
| `work` | do X, let's start, can you add, you never did X | touch |

The table is generated from `wf-task-tag` into `owf/data/task-kinds.json`; the JS classifier
is parity-tested against the Python source. Three rules are load-bearing:

- **An ask can be two kinds at once.** "Why was this removed and does it still work" needs
  hearing and touch; taking only the first match drops the other silently.
- **`work` is jury-only.** A draft, an answer or a plan is work no command closes, so a zero
  touch count must not block. Whether a claimed result was shown by a run is the touch
  juror's question.
- **Injected preamble is not an ask.** A skill preamble, a continuation summary or a harness
  notice opens no docket. A message that arrives as `[agent-msg ...]` is not yet filtered;
  that gap is named at the end.

The classifier's false-positive budget is inherited, not re-measured here (G2,
`owf/data/thresholds.json`): a blocking kind is held to 1.5%, the 0.5% level is reserved for
the reply-claim triggers, the audit sample is 1 in 5, and the blind sample is 1 in 20.

## The gate

On `session.execution.succeeded` (F9; `session.idle` never arrived on v2.4.6), the gate
compares the docket with the counts the ledger recorded. A blocking channel with zero calls
gets one synthetic continuation, naming what was untouched and offering the honest exit:
open the channel, or state in one line why it does not apply.

The gate and the amount of response are one design, not two: the gate can speak only at
a turn end, so every added response is another chance to redirect the work before it is
done. That is why the work list splits a row into a plan turn and a work turn, and why a
reply opens by saying what it is about to do: the plan is what the gate judges, before
the work exists. A single large reply at the end gives the gate exactly one look, at the
only moment when nothing can be changed.

The continuation is never gated. A child session is skipped. A turn waiting on a running
child is skipped. `"gate": false` in `opencode.json` or `OWF_GATE=off` silences the gate.

Before the sense gate, the ASKS line compares two counts (`countAsks`, `sectionCount`):
a message that raised three requests and a reply that carries one section is one
continuation asking for one heading per thing asked. It is checked once per user message,
not once per plan turn: the plan reply is not the answer to the message, and re-checking it
would compare one line with every ask raised. It is not the sense gate and is
not silenced by `OWF_GATE`.

## The jury

The source's seven jurors, yes or no, no numbers: the six senses, and `asks`, which checks
that every request in a multi-ask message was answered in its own section. `asks` joins the
docket when `countAsks` reads two or more requests from the user's own words, and the call
adds the turn's checklist as `docket.asks` (`wf-widen.hand_checklist_to_jury`). A verdict
always carries a reason, and abstain is not yes.

A docket from the user's words seats its juror every time. A reply-claim trip (`quantified`,
`relayed`, `handback`, `image`) seats every time too, and never blocks on a channel count. A
turn with no docket and no trip keeps the blind sample: 1 in 20, four times as often after a
write, with `smell` and `intuition`. The sample is an audit of what the classifier missed, not
a score.

G3 (2026-12-11) decided the jury ships on by default and that any verified `no` sends one
continuation, matching `wf-widen-agent`. The gate and the jury share one once-per-turn guard,
so a turn is continued once, whichever voice found the fault. The guard advances when a
continuation starts a new assistant turn, so the plan after a block is judged too, but never
by the voice that sent that continuation. `"jury": false` or `OWF_JURY=off` silences the jury.

The 300 s cap stays. One run hit it (turn 17, 300001 ms) while healthy runs took 19 s, 7.8 s,
57 s, 106 s and 115 s; raising the cap would turn a hung child into a longer wait, and the cap
is the safety net, not the failure to chase. The other failure was a no-verdict exit 1 in 19 s,
which is not a timeout; the nested run now records the child's stderr tail in the diagnostic,
so the next exit 1 names its own cause instead of reading as silence.

## What this port does not carry

Named so a later reader can tell an omission from a promise:

- The `SubagentStart` ledger link and inherited dockets for hand-backs.
- Cross-session, teammate and `[agent-msg]` message classification. The classifier's
  injected list does not yet carry the `[agent-msg` prefix.
- The silent-agent watch, `queued_command` rows, and task-notification turns.
- The 1-in-5 audit of passing turns whose docket a claim trip raised.
- The 1,909-prompt and 1,212-prompt corpora. Their rates are inherited, not re-measured on
  OpenCode traffic.

## Section map to the source

The source `workforce/references/senses.md` is 414 lines; this reference is a rewrite that keeps
the rules and drops the repetition. The map:

| Source lines | Source section | Here |
|---|---|---|
| 1-31 | The six senses | `## The six senses`, `owf/plugin/ledger.js` `SENSES` |
| 32-77 | Guidelines | `## Rules that keep the count honest`, `owf/plugin/gate.js` `SENSE_HOW` |
| 78-136 | Tagging the task | `## The ask is tagged before the answer exists`, `owf/plugin/classify.js` |
| 137-192 | The jury | `## The jury`, `owf/plugin/jury.js` |
| 193-288 | Widening | `## The gate` and the work list; the subagent half is open to port since F37 changed on v2.6.6 |
| 289-329 | Quantified and relayed claims | `owf/plugin/seating.js` `claimTrips` |
| 330-367 | A turn from a worker's report | `owf/plugin/seating.js` `claimTrips` (handback) |
| 368-403 | An image | `owf/plugin/seating.js` `claimTrips` (image) |
| 404-414 | Where this is enforced | `owf/plugin/index.js` turn end, `owf/plugin/gate.js` |
