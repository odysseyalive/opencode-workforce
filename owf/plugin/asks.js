// asks — the per-message checklist the session writes, and the list the user sees.
//
// Ported from claude-workforce `workforce/bin/wf-task-tag` (THE ISSUE LEDGER,
// `start_checklist`, `checklist_display`, `absorb_items`, `absorb_carried`, `absorb_titles`,
// `carry_forward`, `shown_status`, `working_label`). The half this port had dropped is the
// one the user named: the list showed the plugin's channel names, never the work, and it
// could not acknowledge the ask it was working on.
//
// THE SHAPE, and why each piece exists:
//
//   the file      `<project>/.opencode/workforce/asks/<session>.<issue>.json`, written by
//                 the session in a tool call of its own before it starts working. `items`
//                 is one row per separate ask, each with its own status; `title` is a few
//                 words; `carried` is the still-open items from this session's earlier
//                 issues. Another session's rows are never carried or shown (user direction,
//                 2026-12-13): the project index is a record, not a work source.
//   the absorb    on every write to that file and at the turn end, the rows land on the
//                 issue record, so the next message cannot erase them (the defect the
//                 upstream ledger replaced: a per-turn artifact that died with the turn).
//   the display   the list the session shows from the file it just wrote. An instruction
//                 entry put during a tool call does NOT reach that turn's later requests on
//                 v2.4.6 (F33, measured negative: four system prompts, byte-identical, none
//                 carrying the marker), and a tool-result mutation does not reach the stored
//                 transcript (F34), so the turn is told to print the list it wrote, which is
//                 what the source's sentence already asks for. The entry the prompt hook
//                 publishes carries the carried rows for the turn that starts.
//   the index     `<project>/.../issues/index.json`, one row per session, so a new session
//                 still sees the project's open work.
//
// WHAT THE SESSION IS TOLD: one sentence per turn naming the file, the carried rows and the
// status words. Advisory, never a gate: upstream removed its blocking checklist (ef16aca)
// because nearly every follow-up defect came from it. This module reads and renders; it
// never blocks anything.

import crypto from "node:crypto";

export const CARRY_ASK = 200;
export const DISPLAY_MAX = 1000000000;
// Forty, as in the source since 1.121.0: a pick-up can load more than twenty rows at once, and a row
// left out of the file is one the session cannot mark. The list itself shows every row.
export const MAX_CARRIED = 40;
export const ELSEWHERE_MAX = 10;
export const AGE_OUT_DAYS = 14;
export const TITLE_MAX = 60;
export const CHECKLIST_MIN_WORDS = 12;
export const STANDING = "standing";
// BLOCKED IS NOT DONE AND NOT OWED. It names a row whose next step is a measurement the
// project cannot make (a host fact, a missing instrument). It stays visible with its reason
// and owes no continuation: an `open` row the turn keeps re-offering is the defect the
// 2026-12-12 direction names. The row moves when the fact is measured or the behaviour is
// accepted, not by being retried.
export const BLOCKED = "blocked";
// HELD IS WORK THE USER SAID TO WAIT WITH. No status meant that, so the row stayed `open` and the
// plugin planned it and then ordered it ("wait with the deploy until I say go", 2026-12-30). It
// stays on the list and is never planned, ordered or counted as open; the session sets it back
// to `open` on his word. The other two are what sessions wrote for it before, and any may go on
// ("held until I say go", the list's own label); "not yet started" and "held-out" are open work.
export const HELD = /^(?:(?:held|on hold)(?![-\w])|not yet(?! *[-\w]))/;
// Words for a row that waits for the user's answer. Like `blocked`, they owe no continuation. Bare
// `waiting` is not one: a row that waits for an agent or a build is picked up again.
export const WAITING_WORDS = ["waiting: user", "decision"];
// The word a message is carried and shown under while only its fallback row holds it.
export const TRACKED = "tracked";

// The words that finish an item. An allowlist, so an unrecognised status stays open and
// keeps the work visible (source `DONE_STATUSES`, in the source's order).
export const DONE_STATUSES = [
  "done", "complete", "completed", "closed", "fixed", "shipped", "answered",
  "dropped", "withdrawn", "cancelled", "canceled", "n/a", "not needed", "superseded",
];

// Source `status_word`: one comparable word, no trailing full stop. `"dropped."` is the
// same answer as `"dropped"`, and an item held open by a period is a defect the source had.
export function statusWord(item) {
  const status = item && typeof item.status === "string" ? item.status : "";
  return status.trim().toLowerCase().replace(/\.+$/, "");
}

export function itemDone(item) {
  return DONE_STATUSES.indexOf(statusWord(item)) !== -1;
}

export function itemHeld(item) {
  return HELD.test(statusWord(item));
}

// Source `item_key` and `stamp_item`: WHEN an item was done, filed on the issue under a
// digest of its words so the record never copies the ask twice; an open item loses its entry.
export function itemKey(item) {
  return crypto.createHash("sha256")
    .update(String((item && item.ask) || "").slice(0, CARRY_ASK))
    .digest("hex").slice(0, 16);
}

export function stampItem(issue, item, at) {
  const times = issue.done_at && typeof issue.done_at === "object" ? issue.done_at : {};
  const key = itemKey(item);
  if (itemDone(item)) {
    if (!times[key]) times[key] = at || null;
  } else {
    delete times[key];
  }
  if (Object.keys(times).length) issue.done_at = times;
  else delete issue.done_at;
}

// Source `INJECTED` and the two short-message exceptions (`opens_issue`).
const INJECTED = /^\s*(?:Base directory for this skill|Caveat:|This session is being continued|Another Claude session sent a message|Stop hook feedback|\d+ background agents? (?:was|were) stopped|\[Cross-session (?:idle|delivery) notice\]|<(?:[a-z-]+-message|system-reminder|task-notification)\b)/i;
const SLASH_COMMAND = /^\s*\/[A-Za-z][\w:.-]*(?=\s|$)/;
const PICK_UP_REQUEST = /^\s*(?:please\s+|can\s+you\s+|could\s+you\s+|let'?s\s+)?(?:pick\s+up|continue|resume|carry\s+on)\b[^.!?]*\b(?:hand-?\s?off|where\s+we\s+left\s+off)\b/i;

// A TRACKING REQUEST IS WORK, however short. Measured 2026-12-12: "can we add all remaining
// items to the work list?" is ten words, so the twelve-word rule opened no issue for it and
// the list it asked for had nowhere to go; the session could describe the work and not
// record it. The source had no such message to weigh, because its checklist was per-session
// rather than per-issue. Nothing else moves: the word must name the list, the items or the
// queue, so "add it" and "show me" still open nothing.
const TRACK_REQUEST = /^\s*(?:please\s+|can\s+you\s+|can\s+we\s+|could\s+you\s+|would\s+you\s+|let'?s\s+)?(?:add|put|record|track|list|keep|show)\b[^.!?]*\b(?:work\s*-?\s*list|worklist|list|items?|asks|queue)\b/i;

// Source `peer_request` / `peer_sender` for this host's transport: a tmux `agent-say`
// message arrives as `[agent-msg from=NAME ...]`. That is a structured sender, which is what
// `repeat_of` needs; the source's other peer fields (delivery id, pointer) are absent.
// Source `peer_request` / `repeat_of`: the peer transport's own header. `agent-say` writes
// `[agent-msg from=NAME ...]`, and for a task reply it appends ` re=<session8>/iN`
// (`re_mark`, agent-say:2180-2190). THAT POINTER IS THE IDENTITY A REPEAT CAN BE FOLDED ON:
// the same `re:` names the issue the reply belongs to, so a redelivery is recognisable by
// something other than its prose. A delivery id of its own is still absent; the pointer is not.
export function peerFrom(text) {
  const line = /^\s*\[agent-msg\s+from=([^\s\]]+)([^\]]*)\]/i.exec(String(text || ""));
  if (!line) return null;
  const re = /(?:^|\s)re=([0-9a-f]{8}\/i[0-9]{1,4})(?:\s|$)/i.exec(line[2] || "");
  const out = { from: line[1] };
  if (re) out.re = re[1].toLowerCase();
  return out;
}

