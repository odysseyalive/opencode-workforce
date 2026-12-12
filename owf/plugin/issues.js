// issues — the issue record and its asks checklist, one JSON file per session.
//
// Item 5.6. The upstream keeps an issue ledger because more than one issue can be open at
// once, and a turn's checklist dies with the turn (`wf-task-tag:993`). This port keeps the
// same shape and drops the parts that need machinery it does not have yet:
//
// kept    one file per session under <project>/.opencode/workforce/issues/; one issue per
//           ask, with the docket and a checklist of the channels the turn still owes;
//           a max, because a session that opened 200 issues has a different problem.
// kept    the defect it exists to prevent: an issue that is open is not forgotten when
//           the next message arrives, and an item is closed by evidence, not by silence.
// kept    a spawn row, linked to the issue that asked for it (5.9): the upstream says each
//           spawn is linked to an issue and the Work list tracks it until it hands back. P16
//           measured the shape: the host calls the tool `subagent`, the input names the agent
//           and the description, and `result.metadata.sessionID` is the child session. A spawn
//           that handed back in its own turn closes its row at once; one that errored stays
//           open on the work list, which is the case worth remembering.
// kept    the ask's own short text and title: the checklist the session writes is the work
//           list the user reads, so a row that only names channels is not a row. The text
//           is the user's, so it is cut to 200 characters and never copied into a log.
// STATES. The upstream's three agent states are `running` (a spawn that has not handed
//           back), `returned` (it handed back and was judged) and `handoff` (it stopped at
//           its turn cap). The first two are written here by `recordSpawn`; `handoff` has
//           no writer until the turn budget is ported (`wf-turn-budget`), and a state
//           nothing can write is not claimed.
//
// PRIVACY. The ledger record keeps the digest and the length; the issue record keeps the
// ask text because that is what the list shows. Both live under `.opencode/workforce/`,
// beside the transcript the same words already sit in.

// The issue's rows and closure rules live with the checklist, because the session's own
// rows and the gate's channel rows share one list.
import { askCut, itemDone, itemOpen } from "./asks.js";

export const VERSION = 1;
export const MAX_ISSUES = 40;
export const MAX_SPAWNS = 8;
export const SPAWN_TOOLS = ["subagent", "task", "agent"];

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
export function openIssue(ledger, { ask, turn, sha256, chars, at, prompt }) {
  for (const issue of ledger.issues) {
    if (issue.state !== "open" || issue.sha256 !== sha256) continue;
    issue.lastTurn = turn;
    issue.updated = at || issue.updated;
    if (prompt && !issue.ask) issue.ask = askCut(prompt);
    ledger.updated = at || ledger.updated;
    return { ledger: ledger, issue: issue, created: false };
  }
  const text = askCut(prompt);
  const issue = {
    id: nextID(ledger),
    sha256: sha256 || null,
    chars: Number(chars) || 0,
    ask: text,
    title: "",
    openedTurn: turn,
    lastTurn: turn,
    updated: at || null,
    kinds: kindsOf(ask),
    senses: sensesOf(ask),
    state: "open",
    items: text ? [{
      ask: text,
      status: "open",
      fallback: true,
    }] : [],
    agents: [],
    opened_at: at || null,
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
    if (opened.includes(item.channel) && !itemDone(item)) {
      item.status = "done";
      if (typeof item.state === "string") item.state = "done";
    }
  }
  for (const channel of missing) {
    if (issue.items.some((item) => item.channel === channel && itemOpen(item))) {
      continue;
    }
    issue.items.push({
      ask: "open " + channel,
      status: "open",
      channel: channel,
    });
  }
  if (!issue.items.some(itemOpen) && missing.length === 0) {
    issue.state = "closed";
    issue.closedTurn = turn;
    if (!issue.closed_at) issue.closed_at = at || null;
  }
  ledger.updated = at || ledger.updated;
  return issue;
}

