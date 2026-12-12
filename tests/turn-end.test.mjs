// The order at a turn end, which is the rule that keeps one turn from receiving two
// continuations (I8). Every stage records itself; the sequence must stop at the first one that
// fired, and a stage that throws must silence only itself.

import test from "node:test";
import assert from "node:assert/strict";

import { turnEnd, STAGES } from "../owf/plugin/turn-end.js";

function harness(answers) {
  const ran = [];
  const steps = {};
  for (const name of STAGES) {
    steps[name] = async () => {
      ran.push(name);
      return Boolean(answers && answers[name]);
    };
  }
  return { ran, steps };
}

test("the order is the promise, the gate, the jury, then the work list", () => {
  assert.deepEqual(STAGES, ["gate", "jury", "worklist"]);
});

test("an ordinary turn runs all three stages, in order", async () => {
  const box = harness({});
  assert.equal(await turnEnd(box.steps), "");
  assert.deepEqual(box.ran, ["gate", "jury", "worklist"]);
});

test("a gate block preempts the jury and the work list", async () => {
  const box = harness({ gate: true });
  assert.equal(await turnEnd(box.steps), "gate");
  assert.deepEqual(box.ran, ["gate"]);
});

test("a seated no preempts the work list", async () => {
  const box = harness({ jury: true });
  assert.equal(await turnEnd(box.steps), "jury");
  assert.deepEqual(box.ran, ["gate", "jury"]);
});

test("a seated yes lets the work list run", async () => {
  const box = harness({ jury: false });
  assert.equal(await turnEnd(box.steps), "");
  assert.deepEqual(box.ran, ["gate", "jury", "worklist"]);
});

test("no turn sends two continuations, whoever fired", async () => {
  const cases = [
    { gate: true, jury: false, expect: ["gate"] },
    { gate: false, jury: true, expect: ["gate", "jury"] },
    { gate: true, jury: true, expect: ["gate"] },
  ];
  for (const want of cases) {
    const box = harness({ gate: want.gate, jury: want.jury });
    await turnEnd(box.steps);
    assert.deepEqual(box.ran, want.expect, "ran: " + box.ran.join(","));
  }
});

test("a stage that throws is reported and does not silence the next one", async () => {
  const reported = [];
  const box = harness({});
  box.steps.gate = async () => {
    box.ran.push("gate");
    throw new Error("no context");
  };
  assert.equal(await turnEnd(box.steps, (name, error) => reported.push([name, error.message])),
               "");
  assert.deepEqual(box.ran, ["gate", "jury", "worklist"]);
  assert.deepEqual(reported, [["gate", "no context"]]);
});

test("a stage the caller does not provide is skipped", async () => {
  const box = harness({});
  delete box.steps.worklist;
  assert.equal(await turnEnd(box.steps), "");
  assert.deepEqual(box.ran, ["gate", "jury"]);
});
