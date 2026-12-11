// index — the ledger plugin. It listens, counts, and writes; it never judges and never
// blocks. The gate (Stage 6) and the jury (Stage 7) read what this file records.
//
// Loaded by the host without being called. Two hooks, both measured:
//   session prompt  (F5/F6) starts a turn
//   tool execute.after (F7) appends one entry per call
//
// State is one JSONL file per session under <project>/.opencode/workforce/ledger/.
// Append-only, one record per line: a failed write is reported to the server log and
// never thrown into the turn. A bookkeeping hook that wedges a session is worse than
// the defect it watches.

import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";

import { addToCounts, classify, summariseInput } from "./ledger.js";
import { classifyPrompt, loadTable } from "./classify.js";

const VERSION = 1;
const OFF = process.env.OWF_LEDGER === "off";
const NESTED = process.env.OWF_NESTED === "1";

function stateRoot(ctx) {
  if (process.env.OWF_STATE_DIR) return process.env.OWF_STATE_DIR;
  return path.join(ctx.location.directory, ".opencode", "workforce", "ledger");
}

function safeID(value) {
  const text = String(value || "unknown");
  return text.replace(/[^A-Za-z0-9._-]/g, "_").slice(0, 120) || "unknown";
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
    let table = null;
    try {
      table = loadTable();
    } catch (error) {
      // The ledger still counts without the table. A missing table is reported once at
      // load, never per turn, and never thrown into a prompt.
      console.error("owf.ledger: " + error.message);
    }

    function fileFor(sessionID) {
      return path.join(root, safeID(sessionID) + ".jsonl");
    }

    function lastTurn(sessionID) {
      if (turns.has(sessionID)) return turns.get(sessionID);
      let turn = 0;
      try {
        const text = fs.readFileSync(fileFor(sessionID), "utf8");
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
        fs.mkdirSync(root, { recursive: true });
        fs.appendFileSync(fileFor(sessionID), JSON.stringify(record) + "\n");
      } catch (error) {
        console.error("owf.ledger: cannot append for " + safeID(sessionID) + ": " + error);
      }
    }

    await ctx.session.hook("prompt", (event) => {
      try {
        const sessionID = event.sessionID;
        const text = (event.prompt && event.prompt.text) || "";
        const turn = lastTurn(sessionID) + 1;
        turns.set(sessionID, turn);
        append(sessionID, {
          record: "turn",
          v: VERSION,
          sessionID: sessionID,
          turn: turn,
          at: now(),
          agent: event.agent || null,
          source: "prompt",
          prompt: { chars: text.length, sha256: digest(text) },
          ask: table ? classifyPrompt(text, table) : null,
        });
      } catch (error) {
        console.error("owf.ledger: prompt hook failed: " + error);
      }
    });

    await ctx.tool.hook("execute.after", (event) => {
      try {
        const sessionID = event.sessionID;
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
      } catch (error) {
        console.error("owf.ledger: tool hook failed: " + error);
      }
    });
  },
};
