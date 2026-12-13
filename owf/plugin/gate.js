// gate — the cheapest layer: name the channel the turn did not open, once.
//
// It never judges the reply and never scores it. It compares the docket (the senses the ask
// was tagged with, before any answer existed) against the ledger's counts. A missing
// blocking channel gets one synthetic continuation; the continuation is never gated again.
//
// `work` is jury-only: a request for a draft or a plan is work no command closes, so a zero
// touch count on that kind is not a fact. Only a docket from the user's words blocks; a
// reply's own claim does not reach this module yet.

import { appendUnused } from "./instruments.js";
//
// Budget: G2 carried the upstream 1.5% false-block budget unchanged. A gate that fires on a
// good turn costs the user a round trip, which is why the message offers the honest exit:
// open the channel, or say in one line why it does not apply.

export const SENSE_HOW = {
  sight: "read the file itself",
  hearing:
    "read the record that decided it (git log, the project's changelog or decision notes), " +
    "or ask a source outside this turn's own reasoning",
  touch: "run it and read what came back, rather than reading a description of it",
  taste:
    "enumerate the set (glob, find, ls, grep -l) before saying what is in it or missing from it",
};

function pushUnique(list, value) {
  if (value && list.indexOf(value) === -1) list.push(value);
}

// blockingSenses is the docket as the gate sees it: every sense a non-jury-only kind named.
export function blockingSenses(ask) {
  if (!ask || ask.injected) return [];
  const out = [];
  for (const hit of ask.kinds || []) {
    if (!hit.juryOnly) pushUnique(out, hit.sense);
  }
  return out;
}

// reasonFor is the source's block payload, narrowed to one sentence plus the registry
// (`wf-widen:2382-2419`). The reason is the whole deliverable: it names the channel the ask
// required and recorded zero calls for, then the instruments that were here and untouched.
// When the turn left nothing to name, the channel sentence stands alone; it is still a fact.
export function reasonFor(missing, ask, unused, counts) {
  const kinds = (ask && ask.kinds ? ask.kinds : []).map((hit) => hit.kind);
  const channels = missing.map((sense) => sense + " (" + (SENSE_HOW[sense] || "open it") + ")");
  const text =
    "A gate check, not a new request. The ask was tagged " +
    (kinds.length ? kinds.join(", ") : "with a docket") +
    ", which is closed by " +
    channels.join(" and ") +
    ". This turn recorded none of that. Before you finish, open the channel, or state in " +
    "one line why it does not apply. This is the only continuation for this turn.";
  return appendUnused(text, unused, counts);
}

// waitingOnParts is 6.5's background half, as a pure question about the messages a turn
// left behind: is a child still running? The upstream spares such a turn because a turn
// that is waiting has run nothing, and the gate would fail it by construction.
//
// Measured on v2.4.6 (F14, tests/probes/p6c_background.py): the state never occurred at a
// turn end, even with a `task` call and a slow shell in the same turn. The question is kept
// because it can only prevent a false block, and it is answered from the parts the host
// reports rather than from the tool being synchronous by reputation.
// A shell call that moves to the background is a `completed` tool part. MEASURED
// 2026-12-12 (F43, tests/probes/p43_background_pid.py): the detached PID is
// `state.metadata.pid` with `metadata.status: "running"`, the human-readable line is in
// `state.content[].text`, and `state.output` is EMPTY. The gate read `output` only, so the
// skip never fired; the metadata is read first now, and the two text shapes are fallbacks
// for a host that reports them instead. The host's concurrent-process limit is unmeasured,
// so this skip can only subtract a judgment.
const BACKGROUND_PID = /^\s*PID: (\d+)\s*$/m;

function pidAlive(pid) {
  const id = Number(pid);
  if (!Number.isInteger(id) || id <= 0) return false;
  try {
    process.kill(id, 0);
    return true;
  } catch (error) {
    return Boolean(error && error.code === "EPERM");
  }
}

function backgroundPid(state) {
  const metadata = (state && state.metadata) || {};
  if (Number.isInteger(metadata.pid) && metadata.pid > 0) return metadata.pid;
  const output = String((state && state.output) || "");
  const match = BACKGROUND_PID.exec(output);
  if (match) return match[1];
  const content = state && Array.isArray(state.content) ? state.content : [];
  for (const piece of content) {
    if (!piece || typeof piece.text !== "string") continue;
    const hit = BACKGROUND_PID.exec(piece.text);
    if (hit) return hit[1];
  }
  return null;
}

