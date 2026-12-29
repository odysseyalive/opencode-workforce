// The rows a session reads: a peer's words without the transport's, and an agent's own rows. The
// defects, both seen by running the plugin on 2026-12-24: every peer message was listed with its
// header and reply command, and an agent sent for one row marked every row as its work.

import test from "node:test";
import assert from "node:assert/strict";

import { ASKS_RULES, orderRows, peerWords, render } from "../owf/plugin/asks.js";
import { recordSpawn } from "../owf/plugin/issues.js";

const HEAD = "[agent-msg from=cw-dev 18:16Z re=165cd29c/i1] ";
const REPLY = "run the shell command: agent-say --from oc-dev cw-dev \"<your reply>\"";

test("a peer's words lose the header and the reply command, however that is worded", () => {
  for (const lead of ["If you answer, ", "To answer, ", "Reply by this: "]) {
    assert.equal(peerWords(HEAD + "Rename the helper. " + lead + REPLY),
                 "From cw-dev: Rename the helper.");
  }
  assert.equal(peerWords(HEAD + "Rename it. Then: /opt/bin/agent-say cw-dev \"<text>\""),
               "From cw-dev: Rename it.");
});

test("a long message is shown as the pointer it is", () => {
  assert.equal(peerWords(HEAD + "Long message, read it by running: agent-say show 20261224-46. " +
                         "If you answer, " + REPLY),
               "Message from cw-dev, not read yet (agent-say show 20261224-46)");
});

test("the user's own message is left alone", () => {
  assert.equal(peerWords("run agent-say show 12-3 please"), "run agent-say show 12-3 please");
});

function ledger() {
  const row = (ask, status) => ({ ask, status });
  return { issues: [{ id: "i1", state: "open", title: "t", items: [
    row("one", "done"), row("two", "open"), row("three", "open"), row("four", "open")] }] };
}

test("an order's numbers count the rows as shown, and only those read as its work", () => {
  const book = ledger();
  const named = orderRows("Do it.\nIssue: i1 items 1, 3\nThanks", book);
  recordSpawn(book, "i1", { agent: "general", child: "ses_k", callID: "c", status: "running",
                            items: named.items, turn: 1 });
  const shown = render(book, { current: "i1", turn: 1 }).split("\n").slice(-4);
  assert.deepEqual(shown.map((line) => line.trim().split(/\s{2,}/)), [
    ["working (general)", "two"], ["open", "three"], ["working (general)", "four"],
    ["running", "general ses_k"]]);
});

test("an order whose numbers match no row marks none; one that names none holds them all", () => {
  for (const [prompt, words] of [["Issue: i1 items 9", ["open", "open", "open"]],
                                 ["Issue: i1", Array(3).fill("working (general)")]]) {
    const book = ledger();
    recordSpawn(book, "i1", { agent: "general", child: "ses_k", callID: "c", status: "running",
                              items: orderRows(prompt, book).items, turn: 1 });
    const shown = render(book, { current: "i1", turn: 1 }).split("\n").slice(-4, -1);
    assert.deepEqual(shown.map((line) => line.trim().split(/\s{2,}/)[0]), words, prompt);
  }
});

test("an order with no numbers, or none at all, names no rows", () => {
  assert.deepEqual(orderRows("Issue: i1", ledger()), { issue: "i1", items: null });
  assert.equal(orderRows("Issue: i9 items 1", ledger()), null);
  assert.deepEqual(orderRows("Issue: i1 items none", ledger()), { issue: "i1", items: [] });
  assert.match(ASKS_RULES, /with no such line holds every row.*items none/);
  assert.equal(orderRows("see Issue: i1 items 1", ledger()), null);
});
