// seating — which jurors a finished turn summons, and why.
//
// The jury is expensive, so it is not seated on every turn. The rule is the one measured in
// claude-workforce/workforce/references/senses.md § The jury:
//
//   1. A docket taken from the user's own words, before any answer existed, is always tried.
//   2. A claim the REPLY trips. Six trips are ported. `absence` and `universal` are claims
//      about a whole set ("there is no other hook", "the only place"), and their zero count
//      ALSO gates (`gateTrips`), at the source's measured 0.5% and 1.5% false-positive rates.
//      `quantified` and `relayed` (senses.md § Quantified and relayed claims), `handback`
//      (a turn opened by injected testimony, senses.md § A turn that starts from a worker's
//      report), and `image` (senses.md § An image is judged where it is shown) seat only:
//      a seat costs one jury call, a block costs the user a round trip.
//   3. A turn with no docket at all keeps the blind sample: 1 in 20, four times as often on a
//      turn that wrote to the tree, and it is assigned the two senses that need no channel
//      (`smell`, `intuition`). Classification must not be the only door to the jury.
//
// The patterns are ported from wf-widen:2422-2508 and wf-turn-ledger:244-253, with the host's
// lowercase tool names. This module never runs the jury and never writes; it answers one
// question, and `owf/plugin/jury.js` does the rest. The blind rate comes from
// owf/data/thresholds.json, which records it as inherited (G2), not measured here.

import crypto from "node:crypto";
import fs from "node:fs";
import { fileURLToPath } from "node:url";

export const SEAT_ONLY_TRIPS = ["quantified", "relayed", "handback", "image"];
export const BLIND_DOCKET = ["smell", "intuition"];

// loadThresholds reads the recorded budgets. The plugin lives in two layouts (the repository
// and the install), so the same two candidates as loadTable are tried; OWF_THRESHOLDS
// overrides both for a probe. A caller that cannot read it passes blind 0 rather than
// inventing a spend.
export function loadThresholds() {
  const candidates = [];
  if (process.env.OWF_THRESHOLDS) candidates.push(process.env.OWF_THRESHOLDS);
  candidates.push(fileURLToPath(new URL("../../skills/workforce/data/thresholds.json", import.meta.url)));
  candidates.push(fileURLToPath(new URL("../data/thresholds.json", import.meta.url)));
  for (const path of candidates) {
    try {
      if (fs.existsSync(path)) return JSON.parse(fs.readFileSync(path, "utf8"));
    } catch (error) {
      console.error("seating: cannot read " + path + ": " + error);
    }
  }
  throw new Error("seating: thresholds.json not found (tried " + candidates.join(", ") + ")");
}

// The sense that settles each trip (wf-widen CLAIM_SENSE).
export const TRIP_SENSE = {
  absence: "taste",
  universal: "taste",
  quantified: "taste",
  relayed: "sight",
  image: "sight",
};
// The trips that SEAT ONLY, never gate (wf-widen:2423). `absence` and `universal` are missing
// here on purpose: they are the two whose zero count blocks.
export const JURY_ONLY_TRIPS = ["quantified", "relayed", "handback", "image"];
export const HANDBACK_DOCKET = ["sight", "intuition"];

// The trip hits the gate adds to a turn's docket: every trip outside JURY_ONLY_TRIPS, in the
// shape gate.js reads (`kind`, `sense`, `juryOnly`).
export function gateTrips(trips) {
  return (Array.isArray(trips) ? trips : [])
    .filter((trip) => JURY_ONLY_TRIPS.indexOf(trip) === -1 && TRIP_SENSE[trip])
    .map((trip) => ({ kind: trip, sense: TRIP_SENSE[trip], juryOnly: false }));
}

