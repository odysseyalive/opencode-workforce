// widenline — the turn's widening, said to the user once, in the turn after it was decided.
//
// Source: `wf-widen` `describe()` (2342-2380). The source prints a `WIDEN` line on EVERY
// turn and always shows it, because "it has to be legible, it is what the decision rested
// on": what kind of claim the turn made, which channels that claim needed, which opened.
// This port kept the flags and the gate's one line but never showed the widening itself, so
// the user saw a verdict with no account of what the docket asked for.
//
// Two rules come with the source's text. The line is NOT a score: the decision is whether a
// needed channel is missing, so `touch 20` and `touch 1` say the same thing and no count is
// printed. And it never summarises what was DISCOVERED: this function counted and matched,
// it read nothing; the jury's reason is the headline when one sits.
//
// Delivered as an instruction entry, shown once (the juryline pattern), and keyed by its
// `at` so the same turn is not repeated.

export const ENTRY_KEY = "owf.widen";
export const SAY = "Say this line in the block after the work list.";

export function describe(record) {
  const source = record || {};
  const kinds = Array.isArray(source.kinds) ? source.kinds.filter(Boolean) : [];
  const needed = Array.isArray(source.needed) ? source.needed.filter(Boolean) : [];
  const missing = Array.isArray(source.missing) ? source.missing.filter(Boolean) : [];
  const subject = kinds.length ? kinds.slice(0, 2).join(" + ") : "";
  const parts = [subject ? subject + " claim" : "claim"];
  if (!needed.length) {
    parts.push("no channel required");
  } else {
    parts.push("needed " + needed.join("/"));
    const opened = needed.filter((sense) => missing.indexOf(sense) === -1);
    if (missing.length) {
      parts.push("NOT opened: " + missing.join("/"));
      if (opened.length) parts.push("opened: " + opened.join("/"));
    } else {
      parts.push("opened");
    }
  }
  if (source.sampled) parts.push("sampled for audit");
  return parts.join(" · ");
}

export function render(record) {
  if (!record || typeof record !== "object") return "";
  const turn = record.turn === undefined || record.turn === null ? "?" : String(record.turn);
  const lines = [];
  if (record.kinds || record.needed) {
    lines.push("Widen (turn " + turn + "): " + describe(record) + ". " + SAY);
  }
  // THE ASKS LINE, SAID TO THE USER (source `wf-widen.asks_line` sends it as a system
  // message; the port's continuation reaches the model only). It rides this entry so a turn
  // that could not continue still shows the complaint.
  if (record.asks) lines.push(String(record.asks));
  return lines.join("\n");
}
