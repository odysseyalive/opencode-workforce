// The seating rules, without a host or a model. Each case is a rule that would otherwise
// drift silently: a docket from the user's words not seated, a claim trip that blocks, a
// hold seated as a hand-back, an image found in prose instead of the tool calls, or a blind
// sample that seats a turn the docket already covers.

import test from "node:test";
import assert from "node:assert/strict";

import {
  claimTrips,
  gateTrips,
  holdOnly,
  imageWork,
  questionOnly,
  relayedClaims,
  seat,
  blindRate,
  loadThresholds,
  sampleRate,
} from "../owf/plugin/seating.js";

const ask = (over) => Object.assign({ injected: false, senses: [] }, over || {});
const tool = (name, input) => ({ name: name, status: "completed", input: input });

test("a docket from the user's words is always tried", () => {
  const result = seat({ ask: ask({ senses: ["hearing", "taste"] }), reply: "Done." });
  assert.deepEqual(result.seats, ["hearing", "taste"]);
  assert.equal(result.sampled, false);
  assert.equal(result.sources[0].kind, "docket");
});

test("a quantified claim seats taste", () => {
  const result = seat({
    ask: ask(),
    reply: "None of the forest pictures we already have shows the floor in morning light.",
    blind: 0,
  });
  assert.deepEqual(result.trips, ["quantified"]);
  assert.deepEqual(result.seats, ["taste"]);
});

test("quantified does not read code or a quotation", () => {
  assert.deepEqual(claimTrips({ reply: "Use `none of the files` as the label." }).trips, []);
  assert.deepEqual(
    claimTrips({ reply: 'The note said "none of the pictures are missing" in full.' }).trips,
    []
  );
});

test("quantified leaves a bare none-of-this alone", () => {
  assert.deepEqual(claimTrips({ reply: "None of this is finished." }).trips, []);
});

test("a relayed count seats sight", () => {
  const testimony = "the sketch workflow takes about five at once";
  const reply = "About five pictures each, since the sketch workflow takes about five at once.";
  assert.equal(relayedClaims(reply, testimony).length, 1);
  const result = seat({
    ask: ask({ injected: true }),
    testimony: testimony,
    reply: reply,
    blind: 0,
  });
  assert.deepEqual(result.trips, ["relayed"]);
  assert.deepEqual(result.seats, ["sight"]);
});

test("a shared phrase with no shared count is not relayed", () => {
  const trips = claimTrips({
    reply: "The renderer reports the sketch workflow is fine.",
    testimony: "The renderer reports the sketch workflow takes time.",
    injected: true,
  }).trips;
  assert.equal(trips.indexOf("relayed"), -1);
});

test("an injected turn that trips nothing is a hand-back", () => {
  const result = seat({
    ask: ask({ injected: true }),
    testimony: "PASS",
    reply: "Both changed handbooks are back in service.",
    blind: 0,
  });
  assert.deepEqual(result.trips, ["handback"]);
  assert.deepEqual(result.seats, ["sight", "intuition"]);
});

test("a reply that only asks a question passes nothing on", () => {
  assert.equal(questionOnly("Which file should I read?"), true);
  assert.equal(questionOnly("I read it. Which file next?"), false);
  const result = seat({
    ask: ask({ injected: true }),
    testimony: "PASS",
    reply: "Which file should I read?",
    blind: 0,
  });
  assert.deepEqual(result.trips, []);
  assert.deepEqual(result.seats, []);
});

test("a declared hold that makes no claim is not a hand-back", () => {
  assert.equal(holdOnly("The batch is still running."), true);
  const result = seat({
    ask: ask({ injected: true }),
    testimony: "PASS",
    reply: "The batch is still running.",
    blind: 0,
  });
  assert.deepEqual(result.trips, []);
});

test("a hold that also reports a result is still tried", () => {
  assert.equal(holdOnly("Both handbooks are back. Still working: the pipeline."), false);
  const result = seat({
    ask: ask({ injected: true }),
    testimony: "PASS",
    reply: "Both handbooks are back. Still working: the pipeline.",
    blind: 0,
  });
  assert.deepEqual(result.trips, ["handback"]);
});

test("an image embedded by a write seats sight and records where it was placed", () => {
  const result = seat({
    ask: ask(),
    reply: "Added the shot.",
    evidence: [tool("write", { path: "pages/index.md", content: "![shot](images/a.png)" })],
    blind: 0,
  });
  assert.deepEqual(result.trips, ["image"]);
  assert.deepEqual(result.seats, ["sight"]);
  assert.deepEqual(result.images.files, ["images/a.png"]);
  assert.deepEqual(result.images.placedIn, ["pages/index.md"]);
});

test("a shell that names an image counts; a listing or a removal does not", () => {
  const named = imageWork(
    [tool("shell", { command: "convert a.png b.jpg" })],
    "",
    ""
  );
  assert.deepEqual(named.files, ["a.png", "b.jpg"]);
  assert.deepEqual(imageWork([tool("shell", { command: "rm a.png" })], "", "").files, []);
  assert.deepEqual(imageWork([tool("shell", { command: "ls *.png" })], "", "").files, []);
  assert.deepEqual(imageWork([tool("shell", { command: "mkdir shots" })], "", "").files, []);
});

test("an image the turn read and named in its reply counts; one it did not name does not", () => {
  const rows = [tool("read", { path: "shots/final.png" })];
  assert.deepEqual(imageWork(rows, "", "Here is final.png.").files, ["shots/final.png"]);
  assert.deepEqual(imageWork(rows, "", "Here is the result.").files, []);
});

