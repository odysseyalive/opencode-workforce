// git: every git call the plugin makes by itself, in one place.
//
// The defect, reproduced on 2026-12-29: a project can come with its own `.git`, and its config can
// name a program for git to start. The report after an edit started seven of them: a file monitor, a
// text converter, a clean or process filter, a signature check, and the fetch of a missing object.
//
// The environment and `-c` outrank a repository's config. No switch turns a clean filter off, so a
// call made through here must not make git read a file of the working tree.

import { execFileSync } from "node:child_process";

export const TIMEOUT_MS = 4000;

const SAFE = ["-c", "core.fsmonitor=false", "-c", "safe.bareRepository=explicit",
              "-c", "log.showSignature=false"];
// These only say where the user's own config files are; every other GIT_* variable points git
// somewhere else.
const KEPT = ["GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM"];

function safeEnv() {
  const env = {};
  for (const [key, value] of Object.entries(process.env)) {
    if (!key.startsWith("GIT_") || KEPT.includes(key)) env[key] = value;
  }
  // The second is for a git too old to know the first: it may fetch by no protocol.
  return Object.assign(env, { GIT_NO_LAZY_FETCH: "1", GIT_ALLOW_PROTOCOL: "none", LC_ALL: "C" });
}

// The output, or null when git failed, is missing or took too long.
export function git(root, args, timeout) {
  try {
    return execFileSync("git", ["-C", root].concat(SAFE, args), {
      encoding: "utf8", timeout: timeout || TIMEOUT_MS, stdio: ["ignore", "pipe", "ignore"],
      maxBuffer: 64 * 1024 * 1024, // node's own 1 MiB is a blame of some thousand lines
      env: safeEnv(),
    });
  } catch (error) {
    return null;
  }
}
