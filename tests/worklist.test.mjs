// The work list is the visible half of the checklist (5.10). These cases are the display's
// rules: a row says what the turn is working on, carried work stays visible, a finished
// issue is shown once, and an unreadable ledger renders nothing at all.

import test from "node:test";
import assert from "node:assert/strict";

import { MAX_ROWS, render } from "../owf/plugin/worklist.js";
import { SHOW_LIST } from "../owf/plugin/asks.js";

function ledger(issues) {
  return { version: 1, sessionID: "ses_1", issues: issues };
}

function issue(id, state, items, extra) {
  return Object.assign({ id: id, state: state, ask: "", items: items || [] }, extra || {});
}

function item(ask, status, source) {
  return { ask: ask, status: status || "open", source: source || "session" };
}

test("a message the session never itemized still shows as a tracked row", () => {
  const text = render(ledger([issue("i3", "open", [
    { ask: "so they could give an independent review", status: "open", fallback: true },
  ], { title: "Independent review" })]));
  assert.match(text, /i3 {2}Independent review/);
  assert.match(text, /tracked {2}so they could give an independent review/);
});

test("a finished fallback row drops out of the list", () => {
  const text = render(ledger([issue("i3", "open", [
    { ask: "a tracked ask", status: "done", fallback: true },
  ], { title: "Independent review" })]));
  assert.doesNotMatch(text, /a tracked ask/);
});

test("nothing owed renders as nothing at all", () => {
  assert.equal(render(ledger([])), "");
  assert.equal(render(ledger([issue("i1", "open", [])])), "");
  assert.equal(render(ledger([issue("i1", "done", [])]), { turn: 4 }), "");
});

test("the current issue opens the list with its title and rows", () => {
  const text = render(ledger([issue("i2", "open", [
    item("Read the report code", "done"),
    item("Put the summary first", "open"),
  ], { title: "summary-first report" })]), { turn: 3, current: "i2" });
  assert.ok(text.startsWith(SHOW_LIST + "WORK LIST  i2  summary-first report  working"));
  assert.match(text, /\n {2}open {2}Put the summary first/);
  // A finished row is dropped: the list is what is left.
  assert.doesNotMatch(text, /Read the report code/);
});

test("carried work says which issue it came from", () => {
  const text = render(ledger([
    issue("i1", "open", [item("Test four addresses", "open")], { title: "four recipients" }),
  ]), { turn: 2 });
  assert.match(text, /STILL OPEN FROM EARLIER MESSAGES\n {2}i1 {2}four recipients/);
  assert.match(text, /\n {4}open {2}Test four addresses/);
});

test("a spawn row says running or returned, and an error says it did not hand back", () => {
  const running = render(ledger([issue("i3", "open", [
    { ask: "spawn explore ses_abc", channel: "spawn", state: "open" },
  ], { title: "read the tree" })]), { turn: 1, current: "i3" });
  assert.match(running, /running {2}spawn explore ses_abc/);
  const returned = render(ledger([issue("i3", "open", [
    { ask: "spawn explore ses_abc completed", channel: "spawn", state: "done",
      outcome: "completed" },
  ], { title: "read the tree" })]), { turn: 1, current: "i3" });
  assert.match(returned, /returned {2}spawn explore ses_abc completed/);
  const failed = render(ledger([issue("i3", "open", [
    { ask: "spawn explore ses_abc did not hand back", channel: "spawn", state: "open",
      outcome: "error" },
  ], { title: "read the tree" })]), { turn: 1, current: "i3" });
  assert.match(failed, /did not hand back {2}spawn explore/);
});

test("no row is capped: every open row shows", () => {
  const issues = [];
  for (let index = 1; index <= MAX_ROWS + 2; index += 1) {
    issues.push(issue("i" + index, "open", [item("open ask " + index)], { title: "t" + index }));
  }
  const text = render(ledger(issues), { turn: 1 });
  assert.equal((text.match(/^ {4}open/gm) || []).length, MAX_ROWS + 2);
  assert.doesNotMatch(text, /not shown/);
  assert.match(text, /open ask 1\b/);
});

test("an answered issue is shown for one turn and then dropped", () => {
  const issues = [issue("i1", "done", [item("did it", "done")],
                        { title: "the ask", closedTurn: 4 })];
  const shown = render(ledger(issues), { turn: 5 });
  assert.match(shown, /ANSWERED\n {2}i1 {2}the ask {2}answered/);
  assert.equal(render(ledger(issues), { turn: 6 }), "");
});

test("the plugin's channel debt is shown only when the session wrote no rows", () => {
  const withRows = render(ledger([issue("i1", "open", [
    { ask: "open taste", channel: "taste", state: "open" },
    item("Count the files", "open"),
  ], { title: "count" })]), { turn: 2 });
  assert.match(withRows, /Count the files/);
  assert.doesNotMatch(withRows, /open taste/);
  const without = render(ledger([issue("i1", "open", [
    { ask: "open taste", channel: "taste", state: "open" },
  ], { title: "count" })]), { turn: 2 });
  assert.match(without, /open {2}open taste/);
});

test("a malformed ledger renders as nothing, never a throw", () => {
  assert.equal(render(null), "");
  assert.equal(render(undefined), "");
  assert.equal(render({}), "");
  assert.equal(render({ issues: "nope" }), "");
});

test("an issue that names another session's ask shows the link", () => {
  const text = render(ledger([issue("i2", "open", [item("do it")], {
    title: "the same ask", see: { session: "ses_b", issue: "i4" },
  })]), { turn: 2, current: "i2" });
  assert.match(text, /WORK LIST  i2  the same ask  working  see ses_b i4/);
});

test("the current issue's verdict is on its header", () => {
  const text = render(ledger([issue("i2", "open", [item("do it", "open")], { title: "the work" })]),
    { current: "i2", verdicts: { i2: "kickback" } });
  assert.match(text, /WORK LIST {2}i2 {2}the work {2}working {2}kickback/);
  assert.match(text, /\n {2}open {2}do it/);
});

test("every open row shows, even when two issues carry the same words", () => {
  // User direction 2026-12-13: the list is the confirmation that the whole workload was read.
  const led = ledger([
    { id: "i1", state: "open", prompt: "first", items: [{ ask: "fix the parser", status: "open" }] },
    { id: "i2", state: "open", prompt: "second",
      items: [{ ask: "fix the parser", status: "open" }, { ask: "write the test", status: "open" }] },
  ]);
  const text = render(led, { turn: 3 });
  assert.equal((text.match(/fix the parser/g) || []).length, 2,
               "a row is an item even when another issue states it the same way");
  assert.match(text, /write the test/);
});

test("the entry tells the model to print every row, one per line", () => {
  // The product's default, not a preference (user direction, 2026-12-13). The sentence is the
  // entry's header (`SHOW_LIST`), prepended by `showList`, not by `render`.
  assert.match(SHOW_LIST, /Print every row below, one row per line/);
  assert.match(SHOW_LIST, /do not summarise, group, or fold/);
});
