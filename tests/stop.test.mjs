// The second trigger (8.10): a turn that says it is continuing and then ends. The defect is
// the promise measured in the source and again in this session: "I'll report its reply as
// soon as it goes idle" with the child still running is a HOLD, not a stop.

import test from "node:test";
import assert from "node:assert/strict";

import { declaredHold, reportBackOnly, unfinished } from "../owf/plugin/stop.js";

test("a promise with nothing running is the defect", () => {
  assert.match(unfinished("The gate is clear. I'll now wire the turn ledger."), /I'll now wire/);
  assert.match(unfinished("Carrying on with the remaining checks."), /Carrying on/);
});

test("a question, an offer or a condition is a handoff, not a stop", () => {
  assert.equal(unfinished("Should I wire the ledger now?"), null);
  assert.equal(unfinished("I'll report the verdict when the monitor fires."), null);
});

test("a report-back with a child still running is a declared hold", () => {
  const reply = "I launched the explore subagent. I'll report its reply as soon as it goes idle.";
  assert.equal(reportBackOnly(reply.slice(-400)), true);
  assert.equal(declaredHold(reply, { running: 1 }), "a task is still running and the turn promised to report on it");
  assert.equal(unfinished(reply, { running: 1 }), null);
});

test("the same report-back with nothing running is not a hold", () => {
  const reply = "I'll report its reply as soon as it goes idle.";
  assert.equal(declaredHold(reply, { running: 0 }), null);
  assert.match(unfinished(reply, { running: 0 }), /I'll report/);
});

test("waiting words alone, with nothing running, do not excuse the stop", () => {
  const reply = "The agents are still running. I'll fix the parser next.";
  assert.equal(declaredHold(reply, { running: 0 }), null);
  assert.match(unfinished(reply, { running: 0 }), /I'll fix/);
});

test("a promise that waits for the user's go is no stop while he holds work", () => {
  for (const reply of ["I'll do the deploy once you say go.", "I'll run it on your go.",
                       "I'll start the deploy when you tell me to."]) {
    assert.equal(unfinished(reply, { held: true }), null, reply);
    assert.match(unfinished(reply, {}), /I'll/, "without held work it is judged as before");
  }
  assert.match(unfinished("I'll fix the parser next.", { held: true }), /I'll fix/);
});
