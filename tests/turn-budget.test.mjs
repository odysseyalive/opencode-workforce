// The turn budget's rules, without a host. Each case is one of the source's measured
// defects: a turn is a message, not a call; the 80% and cap-3 notices fire once per
// allowance; a handoff mark that is stale or undated refuses nothing; a cut agent of the
// same role refuses a replacement, and a spawn from inside a subagent does not.

import test from "node:test";
import assert from "node:assert/strict";

import {
  BUDGET_MARK,
  HANDOFF_STALE_AFTER,
  agentResumed,
  bare,
  claim,
  countTurns,
  counted,
  dueNotice,
  finalAt,
  finalPending,
  foldTail,
  guardSpawn,
  heldBy,
  keyed,
  launchedBackground,
  markHandoff,
  noticeText,
  readCap,
  readState,
  resumeAfterCut,
  turnRound,
  warnAt,
} from "../owf/plugin/turn-budget.js";

function assistant(blocks, extra) {
  const message = { content: blocks };
  Object.assign(message, extra || {});
  return JSON.stringify({ type: "assistant", message: message });
}

function toolUse(name) {
  return { type: "tool_use", name: name, input: {} };
}

function userText(text) {
  return JSON.stringify({ type: "user", message: { content: [
    { type: "text", text: text },
  ] } });
}

function toolResult() {
  return JSON.stringify({ type: "user", message: { content: [
    { type: "tool_result", content: "ok" },
  ] } });
}

const NOTICE = JSON.stringify({ type: "user", message: {
  content: "TURN BUDGET — you are at turn 32 of 40",
} });

test("a turn is an assistant message carrying a tool_use, not a call", () => {
  const textOnly = countTurns(assistant([{ type: "text", text: "thinking" }]) + "\n");
  assert.equal(textOnly.turns, 0);
  const thinkingOnly = countTurns(assistant([{ type: "thinking", thinking: "hm" }]) + "\n");
  assert.equal(thinkingOnly.turns, 0);
  const oneCall = countTurns(assistant([toolUse("Read")]) + "\n");
  assert.equal(oneCall.turns, 1);
});

test("parallel calls in one message share one turn", () => {
  const read = countTurns(assistant([
    toolUse("Write"), toolUse("Write"), toolUse("Read"),
  ]) + "\n");
  assert.equal(read.turns, 1);
  assert.equal(read.writes, 2);
  const threeMessages = countTurns([
    assistant([toolUse("Read")]),
    assistant([toolUse("Read")]),
    assistant([toolUse("Read")]),
  ].join("\n") + "\n");
  assert.equal(threeMessages.turns, 3);
});

test("writes ride the same parse, by exact tool name", () => {
  const read = countTurns([
    assistant([toolUse("Write"), toolUse("Edit"), toolUse("MultiEdit")]),
    assistant([toolUse("TodoWrite"), toolUse("Bash")]),
  ].join("\n") + "\n");
  assert.equal(read.turns, 2);
  assert.equal(read.writes, 3);
});

test("only whole lines are consumed, and the partial line is re-read", () => {
  const first = assistant([toolUse("Read")]) + "\n";
  const second = assistant([toolUse("Write")]);
  const head = countTurns(first + second);
  assert.equal(head.turns, 1);
  assert.equal(head.off, Buffer.byteLength(first, "utf8"));
  const rest = countTurns(first + second + "\n", head.off);
  assert.equal(rest.turns, 1);
  assert.equal(rest.writes, 1);
});

test("80% fires once, and not before", () => {
  assert.equal(warnAt(40), 32);
  assert.equal(finalAt(40), 37);
  const claims = new Set();
  assert.equal(dueNotice(claims, 0, 31, 40), "none");
  assert.equal(dueNotice(claims, 0, 32, 40), "warn");
  assert.equal(dueNotice(claims, 0, 32, 40), "none");
});

test("cap-3 fires once, and after 80%", () => {
  assert.equal(warnAt(20), 16);
  assert.equal(finalAt(20), 17);
  const claims = new Set();
  assert.equal(dueNotice(claims, 0, 16, 20), "warn");
  assert.equal(dueNotice(claims, 0, 17, 20), "final");
  assert.equal(dueNotice(claims, 0, 18, 20), "none");
});

