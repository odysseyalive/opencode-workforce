// turn-end — the order of the four voices at the end of a turn, which is the rule that keeps
// one turn from receiving two continuations.
//
// Source: `wf-widen` blocks at `Stop` with `decision: "block"` and a reason
// (workforce/bin/wf-widen:3078-3083), and the header states the property: the reason does not
// end the turn, it becomes the next instruction and the work continues
// (workforce/bin/wf-widen:33-36). `senses.md:404-414` names the same rule: the block's reason
// carries the instruments that were on the machine and untouched.
//
// I8 (user, 2026-12-12): verification outranks turn latency. The order is the promise, then
// the sense gate, then the seated jury, and only then the work list. The jury is AWAITED, not
// backgrounded: a `no` that lands after the work list has started sends a second continuation
// into a turn that is already working, and the measured cost of waiting (median 110 s) is
// smaller than redoing the turn.
//
// The stages answer one question each: did this stage send a continuation? A yes stops the
// sequence, because one turn gets one. A stage that cannot run answers no, so a broken voice
// silences itself and never silences the ones after it.

export const STAGES = ["gate", "jury", "worklist"];

// 11.8 (user direction, 2026-12-12): at the end of the turn a continuation produced, the
// GATE is skipped and the JURY is not. The source ran the continuation unjudged; the loop
// needs the opposite, because the continuation is the turn the `no` asked for. Clearing the
// flag here is what lets the jury seat again; the gate is skipped by the caller's early return,
// and `cycle` advances so the next round has its own guard key.
export function continuationState(state) {
  return { cycle: ((state && state.cycle) || 0) + 1, continuation: false };
}

export async function turnEnd(steps, report) {
  const say = typeof report === "function" ? report : () => {};
  for (const name of STAGES) {
    const stage = steps && steps[name];
    if (typeof stage !== "function") continue;
    let fired = false;
    try {
      fired = Boolean(await stage());
    } catch (error) {
      say(name, error);
      continue; // a stage that threw sent nothing; the next stage still gets its turn
    }
    if (fired) return name;
  }
  return "";
}
