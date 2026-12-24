// turn-budget: tell a capped employee it is near its step limit, once, in time to write.
//
// Ported from `workforce/bin/wf-turn-budget` (4af850a5). Until 2026-12-23 this file was the
// source's transcript arithmetic, 877 lines that nothing imported, because v2.4.6 had shown no
// cap, no way to count a child's steps and no way to reach it. v2.6.6 has all three (F49), so
// the arithmetic is gone and the rules are what is left.
//
// THE DEFECT (source 4-24). Two of 18 orders hit their cap with the work finished and verified,
// and returned no report: nobody had written down what was done, and an agent cannot count its
// own turns.
//
// WHAT THE HOST DOES (F49). `steps: N` in an agent's frontmatter allows N model requests in one
// run. On the Nth the host turns the tools off and asks for a closing reply, so a cut child does
// report, but it can no longer save anything. These notices come while it still can. A child
// sent more work, by `subagent` with its `sessionID`, starts a new run with N more.
//
// AN AGENT WITH NO `steps` HAS NO CAP and hears nothing.

// 80% of the cap, rounded up: 40 -> 32, 10 -> 8.
export function warnAt(cap) {
  return Math.ceil(cap * 4 / 5);
}

// Three steps before the end, which is measured room to obey (source 74-97): at two, an agent
// wrote its files on the last turns it had and was cut before its reply.
export function finalAt(cap) {
  return cap - 3;
}

// A cap of 3 or less puts the final notice before the first step, so it is no cap to warn of.
export function usableCap(value) {
  return Number.isInteger(value) && value > 3 ? value : 0;
}

export const WARN_TEXT =
  "STEP BUDGET: you have used {used} of {cap} steps, which is 80% of your limit. You cannot count " +
  "your own steps, and on the last one your tools stop working.\n" +
  "If your work is complete, finish normally and ignore the rest. Otherwise start nothing new. " +
  "Write what you have to the artifact path your handbook or order names, with every exit " +
  "criterion marked MET or UNMET and its evidence, then reply with what is done, what is left as " +
  "the next concrete action, and what must not be redone. Do not wait for a background job: give " +
  "its log path and the line that means it finished. Whoever sent you can continue this same " +
  "session with a fresh allowance.";

export const FINAL_TEXT =
  "STEP BUDGET: {used} of {cap} steps used. RETURN NOW with whatever exists. Verify nothing more. " +
  "If the artifact is not written, write it in one call, then reply: what is done, what is left, " +
  "what must not be redone. A partial account beats one the limit cuts off.";

function fill(text, used, cap) {
  return text.replaceAll("{used}", String(used)).replaceAll("{cap}", String(cap));
}

// The notice due before the next step of a run, or "". `run` is `{steps, warned, final}`, with
// `steps` the ones already spent, and the once-only mark is set here so the text and the rule
// cannot disagree. Both due at once means the stronger one speaks: under a cap of 15 the final
// one comes first, and it spends the quieter one unspoken.
export function stepNotice(run, cap) {
  if (!usableCap(cap)) return "";
  if (run.steps >= finalAt(cap)) {
    if (run.final) return "";
    run.final = true;
    run.warned = true;
    return fill(FINAL_TEXT, run.steps, cap);
  }
  if (run.steps >= warnAt(cap) && !run.warned) {
    run.warned = true;
    return fill(WARN_TEXT, run.steps, cap);
  }
  return "";
}

// ---- the cut agent on its issue (source 886-1136) ----
// A CUT AGENT IS RESUMED, NOT REPLACED. Measured: a session cut a filer, spawned a second and
// then a third, and resumed none of them. The mark expires, because a session picked up the next
// day must not be held by it.
export const CUT_STALE_MS = 30 * 60 * 1000;

// Mark a handed-back row whose run spent the whole cap. True when it was marked. `markStarted`
// moves the row back to `running` when the child is sent more work.
export function markCut(entry, run, cap, at) {
  if (!entry || !run || !usableCap(cap) || run.steps < cap) return false;
  entry.state = "handoff";
  entry.handoff_at = at;
  return true;
}

export function cutNote(entry, cap) {
  return "The " + entry.agent_type + " subagent (" + entry.agent_id + ") used all " + cap +
    " of its steps, so its reply may describe unfinished work. If anything is left, continue that " +
    "same agent: call `subagent` with sessionID \"" + entry.agent_id + "\" and the next action. It " +
    "keeps its context and gets a fresh allowance. A new agent would start the work over.";
}

// The cut agents of this role that hold work on this issue. ONLY THE CURRENT ISSUE: a cut agent
// on another one is holding different work.
export function heldBy(issue, role, at) {
  const now = Date.parse(at);
  return ((issue && issue.agents) || []).filter((agent) => {
    if (!agent || agent.state !== "handoff" || agent.agent_type !== role) return false;
    const age = now - Date.parse(agent.handoff_at);
    return age >= 0 && age <= CUT_STALE_MS;
  });
}

// The reason a fresh spawn is refused, or "". ONCE PER CUT AGENT, where the source refuses until
// the mark expires: here a run that finished exactly on its last step looks the same as a cut
// one, and a refusal that cannot be answered would wedge the session.
export function refuseSpawn(input, issue, at) {
  const value = input || {};
  if (value.sessionID) return "";
  const held = heldBy(issue, value.agent, at).filter((agent) => !agent.handoff_told);
  if (!held.length) return "";
  for (const agent of held) agent.handoff_told = true;
  return "Stopped once: a " + value.agent + " subagent used all of its steps on this work and " +
    "still holds its context (" + held.map((agent) => agent.agent_id).join(", ") + "). Continue " +
    "it by calling `subagent` with that sessionID and the next action. If it had finished, or " +
    "this order is different work, run the same call again; it will pass.";
}
