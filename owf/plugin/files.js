// files: the workforce's own state in a project, `.opencode/workforce`, read and written in one place.
//
// The defect, in every release from 0.4.0 to 0.8.0: a clone can bring a link, and the state was
// written through it, over or onto the end of a file of the user's. No other module of the plugin
// writes a file (`tests/files.test.mjs` holds that).
//
// A state file that is a link is not read either: what the user keeps at its end would come back
// into the project with the next write.
//
// The other files of a project are read here too, through `readProject`. The defect, up to 0.8.1: a
// clone can bring a pipe or a link to a device at the name of one, and a plain read of it held the
// server that every session shares, or filled the memory.

import fs from "node:fs";
import path from "node:path";

const { O_APPEND, O_CREAT, O_NOCTTY, O_NOFOLLOW, O_NONBLOCK, O_RDONLY, O_WRONLY } = fs.constants;

// The caps are for what a text becomes when it is parsed, which can be thirty times its bytes. The
// largest real JOB.md was a quarter of its cap, the largest chart a sixth, the rest far less.
export const MAX_OWN = 1024 * 1024; // what a person writes: a config, a chart
export const MAX_JOB = MAX_OWN / 4; // a JOB.md: there can be many, and each prompt reads them all
export const MAX_STATE = 2 * MAX_OWN; // a JSON file of the plugin's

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
    // A whole file has taken the link's place by now: `takeReplaced` tells that.
    if (isLink(at)) out.push(ownName(path.relative(path.resolve(root), at)));
  }
  return Array.from(new Set(out));
}

const replaced = new Map(); // the file that took a link's place -> whether it was told

// The links in the project at `root` that a file of the plugin's took the place of, told once each.
export function takeReplaced(root) {
  return takeNew(replaced, root);
}