// What a peer actually said, for a row the user reads. The transport's header, and the sentence
// that says how to answer, are instructions to the session and were shown as if they were the
// ask. That sentence is found by the COMMAND it ends with: its wording has already changed once
// and broke the source's pattern. A long message arrives as a pointer, which is kept as one.
export function peerWords(text) {
  const raw = String(text || "");
  const peer = peerFrom(raw);
  if (!peer) return raw;
  const body = raw.replace(/^\s*\[agent-msg\b[^\]]*\]\s*/i, "")
    .replace(/[^.!?\n]*\bagent-say (?!show\b)(?:[^\s"]+ ){1,4}"(?:<|&lt;)[^"]{1,40}"\s*/, "").trim();
  const pointer = /\bagent-say show ([0-9]+-[0-9]+)\b/.exec(body);
  return pointer && body.length < 160
    ? "Message from " + peer.from + ", not read yet (agent-say show " + pointer[1] + ")"
    : "From " + peer.from + ": " + body;
}

// The rows an order names, `Issue: i5 items 2, 3` at the start of a line, or null. Counted from 1
// in the list as it is shown, which is the only numbering the session has in front of it.
export function orderRows(prompt, ledger) {
  const line = /^Issue:[ \t]*(i[0-9]{1,9})(?:[ \t]+items?[ \t]+(none|[0-9][0-9, \t]*(?:and[ \t]+[0-9]+)?))?[ \t]*$/im
    .exec(String(prompt || ""));
  const issue = line && ((ledger && ledger.issues) || []).find((row) => row && row.id === line[1]);
  if (!issue) return null;
  const shown = openRows(issue);
  // Null when the order names the whole issue; empty for `items none`, or numbers that match no row.
  const items = !line[2] ? null : (line[2].match(/[0-9]+/g) || [])
    .map((number) => shown[Number(number) - 1]).filter(Boolean).map(itemKey);
  return { issue: issue.id, items: items };
}

export function isInjected(text) {
  return INJECTED.test(String(text || ""));
}

// agent-say's own notice that a peer ended its turn without answering. It asks for nothing.
const NO_REPLY = /^\s*\[agent-msg\s[^\]]*\]\s*\(no reply\)\s+\S+ finished the turn\b/i;

// Whether this message opens an issue: every message the user typed does, however short. "then
// you had better move them over to the handoff" is ten words, and the twelve-word rule that used
// to stand here left it with no row at all (reported 2026-12-27).
export function opensIssue(prompt) {
  const text = String(prompt || "");
  if (NO_REPLY.test(text)) return false;
  // Source `peer_request`: a peer's request is an ask even when it looks injected.
  if (peerFrom(text)) return true;
  return Boolean(text.trim()) && !isInjected(text);
}

// Whether an issue came from another session (a peer, or the parent that spawned this child).
// Its message itself is no evidence of undone work, and an order is finished when its agents are.
export function fromAgent(issue) {
  return Boolean(issue && (issue.peer || issue.child));
}

// Whether the message gets the full checklist text. A short one is almost always one ask, so it
// gets `briefLine`, unless it is a slash command, a pick-up or a request to track something.
export function wantsChecklist(prompt) {
  const text = String(prompt || "");
  return Boolean(peerFrom(text)) || text.trim().split(/\s+/).filter(Boolean).length >= CHECKLIST_MIN_WORDS ||
    SLASH_COMMAND.test(text) || PICK_UP_REQUEST.test(text) || TRACK_REQUEST.test(text);
}

// An item still owed. The fallback is the message itself, never evidence of undone work
// (source `session_items` + `judge_issue`). A spawn row is the port's own P16 mechanism and
// keeps its state; every other row is finished by its status word.
export function itemOpen(item) {
  if (!item || typeof item !== "object") return false;
  if (item.fallback === true) return false;
  if (item.channel === "spawn") return String(item.state || "") === "open";
  if (typeof item.status === "string") return !itemDone(item);
  // A row written before status words landed carries `state`; read it the old way rather
  // than treat an empty status as open forever.
  return String(item.state || "open") === "open";
}

// An open item that can be worked now: the user holds no part of it back.
export function itemOwed(item) {
  return itemOpen(item) && !itemHeld(item);
}

// Whether all that is left of an issue is work the user holds.
export function onlyHeld(issue) {
  const items = ((issue && issue.items) || []).filter((item) => item && !item.channel);
  return items.some(itemHeld) && !items.some(itemOwed);
}

// When the hold on a row was last set or lifted. `staleHold` reads it.
function markHold(item, status, at) {
  if (itemHeld(item) !== itemHeld({ status: status })) item.hold_at = at || null;
}

// Every list this session wrote is read again at each turn end and prompt (`opts.written` is the
// file's time), and an old one still says `open` for a row held since, or `held` for one freed
// since. A copy read again sets or lifts a hold only when it is newer than the last such change.
// A row left as the file had it before (`opts.last`) is no word either, whatever tool wrote the file:
// the session ticked another row, and the hold was set in another message's list meanwhile. A restart
// forgets `opts.last`, so the hold takes the time of the file that was read again.
function staleHold(item, row, opts) {
  if (itemDone(row) || itemHeld(item) === itemHeld(row)) return false;
  if ((opts.last || []).some((old) => old.ask === row.ask && old.status === row.status &&
      (old.issue || "") === (row.issue || ""))) {
    if (Date.parse(item.hold_at) < opts.written) item.hold_at = new Date(opts.written).toISOString();
    return true;
  }
  if (opts.written === undefined) return false;
  const since = Date.parse(item.hold_at);
  const written = Math.floor(opts.written);
  return itemHeld(item) ? !(since < written) : since >= written;
}

// After a write was absorbed: a copy that `staleHold` left aside gets the record's status, or the
// file, newer than the hold now, would lift it when it is read again. True when one was changed.
export function syncHolds(ledger, issueID, file) {
  let changed = false;
  for (const row of file.items.concat(file.carried)) {
    if (row.session && row.session !== ledger.sessionID) continue;
    const id = file.items.indexOf(row) !== -1 ? issueID : row.issue;
    const issue = (ledger.issues || []).find((entry) => entry && entry.id === id);
    const item = ((issue && issue.items) || []).find((entry) => !entry.channel && entry.ask === row.ask);
    if (!item || itemDone(item) || itemDone(row) || itemHeld(item) === itemHeld(row)) continue;
    row.status = item.status;
    changed = true;
  }
  return changed;
}

export function issueOpen(issue) {
  return Boolean(issue) && issue.state === "open" &&
    (issue.items || []).some(itemOpen);
}

// The id as the source spells it: `i12`. A session may write the file's own name
// (`<session>.i12`), which is the same issue, so the prefix is dropped rather than a
// different issue being invented.
export function bareID(value) {
  const text = String(value || "");
  const match = /^(?:.*\.)?(i[0-9]{1,9})$/.exec(text);
  return match ? match[1] : text;
}

export function askCut(text) {
  return String(text || "").replace(/\s+/g, " ").trim().slice(0, CARRY_ASK).trim();
}

export function pathFor(root, sessionID, issueID) {
  const safe = String(sessionID || "unknown").replace(/[^A-Za-z0-9._-]/g, "_");
  const id = String(issueID || "i1").replace(/[^A-Za-z0-9._-]/g, "_");
  return joinPath(root, safe + "." + id + ".json");
}

// A path join without importing `node:path`, so the module is testable on its own terms.
function joinPath(root, ...parts) {
  return String(root || "").replace(/\/+$/, "") + "/" + parts.join("/");
}

// The file as written at the prompt: this message's issue, its ask, its title (empty until
// the session names it) and the rows it must carry.
export function openFile(issueID, prompt, carried) {
  return {
    version: 1,
    issue: issueID,
    prompt: askCut(prompt),
    title: "",
    items: [],
    carried: carried || [],
  };
}

// A file read back, or null. A malformed checklist is dropped rather than thrown: a
// bookkeeping file that wedges a turn is worse than the defect.
export function readFile(text) {
  let data = null;
  try {
    data = JSON.parse(text);
  } catch (error) {
    return null;
  }
  if (!data || typeof data !== "object" || Array.isArray(data)) return null;
  const out = {
    issue: typeof data.issue === "string" ? bareID(data.issue) : "",
    prompt: askCut(data.prompt),
    title: askCut(data.title),
    items: [],
    carried: [],
    titles: {},
  };
  const items = Array.isArray(data.items) ? data.items : [];
  for (const item of items) {
    if (!item || typeof item !== "object") continue;
    const ask = askCut(item.ask);
    if (!ask) continue;
    out.items.push({
      ask: ask,
      status: String(item.status || "open").trim().toLowerCase() || "open",
      issue: typeof item.issue === "string" ? bareID(item.issue) : null,
      fallback: item.fallback === true,
      // Where a loaded row came from (`owf handoff load`), which is how a second load knows it.
      from: typeof item.from === "string" ? item.from.slice(0, CARRY_ASK) : null,
    });
  }
  const carried = Array.isArray(data.carried) ? data.carried : [];
  for (const row of carried) {
    if (!row || typeof row !== "object") continue;
    const ask = askCut(row.ask);
    if (!ask) continue;
    out.carried.push({
      ask: ask,
      status: String(row.status || "open").trim().toLowerCase() || "open",
      issue: typeof row.issue === "string" ? bareID(row.issue) : null,
      session: typeof row.session === "string" ? row.session : null,
    });
  }
  if (data.titles && typeof data.titles === "object" && !Array.isArray(data.titles)) {
    for (const key of Object.keys(data.titles)) {
      if (!/^i[0-9]{1,9}$/.test(key)) continue;
      const title = askCut(data.titles[key]).slice(0, TITLE_MAX).trim();
      if (title) out.titles[key] = title;
    }
  }
  return out;
}

// Absorb one checklist onto its issue (source `absorb_items`). Replacing the session rows
// rather than merging is the source's rule: the file is the live view of that issue,
// statuses included, and a merge would resurrect a row the session struck. An empty list
// keeps what is there; a row tagged with another issue's id is this message's row that
// continues it, kept here with `continues` and never moved (source 1.88.0's measured fold
// was the defect).
export function absorbFile(ledger, issueID, file, options) {
  const opts = options || {};
  if (!ledger || !issueID || !file) return false;
  const issue = (ledger.issues || []).find((row) => row && row.id === issueID);
  if (!issue) return false;
  const known = new Set((ledger.issues || []).map((row) => row && row.id));
  const fallbacks = new Set((issue.items || [])
    .filter((item) => item.fallback === true).map((item) => item.ask));
  let changed = false;
  if (file.title && file.title !== issue.title) {
    issue.title = file.title.slice(0, TITLE_MAX).trim();
    changed = true;
  }
  if (file.items.length) {
    // NEW WORK APPENDS; IT NEVER REPLACES (user direction, 2026-12-13). The source rebuilt the
    // issue from the file, so a message whose file omitted an open row erased it from the
    // record, and the row came back only if some other file still named it. Every existing row
    // is kept, the file's word wins for a row it names, and rows it adds go on the end. A
    // kickback is the one case that may replace, and it arrives as a new issue, not as a file.
    const all = (issue.items || []).filter((item) => item.channel);
    const byAsk = new Map();
    // The message's own row is a pointer, not work: it leaves when the file carries a row of
    // its own. Every other existing row stays (see the note above).
    const fileHasWork = file.items.some((row) => row.fallback !== true);
    for (const item of (issue.items || [])) {
      if (item.channel) continue;
      if (fileHasWork && item.fallback === true) continue;
      all.push(item);
      byAsk.set(String(item.ask || "").trim(), item);
    }
    for (const row of file.items) {
      const key = String(row.ask || "").trim();
      const prior = byAsk.get(key);
      if (prior) {
        // On a closed issue an unfinished status for a finished row is older than the mark
        // that finished it, so it is not taken.
        const older = issue.state === "closed" && itemDone(prior) && !itemDone(row);
        if (prior.status !== row.status && !older && !staleHold(prior, row, opts)) {
          markHold(prior, row.status, opts.at);
          prior.status = row.status;
          changed = true;
        }
        stampItem(issue, prior, opts.at);
        continue;
      }
      const entry = { ask: row.ask, status: row.status };
      if (row.from) entry.from = row.from;
      if (itemHeld(entry)) entry.hold_at = opts.at || null;
      if (row.fallback === true && fallbacks.has(row.ask)) entry.fallback = true;
      if (row.issue && row.issue !== issueID && known.has(row.issue)) {
        entry.continues = row.issue;
      }
      all.push(entry);
      byAsk.set(key, entry);
      stampItem(issue, entry, opts.at);
    }
    issue.items = all;
    changed = true;
    // A CLOSED ISSUE WHOSE LIST GAINS OPEN WORK IS REOPENED (source `absorb_items`, a46518fc).
    // The display and the loop read open issues only, so work added to a list whose earlier
    // rows had all finished was recorded and never shown again. A fallback is not new work.
    if (issue.state === "closed" && all.some((item) => !item.channel &&
        item.fallback !== true && !itemDone(item))) {
      issue.state = "open";
      delete issue.closed_at;
    }
  }
  if (absorbCarried(ledger, file.carried, opts)) changed = true;
  if (absorbTitles(ledger, file.titles)) changed = true;
  if (changed) {
    issue.updated = opts.at || issue.updated;
    ledger.updated = opts.at || ledger.updated;
  }
  return changed;
}

// A carried row's status lands on the issue it names (source `absorb_carried`). Any change
// among unfinished words is a move the session made (`open` to `blocked`), and a finished
// word, or any word on an unfinished item, closes it. A row from another session is written
// back into that session's own ledger, never this one.
export function absorbCarried(ledger, rows, opts) {
  let changed = false;
  for (const row of (Array.isArray(rows) ? rows : [])) {
    if (row.session && row.session !== ledger.sessionID) continue;
    const issue = (ledger.issues || []).find((item) => item && item.id === row.issue);
    if (!issue || issue.state === "closed") continue;
    // A message held only by its fallback is carried as `tracked`. This is the only way a later
    // turn can close it, so any other word lands; an unfinished one makes it the session's row.
    const item = (issue.items || []).find((entry) => !entry.channel &&
      !(entry.fallback === true && statusWord(row) === TRACKED) && entry.ask === row.ask &&
      statusWord(entry) !== statusWord(row) &&
      (itemDone(row) || !itemDone(entry)));
    if (!item || staleHold(item, row, opts)) continue;
    if (item.fallback === true && !itemDone(row)) delete item.fallback;
    markHold(item, row.status, opts.at);
    item.status = row.status;
    stampItem(issue, item, opts.at);
    issue.updated = opts.at || issue.updated;
    changed = true;
  }
  return changed;
}

// The carried rows that belong to OTHER sessions, grouped by their own session id. A row
// with no session is this turn's own. `absorbCarried` skips foreign rows so this ledger is
// never written with them; the caller loads each named ledger and calls `absorbCarried`
// there, which is what "written back into that session's own ledger" means.
export function foreignCarried(rows, sessionID) {
  const out = {};
  for (const row of (Array.isArray(rows) ? rows : [])) {
    if (!row || !row.session || row.session === sessionID) continue;
    if (!out[row.session]) out[row.session] = [];
    out[row.session].push(row);
  }
  return out;
}

// Titles land on the OPEN, UNTITLED issue they name, cut to `TITLE_MAX` (source
// `absorb_titles` + `plain_text`).
export function absorbTitles(ledger, titles) {
  let changed = false;
  for (const key of Object.keys(titles || {})) {
    const issue = (ledger.issues || []).find((item) => item && item.id === key);
    if (!issue || issue.state === "closed" || issue.title) continue;
    issue.title = titles[key].slice(0, TITLE_MAX).trim();
    changed = true;
  }
  return changed;
}

// The rows this message carries: this session's still-open session items, newest issue first,
// then the messages held only by their fallback, so short ones cannot crowd work out of the limit.
// Channel-only debt is not carried: it is the plugin's own and the session cannot act on it.
export function carry(ledger, options) {
  const opts = options || {};
  const limit = Number(opts.max) > 0 ? Number(opts.max) : MAX_CARRIED;
  const rows = [];
  const tracked = [];
  const issues = (ledger && ledger.issues) || [];
  for (let index = issues.length - 1; index >= 0; index -= 1) {
    const issue = issues[index];
    if (!issue || issue.state !== "open" || issue.id === opts.skip) continue;
    for (const item of issue.items || []) {
      if (item.channel) continue;
      // A fallback row is the message itself, and when the session never itemized it that
      // message is still the user's ask. It is tracked, not evidence of undone work, and
      // omitting it was how a real ask disappeared from the list (i33, measured 2026-12-12).
      if (item.fallback === true) {
        if (itemDone(item) || !item.ask) continue;
      } else if (!itemOpen(item)) {
        continue;
      }
      (item.fallback === true ? tracked : rows).push({
        issue: issue.id, ask: item.ask,
        status: item.fallback === true ? TRACKED : (statusWord(item) || "open"),
        title: issue.title });
    }
  }
  return rows.concat(tracked).slice(0, limit);
}

// One row per open issue that has something to show, for the project index. Written at the
// prompt and at every absorb, so another session reads what this one can see. The source's
// shape is `{sessions: {sid: {file, open: [...]}}}`.
// The text of the index, never over `cap` bytes: `readKept` takes a longer one for damaged, and an index
// that grew past it was set aside and built again at every prompt. The oldest sessions lose the items
// under their issues first, then their rows; the session `own` comes last. Null when even that is too long.
export function indexText(index, own, cap) {
  const age = (row) => Date.parse((row || {}).updated) || 0;
  const ids = Object.keys(index.sessions).filter((id) => id !== own).sort((a, b) =>
    age(index.sessions[a]) - age(index.sessions[b]));
  if (index.sessions[own]) ids.push(own);
  const written = (short, gone) => {
    const sessions = {};
    // In the index's own order, which is the order the rows are read in.
    const at = new Map(ids.map((id, place) => [id, place]));
    for (const id of Object.keys(index.sessions)) {
      const row = index.sessions[id];
      if (at.get(id) < gone) continue;
      sessions[id] = at.get(id) >= short ? row : Object.assign({}, row, {
        open: (row && Array.isArray(row.open) ? row.open : []).map((issue) => Object.assign({}, issue, { items: [] })) });
    }
    return JSON.stringify(Object.assign({}, index, { sessions }), null, 2) + "\n";
  };
  const fits = (text) => Buffer.byteLength(text) <= cap;
  const whole = written(0, 0);
  if (fits(whole)) return whole;
  // The smallest number that fits, found by halves.
  const least = (make) => {
    let low = 0;
    let high = ids.length;
    while (low < high) {
      const mid = (low + high) >> 1;
      if (fits(make(mid))) high = mid;
      else low = mid + 1;
    }
    return make(low);
  };
  const short = least((count) => written(count, 0));
  if (fits(short)) return short;
  const last = least((count) => written(ids.length, Math.min(count, ids.length - 1)));
  return fits(last) ? last : null;
}

export function indexRows(ledger, at, sessionID) {
  const issues = ((ledger && ledger.issues) || []).filter((issue) => issue && issue.state === "open");
  return {
    updated: at || null,
    file: (sessionID || (ledger && ledger.sessionID) || "") + ".json",
    open: issues.map((issue) => {
      const items = (issue.items || []).filter((item) => !item.channel &&
        item.fallback !== true);
      // A user's message the session never split is still owed. Counted as zero, it was gone
      // from the project's record once its session ended.
      const open = items.length || fromAgent(issue) ? items.filter((item) => itemOpen(item))
        : (issue.items || []).filter((item) => item.fallback === true && item.ask && !itemDone(item));
      const running = (issue.agents || []).filter((agent) => agent &&
        agent.state === "running");
      return {
        id: issue.id,
        title: issue.title || "",
        ask: askCut(issue.prompt || issue.ask).slice(0, 120),
        state: issue.state,
        items_open: open.filter((item) => !itemHeld(item)).length,
        agents_running: running.length,
        items: open.slice(0, DISPLAY_MAX).map((item) => ({
          ask: item.ask, status: item.fallback === true ? TRACKED : item.status || "open",
        })),
      };
    }),
  };
}

// Source `restore_carried`: a session's write that drops the carried rows is repaired before
// the file is read, because the rows are the only way an earlier issue's item can still be
// finished. The measured defect: a turn rewrote its list and an earlier issue's item had no
// path back. Returns the file unchanged when it already carries rows or there are none to
// offer.
export function restoreCarried(file, rows) {
  if (!file || !Array.isArray(rows) || !rows.length) return file;
  if (Array.isArray(file.carried) && file.carried.length) return file;
  file.carried = rows.map((row) => ({
    issue: row.issue,
    ask: row.ask,
    status: row.status || "open",
  }));
  return file;
}

// The file the session writes is also the list it shows, so a finished row is dropped from
// the file once the plugin has absorbed it. The issue record keeps the row: the file is the
// live view, the record is the close-out.
export function pruneFile(file) {
  if (!file || !Array.isArray(file.items)) return file;
  const kept = file.items.filter((item) => !itemDone(item));
  if (kept.length === file.items.length) return file;
  return Object.assign({}, file, { items: kept });
}

// Source `untitled_issues`: the open issues with no title, so the turn can name them once.
// The source also excludes an issue judged `open`/`closed`/`tracked`; without `judge_issue`
// here, an issue with no written rows is the case that cannot be shown, and it is skipped so
// the line does not ask for a title on every bare message.
export function untitledIssues(ledger, skip) {
  return ((ledger && ledger.issues) || []).filter((issue) => issue &&
    issue.state === "open" && issue.id !== skip && !issue.title &&
    (issue.items || []).some((item) => !item.channel && item.fallback !== true)
  ).map((issue) => issue.id);
}

// Source `_note_key`: one intention's identity, case and trailing punctuation aside.
export function noteKey(text) {
  return String(text || "").toLowerCase().split(/\s+/).filter(Boolean).join(" ")
    .replace(/[.,;:!]+$/, "");
}

// Source `carry_only_checklist`: a message that opens no list of its own still gets the
// carried rows, with `items` empty and no ask-splitting asked of it. The turn that receives
// a hand-back is this one, so it must be able to mark an earlier item without the message
// itself becoming work.
export function carryFile(carried) {
  return { version: 1, issue: "", prompt: "", title: "", items: [], carried: carried || [] };
}

// "2 still-open item(s)", "2 still-open and 1 held item(s)" or "1 held item(s)".
function countWords(open, held) {
  const parts = open || !held ? [open + " still-open"] : [];
  if (held) parts.push(held + " held");
  return parts.join(" and ") + " item(s)";
}

export function carryLine(filePath, open, held) {
  return "Asks checklist for this message: " + filePath + ". It carries " + countWords(open, held) +
    " from this session's earlier issues and opens none of its own. " +
    "Mark one done, answered or dropped when this turn finishes it, and leave the rest.";
}

// Source `late_marks`, second half: the file's OWN rows, FORWARD ONLY and only onto what is
// already there. A list written after its turn ended may hold a finished status for an item
// the ledger still has open, and nothing reads a list again after its own turn. An item
// already finished is never touched (a stale list cannot reopen it), an unfinished status is
// ignored (a list cannot hold an item open either) unless it sets or lifts a hold, nothing is
// appended, and a closed issue is never written. The source's measured defect: i31's and i33's
// asks were marked done in their own files after their Stops, and the ledger kept both issues open
// over finished work.
export function lateItems(ledger, issueID, rows, options) {
  const opts = options || {};
  const issue = (ledger.issues || []).find((row) => row && row.id === issueID);
  if (!issue || issue.state === "closed") return 0;
  let landed = 0;
  for (const row of (Array.isArray(rows) ? rows : [])) {
    if (!row || !(itemDone(row) || opts.written !== undefined)) continue;
    const want = String(row.status || "").trim().slice(0, 40);
    for (const item of issue.items || []) {
      if (!item || item.channel || item.fallback === true || itemDone(item)) continue;
      if (String(item.ask || "").slice(0, CARRY_ASK) !==
          String(row.ask || "").slice(0, CARRY_ASK)) continue;
      if (!itemDone(row) && itemHeld(row) === itemHeld(item) || staleHold(item, row, opts)) continue;
      markHold(item, want, opts.at);
      item.status = want;
      stampItem(issue, item, opts.at);
      landed += 1;
    }
  }
  if (landed) issue.updated = opts.at || issue.updated;
  return landed;
}

// Source `late_marks`: every list this session wrote is read at the submit. A carried row
// names its own issue and lands through `absorb_carried`; the file's own rows land through
// `lateItems`. `files` are parsed `readFile` results.
export function lateMarks(ledger, files, options) {
  const opts = options || {};
  let landed = 0;
  for (const file of files || []) {
    if (!file) continue;
    if (!file.issue) {
      if (absorbCarried(ledger, file.carried, opts)) landed += 1;
      continue;
    }
    if (absorbCarried(ledger, file.carried, opts)) landed += 1;
    if (lateItems(ledger, file.issue, file.items, opts)) landed += 1;
    if (absorbTitles(ledger, file.titles)) landed += 1;
  }
  return landed;
}

// THE PORT'S OWN NET, named for the defect it prevents. The source absorbs a message's list
// at its Stop and has no second reader for a list the Stop never reached. This host can miss
// that read twice: a plugin reload leaves `live` empty, and a message sent while a turn is
// still running moves the live turn on to the newer message, so the earlier turn's Stop reads
// the newer file. Measured in this repository on 2026-12-12: the files of i24, i25, i26, i28
// and i30 held the session's rows while their issues held only the fallback, and the project
// index said `items_open: 0`.
//
// A file whose issue has NO session-written row is the primary record of that issue, so it is
// absorbed whole (the same call the write and the Stop make). Every other file takes only the
// forward marks: its finished rows were dropped from it when it was pruned, so absorbing it
// whole would erase the record's own close-out. A closed issue is never written.
// THE POINTER ROW IS NOT WORK. A pick-up instruction opens its issue so the handoff's rows
// have a checklist to land in (source `opens_issue`, wf-task-tag:3489-3497); once those rows
// arrive, the pointer that brought them has done its job. Measured 2026-12-12: `i1` kept
// "continue from the last handoff" open for the rest of a session, duplicating every row it
// pointed at. The close happens on the landing, where both facts are in hand.
export function closePointer(issue, at) {
  if (!issue) return false;
  const items = issue.items || [];
  const real = items.some((item) => item && item.fallback !== true && !item.channel
    && !itemDone(item));
  const pointer = items.find((item) => item && item.fallback === true && !itemDone(item));
  if (!real || !pointer) return false;
  pointer.status = "done";
  issue.updated = at || issue.updated;
  return true;
}

export function landFile(ledger, issueID, file, options) {
  if (!ledger || !file) return false;
  if (!issueID) return lateMarks(ledger, [file], options) > 0;
  const issue = (ledger.issues || []).find((row) => row && row.id === issueID);
  if (!issue || issue.state === "closed") return false;
  const written = (issue.items || []).some((item) => item && !item.channel &&
    item.fallback !== true);
  const changed = written ? lateMarks(ledger, [file], options) > 0
    : absorbFile(ledger, issueID, file, options);
  closePointer(issue, options && options.at);
  return changed;
}

// Source `related_issue`: an open issue in another session of this project whose ask is the
// same, by the note key being equal or one contained in the other, and at least twelve words
// long so a repeated slash command is not mistaken for the same ask.
// A row is stale when the issue file changed after the index last wrote it, or after the row
// itself was written. `updated` may be an ISO string or a number; a row with no stamp is stale.
export function staleRow(updated, fileMtime, indexUpdated) {
  const parse = (value) => {
    if (typeof value === "number") return value;
    const t = Date.parse(String(value || ""));
    return Number.isFinite(t) ? t : 0;
  };
  const rowAt = parse(updated);
  if (!rowAt) return true;
  const seen = Math.max(rowAt, parse(indexUpdated) || 0);
  return Number(fileMtime) > seen;
}

//
// Both ids reach the model on the work list, and a clone can bring the index: an "id" there can be a
// sentence that reads as an order.
export function relatedIssue(index, sessionID, ask) {
  const key = noteKey(ask);
  if (key.split(" ").length < CHECKLIST_MIN_WORDS) return null;
  const sessions = (index && index.sessions) || {};
  const ids = Object.keys(sessions).filter((id) => id !== sessionID && /^ses_[A-Za-z0-9]{1,40}$/.test(id)).reverse();
  for (const id of ids) {
    for (const row of (sessions[id].open || []).slice().reverse()) {
      if (!/^i\d{1,9}$/.test(row.id)) continue;
      const other = noteKey(row.ask || "");
      const short = key.length <= other.length ? key : other;
      const long = short === key ? other : key;
      if (short.split(" ").length >= CHECKLIST_MIN_WORDS && long.indexOf(short) !== -1) {
        return { session: id, issue: row.id };
      }
    }
  }
  return null;
}

// Source `ask_words`: the open issue's own words, for a chooser or a page that must not
// re-ask what the user just said. Returns "" when there is nothing open.
export function askWords(ledger, issueID) {
  const issue = (ledger.issues || []).find((row) => row && row.id === issueID) ||
    (ledger.issues || []).find((row) => row && row.state === "open");
  // The issue stores the user's words in `ask` (`openIssue` cuts them there); `prompt` is not
  // a field on the record. Reading `prompt` returned "" for every issue, so the note that
  // should carry the user's own words carried nothing.
  // What the user holds is not handed out as his words.
  if (!issue || onlyHeld(issue)) return "";
  const held = (issue.items || []).filter(itemHeld).map((item) => item.ask);
  return askCut(issue.ask || issue.prompt || "") +
    (held.length ? " (held until he says go: " + held.join("; ") + ")" : "");
}

// How the checklist file is filled in and shown. The same words for every message, so the
// plugin publishes them once under their own key instead of with each message's path.
export const ASKS_RULES =
  "Write the asks checklist in a tool call of its own before any other tool call. It holds " +
  "{\"issue\", \"prompt\", \"title\", \"items\", \"carried\"}, and its \"items\" " +
  "start empty. Each separate ask is one item, {\"ask\": <the ask>, \"status\": " +
  "\"open\"}. Give the issue a short \"title\" of a few words. A finished item is " +
  "\"done\", or \"answered\" when the work was answering it; one the user withdrew " +
  "or sent by mistake is \"dropped\". An open-ended instruction with no finish " +
  "condition is \"standing\". Work the user said to wait with is \"held\"; set it back to " +
  "\"open\" only when he says go for it or orders it again. Update the statuses " +
  "as the work goes, and add an ask found along the way. A subagent that holds only some rows " +
  "has a line \"Issue: <issue id> items 2, 3\" of its own in its prompt, counted from 1 in the " +
  "list as last shown, so only those rows read as its work. One with no such line holds every row " +
  "of the issue until it is back; one that works on no row has \"Issue: <issue id> items none\". " +
  "Then show that list to the user as the first text of your reply, before any " +
  "other tool call: the file is the list, so print its title and the OPEN items " +
  "with their status, and keep it in view as the rows change. A finished row is " +
  "dropped from the list once its status is written; do not print it again.";

// The sentence the turn is given. Facts about the file, never an out-of-band command: the
// display is what asks for the list, and this asks for the file. `rules: false` leaves out
// `ASKS_RULES` for a caller that publishes them separately.
export function headLine(filePath, options) {
  const opts = options || {};
  const parts = [];
  parts.push("Asks checklist for this message: " + filePath + ". Its issue is \"" +
             (opts.issue || "i1") + "\"; write it first.");
  if (opts.rules !== false) parts.push(ASKS_RULES);
  const held = (opts.carried || []).filter(itemHeld).length;
  const open = (opts.carried || []).length - held;
  if (open || held) {
    parts.push("\"carried\" holds " + countWords(open, held) + " from this " +
               "session's earlier issues, each naming its own issue id. Mark one done, " +
               "answered or dropped when this turn finishes or withdraws it and leave the " +
               "rest as they are; a carried row's status is written back onto the issue it " +
               "names.");
  }
  if (opts.carried && opts.carried.filter((row) => row.status !== TRACKED &&
      !itemHeld(row)).length >= 3) {
    // One agent for one part of the project, not for one file (user, 2026-12-29: "if it's already
    // pulling that system into context and is working with it, why give all of those a separate
    // agent? It just takes longer and you're wasting tokens").
    parts.push("With this many items open, group them by the part of the project an agent must " +
               "know (a feature, a subsystem), not by file. One agent takes a whole group, " +
               "even across files, reading that part once; a later item of that part goes to " +
               "the agent that knows it while it has room. Only groups of different parts run " +
               "as parallel subagents, each told its area and to keep out of the rest; " +
               "overlapping groups wait. Heavy shell jobs (full test suites, builds, browser " +
               "or 3D runs) take turns through one queue for the whole computer by themselves.");
  }
  if (opts.untitled && opts.untitled.length) {
    parts.push("No title yet on " + opts.untitled.join(", ") + ": give each a few words in " +
               "\"titles\": {\"<id>\": \"<title>\"}.");
  }
  return parts.join(" ");
}

// The line a short message gets in place of `headLine` and `ASKS_RULES`.
export function briefLine(filePath, issueID, open, held) {
  return "Asks checklist for this message: " + filePath + ". It is recorded as \"" + issueID +
    "\". When this turn settles it, add {\"ask\": <the ask>, \"status\": \"answered\"} (or " +
    "\"done\", \"dropped\") to \"items\"; if it asks for work, add one \"open\" item per ask, " +
    "\"held\" if he said to wait with it." +
    (open || held ? " \"carried\" holds " + countWords(open, held) + " from earlier messages: mark " +
      "the ones this turn settles." : "") +
    (held ? " Set a held one to \"open\" only on his go." : "");
}

// The one reminder a message gets when its turn ended with no status written. `reminder` is set
// to `due` at that turn's end and to `told` here, so it is said once and never holds a turn.
export function reminderLine(ledger) {
  const due = ((ledger && ledger.issues) || []).filter((issue) => issue && issue.state === "open" &&
    issue.reminder === "due" && (issue.items || []).some((item) => item.fallback === true &&
      !itemDone(item)));
  for (const issue of due) issue.reminder = "told";
  return due.length ? " No status was written for " + due.map((issue) => issue.id).join(", ") +
    ": mark it in \"carried\" if it is settled." : "";
}

// What the session is told to put in front of the user, ported from `SHOW_LIST`.
// THE DEFAULT DISPLAY, EVERY TURN (user direction, 2026-12-13): every row, one per line, in the
// reply. The sentence rides the entry so a fresh install carries it without anyone remembering;
// the render below already prints every row, so the only way to lose one is a reply that
// summarises, and this tells the model not to.
export const SHOW_LIST = ("Show the user this work list now, as the first text of your reply " +
                          "and before your next tool call. Print every row below, one row per " +
                          "line, exactly as shown: do not summarise, group, or fold any of them:\n");

// The list. `current` is this message's issue when the checklist has been written; without
// it the block carries only what is still open elsewhere and what was answered last turn.
export function render(ledger, options) {
  const opts = options || {};
  const issues = Array.isArray(ledger && ledger.issues) ? ledger.issues : [];
  const turn = Number(opts.turn) || 0;
  const current = opts.current
    ? issues.find((issue) => issue && issue.id === opts.current) : null;
  const lines = [];
  const budget = { left: DISPLAY_MAX };

  const verdicts = opts.verdicts || {};
  if (current) {
    const rows = rowsFor(current, budget);
    const status = current.state !== "open" ? "answered" : onlyHeld(current) ? "held" : "working";
    const verdict = verdicts[current.id] ? "  " + verdicts[current.id] : "";
    const see = current.see && current.see.issue
      ? "  see " + current.see.session + " " + current.see.issue : "";
    lines.push("WORK LIST  " + current.id + "  " + (current.title || askCut(current.prompt)) +
               "  " + status + verdict + see);
    for (const row of rows) lines.push("  " + row);
  }

  const carried = issues.filter((issue) => issue && issue.state === "open" &&
    (!current || issue.id !== current.id) && hasRowsFor(issue)).reverse();
  if (carried.length) {
    const blocks = [];
    for (const issue of carried) {
      const rows = rowsFor(issue, budget);
      if (!rows.length) continue;
      const verdict = verdicts[issue.id] ? "  " + verdicts[issue.id] : "";
      const block = ["  " + issue.id + "  " + (issue.title || askCut(issue.prompt)) + verdict];
      for (const row of rows) block.push("    " + row);
      blocks.push(block);
    }
    if (blocks.length) {
      lines.push("STILL OPEN FROM EARLIER MESSAGES");
      for (const block of blocks) for (const line of block) lines.push(line);
    }
  }


  const answered = issues.filter((issue) => issue && issue.state === "done" &&
    (issue.closedTurn === turn || issue.closedTurn === turn - 1));
  if (answered.length) {
    lines.push("ANSWERED");
    for (const issue of answered) {
      if (budget.left <= 0) continue;
      budget.left -= 1;
      lines.push("  " + issue.id + "  " + (issue.title || askCut(issue.ask)) + "  answered");
    }
  }

  if (!lines.length) return "";
  return SHOW_LIST + lines.join("\n");
}

function hasRowsFor(issue) {
  return (issue.items || []).some((item) => showable(item)) ||
    (issue.agents || []).length > 0;
}

// A spawned agent shown beside the rows: its type, its child id and what it did.
function agentRow(agent) {
  const parts = [agent.agent_type || "agent"];
  if (agent.agent_id) parts.push(agent.agent_id);
  if (agent.state === "returned" && agent.outcome) parts.push(agent.outcome);
  else if (agent.outcome && ["completed", "running"].indexOf(agent.outcome) === -1) {
    parts.push("did not hand back");
  }
  return parts.join(" ");
}

function showable(item) {
  if (!item || typeof item !== "object") return false;
  if (item.channel === "spawn") {
    return item.state === "open" || Boolean(item.outcome);
  }
  if (item.channel) return Boolean(item.ask) && !itemDone(item);
  if (item.fallback === true) return Boolean(item.ask) && !itemDone(item);
  return Boolean(item.ask);
}

// EVERY OPEN ROW SHOWS, ALWAYS (user direction, 2026-12-13). No folding, no cap: the list is
// the confirmation that the whole workload was read, and a row hidden because another issue
// carries the same words is still an item the user asked for. This replaced a one-row fold
// that measured 20 rows to 16 and read as rows dropped.

function openRows(issue) {
  return (issue.items || []).filter((item) => !item.channel && item.fallback !== true &&
    !itemDone(item));
}

function rowsFor(issue, budget) {
  const out = [];
  const items = issue.items || [];
  // A session-written checklist is the work; the plugin's channel debt is the fallback and
  // is shown only when the session wrote nothing.
  // A finished row is DROPPED from the list: the list is what is left, not a history. The
  // issue record keeps the row for closure; the user's list shows open work only.
  const written = openRows(issue);
  const shown = written.length
    ? written
    : items.filter((item) => (item.channel === "spawn" && showable(item)) ||
                             (item.channel !== "spawn" &&
                              (item.state === "open" ||
                               (item.fallback === true && !itemDone(item)))));
  for (const item of shown) {
    if (budget.left <= 0) continue;
    if (!showable(item)) continue;
    budget.left -= 1;
    out.push(statusOf(item, issue) + "  " + (item.ask || ""));
  }
  for (const agent of (issue.agents || [])) {
    if (!agent || !agent.agent_id || agent.state === "returned") continue;
    if (budget.left <= 0) continue;
    budget.left -= 1;
    out.push((agent.state || "running") + "  " + agentRow(agent));
  }
  return out;
}

// Ported from `shown_status` and `working_label`: an open row says who holds it, and any
// finished row keeps the word the session wrote.
// Source `working_label` (wf-task-tag:2270-2304): `working (<agent type>, ...)` for an issue an
// agent is RUNNING on, or "". DISPLAY ONLY, never written into a row's status. `item` asks for
// one row's label: only the agents that hold that row; an agent whose spawn named no items
// holds every row, which is the per-issue label.
export function workingLabel(issue, item) {
  if (!issue) return "";
  const agents = Array.isArray(issue.agents) ? issue.agents : [];
  const have = new Set((issue.items || []).map((row) => itemKey(row)));
  const want = item ? itemKey(item) : null;
  const types = [];
  for (const agent of agents) {
    if (!agent || typeof agent.agent_id !== "string" || !agent.agent_id.trim()) continue;
    const type = typeof agent.agent_type === "string" && agent.agent_type.trim()
      ? agent.agent_type.trim() : "agent";
    const held = Array.isArray(agent.items)
      ? agent.items.filter((key) => typeof key === "string" && have.has(key)) : [];
    const none = Array.isArray(agent.items) && !agent.items.length;
    if (want !== null && (none || (held.length && held.indexOf(want) === -1))) continue;
    if (agent.state === "running" && types.indexOf(type) === -1) types.push(type);
  }
  return types.length ? "working (" + types.join(", ") + ")" : "";
}

// Source `shown_status` (wf-task-tag:2322-2329): the item's own words, with the working label
// in place of a bare `open`, or beside any other unfinished word.
export function shownStatus(status, label) {
  const word = String(status || "").trim() || "open";
  if (!label || itemDone({ status: word })) return word;
  return String(word).toLowerCase() === "open" ? label : word + ", " + label;
}

export function statusOf(item, issue) {
  if (item && item.agent_type && !item.ask) return item.state || "running";
  if (item.channel === "spawn") {
    if (item.state === "open") {
      if (item.outcome && item.outcome !== "completed" && item.outcome !== "running") {
        return "did not hand back";
      }
      return "running";
    }
    if (item.outcome === "completed") return "returned";
    return "did not hand back";
  }
  if (item.channel) return itemDone(item) ? "done" : (statusWord(item) || "open");
  if (item.fallback === true) return itemDone(item) ? (statusWord(item) || "done") : TRACKED;
  if (itemHeld(item)) return "held (type \"go\" to start it)";
  if (item.status === STANDING) return "standing";
  if (item.status === BLOCKED) return "blocked";
  // A row being worked KEEPS ITS WORD (user direction, 2026-12-13): `working` is a status, not
  // an absence, so the list says "working" instead of folding it back into "open". A running
  // agent's label is the source's `working (<type>)`, display only. Only a closed row leaves.
  const word = statusWord(item) || (itemDone(item) ? "done" : "open");
  return shownStatus(word, workingLabel(issue, item));
}

// ── the ASKS count ──────────────────────────────────────────────────────────────────────────
// Ported from `wf-task-tag.count_asks` (781-813), `wf-widen.section_count` (3354-3361) and
// `wf-widen.asks_line` (3364-3392).
//
// The defect: a message makes three requests and the reply answers one of them in three
// sections. Nothing compared the two counts, so the turn read as complete and the other two
// asks waited for the user to notice. The source's answer is a count on each side.
//
// THE COUNT IS EVIDENCE, NOT AUTHORITY. A stated number is preferred, an enumerated list is
// next, an ordinal marker is a floor, and anything else is one ask. An injected preamble is
// never the user's ask, so it counts as one and never fires the line.

export const WORD_NUM = { two: 2, three: 3, four: 4, five: 5 };
export const STATED_COUNT = /(^|[^\w])(two|three|four|five|\d+)\s+(?:things?|issues?|questions?|parts?|items?|points?)\b/i;
export const ORDINAL = /\b(number\s+(two|three|four|2|3|4)|second(ly)?\b|third(ly)?\b)/i;
export const ENUMERATED = /^\s{0,3}(\d+[.)]|[-*])\s+\S/gm;
export const SECTION_FAMILIES = [
  /^#{1,6}\s+\S/gm,
  /^\*\*[^*\n]{2,60}\*\*/gm,
  /^\s{0,3}\d+[.)]\s+\S/gm,
];

