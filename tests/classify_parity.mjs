// Runs the shipped JS classifier on the prompts the Python parity helper wrote to a temp
// file, and prints one {prompt, js} per case. The helper owns the prompts and the expected
// result; this file owns nothing but the call, so the two sides cannot accidentally share a
// fixture that only one of them understands.

import fs from "node:fs";

import { classifyPrompt, compileTable } from "../owf/plugin/classify.js";

const input = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const table = compileTable(JSON.parse(
  fs.readFileSync(new URL("../owf/data/task-kinds.json", import.meta.url), "utf8")
));

const out = input.cases.map((item) => {
  const result = classifyPrompt(item.prompt, table);
  return {
    prompt: item.prompt,
    js: result.kinds.map((hit) => [hit.kind, hit.sense]),
  };
});

process.stdout.write(JSON.stringify({ cases: out }));
