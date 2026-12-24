// turn-budget: a capped employee is warned while it can still write, and is resumed, not
// replaced. The defect: two finished orders returned nothing, because the cap ended each run
// before anyone had written down what was done.

import test from "node:test";
import assert from "node:assert/strict";

import { cutNote, finalAt, heldBy, markCut, refuseSpawn, stepNotice, usableCap, warnAt }
  from "../owf/plugin/turn-budget.js";

const AT = "2026-12-23T12:00:00.000Z";
const later = (minutes) => new Date(Date.parse(AT) + minutes * 60000).toISOString();

function said(cap) {
  const run = { steps: 0 };
  const out = [];
  for (; run.steps < cap; run.steps += 1) {
    const text = stepNotice(run, cap);
    if (text) out.push([run.steps, text.includes("RETURN NOW") ? "final" : "warn"]);
  }
  return out;
}

test("80% warns once and three before the end says return, once", () => {
  assert.deepEqual([warnAt(40), warnAt(10), finalAt(40)], [32, 8, 37]);
  assert.deepEqual(said(40), [[32, "warn"], [37, "final"]]);
});

test("under a cap of 15 the final notice comes first and spends the warning", () => {
  assert.deepEqual(said(10), [[7, "final"]]);
});

test("no cap, or one too small to warn of, says nothing", () => {
  for (const cap of [undefined, null, "40", 0, 3, 7.5]) assert.equal(usableCap(cap), 0);
  assert.deepEqual(said(3), []);
  assert.equal(stepNotice({ steps: 99 }, 0), "");
});

test("the notice names the numbers and never a tool this host does not have", () => {
  const text = stepNotice({ steps: 32 }, 40);
  assert.match(text, /32 of 40/);
  assert.doesNotMatch(text + cutNote({ agent_type: "coder", agent_id: "ses_1" }, 40),
                      /SendMessage|maxTurns|\{/);
});

test("only a run that spent the whole cap is a cut", () => {
  const entry = { agent_id: "ses_1", agent_type: "coder", state: "returned" };
  assert.equal(markCut(entry, { steps: 9 }, 10, AT), false);
  assert.equal(entry.state, "returned");
  assert.equal(markCut(entry, { steps: 10 }, 10, AT), true);
  assert.equal(entry.state, "handoff");
});

function issue() {
  return { agents: [{ agent_id: "ses_1", agent_type: "coder", state: "handoff", handoff_at: AT }] };
}

test("a fresh spawn of the cut role is refused once and names the session to continue", () => {
  const work = issue();
  assert.match(refuseSpawn({ agent: "coder" }, work, later(1)), /ses_1/);
  assert.equal(refuseSpawn({ agent: "coder" }, work, later(1)), "");
});

test("a resume, another role, a stale mark and a running agent all pass", () => {
  assert.equal(refuseSpawn({ agent: "coder", sessionID: "ses_1" }, issue(), later(1)), "");
  assert.equal(refuseSpawn({ agent: "writer" }, issue(), later(1)), "");
  assert.equal(refuseSpawn({ agent: "coder" }, issue(), later(31)), "");
  assert.equal(refuseSpawn({ agent: "coder" }, null, later(1)), "");
  const running = issue();
  running.agents[0].state = "running";
  assert.deepEqual(heldBy(running, "coder", later(1)), []);
});