function takeNew(from, root) {
  const out = [];
  for (const [at, told] of from) {
    if (told || !at.startsWith(path.resolve(root) + path.sep)) continue;
    from.set(at, true);
    out.push(ownName(path.relative(path.resolve(root), at)));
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

// The type is asked of the open file, so nothing can take its place in between.
function useRegular(file, flags, mode, use) {
  const fd = fs.openSync(file, flags | O_NONBLOCK | O_NOCTTY, mode);
  try {
    if (!fs.fstatSync(fd).isFile()) throw new Error(file + " is not a regular file");
    return use(fd);
  } finally {
    fs.closeSync(fd);
  }
}

function useFile(file, flags, mode, use) {
  try {
    return useRegular(file, flags | O_NOFOLLOW, mode, use);
  } catch (error) {
    throw error.code === "ELOOP" ? refuse(path.resolve(file)) : error;
  }
}

// Read in pieces, because the size a file states is not always what comes out of it.
function take(fd, file, cap, encoding, tail) {
  const parts = [];
  let total = 0;
  const size = fs.fstatSync(fd).size;
  let at = tail && size > cap ? size - cap : null;
  if (size > cap && at === null) total = cap + 1;
  while (total <= cap) {
    const piece = Buffer.alloc(Math.min(64 * 1024, cap + (tail ? 0 : 1) - total));
    const got = piece.length && fs.readSync(fd, piece, 0, piece.length, at);
    if (at !== null) at += got;
    if (!got) return Buffer.concat(parts, total).toString(encoding || "utf8");
    parts.push(piece.subarray(0, got));
    total += got;
  }
  throw new Error(file + " is over " + cap + " bytes");
}

// Throws for a missing file, as `readFileSync` does, for a link, and for a file over the cap.
export function readState(file, cap = MAX_STATE) {
  checkFolder(path.dirname(file));
  return useFile(file, O_RDONLY, 0, (fd) => take(fd, file, cap));
}

// The end of a file that only grows, one record a line. Its readers want the newest and step over a
// line that does not parse, as the first one here may not.
export function readStateEnd(file, cap = MAX_OWN) {
  checkFolder(path.dirname(file));
  return useFile(file, O_RDONLY, 0, (fd) => take(fd, file, cap, "utf8", true));
}

// The plugin's own files nest under ten deep. They are written with an indent, so one of a million
// levels would become more text than fits in memory.
export function tooDeep(text) {
  let depth = 0;
  let quoted = false;
  for (let at = 0; at < text.length; at += 1) {
    const char = text[at];
    if (quoted) {
      if (char === "\\") at += 1;
      else if (char === '"') quoted = false;
    } else if (char === '"') quoted = true;
    else if (char === "{" || char === "[") {
      depth += 1;
      if (depth > 100) return true;
    } else if (char === "}" || char === "]") depth -= 1;
  }
  return false;
}

const aside = new Map(); // the file that was set aside -> whether it was told

// What a JSON file of the plugin's holds, when it passes `good`. Throws when there is none, and when it
// cannot be read. Its caller then starts an empty one and writes it, so a file nobody could read gets a
// second name first: a session record over the cap was replaced by an empty one, unsaid. With `move` the
// first name goes, for a file that this caller does not write again.
export function readKept(file, good, move = false) {
  for (let tries = 0; tries < 3; tries += 1) {
    const seen = fs.lstatSync(file, { throwIfNoEntry: false });
    try {
      const text = readState(file);
      if (!tooDeep(text)) {
        const data = JSON.parse(text);
        if (good(data)) return data;
      }
    } catch (error) {
      if (error.code === "ENOENT") throw error;
    }
    // A link, a pipe or a device holds nothing of the plugin's, and `writeState` replaces it.
    if (!seen || !seen.isFile() || !seen.size) break;
    if (!keep(file, seen)) continue;
    if (move && sameFile(file, seen)) fs.rmSync(file, { force: true });
    break;
  }
  throw new Error(file + " could not be read");
}

const kept = new Set(); // the files that have their second name

function sameFile(at, seen) {
  const now = fs.lstatSync(at, { throwIfNoEntry: false });
  return Boolean(now) && now.dev === seen.dev && now.ino === seen.ino;
}

// A second name for the file that was read, `seen`. The file itself stays until `writeState` moves a new
// one over it. False when another process has written a new one by then: that one is to be read.
function keep(file, seen) {
  const key = [seen.dev, seen.ino, seen.mtimeMs, seen.size].join(":"); // a number alone is used again
  if (kept.has(key)) return true;
  const place = file + ".unread-" + Date.now() + "-" + process.pid;
  let linked = true;
  try {
    fs.linkSync(file, place);
  } catch (error) {
    if (error.code === "ENOENT") return false; // another process is moving a new one here right now
    if (!["EPERM", "ENOTSUP", "EOPNOTSUPP", "ENOSYS"].includes(error.code)) throw error;
    fs.copyFileSync(file, place, fs.constants.COPYFILE_EXCL); // a disk without second names
    linked = false;
  }
  if (!sameFile(linked ? place : file, seen)) {
    fs.rmSync(place, { force: true }); // the new one, not the one that was read
    return false;
  }
  kept.add(key);
  aside.set(path.resolve(place), false);
  return sameFile(file, seen);
}

// The files set aside in the project at `root` since the last call.
export function takeAside(root) {
  return takeNew(aside, root);
}

// A file that is not the plugin's own. People do keep a config behind a link, so one is followed
// unless `links` is false. Throws as `readState` does.
export function readProject(file, cap = MAX_OWN, links = true, encoding) {
  return useRegular(file, O_RDONLY | (links ? 0 : O_NOFOLLOW), 0,
    (fd) => take(fd, file, cap, encoding));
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
    const at = path.resolve(file);
    if (old && old.isSymbolicLink() && !replaced.has(at)) replaced.set(at, false);
  } catch (error) {
    fs.rmSync(next, { force: true });
    throw error;
  }
}
