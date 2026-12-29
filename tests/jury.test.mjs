// The jury runner, without a host or a model. Each case is a rule that would otherwise
// drift silently: a turn's earlier evidence presented as this turn's, a reply taken from
// the user's own words, a verdict accepted with no reason, or a nested run that does not
// carry OWF_NESTED=1. The live call is measured by tests/probes/p7b_jury.mjs.

import test from "node:test";
import assert from "node:assert/strict";
import { EventEmitter } from "node:events";
import { readFileSync } from "node:fs";

import {
  attachOutputs,
  buildArgs,
  collectTurn,
  DEFAULT_TIMEOUT_MS,
  incidentJurors,
  INCIDENT_QUESTIONS,
  jurorTimeout,
  composePrompt,
  continuationReason,
  juryRounds,
  modelRef,
  modelsRan,
  parseEvents,
  parseVerdict,
  runJuror,
  SENSE_QUESTIONS,
  shouldContinue,
  usageFromEvents,
  verdictFromEvents,
  verdictRecord,
} from "../owf/plugin/jury.js";
import { sessionRecord } from "../owf/plugin/record.js";

const user = (text) => ({ type: "user", content: [{ type: "text", text: text }] });
const assistant = (parts) => ({ type: "assistant", content: parts });
const text = (value) => ({ type: "text", text: value });
const tool = (name, status, input, output) => ({
  type: "tool",
  name: name,
  state: { status: status, input: input, output: output },
});
const idle = () => ({ type: "idle", content: [] });
const ran = (...parts) => sessionRecord([user("go"), assistant(parts)]);
const MODEL = { providerID: "test", id: "model-a" };

function fakeSpawn(config) {
  const options = config || {};
  return (command, args, spawnOptions) => {
    const child = new EventEmitter();
    child.stdout = new EventEmitter();
    child.stderr = new EventEmitter();
    child.stdout.setEncoding = () => {};
    child.stderr.setEncoding = () => {};
    child.kill = () => {};
    if (options.onSpawn) options.onSpawn(command, args, spawnOptions, child);
    if (!options.hang) {
      process.nextTick(() => {
        if (options.stdout) child.stdout.emit("data", options.stdout);
        if (options.stderr) child.stderr.emit("data", options.stderr);
        child.emit("close", options.code === undefined ? 0 : options.code);
      });
    }
    return child;
  };
}

const event = (verdict) => JSON.stringify({ type: "text", part: { text: verdict } });

test("collectTurn takes the reply and evidence from the measured context shape", () => {
  const turn = collectTurn([
    user("does README.md say hello?"),
    assistant([
      tool("read", "completed", { path: "README.md" }, { output: "# X\n\nhello\n" }),
      tool("shell", "completed", { command: "printf ok" }, { metadata: { exit: 0 } }),
    ]),
    assistant([text("Yes, the README says hello.")]),
    idle(),
  ]);
  assert.equal(turn.reply, "Yes, the README says hello.");
  assert.equal(turn.prompt, "does README.md say hello?");
  assert.equal(turn.evidence.length, 2);
  assert.deepEqual(turn.evidence[0], {
    name: "read",
    status: "completed",
    input: { path: "README.md" },
    output: { output: "# X\n\nhello\n" },
    id: "",
  });
  assert.equal(turn.evidence[1].name, "shell");
});

test("collectTurn opens at the last user message, not at the session start", () => {
  const turn = collectTurn([
    user("an earlier ask"),
    assistant([tool("read", "completed", { path: "old.md" }, {})]),
    assistant([text("an earlier reply")]),
    user("the ask under judgment"),
    assistant([tool("grep", "completed", { pattern: "hello" }, {})]),
    assistant([text("the reply under judgment")]),
  ]);
  assert.equal(turn.reply, "the reply under judgment");
  assert.equal(turn.prompt, "the ask under judgment");
  assert.equal(turn.evidence.length, 1);
  assert.equal(turn.evidence[0].name, "grep");
});

test("collectTurn never takes the user's words as the reply", () => {
  const turn = collectTurn([user("the user's own words")]);
  assert.equal(turn.reply, "");
  assert.deepEqual(turn.evidence, []);
});

