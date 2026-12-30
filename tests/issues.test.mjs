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
  closeFinished,
  carriedDocket,
  currentIssue,
  emptyLedger,
  healEmpty,
  judgeIssue,
  markReturned, markStarted,
  openIssue,
  ownIssue,
  readLedger,
  recordSpawn,
  staleEmpty,
  staleNotice,
  summarise,
  toJSON,
  trackMessage,
  trim,
  turnIssue,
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

test("a peer message delivered twice opens no twin, and counts the repeat", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const first = openIssue(ledger, { ask: ASK, turn: 1, sha256: "p".repeat(64), chars: 5,
    at: "x", prompt: "[agent-msg from=dev] do it", peer: { from: "dev" } });
  const again = openIssue(ledger, { ask: ASK, turn: 2, sha256: "p".repeat(64), chars: 5,
    at: "x", prompt: "[agent-msg from=dev] do it", peer: { from: "dev" } });
  assert.equal(again.created, false);
  assert.equal(again.issue.id, first.issue.id);
  assert.equal(again.issue.repeats, 1);
});

test("a user repeating the same words opens a new issue, as the source does", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const one = openIssue(ledger, { ask: ASK, turn: 1, sha256: "q".repeat(64), chars: 5,
    at: "x", prompt: "do it" });
  const two = openIssue(ledger, { ask: ASK, turn: 2, sha256: "q".repeat(64), chars: 5,
    at: "x", prompt: "do it" });
  assert.equal(two.created, true);
  assert.notEqual(two.issue.id, one.issue.id);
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

test("an issue whose only row is the message's fallback stays open for the next turn", () => {
  // The defect measured on 2026-12-12: reading "no item open" closed a fallback-only issue
  // at its own Stop. A closed issue is refused by every later absorb, so the checklist the
  // session wrote could never land and the index said `items_open: 0` over real work.
  const ledger = emptyLedger("ses_1", "/p");
  const issue = openIssue(ledger, {
    ask: ASK, turn: 1, sha256: "a".repeat(64), chars: 40,
    at: "2026-12-12T00:00:00Z", prompt: "please do the thing this message is asking me for",
  }).issue;
  assert.equal(issue.items.length, 1);
  assert.equal(issue.items[0].fallback, true);

  absorb(ledger, issue.id, { turn: 1, opened: [], missing: [] });
  assert.equal(issue.state, "open", "the message itself is not finished work");
  assert.equal(judgeIssue(issue)[0], "tracked", "and it is never a kickback");

  // The next message's Stop leaves it alone: only the user or the session closes a request.
  const second = openIssue(ledger, {
    ask: ASK, turn: 2, sha256: "b".repeat(64), chars: 40,
    at: "2026-12-12T00:01:00Z", prompt: "and now a second ask of about the same length",
  }).issue;
  trackMessage(ledger, second.id, false, "2026-12-12T00:01:00Z");
  absorb(ledger, issue.id, { turn: 2, opened: [], missing: [] });
  assert.equal(issue.items[0].status, "open");
  assert.equal(issue.state, "open");
  issue.items[0].status = "answered";
  absorb(ledger, issue.id, { turn: 3, opened: [], missing: [] });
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

test("the cap trims closed issues only, oldest first, on a write and on a read", () => {
  const ledger = emptyLedger("ses_1", "/p");
  for (let index = 0; index < MAX_ISSUES + 10; index += 1) {
    opened(ledger, String(index).padStart(64, "0"), index + 1);
  }
  assert.equal(ledger.issues.length, MAX_ISSUES + 10, "an open issue was dropped");
  assert.equal(readLedger(toJSON(ledger), "ses_1", "/p").issues.length, MAX_ISSUES + 10,
               "an open issue was dropped on the read");
  for (const index of [0, 1, MAX_ISSUES + 9]) ledger.issues[index].state = "closed";
  trim(ledger);
  assert.deepEqual(ledger.issues.filter((issue) => issue.state === "closed").map((issue) => issue.id),
                   ["i" + (MAX_ISSUES + 10)], "the newest closed id stays, so it is not reused");
});

test("an agent handing back does not close a typed message, and does finish an order", () => {
  const issue = { state: "open", items: [{ ask: "go ahead", status: "open", fallback: true }],
                  agents: [{ agent_id: "a", state: "returned" }] };
  assert.equal(judgeIssue(issue)[0], "tracked");
  assert.equal(judgeIssue(Object.assign({ child: true }, issue))[0], "closed");
});

test("a turn's issue is the one its message opened, after every open issue was stamped", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const work = opened(ledger, "a".repeat(64), 1).issue;
  work.items = [{ ask: "a row", status: "open" }];
  const short = openIssue(ledger, { ask: ASK, turn: 2, sha256: "b", prompt: "go ahead",
                                    brief: true }).issue;
  for (const issue of [work, short]) absorb(ledger, issue.id, { turn: 2, opened: [], missing: [] });
  assert.equal(ownIssue(ledger, 2).id, short.id);
  assert.equal(turnIssue(ledger, 2).id, work.id, "what a short reply sets off is the open work");
  short.items = [{ ask: "its own row", status: "open" }];
  assert.equal(turnIssue(ledger, 2).id, short.id);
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
test("healEmpty closes an issue with nothing to finish, and only that", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const stale = opened(ledger, "a".repeat(64), 1).issue;
  stale.items = [];
  const tracked = opened(ledger, "b".repeat(64), 2).issue;
  tracked.items = [{ ask: "a message", status: "open", fallback: true }];
  const held = opened(ledger, "c".repeat(64), 3).issue;
  held.agents = [{ agent_id: "child", agent_type: "explore", state: "running" }];
  const healed = healEmpty(ledger, "2026-12-12T00:00:00Z");
  assert.equal(healed, 1);
  assert.equal(stale.state, "closed");
  assert.equal(stale.items[0].status, "superseded");
  assert.equal(tracked.state, "open");
  assert.equal(held.state, "open");
});

test("an injected notice with no session rows is healed; a real ask is not", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const notice = opened(ledger, "a".repeat(64), 1).issue;
  notice.prompt = "Base directory for this skill: /x";
  notice.items = [{ ask: "Base directory for this skill: /x", status: "open", fallback: true }];
  const real = opened(ledger, "b".repeat(64), 2).issue;
  real.prompt = "Base directory for this skill: /x";
  real.items = [{ ask: "Base directory for this skill: /x", status: "open", fallback: true },
                { ask: "write the real thing", status: "open" }];
  healEmpty(ledger, "2026-12-12T00:00:00Z");
  assert.equal(notice.state, "closed");
  assert.equal(real.state, "open");
});

test("judgeIssue holds over a running agent, kicks back over an open row, closes when done", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  issue.items = [{ ask: "a real row", status: "open" }];
  issue.agents = [{ agent_id: "child", agent_type: "explore", state: "running" }];
  assert.equal(judgeIssue(issue)[0], "hold");
  issue.agents = [];
  assert.equal(judgeIssue(issue)[0], "kickback");
  issue.items[0].status = "done";
  assert.equal(judgeIssue(issue)[0], "closed");
  closeFinished(issue, "2026-12-12T00:00:00Z");
  assert.equal(issue.state, "closed");
});

test("judgeIssue hands a cut agent back over open rows, and escalates only a stalled second cut", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  issue.items = [{ ask: "a real row", status: "open" }];
  issue.agents = [{ agent_id: "child", agent_type: "explore", state: "handoff" }];
  assert.equal(judgeIssue(issue)[0], "handoff");
  issue.agents[0].handoff_stalled = true;
  assert.equal(judgeIssue(issue)[0], "escalate");
  issue.agents[0].handoff_stalled = false;
  issue.items = [];
  assert.equal(judgeIssue(issue)[0], "handoff",
               "a cut agent with no recorded items is not a finished issue");
  closeFinished(issue, "2026-12-12T00:00:00Z");
  assert.equal(issue.agents[0].state, "returned",
               "closing the issue retires the handoff mark");
});

