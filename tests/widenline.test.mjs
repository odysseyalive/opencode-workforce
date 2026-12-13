// The widening, said to the user: what the docket needed, what opened, whether the turn was
// sampled. The source prints it on every turn because it is what the decision rested on, and
// it is not a score: a channel is opened or it is not.

import test from "node:test";
import assert from "node:assert/strict";

import { describe, render } from "../owf/plugin/widenline.js";

test("a docket whose channels all opened says so, with no counts", () => {
  const line = describe({ kinds: ["quantified", "work"], needed: ["touch", "taste"], missing: [] });
  assert.equal(line, "quantified + work claim · needed touch/taste · opened");
  assert.doesNotMatch(line, /\d/);
});

test("a missing channel is named and the opened ones beside it", () => {
  const line = describe({ kinds: ["history"], needed: ["hearing", "touch"], missing: ["hearing"] });
  assert.equal(line, "history claim · needed hearing/touch · NOT opened: hearing · opened: touch");
});

test("a sampled turn says so", () => {
  assert.match(describe({ kinds: ["work"], needed: ["touch"], missing: [], sampled: true }),
               /sampled for audit$/);
});

test("a turn with no docket says no channel was required", () => {
  assert.equal(describe({ kinds: [], needed: [], missing: [] }),
               "claim · no channel required");
});

test("the rendered line carries the turn and asks to be said", () => {
  const text = render({ turn: 7, kinds: ["work"], needed: ["touch"], missing: [] });
  assert.match(text, /^Widen \(turn 7\): work claim · needed touch · opened\./);
  assert.match(text, /Say this line in the block after the work list/);
});

test("a record with no turn still renders, and an empty record renders nothing", () => {
  assert.match(render({ kinds: ["work"], needed: ["touch"], missing: [] }), /Widen \(turn \?\)/);
  assert.equal(render({}), "");
  assert.equal(render(null), "");
});

test("the asks line rides the widen entry, so the user sees it without a continuation", () => {
  const text = render({ turn: 9, kinds: ["history"], needed: ["hearing"], missing: [],
                        asks: "ASKS: the prompt made 3 request(s) and this reply carries 1." });
  assert.match(text, /^Widen \(turn 9\)/);
  assert.match(text, /ASKS: the prompt made 3 request\(s\)/);
});

test("an asks-only record renders the complaint alone", () => {
  const text = render({ turn: 4, asks: "ASKS: the prompt made 2 request(s) and this reply carries 1." });
  assert.equal(text, "ASKS: the prompt made 2 request(s) and this reply carries 1.");
});
