// The model on the verdict record, through the plugin's own entry. `jury.test.mjs` proves the parts
// from values and passes with the wiring in `index.js` taken out; this file does not.

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const BIN = fs.mkdtempSync(path.join(os.tmpdir(), "owf-model-bin-"));
fs.writeFileSync(path.join(BIN, "opencode"), `#!${process.execPath}
console.log(JSON.stringify({ type: "text", sessionID: "ses_juror", part: { text: "ok: yes\\nreason: it ran" } }));
`, { mode: 0o755 });
Object.assign(process.env, { PATH: BIN + path.delimiter + process.env.PATH, OWF_JURY: "on",
  OWF_GATE: "off", OWF_HEAVY: "off", OWF_DISPATCH: "off", OWF_TZ: "off", OWF_WORKLIST_CONTINUE: "off",
  OWF_BIN: path.join(BIN, "none") });
const { default: plugin } = await import("../owf/plugin/index.js");
test.after(() => fs.rmSync(BIN, { recursive: true, force: true }));

const ASK = "Please port the passages module from the source into this project now.";
const TURN = [{ type: "user", text: ASK },
              { type: "assistant", content: [{ type: "text", text: "Done." }] }];

// The verdict record of one judged turn, when the juror's session holds `juror`.
async function verdictOf(juror) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "owf-model-"));
  const hooks = [];
  const on = (name, fn) => hooks.push([name, fn]);
  const sessionID = "ses_model001";
  let wake = null;
  const dispose = await plugin.setup({
    location: { directory: dir }, storage: { get: async () => null, set: async () => {} },
    shell: { hook: on }, permission: { hook: on }, tool: { hook: on }, skill: { list: async () => [] },
    session: { hook: on, synthetic: async () => {}, instructions: { entry: { put: async () => {} } },
               get: async () => ({ id: sessionID, agent: "build", model: { providerID: "a", id: "asked" } }),
               context: async (arg) => {
                 if (arg.sessionID !== "ses_juror") return TURN;
                 if (!juror) throw new Error("no such session");
                 return juror;
               } },
    event: { subscribe: async function* ({ signal }) {
      await new Promise((resolve) => { wake = resolve; signal.addEventListener("abort", resolve); });
      if (!signal.aborted) yield { type: "session.execution.succeeded", data: { sessionID } };
    } },
  });
  const file = path.join(dir, ".opencode", "workforce", "jury", sessionID + ".jsonl");
  try {
    for (const [name, fn] of hooks) if (name === "prompt") await fn({ sessionID, prompt: { text: ASK } });
    wake();
    for (let tries = 0; !fs.existsSync(file) && tries < 500; tries += 1) {
      await new Promise((resolve) => setTimeout(resolve, 10));
    }
    const { model, modelRan } = JSON.parse(fs.readFileSync(file, "utf8"));
    return [model, modelRan];
  } finally {
    dispose();
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

test("the record names the model asked for and the one the juror's session says answered", async () => {
  const answered = { type: "assistant", finish: "stop", model: { providerID: "a", id: "other" },
                     content: [{ type: "text", text: "ok: yes" }] };
  assert.deepEqual(await verdictOf([{ type: "user" }, answered]), ["a/asked", "a/other"]);
});

test("a refused request or an unreadable session names no model that ran", async () => {
  const refused = { type: "assistant", finish: "error", model: { providerID: "a", id: "asked" },
                    content: [], error: { type: "provider.invalid-request" } };
  assert.deepEqual(await verdictOf([{ type: "user" }, refused]), ["a/asked", null]);
  assert.deepEqual(await verdictOf(null), ["a/asked", null]);
});
