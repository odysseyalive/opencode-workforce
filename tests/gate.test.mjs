// The gate's decision, without a host. These are the rules a live turn cannot be relied on
// to exercise: jury-only work never blocks, a continuation is never gated, a disabled gate
// stays silent, and a docket with one opened channel and one untouched channel blocks on the
// unchanged one only.

import test from "node:test";
import assert from "node:assert/strict";

import { blockingSenses, decide, gateLine, planCheck, reasonFor, SENSE_HOW, waitingOnParts } from "../owf/plugin/gate.js";

test("every channel names how to open it", () => {
  for (const sense of Object.keys(SENSE_HOW)) assert.ok(SENSE_HOW[sense]);
  assert.match(SENSE_HOW.hearing, /record/);
});

const ask = (kinds) => ({ injected: false, kinds });
const counts = (over) => Object.assign(
  { sight: 0, hearing: 0, taste: 0, touch: 0 }, over || {});

test("a hearing docket with no hearing blocks", () => {
  const result = decide({
    ask: ask([{ kind: "history", sense: "hearing", juryOnly: false }]),
    counts: counts(),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, true);
  assert.deepEqual(result.missing, ["hearing"]);
  assert.match(result.reason, /history/);
  assert.match(result.reason, /hearing/);
});

test("the same docket passes once hearing is counted", () => {
  const result = decide({
    ask: ask([{ kind: "history", sense: "hearing", juryOnly: false }]),
    counts: counts({ hearing: 1 }),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, false);
});

test("work is jury-only and never blocks, even with no touch", () => {
  const result = decide({
    ask: ask([{ kind: "work", sense: "touch", juryOnly: true }]),
    counts: counts(),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, false);
});

test("a continuation is never gated", () => {
  const result = decide({
    ask: ask([{ kind: "history", sense: "hearing", juryOnly: false }]),
    counts: counts(),
    continuation: true,
    enabled: true,
  });
  assert.equal(result.block, false);
});

test("a disabled gate stays silent", () => {
  const result = decide({
    ask: ask([{ kind: "history", sense: "hearing", juryOnly: false }]),
    counts: counts(),
    continuation: false,
    enabled: false,
  });
  assert.equal(result.block, false);
});

test("an injected preamble is not an ask", () => {
  const result = decide({
    ask: { injected: true, kinds: [] },
    counts: counts(),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, false);
});

test("a plan that names the ask and says what it will do passes", () => {
  assert.equal(planCheck(
    "Plan: port the passages module by reading the source and writing the port.",
    "port the passages module"), "");
});

test("a plan that does not name the ask fails", () => {
  assert.match(planCheck("Done, moving on.", "port the passages module"),
               /did not name the ask/);
});

test("a plan that names the ask but says nothing about the work fails", () => {
  assert.match(planCheck("the passages module", "port the passages module"),
               /not what it will do/);
});

test("an unreadable reply is not a failed plan", () => {
  assert.equal(planCheck("", "port the passages module"), "",
               "the turn-end context can lag the reply; absence is not a block");
});

test("the gate line says a clean turn, a block, a plan retry and a work-list continuation", () => {
  assert.match(gateLine(null), /clean/);
  assert.match(gateLine({ turn: 3, source: "gate", missing: ["taste"] }),
               /blocked on taste/);
  assert.match(gateLine({ turn: 4, source: "plan" }), /re-planned/);
  assert.match(gateLine({ turn: 5, source: "worklist" }), /work list continued/);
});

test("only the untouched channel is named", () => {
  const result = decide({
    ask: ask([
      { kind: "history", sense: "hearing", juryOnly: false },
      { kind: "behaviour", sense: "touch", juryOnly: false },
    ]),
    counts: counts({ touch: 2 }),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, true);
  assert.deepEqual(result.missing, ["hearing"]);
});

test("two untouched channels are both named, once each", () => {
  const result = decide({
    ask: ask([
      { kind: "history", sense: "hearing", juryOnly: false },
      { kind: "behaviour", sense: "touch", juryOnly: false },
      { kind: "incident", sense: "hearing", juryOnly: false },
    ]),
    counts: counts(),
    continuation: false,
    enabled: true,
  });
  assert.deepEqual(result.missing, ["hearing", "touch"]);
  assert.match(result.reason, /hearing/);
  assert.match(result.reason, /touch/);
});

test("blockingSenses drops jury-only hits", () => {
  assert.deepEqual(
    blockingSenses(ask([
      { kind: "work", sense: "touch", juryOnly: true },
      { kind: "history", sense: "hearing", juryOnly: false },
    ])),
    ["hearing"]
  );
});

test("the reason offers the honest exit", () => {
  const reason = reasonFor(["taste"], ask([{ kind: "existence", sense: "taste" }]));
  assert.match(reason, /open the channel/);
  assert.match(reason, /one line why it does not apply/);
});

test("a gate block hands the turn the instrument that was here and untouched", () => {
  const result = decide({
    ask: ask([{ kind: "history", sense: "hearing", juryOnly: false }]),
    counts: counts(),
    continuation: false,
    enabled: true,
    unused: { agents: ["owf-juror"], skills: [] },
  });
  assert.match(result.reason, /On this machine, unused:/);
  assert.match(result.reason, /owf-juror/);
});

test("a gate block with nothing left to name still states the channel", () => {
  const result = decide({
    ask: ask([{ kind: "existence", sense: "taste", juryOnly: false }]),
    counts: counts({ hearing: 1 }),
    continuation: false,
    enabled: true,
    unused: { agents: [], skills: [] },
  });
  assert.doesNotMatch(result.reason, /On this machine/);
  assert.match(result.reason, /taste/);
});

// 6.5's background half: a child still running is not judged.
const turn = (parts) => [{ role: "assistant", content: parts }];

test("a running subagent part means the turn is waiting", () => {
  assert.equal(waitingOnParts(turn([
    { type: "tool", name: "subagent", state: { status: "running" } },
  ])), true);
});

test("a completed subagent part is not a wait", () => {
  assert.equal(waitingOnParts(turn([
    { type: "tool", name: "subagent", state: { status: "completed" } },
  ])), false);
});

test("a running tool that is not a child is not a wait", () => {
  assert.equal(waitingOnParts(turn([
    { type: "tool", name: "shell", state: { status: "running" } },
  ])), false);
});

test("a background shell whose process is alive means the turn is still running", () => {
  assert.equal(waitingOnParts(turn([
    { type: "tool", name: "shell", state: { status: "completed",
      output: "Command moved to the background (shell ID: sh_x)\nPID: " + process.pid +
        "\nOutput is streaming to: /tmp/x.out\n" } },
  ])), true);
});

// MEASURED shape (F43, p43_background_pid.py): the PID is in metadata, `output` is empty,
// and the human-readable line sits in content[].text. The gate read output alone, so this
// case is the one that was never seen while the skip silently did nothing.
test("the measured background shape carries its PID in metadata", () => {
  assert.equal(waitingOnParts(turn([
    { type: "tool", name: "shell", state: { status: "completed", output: "",
      metadata: { pid: process.pid, status: "running" },
      content: [{ type: "text", text: "Command moved to the background (shell ID: sh_x).\n"
        + "PID: " + process.pid + "\nOutput is streaming to: /tmp/x.out\n" }] } },
  ])), true);
});

test("a completed background part whose metadata PID is gone is not a wait", () => {
  assert.equal(waitingOnParts(turn([
    { type: "tool", name: "shell", state: { status: "completed", output: "",
      metadata: { pid: 999999999, status: "running" },
      content: [{ type: "text", text: "PID: 999999999\n" }] } },
  ])), false);
});

test("the PID in content text is read when neither metadata nor output carries one", () => {
  assert.equal(waitingOnParts(turn([
    { type: "tool", name: "shell", state: { status: "completed", output: "",
      content: [{ type: "text", text: "Command moved to the background.\nPID: "
        + process.pid + "\n" }] } },
  ])), true);
});

test("a background shell whose process is gone is not a wait", () => {
  assert.equal(waitingOnParts(turn([
    { type: "tool", name: "shell", state: { status: "completed",
      output: "Command moved to the background (shell ID: sh_x)\nPID: 999999999\n" } },
  ])), false);
});

test("a running part in any message is found, and no messages is not a wait", () => {
  const messages = [
    { role: "user", content: [{ type: "text", text: "do it" }] },
    { role: "assistant", content: [
      { type: "tool", name: "task", state: { status: "running" } },
    ] },
  ];
  assert.equal(waitingOnParts(messages), true);
  assert.equal(waitingOnParts([]), false);
  assert.equal(waitingOnParts(null), false);
});

// The port had only the docket; the reply's two set claims now arrive as trip kinds
// (seating `gateTrips`), and `blockingSenses` already reads kind/sense/juryOnly.
test("a set-claim trip kind blocks when taste is zero", () => {
  const result = decide({
    ask: ask([{ kind: "absence", sense: "taste", juryOnly: false }]),
    counts: counts(),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, true);
  assert.deepEqual(result.missing, ["taste"]);
  assert.match(result.reason, /absence/);
});

test("the same set-claim docket passes once taste is counted", () => {
  const result = decide({
    ask: ask([{ kind: "universal", sense: "taste", juryOnly: false }]),
    counts: counts({ taste: 1 }),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, false);
});