export function countAsks(prompt) {
  const text = String(prompt || "");
  if (isInjected(text)) return { count: 1, how: "injected preamble, not the user's ask" };
  const stated = STATED_COUNT.exec(text);
  if (stated) {
    const raw = String(stated[2]).toLowerCase();
    let n = WORD_NUM[raw];
    if (n === undefined) n = parseInt(raw, 10);
    if (n >= 2 && n <= 9) return { count: n, how: "the user stated it: " + stated[0].trim() };
  }
  const listed = (text.match(ENUMERATED) || []).length;
  if (listed >= 2) return { count: listed, how: listed + " enumerated lines" };
  if (ORDINAL.test(text)) return { count: 2, how: "ordinal marker present; a floor" };
  return { count: 1, how: "no explicit enumeration" };
}

// The best-supported section count, the MAX family, never the sum: a reply that numbers its
// sections AND bolds their labels would otherwise count twice and pass the check.
export function sectionCount(reply) {
  const text = String(reply || "");
  return SECTION_FAMILIES.reduce((best, rx) => {
    const hits = (text.match(rx) || []).length;
    return hits > best ? hits : best;
  }, 0);
}

// The ASKS line for a finished turn, or "". One heading per thing asked, each answered or
// named as not answered; the source sends it as a system message and never as a block, and
// this port says the same words in the one continuation the turn is allowed.
export function asksLine(prompt, reply) {
  const text = String(reply || "");
  if (!text.trim()) return "";
  const { count, how } = countAsks(prompt);
  if (count < 2) return "";
  const got = sectionCount(text);
  if (got >= count) return "";
  return "ASKS: the prompt made " + count + " request(s) (" + how + ") and this reply carries " +
    got + " section(s). One heading per thing asked, in the order raised; each answered, or " +
    "named as not answered.";
}
