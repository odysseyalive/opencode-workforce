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
//           its step cap). The first two are written here; `handoff` is written by
//           `turn-budget.js` when a child's run has spent every step it was allowed (F49).
//
// PRIVACY. The ledger record keeps the digest and the length; the issue record keeps the
// ask text because that is what the list shows. Both live under `.opencode/workforce/`,
// beside the transcript the same words already sit in.

// The issue's rows and closure rules live with the checklist, because the session's own
// rows and the gate's channel rows share one list.
import { askCut, fromAgent, isInjected, itemDone, itemHeld, itemOpen, itemOwed, stampItem,
         statusWord } from "./asks.js";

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
  return trim({
    version: VERSION,
    sessionID: safeID(sessionID || data.sessionID),
    project: data.project || project || null,
    updated: data.updated || at || null,
    issues: issues,
  });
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
export function openIssue(ledger, { ask, turn, sha256, chars, at, prompt, peer, child, brief }) {
  // Source `repeat_of`: a peer's message delivered again opens no twin. The identity is the
  // same sender and the same body; the source's delivery id is not in this host's transport.
  if (peer) {
    for (const issue of ledger.issues) {
      if (issue.state !== "open" || issue.sha256 !== sha256) continue;
      if (!issue.peer || issue.peer.from !== peer.from) continue;
      // A task reply carries its own pointer (`re=<session8>/iN`); when both messages name
      // one, it must match too, so two replies to one sender do not fold.
      if (peer.re || issue.peer.re) {
        if ((peer.re || "") !== (issue.peer.re || "")) continue;
      }
      issue.lastTurn = turn;
      issue.repeats = (issue.repeats || 0) + 1;
      issue.updated = at || issue.updated;
      ledger.updated = at || ledger.updated;
      return { ledger: ledger, issue: issue, created: false };
    }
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
    ...(peer ? { peer: peer } : {}),
    ...(child ? { child: true } : {}),
    ...(brief ? { brief: true } : {}),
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
      stampItem(issue, item, at);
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
  const held = (issue.agents || []).some((agent) => agent &&
    (agent.state === "running" || agent.state === "handoff"));
  // Every item done, not "no item open". A fallback row is the message itself, and it is
  // NOT finished when the turn ends: the session or the user finishes it. Reading
  // `itemOpen` here closed a fallback-only issue at its own Stop, and a closed issue is read
  // by no later absorb, so the checklist the session wrote could never land on it. That is
  // the defect measured on 2026-12-12 (the rows on disk, only the fallback on the record,
  // `items_open: 0` in the index). The source closes only on `judge_issue`'s `closed`.
  if (!held && issue.items.every(itemDone) && missing.length === 0) {
    issue.state = "closed";
    issue.closedTurn = turn;
    if (!issue.closed_at) issue.closed_at = at || null;
  }
  ledger.updated = at || ledger.updated;
  return issue;
}

// A spawned agent on its issue (source `link_agent` + `AGENT_STATES`). The entry lives in
// `issue.agents`, not in `items`: an agent is not an ask the session wrote, and `judge_issue`
// reads the two separately. `job` is the description's digest so a retried spawn updates the
// same entry; `call_id` links it to the call. A completed hand-back is `returned` at once
// (P16 measured it inside the same event); an error is also `returned`, with its outcome
// kept, so a failed spawn cannot hold an issue open forever. `handoff` is written by
// the turn budget (`markCut`).
// THE CHILD'S OWN START (2026-12-13). The port recorded the parent's call time because the
// row said the child had no start event; F36's own evidence says it does: the child emits
// `session.created` and `session.execution.started` with the parent id. This stamps the row
// with the child's own start when that event names it, and leaves the call order as the
// fallback (a session created before this build carries none).
export function markStarted(ledger, childID, at) {
  if (!ledger || !childID) return false;
  let changed = false;
  for (const issue of ledger.issues || []) {
    for (const agent of issue.agents || []) {
      if (!agent || agent.agent_id !== childID) continue;
      if (agent.started_at === at) continue;
      agent.started_at = at || null;
      agent.state = "running"; // a child that already handed back can be sent more work
      issue.updated = at || issue.updated;
      changed = true;
    }
  }
  return changed;
}

// The child's own end (F46): the newest row naming it is handed back. Returns the row or null.
export function markReturned(ledger, childID, outcome, at) {
  if (!ledger || !childID) return null;
  let found = null;
  for (const issue of ledger.issues || []) {
    for (const agent of issue.agents || []) {
      if (!agent || agent.agent_id !== childID) continue;
      agent.state = "returned";
      agent.outcome = outcome || agent.outcome;
      agent.returned_at = at || null;
      issue.updated = at || issue.updated;
      found = agent;
    }
  }
  return found;
}

export function recordSpawn(ledger, issueID, spawn) {
  const issue = ledger.issues.find((item) => item.id === issueID);
  if (!issue) return null;
  issue.agents = issue.agents || [];
  const job = spawn.job || null;
  let entry = spawn.callID
    ? issue.agents.find((agent) => agent.call_id === spawn.callID) : null;
  // A retry of a launch that never got a child updates that entry. An entry with a child is an agent
  // of its own: two with the same description were one entry, and the second's hand-back freed the
  // row the first was still working on.
  if (!entry && job) {
    entry = issue.agents.find((agent) => agent.job === job &&
      agent.agent_type === spawn.agent && agent.state === "running" &&
      (agent.agent_id === spawn.child || agent.agent_id === agent.call_id || !agent.call_id));
  }
  if (!entry) {
    entry = {
      agent_id: spawn.child || spawn.callID || ("spawn-" + (spawn.agent || "subagent")),
      agent_type: spawn.agent || "subagent",
      state: "running",
      judgment: null,
      job: job,
      chars: Number(spawn.chars) || 0,
      call_id: spawn.callID || null,
      outcome: null,
      added_turn: spawn.turn || null,
    };
    issue.agents.push(entry);
  }
  entry.call_id = spawn.callID || entry.call_id;
  entry.agent_id = spawn.child || entry.agent_id;
  entry.outcome = spawn.status || entry.outcome;
  // The rows its order named. Without them one agent on one row marked every row as its work. An
  // empty list is an order whose numbers matched nothing, and it holds none.
  if (spawn.items) entry.items = spawn.items;
  if (spawn.status === "completed" || spawn.status === "error" ||
      spawn.status === "failed") {
    entry.state = "returned";
    entry.returned_at = spawn.at || null;
  }
  trimAgents(issue);
  issue.lastTurn = spawn.turn;
  issue.updated = spawn.at || issue.updated;
  ledger.updated = spawn.at || ledger.updated;
  return entry;
}

// Source `issue_agents`: entries with a non-empty agent id, nothing else.
export function issueAgents(issue) {
  const agents = issue && Array.isArray(issue.agents) ? issue.agents : [];
  return agents.filter((agent) => agent && typeof agent.agent_id === "string" &&
    agent.agent_id.trim());
}

// Source `session_items`: the rows the session wrote, never the hook's fallback.
export function sessionItems(issue) {
  return (issue && Array.isArray(issue.items) ? issue.items : [])
    .filter((item) => item && !item.channel && item.fallback !== true &&
      typeof item.ask === "string" && item.ask.trim());
}

function agentLabel(entry) {
  const parts = [entry.agent_type || "agent"];
  if (entry.agent_id) parts.push(entry.agent_id);
  if (entry.state === "returned" && entry.outcome) parts.push(entry.outcome);
  else if (entry.outcome && ["completed", "running"].indexOf(entry.outcome) === -1) {
    parts.push("did not hand back");
  }
  return parts.join(" ");
}

// The cap keeps running entries and drops the oldest returned ones (source `MAX_SPAWNS`).
function trimAgents(issue) {
  const agents = issue.agents || [];
  if (agents.length <= MAX_SPAWNS) return;
  const drop = agents.length - MAX_SPAWNS;
  let dropped = 0;
  issue.agents = agents.filter((agent) => {
    if (dropped >= drop || agent.state !== "returned") return true;
    dropped += 1;
    return false;
  });
}

// Source `carried_docket`: a turn whose own message asks for nothing inherits the dockets of
// the open issues its checklist carries. A carried hit seats a juror and never blocks a
// channel, which is why this returns senses only and the gate never reads it.
export function carriedDocket(ledger) {
  const senses = [];
  for (const issue of ledger.issues || []) {
    if (issue.state !== "open") continue;
    if (!sessionItems(issue).some(itemOwed)) continue;
    for (const sense of issue.senses || []) {
      if (senses.indexOf(sense) === -1) senses.push(sense);
    }
  }
  return senses;
}

// Source `current_issue`: the newest open issue that still has work open; when none has,
// the newest open issue. Only when nothing is open is there no issue to link to.
export function currentIssue(ledger) {
  const opened = ledger.issues.filter((issue) => issue && issue.state === "open");
  for (let index = opened.length - 1; index >= 0; index -= 1) {
    if (sessionItems(opened[index]).some(itemOwed)) return opened[index];
  }
  return opened.length ? opened[opened.length - 1] : null;
}

// The issue this turn's message opened. `absorb` stamps `lastTurn` on every open issue at each turn
// end, so after a continuation `lastTurn` alone named the oldest open issue, not this message's.
export function ownIssue(ledger, turn) {
  const newest = (field) => ledger.issues.filter((issue) => issue && issue[field] === turn).pop();
  return newest("openedTurn") || newest("lastTurn") || null;
}

// The issue this turn is working. A short message ("go ahead") opens an issue of its own, and until
// the session gives it rows the work it sets off belongs to the open issue it answers.
export function turnIssue(ledger, turn) {
  const own = ownIssue(ledger, turn);
  return own && !(own.brief && !sessionItems(own).length) ? own : currentIssue(ledger) || own;
}

// Source `judge_issue`: one issue's verdict, in the source's order.
export function judgeIssue(issue) {
  const agents = issueAgents(issue);
  const waiting = agents.filter((agent) => agent.state === "running");
  if (waiting.length) {
    return ["hold", waiting.length === 1 ? "1 agent working"
      : waiting.length + " agents working"];
  }
  const items = sessionItems(issue);
  const undone = items.filter((item) => !itemDone(item) && !itemHeld(item));
  const cut = agents.filter((agent) => agent.state === "handoff");
  if (cut.length && (undone.length || !items.length)) {
    const who = cut.map(agentLabel).join(", ");
    const asks = undone.map((item) => String(item.ask).slice(0, 80)).join("; ");
    if (cut.some((agent) => agent.handoff_stalled)) {
      return ["escalate", who + " stopped at its turn cap twice with the same unmet set, " +
              undone.length + " of " + items.length + " items still open: " + asks];
    }
    if (!items.length) {
      return ["handoff", who + " stopped at its turn cap and this issue records no " +
              "items, so nothing here says its work is done"];
    }
    return ["handoff", who + " stopped at its turn cap with " + undone.length + " of " +
            items.length + " items still open: " + asks];
  }
  if (undone.length) {
    return ["kickback", undone.length + " of " + items.length + " unaddressed: " +
            undone.map((item) => String(item.ask).slice(0, 80)).join("; ")];
  }
  const held = items.filter(itemHeld).length;
  if (held) return ["held", held + " of " + items.length + " wait for the user's go"];
  const fallback = (issue.items || []).filter((item) => item && item.ask && !item.channel);
  const tracked = !items.length && fallback.some((item) => !itemDone(item));
  // An agent handing back does not answer a message the user typed; it does finish an order.
  if (tracked && !(agents.length && fromAgent(issue))) {
    return ["tracked", "not itemized by the session"];
  }
  if (items.length || agents.length) {
    return ["closed", items.length + " items done, " + agents.length + " agents returned"];
  }
  if (fallback.length) {
    return ["closed", "the message itself is " + String(statusWord(fallback[0])).slice(0, 40)];
  }
  return ["open", "nothing recorded against it"];
}

// Source `close_finished`: close a finished issue and retire its handoff marks.
export function closeFinished(issue, at) {
  if (!issue || issue.state === "closed") return false;
  issue.state = "closed";
  issue.closed_at = issue.closed_at || at || null;
  for (const agent of issueAgents(issue)) {
    if (agent.state === "handoff") agent.state = "returned";
  }
  return true;
}

// Source `track_message`: when the session itemized nothing, record this message itself, and retire
// an earlier order of the parent in a child session, whose report the parent has had. No other
// message is retired here. The next message used to mark an earlier one `superseded`, a finished
// word, and the request was gone: first those the user typed (2026-12-27), and up to 0.8.3 those of
// another session, which an error or a side question can leave unfinished. The source still does the
// second; pi-workforce does not.
export function trackMessage(ledger, issueID, written, at) {
  const target = (ledger.issues || []).find((issue) => issue && issue.id === issueID &&
    issue.state === "open");
  for (const issue of ledger.issues || []) {
    if (issue === target || !issue.child || (target && target.peer)) continue;
    if (target && issue.lastTurn > target.lastTurn) continue;
    for (const item of issue.items || []) {
      if (item.fallback === true && !itemDone(item)) {
        item.status = "superseded";
        issue.updated = at || issue.updated;
      }
    }
  }
  if (!target || written || sessionItems(target).length || issueAgents(target).length) {
    return false;
  }
  if (!(target.items || []).some((item) => item.fallback === true)) {
    target.items = target.items || [];
    target.items.push({ ask: askCut(target.prompt || ""), status: "open", fallback: true });
    return true;
  }
  return false;
}

// Source `stale_empty` / `stale_notice` / `heal_empty`: close what an older release left
// open with nothing to finish, marking its item `superseded` so the record says why.
export function staleEmpty(issue) {
  return Boolean(issue) && issue.state !== "closed" &&
    !(issue.items || []).length && !issueAgents(issue).length;
}

export function staleNotice(issue) {
  return Boolean(issue) && issue.state !== "closed" && isInjected(issue.prompt || "") &&
    !issueAgents(issue).length &&
    (issue.items || []).every((item) => item.fallback === true ||
      isInjected(String(item.ask || "")));
}

export function healEmpty(ledger, at) {
  let healed = 0;
  for (const issue of ledger.issues || []) {
    if (staleEmpty(issue)) {
      issue.items = [{ ask: askCut(issue.prompt || ""), status: "superseded",
                       fallback: true }];
    } else if (staleNotice(issue)) {
      for (const item of issue.items || []) {
        if (!itemDone(item)) item.status = "superseded";
      }
    } else {
      continue;
    }
    closeFinished(issue, at);
    healed += 1;
  }
  return healed;
}

// The cap trims closed issues only, oldest first. It used to end in a cut to the newest forty, so
// a session with more than forty open issues lost the oldest of them. The newest closed issue is
// kept past the cap, because `nextID` counts on from the highest id and an id is never reused.
export function trim(ledger) {
  const closed = ledger.issues.filter((issue) => issue.state !== "open");
  const room = Math.max(1, MAX_ISSUES - (ledger.issues.length - closed.length));
  const drop = new Set(closed.slice(0, Math.max(0, closed.length - room)));
  if (drop.size) ledger.issues = ledger.issues.filter((issue) => !drop.has(issue));
  return ledger;
}

export function summarise(ledger) {
  const open = ledger.issues.filter((issue) => issue.state === "open");
  return {
    sessionID: ledger.sessionID,
    issues: ledger.issues.length,
    open: open.length,
    items: open.reduce((count, issue) => count + issue.items.filter(itemOwed).length, 0),
  };
}

export function toJSON(ledger) {
  return JSON.stringify(ledger, null, 2) + "\n";
}
