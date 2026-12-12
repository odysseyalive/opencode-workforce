// juryline — the last juror verdict, said to the user once, in the turn after it was seated.
//
// 5.11. The jury writes one JSONL record per seated turn (`owf/plugin/jury.js`, 7.4), and
// until now nothing read it back into the conversation: a `yes` was invisible and a timeout
// was silence. The upstream's jury reports through the conversation, and a verdict nobody
// sees cannot "make sure what is being relayed back is accurate".
//
// The line is delivered as an instruction entry, never as an appended user message (the same
// correction 8.3 needed). It is shown once: the prompt hook publishes the newest record and
// clears the entry on the following prompt, so a verdict is not repeated forever.

export const ENTRY_KEY = "owf.juryline";
export const MAX_REASON = 400;
// The entry is context, so it has to ask for the one thing it wants: a sentence in the reply.
// Without this the model reads the verdict, agrees with it, and says nothing (P18 measured it).
export const SAY = "Your reply must include this sentence verbatim, after the work list.";

// The last complete object in a JSONL file's text, or null. A malformed tail is skipped, not
// thrown: a bookkeeping read that wedges a turn is worse than the silence it replaces.
export function parseLast(text) {
  const lines = String(text || "").split("\n").filter((line) => line.trim());
  for (let index = lines.length - 1; index >= 0; index -= 1) {
    try {
      const record = JSON.parse(lines[index]);
      if (record && typeof record === "object") return record;
    } catch (error) {
      // keep walking back: one torn line must not hide a good record behind it
    }
  }
  return null;
}

function clip(text) {
  const value = String(text || "").replace(/\s+/g, " ").trim();
  return value.length > MAX_REASON ? value.slice(0, MAX_REASON) + "..." : value;
}

export function render(record) {
  if (!record || typeof record !== "object") return "";
  if (!record.verdict && !record.diagnostic) return "";
  const turn = record.turn === undefined || record.turn === null ? "?" : String(record.turn);
  const verdict = record.verdict;
  if (!verdict || typeof verdict !== "object") {
    const why = record.diagnostic
      ? clip(record.diagnostic) : "the juror returned no verdict";
    return "Last juror pass (turn " + turn + "): " + why + ". " + SAY;
  }
  const ok = String(verdict.ok || "").toLowerCase();
  const reason = clip(verdict.reason) || "(no reason recorded)";
  let head;
  if (ok === "no") {
    head = "Last juror pass (turn " + turn + ") did NOT support the reply";
  } else if (ok === "yes") {
    head = "Last juror pass (turn " + turn + ") supported the reply";
  } else {
    head = "Last juror pass (turn " + turn + ") abstained";
  }
  return head + ": " + reason + ". " + SAY;
}