test("the final notice is due first for every cap below 15", () => {
  assert.equal(warnAt(10), 8);
  assert.equal(finalAt(10), 7);
  const claims = new Set();
  assert.equal(dueNotice(claims, 0, 7, 10), "final");
  // The final branch spent the quieter one unspoken; the 80% turn says nothing new.
  assert.equal(claims.has("fired-warn"), true);
  assert.equal(dueNotice(claims, 0, 8, 10), "none");
});

test("a resumed round claims its own markers", () => {
  const claims = new Set();
  assert.equal(dueNotice(claims, 1, 7, 10), "final");
  assert.equal(claims.has("fired-final-1"), true);
  // Round 0 keeps the bare names, so a marker written before rounds were counted is read.
  assert.equal(dueNotice(claims, 0, 7, 10), "final");
  assert.equal(claims.has("fired-final"), true);
});

test("a prompt row after a delivered notice opens a round; a tool result does not", () => {
  const resumed = countTurns([
    userText("the order"),
    assistant([toolUse("Read")]),
    toolResult(),
    NOTICE,
    userText("continue the work"),
    assistant([toolUse("Write")]),
  ].join("\n") + "\n");
  assert.equal(resumed.turns, 2);
  assert.equal(resumed.rounds, 1);
  assert.equal(resumed.round_start, 1);
  assert.equal(resumed.writes, 1);

  const toolResultOnly = countTurns([
    assistant([toolUse("Read")]),
    NOTICE,
    toolResult(),
  ].join("\n") + "\n");
  assert.equal(toolResultOnly.rounds, 0);
});

test("the first prompt of a transcript is the order, not a resume", () => {
  const read = countTurns([
    userText("the order"),
    assistant([toolUse("Read")]),
  ].join("\n") + "\n", 0, [], true);
  assert.equal(read.turns, 1);
  assert.equal(read.rounds, 0);
});

test("BUDGET_MARK is the ASCII head the two notices share", () => {
  assert.equal(BUDGET_MARK, "TURN BUDGET");
});

test("the notice text carries the turn, the cap and the seven-section brief", () => {
  const warn = noticeText("warn", 32, 40);
  assert.match(warn, /turn 32 of 40/);
  assert.match(warn, /1\. The work order, verbatim/);
  const final = noticeText("final", 37, 40);
  assert.match(final, /turn 37 of 40\. RETURN NOW/);
  assert.match(final, /7\. What went wrong or blocked/);
  assert.equal(noticeText("none", 1, 40), "");
});

test("the handoff mark records its state, stamp and writes, and a stall", () => {
  const agent = { agent_id: "a1", agent_type: "coder", state: "running" };
  markHandoff(agent, { writes: 12, digest: "d1", hasUnmet: true, now: 1000 });
  assert.equal(agent.state, "handoff");
  assert.equal(agent.handoff_at, 1000);
  assert.equal(agent.handoff_writes, 12);
  assert.equal(agent.handoff_digest, "d1");
  assert.equal(agent.handoff_stalled, undefined);

  markHandoff(agent, { writes: 12, digest: "d1", hasUnmet: true, now: 2000 });
  assert.equal(agent.handoff_stalled, true);

  const moved = { agent_id: "a2", agent_type: "coder", state: "running" };
  markHandoff(moved, { writes: 1, digest: "d1", hasUnmet: true, now: 10 });
  markHandoff(moved, { writes: 2, digest: "d1", hasUnmet: true, now: 20 });
  assert.equal(moved.handoff_stalled, undefined);
});

test("a mark with no stamp blocks nothing", () => {
  const issue = { id: "i1", agents: [
    { agent_id: "a1", agent_type: "coder", state: "handoff" },
  ] };
  assert.deepEqual(heldBy(issue, "coder", 1000), []);
  assert.equal(guardSpawn({ tool_name: "subagent",
    tool_input: { subagent_type: "coder" } }, issue, { now: 1000 }).deny, false);
});

