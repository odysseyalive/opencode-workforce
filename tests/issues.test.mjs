// The issue record's rules, without a host. The defect it exists to prevent is an issue
// that is forgotten when the next message arrives, so most of these cases are about what
// survives: a repeated ask does not open a twin, an item closes only when a later turn
// opens its channel, and an open issue is never the one the cap drops first.

import test from "node:test";
import assert from "node:assert/strict";

import {
  MAX_ISSUES,
  absorb,
  emptyLedger,
  openIssue,
  readLedger,
  summarise,
  toJSON,
  trim,
} from "../owf/plugin/issues.js";

const ASK = { kinds: [{ kind: "existence" }], senses: ["taste"] };

function opened(ledger, sha, turn) {
  return openIssue(ledger, { ask: ASK, turn: turn, sha256: sha, chars: 12,
                             at: "2026-12-11T00:00:00Z" });
}

test("a prompt opens one issue and records a hash, never its words", () => {
  const ledger = emptyLedger("ses_1", "/p", "2026-12-11T00:00:00Z");
  const { issue, created } = opened(ledger, "a".repeat(64), 1);
  assert.equal(created, true);
  assert.equal(issue.id, "i1");
  assert.equal(issue.state, "open");
  assert.equal(issue.sha256, "a".repeat(64));
  assert.equal(issue.chars, 12);
  assert.deepEqual(issue.kinds, ["existence"]);
  assert.deepEqual(issue.senses, ["taste"]);
  assert.equal(JSON.stringify(ledger).includes("prompt text"), false);
});

test("the same ask while open updates the turn instead of opening a twin", () => {
  const ledger = emptyLedger("ses_1", "/p");
  opened(ledger, "a".repeat(64), 1);
  const { issue, created } = opened(ledger, "a".repeat(64), 2);
  assert.equal(created, false);
  assert.equal(ledger.issues.length, 1);
  assert.equal(issue.lastTurn, 2);
});

test("a different ask opens a second issue, numbered in order", () => {
  const ledger = emptyLedger("ses_1", "/p");
  opened(ledger, "a".repeat(64), 1);
  const second = opened(ledger, "b".repeat(64), 2).issue;
  assert.equal(second.id, "i2");
  assert.equal(ledger.issues.length, 2);
});

test("a missing channel becomes an item that reads plainly", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  absorb(ledger, issue.id, { turn: 1, opened: ["sight"], missing: ["taste"],
                             at: "2026-12-11T00:00:01Z" });
  assert.equal(issue.state, "open");
  assert.deepEqual(issue.items, [{
    ask: "open taste", channel: "taste", state: "open",
    addedTurn: 1, doneAt: null,
  }]);
});

test("a later turn that opens the channel closes the item and the issue", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  absorb(ledger, issue.id, { turn: 1, opened: [], missing: ["taste"] });
  absorb(ledger, issue.id, { turn: 2, opened: ["taste"], missing: [],
                             at: "2026-12-11T00:00:02Z" });
  assert.equal(issue.items[0].state, "done");
  assert.equal(issue.state, "done");
  assert.equal(issue.closedTurn, 2);
});

test("an item is not added twice while it is still open", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  absorb(ledger, issue.id, { turn: 1, opened: [], missing: ["taste"] });
  absorb(ledger, issue.id, { turn: 1, opened: [], missing: ["taste"] });
  assert.equal(issue.items.length, 1);
});

test("a clean turn closes its issue with no items at all", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  absorb(ledger, issue.id, { turn: 1, opened: ["taste"], missing: [] });
  assert.equal(issue.items.length, 0);
  assert.equal(issue.state, "done");
});

test("a malformed file reads as an empty ledger, not a crash", () => {
  const ledger = readLedger("{not json", "ses_1", "/p", "2026-12-11T00:00:00Z");
  assert.deepEqual(ledger.issues, []);
  assert.equal(ledger.sessionID, "ses_1");
});

test("a ledger read back keeps its issues and drops nameless rows", () => {
  const text = toJSON({
    version: 1, sessionID: "ses_1", project: "/p", updated: null,
    issues: [{ id: "i1", state: "open", items: [] }, { state: "open" }],
  });
  const ledger = readLedger(text, "ses_1", "/p");
  assert.equal(ledger.issues.length, 1);
});

test("the cap keeps open issues ahead of closed ones", () => {
  const ledger = emptyLedger("ses_1", "/p");
  for (let index = 0; index < MAX_ISSUES; index += 1) {
    const issue = opened(ledger, String(index).padStart(64, "0"), index + 1).issue;
    if (index < MAX_ISSUES - 2) issue.state = "done";
  }
  const open = opened(ledger, "f".repeat(64), 999).issue;
  trim(ledger);
  assert.equal(ledger.issues.length, MAX_ISSUES);
  assert.ok(ledger.issues.some((issue) => issue.id === open.id),
            "the cap dropped the newest open issue");
});

test("the summary counts open issues and the items they owe", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  absorb(ledger, issue.id, { turn: 1, opened: [], missing: ["taste", "touch"] });
  opened(ledger, "b".repeat(64), 2);
  const summary = summarise(ledger);
  assert.equal(summary.issues, 2);
  assert.equal(summary.open, 2);
  assert.equal(summary.items, 2);
});

test("absorb on an unknown issue is a no-op, not a throw", () => {
  const ledger = emptyLedger("ses_1", "/p");
  assert.equal(absorb(ledger, "i9", { turn: 1, opened: [], missing: [] }), null);
});
