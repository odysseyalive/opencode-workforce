// subagent — was the child's hand-back the report its order asked for?
//
// Ported from `workforce/bin/wf-widen` § CLOSE-OUT / `order_report` and `order_expectation`
// (source 1635-1673, 2205-2274). The rule: an order that asked for exit criteria is answered
// by a report carrying them, and one that asked for findings is answered by the findings
// being there. The source reads a path out of the order; this host has no per-child report
// file, so the child's own last assistant text (F36: readable through `ctx.session.context`)
// is the report, and the check is the source's classification of its text.
//
// The finding is surfaced to the session manager on the hand-back request (F35 carrier),
// because a child that returns without its report is the case the manager must hear about.

// Source `OUTPUT_MARKED_RX`: the template's own token, a criteria heading, a criterion
// table, or a PASS/FAIL status cell.
export const MARKED = new RegExp(
  "\\b(?:UN)?MET\\b" +
  "|^[#*\\s>]*exit criteri" +
  "|criterion[^|\\n]{0,24}(?:\\||\\u2192|->|to)[^|\\n]{0,24}evidence" +
  "|\\|[^|\\n]{0,24}criterion[^|\\n]{0,24}\\|", "im");

// Source `OUTPUT_UNFINISHED_RX`: an unfinished row in the criteria table.
export const UNFINISHED = /\|\s*[(*`\[]*IN-PROGRESS/;

// Source `OUTPUT_CRITERIA_ASKED_RX`: only an order that asked for the marks is held to them.
export const ASKED = /exit criteri|criterion|\bUNMET\b/i;

// Source `order_report`: "absent", "unfinished", "unmarked" or "ok".
export function orderReport(text, marks) {
  const body = String(text || "");
  if (!body.trim()) return "absent";
  if (marks === false) return "ok";
  if (UNFINISHED.test(body)) return "unfinished";
  return MARKED.test(body) ? "ok" : "unmarked";
}

// The source's `order_expectation` in this host's terms: the order is the spawn description,
// the report is the child's last assistant text. `requested` distinguishes an order that
// asked for criteria from one that asked for findings.
export function orderExpectation(description, report) {
  const requested = ASKED.test(String(description || ""));
  const state = orderReport(report, requested);
  return {
    state: state,
    requested: requested,
    ok: state === "ok",
    note: state === "absent" ? "the child returned no report"
      : state === "unfinished" ? "the child's report leaves a row IN-PROGRESS"
      : state === "unmarked" ? "the order asked for exit criteria and the report carries none"
      : "the report is there",
  };
}
