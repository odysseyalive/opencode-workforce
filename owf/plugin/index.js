// index — the ledger and the gate. It counts what the turn did; on the turn-end event
// (`session.execution.succeeded`, F9) it compares the ask's docket with those counts and,
// when a blocking channel is untouched, sends exactly one synthetic continuation.
//
// Loaded by the host without being called. The measured hooks:
//   session prompt  (F5/F6) starts a turn and tags the ask
//   tool execute.after (F7) appends one entry per call and updates the live counts
//   session.execution.succeeded (F9) ends the turn; the gate reads the counts here
//
// State is one JSONL file per session under <project>/.opencode/workforce/ledger/.
// Append-only, one record per line: a failed write is reported to the server log and
// never thrown into the turn. A bookkeeping hook that wedges a session is worse than
// the defect it watches.

import fs from "node:fs";
import { spawn } from "node:child_process";
import path from "node:path";
import crypto from "node:crypto";
import os from "node:os";

import { SENSES, addToCounts, classify, emptyCounts, summariseInput } from "./ledger.js";
import { decide as decideDirectives, readFile as readDirectiveFile } from "./directives.js";
import { REMINDER, REMINDER_KEY, ensureDirs, jobNote, jobRows } from "./heal.js";
import { ENTRY_KEY, dispatchLine, installedAgents, readChart, roleSlugs } from "./dispatch.js";
import { applyZone, projectZone } from "./tz.js";
import { classifyPrompt, loadTable } from "./classify.js";
import { decide, blockingSenses, gateLine, planCheck, waitingOnParts } from "./gate.js";
import { attachOutputs, collectTurn, composePrompt, incidentJurors, modelRef, runJuror,
         verdictRecord, shouldContinue, continuationReason, juryRounds, modelsRan } from "./jury.js";
import { sessionRecord } from "./record.js";
import { ENTRY_KEY as WORKLIST_KEY, render as renderWorkList } from "./worklist.js";
import { absorbFile as absorbAsks, absorbCarried, carry as carryAsks,
         ASKS_RULES, foreignCarried, headLine as asksHead, indexRows, indexText, openFile as openAsks,
         askWords, briefLine, carryFile, carryLine, fromAgent, landFile as landAsks, opensIssue,
         staleRow,
         countAsks, sectionCount, asksLine,
         orderRows, peerFrom, peerWords, pathFor as asksPath, pruneFile, readFile as readAsksFile,
         relatedIssue, reminderLine, restoreCarried, syncHolds, untitledIssues, wantsChecklist,
         itemHeld, workingLabel } from "./asks.js";
import { ENTRY_KEY as JURYLINE_KEY, parseLast, render as renderJuryLine } from "./juryline.js";
import { ENTRY_KEY as WIDENLINE_KEY, render as renderWidenLine } from "./widenline.js";
import { claimTrips, gateTrips, loadThresholds, sampleRate, seat } from "./seating.js";
import { fetchDenied, fetchReason } from "./guards.js";
import { readPlain, report as codeOrigin } from "./code-origin.js";
import { appendState, MAX_JOB, MAX_STATE, readProject, readKept, readState, readStateEnd, removeState,
         stateFolder, takeAside, takeRefusals, takeReplaced, tooDeep, writeState } from "./files.js";
import { stdinWarning } from "./warnings.js";
import { unfinished } from "./stop.js";
import { orderExpectation } from "./subagent.js";
import { askHeavy, heavyHint, heavyScript, heldNotices, refuse, watchJob } from "./precall.js";
import { cutNote, markCut, refuseSpawn, stepNotice, usableCap } from "./turn-budget.js";
import { continuationState, turnEnd } from "./turn-end.js";
import { listInstruments, unusedInstruments, usedNames } from "./instruments.js";
import { stateLine as staleLine, gitHead } from "./stale.js";
import { effectiveIssue, liveItems, openRows, shouldContinue as worklistContinue,
         waitsForUser, MAX_CONTINUES } from "./worklist-continue.js";
import { memoryFiles, note as memoryNote, readLedger as readMemoryLedger,
         uncarried } from "./memory.js";
import { absorb, carriedDocket, closeFinished, currentIssue, emptyLedger, healEmpty,
         judgeIssue, markReturned, markStarted, openIssue, ownIssue, readLedger, recordSpawn, toJSON,
         trackMessage, turnIssue, SPAWN_TOOLS } from "./issues.js";

const VERSION = 1;
// The checklist instruction and the display are two entries: one tells the session which
// file to write, the other is the list it shows. Separate keys so replacing the display
// never drops the sentence that produced it.
const ASKS_KEY = "owf.asks";
const ASKS_RULES_KEY = "owf.asks.rules";
const SESSION_ID = /^ses_[A-Za-z0-9_]{1,80}$/;
const GATELINE_KEY = "owf.gateline";
const QUESTION_KEY = "owf.question";
const QUESTION_RULE = "When you need to ask the user a question or a choice from them, call " +
  "the `question` tool so it opens the question chooser they can catch and answer; do not " +
  "ask it only in prose. Return `QUESTION: ...` only when the tool is unavailable.";
const OFF = process.env.OWF_LEDGER === "off";
const GATE_OFF = process.env.OWF_GATE === "off";
const JURY_OFF = process.env.OWF_JURY === "off";
const ISSUES_OFF = process.env.OWF_ISSUES === "off";
const DIRECTIVES_OFF = process.env.OWF_DIRECTIVES === "off";
const HEAL_OFF = process.env.OWF_HEAL === "off";
const DISPATCH_OFF = process.env.OWF_DISPATCH === "off";
const TZ_OFF = process.env.OWF_TZ === "off";
const WORKLIST_OFF = process.env.OWF_WORKLIST === "off";
const PRECALL_OFF = process.env.OWF_PRECALL === "off";
const HEAVY_OFF = process.env.OWF_HEAVY === "off";
const NESTED = process.env.OWF_NESTED === "1";

function stateRoot(ctx) {
  if (process.env.OWF_STATE_DIR) return process.env.OWF_STATE_DIR;
  return path.join(ctx.location.directory, ".opencode", "workforce", "ledger");
}

function flagPath(ctx) {
  if (process.env.OWF_FLAG_FILE) return process.env.OWF_FLAG_FILE;
  return path.join(ctx.location.directory, ".opencode", "workforce", "flags.jsonl");
}

function juryRoot(ctx) {
  if (process.env.OWF_JURY_DIR) return process.env.OWF_JURY_DIR;
  return path.join(ctx.location.directory, ".opencode", "workforce", "jury");
}

function widenRoot(ctx) {
  if (process.env.OWF_WIDEN_DIR) return process.env.OWF_WIDEN_DIR;
  return path.join(ctx.location.directory, ".opencode", "workforce", "widen");
}

function issuesRoot(ctx) {
  if (process.env.OWF_ISSUES_DIR) return process.env.OWF_ISSUES_DIR;
  return path.join(ctx.location.directory, ".opencode", "workforce", "issues");
}

// The per-message checklists live beside the ledgers, not inside them: one directory per
// kind, so a reader of either never walks the other's files.
function asksRoot(ctx) {
  if (process.env.OWF_ASKS_DIR) return process.env.OWF_ASKS_DIR;
  return path.join(ctx.location.directory, ".opencode", "workforce", "asks");
}

const CONFIG_FILES = ["opencode.json", "opencode.jsonc", ".opencode/opencode.json",
                      ".opencode/opencode.jsonc"];

// Config is read on each turn, so a switch works without a restart. A malformed file is
// ignored rather than treated as off: the gate stays on its measured default.
function projectConfigs(root) {
  const out = [];
  for (const name of CONFIG_FILES) {
    const file = path.join(root, name);
    if (!fs.existsSync(file)) continue;
    try {
      const text = readProject(file)
        .split("\n").filter((line) => !line.trim().startsWith("//")).join("\n");
      out.push(JSON.parse(text));
    } catch (error) {
      // A config this plugin cannot parse is not a reason to switch anything off.
    }
  }
  return out;
}

// A per-project kill switch: `"gate": false` in opencode.json or .opencode/opencode.json.
function configOff(root, key) {
  for (const data of projectConfigs(root)) {
    if (data && data[key] === false) return true;
  }
  return false;
}

function gateEnabled(root) {
  return !configOff(root, "gate");
}

// The jury is off unless G3 turns it on (owf/data/thresholds.json § jury). `OWF_JURY=on`
// forces it on for a probe, `off` silences it, and a project can opt in with `"jury": true`
// without changing the machine default.
function juryEnabled(root, fallback) {
  if (process.env.OWF_JURY === "on") return true;
  if (process.env.OWF_JURY === "off") return false;
  for (const data of projectConfigs(root)) {
    if (data && typeof data.jury === "boolean") return data.jury;
  }
  return Boolean(fallback);
}

function safeID(value) {
  const text = String(value || "unknown");
  return text.replace(/[^A-Za-z0-9._-]/g, "_").slice(0, 120) || "unknown";
}

function isJuror(agent) {
  return String(agent || "") === "owf-juror";
}

// 4,000 characters per call: enough for a failing test's assertion or a diff hunk, bounded so
// one runaway output cannot crowd the rest out of the evidence block.
const OUTPUT_MAX = 4000;

function resultText(result) {
  const value = result || {};
  let text = "";
  if (Array.isArray(value.content)) {
    text = value.content.map((part) => (part && typeof part.text === "string" ? part.text : ""))
      .join("\n");
  }
  if (!text && value.output) {
    text = typeof value.output === "string" ? value.output
      : (typeof value.output.output === "string" ? value.output.output
        : (typeof value.output.content === "string" ? value.output.content : ""));
  }
  const clean = String(text || "").replace(/\s+$/, "");
  return clean.length > OUTPUT_MAX ? clean.slice(0, OUTPUT_MAX) + " ... (truncated)" : clean;
}

function digest(text) {
  return crypto.createHash("sha256").update(String(text || "")).digest("hex");
}

function now() {
  return new Date().toISOString();
}