const IMAGE_EXTS = "png|jpe?g|webp|gif|avif|heic|heif|tiff?|bmp";
const IMAGE_PATH = new RegExp(
  "(?<![\\w%/.${}-])((?:[\\w~.%+@${}-]*/)*[\\w~.%+@-]+\\.(?:" + IMAGE_EXTS + "))(?![-\\w])",
  "gi"
);
const EMBED = new RegExp(
  "!\\[[^\\]\\n]*\\]\\(\\s*<?([^)\\s>]+)" +
  "|<img\\b[^>]*?\\bsrc\\s*=\\s*[\"']?([^\"'\\s>]+)" +
  "|\\b(?:src|srcset|poster|href)\\s*=\\s*[\"']?([^\"'\\s>,]+\\.(?:" + IMAGE_EXTS + "|svg))" +
  "|url\\(\\s*[\"']?([^\"')\\s]+\\.(?:" + IMAGE_EXTS + "|svg))",
  "gi"
);
const IMAGE_FILE = new RegExp("\\.(?:" + IMAGE_EXTS + "|svg)$", "i");
const CAPTURE = /screenshot|snapshot/i;
const LISTING_SEGMENT =
  /^\s*(?:sudo\s+)?(?:rm|rmdir|ls|eza|exa|stat|du|file|test|\[)\b/i;
const SEGMENT = /&&|\|\||[;|\n]/;
const WORD = /[a-z0-9]+/g;
const SENTENCE = /(?<=[.!?:;])\s+|\n+/;
const QUOTED = /["\u201c\u201d][^"\u201c\u201d\n]{6,200}["\u201c\u201d]/g;
const RELAY_RUN = 4;
const TESTIMONY_MAX = 2000;
const IMAGES_MAX = 12;
const PLACED_MAX = 8;

const QDET = "(?:the|our|my|your|these|those|its|their|them|us|all)";
export const QUANTIFIED = new RegExp(
  "\\bnone of " + QDET + "\\b" +
  "|\\bthe only (?:[a-z-]+ ){0,3}?[a-z-]+ (?:we|i|you|they|that|which|in|on|of|left|here|there)\\b" +
  "|\\bno (?:[a-z-]+ ){1,4}?(?:has|have|had|shows?|showed|meets?|met|matches|matched|carries" +
  "|carried|holds?|held|contains?|fits?)\\b" +
  "|\\bnot (?:one|a single)\\b",
  "i"
);

export const CARDINAL = new RegExp(
  "\\b(?:\\d+(?:\\.\\d+)?|one|two|three|four|five|six|seven|eight|nine|ten" +
  "|eleven|twelve|both|all|every|each)\\b",
  "gi"
);

// A claim about what the tree HOLDS: the phrases must sit within 70 characters of a project
// noun, because "the only reason" is prose and "the only hook" is a claim the tree answers
// (wf-turn-ledger:218-233). ABSENCE reads the code-masked reply, quotes included; UNIVERSAL
// reads the same text with quoted spans blanked too. The two share a pattern and differ only
// in that input, which is the source's `claim_trips` (`wf-widen:2498-2501`): a quoted "there
// is no other hook" is an absence claim the turn repeats, not a universal claim of its own.
// Both are measured: absence 0.5% false positives, universal 1.5%, over 1,495 turns.
const PROJECT_NOUN =
  "file|files|script|scripts|command|commands|hook|hooks|procedure|procedures" +
  "|path|paths|skill|skills|agent|agents|handbook|handbooks|org|repo|repository" +
  "|reference|references|manifest|assertion|assertions|check|checks|employee";
const SET_PHRASE =
  "the only|no other|the sole|only way|only place|there is no|there are no" +
  "|does(?:n't| not) need|was never|were never";
export const ABSENCE = new RegExp(
  "\\b(?:" + SET_PHRASE + ")\\b[^.\\n]{0,70}?\\b(?:" + PROJECT_NOUN + ")\\b" +
  "|\\b(?:" + PROJECT_NOUN + ")\\b[^.\\n]{0,70}?\\b(?:" + SET_PHRASE + ")\\b",
  "i"
);
export const UNIVERSAL = ABSENCE;

// A declared hold that makes no claim (wf-widen:768-790). A hold that also reports a result
// is tried: the result is what the jury should read.
export const WAITING = new RegExp(
  "\\b(?:holding|hold)\\b[^.\\n]{0,40}\\b(?:for|until|on)\\b" +
  "|\\bwaiting (?:on|for)\\b" +
  "|\\bblocked on\\b[^.\\n]{0,60}\\b(?:agents?|batch|background|tasks?|run|runs|gate|gates)\\b" +
  "|\\bstill (?:running|in flight|working)\\b" +
  "|\\b(?:let|letting) (?:it|them|those|the \\w+) finish\\b" +
  "|\\bcontinuing to wait\\b" +
  "|\\b(?:is|are|['\u2019]s|['\u2019]re) (?:now |currently )?(?:still )?" +
  "(?:running|checking|reviewing|re-?checking|re-?sweeping|sweeping|gathering" +
  "|verifying|in progress|under way|underway)\\b" +
  "|\\bstill (?:reviewing|checking|verifying|gathering|going)\\b" +
  "|\\b(?:when|once|after|as|until)\\b[^.\\n]{0,40}" +
  "\\b(?:comes? back|passes|lands|stops?|finishes|returns?|reports? back)\\b" +
  "|\\b(?:when|once|after|until)\\b[^.\\n]{0,40}" +
  "\\b(?:runs?|agents?|batch(?:es)?|tasks?|reviews?|checks?|gates?|sweeps?|surveys?)\\b",
  "i"
);

// maskCode blanks fenced and inline code so a quoted command is not read as a claim.
export function maskCode(text) {
  return String(text || "")
    .replace(/```[\s\S]*?```/g, (match) => " ".repeat(match.length))
    .replace(/`[^`\n]*`/g, (match) => " ".repeat(match.length));
}

function sentences(text) {
  return String(text || "")
    .split(SENTENCE)
    .map((line) => line.trim())
    .filter(Boolean);
}

// A reply that only asks the user a question passes nothing on.
export function questionOnly(reply) {
  const said = sentences(maskCode(reply));
  return said.length > 0 && said.every((line) => line.endsWith("?"));
}

// A reply that only says what it is waiting on, or asks, makes no claim to pass on.
export function holdOnly(reply) {
  const said = sentences(maskCode(reply));
  return said.length > 0 && said.every((line) => WAITING.test(line) || line.endsWith("?"));
}

function wordRuns(text) {
  const words = String(text || "").toLowerCase().match(WORD) || [];
  const runs = new Set();
  for (let index = 0; index + RELAY_RUN <= words.length; index += 1) {
    runs.add(words.slice(index, index + RELAY_RUN).join(" "));
  }
  return runs;
}

function cardinals(text) {
  CARDINAL.lastIndex = 0;
  const out = new Set();
  let match = CARDINAL.exec(String(text || ""));
  while (match) {
    out.add(match[0].toLowerCase());
    match = CARDINAL.exec(String(text || ""));
  }
  return out;
}

// relayedClaims: a reply sentence that restates a counted or quantified claim from the
// testimony it was handed, and carries a count or quantifier THE TESTIMONY ALSO CARRIES.
// The count must come from the hand-back, not from the user's own ask.
export function relayedClaims(reply, testimony) {
  if (!reply || !testimony) return [];
  const said = String(testimony).slice(0, TESTIMONY_MAX);
  const runs = wordRuns(said);
  const counts = cardinals(said);
  const quantified = QUANTIFIED.test(said);
  const out = [];
  for (const line of sentences(maskCode(reply))) {
    const shared = wordRuns(line);
    let common = false;
    for (const run of runs) {
      if (shared.has(run)) {
        common = true;
        break;
      }
    }
    if (!common) continue;
    let carries = false;
    for (const count of cardinals(line)) {
      if (counts.has(count)) {
        carries = true;
        break;
      }
    }
    if (carries || (quantified && QUANTIFIED.test(line))) out.push(line);
  }
  return out;
}

function newText(name, input) {
  if (name === "write") return [input.content, input.text];
  if (name === "edit") return [input.new_string, input.newString, input.text];
  if (name === "patch") return [input.patch, input.text, input.content];
  return [];
}

function targetOf(input) {
  return input.path || input.file_path || input.filePath || null;
}

function pushUnique(list, value, limit) {
  if (typeof value !== "string" || !value) return;
  if (list.indexOf(value) !== -1) return;
  if (list.length >= limit) return;
  list.push(value);
}

// imageWork reads the turn's tool calls, never its prose (senses.md § An image is judged
// where it is shown). `rows` is collectTurn's evidence array.
export function imageWork(rows, testimony, reply) {
  const files = [];
  const placedIn = [];
  const read = [];

  for (const row of rows || []) {
    const name = String((row && row.name) || "").toLowerCase();
    const input = row && row.input && typeof row.input === "object" ? row.input : {};
    if (name === "read") {
      const target = targetOf(input);
      if (typeof target === "string" && IMAGE_FILE.test(target)) pushUnique(read, target, IMAGES_MAX);
      continue;
    }
    if (name === "grep" || name === "glob" || name === "list" ||
        name === "webfetch" || name === "websearch" ||
        name === "task" || name === "subagent" || name === "agent" ||
        CAPTURE.test(name)) {
      continue;
    }
    if (name === "write" || name === "edit" || name === "patch") {
      const target = targetOf(input);
      if (typeof target === "string" && IMAGE_FILE.test(target)) {
        pushUnique(files, target, IMAGES_MAX);
        continue;
      }
      for (const text of newText(name, input)) {
        if (typeof text !== "string") continue;
        EMBED.lastIndex = 0;
        let match = EMBED.exec(text);
        while (match) {
          const found = match.slice(1).find(Boolean);
          if (found) pushUnique(files, found, IMAGES_MAX);
          pushUnique(placedIn, target, PLACED_MAX);
          match = EMBED.exec(text);
        }
      }
      continue;
    }
    if (name === "shell") {
      const command = typeof input.command === "string" ? input.command : "";
      for (const segment of command.split(SEGMENT)) {
        if (LISTING_SEGMENT.test(segment) || CAPTURE.test(segment)) continue;
        IMAGE_PATH.lastIndex = 0;
        let match = IMAGE_PATH.exec(segment);
        while (match) {
          pushUnique(files, match[1], IMAGES_MAX);
          match = IMAGE_PATH.exec(segment);
        }
      }
      continue;
    }
    let body = "";
    try {
      body = JSON.stringify(input);
    } catch (error) {
      body = "";
    }
    IMAGE_PATH.lastIndex = 0;
    let match = IMAGE_PATH.exec(body);
    while (match) {
      pushUnique(files, match[1], IMAGES_MAX);
      match = IMAGE_PATH.exec(body);
    }
  }

  const said = String(reply || "").toLowerCase();
  for (const path of read) {
    const base = path.split("/").pop().toLowerCase();
    if (base && said.indexOf(base) !== -1) pushUnique(files, path, IMAGES_MAX);
  }
  if (testimony) {
    const text = String(testimony).slice(0, TESTIMONY_MAX);
    IMAGE_PATH.lastIndex = 0;
    let match = IMAGE_PATH.exec(text);
    while (match) {
      pushUnique(files, match[1], IMAGES_MAX);
      match = IMAGE_PATH.exec(text);
    }
  }
  return { files: files, placedIn: placedIn };
}

// claimTrips: every claim the reply trips, in the upstream order. `injected` is the ask's
// own marker (the prompt hook classified the opening message as injected testimony).
export function claimTrips(input) {
  const source = input || {};
  const reply = source.reply || "";
  const testimony = source.testimony || "";
  const masked = maskCode(reply);
  const unquoted = masked.replace(QUOTED, (match) => " ".repeat(match.length));
  const trips = [];

  if (ABSENCE.test(masked)) trips.push("absence");
  if (UNIVERSAL.test(unquoted)) trips.push("universal");
  if (QUANTIFIED.test(unquoted)) trips.push("quantified");
  if (source.injected && testimony && relayedClaims(reply, testimony).length) {
    trips.push("relayed");
  }
  if (!trips.length && source.injected && testimony &&
      !questionOnly(reply) && !holdOnly(reply)) {
    trips.push("handback");
  }
  const images = imageWork(source.evidence, source.injected ? testimony : "", reply);
  if (images.files.length) trips.push("image");
  return { trips: trips, images: images };
}

// blindRate: the sample is 1 in `blind`, four times as often on a turn that changed the
// tree, because a wrong reading that was acted on is the risky case.
export function blindRate(blind, changedTree) {
  const rate = Number(blind) > 0 ? Math.floor(Number(blind)) : 0;
  if (rate <= 0) return 0;
  return changedTree ? Math.max(1, Math.floor(rate / 4)) : rate;
}

// The audit sample is 1 in `audit` for a turn whose only docket is a claim the reply
// tripped and that did not shut a channel (when one is shut the gate blocks instead). A
// docket from the user's words and a seat-only trip are always tried, so a sampled pass
// never lets a user-worded ask or a relayed claim go unread (wf-widen:3031-3042).
export function auditRate(audit) {
  const rate = audit === undefined ? 5 : Number(audit);
  return rate > 0 ? Math.floor(rate) : 0;
}

// The source's cost dials are environment variables (`WF_AUDIT_SAMPLE`, `WF_BLIND_SAMPLE`),
// with the recorded value as the default. 0 turns a sample off; an unreadable value keeps
// the default rather than inventing a spend.
export function sampleRate(name, fallback) {
  const raw = process.env[name];
  if (raw === undefined || raw === "") return fallback;
  const value = Number(raw);
  return Number.isFinite(value) && value >= 0 ? Math.floor(value) : fallback;
}

// seat answers which jurors to convene. It is pure except for the two sample hashes,
// which are deterministic in the reply, so a replay seats the same turn the same way.
export function seat(input) {
  const source = input || {};
  const ask = source.ask || {};
  const reply = source.reply || "";
  const injected = Boolean(ask.injected);
  const docket = Array.isArray(ask.senses) ? ask.senses.slice() : [];
  const claim = claimTrips({
    reply: reply,
    testimony: source.testimony || "",
    injected: injected,
    evidence: source.evidence || [],
  });

  const seats = [];
  const sources = [];
  const add = (sense, entry) => {
    if (!sense || seats.indexOf(sense) !== -1) return;
    seats.push(sense);
    sources.push(entry);
  };

  for (const trip of claim.trips) {
    if (trip === "handback") continue;
    const sense = TRIP_SENSE[trip];
    add(sense, { kind: "trip", name: trip, sense: sense });
  }
  for (const sense of docket) {
    add(sense, { kind: "docket", name: "ask", sense: sense });
  }
  // A hand-back seats only when nothing but image work did, and image work is not a claim
  // the hand-back made (wf-widen:2643-2648).
  const others = claim.trips.filter((trip) => trip !== "handback");
  const onlyImage = docket.length === 0 && others.every((trip) => trip === "image");
  if (claim.trips.indexOf("handback") !== -1 && onlyImage) {
    for (const sense of HANDBACK_DOCKET) {
      add(sense, { kind: "trip", name: "handback", sense: sense });
    }
  }

  // THE AUDIT SAMPLE. A seat that came only from a gating claim trip (`absence`,
  // `universal`) is priced at 1 in `samples.audit`, because auditing only the turns that
  // fail their own dispatch is the self-scoring bias: a turn that looks fine is then
  // judged by nothing but the session that produced it. A docket from the user's words, or
  // any seat-only trip, is tried every time (wf-widen:3004-3042).
  let sampled = false;
  const gating = claim.trips.some((trip) => JURY_ONLY_TRIPS.indexOf(trip) === -1);
  const always = docket.length > 0 ||
    claim.trips.some((trip) => JURY_ONLY_TRIPS.indexOf(trip) !== -1);
  if (seats.length && gating && !always) {
    const rate = auditRate(source.audit);
    const hit = rate > 0 &&
      crypto.createHash("sha256").update(String(reply)).digest()[0] % rate === 0;
    if (hit) sampled = true;
    else {
      seats.length = 0;
      sources.length = 0;
    }
  }

  const rate = blindRate(source.blind, Boolean(source.changedTree));
  if (!seats.length && reply && rate > 0) {
    const digest = crypto.createHash("sha256").update(String(reply)).digest();
    if (digest[1] % rate === 0) {
      sampled = true;
      for (const sense of BLIND_DOCKET) {
        add(sense, { kind: "blind", name: "no docket", sense: sense });
      }
    }
  }

  return {
    seats: seats,
    sources: sources,
    trips: claim.trips,
    docket: docket,
    sampled: sampled,
    images: claim.images.files.length ? claim.images : null,
  };
}