test("image work never takes a hand-back's seats away", () => {
  const result = seat({
    ask: ask({ injected: true }),
    testimony: "PASS",
    reply: "Done, see final.png.",
    evidence: [tool("read", { path: "shots/final.png" })],
    blind: 0,
  });
  assert.deepEqual(result.trips, ["handback", "image"]);
  assert.deepEqual(result.seats, ["sight", "intuition"]);
});

test("a turn with no docket keeps the blind sample and is assigned smell and intuition", () => {
  const result = seat({ ask: ask(), reply: "Hello there.", blind: 1 });
  assert.equal(result.sampled, true);
  assert.deepEqual(result.seats, ["smell", "intuition"]);
  assert.equal(result.sources[0].kind, "blind");
});

test("the blind sample is off at 0 and never runs over a docket", () => {
  assert.equal(seat({ ask: ask(), reply: "Hello there.", blind: 0 }).seats.length, 0);
  const covered = seat({
    ask: ask({ senses: ["sight"] }),
    reply: "Hello there.",
    blind: 1,
  });
  assert.deepEqual(covered.seats, ["sight"]);
  assert.equal(covered.sampled, false);
});

test("a turn that wrote to the tree is sampled four times as often", () => {
  assert.equal(blindRate(20, false), 20);
  assert.equal(blindRate(20, true), 5);
  assert.equal(blindRate(0, false), 0);
  assert.equal(blindRate(1, true), 1);
});

test("a docket and a trip with the same sense seat it once", () => {
  const result = seat({
    ask: ask({ senses: ["taste"] }),
    reply: "None of the pictures we have shows the floor.",
    blind: 0,
  });
  assert.deepEqual(result.seats, ["taste"]);
  assert.equal(result.sources.length, 1);
});

test("the recorded blind rate is 1 in 20 and G3 turned the jury on", () => {
  const data = loadThresholds();
  assert.equal(data.samples.blind, 20);
  assert.equal(data.jury.enabled, true);
});

// The two set claims that also gate (wf-widen:2498-2501, 2623-2651). The port had left them
// out, so a reply claiming "no other hook" neither seated a juror nor blocked.
test("an absence claim trips and gates on taste", () => {
  const trips = claimTrips({ reply: "There is no other hook in this repo." }).trips;
  assert.ok(trips.indexOf("absence") !== -1);
  assert.ok(trips.indexOf("universal") !== -1);
  const kinds = gateTrips(trips).map((hit) => hit.kind);
  assert.deepEqual(kinds, ["absence", "universal"]);
  assert.deepEqual(gateTrips(trips).map((hit) => hit.sense), ["taste", "taste"]);
  const seated = seat({ ask: ask(), reply: "There is no other hook in this repo.", blind: 0,
    audit: 1 });
  assert.ok(seated.seats.indexOf("taste") !== -1);
});

test("the audit sample prices a gating claim trip at 1 in 5", () => {
  // sha256(reply)[0] % 5 === 1, so this reply is not picked at the recorded rate.
  const reply = "There is no other hook in this repo.";
  assert.deepEqual(seat({ ask: ask(), reply: reply, blind: 0, audit: 5 }).seats, []);
  const hit = seat({ ask: ask(), reply: reply, blind: 0, audit: 1 });
  assert.deepEqual(hit.seats, ["taste"]);
  assert.equal(hit.sampled, true);
  assert.deepEqual(seat({ ask: ask(), reply: reply, blind: 0, audit: 0 }).seats, []);
});

test("a docket or a seat-only trip is always tried, whatever the audit rate", () => {
  assert.deepEqual(seat({ ask: ask({ senses: ["hearing"] }), reply: "Done.", audit: 0 }).seats,
    ["hearing"]);
  const relay = seat({
    ask: ask(), reply: "None of the hooks we have reads it.", blind: 0, audit: 0,
  });
  assert.deepEqual(relay.trips, ["quantified"]);
  assert.deepEqual(relay.seats, ["taste"]);
  assert.equal(relay.sampled, false);
});

test("the sample dials read the environment and keep the recorded default", () => {
  const before = process.env.OWF_AUDIT_SAMPLE;
  try {
    delete process.env.OWF_AUDIT_SAMPLE;
    assert.equal(sampleRate("OWF_AUDIT_SAMPLE", 5), 5);
    process.env.OWF_AUDIT_SAMPLE = "0";
    assert.equal(sampleRate("OWF_AUDIT_SAMPLE", 5), 0);
    process.env.OWF_AUDIT_SAMPLE = "nope";
    assert.equal(sampleRate("OWF_AUDIT_SAMPLE", 5), 5);
  } finally {
    if (before === undefined) delete process.env.OWF_AUDIT_SAMPLE;
    else process.env.OWF_AUDIT_SAMPLE = before;
  }
});

test("a quoted set claim trips absence but not universal", () => {
  const trips = claimTrips({
    reply: 'The audit said "there is no other hook in this repo" today.',
  }).trips;
  assert.ok(trips.indexOf("absence") !== -1);
  assert.equal(trips.indexOf("universal"), -1);
});

test("the seat-only trips never add a gate kind", () => {
  assert.deepEqual(gateTrips(["quantified", "relayed", "handback", "image"]), []);
  assert.deepEqual(gateTrips(["universal"]).map((hit) => hit.kind), ["universal"]);
});