test("a mark older than 30 minutes blocks nothing; a live one does", () => {
  const issue = { id: "i1", agents: [
    { agent_id: "a1", agent_type: "coder", state: "handoff", handoff_at: 1000 },
  ] };
  assert.equal(HANDOFF_STALE_AFTER, 1800);
  assert.deepEqual(heldBy(issue, "coder", 1000 + 1800), ["a1"]);
  assert.deepEqual(heldBy(issue, "coder", 1000 + 1801), []);
});

test("a live handoff of the same role denies a fresh spawn", () => {
  const issue = { id: "i1", agents: [
    { agent_id: "a1", agent_type: "coder", state: "handoff", handoff_at: 1000 },
  ] };
  const decision = guardSpawn({
    tool_name: "subagent", tool_input: { subagent_type: "coder" },
  }, issue, { now: 1000, action: "Resume a1 with SendMessage." });
  assert.equal(decision.deny, true);
  assert.deepEqual(decision.held, ["a1"]);
  assert.match(decision.text, /a1 \(coder\)/);
  assert.match(decision.text, /Resume a1 with SendMessage\./);

  // The measured OpenCode names for the same call: `tool`, `input` and `input.agent`.
  const opencode = guardSpawn({ tool: "subagent", input: { agent: "coder" } },
    issue, { now: 1000 });
  assert.equal(opencode.deny, true);
});

test("another role passes", () => {
  const issue = { id: "i1", agents: [
    { agent_id: "a1", agent_type: "coder", state: "handoff", handoff_at: 1000 },
  ] };
  assert.equal(guardSpawn({ tool_name: "subagent",
    tool_input: { subagent_type: "reviewer" } }, issue, { now: 1000 }).deny, false);
});

test("a spawn from inside a subagent passes", () => {
  const issue = { id: "i1", agents: [
    { agent_id: "a1", agent_type: "coder", state: "handoff", handoff_at: 1000 },
  ] };
  assert.equal(guardSpawn({ tool_name: "subagent", agent_id: "a9",
    tool_input: { subagent_type: "coder" } }, issue, { now: 1000 }).deny, false);
});

test("a name that is not bare is never a spawn target", () => {
  assert.equal(bare("coder"), true);
  assert.equal(bare("../coder"), false);
  assert.equal(bare("a..b"), false);
  const issue = { id: "i1", agents: [
    { agent_id: "a1", agent_type: "coder", state: "handoff", handoff_at: 1000 },
  ] };
  assert.equal(guardSpawn({ tool_name: "subagent",
    tool_input: { subagent_type: "../coder" } }, issue, { now: 1000 }).deny, false);
});

test("a resume retires an earlier cut once, and never in the first allowance", () => {
  const claims = new Set(["fired-final"]);
  assert.equal(resumeAfterCut(claims, 0), "");
  assert.equal(resumeAfterCut(claims, 1), "fired-final");
  assert.equal(resumeAfterCut(claims, 1), "");
  assert.equal(claims.has("resumed-after-fired-final"), true);
});

test("a resume flips the newest handoff to running and retires the older one", () => {
  const ledger = { issues: [
    { id: "i1", agents: [
      { agent_id: "a1", agent_type: "coder", state: "handoff" },
    ] },
    { id: "i2", agents: [
      { agent_id: "a1", agent_type: "coder", state: "handoff" },
    ] },
  ] };
  assert.equal(agentResumed(ledger, "a1"), "i2");
  assert.equal(ledger.issues[0].agents[0].state, "returned");
  assert.equal(ledger.issues[1].agents[0].state, "running");
  assert.equal(agentResumed(ledger, "a1"), null);
});

test("a cap of 3 or less is no cap, and the frontmatter is required", () => {
  assert.equal(readCap("---\nname: coder\nmaxTurns: 40\n---\nbody"), 40);
  assert.equal(readCap("---\nmaxTurns: 3\n---"), null);
  assert.equal(readCap("---\nmaxTurns: 4\n---"), 4);
  assert.equal(readCap("name: coder\nmaxTurns: 40\n"), null);
});

