// The verdict line (5.11): a juror record becomes one sentence the user can see. The defect is
// silence, so every state a record can be in must render something, including a timeout.

import test from "node:test";
import assert from "node:assert/strict";

import { MAX_REASON, parseLast, render } from "../owf/plugin/juryline.js";

function record(ok, reason, extra) {
  return Object.assign({ turn: 3, verdict: { ok: ok, reason: reason } }, extra || {});
}

test("a supported reply says so, with its reason", () => {
  const line = render(record("yes", "the file was read and the count matches"));
  assert.match(line, /Last juror pass \(turn 3\) supported the reply/);
  assert.match(line, /the file was read and the count matches/);
});

test("an unsupported reply says so, with its reason", () => {
  const line = render(record("no", "no tool call touched the claimed file"));
  assert.match(line, /did NOT support the reply/);
  assert.match(line, /no tool call touched the claimed file/);
});

test("an abstain is a third state, not a pass", () => {
  const line = render(record("abstain", "the claim is not checkable from evidence"));
  assert.match(line, /abstained/);
  assert.doesNotMatch(line, /supported the reply/);
});

test("a timeout renders the diagnostic instead of silence", () => {
  const line = render({ turn: 1, verdict: null, diagnostic: "juror timed out after 180000ms" });
  assert.match(line, /Last juror pass \(turn 1\)/);
  assert.match(line, /timed out/);
});

test("a missing reason still renders a line", () => {
  const line = render({ turn: 2, verdict: { ok: "yes" } });
  assert.match(line, /\(no reason recorded\)/);
});

test("the reason is clipped so one entry stays small", () => {
  const line = render(record("no", "x".repeat(MAX_REASON * 2)));
  assert.ok(line.length < MAX_REASON + 200, "line is " + line.length);
  assert.match(line, /\.\.\. /);
});

test("every line asks the model to say it, not just to know it", () => {
  for (const line of [render(record("yes", "a")), render(record("no", "b")),
                      render(record("abstain", "c")),
                      render({ turn: 1, diagnostic: "timed out" })]) {
    assert.match(line, /Your reply must include this sentence verbatim, after the work list\.$/);
  }
});

test("no record renders as nothing", () => {
  assert.equal(render(null), "");
  assert.equal(render({}), "");
});

test("parseLast takes the last good record and skips a torn tail", () => {
  const text = [
    JSON.stringify(record("yes", "first")),
    JSON.stringify(record("no", "second")),
    '{"turn": 4, "verdict":',
  ].join("\n");
  const parsed = parseLast(text);
  assert.equal(parsed.verdict.ok, "no");
  assert.equal(parsed.verdict.reason, "second");
});

test("parseLast on an empty or malformed file is null, not a throw", () => {
  assert.equal(parseLast(""), null);
  assert.equal(parseLast("not json\n"), null);
});
