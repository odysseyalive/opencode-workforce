// The hand-back check (8.11): an order that asked for a report is answered by one, and one
// that asked for findings is not held to marks it never requested.

import test from "node:test";
import assert from "node:assert/strict";

import { orderExpectation, orderReport } from "../owf/plugin/subagent.js";

test("a report with a criteria table is ok", () => {
  const report = "## Exit Criteria\n\n| Criterion | Status |\n|---|---|\n| builds | MET |\n";
  assert.equal(orderReport(report, true), "ok");
});

test("an unfinished row is unfinished, not ok", () => {
  assert.equal(orderReport("| builds | IN-PROGRESS |\nMET", true), "unfinished");
});

test("an order that asked for criteria is unmarked without them; one that did not is ok", () => {
  assert.equal(orderReport("The README says hello.", true), "unmarked");
  assert.equal(orderReport("The README says hello.", false), "ok");
  const asked = orderExpectation("write OUTPUT.md with each exit criterion MET or UNMET", "done");
  assert.equal(asked.state, "unmarked");
  assert.equal(asked.requested, true);
  const findings = orderExpectation("read the tree and report what you find", "The tree has 12 files.");
  assert.equal(findings.state, "ok");
});

test("no report is absent, whatever the order asked", () => {
  assert.equal(orderReport("", true), "absent");
  assert.equal(orderExpectation("exit criteria", "").state, "absent");
});
