// tz — a project's time zone, set on every shell the session runs.
//
// 8.5. OpenCode reads no settings file for a shell's environment, so a project that works
// in one zone has to state it where a hook can put it: `timezone` in the project's
// `opencode.json`, or the bare zone in `.opencode/workforce/timezone`. The hook sets
// `TZ` on `shell.hook("create.before")`, and a shell that already carries a `TZ` keeps it,
// because a command that sets its own zone means it.
//
// A zone the host does not know is refused rather than passed through: `TZ=Nonsense/Zone`
// makes `date` print UTC on glibc, which looks like a working setting and is not.

import path from "node:path";

import { MAX_OWN, readState } from "./files.js";

export const ZONE_FILE = path.join(".opencode", "workforce", "timezone");
export const ZONE = /^(?:UTC|[A-Za-z][A-Za-z0-9_+-]*(?:\/[A-Za-z0-9_+-]+)*)$/;

// The pattern alone takes any single word, a key or a password too, and the zone goes into the
// environment of every shell. So the name has to be one the runtime knows.
function isZone(text) {
  if (!ZONE.test(text)) return false;
  try {
    return Boolean(new Intl.DateTimeFormat("en", { timeZone: text }));
  } catch (error) {
    return false;
  }
}

export function projectZone(root, readConfig) {
  try {
    const text = readState(path.join(root, ZONE_FILE), MAX_OWN).trim();
    if (isZone(text)) return text;
  } catch (error) {
    // no file: fall through to the config
  }
  for (const config of readConfig(root) || []) {
    if (config && typeof config.timezone === "string" && isZone(config.timezone)) {
      return config.timezone;
    }
  }
  return null;
}

// Returns the env it set, so the caller can log what happened without reading the event.
export function applyZone(event, zone) {
  if (!zone || !event || !event.env) return null;
  if (typeof event.env.TZ === "string" && event.env.TZ.trim()) return null;
  event.env.TZ = zone;
  return zone;
}
