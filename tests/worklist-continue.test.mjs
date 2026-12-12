// The work-list continuation and its loop guards (8.12).

import test from "node:test";
import assert from "node:assert/strict";

import { MAX_CONTINUES, effectiveIssue, openRows, shouldContinue } from "../owf/plugin/worklist-continue.js";

function issue(items) {
  return { id: "i1", items: items };
}

const OPEN = { ask: "wire the gate", status: "open" };

test("an open row the session wrote triggers one message naming it", () => {
  const result = shouldContinue({ issue: issue([OPEN]), reply: "Done for now." });
  assert.equal(result.continue, true);
  assert.match(result.reason, /wire the gate/);
});

test("a finished, fallback or channel row owes nothing", () => {
  assert.equal(openRows(issue([{ ask: "x", status: "done" }])).length, 0);
  assert.equal(openRows(issue([{ ask: "x", status: "open", fallback: true }])).length, 0);
  assert.equal(openRows(issue([{ ask: "open taste", status: "open", channel: "taste" }])).length, 0);
  assert.equal(shouldContinue({ issue: issue([{ ask: "x", status: "done" }]), reply: "" }).continue, false);
});

test("a standing row never continues, because it cannot close", () => {
  const result = shouldContinue({ issue: issue([{ ask: "watch for bugs", status: "standing" }]),
                                  reply: "" });
  assert.equal(result.continue, false);
});

test("a reply that asks the user is a handoff, not a stop", () => {
  const result = shouldContinue({ issue: issue([OPEN]), reply: "Should I wire the gate now?" });
  assert.equal(result.continue, false);
});

test("a running child does not stop it: the next row is taken, the dependency named", () => {
  const result = shouldContinue({ issue: issue([OPEN]), reply: "", running: 1 });
  assert.equal(result.continue, true);
  assert.match(result.reason, /child is still running/);
});

test("the cap presents a choice instead of stopping", () => {
  const result = shouldContinue({ issue: issue([OPEN]), reply: "", done: MAX_CONTINUES });
  assert.equal(result.continue, true);
  assert.equal(result.choice, true);
  assert.match(result.reason, /present the user with the choice/);
  assert.equal(shouldContinue({ issue: issue([OPEN]), reply: "", done: 2, cap: 2 }).choice,
               true);
});

test("the switch turns it off without touching the rows", () => {
  assert.equal(shouldContinue({ issue: issue([OPEN]), reply: "", enabled: false }).continue,
               false);
});

test("the written checklist wins over a ledger row that holds only the fallback", () => {
  const ledgerRow = { items: [{ ask: "the prompt", status: "open", fallback: true }] };
  const file = { items: [{ ask: "real row", status: "open" }] };
  const issue = effectiveIssue(ledgerRow, file);
  assert.equal(openRows(issue).length, 1);
  assert.equal(openRows(issue)[0].ask, "real row");
  assert.equal(effectiveIssue(ledgerRow, { items: [] }), ledgerRow);
});
