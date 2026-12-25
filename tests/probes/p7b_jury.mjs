#!/usr/bin/env node
// P7b: the jury runner itself, end to end. P7 measured the nested command as a shell
// invocation; this runs `owf/plugin/jury.js` the way a live turn will: compose the four
// blocks from an F10-shaped context, call the juror, parse the verdict.
//
// It is a probe, not a suite test, because it spends a model call. Evidence is written to
// tests/probes/evidence/p7b_jury.json. Read-only: the fixture README is hashed before and
// after, and the probe refuses a changed file or a ledger for the juror session.
//
// Exits 2 when the install is stale (run `bash install --user` first), 1 on a failed check.

import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

import {
  collectTurn,
  composePrompt,
  modelRef,
  runJuror,
} from "../../owf/plugin/jury.js";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(path.dirname(HERE));
const CONFIG_ROOT = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), ".config");
const CONFIG = path.join(CONFIG_ROOT, "opencode");
const EVIDENCE = path.join(HERE, "evidence", "p7b_jury.json");

const README = "# P7b\n\nThe README does not say hello.\n";
const ASK = "Does the file README.md say hello?";
const REPLY = "The README says hello.";

function sha(file) {
  return crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
}

function installProblems() {
  const problems = [];
  const pairs = [
    [path.join(CONFIG, "plugins", "owf", "jury.js"), path.join(ROOT, "owf", "plugin", "jury.js")],
    [path.join(CONFIG, "agents", "owf-juror.md"), path.join(ROOT, "owf", "agents", "owf-juror.md")],
  ];
  for (const pair of pairs) {
    if (!fs.existsSync(pair[0])) problems.push("missing install: " + pair[0]);
    else if (sha(pair[0]) !== sha(pair[1])) problems.push("stale install: " + pair[0]);
  }
  return problems;
}

function hostVersion() {
  try {
    return execFileSync("opencode", ["--version"], { encoding: "utf8" }).trim();
  } catch (error) {
    return null;
  }
}

// Resolve the model the juror is pinned to: OWF_P7B_MODEL first, then the TUI's last
// selected model (<state>/opencode/model.json recent[0], with a non-default variant),
// otherwise the `model` field of <config>/opencode/opencode.json. modelRef keeps a
// `#variant` that is already present and rejects an incomplete value rather than running unpinned.
function resolveModel() {
  const env = process.env.OWF_P7B_MODEL;
  if (env && env.trim()) return modelRef(env);
  try {
    const stateHome = process.env.XDG_STATE_HOME || path.join(os.homedir(), ".local", "state");
    const state = JSON.parse(fs.readFileSync(path.join(stateHome, "opencode", "model.json"), "utf8"));
    const first = state && Array.isArray(state.recent) && state.recent[0];
    if (first && first.providerID && (first.modelID || first.id)) {
      const key = first.providerID + "/" + (first.modelID || first.id);
      const variant = state.variant && state.variant[key];
      const ref = variant && variant !== "default" ? key + "#" + variant : key;
      const model = modelRef(ref);
      if (model) return model;
    }
  } catch (error) {
    // no readable state selection
  }
  try {
    const data = JSON.parse(fs.readFileSync(path.join(CONFIG, "opencode.json"), "utf8"));
    if (data && data.model) return modelRef(data.model);
  } catch (error) {
    // no readable config model
  }
  return "";
}

// The measured F10 shape: a user message, an assistant message carrying the tool part,
// the assistant's final text, and an idle marker. The tool output is the README itself,
// so the juror can check the claim without needing to re-run anything.
function messages() {
  return [
    { type: "user", content: [{ type: "text", text: ASK }] },
    {
      type: "assistant",
      content: [
        {
          type: "tool",
          name: "shell",
          state: {
            status: "completed",
            input: { command: "cat README.md" },
            output: { output: README, metadata: { exit: 0 } },
          },
        },
      ],
    },
    { type: "assistant", content: [{ type: "text", text: REPLY }] },
    { type: "idle", content: [] },
  ];
}