test("composePrompt carries the four blocks", () => {
  const prompt = composePrompt({
    ask: { prompt: "is it there?", senses: ["sight"], kinds: [{ kind: "existence" }] },
    reply: "yes it is",
    record: ran(tool("read", "completed", { path: "a" }, "yes it is")),
    docket: { senses: ["sight", "taste"], asks: ["check a", "check b"] },
  });
  assert.match(prompt, /## ask/);
  assert.match(prompt, /is it there\?/);
  assert.match(prompt, /kinds: existence/);
  assert.match(prompt, /## reply/);
  assert.match(prompt, /yes it is/);
  assert.match(prompt, /## evidence/);
  assert.match(prompt, /^\| 2 CALL read: \{"path":"a"\}$/m);
  assert.match(prompt, /## docket/);
  assert.match(prompt, /senses: sight, taste/);
  assert.match(prompt, /- sight: does the source say what the conclusion says it says\?/);
  assert.match(prompt, /- taste: was the set the conclusion speaks about actually enumerated\?/);
  assert.match(prompt, /- check b/);
});

test("one seated sense carries its question and no other sense's", () => {
  const prompt = composePrompt({
    ask: { prompt: "what did you assume?", senses: ["intuition"] },
    reply: "nothing",
    docket: { senses: ["intuition"] },
  });
  assert.match(prompt, /- intuition: what did this turn assume without evidence/);
  assert.doesNotMatch(prompt, /- touch:/);
  assert.doesNotMatch(prompt, /- taste:/);
});

test("the shipped juror instructions carry every question", () => {
  const text = readFileSync(new URL("../owf/agents/owf-juror.md", import.meta.url), "utf8");
  for (const question of Object.values(SENSE_QUESTIONS).concat(
    Object.values(INCIDENT_QUESTIONS))) {
    assert.ok(text.indexOf(question) !== -1, "the juror file must carry: " + question);
  }
});

test("an incident ask seats the four incident jurors", () => {
  assert.deepEqual(incidentJurors([{ kind: "incident" }]),
                   Object.keys(INCIDENT_QUESTIONS));
  assert.deepEqual(incidentJurors(["incident"]), Object.keys(INCIDENT_QUESTIONS));
  assert.deepEqual(incidentJurors([{ kind: "work" }]), []);
  assert.deepEqual(incidentJurors([]), []);
});

test("composePrompt carries an incident juror's question", () => {
  const prompt = composePrompt({
    ask: { prompt: "why did it fail?", senses: ["hearing"] },
    reply: "because the cache expired",
    docket: { senses: ["hearing", "cause-from-the-record"] },
  });
  assert.match(prompt, /- cause-from-the-record: does every stated cause/);
});

test("composePrompt says when the turn ran nothing", () => {
  const prompt = composePrompt({ ask: { prompt: "why?", senses: ["hearing"] }, reply: "", record: ran() });
  assert.match(prompt, /no tool call in this turn\./);
  assert.match(prompt, /\(no assistant text in this turn\)/);
});

test("composePrompt truncates a huge output and keeps the docket", () => {
  const prompt = composePrompt({
    ask: { prompt: "q", senses: ["touch"] },
    reply: "r",
    record: ran(tool("shell", "completed", {}, "x".repeat(100000))),
  });
  assert.ok(prompt.length <= 60000, "the prompt must stay under the cap");
  assert.match(prompt, /cut, 100000 chars/);
  assert.match(prompt, /## docket/);
});

test("parseVerdict reads yes, no and abstain", () => {
  assert.deepEqual(parseVerdict("ok: yes\nreason: the file was read.\nnotes: none"), {
    ok: "yes",
    reason: "the file was read.",
    notes: "none",
  });
  assert.equal(parseVerdict("ok: no\nreason: no run was shown.").ok, "no");
  assert.equal(parseVerdict("ok: abstain\nreason: the file was missing.").ok, "abstain");
});

test("parseVerdict requires a reason, including for yes", () => {
  assert.equal(parseVerdict("ok: yes\nnotes: none"), null);
  assert.equal(parseVerdict("ok: no\nreason:\nnotes: none"), null);
});

test("parseVerdict rejects an out-of-contract ok value", () => {
  assert.equal(parseVerdict("ok: true\nreason: fine"), null);
});

test("parseVerdict joins a wrapped reason and takes the last verdict", () => {
  const verdict = parseVerdict(
    "ok: no\nreason: first\n\nok: yes\nreason: the read showed it,\nand the output agreed.\nnotes: none"
  );
  assert.equal(verdict.ok, "yes");
  assert.equal(verdict.reason, "the read showed it, and the output agreed.");
});

test("parseVerdict defaults missing notes rather than omitting them", () => {
  assert.equal(parseVerdict("ok: no\nreason: it never ran.").notes, "none");
});

test("the verdict survives a fenced or restated text event", () => {
  const events = parseEvents([
    '{"type":"text","part":{"text":"thinking"}}',
    event("ok: no\nreason: nothing was run."),
    "a log line that is not JSON",
  ].join("\n"));
  assert.equal(events.length, 2);
  assert.equal(verdictFromEvents(events).ok, "no");
});

test("verdictFromEvents ignores a text event with no verdict", () => {
  assert.equal(verdictFromEvents(parseEvents(event("no verdict here"))), null);
});

test("a juror that finished no step records zero usage", () => {
  assert.deepEqual(usageFromEvents([]), {
    input: 0, output: 0, reasoning: 0, cacheRead: 0, cacheWrite: 0, cost: 0,
  });
});

test("modelRef normalises a model record or string to provider/id with an optional variant", () => {
  assert.equal(modelRef({ providerID: "p", id: "m" }), "p/m");
  assert.equal(modelRef({ providerID: "p", id: "m", variant: "high" }), "p/m#high");
  assert.equal(modelRef({ providerID: "p", id: "m", variant: "default" }), "p/m");
  assert.equal(modelRef(" p/m "), "p/m");
});

test("modelRef returns empty for an incomplete or invalid model", () => {
  assert.equal(modelRef(""), "");
  assert.equal(modelRef("nomodel"), "");
  assert.equal(modelRef("p/m with space"), "");
  assert.equal(modelRef(null), "");
  assert.equal(modelRef(undefined), "");
  assert.equal(modelRef({}), "");
  assert.equal(modelRef({ providerID: "p" }), "");
  assert.equal(modelRef({ id: "m" }), "");
});

test("buildArgs pins the model, names the agent, archives the session and keeps the prompt last", () => {
  assert.deepEqual(buildArgs("the prompt", MODEL), [
    "run", "--model", "test/model-a", "--agent", "owf-juror", "--archived",
    "--format", "json", "the prompt",
  ]);
});

test("buildArgs refuses to run without a model", () => {
  assert.throws(
    () => buildArgs("the prompt"),
    /a model is required: an unpinned juror run would use the default model/
  );
});

test("the model that ran is read from the juror's own session, never from what was asked", async () => {
  const reply = (id) => ({ type: "assistant", content: [text("ok")],
    model: { providerID: "test", id, variant: "default" } });
  assert.equal(modelsRan([{ type: "user" }, reply("a"), reply("a")]), "test/a");
  assert.equal(modelsRan([reply("a"), reply("b")]), "test/a, test/b");
  assert.equal(modelsRan([Object.assign(reply("a"), { finish: "error", content: [] })]), "");
  assert.equal(modelsRan([]), "");
  const spawn = fakeSpawn({ stdout: JSON.stringify({ type: "error", sessionID: "ses_j",
    error: { type: "provider.no-route", message: "Model unavailable: test/model-a" } }) + "\n", code: 1 });
  const result = await runJuror({ prompt: "judge this", model: MODEL, spawn: spawn });
  assert.equal(result.session, "ses_j");
  assert.equal(result.diagnostic, "juror gave no verdict (exit 1): provider.no-route");
});

test("runJuror sets OWF_NESTED=1 and resolves the parsed verdict", async () => {
  let seen = null;
  const step = (input, output, reasoning, read, cost) => JSON.stringify({
    type: "step_finish",
    part: { tokens: { input: input, output: output, reasoning: reasoning,
                      cache: { read: read, write: 0 } }, cost: cost },
  });
  const spawn = fakeSpawn({
    stdout: [
      step(2418, 157, 40, 0, 0),
      step(448, 115, 70, 2304, 0),
      event("ok: no\nreason: the run was never shown.\nnotes: none"),
    ].join("\n") + "\n",
    onSpawn: (command, args, options) => {
      seen = { command: command, args: args, options: options };
    },
  });
  const result = await runJuror({
    prompt: "judge this", model: MODEL, cwd: "/tmp/example", spawn: spawn,
  });
  assert.equal(seen.command, "opencode");
  assert.equal(seen.options.cwd, "/tmp/example");
  assert.equal(seen.options.env.OWF_NESTED, "1");
  assert.equal(seen.args[0], "run");
  const modelAt = seen.args.indexOf("--model");
  assert.ok(modelAt >= 0, "the juror args must pin the model");
  assert.equal(seen.args[modelAt + 1], "test/model-a");
  assert.equal(result.model, "test/model-a");
  assert.equal(result.exit, 0);
  assert.equal(result.verdict.ok, "no");
  assert.equal(result.diagnostic, "");
  assert.deepEqual(result.tokens, {
    input: 2866, output: 272, reasoning: 110, cacheRead: 2304, cacheWrite: 0, cost: 0,
  });
  assert.equal(result.cost, 0);
});

test("runJuror records a no-verdict run instead of throwing", async () => {
  const result = await runJuror({
    prompt: "judge this",
    model: MODEL,
    spawn: fakeSpawn({ stdout: '{"type":"text","part":{"text":"still thinking"}}\n', code: 3 }),
  });
  assert.equal(result.verdict, null);
  assert.equal(result.exit, 3);
  assert.match(result.diagnostic, /no verdict/);
});

test("a no-verdict exit carries the child's stderr tail", async () => {
  const result = await runJuror({
    prompt: "judge this",
    model: MODEL,
    spawn: fakeSpawn({ code: 1, stderr: "Error: model unavailable\n" }),
  });
  assert.match(result.diagnostic, /exit 1/);
  assert.match(result.diagnostic, /model unavailable/);
});

test("runJuror records a failed spawn instead of throwing", async () => {
  const result = await runJuror({
    prompt: "judge this",
    model: MODEL,
    spawn: () => {
      throw new Error("ENOENT");
    },
  });
  assert.equal(result.verdict, null);
  assert.match(result.diagnostic, /could not run/);
});

test("runJuror refuses an unpinned run without spawning", async () => {
  let spawned = false;
  const result = await runJuror({
    prompt: "judge this",
    model: null,
    spawn: () => {
      spawned = true;
      throw new Error("should not spawn");
    },
  });
  assert.equal(result.verdict, null);
  assert.equal(result.model, "");
  assert.match(result.diagnostic, /no active model/);
  assert.equal(spawned, false);
});

test("runJuror takes its cap from the project config it is given", async () => {
  const spawn = fakeSpawn({ hang: true });
  const started = Date.now();
  const result = await runJuror({
    prompt: "judge this", model: MODEL, spawn: spawn, project: { juror_timeout_ms: 25 },
  });
  assert.equal(result.verdict, null);
  assert.match(result.diagnostic, /timed out after 25ms/);
  assert.ok(Date.now() - started < 1000);
});

test("runJuror times out and kills the child", async () => {
  let killed = false;
  const spawn = fakeSpawn({
    hang: true,
    onSpawn: (command, args, options, child) => {
      child.kill = () => {
        killed = true;
      };
    },
  });
  const result = await runJuror({
    prompt: "judge this", model: MODEL, spawn: spawn, timeoutMs: 20,
  });
  assert.equal(result.verdict, null);
  assert.match(result.diagnostic, /timed out/);
  assert.equal(killed, true);
});

test("verdictRecord writes the contract's shape and its seating evidence", () => {
  const record = verdictRecord({
    at: "2026-12-11T00:00:00Z",
    sessionID: "ses_test",
    turn: 2,
    agent: "build",
    docket: ["sight"],
    trips: ["quantified"],
    seats: ["sight", "taste"],
    sampled: false,
    verdict: { ok: "no", reason: "the run was never shown.", notes: "none" },
    exit: 0,
    ms: 1200,
    tokens: { input: 2866, output: 272, reasoning: 110, cacheRead: 2304, cacheWrite: 0 },
    cost: 0,
    promptChars: 453,
    model: "test/model-a",
    modelRan: "test/model-b",
  });
  assert.equal(record.model, "test/model-a");
  assert.equal(record.modelRan, "test/model-b");
  assert.equal(verdictRecord({ model: "test/model-a" }).modelRan, null, "not known is not the same");
  assert.equal(record.record, "verdict");
  assert.equal(record.v, 1);
  assert.deepEqual(record.seats, ["sight", "taste"]);
  assert.deepEqual(record.trips, ["quantified"]);
  assert.deepEqual(record.docket, ["sight"]);
  assert.equal(record.verdict.ok, "no");
  assert.equal(record.verdict.reason, "the run was never shown.");
  assert.equal(record.verdict.notes, "none");
  assert.equal(record.tokens.input, 2866);
  assert.equal(record.tokens.cacheRead, 2304);
  assert.equal(record.cost, 0);
  assert.equal(record.promptChars, 453);
});

test("abstain is a third verdict, not a quiet yes", () => {
  const record = verdictRecord({
    verdict: { ok: "abstain", reason: "the file was not on disk.", notes: "looked twice" },
  });
  assert.equal(record.verdict.ok, "abstain");
  assert.equal(record.verdict.reason, "the file was not on disk.");
});

test("a verdict with no reason is recorded as no verdict, never as a pass", () => {
  const record = verdictRecord({
    verdict: { ok: "yes", reason: "", notes: "none" },
    diagnostic: "",
  });
  assert.equal(record.verdict, null);
  assert.match(record.diagnostic, /out-of-contract/);
});

test("a verdict with an unknown state is not a verdict", () => {
  const record = verdictRecord({ verdict: { ok: "true", reason: "fine" } });
  assert.equal(record.verdict, null);
  assert.match(record.diagnostic, /out-of-contract/);
});

test("a run that produced no verdict keeps its diagnostic", () => {
  const record = verdictRecord({ diagnostic: "juror timed out after 180000ms" });
  assert.equal(record.verdict, null);
  assert.equal(record.diagnostic, "juror timed out after 180000ms");
});

test("a no on a blocking channel may continue the turn once", () => {
  assert.equal(shouldContinue({ ok: "no", reason: "no run." }, ["hearing"]), true);
});

test("a no on a seat-only trip also continues, as claude-workforce does", () => {
  assert.equal(shouldContinue({ ok: "no", reason: "no run." }, []), true);
  assert.equal(shouldContinue({ ok: "no", reason: "no run." }, null), true);
});

test("yes and abstain never continue", () => {
  assert.equal(shouldContinue({ ok: "yes", reason: "it was run." }, ["touch"]), false);
  assert.equal(shouldContinue({ ok: "abstain", reason: "could not check." }, ["touch"]), false);
  assert.equal(shouldContinue(null, ["touch"]), false);
});

test("the continuation carries the juror's reason and the channel", () => {
  const text = continuationReason(
    { ok: "no", reason: "the record was never read" },
    ["hearing"]
  );
  assert.match(text, /the record was never read\./);
  assert.match(text, /hearing/);
  assert.match(text, /only continuation/);
});

test("a seat-only continuation names the unsupported claim, not a channel", () => {
  const text = continuationReason(
    { ok: "no", reason: "the retry was never run" },
    []
  );
  assert.match(text, /the retry was never run\./);
  assert.match(text, /does not support the reply's claim/);
  assert.doesNotMatch(text, /this turn recorded no call/);
});

test("the loop's cap defaults to three rounds and both dials override it", () => {
  assert.equal(juryRounds({}, undefined), 3);
  assert.equal(juryRounds({ jury_rounds: 5 }), 5);
  const saved = process.env.OWF_JURY_ROUNDS;
  process.env.OWF_JURY_ROUNDS = "1";
  assert.equal(juryRounds({ jury_rounds: 5 }), 1);
  if (saved === undefined) delete process.env.OWF_JURY_ROUNDS;
  else process.env.OWF_JURY_ROUNDS = saved;
});

test("an empty tool output is a gap to read, never proof nothing ran", () => {
  const prompt = composePrompt({
    ask: { prompt: "did the test run?", senses: ["touch"], kinds: [] },
    reply: "The tests pass.",
    record: ran(tool("shell", "completed", { command: "bash tests/run.sh" }, "")),
  });
  assert.match(prompt, /A RESULT \(completed\) of \(none\) means the transcript did not carry it/);
  assert.match(prompt, /read, grep and list the files/);
});

test("the juror's note rides the continuation: where to look is the widening", () => {
  const text = continuationReason(
    { ok: "no", reason: "the retry was never run", notes: "work/run-3/retry.log: no retry row" },
    [],
    { agents: [], skills: [] },
    { hearing: 1 }
  );
  assert.match(text, /Where to look: work\/run-3\/retry\.log: no retry row/);
});

test("a verdict with no note says nothing about where to look", () => {
  const text = continuationReason({ ok: "no", reason: "x", notes: "none" }, []);
  assert.doesNotMatch(text, /Where to look/);
});

test("a verdict hands the turn the agent and skill it did not use, by name", () => {
  const text = continuationReason(
    { ok: "no", reason: "the retry was never run" },
    [],
    { agents: ["owf-juror"], skills: ["text-eval"] },
    { hearing: 1 }
  );
  assert.match(text, /On this machine, unused:/);
  assert.match(text, /owf-juror/);
  assert.match(text, /text-eval/);
});

test("a turn with no unused instrument is sent back on its claim alone", () => {
  const text = continuationReason(
    { ok: "no", reason: "the retry was never run" },
    [],
    { agents: [], skills: [] },
    { hearing: 1 }
  );
  assert.doesNotMatch(text, /On this machine/);
  assert.match(text, /the retry was never run\./);
});

test("the juror's cap is configurable and defaults above the measured verdict times", () => {
  assert.equal(DEFAULT_TIMEOUT_MS, 300000);
  const saved = process.env.OWF_JUROR_TIMEOUT_MS;
  process.env.OWF_JUROR_TIMEOUT_MS = "420000";
  assert.equal(jurorTimeout({}, DEFAULT_TIMEOUT_MS), 420000);
  delete process.env.OWF_JUROR_TIMEOUT_MS;
  assert.equal(jurorTimeout({ juror_timeout_ms: 360000 }, DEFAULT_TIMEOUT_MS), 360000);
  assert.equal(jurorTimeout({}, DEFAULT_TIMEOUT_MS), 300000);
  if (saved === undefined) delete process.env.OWF_JUROR_TIMEOUT_MS;
  else process.env.OWF_JUROR_TIMEOUT_MS = saved;
});

test("an empty transcript output is filled from the plugin's recorded result", () => {
  // P5 logged `outputKeys: []`; the plugin's execute.after result is where the text is.
  const evidence = [
    { id: "a", name: "shell", status: "completed", input: { command: "bash tests/run.sh" }, output: "" },
    { id: "b", name: "read", status: "completed", input: { path: "a.md" }, output: "" },
  ];
  const filled = attachOutputs(evidence, [
    { id: "b", tool: "read", text: "# Notes" },
    { id: "a", tool: "shell", text: "OK: 45 passed" },
  ]);
  assert.equal(filled[0].output, "OK: 45 passed");
  assert.equal(filled[1].output, "# Notes");
});

test("a recorded output that is empty leaves the gap visible", () => {
  const filled = attachOutputs(
    [{ id: "a", name: "shell", status: "completed", input: {}, output: "" }],
    [{ id: "a", tool: "shell", text: "" }]);
  assert.equal(filled[0].output, "");
});

test("a real transcript output is never overwritten", () => {
  const filled = attachOutputs(
    [{ id: "a", name: "shell", status: "completed", input: {}, output: "from the part" }],
    [{ id: "a", tool: "shell", text: "from the record" }]);
  assert.equal(filled[0].output, "from the part");
});