test("a fallback alone is tracked, never a kickback", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  issue.items = [{ ask: "the message", status: "open", fallback: true }];
  assert.equal(judgeIssue(issue)[0], "tracked");
});

test("trackMessage retires only a parent's earlier order, and keeps the new one when nothing was written", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const first = opened(ledger, "a".repeat(64), 1).issue;
  const second = opened(ledger, "b".repeat(64), 2).issue;
  first.items = [{ ask: "old message", status: "open", fallback: true }];
  trackMessage(ledger, second.id, false, "2026-12-12T00:00:00Z");
  assert.equal(first.items[0].status, "open", "a typed request was marked finished");
  for (const [origin, status] of [[{ peer: { from: "dev" } }, "open"], [{ child: true }, "superseded"]]) {
    first.items[0].status = "open";
    trackMessage({ issues: [Object.assign({}, first, origin), second] }, second.id, false, "");
    assert.equal(first.items[0].status, status, "a request of another session is closed by nobody but the session");
  }
  assert.equal(second.items[0].fallback, true);
  const written = opened(ledger, "c".repeat(64), 3).issue;
  trackMessage(ledger, written.id, true, "2026-12-12T00:00:01Z");
  assert.equal((written.items || []).length, 0);
});

test("a spawn is an agent entry on its issue naming the agent and the child", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  const row = recordSpawn(ledger, issue.id, {
    turn: 1, agent: "explore", job: "j", chars: 3, child: "ses_child",
    callID: "call_1", status: "completed", at: "2026-12-12T00:00:00Z",
  });
  assert.equal(row.state, "returned");
  assert.equal(row.agent_id, "ses_child");
  assert.equal(row.call_id, "call_1");
  assert.equal(issue.agents.length, 1);
});

