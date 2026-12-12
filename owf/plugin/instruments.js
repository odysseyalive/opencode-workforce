// instruments — what this machine had available at the moment the turn ended.
//
// Source: `wf-widen` `instruments()` (workforce/bin/wf-widen:603-627) and `widen_reason()`
// (2382-2419). Both exist because the block's reason is the whole deliverable: "insufficient,
// try harder" hands the tunnel back to itself, and the operator cannot decide to widen from
// inside the reading that failed. What widens is a REGISTRY read off the machine at the Stop:
// the agents by name, the skills by name, whether web search was ever run.
//
// Never a stored list. The source's own comment records why: two authored lists of what was
// available were believed, and both were wrong.
//
// This port prefers the host's own `ctx.skill.list()` (F21: it returns `{location, data}` with
// an id, name and path per skill) because that is the list the model was actually shown, and
// falls back to the directory walk for the agents, which no host call lists.

import fs from "node:fs";
import path from "node:path";

// The source prints eight names and a count; a reason naming forty is a wall, not a widening.
export const NAME_LIMIT = 8;

// The tool ids that spend an instrument. `subagent` is the measured spawn id on v2.4.6 (F28);
// `task` and `agent` are the same tool under its other accepted names. `skill` loads a skill.
const SPAWN_TOOLS = ["subagent", "task", "agent"];

function readNames(dir, readdir) {
  let names = [];
  try {
    names = readdir(dir);
  } catch (error) {
    return []; // a root this machine does not have is not a missing instrument
  }
  const out = [];
  for (const name of Array.from(names).sort()) {
    const clean = name.endsWith(".md") ? name.slice(0, -3) : String(name);
    if (!clean || clean.startsWith(".")) continue;
    if (out.indexOf(clean) === -1) out.push(clean);
  }
  return out;
}

// listInstruments reads `<root>/agents` and `<root>/skills` under every root given. `readdir`
// is injectable so the discovery rule is tested without a host tree; the plugin passes nothing
// and the real filesystem is read.
export function listInstruments(roots, readdir) {
  const read = typeof readdir === "function" ? readdir : (dir) => fs.readdirSync(dir);
  const found = { agents: [], skills: [] };
  for (const root of roots || []) {
    if (!root) continue;
    for (const kind of ["agents", "skills"]) {
      for (const name of readNames(path.join(root, kind), read)) {
        if (found[kind].indexOf(name) === -1) found[kind].push(name);
      }
    }
  }
  return found;
}

// usedNames is what this turn actually spent, read from the tool parts the host reports (F10:
// each part carries `name` and `state.input`). A spawn names its agent; a skill load names its
// skill. Anything else spends no named instrument.
export function usedNames(messages) {
  const used = [];
  const note = (value) => {
    const clean = typeof value === "string" ? value.trim() : "";
    if (clean && used.indexOf(clean) === -1) used.push(clean);
  };
  for (const message of messages || []) {
    const parts = Array.isArray(message && message.content) ? message.content : [];
    for (const part of parts) {
      if (!part || part.type !== "tool") continue;
      const name = String(part.name || "");
      const input = (part.state && part.state.input) || {};
      if (SPAWN_TOOLS.indexOf(name) !== -1) note(input.agent);
      else if (name === "skill") note(input.name || input.skill || input.id || input.agent);
    }
  }
  return used;
}

// unusedInstruments subtracts the names the turn spent. What it lists is therefore true of the
// turn: the agent was on this machine and this turn did not spawn it.
export function unusedInstruments(instruments, used) {
  const spent = Array.isArray(used) ? used : Array.from(used || []);
  const out = { agents: [], skills: [] };
  for (const kind of ["agents", "skills"]) {
    for (const name of (instruments && instruments[kind]) || []) {
      if (spent.indexOf(name) === -1) out[kind].push(name);
    }
  }
  return out;
}

// unusedNote is the block's reason in the source's own shape: the hearing channel when it
// recorded nothing (no web search, no web fetch, no spawned reader), then the agents and the
// skills that were here and untouched. An empty array means the turn left nothing to name,
// and the caller falls back to the claim it actually made.
export function unusedNote(unused, counts) {
  const lines = [];
  const heard = counts && Number(counts.hearing) > 0;
  if (!heard) lines.push("no web search, no web fetch, no spawned reader");
  const agents = (unused && unused.agents) || [];
  const skills = (unused && unused.skills) || [];
  if (agents.length) {
    lines.push(agents.length + " agent(s) available: " + agents.slice(0, NAME_LIMIT).join(", "));
  }
  if (skills.length) {
    lines.push(skills.length + " skill(s) installed: " + skills.slice(0, NAME_LIMIT).join(", "));
  }
  return lines;
}

// appendUnused puts the note on a continuation, or leaves the text alone when there is nothing
// to name. Both voices (the gate's channel reason and the jury's claim reason) end this way,
// so the turn is handed an instrument to pick up rather than an instruction to try harder.
export function appendUnused(text, unused, counts) {
  const lines = unusedNote(unused, counts);
  if (!lines.length) return text;
  return text + "\n\nOn this machine, unused:\n  · " + lines.join("\n  · ");
}
