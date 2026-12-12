// issues — the issue record and its asks checklist, one JSON file per session.
//
// Item 5.6. The upstream keeps an issue ledger because more than one issue can be open at
// once, and a turn's checklist dies with the turn (`wf-task-tag:993`). This port keeps the
// same shape and drops the parts that need machinery it does not have yet:
//
//   kept    one file per session under <project>/.opencode/workforce/issues/; one issue per
//           ask, with the docket and a checklist of the channels the turn still owes;
//           a max, because a session that opened 200 issues has a different problem.
//   kept    the defect it exists to prevent: an issue that is open is not forgotten when
//           the next message arrives, and an item is closed by evidence, not by silence.
//   dropped agent states (running/returned/handoff) and index.json: both need a dispatch
//           layer that this release does not have, and an unread index is a decoration.
//
// PRIVACY, the same rule the ledger holds: the ask is stored as a length and a sha256,
// never as its words. The checklist items are ours ("open taste"), so those read plainly.

export const VERSION = 1;
export const MAX_ISSUES = 40;

function safeID(value) {
  return String(value || "unknown").replace(/[^A-Za-z0-9._-]/g, "_").slice(0, 120) ||
    "unknown";
}

export function emptyLedger(sessionID, project, at) {
  return {
    version: VERSION,
    sessionID: safeID(sessionID),
    project: project || null,
    updated: at || null,
    issues: [],
  };
}

// A ledger read back from disk, or an empty one. A malformed file reads as empty rather
// than throwing: a bookkeeping record that wedges a turn is worse than the defect.
export function readLedger(text, sessionID, project, at) {
  let data = null;
  try {
    data = JSON.parse(text);
  } catch (error) {
    data = null;
  }
  if (!data || typeof data !== "object" || !Array.isArray(data.issues)) {
    return emptyLedger(sessionID, project, at);
  }
  const issues = data.issues.filter((issue) => issue && typeof issue === "object" &&
    typeof issue.id === "string");
  return {
    version: VERSION,
    sessionID: safeID(sessionID || data.sessionID),
    project: data.project || project || null,
    updated: data.updated || at || null,
    issues: issues.slice(-MAX_ISSUES),
  };
}

function nextID(ledger) {
  let top = 0;
  for (const issue of ledger.issues) {
    const match = /^i(\d+)$/.exec(issue.id);
    if (match) top = Math.max(top, Number(match[1]));
  }
  return "i" + (top + 1);
}

function kindsOf(ask) {
  return ((ask && ask.kinds) || []).map((hit) => (hit && hit.kind) || String(hit));
}

function sensesOf(ask) {
  return ((ask && ask.senses) || []).map(String);
}

// A new ask opens an issue unless the same ask is still open. The identity is the prompt's
// sha256, so a repeated ask updates `lastTurn` instead of opening a twin.
export function openIssue(ledger, { ask, turn, sha256, chars, at }) {
  for (const issue of ledger.issues) {
    if (issue.state !== "open" || issue.sha256 !== sha256) continue;
    issue.lastTurn = turn;
    issue.updated = at || issue.updated;
    ledger.updated = at || ledger.updated;
    return { ledger: ledger, issue: issue, created: false };
  }
  const issue = {
    id: nextID(ledger),
    sha256: sha256 || null,
    chars: Number(chars) || 0,
    openedTurn: turn,
    lastTurn: turn,
    updated: at || null,
    kinds: kindsOf(ask),
    senses: sensesOf(ask),
    state: "open",
    items: [],
  };
  ledger.issues.push(issue);
  trim(ledger);
  ledger.updated = at || ledger.updated;
  return { ledger: ledger, issue: issue, created: true };
}

// Absorb one turn's outcome onto its issue. A channel the turn opened closes its item; a
// channel it still owes stays open. The issue closes only when every item is done.
export function absorb(ledger, issueID, { turn, opened, missing, at }) {
  const issue = ledger.issues.find((item) => item.id === issueID);
  if (!issue) return null;
  issue.lastTurn = turn;
  issue.updated = at || issue.updated;
  for (const item of issue.items) {
    if (opened.includes(item.channel) && item.state !== "done") {
      item.state = "done";
      item.doneAt = at || null;
    }
  }
  for (const channel of missing) {
    if (issue.items.some((item) => item.channel === channel && item.state === "open")) {
      continue;
    }
    issue.items.push({
      ask: "open " + channel,
      channel: channel,
      state: "open",
      addedTurn: turn,
      doneAt: null,
    });
  }
  if (!issue.items.some((item) => item.state === "open") && missing.length === 0) {
    issue.state = "done";
    issue.closedTurn = turn;
  }
  ledger.updated = at || ledger.updated;
  return issue;
}

// The cap keeps the newest issues and never drops one that is still open unless the cap
// itself forces it: an open issue is the thing the ledger exists to remember.
export function trim(ledger) {
  if (ledger.issues.length <= MAX_ISSUES) return ledger;
  const keep = [];
  const room = MAX_ISSUES - ledger.issues.filter((i) => i.state === "open").length;
  let closedKept = 0;
  for (const issue of ledger.issues) {
    if (issue.state === "open") {
      keep.push(issue);
    } else if (closedKept < Math.max(0, room)) {
      keep.push(issue);
      closedKept += 1;
    }
  }
  ledger.issues = keep.slice(-MAX_ISSUES);
  return ledger;
}

export function summarise(ledger) {
  const open = ledger.issues.filter((issue) => issue.state === "open");
  return {
    sessionID: ledger.sessionID,
    issues: ledger.issues.length,
    open: open.length,
    items: open.reduce((count, issue) => count + issue.items.filter(
      (item) => item.state === "open").length, 0),
  };
}

export function toJSON(ledger) {
  return JSON.stringify(ledger, null, 2) + "\n";
}
