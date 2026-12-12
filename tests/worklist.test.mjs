// The work list is the visible half of the issue record (5.10). The defect it prevents is an
// open issue the user cannot see: the record existed and nothing said it. These cases are the
// rendering rules, not the host.

import test from "node:test";
import assert from "node:assert/strict";

import { MAX_ROWS, render } from "../owf/plugin/worklist.js";

function ledger(issues) {
  return { version: 1, sessionID: "ses_1", issues: issues };
}

function issue(id, state, items, kinds) {
  return { id: id, state: state, kinds: kinds || ["work"], items: items || [] };
}

function item(ask, state) {
  return { ask: ask, channel: "taste", state: state || "open" };
}

test("nothing owed renders as nothing at all", () => {
  assert.equal(render(ledger([])), "");
  assert.equal(render(ledger([issue("i1", "open", [])])), "");
  assert.equal(render(ledger([issue("i1", "open", [item("open taste", "done")])])), "");
  assert.equal(render(ledger([issue("i1", "done", [item("open taste")])])), "");
});

test("one row per open issue, with its kinds and what it owes", () => {
  const text = render(ledger([issue("i2", "open", [item("open taste")], ["existence"])]));
  assert.match(text, /^WORK LIST/);
  assert.match(text, /i2 {2}existence {2}owes open taste/);
  assert.match(text, /verbatim, as the first text of your reply/);
});

test("a spawn row is shown by its own label", () => {
  const text = render(ledger([issue("i3", "open", [
    { ask: "spawn explore ses_abc did not hand back", channel: "spawn", state: "open" },
  ])]));
  assert.match(text, /owes spawn explore ses_abc did not hand back/);
});

test("the list is capped, newest kept, and says what it hid", () => {
  const issues = [];
  for (let index = 1; index <= MAX_ROWS + 2; index += 1) {
    issues.push(issue("i" + index, "open", [item("open taste")]));
  }
  const text = render(ledger(issues));
  assert.equal((text.match(/^ {2}i\d+/gm) || []).length, MAX_ROWS);
  assert.match(text, /2 older issue\(s\) not shown/);
  assert.match(text, /i8 /);
  assert.doesNotMatch(text, /i1 /);
});

test("a malformed ledger renders as nothing, never a throw", () => {
  assert.equal(render(null), "");
  assert.equal(render(undefined), "");
  assert.equal(render({}), "");
  assert.equal(render({ issues: "nope" }), "");
});