export function waitingOnParts(messages) {
  for (const message of messages || []) {
    for (const part of message.content || []) {
      if (!part || part.type !== "tool") continue;
      if (part.name === "subagent" || part.name === "task") {
        if (part.state && part.state.status === "running") return true;
        continue;
      }
      if (part.name !== "shell") continue;
      const pid = backgroundPid(part.state);
      if (pid && pidAlive(pid)) return true;
    }
  }
  return false;
}

// planCheck is the pre-work gate for a `work` ask: the sense docket is empty there, yet the
// work list has sent a plan turn, so the plan is the thing this turn end can judge. Empty
// means the plan passes; a string is the one continuation's reason.
const PLAN_STOP = new Set(["the", "and", "for", "that", "this", "with", "from", "into",
  "not", "are", "its", "all", "you", "your", "row", "work", "user", "asked", "make", "right",
  "away", "ordinary"]);

export function planCheck(plan, row) {
  const text = String(plan || "").trim();
  // AN UNREADABLE REPLY IS NOT A FAILED PLAN. The final assistant message can land after
  // `session.execution.succeeded`: measured live on 2026-12-12, every plan turn was rejected
  // with "no plan" while the plan existed, and a 500 ms retry did not close the gap. Blocking
  // on absence is a false block; the plan check can only judge text it can read.
  if (!text) return "";
  const tokens = [];
  for (const word of String(row || "").toLowerCase().match(/[a-z0-9_]{3,}/g) || []) {
    if (!PLAN_STOP.has(word) && tokens.indexOf(word) === -1) tokens.push(word);
  }
  const body = text.toLowerCase();
  const named = tokens.filter((word) => body.indexOf(word) !== -1);
  if (!tokens.length || named.length < Math.min(2, tokens.length)) {
    return "The plan turn did not name the ask it was given: " + row + ". Name that ask and " +
      "say what you are about to do for it, in one line.";
  }
  const VERB = /\b(add|audit|build|change|check|close|fix|land|make|move|open|port|read|remove|rename|repair|replace|run|test|update|verify|wire|write)\b/i;
  if (!VERB.test(text)) {
    return "The plan turn named the ask but not what it will do for it: " + row + ". Say what " +
      "you are about to do for it, in one line.";
  }
  return "";
}

// gateLine is the one-line status the reply shows after the work list, so a gate that ran and
// found nothing is visibly distinct from a gate that never ran. `record` is the last flag this
// session wrote, or null.
export function gateLine(record) {
  if (!record || typeof record !== "object") {
    return "Gate: clean, no channel missing.";
  }
  const turn = record.turn === undefined || record.turn === null ? "?" : String(record.turn);
  const source = String(record.source || "gate");
  const missing = Array.isArray(record.missing) ? record.missing.filter(Boolean) : [];
  if (source === "gate") {
    return "Gate (turn " + turn + "): blocked on " + (missing.join(", ") || "an unopened channel") + ".";
  }
  if (source === "plan") {
    return "Gate (turn " + turn + "): the plan did not name the ask, so it was re-planned.";
  }
  if (source === "asks") return "Gate (turn " + turn + "): the ASKS line fired.";
  if (source === "promise") return "Gate (turn " + turn + "): the reply promised work and ended.";
  if (source === "jury") return "Gate (turn " + turn + "): the jury sent the continuation.";
  if (source === "worklist") return "Gate (turn " + turn + "): the work list continued an ask.";
  return "Gate (turn " + turn + "): " + source + " continuation.";
}

// decide is pure: same ask, counts and flags give the same answer. `continuation` is true on
// the turn the gate itself caused; it is never gated, whatever its counts.
export function decide(input) {
  const { ask, counts, continuation, enabled, unused } = input || {};
  if (enabled === false || continuation) return { block: false, missing: [] };
  const missing = blockingSenses(ask).filter((sense) => !(counts && counts[sense] > 0));
  if (!missing.length) return { block: false, missing: [] };
  return { block: true, missing: missing, reason: reasonFor(missing, ask, unused, counts) };
}