export default {
  id: "owf.ledger",
  async setup(ctx) {
    if (OFF || NESTED) return;

    const root = stateRoot(ctx);
    const turns = new Map();
    const live = new Map();
    const inert = new Set();
    // The resolved active model per session, from the context hook's `event.model` (the
    // source for it on v2.6.6; `ctx.session.get` does not reliably carry `model`).
    const models = new Map();
    // The newest juror record `at` already published for a session (5.11): a verdict is said
    // once, and the next prompt clears the entry instead of repeating it.
    const shownJury = new Map();
    const shownWiden = new Map();
    let table = null;
    try {
      table = loadTable();
    } catch (error) {
      // The ledger still counts without the table. A missing table is reported once at
      // load, never per turn, and never thrown into a prompt.
      console.error("owf.ledger: " + error.message);
    }

    // The blind rate and the product default come from the recorded G2/G3 data, so turning
    // the jury on after G3 is one edit there, not a code change. A missing file disables
    // the blind sample rather than inventing a spend.
    let thresholds = null;
    try {
      thresholds = loadThresholds();
    } catch (error) {
      console.error("owf.jury: " + error.message);
    }
    const blind = sampleRate("OWF_BLIND_SAMPLE",
      thresholds && thresholds.samples && Number(thresholds.samples.blind) > 0
        ? Number(thresholds.samples.blind) : 0);
    // The audit sample (1 in 5) prices a turn whose only docket is a claim the reply
    // tripped; a docket from the user's words or a seat-only trip is always tried.
    const audit = sampleRate("OWF_AUDIT_SAMPLE",
      thresholds && thresholds.samples && Number(thresholds.samples.audit) > 0
        ? Number(thresholds.samples.audit) : 5);
    const juryDefault = Boolean(thresholds && thresholds.jury && thresholds.jury.enabled);

    function fileFor(sessionID) {
      return path.join(root, safeID(sessionID) + ".jsonl");
    }

    function lastTurn(sessionID) {
      if (turns.has(sessionID)) return turns.get(sessionID);
      let turn = 0;
      try {
        const text = readStateEnd(fileFor(sessionID));
        for (const line of text.split("\n")) {
          if (!line.trim()) continue;
          try {
            const record = JSON.parse(line);
            if (record && record.record === "turn" && typeof record.turn === "number") {
              turn = Math.max(turn, record.turn);
            }
          } catch (error) {
            // A torn line is not a reason to lose the rest of the file.
          }
        }
      } catch (error) {
        // No file yet: turn 0.
      }
      turns.set(sessionID, turn);
      return turn;
    }

    function append(sessionID, record) {
      try {
        appendState(fileFor(sessionID), JSON.stringify(record) + "\n");
      } catch (error) {
        if (!error.again) console.error("owf.ledger: cannot append for " + safeID(sessionID) + ": " + error);
      }
    }

    function appendFlag(record) {
      try {
        const file = flagPath(ctx);
        appendState(file, JSON.stringify(record) + "\n");
      } catch (error) {
        if (!error.again) console.error("owf.ledger: cannot write a gate flag: " + error);
      }
    }

    // lastFlag is the newest record this session wrote for the turn that just ended, or null.
    // It is the gate's own status line for the prompt: a flag from an older turn must not be
    // reported as this turn's work, so only the previous turn's record counts.
    function lastFlag(sessionID, turn) {
      try {
        const lines = readStateEnd(flagPath(ctx))
          .split("\n").filter((line) => line.trim());
        for (let index = lines.length - 1; index >= 0; index -= 1) {
          try {
            const record = JSON.parse(lines[index]);
            if (record && record.sessionID === sessionID) {
              return record.turn === turn ? record : null;
            }
          } catch (error) {
            // one torn line must not hide a good record behind it
          }
        }
      } catch (error) {
        // no flags file yet is a clean gate
      }
      return null;
    }

    // Heavy commands let through the queue whose shell has not started: command -> call id. The
    // holder finds the shell by this mark, because the shell event names no call.
    const cleared = new Map();
    await ctx.shell.hook("create.before", (event) => {
      const call = cleared.get(event.command);
      if (!call) return;
      cleared.delete(event.command);
      event.env.OWF_HEAVY_CALL = call;
    });

    // 8.5: the project's zone on every shell it runs, unless the command sets its own.
    if (!TZ_OFF) {
      await ctx.shell.hook("create.before", (event) => {
        try {
          const zone = projectZone(ctx.location.directory, projectConfigs);
          applyZone(event, zone);
        } catch (error) {
          console.error("owf.tz: cannot set TZ: " + error);
        }
      });
    }

    // Source `wf-org-sync` (`SessionStart`): an existing chart is kept in step with the agent
    // files on disk, so a hand-added agent is dispatchable without a re-audit. The sync is the
    // ported command; the plugin runs it detached so a slow read never delays a turn.
    function syncChart() {
      if (process.env.OWF_ORG_SYNC === "off") return;
      // `spawn` reports ENOENT as an async 'error' event, which a try/catch cannot see and
      // which crashed the host once when `owf` was not on the server's PATH. Resolve the
      // installed link first and never let the event go unhandled.
      const bin = process.env.OWF_BIN ||
        path.join(os.homedir(), ".local", "bin", "owf");
      if (!fs.existsSync(bin)) return;
      try {
        const child = spawn(bin, ["org", "--sync", "--execute"], {
          cwd: ctx.location.directory, detached: true, stdio: "ignore",
        });
        child.on("error", () => {});
        child.unref();
      } catch (error) {
        // No `owf` is not a reason to fail a session.
      }
    }
    syncChart();

    // 8.2: the bookkeeping tree exists before anything writes into it, and the directive
    // reminder is re-stated as a session instruction so a compaction cannot summarize it away.
    if (!HEAL_OFF) {
      try {
        ensureDirs(ctx.location.directory, fs.existsSync, stateFolder);
      } catch (error) {
        if (!error.again) console.error("owf.heal: cannot create the workforce tree: " + error);
      }
    }
    const reminded = new Set();
    const jobsShown = new Set();
    const linksShown = new Set();
    const fetchShown = new Set();
    const memoryShown = new Set();
    const originShown = new Set();

    // 8.1: an edit may not rewrite a block the user marked immutable. The evaluation's
    // metadata carries the patch (F23), so the guard judges the change, not the file.
    if (!DIRECTIVES_OFF) {
      await ctx.permission.hook("evaluate", async (event) => {
        try {
          if (event.action !== "edit" && event.action !== "write") return;
          const files = event.metadata && event.metadata.files;
          if (!files || !files.length) return;
          if (configOff(ctx.location.directory, "directives")) return;
          const verdict = decideDirectives(files, ctx.location.directory,
                                           readDirectiveFile);
          if (!verdict.deny) return;
          event.effect = "deny";
          event.message = verdict.reason;
        } catch (error) {
          // A guard that throws must not become a silent allow; it reports and lets the
          // call through, because it cannot read the patch it would need to refuse it.
          console.error("owf.directives: evaluation failed: " + error);
        }
      });
    }

    // 5.6: one issue file per session. Loaded once, then kept in memory and rewritten on
    // each change, so a reader always sees the state the last turn left.
    const issueLedgers = new Map();

    // F35: a `context`-hook part pushed on a later request of a turn IS seen by the model
    // (P25), which is the carrier F33 and F34 found absent for an entry and a tool result.
    // One line per session, consumed by the next request: the same lifetime as Claude Code's
    // `additionalContext`.
    const pending = new Map();
    function queue(sessionID, text) {
      if (!text) return;
      const prior = pending.get(sessionID);
      pending.set(sessionID, prior ? prior + "\n\n" + text : text);
    }
    await ctx.session.hook("context", async (event) => {
      try {
        // The resolved active model is on `event.model` here on v2.6.6; the session get
        // does not carry it, so this is the source the jury pins to.
        const ref = modelRef(event && event.model);
        if (ref && event && event.sessionID) models.set(event.sessionID, ref);
        await countStep(event);
        const text = pending.get(event.sessionID);
        if (!text) return;
        pending.delete(event.sessionID);
        // The note rides the newest tool result, not `event.system`: the system prompt comes
        // first in the request, so a part that is there for one request and gone for the next
        // makes the provider re-read the whole conversation twice (F45). It is not a message
        // of its own unless there is no tool result, because the note can quote the user and
        // a user message after a tool call reads as the user asking again.
        const note = "<system-update>\n" + text + "\n</system-update>";
        const last = event.messages[event.messages.length - 1];
        const part = last && last.role === "tool" && Array.isArray(last.content)
          ? last.content[last.content.length - 1] : null;
        if (part && part.result && part.result.type === "text") {
          // A new message object: the host's own copy of the history is not edited.
          event.messages[event.messages.length - 1] = Object.assign({}, last, {
            content: last.content.slice(0, -1).concat(Object.assign({}, part, {
              result: Object.assign({}, part.result, {
                value: part.result.value + "\n\n" + note,
              }),
            })),
          });
        } else {
          event.messages.push({ role: "user", content: [{ type: "text", text: note }] });
        }
      } catch (error) {
        // A refused part must not wedge the request.
      }
    });

    // The steps each child has spent in the run it is on, which is what the host's `steps` cap
    // counts: one model request each (F49). A run ends with the child's own end event.
    const runs = new Map();

    async function stepCap(agent) {
      try {
        const listed = await ctx.agent.list();
        const found = ((listed && listed.data) || listed || []).find((row) => row && row.id === agent);
        return usableCap(found && found.steps);
      } catch (error) {
        return 0; // a host that cannot say has no cap to warn of
      }
    }

    // Called before each request. A main session's run is the user's and is never counted.
    async function countStep(event) {
      let run = runs.get(event.sessionID);
      if (!run) {
        const child = (await sessionVoice(event.sessionID)) === "child";
        run = { steps: 0, cap: child ? await stepCap(event.agent) : 0 };
        runs.set(event.sessionID, run);
      }
      if (!run.cap) return;
      queue(event.sessionID, stepNotice(run, run.cap));
      run.steps += 1;
    }

    function loadIssues(sessionID) {
      if (issueLedgers.has(sessionID)) return issueLedgers.get(sessionID);
      let ledger = emptyLedger(sessionID, ctx.location.directory, now());
      try {
        const file = path.join(issuesRoot(ctx), safeID(sessionID) + ".json");
        const kept = readKept(file, (data) => data && Array.isArray(data.issues));
        ledger = readLedger(JSON.stringify(kept), sessionID, ctx.location.directory, now());
        // First read in this process: a child does not outlive its server, so a row still
        // `running` on disk lost its end event. A live child's next event corrects it.
        for (const issue of ledger.issues) {
          for (const agent of issue.agents || []) {
            if (agent.state === "running") markReturned(ledger, agent.agent_id, "interrupted", now());
          }
        }
      } catch (error) {
        // No file yet, or an unreadable one, now set aside: start empty rather than fail the turn.
      }
      issueLedgers.set(sessionID, ledger);
      return ledger;
    }

    function saveIssues(sessionID) {
      const ledger = issueLedgers.get(sessionID);
      if (!ledger) return;
      try {
        const dir = issuesRoot(ctx);
        writeState(path.join(dir, safeID(sessionID) + ".json"), toJSON(ledger));
      } catch (error) {
        if (!error.again) console.error("owf.issues: cannot write for " + safeID(sessionID) + ": " + error);
      }
    }

    // A carried mark from another session lands in THAT session's ledger, never this one
    // (`absorbCarried` skips foreign rows). The row came from the project index, so the mark
    // goes back to the record it names. A session with no file is skipped: there is no record
    // to correct, and inventing one would be a new ledger for a session that is not here.
    function landForeignCarried(rows, currentSession, written) {
      const groups = foreignCarried(rows, currentSession);
      for (const session of Object.keys(groups)) {
        try {
          const file = path.join(issuesRoot(ctx), safeID(session) + ".json");
          if (!fs.existsSync(file)) continue;
          const target = readLedger(readState(file), session,
                                    ctx.location.directory, now());
          if (!absorbCarried(target, groups[session], { at: now(), written: written })) continue;
          writeState(file, toJSON(target));
          refreshIndex(session, target);
        } catch (error) {
          if (!error.again) console.error("owf.issues: cannot land a carried mark for " +
                        safeID(session) + ": " + error);
        }
      }
    }

    // The project index: one row per session, so a session that has never seen the others'
    // ledgers still shows their open work. Ported from `wf-task-tag` `refresh_index` and
    // `index.json`. A malformed index is not a reason to fail a turn.
    function indexFile() {
      return path.join(issuesRoot(ctx), "index.json");
    }

    function namesIn(dir) {
      try {
        return fs.readdirSync(dir);
      } catch (error) {
        return [];
      }
    }

    function readIndex() {
      try {
        const data = readKept(indexFile(), (index) => index && index.sessions &&
          typeof index.sessions === "object");
        return { version: 1, updated: data.updated || null, sessions: data.sessions };
      } catch (error) {
        const sessions = {};
        // One that cannot be read is built again: a row without a date is filled in from the record of
        // its session, in `refreshIndex`.
        if (error.code !== "ENOENT") {
          for (const name of namesIn(issuesRoot(ctx))) {
            const id = name.replace(/\.json$/, "");
            if (id !== name && SESSION_ID.test(id)) sessions[id] = { updated: null, open: [] };
          }
        }
        return { version: 1, updated: null, sessions };
      }
    }

    function saveIndex(index, own) {
      try {
        const text = indexText(index, own, MAX_STATE);
        if (text === null) throw new Error("this session's own row is too long");
        writeState(indexFile(), text);
      } catch (error) {
        if (!error.again) console.error("owf.issues: cannot write the index: " + error);
      }
    }

    function refreshIndex(sessionID, ledger) {
      const index = readIndex();
      index.version = 1;
      index.updated = now();
      index.sessions[safeID(sessionID)] = indexRows(ledger, now(), safeID(sessionID));
      // A SLEEPING SESSION'S ROW GOES STALE (measured 2026-12-13: i30, i33 and i37 held an
      // open item in their issue file while index.json said items_open 0). Only the writing
      // session refreshed its own row, so any later mark left the index behind until that
      // session prompted again. Recompute every row whose issue file is newer than the index.
      let room = 4 * MAX_STATE;
      for (const id of Object.keys(index.sessions)) {
        if (id === safeID(sessionID)) continue;
        if (!SESSION_ID.test(id)) {
          delete index.sessions[id]; // no session of this host: a project can bring its own index
          continue;
        }
        const entry = index.sessions[id] || {};
        const file = path.join(issuesRoot(ctx), id + ".json");
        let found = null;
        try {
          found = fs.statSync(file);
        } catch (error) {
          continue;
        }
        if (!staleRow(entry.updated, found.mtimeMs)) continue; // `index.updated` is already now
        // A clone can bring a thousand of them. The rest keep their last row until a later prompt.
        if (found.size > room) continue;
        room -= found.size;
        try {
          const text = readState(file);
          index.sessions[id] = indexRows(tooDeep(text) ? {} : JSON.parse(text), now(), id);
        } catch (error) {
          // An unreadable file keeps its last row; a repair is not a reason to fail a prompt.
        }
      }
      saveIndex(index, safeID(sessionID));
      return index;
    }

    // The plugin writes this message's checklist before the session does, with empty items
    // and the carried rows: that file is what the session fills in, and its write is what
    // triggers the display.
    const asksSeen = new Map(); // checklist file -> digest of what it held when last read
    const asksRows = new Map(); // checklist file -> the rows it held then
    function writeAsks(file, data) {
      try {
        const text = JSON.stringify(data, null, 2) + "\n";
        writeState(file, text);
        asksSeen.set(file, digest(text));
        asksRows.set(file, data.items.concat(data.carried));
        return true;
      } catch (error) {
        if (!error.again) console.error("owf.asks: cannot write " + file + ": " + error);
        return false;
      }
    }

    // Whether a call wrote this session's asks checklist. The path is taken from the call
    // and confirmed: it must sit in the asks directory and carry the session's own name.
    function asksFileFor(sessionID, filePath) {
      if (typeof filePath !== "string" || !filePath) return null;
      const full = path.resolve(ctx.location.directory, filePath);
      const dir = path.resolve(asksRoot(ctx));
      if (path.dirname(full) !== dir) return null;
      const name = path.basename(full);
      const prefix = safeID(sessionID) + ".";
      if (!name.startsWith(prefix)) return null;
      if (!/^i[0-9]{1,9}\.json$/.test(name.slice(prefix.length))) return null;
      return full;
    }

    function isAsksWrite(event, sessionID) {
      const tool = String(event.tool || "").toLowerCase();
      if (["write", "edit", "patch"].indexOf(tool) === -1) return false;
      if (event.status === "error" || event.status === "failed") return false;
      return Boolean(asksFileFor(sessionID, (event.input || {}).path));
    }

    // The checklist this call changed, or null. A shell call names no path, so this message's own
    // file is compared with what it last held: a list written by a heredoc or by `owf handoff
    // load` was recorded at the turn's end and never shown, whatever the command's exit.
    function asksWritten(event, sessionID, current) {
      if (isAsksWrite(event, sessionID)) return asksFileFor(sessionID, event.input.path);
      if (String(event.tool || "").toLowerCase() !== "shell" || !current) return null;
      const file = asksPath(asksRoot(ctx), sessionID, current.id);
      try {
        const held = digest(readState(file));
        return asksSeen.has(file) && asksSeen.get(file) !== held ? file : null;
      } catch (error) {
        return null;
      }
    }


    // The display entry, published to the next step boundary. `current` is set only when
    // this message's checklist has been written; before that the entry carries what is
    // still open elsewhere and what was answered last turn.
    async function showList(sessionID, ledger, options) {
      if (WORKLIST_OFF || configOff(ctx.location.directory, "worklist")) return "";
      const opts = options || {};
      // ANOTHER SESSION'S WORK IS NOT THIS ONE'S (user direction, 2026-12-13): the render takes
      // no `earlier` rows at all, and no caller supplies them.
      const value = renderWorkList(ledger, {
        turn: opts.turn,
        current: opts.current || null,
        verdicts: opts.verdicts || {},
      });
      try {
        await ctx.session.instructions.entry.put({
          sessionID: sessionID, key: WORKLIST_KEY, value: value,
        });
      } catch (error) {
        console.error("owf.worklist: cannot put the list: " + error);
      }
      return value;
    }

    function openedChannels(counts) {
      return SENSES.filter((sense) => counts && counts[sense] > 0);
    }

    // Absorbed on every turn end, including the gate's continuation: an item closes when a
    // later turn finally opens its channel, which is the whole point of keeping the issue
    // alive across messages. Only this turn's own issue takes on new missing items.
    //
    // EVERY FILE THIS SESSION WROTE IS READ, not only the issue `live` names. A message sent
    // while a turn is still running moves the live turn on to the newer message before the
    // older turn ends, so the older turn's Stop would read the newer message's file and the
    // older checklist would never be read at all (measured 2026-12-12, the handoff's defect).
    function issuesTurnEnded(sessionID, state) {
      if (ISSUES_OFF || NESTED || !sessionID) return;
      const ledger = loadIssues(sessionID);
      let written = false;
      let landed = false;
      let current = null;
      if (state) {
        current = ownIssue(ledger, state.turn);
      }
      // Whatever the session last wrote, land it now: a shell write or a turn that ended
      // without another tool call would otherwise reach the ledger only on the next prompt.
      try {
        const dir = asksRoot(ctx);
        const prefix = safeID(sessionID) + ".";
        for (const name of fs.readdirSync(dir)) {
          if (!name.startsWith(prefix) || !name.endsWith(".json")) continue;
          const at = path.join(dir, name);
          const time = fs.statSync(at).mtimeMs;
          const asFile = readAsksFile(readState(at));
          if (!asFile) continue;
          if (asFile.items.length && (!current || asFile.issue === current.id)) {
            written = true;
          }
          landAsks(ledger, asFile.issue, asFile,
                   { turn: state ? state.turn : 0, at: now(), written: time, last: asksRows.get(at) });
          landForeignCarried(asFile.carried, sessionID, time);
          landed = true;
        }
      } catch (error) {
        // No checklist this turn: the channel rows still carry the work.
      }
      if (!state || !state.ask) {
        if (landed) saveIssues(sessionID);
        refreshIndex(sessionID, ledger);
        return;
      }
      const opened = openedChannels(state.counts);
      const missing = blockingSenses(state.ask).filter((sense) => !opened.includes(sense));
      let changed = false;
      for (const issue of ledger.issues) {
        if (issue.state !== "open") continue;
        absorb(ledger, issue.id, {
          turn: state.turn,
          opened: opened,
          missing: current && issue.id === current.id ? missing : [],
          at: now(),
        });
        changed = true;
      }
      // Source `track_message` + `judge_ledger`: the message becomes its own fallback when
      // the session itemized nothing, and every open issue is judged; a finished one closes.
      if (current) trackMessage(ledger, current.id, written, now());
      for (const issue of ledger.issues) {
        if (issue.state !== "open") continue;
        const verdict = judgeIssue(issue)[0];
        if (verdict === "closed") closeFinished(issue, now());
        // Its turn ended with nothing written about it: the next prompt says so, once.
        if (verdict === "tracked" && issue === current && !issue.child && !issue.reminder) {
          issue.reminder = "due";
        }
      }
      if (changed || landed) saveIssues(sessionID);
      refreshIndex(sessionID, ledger);
    }

    function appendJury(sessionID, record) {
      try {
        const root = juryRoot(ctx);
        appendState(path.join(root, safeID(sessionID) + ".jsonl"),
                          JSON.stringify(record) + "\n");
      } catch (error) {
        if (!error.again) console.error("owf.jury: cannot write a verdict: " + error);
      }
    }

    // The session's full text for the juror to open cut items in, kept only while it runs. Inside
    // the project, because the juror may read nothing else; readable by this account alone, and
    // ignored by git. "" when it cannot be written: the prompt then says nothing can be opened.
    // Here a linked `.opencode` is refused too: this file is the whole session.
    function writeRecord(sessionID, text) {
      try {
        const root = juryRoot(ctx);
        const above = path.dirname(path.dirname(root));
        const found = fs.lstatSync(above, { throwIfNoEntry: false });
        if (found && found.isSymbolicLink()) throw new Error(above + " is a link");
        const ignore = path.join(root, ".gitignore");
        if (!fs.existsSync(ignore)) writeState(ignore, "*.record.txt\n");
        const file = path.join(root, safeID(sessionID) + ".record.txt");
        writeState(file, text, 0o600);
        return file;
      } catch (error) {
        if (!error.again) console.error("owf.jury: cannot write the session record: " + error);
        return "";
      }
    }

    // 6.5: a turn waiting on a running child is not judged. The subagent tool is a tool
    // part marked running when the parent has not yet received its report, and a spawned
    // agent whose ledger row still says `running` has not handed back even when its launch
    // part is completed. The skip only subtracts a block; it cannot create one.
    async function waitingOnChild(sessionID, messages) {
      try {
        let list = messages;
        if (!list) list = await ctx.session.context({ sessionID: sessionID });
        if (waitingOnParts(list)) return true;
        const ledger = loadIssues(sessionID);
        for (const issue of ledger.issues || []) {
          if ((issue.agents || []).some((agent) => agent && agent.state === "running")) {
            return true;
          }
        }
        return false;
      } catch (error) {
        // Unreadable context is not a reason to block.
        return false;
      }
    }

    // 7.5, amended at G3 to match claude-workforce: a verified `no` sends the turn's one
    // continuation, whether it came from a docket, a claim trip or the blind sample. When
    // the gate also found an unopened blocking channel the reason names it; otherwise the
    // reason says the claim itself was not supported. The gate's key and the in-memory
    // continuation are the same once-per-turn guard, so the two voices cannot both send.
    async function actOnVerdict(sessionID, state, record, unused) {
      const missing = blockingSenses(state.ask)
        .filter((sense) => !(state.counts && state.counts[sense] > 0));
      if (!shouldContinue(record.verdict)) return false;

      const key = guardKey(sessionID, state);
      try {
        if (await ctx.storage.get(key)) return false;
      } catch (error) {
        // An unreadable marker must not become a second block; the in-memory flag holds.
      }

      state.continuation = true;
      state.juryRounds = (state.juryRounds || 0) + 1;
      try {
        await ctx.session.synthetic({
          sessionID: sessionID,
          text: continuationReason(record.verdict, missing, unused, state.counts),
          description: "owf jury: " + (missing.length ? missing.join(", ")
            : (record.seats || []).join(", ")),
        });
      } catch (error) {
        state.continuation = false;
        console.error("owf.jury: continuation failed: " + error);
        return false;
      }
      try {
        await ctx.storage.set(key, { at: now(), source: "jury", missing: missing });
      } catch (error) {
        // The in-memory flag still holds for this process.
      }
      appendFlag({
        v: VERSION,
        at: now(),
        sessionID: sessionID,
        turn: state.turn,
        agent: state.agent,
        source: "jury",
        missing: missing,
        seats: record.seats || [],
        trips: record.trips || [],
        round: state.juryRounds,
        kinds: (state.ask.kinds || []).map((hit) => hit.kind),
        counts: state.counts,
        reason: record.verdict.reason,
      });
      return true;
    }

    // 7.4 and 7.5: the outside voice. Seating decides which jurors this turn summons
    // (7.3); the runner does the call (7.2); the verdict is recorded in the contract's
    // shape; and a `no` on a blocking flag may send the turn's one continuation. The jury
    // is off until G3.
    //
    // I8: this is awaited by turn-end.js, not backgrounded. It returns true when a verified
    // `no` sent the continuation, which is what stops the work list from following it; it
    // returns false immediately when it is disabled, unseated, or out of order, so an
    // unseated turn continues at once.
    async function juryTurnEnded(sessionID, stage) {
      if (NESTED || JURY_OFF || !sessionID) return false;
      if (inert.has(sessionID)) return false;
      const state = live.get(sessionID);
      if (!state || !state.ask || !state.prompt) return false;
      if (state.continuation) return false; // the gate's continuation was already judged
      if (!juryEnabled(ctx.location.directory, juryDefault)) return false;

      // THE CAP (11.8, user direction 2026-12-12): a `no` re-seats the jury on the same
      // turn, so a juror that will never say yes could hold it for the session. At the cap
      // the loop settles with the reason written down, never silently.
      const cap = juryRounds(projectConfigs(ctx.location.directory)[0] || {});
      if ((state.juryRounds || 0) >= cap) {
        appendFlag({
          v: VERSION, at: now(), sessionID: sessionID, turn: state.turn,
          agent: state.agent, source: "jury-cap", missing: [],
          rounds: state.juryRounds,
          reason: "the jury did not pass after " + state.juryRounds + " round(s); the cap is "
            + cap + " (jury_rounds or OWF_JURY_ROUNDS)",
        });
        console.error("owf.jury: cap reached after " + state.juryRounds + " round(s); the "
                      + "work list may run and the turn is not held further");
        state.juryRounds = 0;
        return false;
      }

      let info = null;
      try {
        info = await ctx.session.get({ sessionID: sessionID });
      } catch (error) {
        return false; // no session, no case
      }
      if (info && isJuror(info.agent)) {
        inert.add(sessionID);
        return false;
      }
      if (info && info.parentID) return false; // the gate's child turn, not the jury's

      let messages = [];
      try {
        messages = await ctx.session.context({ sessionID: sessionID });
      } catch (error) {
        return false;
      }
      if (await waitingOnChild(sessionID, messages)) return false;

      const turn = collectTurn(messages);
      turn.evidence = attachOutputs(turn.evidence, state.outputs || []);
      if (!turn.reply) return false;
      const docket = (state.ask.senses || []).length ? state.ask.senses
        : carriedDocket(loadIssues(sessionID));
      // THE ASKS JUROR (`wf-widen.hand_checklist_to_jury`): a message that made several
      // requests is judged against the checklist, so "did the work fit what was asked" is a
      // question the juror answers, not only the section-count line in the gate.
      const asks = countAsks(state.prompt);
      if (asks.count >= 2 && docket.indexOf("asks") === -1) docket.push("asks");
      // AN INCIDENT SEATS FOUR MORE JURORS. The source's agent hook adds them when
      // `ask.kinds` carries `incident`; they are questions, not channels, so they ride the
      // same one run and never gate (`owf/agents/owf-juror.md`).
      for (const juror of incidentJurors(state.ask.kinds || [])) {
        if (docket.indexOf(juror) === -1) docket.push(juror);
      }
      const issue = currentIssue(loadIssues(sessionID));
      const checklist = issue && Array.isArray(issue.items)
        ? issue.items.map((row) => ({ ask: row.ask, status: itemHeld(row)
          ? "held: the user said to wait with it" : row.status || "open" }))
        : [];
      const decision = seat({
        ask: Object.assign({}, state.ask, { senses: docket }),
        reply: turn.reply,
        testimony: state.prompt,
        evidence: turn.evidence,
        blind: blind,
        audit: audit,
        changedTree: state.counts.writes > 0,
      });
      if (!decision.seats.length) return false;

      const missing = blockingSenses(state.ask)
        .filter((sense) => !(state.counts && state.counts[sense] > 0));
      const session = sessionRecord(messages, {
        evidence: turn.evidence, turn: state.turn, fork: info && info.fork,
      });
      const recordPath = writeRecord(sessionID, session.text);
      let prompt = "";
      let result = {};
      try {
        prompt = composePrompt({
          missing: missing,
          ask: {
            prompt: state.prompt,
            senses: docket,
            kinds: state.ask.kinds || [],
            injected: Boolean(state.ask.injected),
          },
          reply: turn.reply,
          record: session,
          recordPath: recordPath,
          docket: { senses: decision.seats, asks: checklist },
        });
        result = await runJuror({
          prompt: prompt,
          // Pin the juror to the session's active model; `runJuror` refuses rather than
          // starting an unpinned run when no model was seen.
          model: models.get(sessionID) || modelRef(info && info.model),
          cwd: ctx.location.directory,
          // The cap is read from the project config here, where the call is made. The isolated
          // `jurorTimeout` test proved the rule; this line is what lets the rule reach it.
          project: projectConfigs(ctx.location.directory)[0] || {},
        });
      } finally {
        if (recordPath) removeState(recordPath);
      }
      let ran = "";
      try {
        if (result.session) ran = modelsRan(await ctx.session.context({ sessionID: result.session }));
      } catch (error) {
        // The juror's session cannot be read: the record says so with a null.
      }
      if (ran && ran !== result.model) {
        console.error("owf.jury: asked for " + result.model + ", and " + ran + " answered");
      }
      const record = verdictRecord({
        at: now(),
        sessionID: sessionID,
        turn: state.turn,
        agent: state.agent,
        docket: decision.docket,
        trips: decision.trips,
        seats: decision.seats,
        sampled: decision.sampled,
        verdict: result.verdict,
        exit: result.exit,
        ms: result.ms,
        tokens: result.tokens,
        cost: result.cost,
        diagnostic: result.diagnostic,
        promptChars: prompt.length,
        model: result.model,
        modelRan: ran,
      });
      appendJury(sessionID, record);
      state.jury = record;
      return actOnVerdict(sessionID, state, record, stage && stage.unused);
    }

    // The gate reads the live counts, not the JSONL: the turn that just ended is the one
    // this process accumulated, and a file read can race the final tool append.
    // Source: the user's direction, against the source's "the checklist never blocks". The
    // cap is the loop guard; 0 turns the whole trigger off.
    function worklistCap(root) {
      if (process.env.OWF_WORKLIST_CONTINUE === "off") return 0;
      const config = projectConfigs(root)[0] || {};
      if (config.worklist_continue === false) return 0;
      const value = Number(config.worklist_continue);
      return value > 0 ? value : MAX_CONTINUES;
    }

    // The once-per-turn guard. A synthetic continuation starts a new assistant turn and does
    // not reach the prompt hook (F39), so `state.turn` — which advances only on a user
    // message — is not enough: every continuation of one message shared one key, so the gate
    // and the ASKS line were skipped for every plan after the first. `state.cycle` advances
    // when a continuation is consumed, which gives each assistant turn its own guard.
    function guardKey(sessionID, state, suffix) {
      return "gate.fired." + sessionID + "." + state.turn + "." + (state.cycle || 0) +
        (suffix ? "." + suffix : "");
    }

    // One block per turn, whichever trigger caused it: the unopened sense or the promise the
    // turn made and did not keep.
    async function fireContinuation(sessionID, state, key, reason, missing, source, guard) {
      if (guard !== false) state.continuation = true;
      try {
        await ctx.storage.set(key, { at: now(), missing: missing });
      } catch (error) {
        // The in-memory flag still holds for this process.
      }
      appendFlag({
        v: VERSION,
        at: now(),
        sessionID: sessionID,
        turn: state.turn,
        agent: state.agent,
        missing: missing,
        kinds: (state.ask && state.ask.kinds ? state.ask.kinds : []).map((hit) => hit.kind),
        counts: state.counts,
        source: source || "gate",
        reason: reason,
      });
      try {
        await ctx.session.synthetic({
          sessionID: sessionID,
          text: reason,
          description: "owf gate: " + (missing && missing.length ? missing.join(", ") : source),
        });
      } catch (error) {
        state.continuation = false;
        console.error("owf.ledger: gate synthetic failed: " + error);
      }
    }

    // `ctx.session.context` messages carry `type` and `content` (F10, F44), never `role` and
    // `parts`. This read the second shape, so every reply was "" and the promise, ASKS, plan
    // and hand-off checks were silent. One reader now serves the gate and the jury.
    function replyText(messages) {
      return collectTurn(messages).reply;
    }

    // The first two voices at a turn end: the promise the reply made and did not keep, then
    // the sense gate. It answers one question — did this stage send the turn's continuation?
    // A true covers the turns that must not be judged at all (a nested run, a juror), because
    // neither should reach the work list either. A child session IS judged here: the source's
    // `SubagentStop` runs the same claims, senses and checklist on the child's own ask and
    // reply (`wf-widen:1329-1340`, 3055-3085), and the child's one continuation returns to it.
    // The jury and the work list still skip a child: the jury's flag is main-`Stop` only, and
    // a child is not the user's turn.
    async function gateTurnEnded(sessionID, stage) {
      if (NESTED || !sessionID) return true;
      if (inert.has(sessionID)) return true;
      const state = live.get(sessionID);
      if (!state) {
        // NO LIVE STATE IS NOT A CONTINUATION. `live` is memory: a server restart empties it
        // between the user's message and its turn end, and a synthetic continuation opens a
        // turn whose prompt hook never runs (F39). This stage cannot judge such a turn — it
        // has no ask, no counts and no cycle — and it sends nothing, so it answers false and
        // the turn-end order goes on to the work list, which rebuilds what it needs from the
        // ledger. Answering true here was measured on 2026-12-12 as the loop stopping at the
        // first turn end after a restart. A nested run and an inert juror are refused above;
        // a child session is refused by the work list's own read, because this stage has no
        // state to check it against here.
        return false;
      }
      if (state.continuation) {
        // I5: the continuation the gate or the jury caused is never gated, whatever it
        // recorded. 11.8: it IS judged. `continuationState` advances the guard and clears
        // the flag; the gate was skipped by this return, the jury seats, and the work list
        // still waits for the verdict. Leaving the flag set (the pre-11.8 code) made the
        // jury skip its own continuation, so no round followed the first `no`.
        Object.assign(state, continuationState(state));
        return false;
      }
      try {
        const info = await ctx.session.get({ sessionID: sessionID });
        if (info && isJuror(info.agent)) {
          inert.add(sessionID);
          return true;
        }
      } catch (error) {
        return true; // no session, no docket: silence, not a guess
      }

      let messages = [];
      try {
        messages = await ctx.session.context({ sessionID: sessionID });
      } catch (error) {
        messages = [];
      }
      // THE FINAL MESSAGE CAN LAND AFTER THE EXECUTION EVENT. The promise, ASKS and plan
      // voices read the reply, and a live turn measured on 2026-12-12 showed `replyText`
      // empty at `session.execution.succeeded` while the reply existed. Wait for it briefly
      // before calling the turn silent; verification outranks the few hundred milliseconds.
      for (let attempt = 0; attempt < 5 && !replyText(messages); attempt += 1) {
        await new Promise((resolve) => setTimeout(resolve, 100));
        try {
          messages = await ctx.session.context({ sessionID: sessionID });
        } catch (error) {
          // keep the last readable list; the next attempt may succeed
        }
      }
      // The plan is this turn's reply. If the gate now asks about it, the next turn's reply
      // answers the gate, and checking that one as the plan re-plans the same row until the cap.
      if (state.plannedRow && !state.planReply) state.planReply = replyText(messages);
      // THE WIDENING, WRITTEN DOWN FOR THE NEXT TURN TO SHOW (source `wf-widen.describe`,
      // printed on every turn). It is a fact about the docket and the counts, never a score
      // and never a summary of what was found.
      const asksText = state.ask && !state.ask.injected
        ? asksLine(state.prompt, replyText(messages)) : "";
      if (state.ask) {
        const needed = blockingSenses(state.ask);
        const missingNow = needed.filter((sense) => !(state.counts && state.counts[sense] > 0));
        try {
          const dir = widenRoot(ctx);
          appendState(path.join(dir, safeID(sessionID) + ".jsonl"), JSON.stringify({
            at: now(), turn: state.turn,
            kinds: (state.ask.kinds || []).map((hit) => hit.kind),
            needed: needed, missing: missingNow,
            sampled: Boolean(state.jury && state.jury.sampled),
            asks: asksText || null,
          }) + "\n");
        } catch (error) {
          if (!error.again) console.error("owf.widenline: cannot write the widening: " + error);
        }
      }
      const ledger = loadIssues(sessionID);
      const running = (ledger.issues || []).reduce((count, issue) =>
        count + (issue.agents || []).filter((agent) => agent.state === "running").length, 0);

      const key = guardKey(sessionID, state);
      let blockedBefore = false;
      try {
        blockedBefore = Boolean(await ctx.storage.get(key));
      } catch (error) {
        // A storage read failure must not become a double block; the in-memory flag is
        // already the primary guard.
      }

      // THE ASKS LINE (`wf-task-tag.count_asks` + `wf-widen.asks_line`) is checked once per
      // USER message, not once per assistant turn. The later turns are plans and work, not
      // the reply that answers the message; re-checking would compare a plan's one line with
      // every ask the message raised and fire on work that is on course. The marker is
      // written on the first look whether or not the line fires.
      const asksKey = "asks.checked." + sessionID + "." + state.turn;
      let asksDue = false;
      if (state.ask && !state.ask.injected) {
        let checked = false;
        try {
          checked = Boolean(await ctx.storage.get(asksKey));
        } catch (error) {
          checked = false; // an unreadable marker re-checks; it cannot silence the line
        }
        if (!checked) {
          asksDue = true;
          try {
            await ctx.storage.set(asksKey, { at: now() });
          } catch (error) {
            // The marker is an optimisation; a failed write re-checks next turn.
          }
        }
      }

      // Source `wf-widen` § THE SECOND TRIGGER: the reply promised work and the turn ended.
      // It is not the sense gate and does not switch off with it.
      if (!blockedBefore) {
        const held = (ledger.issues || []).some((issue) => issue.state === "open" &&
          (issue.items || []).some(itemHeld));
        const promise = unfinished(replyText(messages), { running: running, held: held });
        if (promise) {
          await fireContinuation(sessionID, state, key,
            "You said you would " + promise + ", and the turn ended. Do it now, or present " +
            "the user with the choice if the work cannot continue without one.", [], "promise");
          return true;
        }
      }

      // THE ASKS LINE (`wf-task-tag.count_asks` + `wf-widen.asks_line`): a message that
      // raised several requests and a reply that carries fewer sections than it raised is
      // one continuation, before the sense gate. Not silenced by OWF_GATE, because this is
      // not the sense gate: it compares two counts and names the shape the reply owes.
      if (asksDue && !blockedBefore && asksText) {
        await fireContinuation(sessionID, state, asksKey, asksText, [], "asks");
        return true;
      }

      // The sense gate is OPTIONAL: OWF_GATE=off or a project switch disables this and
      // nothing else. The work-list loop below must not live behind it.
      const sense = !GATE_OFF && gateEnabled(ctx.location.directory) && state.ask;
      if (sense && !blockedBefore) {
        // The docket from the user's words, plus the reply's own set claims. `absence` and
        // `universal` gate (wf-widen:2498-2501); the other trips only seat. An injected ask
        // contributes no docket, because a carried hit never gates (wf-widen:2633-2638).
        const turn = collectTurn(messages);
        const trips = claimTrips({
          reply: turn.reply,
          testimony: state.prompt,
          injected: Boolean(state.ask.injected),
          evidence: turn.evidence,
        }).trips;
        // The reason names the instruments that were here and untouched
        // (wf-widen:2382-2419), read off the machine now rather than from a stored list.
        stage.unused = await unusedFor(messages);
        const decision = decide({
          ask: {
            injected: false,
            kinds: (state.ask.injected ? [] : (state.ask.kinds || [])).concat(gateTrips(trips)),
          },
          counts: state.counts,
          continuation: false,
          enabled: true,
          unused: stage.unused,
        });
        if (decision.block) {
          // A turn waiting on a running child has run nothing; judging it would fail it by
          // construction (6.5), and nothing after this should speak for it either.
          if (await waitingOnChild(sessionID)) return true;
          await fireContinuation(sessionID, state, key, decision.reason,
                                 decision.missing, "gate");
          return true;
        }
      }
      return false;
    }

    // What a child was asked, by child session: the ledger keeps only a digest of it.
    const orders = new Map();

    // F36: a child's own transcript is readable through `ctx.session.context`. Count its turns
    // and keep its last report, which is what the source's turn budget reads.
    async function readReport(parentID, entry) {
      try {
        const child = await ctx.session.context({ sessionID: entry.agent_id });
        const report = replyText(child);
        entry.turns = (child || []).filter((message) => message &&
          message.type === "assistant" && Array.isArray(message.content) &&
          message.content.some((part) => part && part.type === "tool")).length;
        entry.report = report.slice(0, 2000);
        entry.report_sha = digest(report);
        // Source `order_expectation`: the hand-back against the order that asked for it. A
        // child that returns without its report is a finding the manager must hear, so it
        // rides the next request's carrier (F35).
        const check = orderExpectation(orders.get(entry.agent_id) || "", report);
        entry.order_report = check.state;
        if (!check.ok) {
          queue(parentID, "The " + entry.agent_type + " subagent (" + entry.agent_id +
            ") handed back " + check.state + ": " + check.note + ". Its order asked for " +
            (check.requested ? "exit criteria" : "findings") + ".");
        }
      } catch (error) {
        // A child context the plugin cannot read is not a turn failure.
      }
    }

    // The child's start and end events move its row on the parent's issue (F46). A failed or
    // interrupted child is an end too: a row left `running` would hold the gate for good.
    async function childMoved(parentID, childID, type) {
      const ledger = loadIssues(parentID);
      if (type === "session.execution.started") {
        if (markStarted(ledger, childID, now())) saveIssues(parentID);
        return;
      }
      const outcome = type === "session.execution.succeeded" ? "completed"
        : type.slice("session.execution.".length);
      const entry = markReturned(ledger, childID, outcome, now());
      const run = runs.get(childID);
      runs.delete(childID);
      if (!entry) return;
      if (outcome === "completed") {
        await readReport(parentID, entry);
        if (run && markCut(entry, run, run.cap, now())) queue(parentID, cutNote(entry, run.cap));
      }
      saveIssues(parentID);
      refreshIndex(parentID, ledger);
    }

    // What this machine had and this turn did not spend. The skills come from the host's own
    // list (F21) so the reason names what the model was actually shown; the agents come from
    // the two discovery roots, read at this moment rather than from a stored list.
    async function unusedFor(messages) {
      const roots = [
        path.join(process.env.XDG_CONFIG_HOME || path.join(os.homedir(), ".config"), "opencode"),
        path.join(ctx.location.directory, ".opencode"),
      ];
      const found = listInstruments(roots);
      try {
        const listed = await ctx.skill.list();
        const list = Array.isArray(listed) ? listed
          : (listed && (listed.data || listed.skills)) || [];
        const names = list.map((skill) => String((skill && (skill.id || skill.name)) || ""))
          .filter(Boolean);
        if (names.length) found.skills = names;
      } catch (error) {
        // A host with no skill.list keeps the directory walk.
      }
      return unusedInstruments(found, usedNames(messages));
    }

    // The host's own answer to "whose turn is this": a juror writes no ledger and raises no
    // gate (I6, F11), and a child session is a subagent's own end (6.5). `unknown` is a
    // session this process cannot read, which is not a licence to guess.
    async function sessionVoice(sessionID) {
      try {
        const info = await ctx.session.get({ sessionID: sessionID });
        if (info && isJuror(info.agent)) {
          inert.add(sessionID);
          return "juror";
        }
        if (info && info.parentID) return "child";
        return "main";
      } catch (error) {
        return "unknown";
      }
    }

    // The work list's state when `live` has none. A turn end can arrive with no entry: the
    // server restarted between the user's message and its end, or a synthetic continuation
    // opened a turn whose prompt hook never ran (F39). The list needs a state, so one is
    // rebuilt from the ledger and INSTALLED, not passed in and dropped: `plannedRow` and
    // `worklistContinues` must carry to the next turn end, or every end would plan the same
    // row again and the cap would never be reached — a loop instead of a plan turn and a work
    // turn. What is not rebuilt is what only the user's words carried: the ask, the prompt
    // and the counts. They stay empty, so the gate's sense half and the jury stay silent for
    // this session rather than judging it from a guess. The work list does not read them.
    // The event stream is the server's, not this location's: one server with several projects
    // open runs one copy of this plugin per project, and each copy receives every session's
    // events (F47). Without this check a turn in one project was written into the others.
    // Returns the session's record when it is this location's, else null.
    async function ownSession(sessionID) {
      if (!sessionID) return null;
      try {
        const info = await ctx.session.get({ sessionID: sessionID });
        const directory = info && info.location && info.location.directory;
        const ours = !directory ||
          path.resolve(directory) === path.resolve(ctx.location.directory);
        return ours ? (info || {}) : null;
      } catch (error) {
        return live.has(sessionID) ? {} : null;
      }
    }

    async function restoreState(sessionID) {
      if (NESTED || !sessionID) return null;
      if ((await sessionVoice(sessionID)) !== "main") return null;
      const state = {
        turn: lastTurn(sessionID),
        cycle: 0,
        agent: null,
        ask: null,
        prompt: "",
        counts: emptyCounts(),
        continuation: false,
        worklistContinues: 0,
        juryRounds: 0,
        plannedRow: "",
      };
      live.set(sessionID, state);
      return state;
    }

    // The user's continuation: a turn that ends with rows still open is sent one message
    // naming them. It runs last (I8), only when no other voice sent a continuation, and it
    // has its own counter, so this loop is the guarded one; the gate's one-skip guard must
    // not swallow every second end.
    async function worklistTurnEnded(sessionID) {
      if (NESTED || !sessionID) return false;
      if (inert.has(sessionID)) return false;
      let state = live.get(sessionID);
      if (!state) state = await restoreState(sessionID);
      if (!state) return false; // a juror, a child, or a session we cannot read: silence
      // v2.6.6 sends a child its own `session.execution.succeeded` (F46; v2.4.6 did not, F36),
      // and the child has live state because its prompt ran the hook (F41). Without this check
      // the loop continues a subagent after it has already handed back.
      if ((await sessionVoice(sessionID)) !== "main") return false;
      // This stage runs last, so it is the turn's boundary: the continuation the gate or
      // the jury sent has now been skipped by both of them, and the next turn is judged
      // normally. Clearing here is what makes the flag cover exactly one turn.
      if (state.continuation) state.continuation = false;
      let messages = [];
      try {
        messages = await ctx.session.context({ sessionID: sessionID });
      } catch (error) {
        messages = [];
      }
      // THE WIDENING, WRITTEN DOWN FOR THE NEXT TURN TO SHOW (source `wf-widen.describe`,
      // printed on every turn). It is a fact about the docket and the counts, never a score
      // and never a summary of what was found.
      const asksText = state.ask && !state.ask.injected
        ? asksLine(state.prompt, replyText(messages)) : "";
      if (state.ask) {
        const needed = blockingSenses(state.ask);
        const missingNow = needed.filter((sense) => !(state.counts && state.counts[sense] > 0));
        try {
          const dir = widenRoot(ctx);
          appendState(path.join(dir, safeID(sessionID) + ".jsonl"), JSON.stringify({
            at: now(), turn: state.turn,
            kinds: (state.ask.kinds || []).map((hit) => hit.kind),
            needed: needed, missing: missingNow,
            sampled: Boolean(state.jury && state.jury.sampled),
            asks: asksText || null,
          }) + "\n");
        } catch (error) {
          if (!error.again) console.error("owf.widenline: cannot write the widening: " + error);
        }
      }
      const ledger = loadIssues(sessionID);
      const running = (ledger.issues || []).reduce((count, issue) =>
        count + (issue.agents || []).filter((agent) => agent.state === "running").length, 0);
      // A carried row's home record is the authority, not the copy in this checklist. An
      // issue that is closed, or an item finished there, is not work here either; without
      // this a closed issue re-opened from the carry file every turn.
      function carriedHomeDone(row) {
        const sid = row.session && row.session !== sessionID ? row.session : sessionID;
        let target = ledger;
        if (sid !== sessionID) {
          try {
            const file = path.join(issuesRoot(ctx), safeID(sid) + ".json");
            if (!fs.existsSync(file)) return false;
            target = readLedger(readState(file), sid,
                                ctx.location.directory, now());
          } catch (error) {
            return false;
          }
        }
        const issue = (target.issues || []).find((item) => item.id === row.issue);
        if (issue && issue.state !== "open") return true;
        const found = issue && (issue.items || []).find((item) => item.ask === row.ask);
        return Boolean(found) && openRows({ items: [found] }).length === 0;
      }
      // The label the user reads decides here too: a row shown as `working (<agent>)` is that
      // agent's, whichever message started it. When it hands back, its report starts a new turn,
      // and the row is ordinary work again.
      function heldByAgent(row, issueID) {
        const home = (ledger.issues || []).find((issue) => issue.id === issueID);
        return Boolean(home) && home.state === "open" && workingLabel(home, row) !== "";
      }
      const key = guardKey(sessionID, state);
      // THE PRE-WORK GATE, in the last stage so it reads the context the jury just read. A
      // `work` ask has no blocking docket; the work list sent the plan, and this checks it
      // before the work turn. A failed plan clears `plannedRow`, so the work list plans again.
      if ((ledger.issues || []).some((issue) => (issue.items || []).some((row) =>
        row.ask === state.plannedRow && (waitsForUser(row) || heldByAgent(row, issue.id))))) {
        // Handed to an agent in the plan turn, or the user said to wait: there is nothing to check.
        state.plannedRow = "";
      }
      if (state.plannedRow) {
        const miss = planCheck(state.planReply || replyText(messages), state.plannedRow);
        if (miss) {
          state.plannedRow = "";
          state.planReply = "";
          await fireContinuation(sessionID, state, key, miss, [], "plan");
          return true;
        }
      }
      const current = turnIssue(ledger, state.turn);
      // The ledger can be stale (the live session showed turns whose absorb never landed),
      // and an injected message opens no issue at all. So the list to continue on is the NEWEST
      // checklist file this session wrote that still has open rows; the ledger is the
      // fallback, not the authority.
      let wlIssue = current && {
        items: (current.items || []).filter((row) => !heldByAgent(row, current.id)),
      };
      try {
        const dir = asksRoot(ctx);
        const prefix = safeID(sessionID) + ".";
        const files = fs.readdirSync(dir)
          .filter((name) => name.startsWith(prefix) && name.endsWith(".json"))
          .map((name) => ({ name: name,
                            at: fs.statSync(path.join(dir, name)).mtimeMs }))
          .sort((a, b) => b.at - a.at);
        // A carried row's status is written in the NEWEST checklist this session wrote; older
        // checklists keep their copy open. Without this, the scan picks the newest file that
        // still says open and re-works a row the session already closed.
        const newestCarried = new Map();
        if (files.length) {
          try {
            const newest = readAsksFile(readState(path.join(dir, files[0].name)));
            for (const row of (newest && newest.carried) || []) {
              if (row && typeof row.ask === "string") {
                newestCarried.set(row.ask, row.status || "open");
              }
            }
          } catch (error) {
            // No newest copy: each row's own status stands.
          }
        }
        // Only the NEWEST checklist is the current list. Older files are past messages'
        // displays; their carried copies go stale the moment a later message closes a row, and
        // scanning them re-planned work already done (17 historical copies of one row,
        // measured 2026-12-12). The ledger is the fallback for a short message with no file.
        for (const file of files.slice(0, 1)) {
          const written = readAsksFile(readState(path.join(dir, file.name)));
          if (!written) continue;
          // The ledger is the record. A file row whose ask is finished there was closed
          // through a later message's carried list, and only that later file was pruned.
          const record = (ledger.issues || []).find((issue) => issue.id === written.issue);
          // An open carried row is work on this project, and the session can mark it: the
          // carried list is where earlier open work lives once this session's own items are
          // done. The newest checklist's status wins over an older copy's `open`.
          const carriedOpen = (written.carried || [])
            .filter((row) => {
              if (!row || typeof row.ask !== "string" || carriedHomeDone(row)) return false;
              if ((row.session || sessionID) === sessionID && heldByAgent(row, row.issue)) return false;
              const status = newestCarried.has(row.ask) ? newestCarried.get(row.ask)
                : row.status;
              return openRows({ items: [{ ask: row.ask, status: status }] }).length > 0;
            });
          const own = liveItems(written, record).filter((row) => !heldByAgent(row, written.issue));
          const live = { items: own.concat(carriedOpen) };
          if (openRows(live).length) {
            wlIssue = live;
            break;
          }
        }
      } catch (error) {
        // No asks directory: the ledger row is all there is.
      }
      const cap = worklistCap(ctx.location.directory);
      const wl = worklistContinue({
        issue: wlIssue,
        reply: replyText(messages),
        running: running,
        done: state.worklistContinues || 0,
        cap: cap,
        enabled: cap > 0,
        planned: state.plannedRow || "",
      });
      if (!wl.continue) return false;
      state.worklistContinues = (state.worklistContinues || 0) + 1;
      // A row is planned once, then worked. The plan turn is what lets the gate and jury
      // see the intended work at a turn end, before it happens (F42 in the plan).
      state.plannedRow = wl.phase === "plan" ? wl.row : "";
      state.planReply = "";
      await fireContinuation(sessionID, state, key + ".worklist", wl.reason, [],
                             wl.choice ? "worklist-choice" : "worklist", false);
      return true;
    }

    await ctx.session.hook("prompt", async (event) => {
      try {
        const sessionID = event.sessionID;
        // The juror is the nested run. OWF_NESTED cannot reach a shared server's process,
        // so the session's own agent is the guard: a juror session writes no ledger and
        // raises no gate (I6, F11).
        let child = false; // a spawned session's prompt is its parent's order, not the user's
        try {
          const info = await ctx.session.get({ sessionID: sessionID });
          if (info && isJuror(info.agent)) {
            inert.add(sessionID);
            return;
          }
          child = Boolean(info && info.parentID);
        } catch (error) {
          // If the session cannot be read, keep observing; the gate's own check repeats it.
        }
        const text = (event.prompt && event.prompt.text) || "";
        // User direction 2026-12-25: a question for the user goes through the host's question
        // chooser so the user can catch it, not buried in prose. Published on every prompt,
        // like the work list, and independent of the dispatch switch.
        try {
          await ctx.session.instructions.entry.put({
            sessionID: sessionID, key: QUESTION_KEY, value: QUESTION_RULE,
          });
        } catch (error) {
          console.error("owf.question: cannot put the rule: " + error);
        }
        // 8.3: one prose line about who does a job. It informs the model through the
        // instruction channel and never touches the user's own message: appending it to
        // `prompt.text` made the plugin's sentence read as if the user had typed it, which
        // is the defect reported on 2026-12-11. F24 measured an entry reaching the system
        // prompt; F29 measures this line doing it and the user text staying clean.
        if (!DISPATCH_OFF && !configOff(ctx.location.directory, "dispatch")) {
          const line = dispatchLine(readChart(ctx.location.directory),
                                    installedAgents(ctx.location.directory));
          if (line) {
            try {
              await ctx.session.instructions.entry.put({
                sessionID: sessionID, key: ENTRY_KEY, value: line.trim(),
              });
            } catch (error) {
              // An instruction the host refuses is reported, not thrown into the turn.
              console.error("owf.dispatch: cannot put the line: " + error);
            }
          }
        }
        const turn = lastTurn(sessionID) + 1;
        turns.set(sessionID, turn);
        const ask = table ? classifyPrompt(text, table) : null;
        if (!HEAL_OFF && !reminded.has(sessionID)) {
          reminded.add(sessionID);
          try {
            await ctx.session.instructions.entry.put({
              sessionID: sessionID, key: REMINDER_KEY, value: REMINDER,
            });
          } catch (error) {
            // An instruction the host refuses is reported, not thrown into the turn.
            console.error("owf.heal: cannot put the directive reminder: " + error);
          }
        }
        // Source `wf-memory` (`SessionStart`): name every rule in an account's memory for
        // this project that the ledger does not record, once per session.
        if (!HEAL_OFF && !memoryShown.has(sessionID)) {
          memoryShown.add(sessionID);
          try {
            const rows = uncarried(
              memoryFiles(os.homedir(), process.env, ctx.location.directory),
              readMemoryLedger(ctx.location.directory));
            if (rows.length) {
              await ctx.session.instructions.entry.put({
                sessionID: sessionID, key: "owf.memory", value: memoryNote(rows),
              });
            }
          } catch (error) {
            // A memory store this plugin cannot read is not a prompt failure.
          }
        }
        // Source `wf-heal` (`SessionStart`): the job folders other sessions left, and the
        // newest handoff, named once per session. A `handoff: closed` job is done and is not
        // named; a `consumed` one is an ordinary job again; only `open` is offered as the
        // handoff to pick up. It deletes none of them.
        if (!HEAL_OFF && !jobsShown.has(sessionID)) {
          jobsShown.add(sessionID);
          try {
            const root = path.join(ctx.location.directory, ".opencode", "workforce", "jobs");
            const names = fs.readdirSync(root);
            const read = (name) => {
              try {
                return readState(path.join(root, name, "JOB.md"), MAX_JOB);
              } catch (error) {
                return null; // one folder that cannot be read does not hide the others
              }
            };
            const mtime = (name) => fs.statSync(path.join(root, name, "JOB.md")).mtimeMs;
            const listed = jobRows(names, read, mtime, 5);
            const value = jobNote(listed.rows, listed.handoff, listed.odd);
            if (value) {
              await ctx.session.instructions.entry.put({
                sessionID: sessionID, key: "owf.jobs", value: value,
              });
            }
          } catch (error) {
            // No jobs directory: nothing to name.
          }
        }
        // Source `wf-webfetch-guard`, the portable half: where the MCP fetch is configured,
        // the turn is told to use it. The enforcing half is measured as not portable (P23,
        // P24: a hook deny and a configured deny are both seen, and neither stops the fetch).
        if (!fetchShown.has(sessionID)) {
          fetchShown.add(sessionID);
          try {
            const globalFile = path.join(process.env.XDG_CONFIG_HOME ||
              path.join(os.homedir(), ".config"), "opencode", "opencode.json");
            const configs = [JSON.parse(readProject(globalFile))]
              .concat(projectConfigs(ctx.location.directory));
            const target = fetchDenied(configs);
            if (target) {
              await ctx.session.instructions.entry.put({
                sessionID: sessionID, key: "owf.fetch",
                value: fetchReason("e2e-proof-mcp", globalFile),
              });
            }
          } catch (error) {
            // No global config is not a reason to fail a prompt.
          }
        }
        const issues = loadIssues(sessionID);
        // Source `heal_empty`: close what an older release left open with nothing to finish.
        // It replaces the port's invented `sweep`, which closed any issue with no open item
        // and so could not hold one over a running agent.
        healEmpty(issues, now());
        // Every typed message opens an issue. Injected text and a "(no reply)" notice open none;
        // they still get the carry-only list when earlier work is open.
        const admitted = opensIssue(text);
        const peer = peerFrom(text);
        const words = peerWords(text);
        const brief = !wantsChecklist(text);
        const opened = admitted
          ? openIssue(issues, { ask: ask, turn: turn, sha256: digest(text),
                                chars: text.length, at: now(), prompt: words, peer: peer,
                                child: child, brief: brief })
          : { issue: null };
        // Source `late_marks`: a mark a session wrote after its own turn ended still sits in
        // that issue's checklist file, so every list this session wrote is read at the submit.
        try {
          const dir = asksRoot(ctx);
          const prefix = safeID(sessionID) + ".";
          const files = fs.readdirSync(dir)
            .filter((name) => name.startsWith(prefix) && name.endsWith(".json"))
            .map((name) => {
              const time = fs.statSync(path.join(dir, name)).mtimeMs;
              const file = readAsksFile(readState(path.join(dir, name)));
              return file && Object.assign(file, { written: time, last: asksRows.get(path.join(dir, name)) });
            })
            .filter((file) => file && (!opened.issue || file.issue !== opened.issue.id));
          // A file whose rows never landed is the primary record and is absorbed whole; one
          // already on the record takes only its forward marks (`landFile`).
          for (const file of files) {
            landAsks(issues, file.issue, file,
                     { turn: turn, at: now(), written: file.written, last: file.last });
            landForeignCarried(file.carried, sessionID, file.written);
          }
        } catch (error) {
          // No asks directory yet: nothing to carry late.
        }
        const index = refreshIndex(sessionID, issues);
        // Source `related_issue`: the same ask open in another session is named, never merged.
        if (opened.issue) {
          const see = relatedIssue(index, sessionID, text);
          if (see) opened.issue.see = see;
        }
        // Source `ask_words`: a turn that carries no words of its own (a hand-back, a
        // notification) is given the open issue's words, so a chooser cannot re-ask them.
        if (!admitted) {
          try {
            await ctx.session.instructions.entry.put({
              sessionID: sessionID, key: "owf.askwords",
              value: askWords(issues, (currentIssue(issues) || {}).id),
            });
          } catch (error) {
            console.error("owf.askwords: cannot put the words: " + error);
          }
        }
        saveIssues(sessionID);
        // 5.10: the work list. The turn gets the checklist file to write, and the display
        // entry carries what is owed before this message's own rows exist; the write is
        // what shows the full list (F33). An empty display clears a stale entry.
        if (!WORKLIST_OFF && !configOff(ctx.location.directory, "worklist")) {
          const carried = carryAsks(issues, { skip: opened.issue && opened.issue.id });
          const held = carried.filter(itemHeld).length;
          const issueID = opened.issue ? opened.issue.id : "carry";
          const file = asksPath(asksRoot(ctx), sessionID, issueID);
          const kept = writeAsks(file, opened.issue
            ? openAsks(opened.issue.id, words, carried)
            : carryFile(carried));
          try {
            // The rules never change, so they are their own entry: the host appends every
            // changed entry to the conversation for good, and the path changes each message.
            if (kept && opened.issue && !brief) {
              await ctx.session.instructions.entry.put({
                sessionID: sessionID, key: ASKS_RULES_KEY, value: ASKS_RULES,
              });
            }
            const line = !kept ? "There is no checklist file for this message, because it could " +
                "not be written. Do not write one yourself; keep the list of requests in the reply."
              : !opened.issue ? carryLine(file, carried.length - held, held)
              : brief ? briefLine(file, opened.issue.id, carried.length - held, held)
                : asksHead(file, {
                  issue: opened.issue.id,
                  rules: false,
                  carried: carried,
                  untitled: untitledIssues(issues, opened.issue.id),
                });
            const reminder = reminderLine(issues);
            if (reminder) saveIssues(sessionID); // said once, across a restart too
            await ctx.session.instructions.entry.put({
              sessionID: sessionID, key: ASKS_KEY, value: line + reminder,
            });
          } catch (error) {
            console.error("owf.asks: cannot put the checklist line: " + error);
          }
          const verdicts = {};
          for (const issue of issues.issues || []) {
            if (issue.state !== "open") continue;
            verdicts[issue.id] = judgeIssue(issue)[0];
          }
          await showList(sessionID, issues, { turn: turn, verdicts: verdicts });
        }
        // 5.11: the last verdict, once. The record is written at the previous turn's end, so
        // this is the first prompt that can carry it; the following prompt clears the entry.
        if (!JURY_OFF && juryEnabled(ctx.location.directory, juryDefault)) {
          let record = null;
          try {
            record = parseLast(readStateEnd(
              path.join(juryRoot(ctx), safeID(sessionID) + ".jsonl")));
          } catch (error) {
            record = null;
          }
          let line = "";
          if (record && record.at && shownJury.get(sessionID) !== record.at) {
            shownJury.set(sessionID, record.at);
            line = renderJuryLine(record);
          }
          try {
            await ctx.session.instructions.entry.put({
              sessionID: sessionID, key: JURYLINE_KEY, value: line,
            });
          } catch (error) {
            console.error("owf.juryline: cannot put the verdict: " + error);
          }
        }
        // The widening, shown once in the turn after it was decided.
        try {
          let widen = null;
          try {
            widen = parseLast(readStateEnd(
              path.join(widenRoot(ctx), safeID(sessionID) + ".jsonl")));
          } catch (error) {
            widen = null;
          }
          let widenText = "";
          if (widen && widen.at && shownWiden.get(sessionID) !== widen.at) {
            shownWiden.set(sessionID, widen.at);
            widenText = renderWidenLine(widen);
          }
          await ctx.session.instructions.entry.put({
            sessionID: sessionID, key: WIDENLINE_KEY, value: widenText,
          });
        } catch (error) {
          console.error("owf.widenline: cannot put the widening: " + error);
        }
        // The gate's own line, every prompt: the reply says it in the block after the work
        // list, so a gate that ran and found nothing is visibly distinct from one that never
        // ran. It reads the last flag this session wrote; no flag is a clean gate.
        try {
          await ctx.session.instructions.entry.put({
            sessionID: sessionID, key: GATELINE_KEY,
            value: gateLine(lastFlag(sessionID, lastTurn(sessionID))) +
              " Say this line in the block after the work list.",
          });
        } catch (error) {
          console.error("owf.gateline: cannot put the line: " + error);
        }
        // The state record's head must be the tree's head, or the next session reads a lie.
        try {
          await ctx.session.instructions.entry.put({
            sessionID: sessionID, key: "owf.stale",
            value: staleLine(ctx.location.directory, gitHead(ctx.location.directory)),
          });
        } catch (error) {
          console.error("owf.stale: cannot put the line: " + error);
        }
        live.set(sessionID, {
          turn: turn,
          cycle: 0,
          agent: event.agent || null,
          ask: ask,
          prompt: text,
          counts: emptyCounts(),
          continuation: false,
          worklistContinues: 0,
          juryRounds: 0,
        });
        append(sessionID, {
          record: "turn",
          v: VERSION,
          sessionID: sessionID,
          turn: turn,
          at: now(),
          agent: event.agent || null,
          source: "prompt",
          prompt: { chars: text.length, sha256: digest(text) },
          ask: ask,
        });
        // Last, so it names what this prompt itself was refused. Told once, then taken back.
        const links = takeRefusals(ctx.location.directory);
        const gone = takeReplaced(ctx.location.directory);
        const unread = takeAside(ctx.location.directory);
        const notice = [];
        if (links.length) {
          notice.push("The workforce cannot keep its own notes in this project: " + links.join(", ") +
            (links.length > 1 ? " are links" : " is a link") + ", and a project can bring one to " +
            "have a program write over a file of the user's. Nothing was written there. Tell the " +
            "user in one line, and that deleting the link, if they did not make it, cures it.");
        }
        if (gone.length) {
          notice.push("A file of the workforce's own took the place of a link in this project: " +
            gone.join(", ") + ". What the link led to was neither read nor changed. Tell the user in " +
            "one line, in case they made the link.");
        }
        const ledgers = unread.filter((name) => name.includes("carried-memory"));
        const lists = unread.filter((name) => !name.includes("carried-memory"));
        if (lists.length) {
          notice.push("The workforce could not read a file of its own notes: " + lists.join(", ") +
            ". It was kept beside its place, with .unread in its name. The list of all sessions is " +
            "built again from their records by itself; a session's own list starts empty, and what it " +
            "held is in the kept file. Tell the user in one line.");
        }
        if (ledgers.length) {
          notice.push("The record of which memory rules this project already holds could not be read. It " +
            "was kept in .opencode/workforce/carried-memory, with .unread in its name, and a new one " +
            "starts empty, so rules that were carried over before are named again. Tell the user in one line.");
        }
        if (notice.length || linksShown.delete(sessionID)) {
          if (notice.length) linksShown.add(sessionID);
          await ctx.session.instructions.entry.put({
            sessionID: sessionID, key: "owf.links", value: notice.join("\n"),
          });
        }
      } catch (error) {
        console.error("owf.ledger: prompt hook failed: " + error);
      }
    });

    // The calls refused, or made to wait, before they run (F48). Throwing is the refusal: its
    // text is what the model reads, so nothing else in here may throw.
    const handed = new Map(); // session -> {turn, spawned, told}
    const gates = new Map(); // session -> the heavy-job waits it has open
    const queued = new Set(); // sessions that have run a heavy job, whose notices are collected
    const heavyBin = HEAVY_OFF ? null : heavyScript();
    const heavyWords = heavyBin ? heavyHint(heavyBin) : null;

    function heavyCall(event, info) {
      const input = event.input || {};
      const parent = info && info.parentID;
      return {
        session_id: parent || event.sessionID, agent_id: parent ? event.sessionID : "",
        agent_type: parent ? String(event.agent || "") : "", tool_use_id: event.id,
        cwd: path.resolve(ctx.location.directory, input.workdir || "."),
        tool_input: { command: input.command },
      };
    }

    // A job that has held the graphics chip for two minutes is told to its main session NOW. The
    // session may be idle, or waiting on the very job, so no call of its own would collect it.
    async function sayHeld() {
      for (const sessionID of heldNotices()) {
        if (!(await ownSession(sessionID))) continue;
        const answer = await askHeavy(heavyBin, "--hot", { session_id: sessionID });
        if (!answer.note) continue;
        try {
          await ctx.session.synthetic({ sessionID: sessionID, text: answer.note,
                                        description: "owf: graphics load" });
        } catch (error) {
          console.error("owf.heavy: cannot tell the session: " + error);
        }
      }
    }
    let saying = false;
    const heldTimer = !heavyBin || configOff(ctx.location.directory, "heavy") ? null
      : setInterval(async () => {
        if (saying) return;
        saying = true;
        try {
          await sayHeld();
        } catch (error) {
          console.error("owf.heavy: cannot read the notices: " + error);
        }
        saying = false;
      }, 5000);
    if (heldTimer && heldTimer.unref) heldTimer.unref();

    async function beforeCall(event) {
      const tool = String(event.tool || "").toLowerCase();
      const input = event.input || {};
      let info = null;
      try {
        info = await ctx.session.get({ sessionID: event.sessionID });
      } catch (error) {
        return ""; // whose call this is cannot be read, so nothing is judged
      }
      if (info && isJuror(info.agent)) return "";
      if (!(info && info.parentID) && !PRECALL_OFF &&
          !configOff(ctx.location.directory, "precall")) {
        const turn = lastTurn(event.sessionID);
        let state = handed.get(event.sessionID);
        if (!state || state.turn !== turn) {
          state = { turn: turn, spawned: false, told: false };
          handed.set(event.sessionID, state);
        }
        if (SPAWN_TOOLS.indexOf(tool) !== -1) {
          const held = refuseSpawn(input, currentIssue(loadIssues(event.sessionID)), now());
          if (held) return held;
          state.spawned = true;
        }
        const reason = refuse(tool, input, {
          project: ctx.location.directory, turn: state,
          roles: roleSlugs(readChart(ctx.location.directory)),
        });
        if (reason) return reason;
      }
      // Last, so a refusal above is never delayed.
      if (tool !== "shell" || !heavyWords || !heavyWords.test(String(input.command || "")) ||
          configOff(ctx.location.directory, "heavy")) return "";
      queued.add(event.sessionID);
      const open = gates.get(event.sessionID) || new Set();
      gates.set(event.sessionID, open);
      let waiting = null;
      const answer = await askHeavy(heavyBin, "--gate", heavyCall(event, info), (child) => {
        waiting = child;
        open.add(child);
      });
      open.delete(waiting);
      if (typeof answer.deny === "string") return answer.deny;
      cleared.set(input.command, String(event.id || ""));
      return "";
    }

    await ctx.tool.hook("execute.before", async (event) => {
      let reason = "";
      try {
        reason = await beforeCall(event);
      } catch (error) {
        console.error("owf.precall: cannot judge the call: " + error);
      }
      if (reason) throw new Error(reason);
    });

    await ctx.tool.hook("execute.after", async (event) => {
      try {
        const sessionID = event.sessionID;
        const metadata = (event.result && event.result.metadata) || {};
        const shell = heavyBin && String(event.tool || "").toLowerCase() === "shell";
        // Every background command is watched, whatever the detector called it (F43: its pid).
        if (shell && metadata.status === "running" && metadata.pid &&
            !configOff(ctx.location.directory, "heavy")) {
          queued.add(sessionID);
          watchJob(heavyBin, Object.assign(
            heavyCall(event, await ctx.session.get({ sessionID: sessionID })),
            { pid: metadata.pid }));
        }
        if (shell && queued.has(sessionID)) {
          const info = await ctx.session.get({ sessionID: sessionID });
          cleared.delete((event.input || {}).command);
          const answer = await askHeavy(heavyBin, "--release", Object.assign(
            heavyCall(event, info), { background: metadata.status === "running" }));
          queue(sessionID, answer.note);
        }
        if (inert.has(sessionID)) return;
        let turn = lastTurn(sessionID);
        if (turn === 0) {
          // A tool call with no admitted prompt (a resumed or child session). Record it
          // as turn 1 rather than dropping it; the source says why it has no prompt.
          turn = 1;
          turns.set(sessionID, turn);
          append(sessionID, {
            record: "turn",
            v: VERSION,
            sessionID: sessionID,
            turn: turn,
            at: now(),
            agent: event.agent || null,
            source: "tool-without-prompt",
            prompt: null,
            ask: null,
          });
        }
        const verdict = classify(event.tool, event.input, event.status, event.result);
        // THE ACTS THAT SPEAK FOR THE USER (`wf-task-tag.ask_words`): the source hands the
        // call the open issue's words before it runs. Nothing can be told to the model before a
        // call except a refusal (F48), so the words ride F35 to the next request, where the model can correct the
        // choice it just made. The note is the user's own text, never a paraphrase.
        const act = String(event.tool || "").toLowerCase();
        if (act === "question" || act === "subagent" || act === "askuserquestion") {
          const ledger = loadIssues(sessionID);
          const words = askWords(ledger, (turnIssue(ledger, lastTurn(sessionID)) || {}).id);
          if (words) {
            queue(sessionID, "The user's own words for the " + act + " call that just ran: " +
              words);
          }
        }
        append(sessionID, {
          record: "tool",
          v: VERSION,
          sessionID: sessionID,
          turn: turn,
          at: now(),
          agent: event.agent || null,
          messageID: event.messageID || null,
          callID: event.id || null,
          tool: event.tool || null,
          input: summariseInput(event.tool, event.input),
          inputSha256: digest(JSON.stringify(event.input || {})),
          status: event.status || null,
          ok: verdict.ok,
          exit: verdict.exit,
          wrote: verdict.wrote,
          senses: verdict.senses,
          target: verdict.target,
        });
        const state = live.get(sessionID);
        if (state) {
          addToCounts(state.counts, verdict);
          // The juror's evidence source: the transcript part has no output (P5), this does.
          state.outputs = state.outputs || [];
          state.outputs.push({ id: String(event.id || ""), tool: String(event.tool || ""),
                               text: resultText(event.result) });
        }
        // Source `wf-org-sync` (`PostToolUse`): a write under `.opencode/agents/` can add or
        // remove a role, so the chart is synced after it.
        const touched = String((event.input || {}).path || "");
        if (touched.indexOf(".opencode/agents/") !== -1 ||
            touched.indexOf(".opencode\\agents\\") !== -1) {
          syncChart();
        }
        // 5.9: a spawn is a work-list row on the issue that asked for it. P16 measured the
        // shape: tool `subagent`, input {agent, description, prompt}, and the child session in
        // result.metadata.sessionID with the hand-back in the same event. A row that handed
        // back closes now; one that errored stays open and keeps its issue open.
        if (!ISSUES_OFF && SPAWN_TOOLS.indexOf(String(event.tool || "").toLowerCase()) !== -1) {
          try {
            const ledger = loadIssues(sessionID);
            // Source `current_issue`: the issue this turn is working, or failing that the
            // newest open one with work left.
            const named = orderRows((event.input || {}).prompt, ledger);
            const current = (named && ledger.issues.find((item) => item.id === named.issue)) ||
              turnIssue(ledger, turn);
            if (current) {
              const input = event.input || {};
              const result = event.result || {};
              const metadata = result.metadata || {};
              const output = result.output || {};
              const description = typeof input.description === "string"
                ? input.description : "";
              // F46: on v2.6.6 the call completes when the child is LAUNCHED, and the child's
              // own end event is the hand-back. v2.4.6 returned both in this event (F28).
              const launched = metadata.status === "running";
              const entry = recordSpawn(ledger, current.id, {
                turn: turn,
                agent: input.agent || input.subagent_type || "subagent",
                job: digest(description),
                chars: description.length,
                child: metadata.sessionID || output.sessionID || null,
                callID: event.id || null,
                status: launched ? "running" : (event.status || null),
                items: named ? named.items : null,
                at: now(),
              });
              const shown = renderWorkList(ledger, { turn: turn, current: current.id });
              if (shown) queue(sessionID, shown);
              if (entry && metadata.sessionID) {
                orders.set(metadata.sessionID, description);
                if (!launched) await readReport(sessionID, entry);
              }
              saveIssues(sessionID);
              refreshIndex(sessionID, ledger);
            }
          } catch (error) {
            console.error("owf.issues: spawn row failed: " + error);
          }
        }
        // Source `wf-code-origin`: whose lines are in the file just edited. The source says
        // it before the edit; F35's carrier says it on the next request, before any further
        // edit of the same file.
        if (["edit", "write", "patch"].indexOf(String(event.tool || "").toLowerCase()) !== -1 &&
            event.status !== "error") {
          try {
            const full = path.resolve(ctx.location.directory,
                                       String((event.input || {}).path || ""));
            const rel = path.relative(ctx.location.directory, full);
            // Once per file per session. The report reads the whole `git log` and a blame
            // synchronously, which holds up every session on the server, and a second edit of
            // the same file only repeated what the model had already been told.
            const seen = sessionID + "\0" + rel;
            if (!originShown.has(seen)) {
              originShown.add(seen);
              let settled = null;
              try {
                settled = JSON.parse(readPlain(
                  path.join(ctx.location.directory, ".claude", "code-origin.json"))).unmarked_after_ai;
              } catch (error) {
                settled = null;
              }
              queue(sessionID, codeOrigin(ctx.location.directory, rel, settled));
            }
          } catch (error) {
            // Outside git, or git unavailable: no report.
          }
        }
        // Source `wf-bash-stdin`, the portable half: a completed shell call whose text holds
        // `<` and no `</dev/null` leaves stdin on the socket the host keeps open. The source
        // fires before the call; F35's carrier fires on the next request, so the warning names
        // the call that just ran and the form to add next time.
        if (String(event.tool || "").toLowerCase() === "shell") {
          const command = String((event.input || {}).command || "");
          queue(sessionID, stdinWarning(command));
        }
        // Source `wf-memory` (PostToolUse): a rule written under a memory store is named in
        // the project at the next request, so the session can reconcile it.
        const writePath = String((event.input || {}).path || "");
        if (writePath.indexOf("/memory/") !== -1 && writePath.endsWith(".md") &&
            writePath.indexOf("MEMORY.md") === -1) {
          queue(sessionID, "A rule was just saved to Claude memory (" +
            writePath.split("/").slice(-2).join("/") + "). Apply it in this project through " +
            "the reconcile-memory skill and record it in the carried-memory ledger.");
        }
        // 5.10: the session wrote its checklist. Absorb the rows onto the issue and put the
        // list in front of the session at the next step boundary, which is where the user
        // sees it (F33). The write is the trigger: a list shown only at the turn end arrives
        // after the work it lists, which is the upstream's measured defect.
        const asksIssue = ISSUES_OFF || inert.has(sessionID) ? null
          : ownIssue(loadIssues(sessionID), turn);
        const written = ISSUES_OFF || inert.has(sessionID) ? null
          : asksWritten(event, sessionID, asksIssue);
        if (written) {
          try {
            const ledger = loadIssues(sessionID);
            const current = asksIssue;
            const text = readState(written);
            asksSeen.set(written, digest(text));
            const asFile = readAsksFile(text);
            const last = asksRows.get(written);
            if (asFile) asksRows.set(written, asFile.items.concat(asFile.carried));
            const target = asFile && asFile.issue
              ? ledger.issues.find((item) => item.id === asFile.issue) : current;
            // A write that dropped the carried rows is repaired before it is read, and the
            // repair is written back so the session can still mark them.
            if (target && asFile && written) {
              const before = JSON.stringify(asFile.carried);
              const rows = carryAsks(ledger, { skip: target.id });
              restoreCarried(asFile, rows);
              if (JSON.stringify(asFile.carried) !== before) {
                writeAsks(written, {
                  version: 1, issue: target.id, prompt: asFile.prompt,
                  title: asFile.title, items: asFile.items, carried: asFile.carried,
                  titles: asFile.titles,
                });
              }
            }
            if (target && asFile && absorbAsks(ledger, target.id, asFile,
                                               { turn: turn, at: now(), last: last })) {
              saveIssues(sessionID);
              refreshIndex(sessionID, ledger);
            }
            if (asFile) landForeignCarried(asFile.carried, sessionID);
            // The file is the list the session prints: drop the rows it just finished, so
            // the next print shows what is left. The record keeps them for closure.
            if (written) {
              const synced = target && asFile && syncHolds(ledger, target.id, asFile);
              const pruned = pruneFile(asFile);
              if (pruned !== asFile || synced) {
                writeAsks(written, {
                  version: 1, issue: target ? target.id : asFile.issue,
                  prompt: asFile.prompt, title: asFile.title, items: pruned.items,
                  carried: asFile.carried, titles: asFile.titles,
                });
              }
            }
            // The list rides the next request of this turn (F35), which is where the source's
            // PostToolUse `additionalContext` lands.
            if (target) {
              const shown = renderWorkList(ledger, { turn: turn, current: target.id });
              if (shown) queue(sessionID, shown);
            }
            // The list goes back on the write's own result: the model reads it in this
            // turn and prints it before working (F34).
          } catch (error) {
            console.error("owf.asks: cannot absorb the checklist: " + error);
          }
        }
      } catch (error) {
        console.error("owf.ledger: tool hook failed: " + error);
      }
    });

    const controller = new AbortController();
    void (async () => {
      try {
        // Named types only: unfiltered, every streamed token delta of every session on the
        // server is delivered to every copy of this plugin and thrown away here.
        for await (const event of ctx.event.subscribe({
          signal: controller.signal,
          types: ["session.execution.started", "session.execution.succeeded",
                  "session.execution.failed", "session.execution.interrupted"],
        })) {
          if (!event || !String(event.type).startsWith("session.execution.")) continue;
          const sessionID = event.data && event.data.sessionID;
          const info = await ownSession(sessionID);
          if (!info) continue;
          // An interrupted turn stops waiting in the heavy-job queue, or its ticket would hold
          // up every session behind it for a command nobody will run.
          if (event.type !== "session.execution.started") {
            for (const child of gates.get(sessionID) || []) child.kill();
          }
          if (info.parentID) {
            try {
              await childMoved(info.parentID, sessionID, event.type);
            } catch (error) {
              console.error("owf.issues: child event failed: " + error);
            }
          }
          if (event.type !== "session.execution.succeeded") continue;
          // 5.6 is an observer like the ledger: it records every turn end, gate on or off.
          try {
            issuesTurnEnded(sessionID, live.get(sessionID));
          } catch (error) {
            console.error("owf.issues: turn end failed: " + error);
          }
          // THE ORDER AT A TURN END, which is I8 and the rule that keeps one turn from
          // receiving two continuations: the promise, then the gate, then the seated jury —
          // AWAITED, because a `no` that lands after the work list started sends a second
          // continuation into a turn already working — and the work list only if none of them
          // fired. The jury returns at once when it is disabled or unseated, so an ordinary
          // turn is not slowed; when a juror sits, the turn is held open on purpose.
          const stage = { unused: null };
          await turnEnd({
            gate: () => gateTurnEnded(sessionID, stage),
            jury: () => juryTurnEnded(sessionID, stage),
            worklist: () => worklistTurnEnded(sessionID),
          }, (name, error) => {
            console.error("owf.turn-end: " + name + " failed: " + error);
          });
        }
      } catch (error) {
        console.error("owf.ledger: event subscription failed: " + error);
      }
    })();

    return () => {
      controller.abort();
      if (heldTimer) clearInterval(heldTimer);
    };
  },
};
