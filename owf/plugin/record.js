// record: what the juror may know of a session, in two forms.
//
// The defect, measured on 2026-12-29: the juror was handed the last turn's calls alone, so a claim
// proven in an earlier turn read as "nothing ran", and in a long turn the oldest calls filled the
// budget and pushed out the newest, which are usually the proof.
//
// `sessionRecord` numbers every item of the session and writes them all as one text, which index.js
// puts in a file while the juror runs. `recordBlock` is the part that goes into the prompt: whole
// items while they fit, then cut ones, then the newest only. A cut names the exact read that opens
// the item, because the juror has read, grep and glob and no shell.
//
// WHAT IS MISSING IS SAID, with the reason, since a missing run proves something only when the
// record is whole. Measured on 2.6.7 (F54 to F56): a finished compaction leaves its summary and
// nothing before it, a fork names itself, and turns taken back leave no trace, so the user messages
// are counted against the turns the ledger recorded.

// A line the host's read tool shows whole (it cuts at 2,000 characters), and what one read returns.
// The next line of a split one repeats its end, or a search would miss a phrase the split falls in.
const FILE_WIDTH = 1500;
const FILE_REPEAT = 200;
const FILE_LINES = 25;
// The most bytes of a session that are kept, newest first. A record of all of a 270 MB session took
// 850 MB in the server every session shares, and a file of that size in the project, at every judged
// turn.
export const MAX_RECORD = 16 * 1024 * 1024;
const CAPS = [20000, 8000, 3000, 1500, 700, 400, 200];

export function jsonish(value) {
  if (value === undefined || value === null) return "";
  if (typeof value === "string") return value;
  try {
    return JSON.stringify(value);
  } catch (error) {
    return String(value);
  }
}

// A completed call's output is in `state.content[].text`; `state.output` is absent on v2.6.6
// (F44) and was empty for a background shell on v2.4.6 (F43).
export function contentText(content) {
  return (Array.isArray(content) ? content : [])
    .map((piece) => (piece && typeof piece.text === "string" ? piece.text : ""))
    .filter(Boolean).join("\n");
}

