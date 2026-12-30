// git: every git call the plugin makes by itself, in one place.
//
// The defect, reproduced on 2026-12-29: a project can come with its own `.git`, and its config can
// name a program for git to start. The report after an edit started seven of them: a file monitor, a
// text converter, a clean or process filter, a signature check, and the fetch of a missing object.
//
// The environment and `-c` outrank a repository's config. No switch turns a clean filter off, so a
// call made through here must not make git read a file of the working tree.
//
// The second defect, measured on 2026-12-29 with git 2.56: a prepared `.git` can also make git take
// all the memory there is, by a link to /dev/zero at its grafts, alternates, commondir or branch, or
// as blame.ignoreRevsFile. No list of such files is complete, so the process gets a limit, and the
// switches only keep the report for the traps they cure. An honest repository of 4,400 commits needs
// 17 MB. macOS has no such limit, and there only the time runs out.

import { execFileSync } from "node:child_process";

export const TIMEOUT_MS = 4000;
export const MEMORY_KB = 1024 * 1024;
export const REST_MS = 10 * 60 * 1000;

const LIMITED = "ulimit -v " + MEMORY_KB + " 2>/dev/null; exec git \"$@\"";

const SAFE = ["-c", "core.fsmonitor=false", "-c", "safe.bareRepository=explicit",
              "-c", "log.showSignature=false", "-c", "mailmap.file=",
              // A big pack is read in windows, so it fits under the limit.
              "-c", "core.packedGitWindowSize=32m", "-c", "core.packedGitLimit=256m"];
// These only say where the user's own config files are; every other GIT_* variable points git
// somewhere else.
const KEPT = ["GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM"];

function safeEnv() {
  const env = {};
  for (const [key, value] of Object.entries(process.env)) {
    if (!key.startsWith("GIT_") || KEPT.includes(key)) env[key] = value;
  }
  // The second is for a git too old to know the first: it may fetch by no protocol.
  return Object.assign(env, { GIT_NO_LAZY_FETCH: "1", GIT_ALLOW_PROTOCOL: "none", LC_ALL: "C",
    GIT_GRAFT_FILE: "/dev/null" });
}

// The calls that ran out of memory or time, and when each may be tried again: one of them is made at
// every prompt.
const resting = new Map();

// The output, or null when git failed, is missing or took too long.
export function git(root, args, timeout, encoding) {
  const call = JSON.stringify([root, args]);
  if (Date.now() < (resting.get(call) || 0)) return null;
  resting.delete(call);
  try {
    return execFileSync("/bin/sh", ["-c", LIMITED, "git", "-C", root].concat(SAFE, args), {
      encoding: encoding || "utf8", timeout: timeout || TIMEOUT_MS, stdio: ["ignore", "pipe", "pipe"],
      maxBuffer: 64 * 1024 * 1024, // node's own 1 MiB is a blame of some thousand lines
      env: safeEnv(),
    });
  } catch (error) {
    if (error.code === "ETIMEDOUT" || /out of memory|cannot allocate memory/i.test(error.stderr || "")) {
      resting.set(call, Date.now() + REST_MS);
    }
    return null;
  }
}
