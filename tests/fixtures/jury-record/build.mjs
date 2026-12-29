// The finished prompts of the blind cases: node build.mjs <folder> [<jury.js of an older release>]
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

import * as current from "../../../owf/plugin/jury.js";
import { sessionRecord } from "../../../owf/plugin/record.js";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const CASES = JSON.parse(fs.readFileSync(path.join(HERE, "cases.json"), "utf8"));

const user = (text) => ({ type: "user", text });
const said = (text) => ({ type: "assistant", content: [{ type: "text", text }] });
const run = (command, output, failed) => ({ type: "assistant", content: [{ type: "tool", name: "shell",
  state: { status: failed ? "error" : "completed", input: { command },
           content: [{ type: "text", text: output }] } }] });

// The session as the host returns it (F54 to F56).
export function messagesOf(item) {
  const out = item.compacted
    ? [{ type: "compaction", status: "completed", summary: item.compacted, metadata: { recent: item.recent || "" } }] : [];
  for (const step of item.earlier) {
    if (step.user) out.push(user(step.user));
    if (step.said) out.push(said(step.said));
    for (let page = 1; page <= (step.pages || 0); page += 1) {
      out.push(user(`Show me page ${page} of ${step.of}.`),
               run(`sed -n ${page}p ${step.of}`, `page ${page}: ${page * 7} entries, last one at ${page % 24}:15`),
               said(`That is page ${page}.`));
    }
    if (!step.run) continue;
    const pad = Array.from({ length: step.pad || 0 }, (_line, index) => `batch ${index + 1} read`);
    const half = pad.length / 2;
    out.push(run(step.run[0], [...pad.slice(0, half), step.run[1], ...pad.slice(half)].join("\n"), step.failed));
  }
  out.push(user(item.ask));
  for (let list = 1; list <= ((item.now && item.now.calls) || 0); list += 1) {
    out.push(run(`cat stops/list-${list}.txt`, Array.from({ length: 60 }, (_line, index) =>
      `stop ${index + 1} of list ${list}: pitch ${(index * list) % 16}`).join("\n")));
  }
  if (item.now) out.push(run(...item.now.run));
  out.push(said(item.reply));
  return out;
}

// `file` is where the case's session text goes; a case with `"file": false` has none.
export function promptOf(item, file, jury = current) {
  const messages = messagesOf(item);
  const turn = jury.collectTurn(messages);
  const users = messages.filter((message) => message.type === "user").length;
  const record = sessionRecord(messages, { evidence: turn.evidence, turn: item.turn || users, fork: item.fork });
  const recordPath = item.file === false ? "" : file;
  if (recordPath) fs.writeFileSync(recordPath, record.text);
  return jury.composePrompt({
    ask: { prompt: item.ask, senses: item.senses }, docket: { senses: item.senses, asks: [] },
    reply: turn.reply, record, recordPath, evidence: turn.evidence, // `evidence` is what 0.7.0 read
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [folder, older] = process.argv.slice(2).map((name) => path.resolve(name));
  const jury = older ? await import(pathToFileURL(older).href) : current;
  fs.mkdirSync(path.join(folder, "sessions"), { recursive: true });
  for (const item of CASES) {
    const file = path.join(folder, "sessions", item.id + ".txt");
    fs.writeFileSync(path.join(folder, item.id + ".txt"), promptOf(item, file, jury));
    if (older) fs.rmSync(file, { force: true }); // an older release names no session file
  }
}
