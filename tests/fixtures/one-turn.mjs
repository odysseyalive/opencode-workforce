// One turn through the plugin's own entry: its prompts, one shell, one edit and the turn's end.
// As a program, `one-turn.mjs <project> <session>`, it prints how often the end was judged,
// and the most memory it held when that is more than a turn needs.

import path from "node:path";
import { pathToFileURL } from "node:url";

export async function oneTurn(plugin, root, sessionID, prompts = 1) {
  const hooks = [];
  const on = (name, fn) => hooks.push([name, fn]);
  const run = async (name, event) => { for (const [at, fn] of hooks) if (at === name) await fn(event); };
  const said = [];
  const all = {};
  let sent = 0;
  let wake = null;
  const stop = await plugin.setup({
    location: { directory: root }, storage: { get: async () => null, set: async () => {} },
    shell: { hook: on }, permission: { hook: on }, tool: { hook: on }, skill: { list: async () => [] },
    session: { hook: on, synthetic: async () => { sent += 1; }, get: async () => ({ id: sessionID, agent: "build" }),
               context: async () => [{ type: "user", text: "x" },
                                     { type: "assistant", content: [{ type: "text", text: "It was removed." }] }],
               instructions: { entry: { put: async (entry) => { all[entry.key] = entry.value; if (entry.key === "owf.links") said.push(entry.value); } } } },
    event: { subscribe: async function* ({ signal }) {
      await new Promise((resolve) => { wake = resolve; signal.addEventListener("abort", resolve); });
      if (!signal.aborted) yield { type: "session.execution.succeeded", data: { sessionID } };
    } },
  });
  try {
    for (let n = 0; n < prompts; n += 1) {
      await run("prompt", { sessionID, prompt: { text: "Why was the passages module removed from this project after the port landed?" } });
    }
    await run("create.before", { sessionID, env: {} });
    await run("execute.after", { sessionID, tool: "edit", status: "completed", input: { path: "a.py" }, output: {} });
    wake();
    for (let tries = 0; !sent && tries < 300; tries += 1) await new Promise((resolve) => setTimeout(resolve, 10));
  } finally {
    stop();
  }
  return { sent, said, told: all };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const { default: plugin } = await import("../../owf/plugin/index.js");
  const { sent } = await oneTurn(plugin, path.resolve(process.argv[2]), process.argv[3]);
  const most = Math.round(process.resourceUsage().maxRSS / 1024);
  console.log("judged " + sent + (most > 500 ? ", held " + most + " MB" : ""));
  process.exit(0);
}
