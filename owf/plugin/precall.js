// precall: the calls that are refused, or made to wait, before they run.
//
// Ported from `workforce/bin/wf-dispatch-guard` and the hook half of `workforce/bin/wf-heavy`
// (4af850a5). It was marked not portable until 2026-12-23, on a probe that had logged only the
// fields it chose. F48 measured the event itself: `execute.before` carries the session, the
// call id and the whole input, a hook that awaits holds that one call, and an error it throws
// refuses the call with the error's text as the reason the model reads.
//
// THE DEFECT (source 4-24). A session told in prose to hand work off did every edit itself and
// ran four foreground commands of up to 15 minutes, while the user's next two messages sat
// queued. Sentences had failed three times, so two calls are refused, both in the MAIN session
// only: a foreground shell that asks to wait longer than the host's default, and the first
// project edit of a turn that has spawned nobody, in a project with an org. The second is said
// once per message and the same call then passes, because when no employee fits the session that
// holds the work should do it.
//
// NOT PORTED: the design guard. It sends design files to the design MODEL, and this project runs
// one model, inherited (Q3).
//
// SILENT ON NO SIGNAL. Anything here that cannot be read lets the call run.

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

// The host's own foreground wait (the `shell` tool's schema, v2.6.6).
export const HOST_DEFAULT_TIMEOUT_MS = 120000;
export const EDIT_TOOLS = ["edit", "write", "patch"];

export const LONG_REASON =
  "Denied: this foreground command asks to wait {seconds} s, and the user's next message would " +
  "wait behind it. Run it again with `background: true` (you are notified when it ends), or hand " +
  "the job to a subagent. A command that needs two minutes or less needs no `timeout`.";

export const EDIT_REASON =
  "Stopped once: this project has an org ({roles}) and this turn has handed nothing to it. If an " +
  "employee's description fits this change, spawn that employee with the `subagent` tool and put " +
  "in the order what you already know. If none fits, run the same call again; it will pass, and " +
  "so will every later edit in this turn.";

