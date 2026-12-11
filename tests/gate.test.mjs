// The gate's decision, without a host. These are the rules a live turn cannot be relied on
// to exercise: jury-only work never blocks, a continuation is never gated, a disabled gate
// stays silent, and a docket with one opened channel and one untouched channel blocks on the
// unchanged one only.

import test from "node:test";
import assert from "node:assert/strict";

import { blockingSenses, decide, reasonFor } from "../owf/plugin/gate.js";

const ask = (kinds) => ({ injected: false, kinds });
const counts = (over) => Object.assign(
  { sight: 0, hearing: 0, taste: 0, touch: 0 }, over || {});

test("a hearing docket with no hearing blocks", () => {
  const result = decide({
    ask: ask([{ kind: "history", sense: "hearing", juryOnly: false }]),
    counts: counts(),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, true);
  assert.deepEqual(result.missing, ["hearing"]);
  assert.match(result.reason, /history/);
  assert.match(result.reason, /hearing/);
});

test("the same docket passes once hearing is counted", () => {
  const result = decide({
    ask: ask([{ kind: "history", sense: "hearing", juryOnly: false }]),
    counts: counts({ hearing: 1 }),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, false);
});

test("work is jury-only and never blocks, even with no touch", () => {
  const result = decide({
    ask: ask([{ kind: "work", sense: "touch", juryOnly: true }]),
    counts: counts(),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, false);
});

test("a continuation is never gated", () => {
  const result = decide({
    ask: ask([{ kind: "history", sense: "hearing", juryOnly: false }]),
    counts: counts(),
    continuation: true,
    enabled: true,
  });
  assert.equal(result.block, false);
});

test("a disabled gate stays silent", () => {
  const result = decide({
    ask: ask([{ kind: "history", sense: "hearing", juryOnly: false }]),
    counts: counts(),
    continuation: false,
    enabled: false,
  });
  assert.equal(result.block, false);
});

test("an injected preamble is not an ask", () => {
  const result = decide({
    ask: { injected: true, kinds: [] },
    counts: counts(),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, false);
});

test("only the untouched channel is named", () => {
  const result = decide({
    ask: ask([
      { kind: "history", sense: "hearing", juryOnly: false },
      { kind: "behaviour", sense: "touch", juryOnly: false },
    ]),
    counts: counts({ touch: 2 }),
    continuation: false,
    enabled: true,
  });
  assert.equal(result.block, true);
  assert.deepEqual(result.missing, ["hearing"]);
});

test("two untouched channels are both named, once each", () => {
  const result = decide({
    ask: ask([
      { kind: "history", sense: "hearing", juryOnly: false },
      { kind: "behaviour", sense: "touch", juryOnly: false },
      { kind: "incident", sense: "hearing", juryOnly: false },
    ]),
    counts: counts(),
    continuation: false,
    enabled: true,
  });
  assert.deepEqual(result.missing, ["hearing", "touch"]);
  assert.match(result.reason, /hearing/);
  assert.match(result.reason, /touch/);
});

test("blockingSenses drops jury-only hits", () => {
  assert.deepEqual(
    blockingSenses(ask([
      { kind: "work", sense: "touch", juryOnly: true },
      { kind: "history", sense: "hearing", juryOnly: false },
    ])),
    ["hearing"]
  );
});

test("the reason offers the honest exit", () => {
  const reason = reasonFor(["taste"], ask([{ kind: "existence", sense: "taste" }]));
  assert.match(reason, /open the channel/);
  assert.match(reason, /one line why it does not apply/);
});
