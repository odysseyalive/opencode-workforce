// classify — tag the ask before the answer exists.
//
// Reads the table extracted from wf-task-tag (owf/data/task-kinds.json) and applies it in
// the source's own order. Two rules are carried exactly:
//
//   1. INJECTED preamble is not an ask. A skill preamble, a continuation summary or a
//      harness notice would otherwise put a docket on a turn the user never wrote.
//   2. `world` is gated on ASKING. A statement about the world is not a question about it.
//
// NOT FIRST-MATCH. An ask can be two kinds at once ("why was this removed and does it
// still work" is history and behaviour), and both channels are needed.
//
// Known divergence, stated rather than hidden: Python's \b is Unicode-aware for str and
// JavaScript's is ASCII even with the u flag. For non-ASCII words a boundary can differ.
// The parity fixture is ASCII; a non-ASCII case would need its own measurement.

import fs from "node:fs";
import { fileURLToPath } from "node:url";

const FILTER_FLAGS = { i: "i", s: "s", m: "m" };

function flagsOf(letters) {
  let out = "";
  for (const letter of letters || "") {
    if (FILTER_FLAGS[letter]) out += FILTER_FLAGS[letter];
  }
  return out;
}

// compileTable returns a new table with every pattern compiled. Pure; the JSON is left
// untouched, so a caller can pass the parsed file directly.
export function compileTable(table) {
  if (!table || !Array.isArray(table.kinds)) {
    throw new Error("classify: task-kind table has no kinds");
  }
  const compiled = table.kinds.map((kind) => ({
    name: kind.name,
    sense: kind.sense,
    why: kind.why,
    juryOnly: (table.jury_only || []).indexOf(kind.name) !== -1,
    headOnly: (table.head_only || []).indexOf(kind.name) !== -1,
    re: new RegExp(kind.pattern, flagsOf(kind.flags)),
  }));
  const filters = {};
  for (const [name, block] of Object.entries(table.filters || {})) {
    filters[name] = new RegExp(block.pattern, flagsOf(block.flags));
  }
  return {
    head: typeof table.head === "number" ? table.head : 400,
    kinds: compiled,
    filters: filters,
  };
}

// loadTable reads the shipped JSON. The plugin lives in two layouts: the repository
// (owf/plugin beside owf/data) and an install (<config>/plugins/owf beside
// <config>/skills/workforce/data). Candidates are tried in that order; OWF_TASK_KINDS
// overrides both for a probe.
export function loadTable() {
  const candidates = [];
  if (process.env.OWF_TASK_KINDS) candidates.push(process.env.OWF_TASK_KINDS);
  candidates.push(fileURLToPath(new URL("../../skills/workforce/data/task-kinds.json", import.meta.url)));
  candidates.push(fileURLToPath(new URL("../data/task-kinds.json", import.meta.url)));
  for (const path of candidates) {
    try {
      if (fs.existsSync(path)) {
        return compileTable(JSON.parse(fs.readFileSync(path, "utf8")));
      }
    } catch (error) {
      console.error("classify: cannot read " + path + ": " + error);
    }
  }
  throw new Error("classify: task-kinds.json not found (tried " + candidates.join(", ") + ")");
}

// classifyPrompt returns every kind the ask matches, in the table's order. It never
// throws on a missing prompt: an empty ask matches nothing.
export function classifyPrompt(prompt, table) {
  const text = typeof prompt === "string" ? prompt : "";
  if (table.filters.injected && table.filters.injected.test(text)) {
    return { injected: true, kinds: [], senses: [] };
  }
  const asking = table.filters.asking ? table.filters.asking.test(text) : false;
  // Python slices by code point; Array.from does the same. slice(0, 400) on a string
  // would cut at a UTF-16 unit and split an astral character.
  const points = Array.from(text);
  const head = points.slice(0, table.head).join("");
  const hits = [];
  for (const kind of table.kinds) {
    const subject = kind.headOnly ? head : text;
    if (!kind.re.test(subject)) continue;
    if (kind.name === "world" && !asking) continue;
    hits.push({
      kind: kind.name,
      sense: kind.sense,
      why: kind.why,
      juryOnly: kind.juryOnly,
    });
  }
  const senses = [];
  for (const hit of hits) {
    if (senses.indexOf(hit.sense) === -1) senses.push(hit.sense);
  }
  return { injected: false, kinds: hits, senses: senses };
}
