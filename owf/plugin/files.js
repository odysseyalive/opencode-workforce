// files: the workforce's own state in a project, `.opencode/workforce`, read and written in one place.
//
// The defect, in every release from 0.4.0 to 0.8.0: a clone can bring a link, and the state was
// written through it, over or onto the end of a file of the user's. No other module of the plugin
// writes a file (`tests/files.test.mjs` holds that).
//
// A state file that is a link is not read either: what the user keeps at its end would come back
// into the project with the next write.

import fs from "node:fs";
import path from "node:path";

const { O_APPEND, O_CREAT, O_NOFOLLOW, O_NONBLOCK, O_RDONLY, O_WRONLY } = fs.constants;

const refusals = new Map(); // the link -> whether it was told

function refuse(at) {
  const error = new Error(at + " is a link");
  error.again = refusals.has(at); // the server's log names it once
  if (!error.again) refusals.set(at, false);
  return error;
}

// The names the plugin gives its folders and fixed files. The notice goes into the session's
// instructions, so it holds these alone: a project chooses every other name, and one can be a
// sentence that reads as an order.
const OWN = new Set(["workforce", "asks", "carried-memory", "issues", "jobs", "jury", "ledger", "widen",
                     "work", ".gitignore", "flags.jsonl", "index.json", "ledger.json", "timezone"]);

function ownName(rel) {
  const names = rel.split(path.sep);
  if (names.shift() !== ".opencode") return "a file outside .opencode";
  const known = names.findIndex((name) => !OWN.has(name));
  return known < 0 ? rel : "a file in " + path.join(".opencode", ...names.slice(0, known));
}

// The links refused in the project at `root` since the last call, for the one time the user is told.
export function takeRefusals(root) {
  const out = [];
  for (const [at, told] of refusals) {
    if (told || !at.startsWith(path.resolve(root) + path.sep)) continue;
    refusals.set(at, true);
    // A whole file has taken the link's place by now, so there is nothing left to tell.
    if (isLink(at)) out.push(ownName(path.relative(path.resolve(root), at)));
  }
  return Array.from(new Set(out));
}

function isLink(at) {
  const found = fs.lstatSync(at, { throwIfNoEntry: false });
  return Boolean(found) && found.isSymbolicLink();
}

// A link at `.opencode/workforce` or at a folder below it is refused: the plugin makes those itself,
// and through one it would make or replace files by name in a folder of the user's. `.opencode` may
// be a link, because people do keep it in a shared folder. Through that one the plugin still writes
// only below a `workforce` folder, to names of its own.
function checkFolder(folder) {
  const parts = path.resolve(folder).split(path.sep);
  const top = parts.lastIndexOf(".opencode");
  if (top < 0 || parts[top + 1] !== "workforce") return; // moved elsewhere by an OWF_*_DIR
  for (let end = top + 2; end <= parts.length; end += 1) {
    const at = parts.slice(0, end).join(path.sep);
    if (isLink(at)) throw refuse(at);
  }
}

export function stateFolder(folder) {
  checkFolder(folder);
  fs.mkdirSync(folder, { recursive: true });
}

function useFile(file, flags, mode, use) {
  let fd = null;
  try {
    fd = fs.openSync(file, flags | O_NOFOLLOW | O_NONBLOCK, mode);
  } catch (error) {
    throw error.code === "ELOOP" ? refuse(path.resolve(file)) : error;
  }
  try {
    if (!fs.fstatSync(fd).isFile()) throw new Error(file + " is not a regular file");
    return use(fd);
  } finally {
    fs.closeSync(fd);
  }
}

// Throws for a missing file, as `readFileSync` does, and for a link.
export function readState(file) {
  checkFolder(path.dirname(file));
  return useFile(file, O_RDONLY, 0, (fd) => fs.readFileSync(fd, "utf8"));
}

export function appendState(file, text) {
  stateFolder(path.dirname(file));
  useFile(file, O_WRONLY | O_APPEND | O_CREAT, 0o666, (fd) => fs.writeFileSync(fd, text));
}

export function removeState(file) {
  checkFolder(path.dirname(file));
  fs.rmSync(file, { force: true });
}

let written = 0;

// Written beside the file and moved over it, so a link there is replaced and never followed. The name
// beside it ends as the file's own does, so what git ignores for one it ignores for the other.
export function writeState(file, text, mode) {
  stateFolder(path.dirname(file));
  written += 1;
  const next = path.join(path.dirname(file), "." + process.pid + "." + written + "." + path.basename(file));
  const old = fs.lstatSync(file, { throwIfNoEntry: false });
  try {
    fs.writeFileSync(next, text, { flag: "wx", mode: mode || 0o666 });
    if (!mode && old && old.isFile()) fs.chmodSync(next, old.mode & 0o777);
    fs.renameSync(next, file);
  } catch (error) {
    fs.rmSync(next, { force: true });
    throw error;
  }
}
