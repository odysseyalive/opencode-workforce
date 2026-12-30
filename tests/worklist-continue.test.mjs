// The work-list continuation and its loop guards (8.12).

import test from "node:test";
import assert from "node:assert/strict";

import { MAX_CONTINUES, effectiveIssue, itemDone, liveItems, openRows,
         shouldContinue } from "../owf/plugin/worklist-continue.js";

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
  assert.equal(openRows(issue([{ ask: "yes", status: "tracked" }])).length, 0,
               "a carried message nobody split held the turn");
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

test("one row per message, planned first: the first row is named and a second is forbidden", () => {
  const result = shouldContinue({
    issue: issue([OPEN, { ask: "then the jury", status: "open" }]), reply: "",
  });
  assert.equal(result.phase, "plan");
  assert.equal(result.row, "wire the gate");
  assert.match(result.reason, /PLAN THIS ASK AND DO NOT WORK IT YET/);
  assert.match(result.reason, /wire the gate/);
  assert.doesNotMatch(result.reason, /planned is: wire the gate\. then the jury/);
});

test("the planned row is worked on the next message, and only that row", () => {
  const result = shouldContinue({
    issue: issue([OPEN, { ask: "then the jury", status: "open" }]), reply: "",
    planned: "wire the gate",
  });
  assert.equal(result.phase, "work");
  assert.match(result.reason, /The ask you planned is: wire the gate\./);
  assert.match(result.reason, /Do not start a second ask in this turn/);
});

test("a new first row is planned again rather than worked unplanned", () => {
  const result = shouldContinue({
    issue: issue([OPEN, { ask: "then the jury", status: "open" }]), reply: "",
    planned: "an older row",
  });
  assert.equal(result.phase, "plan");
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

// The measured defect (2026-12-12): the i1 rows were answered and done in the ledger while
// the older i1 checklist file still said open, because the mark landed through a later
// message's carried list. The Stop scan read the stale file and sent a continuation for work
// already finished.
test("a finished ledger item overrides the stale file row, so it cannot resurrect", () => {
  const file = { items: [{ ask: "close the handoffs", status: "open" }] };
  const record = { items: [{ ask: "close the handoffs", status: "done" }] };
  const live = liveItems(file, record);
  assert.equal(live[0].status, "done");
  assert.equal(openRows({ items: live }).length, 0);
  assert.equal(shouldContinue({ issue: { items: live }, reply: "" }).continue, false);
});

test("an open or absent ledger row leaves the file row open", () => {
  const file = { items: [{ ask: "wire the gate", status: "open" }] };
  assert.equal(liveItems(file, { items: [{ ask: "wire the gate", status: "open" }] })[0].status,
               "open");
  assert.equal(liveItems(file, { items: [] })[0].status, "open");
  assert.equal(liveItems(file, null)[0].status, "open");
});

test("an answered ledger row also closes its stale file copy", () => {
  const file = { items: [{ ask: "is it a bug", status: "open" }] };
  assert.equal(liveItems(file, { items: [{ ask: "is it a bug", status: "answered" }] })[0].status,
               "answered");
  assert.equal(itemDone({ status: "answered." }), true);
});

test("a finished file row is never reopened by an open ledger row", () => {
  const file = { items: [{ ask: "wire the gate", status: "done" }] };
  assert.equal(liveItems(file, { items: [{ ask: "wire the gate", status: "open" }] })[0].status,
               "done");
});

test("a row the user holds or has to answer is not worked, and an unknown word still is", () => {
  for (const status of ["held", "on hold", "not yet", "held: user", "held until I say go",
                        "on hold until go", "not yet.", "held (type \"go\" to start it)",
                        "waiting: user", "decision"]) {
    assert.equal(shouldContinue({ issue: issue([{ ask: "deploy", status }]), reply: "" }).continue,
                 false, status);
  }
  for (const status of ["open", "working", "later", "waiting", "waiting on ci", "not yet started",
                        "not yet tested", "not yet-tested", "held-out set", "holding"]) {
    assert.equal(openRows(issue([{ ask: "deploy", status }])).length, 1, status);
  }
  const both = shouldContinue({ issue: issue([{ ask: "deploy", status: "held" }, OPEN]), reply: "", done: 25 });
  assert.deepEqual(both.rows, ["wire the gate"], "the choice at the cap leaves it out too");
});

test("a row the ledger holds is held, whatever an older file says", () => {
  const rows = liveItems({ items: [{ ask: "deploy", status: "open" }] },
                         issue([{ ask: "deploy", status: "held" }]));
  assert.equal(openRows({ items: rows }).length, 0);
});