test("a spawn still running holds the issue open", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  recordSpawn(ledger, issue.id, {
    turn: 1, agent: "explore", job: "j", chars: 3, child: "ses_child",
    callID: "call_1", status: "running", at: "2026-12-12T00:00:00Z",
  });
  absorb(ledger, issue.id, { turn: 1, opened: ["taste"], missing: [] });
  assert.equal(issue.state, "open");
  assert.equal(judgeIssue(issue)[0], "hold");
});

test("a retried spawn of the same job updates the entry instead of opening a twin", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  recordSpawn(ledger, issue.id, { turn: 1, agent: "explore", job: "j", chars: 3,
    callID: "c1", status: "running", at: "x" });
  recordSpawn(ledger, issue.id, { turn: 1, agent: "explore", job: "j", chars: 3,
    child: "two", callID: "c2", status: "completed", at: "y" });
  assert.equal(issue.agents.length, 1);
  assert.equal(issue.agents[0].agent_id, "two");
  assert.equal(issue.agents[0].state, "returned");
});

test("two children with the same job are two agents, whichever is back first", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  for (const [child, callID] of [["one", "c1"], ["two", "c2"]]) {
    recordSpawn(ledger, issue.id, { turn: 1, agent: "explore", job: "j", chars: 3,
      child, callID, status: "running", at: "x" });
  }
  markReturned(ledger, "two", "completed", "y");
  assert.deepEqual(issue.agents.map((agent) => [agent.agent_id, agent.state]),
                   [["one", "running"], ["two", "returned"]]);
});

test("the spawn cap keeps running entries and drops the oldest returned ones", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const issue = opened(ledger, "a".repeat(64), 1).issue;
  for (let index = 1; index <= MAX_SPAWNS; index += 1) {
    recordSpawn(ledger, issue.id, { turn: 1, agent: "explore", job: "j" + index,
      chars: 1, child: "c" + index, callID: "k" + index,
      status: "completed", at: "x" });
  }
  recordSpawn(ledger, issue.id, { turn: 1, agent: "explore", job: "live", chars: 1,
    child: "live", callID: "kl", status: "running", at: "x" });
  assert.equal(issue.agents.length, MAX_SPAWNS);
  assert.equal(issue.agents.some((agent) => agent.agent_id === "live"), true);
  assert.equal(issue.agents.some((agent) => agent.agent_id === "c1"), false);
});

test("a spawn on an unknown issue is a no-op, not a throw", () => {
  const ledger = emptyLedger("ses_1", "/p");
  assert.equal(recordSpawn(ledger, "i9", { turn: 1, agent: "explore" }), null);
});