// NUL ends a process argument: node refuses the call, and the turn goes unjudged. A lone carriage
// return and the Unicode line ends would put the file's line numbers off.
export function clean(text) {
  return String(text === undefined || text === null ? "" : text)
    .replace(/\r\n?/g, "\n")
    .replace(/[\u0000-\u0008\u000b-\u001f\u007f-\u009f\u2028\u2029]/g, " ")
    .replace(/[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/g, "\ufffd");
}

// Every line of data carries the mark, so a heading written inside an output is not a heading.
export function quote(text) {
  return clean(text).split("\n").map((line) => "| " + line).join("\n");
}

function itemsOf(message) {
  const type = String(message && message.type);
  const parts = Array.isArray(message && message.content) ? message.content : [];
  const said = String((message && message.text) || contentText(parts) || "").trim();
  if (type === "user") return [{ label: "USER", text: said }];
  if (type === "synthetic") return said ? [{ label: "HOST", text: said }] : [];
  if (type === "compaction") {
    if (message.status !== "completed") return [];
    const recent = String((message.metadata && message.metadata.recent) || "");
    return [{ label: "SUMMARY", text: String(message.summary || "") }].concat(recent
      ? [{ label: "HOST", text: "The host's copy of the last turn before the compaction:\n" + recent }] : []);
  }
  // A command the user typed (`shell`) is not read: the host repeats it, with its output, in a
  // `synthetic` message before the next prompt.
  if (type !== "assistant") return [];
  const out = [];
  for (const part of parts) {
    if (part && part.type === "text" && String(part.text || "").trim()) {
      out.push({ label: "SAID", text: String(part.text).trim() });
    }
    if (!part || part.type !== "tool") continue;
    const state = part.state || {};
    const name = String(part.name || "tool");
    const failed = state.error && (state.error.message || jsonish(state.error));
    out.push({ label: "CALL " + clean(name).replace(/\s+/g, " "), text: jsonish(state.input) });
    // The label carries the host's own cut, because a tighter cut here could remove its marker.
    out.push({ label: "RESULT (" + clean(state.status || "unknown") + ")", result: true,
               hostCut: Boolean(state.metadata && state.metadata.truncated),
               text: [jsonish(state.output || contentText(state.content)), failed].filter(Boolean)
                 .join("\n") });
  }
  return out;
}

// EVERY line names its item: a search shows single lines, and one without a label made the model's
// own claim, or the very reply under judgment, look like a command's output.
function fileLines(item) {
  const out = [];
  for (const line of item.text.split("\n")) {
    let at = 0;
    for (; at + FILE_WIDTH < line.length; at += FILE_WIDTH - FILE_REPEAT) {
      out.push(nameOf(item) + " | " + line.slice(at, at + FILE_WIDTH));
    }
    out.push(nameOf(item) + " | " + line.slice(at));
  }
  return out;
}

function nameOf(item) {
  return item.id + " " + item.label + (item.cut && !item.result ? " (CUT IN THE MIDDLE)" : "");
}

// The bytes of `fileLines`, counted without building them. A label stands on every line, so 1 MB of
// short lines became 25 MB in the file.
function fileBytes(item) {
  const label = Buffer.byteLength(item.label) + 40; // the number, the mark of a cut, " | " and the line end
  let bytes = Buffer.byteLength(item.text);
  for (let start = 0; start <= item.text.length;) {
    const found = item.text.indexOf("\n", start);
    const end = found < 0 ? item.text.length : found;
    bytes += label;
    for (let at = start; at + FILE_WIDTH < end; at += FILE_WIDTH - FILE_REPEAT) {
      bytes += label + Buffer.byteLength(item.text.slice(at + FILE_WIDTH - FILE_REPEAT, at + FILE_WIDTH));
    }
    start = end + 1;
  }
  return bytes;
}

// Cleans the text, and cuts one that would fill more than `most` bytes in the middle. Returns the bytes.
function shorten(item, most) {
  const whole = item.text;
  for (let keep = whole.length > most ? most / 2 : whole.length; ;) {
    item.cut = keep * 2 < whole.length;
    item.text = clean(item.cut ? whole.slice(0, keep) + "\n[cut by the workforce]\n" + whole.slice(-keep) : whole)
      .trimEnd() || "(none)";
    const bytes = fileBytes(item);
    if (bytes <= most || keep < 2) {
      if (item.cut && item.result) item.hostCut = true; // the juror knows that mark: abstain on the missing part
      return bytes;
    }
    keep = Math.max(1, Math.floor(Math.min(keep, whole.length / 2) * 0.9 * most / bytes));
  }
}

// `evidence` is the judged turn's calls with their outputs filled in (`attachOutputs`), `turn` the
// number of prompts the plugin admitted, `fork` the session's own fork field.
export function sessionRecord(messages, { evidence, turn, fork } = {}) {
  const list = Array.isArray(messages) ? messages : [];
  const turns = [];
  const gaps = [];
  let users = 0;
  for (const message of list) {
    const items = itemsOf(message);
    if (message && message.type === "user") users += 1;
    if (!turns.length || (message && message.type === "user")) turns.push([]);
    if (items.length && items[0].label === "SUMMARY") gaps.push("a compaction removed what came before it");
    turns[turns.length - 1].push(...items);
  }
  if (fork) gaps.push("the session is a fork, and the other conversation went on without it");
  if (users < Number(turn || 0) && !gaps.length) gaps.push("earlier messages were taken back");

  const results = (turns[turns.length - 1] || []).filter((item) => item.result);
  for (const [index, item] of results.entries()) {
    if (!item.text && evidence && evidence[index]) {
      item.text = jsonish(evidence[index].output);
      item.hostCut = item.hostCut || item.text.endsWith(" ... (truncated)"); // `resultText`'s mark
    }
  }

  // The items over the cap, from the newest back. One huge item is cut, never the reason to drop all.
  let room = MAX_RECORD - 1000 - 40 * turns.length; // the head of the file and a title for each turn
  let dropped = 0;
  let shortened = false;
  for (let index = turns.length - 1; index >= 0; index -= 1) {
    const items = turns[index];
    let from = items.length;
    while (from > 0 && room > 0) {
      const item = items[from - 1];
      room -= shorten(item, MAX_RECORD / 4);
      if (room < 0) break;
      shortened = shortened || item.cut;
      from -= 1;
    }
    if (from) {
      room = 0;
      dropped += from;
      turns[index] = items.slice(from);
      if (index === turns.length - 1) users = 0; // the turn under judgment is not whole
    }
  }
  if (shortened) gaps.push("a very long item is cut in the middle");
  if (dropped) gaps.push("the oldest " + dropped + " item(s) are left out, because the session is very long");

  const lines = ["The session, oldest first: item number, kind | text. SAID and SUMMARY are the " +
    "model's own words and prove nothing; the last SAID is the reply under judgment. A line over " +
    FILE_WIDTH + " characters goes on in the next one, which repeats its last " + FILE_REPEAT + "."];
  let id = 0;
  let hostCuts = 0;
  for (const [index, items] of turns.entries()) {
    lines.push("== turn " + (index + 1) + (index === turns.length - 1 ? " (the one judged)" : ""));
    for (const item of items) {
      id += 1;
      item.id = id;
      if (item.hostCut) {
        hostCuts += 1;
        item.label = item.label.replace(/\)$/, ", CUT BY THE HOST)");
      }
      item.offset = lines.length + 1;
      for (const line of fileLines(item)) lines.push(line); // a spread overflows on a huge item
      item.lines = lines.length + 1 - item.offset;
    }
  }
  return { turns: turns, gaps: gaps, hostCuts: hostCuts, opened: users > 0,
           text: lines.join("\n") + "\n" };
}

// The start and the end of a text, and between them where the item holds the rest.
function cut(text, cap, item) {
  if (text.length <= cap) return text;
  const head = Math.ceil(cap * 0.6);
  const where = item ? ": offset " + item.offset + " limit " + Math.min(item.lines, FILE_LINES) +
    (item.lines > FILE_LINES ? ", and on from there" : "") : "";
  return text.slice(0, head) + " [cut, " + text.length + " chars" + where + "] " +
    text.slice(head - Math.floor(cap));
}