// ---- what counts as a shell file change (source `bash_changes_files`) ----
const HEREDOC = /<<-?[ \t]*(['"]?)([A-Za-z_][A-Za-z0-9_]*)\1[^\n]*\n([\s\S]*?)^[ \t]*\2[ \t]*$/gm;
const QUOTED = /'[^']*'|"(?:\\.|[^"\\])*"/g;
// An `i` in a switch bundle is in-place, except in a perl switch that takes the rest of its word
// as an argument (`-MList::Util`, `-Ilib`): those hold an `i` and edit nothing.
const IN_PLACE = /(?:^|[\s;&|(`])(?:g?sed|perl)\s+(?:[^\s;&|]+\s+)*?(?:-(?![MmIdDFx])[A-Za-z]*i[^\s]*|--in-place\S*)(?=\s|$)/m;
const INTERPRETER = /(?:^|[\s;&|(`/])(?:python[0-9.]*|node|ruby|perl)\b/;
// A write to a standard stream or a child's stdin pipe is not a file change.
const WRITES = /(?<!stdout)(?<!stderr)(?<!stdin)(?<!stdout\.buffer)(?<!stderr\.buffer)\.write\(|\bwrite_(?:text|bytes)\(|writeFileSync|\bopen\([^)\n]*['"][wax]b?\+?['"]/;
const REDIRECT = /(?<![0-9&>])>>?[ \t]*(?!&|[ \t]*\/dev\/)[^\s;&|<>]+|\btee\s+(?!\/dev\/)\S/;
const INLINE_SCRIPT = /(?:python[0-9.]*|node|ruby|perl)\s+(?:-\S+\s+)*?-[ce]\s/;

export function shellChangesFiles(command) {
  const text = String(command || "");
  const docs = Array.from(text.matchAll(HEREDOC));
  if (IN_PLACE.test(text.replace(HEREDOC, "\n").replace(QUOTED, "''"))) return true;
  for (const doc of docs) {
    const head = text.slice(text.lastIndexOf("\n", doc.index - 1) + 1,
                            text.indexOf("\n", doc.index));
    if (INTERPRETER.test(head.slice(0, head.indexOf("<<"))) && WRITES.test(doc[3])) return true;
    if (REDIRECT.test(head.replace(QUOTED, "''"))) return true;
  }
  return !docs.length && INLINE_SCRIPT.test(text) && WRITES.test(text);
}

// ---- where a change is never stopped (source `path_exempt`, `names_elsewhere`) ----
// The nearest existing parent is resolved, so a link out of the project is seen for a new file.
function real(file) {
  let head = path.resolve(file);
  const tail = [];
  while (head !== path.dirname(head)) {
    try {
      return path.join(fs.realpathSync(head), ...tail);
    } catch (error) {
      tail.unshift(path.basename(head));
      head = path.dirname(head);
    }
  }
  return path.join(head, ...tail);
}

function under(file, root) {
  return file === root || file.startsWith(root.endsWith(path.sep) ? root : root + path.sep);
}

// Outside the project, or the plugin's own records: work orders are written BEFORE the spawn.
function exempt(file, project) {
  const full = real(path.resolve(project, file));
  const home = real(project);
  return !under(full, home) || under(full, path.join(home, ".opencode", "workforce"));
}

const PATH_TOKEN = /(?<![\w.:/~$}\\-])(?:~|\$HOME|\$\{HOME\})?\/[\w.@%+-][\w./@%+-]*/g;
const PATH_LITERAL = /['"]((?:~|\$HOME|\$\{HOME\})?\/[\w.@%+-]+(?:\/[\w.@%+-]*)*)['"]/g;
const PARENT_TOKEN = /(?<![\w.:/~$}\\-])\.\.(?:\/[\w.@%+-]*)*(?![\w.@%+-])/g;
const CHDIR = /(?:^|[\s;&|(])(?:cd|pushd)(?![\w-])(?:\s+([^\s;&|)]+))?/;

// A shell command's target cannot be resolved from its text, so one that names any place outside
// the project is let through. A wrong allow costs nothing; a wrong stop costs a round trip.
export function namesElsewhere(command, cwd, project) {
  const text = String(command || "");
  if (text.indexOf(".opencode/workforce/") !== -1 || text.indexOf("mktemp") !== -1) return true;
  const base = path.resolve(project, cwd || ".");
  if (!under(real(base), real(project))) return true;
  const code = text.replace(HEREDOC, "\n").replace(QUOTED, " ");
  const named = (code.match(PATH_TOKEN) || [])
    .concat(Array.from(text.matchAll(PATH_LITERAL), (hit) => hit[1]))
    .map((token) => token.replace(/^(?:~|\$HOME|\$\{HOME\})/, os.homedir()))
    .filter((token) => !token.startsWith("/dev/"));
  // A `..` before the first `cd`, or in it, starts from the shell's own directory. After it the
  // base is unknown, and it stays a project edit.
  const moved = CHDIR.exec(code);
  const head = moved ? code.slice(0, moved.index) + " " + (moved[1] || "") : code;
  const climbed = (head.match(PARENT_TOKEN) || []).map((token) => path.resolve(base, token));
  return named.concat(climbed).some((file) => exempt(file, project));
}

export function changesProject(tool, input, project) {
  const name = String(tool || "").toLowerCase();
  const value = input || {};
  if (EDIT_TOOLS.indexOf(name) !== -1) {
    return typeof value.path === "string" && value.path !== "" && !exempt(value.path, project);
  }
  return name === "shell" && shellChangesFiles(value.command) &&
    !namesElsewhere(value.command, value.workdir, project);
}

// The reason this main-session call is refused, or "". `turn` is `{spawned, told}` for the
// message being worked, and `told` is set here so the reason and the once-only rule agree.
export function refuse(tool, input, { project, roles, turn }) {
  const value = input || {};
  const wait = Number(value.timeout);
  if (String(tool || "").toLowerCase() === "shell" && value.background !== true &&
      wait > HOST_DEFAULT_TIMEOUT_MS) {
    return LONG_REASON.replace("{seconds}", String(Math.round(wait / 1000)));
  }
  if (!roles.length || !turn || turn.spawned || turn.told) return "";
  if (!changesProject(tool, value, project)) return "";
  turn.told = true;
  return EDIT_REASON.replace("{roles}", roles.join(", "));
}

// ---- the heavy-job queue (`owf/bin/wf-heavy`) ----
const HERE = path.dirname(fileURLToPath(import.meta.url));

// Installed beside the plugin at `<config>/bin`, or in this repository at `owf/bin`.
export function heavyScript() {
  for (const at of [process.env.OWF_HEAVY_BIN, path.join(HERE, "..", "..", "bin", "wf-heavy"),
                    path.join(HERE, "..", "bin", "wf-heavy")]) {
    if (at && fs.existsSync(at)) return at;
  }
  return null;
}

// The words some heavy command names, read out of the script's own PREFILTER rather than copied,
// so the two cannot drift and a light command never pays for a process. Null when unreadable.
export function heavyHint(script) {
  try {
    const found = /^PREFILTER = re\.compile\(([\s\S]*?), re\.I\)$/m
      .exec(fs.readFileSync(script, "utf8"));
    const parts = Array.from(found[1].matchAll(/r"([^"]*)"/g), (hit) => hit[1]);
    return parts.length ? new RegExp(parts.join(""), "i") : null;
  } catch (error) {
    return null;
  }
}

// Run the script with one call on stdin and read its one JSON line. Any failure is `{}`, which
// lets the call run. `started` receives the process, so an interrupted turn can end its wait.
export function askHeavy(script, mode, call, started) {
  return new Promise((resolve) => {
    let out = "";
    try {
      const child = spawn("python3", [script, mode], { stdio: ["pipe", "pipe", "ignore"] });
      if (started) started(child);
      child.on("error", () => resolve({}));
      child.stdin.on("error", () => {});
      child.stdout.on("data", (piece) => { out += piece; });
      child.on("close", () => {
        try {
          resolve(JSON.parse(out) || {});
        } catch (error) {
          resolve({});
        }
      });
      child.stdin.end(JSON.stringify(call));
    } catch (error) {
      resolve({});
    }
  });
}

// Watch one background call's graphics time until it ends (`--watch`). The process outlives this
// call and is the server's child, which is how it knows the server is still there.
export function watchJob(script, call) {
  try {
    const child = spawn("python3", [script, "--watch"],
                        { detached: true, stdio: ["pipe", "ignore", "ignore"] });
    child.on("error", () => {});
    child.stdin.on("error", () => {});
    child.stdin.end(JSON.stringify(call));
    child.unref();
  } catch (error) {
    // A job nobody watches is the case before this existed.
  }
}

// The sessions with a notice of a job that is holding the graphics chip right now. The lane is
// found as `wf-heavy.lane_base` finds it, and it also holds Claude Code's notices, so the caller
// takes only the sessions it owns.
export function heldNotices() {
  const run = process.env.XDG_RUNTIME_DIR;
  const lane = process.env.WF_HEAVY_DIR || (run && fs.existsSync(run)
    ? path.join(run, "wf-heavy")
    : path.join(os.tmpdir(), "wf-heavy-" + (process.getuid ? process.getuid() : "")));
  const found = new Set();
  try {
    for (const name of fs.readdirSync(lane)) {
      if (!name.startsWith("note-") || !name.endsWith("-hot.json")) continue;
      const session = JSON.parse(fs.readFileSync(path.join(lane, name), "utf8")).session;
      if (typeof session === "string" && session) found.add(session);
    }
  } catch (error) {
    // No lane yet, or a notice taken while it was being read: the next look finds the rest.
  }
  return Array.from(found);
}
