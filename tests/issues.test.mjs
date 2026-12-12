// The issue record's rules, without a host. The defect it exists to prevent is an issue
// that is forgotten when the next message arrives, so most of these cases are about what
// survives: a repeated ask does not open a twin, an item closes only when a later turn
// opens its channel, and an open issue is never the one the cap drops first.

import test from "node:test";
import assert from "node:assert/strict";

import {
  MAX_ISSUES,
  MAX_SPAWNS,
  absorb,
  emptyLedger,
  openIssue,
  readLedger,
  recordSpawn,
  summarise,
  sweep,
  toJSON,
  trim,
} from "../owf/plugin/issues.js";

const ASK = { kinds: [{ kind: "existence" }], senses: ["taste"] };

function opened(ledger, sha, turn) {
  return openIssue(ledger, { ask: ASK, turn: turn, sha256: sha, chars: 12,
                             at: "2026-12-11T00:00:00Z" });
}

test("an issue keeps the ask it shows, with the digest and length beside it", () => {
  const ledger = emptyLedger("ses_1", "/p", "2026-12-11T00:00:00Z");
  const { issue, created } = openIssue(ledger, {
    ask: ASK, turn: 1, sha256: "a".repeat(64), chars: 12,
    at: "2026-12-11T00:00:00Z", prompt: "a prompt text",
  });
  assert.equal(created, true);
  assert.equal(issue.id, "i1");
  assert.equal(issue.state, "open");
  assert.equal(issue.sha256, "a".repeat(64));
  assert.equal(issue.chars, 12);
  assert.deepEqual(issue.kinds, ["existence"]);
  assert.deepEqual(issue.senses, ["taste"]);
  // The ask is kept because the work list is what the user reads; the turn journal in
  // owf/plugin/ledger.js keeps only the digest and length. The old "never its words" claim
  // was about the journal and had been generalised to this record in prose, where it was
  // false (doctrine audit F8, 2026-12-12).
  assert.equal(issue.ask, "a prompt text");
  assert.equal(issue.items[0].ask, "a prompt text");
  assert.equal(issue.items[0].fallback, true);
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
    ask: "open taste", channel: "taste", status: "open",
  }]);
});

test("a later turn that opens the channel closes the item and the issue", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  absorb(ledger, issue.id, { turn: 1, opened: [], missing: ["taste"] });
  absorb(ledger, issue.id, { turn: 2, opened: ["taste"], missing: [],
                             at: "2026-12-11T00:00:02Z" });
  assert.equal(issue.items[0].status, "done");
  assert.equal(issue.state, "closed");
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
  assert.equal(issue.state, "closed");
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

// 5.9: a spawn is a work-list row on the issue that asked for it, linked to the child the
// host named (P16), and a completed hand-back closes the row.
test("a spawn is a row on its issue naming the agent and the child", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  const row = recordSpawn(ledger, issue.id, {
    turn: 1, agent: "general", job: "b".repeat(64), chars: 18,
    child: "ses_child", callID: "call_1", status: "completed",
    at: "2026-12-11T00:00:01Z",
  });
  assert.equal(row.channel, "spawn");
  assert.equal(row.state, "done");
  assert.equal(row.child, "ses_child");
  assert.equal(row.ask, "spawn general ses_child completed");
  assert.equal(JSON.stringify(ledger).includes("Read README"), false);
});

test("a spawn still open at the turn end keeps its issue open", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  recordSpawn(ledger, issue.id, {
    turn: 1, agent: "general", job: "c".repeat(64), chars: 5,
    child: "ses_child", callID: "call_2", status: "error",
    at: "2026-12-11T00:00:01Z",
  });
  absorb(ledger, issue.id, { turn: 1, opened: ["hearing"], missing: [] });
  assert.equal(issue.state, "open");
  assert.equal(issue.items.filter((item) => item.state === "open").length, 1);
  assert.match(issue.items[0].ask, /did not hand back/);
});

test("a retried spawn of the same job updates the row instead of opening a twin", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  recordSpawn(ledger, issue.id, {
    turn: 1, agent: "general", job: "d".repeat(64), chars: 4,
    callID: "call_3", status: "error", at: "2026-12-11T00:00:01Z",
  });
  recordSpawn(ledger, issue.id, {
    turn: 2, agent: "general", job: "d".repeat(64), chars: 4,
    child: "ses_child", callID: "call_4", status: "completed",
    at: "2026-12-11T00:00:02Z",
  });
  const rows = issue.items.filter((item) => item.channel === "spawn");
  assert.equal(rows.length, 1);
  assert.equal(rows[0].state, "done");
  assert.equal(rows[0].child, "ses_child");
});

test("the spawn cap keeps open rows and drops the oldest done ones", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  for (let index = 0; index < MAX_SPAWNS; index += 1) {
    recordSpawn(ledger, issue.id, {
      turn: 1, agent: "general", job: String(index).padStart(3, "0"), chars: 1,
      callID: "call_d" + index, status: "completed", at: "2026-12-11T00:00:00Z",
    });
  }
  recordSpawn(ledger, issue.id, {
    turn: 1, agent: "general", job: "open", chars: 1,
    callID: "call_open", status: "error", at: "2026-12-11T00:00:00Z",
  });
  const rows = issue.items.filter((item) => item.channel === "spawn");
  assert.equal(rows.length, MAX_SPAWNS);
  assert.equal(rows.some((item) => item.state === "open"), true);
  assert.equal(rows.some((item) => item.job === "000"), false);
});

test("a spawn on an unknown issue is a no-op, not a throw", () => {
  const ledger = emptyLedger("ses_1", "/p");
  assert.equal(recordSpawn(ledger, "i9", { turn: 1, agent: "general",
                                           status: "completed" }), null);
});

// The sweep exists because a plugin reload drops the in-memory turn state, which leaves an
// issue open with an empty checklist forever. An issue that owes nothing is done.
test("the sweep closes open issues that owe nothing and keeps the rest", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const stale = opened(ledger, "a".repeat(64), 1).issue;
  const owing = opened(ledger, "b".repeat(64), 2).issue;
  absorb(ledger, owing.id, { turn: 2, opened: [], missing: ["taste"] });
  const closed = sweep(ledger, { turn: 3, at: "2026-12-11T00:00:03Z" });
  assert.deepEqual(closed, [stale.id]);
  assert.equal(stale.state, "closed");
  assert.equal(stale.closedTurn, 3);
  assert.equal(owing.state, "open");
});

test("the sweep leaves a done issue alone", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  absorb(ledger, issue.id, { turn: 1, opened: [], missing: [] });
  assert.deepEqual(sweep(ledger, { turn: 2 }), []);
  assert.equal(issue.state, "closed");
  assert.equal(issue.closedTurn, 1);
});