test("a background launch is a command, not the text a command quotes", () => {
  assert.equal(launchedBackground({ tool_name: "Bash",
    tool_input: { command: "nohup python render.py &" } }), true);
  assert.equal(launchedBackground({ tool_name: "Bash",
    tool_input: { command: "sleep 1 &" } }), true);
  assert.equal(launchedBackground({ tool_name: "Bash",
    tool_input: { command: "echo 'a & b'" } }), false);
  assert.equal(launchedBackground({ tool_name: "Bash",
    tool_input: { command: "cat <<EOF\npayload &\nEOF\n" } }), false);
  assert.equal(launchedBackground({ tool_name: "Bash",
    tool_input: { run_in_background: true, command: "render" } }), true);
  assert.equal(launchedBackground({ tool_name: "Read",
    tool_input: { command: "nohup render &" } }), false);
  assert.equal(launchedBackground({ tool: "shell",
    input: { command: "setsid render" } }), true);
});

test("the round is anchored where the previous one ended", () => {
  assert.deepEqual(turnRound({ turns: 32, round_start: 0, round: 0 }, 40),
    { inRound: 32, allowance: 1, start: 0 });
  assert.deepEqual(turnRound({ turns: 45, round_start: 38, round: 1 }, 40),
    { inRound: 7, allowance: 2, start: 38 });
  // The cap-multiple backstop for a counter written before the anchor existed.
  assert.deepEqual(turnRound({ turns: 95, round_start: 0, round: 0 }, 40),
    { inRound: 15, allowance: 3, start: 80 });
  assert.deepEqual(turnRound({ turns: "95", round_start: -1, round: 0 }, 40),
    { inRound: 0, allowance: 1, start: 0 });
  assert.deepEqual(turnRound({ turns: 9 }, 0), { inRound: 9, allowance: 1, start: 0 });
});

test("the once-only marker is keyed by round, round 0 keeping the bare name", () => {
  assert.equal(keyed("fired-warn", 0), "fired-warn");
  assert.equal(keyed("fired-warn", 2), "fired-warn-2");
  const claims = new Set();
  assert.equal(claim(claims, "fired-warn"), true);
  assert.equal(claim(claims, "fired-warn"), false);
  assert.equal(claim(null, "fired-warn"), false);
});

test("a pending notice at a round start is read back from the round-keyed claims", () => {
  assert.equal(finalPending(new Set(["fired-warn"]),
    { turns: 32, round_start: 0, round: 0 }, 40), true);
  assert.equal(finalPending(new Set(["fired-warn-1"]),
    { turns: 45, round_start: 38, round: 1 }, 40), true);
  assert.equal(finalPending(new Set(), { turns: 45, round_start: 38, round: 1 }, 40), false);
});

test("folding a tail anchors a new allowance at the turn the prompt stood on", () => {
  const state = { turns: "x", writes: -1, round: 1, round_start: 5, off: 10 };
  foldTail(state, { turns: 2, off: 30, seen: {}, writes: 1, rounds: 1, round_start: 1 });
  assert.deepEqual(state, { turns: 2, writes: 1, round: 2, round_start: 1, off: 30 });
  const unchanged = { turns: 7, writes: 2, round: 0, round_start: 0, off: 9 };
  foldTail(unchanged, { turns: null, off: 9, seen: {}, writes: 0, rounds: 0,
    round_start: 0 });
  assert.deepEqual(unchanged, { turns: 7, writes: 2, round: 0, round_start: 0, off: 9 });
});

test("a malformed counter reads as zeros, and only known keys are written", () => {
  assert.deepEqual(readState("not json"), { off: 0, turns: 0, calls: 0, writes: 0,
    round: 0, round_start: 0 });
  const state = readState('{"turns":"9","writes":-2,"off":7,"extra":1}');
  assert.equal(state.turns, 0);
  assert.equal(state.writes, 0);
  assert.equal(state.off, 7);
  assert.equal("extra" in state, false);
  assert.equal(counted({ turns: 1.5 }, "turns"), 0);
});