// The ask or the reply for the prompt, cut like any item, with the place of the item that holds it.
export function quoteItem(text, cap, record, label) {
  const value = clean(text).trim();
  const last = record && record.turns.length ? record.turns[record.turns.length - 1] : [];
  return quote(cut(value, cap, last.find((item) => item.label === label && item.text === value)));
}

function shown(item, cap) {
  return quote(nameOf(item) + ": " + cut(item.text, cap, item));
}

// The items in `limit` characters: the widest cut that holds them all, else the newest ones.
function fit(items, limit) {
  let lines = [];
  for (const cap of CAPS) {
    lines = items.map((item) => shown(item, cap));
    if (lines.reduce((sum, line) => sum + line.length + 1, 0) <= limit) return { lines, left: 0 };
  }
  let used = 0;
  let from = lines.length;
  while (from > 0 && used + lines[from - 1].length + 1 <= limit) {
    from -= 1;
    used += lines[from].length + 1;
  }
  return { lines: lines.slice(from), left: from };
}

// The prompt's evidence: this turn in order, then the earlier turns, newest first.
export function recordBlock(record, { reply, path, turnLimit, earlierLimit }) {
  const source = record || { turns: [], gaps: [], opened: true };
  const turns = source.turns.slice();
  const now = (turns.pop() || []).filter((item) => item.label !== "USER");
  const last = now[now.length - 1];
  if (last && last.label === "SAID" && last.text === clean(reply).trim()) now.pop();
  const mine = fit(now, turnLimit);

  const gaps = source.gaps.slice();
  const earlier = [];
  let room = earlierLimit;
  let dropped = 0;
  for (let index = turns.length - 1; index >= 0; index -= 1) {
    const title = "-- turn " + (index + 1) + " --";
    // The newest earlier turn may take half of the room, the older ones share what is left.
    const part = dropped ? { lines: [], left: turns[index].length }
      : fit(turns[index], Math.floor(room / (index ? 2 : 1)) - title.length - 1);
    dropped += part.left;
    if (!part.lines.length) continue;
    const block = [title].concat(part.lines).join("\n");
    room -= block.length + 1;
    earlier.push(block);
  }
  const outside = mine.left + dropped;
  const whole = !gaps.length && !outside;
  if (outside) gaps.push(outside + " older item(s) did not fit here" + (path ? " and are in the file" : ""));

  const out = ["## evidence",
    "whole session: " + (whole ? "yes" : "no, " + gaps.join("; ")) + (source.hostCuts
      ? ", except what the host cut from " + source.hostCuts + " output(s)" : ""),
    "this turn complete: " + (source.opened && !mine.left ? "yes" : "no"),
    "An item is a number, then USER, SAID, HOST, CALL, RESULT or SUMMARY, then its text. SAID and " +
      "SUMMARY are the model's own words and prove nothing; a SUMMARY stands for turns that are gone. " +
      "HOST is a message from the program. In it, the output in <background-result kind=\"shell\"> " +
      "counts as a run; a kind=\"subagent\" report is that agent's claim, and so is the RESULT of a " +
      "subagent call. In the host's copy of the turn before a compaction, only what follows " +
      "[Tool result]: counts; [Assistant]: text is the model's own.",
    "A run or a read in ANY turn below counts, also where a question says \"this turn\". Vote no for a " +
      "missing run only when the whole session is here, or when the claim is about this turn and this " +
      "turn is complete. Otherwise abstain." + (source.hostCuts
        ? " RESULT ... CUT BY THE HOST is not whole anywhere: abstain when a claim turns on the part " +
          "the host cut." : ""),
    path
      ? "The text of the items is in the file " + clean(path).replace(/\n/g, " ") + " . Where an " +
        "item is cut and a claim turns on it, you MUST open it before a no and before an abstain: read " +
        "that file with the offset and limit the cut names. For an item left out, grep that file for a " +
        "plain word of the claim first. That file also holds the reply you judge and every earlier " +
        "claim: a line you find there proves something only as a RESULT, a shell job's output or a copied " +
        "tool result; read the item from its start to know which. Not in it: what is said above to be left " +
        "out of a very long session, and the missing part of an item marked CUT."
      : "A cut item cannot be opened here: abstain when a claim turns on one.",
    "A RESULT (completed) of (none) means the transcript did not carry it, not that the call did " +
      "nothing. Verify in the tree itself: read, grep and list the files the claim is about before judging it.",
    "", "### this turn"];
  if (!now.some((item) => item.label.startsWith("CALL"))) {
    out.push("no tool call" + (source.opened ? " in this turn." : " in what is left of this turn."));
  }
  if (mine.left) out.push("(" + mine.left + " older item(s) of this turn left out)");
  out.push(...mine.lines);
  if (turns.length) {
    out.push("", "### earlier turns, newest first");
    out.push(...earlier);
    if (dropped) out.push("(" + dropped + " older item(s) left out)");
  }
  return out.join("\n");
}