// A spawn row (5.9). `job` is the description's digest, so a retried spawn updates the same
// row instead of opening a twin; `callID` links the row to the call that made it. A completed
// spawn closes its row at once (P16 measured the hand-back inside the same turn). A spawn
// that errored stays open, and keeps its issue open: that is work the work list remembers.
export function recordSpawn(ledger, issueID, spawn) {
  const issue = ledger.issues.find((item) => item.id === issueID);
  if (!issue) return null;
  const turn = spawn.turn;
  const handedBack = spawn.status === "completed";
  const job = spawn.job || null;
  let row = null;
  if (callIDMatch(issue, spawn.callID)) {
    row = callIDMatch(issue, spawn.callID);
  } else if (job) {
    row = issue.items.find((item) => item.channel === "spawn" && item.job === job &&
      item.agent === spawn.agent && item.state === "open");
  }
  if (row) {
    row.callID = spawn.callID || row.callID;
    row.child = spawn.child || row.child;
    row.outcome = spawn.status || row.outcome;
    if (handedBack) {
      row.state = "done";
      row.doneAt = spawn.at || null;
    }
    row.ask = spawnLabel(row);
  } else {
    row = {
      ask: "",
      channel: "spawn",
      agent: spawn.agent || "subagent",
      job: job,
      chars: Number(spawn.chars) || 0,
      child: spawn.child || null,
      callID: spawn.callID || null,
      outcome: spawn.status || null,
      state: handedBack ? "done" : "open",
      addedTurn: turn,
      doneAt: handedBack ? (spawn.at || null) : null,
    };
    row.ask = spawnLabel(row);
    issue.items.push(row);
  }
  trimSpawns(issue);
  issue.lastTurn = turn;
  issue.updated = spawn.at || issue.updated;
  ledger.updated = spawn.at || ledger.updated;
  return row;
}

function callIDMatch(issue, callID) {
  if (!callID) return null;
  return issue.items.find((item) => item.channel === "spawn" && item.callID === callID);
}

function spawnLabel(row) {
  const parts = ["spawn " + (row.agent || "subagent")];
  if (row.child) parts.push(row.child);
  if (row.state === "done" && row.outcome) parts.push(row.outcome);
  else if (row.outcome && row.outcome !== "completed") parts.push("did not hand back");
  return parts.join(" ");
}

// The cap keeps the newest rows and never drops an open one unless the cap forces it: an open
// spawn is the thing the row exists to remember.
function trimSpawns(issue) {
  const rows = issue.items.filter((item) => item.channel === "spawn");
  if (rows.length <= MAX_SPAWNS) return;
  const drop = rows.length - MAX_SPAWNS;
  let dropped = 0;
  issue.items = issue.items.filter((item) => {
    if (dropped >= drop || item.channel !== "spawn" || item.state === "open") return true;
    dropped += 1;
    return false;
  });
}

// The sweep closes an issue that owes nothing. It runs at the start of a prompt, before the
// new issue opens, because a plugin reload drops the in-memory turn state: without a sweep,
// an issue opened just before a reload stays open forever with an empty checklist. An issue
// with no open items is done, which is the rule `absorb` already applies at a turn end.
export function sweep(ledger, { turn, at }) {
  const closed = [];
  for (const issue of ledger.issues) {
    if (issue.state !== "open") continue;
    if ((issue.items || []).some(itemOpen)) continue;
    issue.state = "closed";
    issue.closedTurn = turn;
    issue.closedAt = at || null;
    closed.push(issue.id);
  }
  return closed;
}

// The cap keeps the newest issues and never drops one that is still open unless the cap// itself forces it: an open issue is the thing the ledger exists to remember.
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
    items: open.reduce((count, issue) => count + issue.items.filter(itemOpen).length, 0),
  };
}

export function toJSON(ledger) {
  return JSON.stringify(ledger, null, 2) + "\n";
}