test("currentIssue prefers the newest open issue that still has an open row", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const one = opened(ledger, "a".repeat(64), 1).issue;
  one.items = [{ ask: "still open", status: "open" }];
  const two = opened(ledger, "b".repeat(64), 2).issue;
  two.items = [{ ask: "finished", status: "done" }];
  assert.equal(currentIssue(ledger).id, one.id);
  one.items[0].status = "done";
  assert.equal(currentIssue(ledger).id, two.id);
});

test("staleEmpty and staleNotice name the two shapes healEmpty closes", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const empty = opened(ledger, "a".repeat(64), 1).issue;
  empty.items = [];
  empty.agents = [];
  assert.equal(staleEmpty(empty), true);
  const notice = opened(ledger, "b".repeat(64), 2).issue;
  notice.prompt = "Caveat: injected";
  notice.items = [{ ask: "Caveat: injected", status: "open", fallback: true }];
  assert.equal(staleNotice(notice), true);
  assert.equal(staleNotice(empty), false);
});

test("carriedDocket takes the senses of open issues that still have an open row", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const one = opened(ledger, "a".repeat(64), 1).issue;
  one.senses = ["taste"];
  one.items = [{ ask: "open", status: "open" }];
  const two = opened(ledger, "b".repeat(64), 2).issue;
  two.senses = ["touch"];
  two.items = [{ ask: "done", status: "done" }];
  assert.deepEqual(carriedDocket(ledger), ["taste"]);
});

test("two replies to one sender do not fold when their re: pointers differ", () => {
  const led = emptyLedger();
  const a = openIssue(led, { ask: "work", turn: 1, sha256: "x", chars: 1, at: "t1",
                             prompt: "[agent-msg from=bob re=aaaaaaaa/i1] one", peer: { from: "bob", re: "aaaaaaaa/i1" } });
  const b = openIssue(led, { ask: "work", turn: 2, sha256: "x", chars: 1, at: "t2",
                             prompt: "[agent-msg from=bob re=bbbbbbbb/i2] two", peer: { from: "bob", re: "bbbbbbbb/i2" } });
  assert.notEqual(a.issue.id, b.issue.id, "different pointers are different work");
});

test("the child's own start stamps its spawn row", () => {
  const led = emptyLedger();
  const opened = openIssue(led, { ask: "delegate", turn: 1, sha256: "x", chars: 1, at: "t1",
                                  prompt: "delegate this work to engineering" });
  recordSpawn(led, opened.issue.id, { agent: "engineering", callID: "c1",
                                      child: "ses_child", job: "j1", state: "running" });
  const stamped = markStarted(led, "ses_child", "2026-12-13T12:00:00Z");
  assert.equal(stamped, true);
  assert.equal(opened.issue.agents[0].started_at, "2026-12-13T12:00:00Z");
  assert.equal(markStarted(led, "ses_other", "2026-12-13T12:00:01Z"), false);
});

test("held work keeps its issue open, and is neither owed, current nor on the docket", () => {
  const ledger = emptyLedger("ses_1", "/p");
  const one = opened(ledger, "a".repeat(64), 1).issue;
  one.items = [{ ask: "add it", status: "open" }];
  one.senses = ["taste"];
  const two = opened(ledger, "b".repeat(64), 2).issue;
  two.items = [{ ask: "add that", status: "done" }, { ask: "deploy", status: "held" }];
  two.senses = ["touch"];
  assert.equal(currentIssue(ledger).id, one.id);
  assert.deepEqual(carriedDocket(ledger), ["taste"]);
  assert.equal(summarise(ledger).items, 1);
  absorb(ledger, two.id, { turn: 2, opened: [], missing: [], at: null });
  assert.equal(two.state, "open");
  assert.deepEqual(judgeIssue(two), ["held", "1 of 2 wait for the user's go"]);
  two.agents = [{ agent_id: "child", agent_type: "explore", state: "handoff" }];
  assert.equal(judgeIssue(two)[0], "held", "a cut agent is not sent back for it");
  two.items[0].status = "open";
  assert.match(judgeIssue(two)[1], /1 of 2 items still open: add that$/);
});
