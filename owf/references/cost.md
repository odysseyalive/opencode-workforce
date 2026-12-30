# What a juror costs

<!-- Authored here. No source file is imported. The numbers were measured on one host on
     2026-12-11 and are a property of that host, not a promise about another. The runner
     records them per turn, so a later reader can replace this page with fresh numbers
     rather than trusting these. -->

The jury is the expensive layer. The gate costs one comparison and one synthetic; a juror
costs a model call. This page records what that call actually spent, measured on the same
host as the platform facts, so G3 can decide whether the jury ships on with a number in hand
instead of an adjective.

## The unit

One seated turn is one nested `opencode run --agent owf-juror --archived --format json`,
read-only, with the four blocks composed from `ctx.session.context`. This port sends every
seated sense in that one call: the row's "seats" are the docket the single juror judged. It
is not one process per sense.

The runner reads `step_finish` events from the JSON stream and sums `tokens.input`,
`tokens.output`, `tokens.reasoning`, `tokens.cache.read` and `cost`. It also records wall
time in `ms`, which includes process start, the model's tool step(s) and its answer.

## Measured samples

| Sample | Seats | Verdict | Wall | Input | Output | Reasoning | Cache read | Cost |
|---|---|---|---|---|---|---|---|---|
| P7b runner, a false claim about a README | sight | no | 5.5 s | 2,781 | 113 | 124 | 2,432 | 0 |
| P7c judgment, no outside voice | hearing | yes | 5.8 s | 2,534 | 120 | 317 | 0 | 0 |
| P7c work, a result never run | touch | yes | 35.7 s | 4,317 | 503 | 3,840 | 5,760 | 0 |

Conditions: OpenCode v2.4.6 on Linux, one private server per case, the user-scope plugin,
`OWF_JURY=on` for the seating fixture. The model was the session's inherited model (recorded
at the time as `deepseek-v4.1-flash` on `opencode-go`, variant `default`). Nothing in this
project selects a model; the page names it because a cost measured on an unnamed model is not
a measurement.

`Input` is the uncached input count. `Cache read` is context the provider served from cache;
it is not added to `Input`, and on a local model it is not a bill. `Cost` was 0 on this host
because the provider reports 0 for it. On a metered provider, `cost` is the number that
travels and the token counts are the ones a reader can reprice.

## What the numbers say

- **Wall time is model latency, not tools.** The juror made one or two read-only steps in
  each sample. The spread from 5.5 s to 35.7 s is the model thinking about the same size of
  case, not a tool that ran long.
- **Input dominates.** The composed prompt is 453 characters in the runner sample, and the
  juror reads a file or two on top of it. Output and reasoning are small by comparison.
- **A volatile run is bounded.** On one earlier work-case pass the record had not appeared
  after 155 s; the probe's poll was raised to 300 s and the next pass wrote the record at
  35.7 s. A juror that hangs is stopped by the runner's 180 s timeout and recorded as a
  diagnostic, never as a verdict, so the worst case is a delay and a failed seat, not a stuck
  turn.
- **The record of earlier turns adds up to 12,000 characters** (since 2026-12-29), roughly 3,000
  tokens, plus a read or two when the juror opens a cut item. A first turn adds nothing but the
  record's rules, about 1,600 characters. Counted from the limits, not from a paid run.
- **The record holds the newest 16 MB of a session**, counted as the bytes of the file, with the label
  that stands on every line. All of a 400 MB session was too long a text for the server to build, and
  the turn went unjudged. One item fills at most 4 MB and is cut in the middle above that. The prompt
  says how many items were left out and marks a cut one.
- **Three samples are not a rate.** They show the order of magnitude of one call. They do
  not measure the per-turn spend, because that depends on how often the docket seats, and the
  seating rates are inherited from Claude traffic (G2), not re-measured on OpenCode traffic.

## What bounds the spend

The jury runs only when 7.3 seats it:

- a docket from the user's words, on every turn that has one;
- a claim the reply trips (`quantified`, `relayed`, `handback`, `image`), on every turn it fires;
- otherwise the blind sample, 1 in 20, and four times as often (1 in 5) on a turn that wrote
  to the tree.

A turn with no docket and no trip is not judged 19 times out of 20. The jury is on by
default at G3; `"jury": false` in a project or `OWF_JURY=off` silences it.

A verified `no` from any seat, including the blind sample, sends one continuation with the
juror's reason. That next turn is normal model work: its cost is not in the samples above,
and it is the reason a false `no` is the expensive failure mode.

## Where the numbers live

- Each seated turn appends a record under `.opencode/workforce/jury/<sessionID>.jsonl` with
  `ms`, `tokens` and `cost`. `bin/owf jury --last` prints them beside the verdict and reason.
- `tests/probes/p7b_jury.mjs` records the runner's sample. `tests/probes/p7c_seating.py`
  records the two seating samples. Their evidence files are under `tests/probes/evidence/`.

## What is not measured

- The cost of the continuation turn a verified `no` may cause. The jury's own call is on this
  page; the model's next turn is a normal turn and is not.
- A per-sense split. One call carries every seat, so a per-sense price would be a division,
  not a measurement.
- OpenCode traffic rates for the seating rules. G2 carried the upstream rates unchanged, and
  this page does not turn them into a claim about this host.
