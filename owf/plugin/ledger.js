// ledger — the counting rules, kept pure so they can be tested without a host.
//
// A sense is counted from a tool call, never from the reply. The mapping is the tracker's
// table (plan/opencode-workforce.md § The sense runtime, in one page):
//
//   sight    read a file the answer is about
//   hearing  fetched a page, searched the web, spawned a reader, or read a record
//   taste    enumerated a set: glob, a recursive listing, a counted grep, a diff
//   touch    ran something and got a result, including a run that failed
//   smell    never counted; it selects which sense applies
//   intuition never counted; it is a juror, not a tool
//
// The exclusions are load-bearing and are ported from wf-turn-ledger:
//   - a write is not a sense; it is recorded apart, never counted as evidence;
//   - a shell command counts touch even when it exits nonzero, because it ran and returned;
//   - a point read of a source file is sight, not hearing; only the record (git log, a
//     changelog, a decision note) is hearing;
//   - a set read is taste, and a point read cannot substitute for it.

export const SENSES = ["sight", "hearing", "taste", "touch"];

// Commands that READ THE RECORD. git log/show/blame/diff and a changelog are testimony.
const RECORD_CMD = /\bgit\s+(?:log|show|blame|diff)\b|\bchanges\/|\bchangelog\b/i;

// Commands that ENUMERATE a set rather than answer about a known thing. The grep flags
// matter: -l, -c, -n, -r and -o report across a file or tree. Match the flag, never a
// hand list of spellings (the upstream blocked a turn that used grep -c).
const SET_CMD = new RegExp(
  "\\b(?:find|ls|tree|comm|diff)\\b" +
  "|\\bgit\\s+ls-files\\b" +
  "|\\bgrep\\b[^|;\\n]*?\\s-[A-Za-z]*[lcnro]" +
  "|\\brg\\b[^|;\\n]*?\\s-[A-Za-z]*[lc]" +
  "|\\bwc\\s+-l\\b",
  "i"
);

// Commands that CHANGE the tree. Narrow on purpose: cat, grep and sed -n are reads.
const WRITE_CMD = new RegExp(
  "\\bgit\\s+(?:commit|apply|checkout|reset|rm|mv|add)\\b" +
  "|\\b(?:sed|perl)\\b[^|;\\n]*\\s-i\\b" +
  "|\\b(?:tee|mv|rm|cp|mkdir|touch|chmod)\\b" +
  "|>\\s*[\\w./-]+" +
  "|<<\\s*.?[A-Z]{2,}",
  "i"
);

// A read of one of these is hearing as well as sight: the file IS the record.
const RECORD_PATH = /(?:^|\/)(?:changelog|changes|decisions?|adr)(?:\/|\.|$)/i;

export function emptyCounts() {
  return {
    calls: 0,
    sight: 0,
    hearing: 0,
    taste: 0,
    touch: 0,
    writes: 0,
    failures: 0,
    targets: [],
  };
}

function pushUnique(list, value) {
  if (value && list.indexOf(value) === -1) list.push(value);
}

// classify returns the senses ONE call opened, its target, and its outcome. It never
// reads the tool's output text; the result block is inspected only for an exit code.
export function classify(tool, input, status, result) {
  const name = String(tool || "").toLowerCase();
  const args = input && typeof input === "object" ? input : {};
  const senses = [];
  const out = {
    senses: senses,
    target: null,
    exit: null,
    wrote: false,
    ok: status === "completed",
  };

  if (name === "read") {
    out.target = typeof args.path === "string" ? args.path : null;
    senses.push("sight");
    if (out.target && RECORD_PATH.test(out.target)) senses.push("hearing");
  } else if (name === "grep") {
    out.target = typeof args.pattern === "string" ? args.pattern : null;
    senses.push("taste");
  } else if (name === "glob" || name === "list") {
    out.target = typeof args.pattern === "string" ? args.pattern : null;
    senses.push("taste");
  } else if (name === "webfetch") {
    out.target = typeof args.url === "string" ? args.url : null;
    senses.push("hearing");
  } else if (name === "websearch") {
    out.target = typeof args.query === "string" ? args.query : null;
    senses.push("hearing");
  } else if (name === "task" || name === "subagent" || name === "agent") {
    out.target = typeof args.description === "string" ? args.description : null;
    senses.push("hearing");
  } else if (name === "shell") {
    const command = typeof args.command === "string" ? args.command : "";
    // A command that ran is touch whether it succeeded or failed. The failure is
    // recorded apart; it is not allowed to erase the fact that something executed.
    senses.push("touch");
    if (RECORD_CMD.test(command)) senses.push("hearing");
    if (SET_CMD.test(command)) senses.push("taste");
    if (WRITE_CMD.test(command)) out.wrote = true;
    out.target = command ? command.slice(0, 200) : null;
    const metadata = (result && result.metadata) || {};
    const output = (result && result.output) || {};
    if (typeof metadata.exit === "number") out.exit = metadata.exit;
    else if (typeof output.exitCode === "number") out.exit = output.exitCode;
    if (out.exit !== null && out.exit !== 0) out.ok = false;
  } else if (name === "edit" || name === "write" || name === "patch") {
    out.wrote = true;
    out.target = typeof args.path === "string" ? args.path : null;
  }

  return out;
}

// addToCounts mutates and returns the counts. One call can open more than one sense
// (a git-log read is sight and hearing), so each is added separately.
export function addToCounts(counts, entry) {
  counts.calls += 1;
  for (const sense of SENSES) {
    if (entry.senses.indexOf(sense) !== -1) counts[sense] += 1;
  }
  if (entry.wrote) counts.writes += 1;
  if (!entry.ok) counts.failures += 1;
  pushUnique(counts.targets, entry.target);
  return counts;
}

// summariseInput keeps the ledger small and free of file contents: a command, a path,
// a pattern, a URL. Never an entire prompt or a whole file.
export function summariseInput(tool, input) {
  const name = String(tool || "").toLowerCase();
  const args = input && typeof input === "object" ? input : {};
  const pick = (key, limit) =>
    typeof args[key] === "string" ? args[key].slice(0, limit || 200) : undefined;
  if (name === "shell") return { command: pick("command") };
  if (name === "read" || name === "edit" || name === "write" || name === "patch") {
    return { path: pick("path") };
  }
  if (name === "grep") return { pattern: pick("pattern"), path: pick("path") };
  if (name === "glob") return { pattern: pick("pattern") };
  if (name === "webfetch") return { url: pick("url") };
  if (name === "websearch") return { query: pick("query") };
  if (name === "task" || name === "subagent" || name === "agent") {
    return { description: pick("description") };
  }
  return {};
}