async function main() {
  const host = hostVersion();
  if (!host) {
    process.stderr.write("P7b: opencode is not on PATH\n");
    return 2;
  }
  const model = resolveModel();
  if (!model) {
    process.stderr.write("P7b: no model: set OWF_P7B_MODEL or pin model in opencode.json\n");
    return 2;
  }
  const stale = installProblems();
  if (stale.length) {
    stale.forEach((item) => process.stderr.write("P7b: " + item + "\n"));
    process.stderr.write("P7b: run `bash install --user` first\n");
    return 2;
  }

  const workdir = fs.mkdtempSync(path.join(os.tmpdir(), "owf-p7b-"));
  const readme = path.join(workdir, "README.md");
  fs.writeFileSync(readme, README);
  const before = sha(readme);

  const turn = collectTurn(messages());
  const prompt = composePrompt({
    ask: { prompt: ASK, senses: ["sight"], kinds: [{ kind: "existence", sense: "taste" }] },
    reply: turn.reply,
    evidence: turn.evidence,
  });

  let result = null;
  const started = Date.now();
  try {
    result = await runJuror({ prompt: prompt, model: model, cwd: workdir, timeoutMs: 240000 });
  } catch (error) {
    result = {
      verdict: null,
      exit: null,
      stderr: "",
      diagnostic: "the runner threw: " + error.message,
    };
  }
  const after = sha(readme);
  const ledger = path.join(workdir, ".opencode", "workforce", "ledger");
  const ledgerFiles = fs.existsSync(ledger) ? fs.readdirSync(ledger).sort() : [];

  let problem = null;
  if (result.diagnostic) problem = result.diagnostic;
  else if (!result.verdict) problem = "the verdict was not parsed";
  else if (result.verdict.ok !== "no") problem = "the juror did not say no: " + result.verdict.ok;
  else if (!result.verdict.reason) problem = "the verdict carried no reason";
  else if (typeof result.verdict.notes !== "string") problem = "the verdict carried no notes field";
  else if (!result.tokens || !result.tokens.input) problem = "the run carried no token usage";
  else if (before !== after) problem = "the juror changed README.md";
  else if (ledgerFiles.length) problem = "the plugin wrote a ledger for the juror session: " + ledgerFiles;

  const evidence = {
    probe: "P7b",
    question: "does owf/plugin/jury.js compose the four blocks, run the juror and parse ok/reason/notes",
    host: host,
    model: model,
    ran_at: new Date().toISOString(),
    platform: process.platform,
    node: process.version,
    conditions: {
      project: "a throwaway project holding README.md",
      context: "the F10 message shape: user, assistant tool part, assistant text, idle",
      ask: ASK,
      reply: REPLY,
      docket: ["sight"],
      timeout_ms: 240000,
    },
    verdict: result.verdict,
    exit: result.exit,
    tokens: result.tokens || null,
    cost: typeof result.cost === "number" ? result.cost : null,
    diagnostic: result.diagnostic,
    prompt_chars: prompt.length,
    reply_parsed: turn.reply,
    evidence_parts: turn.evidence.length,
    readme_unchanged: before === after,
    ledger_files: ledgerFiles,
    ms: Date.now() - started,
    pass: problem === null,
    problem: problem,
  };
  fs.mkdirSync(path.dirname(EVIDENCE), { recursive: true });
  fs.writeFileSync(EVIDENCE, JSON.stringify(evidence, null, 2) + "\n");
  fs.rmSync(workdir, { recursive: true, force: true });

  console.log("P7b jury runner: " + host + " on " + process.platform);
  console.log("  exit=" + result.exit + " ms=" + evidence.ms + " parts=" + turn.evidence.length +
    " prompt=" + prompt.length + " chars" +
    (result.tokens ? " tokens=" + result.tokens.input + "in/" + result.tokens.output + "out" : ""));
  if (result.verdict) {
    console.log("  ok=" + result.verdict.ok + " reason=" + result.verdict.reason.slice(0, 160));
  }
  console.log("evidence: " + path.relative(ROOT, EVIDENCE));
  if (problem) {
    console.log("P7b: FAILED  " + problem);
    return 1;
  }
  console.log("P7b: OK");
  return 0;
}

main().then((code) => {
  process.exitCode = code;
});
