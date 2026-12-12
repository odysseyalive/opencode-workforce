// turn-budget -- tell a capped employee it is near its turn limit, once, in time to write.
//
// Ported from `workforce/bin/wf-turn-budget` (1,373 lines). The line ranges in each block
// name the source it carries.
//
// THE DEFECT (source 4-24). Session `52aabcb1` dispatched 18 orders and the two that hit
// `maxTurns` had both finished and verified their main work, and both returned no report at
// all. A cut-off is not a failure the orchestrator can read: the run stops, the manager
// sees nothing, and the finished work is unrecoverable because nobody wrote down what it
// was. The source's licence for a hook rather than a handbook sentence is measured: an
// agent cannot count its own turns, so a clause asking it to watch the number is advisory
// in the shape this project has measured as not firing.
//
// TURNS, NOT CALLS (source 19-24). Parallel tool calls share one turn, so calls >= turns
// always. The measured run had a 42-call order and a 44-call order under a 40-turn cap,
// both finished; a per-call boundary would have stopped both on their 33rd call. A turn
// here is a distinct assistant message carrying a `tool_use`.
//
// THE TWO THRESHOLDS (source 74-97). WARN is 80% of the cap, because a fifth of the budget
// is enough turns to write an output and a brief and still hand back. FINAL is
// `maxTurns - 3`, and the 3 is measured room to obey it: at `- 2`, a cap-20 agent took the
// notice on turn 18, wrote the two files on turns 19 and 20, and was cut before the reply
// the manager receives. The extra turn is the reply.
//
// A ROUND IS ANCHORED WHERE THE PREVIOUS ONE ENDED (source 100-159). The cap-multiple
// model assumed a round ends on an exact multiple of the cap; measured session `68b82f98`
// was cut on turn 8 of a cap of 10, so round 2's final notice arrived after the second cut
// and the resumed agent wrote no brief. `turn_round` reads a stored `round_start` instead,
// with the ceiling division as the backstop for state that predates the anchor.
//
// THE ONCE-ONLY CLAIM (source 861-878). Parallel tool calls inside one turn fire the hook
// concurrently, and two processes doing read-modify-write on one JSON flag can both see it
// unset and both inject. The source creates a marker file with `O_CREAT | O_EXCL`; exactly
// one caller speaks. `claim` below keeps that rule over a tiny store interface so the host
// adapter can back it with `fs.openSync(path, "wx")` and the tests with a Set.
//
// THE HANDOFF MARK (source 886-974, and `wf-task-tag` 3240-3296). At the final threshold
// the agent is marked `handoff` on its issue, and a cut agent is resumed, never replaced.
// The mark is stamped, and a mark older than `HANDOFF_STALE_AFTER` (or carrying no stamp)
// blocks nothing: this list denies a tool call, and a session with no way to spawn is worse
// than one that spawns the wrong thing.
//
// THE RESUME RULE (source 977-1013, 1360-1363). A `SendMessage` resume fires no
// `SubagentStart`, so the first tool call in a LATER round is the only evidence that the
// cut agent is working again; it retires `handoff` to `running`. Keying the resume to the
// cut's own claim, rather than to a round number, is measured: a cap-10 agent cut at turn 8
// and resumed at 9 read as one round by the cap arithmetic and two allowances in fact.
//
// THE COPY IS THE SOURCE'S, CHARACTER FOR CHARACTER, including its em dashes. It is the
// instruction the agent acts on; a rewording here is a second instruction that drifts.
//
// HOST GAPS -- what no OpenCode 2.4.6 measurement exists for, and which therefore is NOT
// faked here. Each exported function takes the fact it needs as an argument:
//
//   1. CHILD TRANSCRIPT PATH AND ROW SHAPE. The source derives
//      `<dir of transcript_path>/<session_id>/subagents/agent-<agent_id>.jsonl` from a
//      PostToolUse payload (source 26-38, 487-498). No measurement exists for a per-child
//      transcript file on this host, or for a parent path to derive it from. `countTurns`
//      takes the transcript text; nothing here opens a path.
//   2. `SubagentStart` LINKAGE. The source links an agent to an issue at `SubagentStart`
//      and relinks on its first tool call when the meta file was late (source 1016-1044).
//      No `SubagentStart` event is measured on this host. F28 gives a child `sessionID`
//      only in the spawn call's result, after the child may already have run.
//   3. THE CAP ITSELF. The source reads `maxTurns:` from `.claude/agents/<name>.md`
//      (source 448-484). The measured OpenCode agent frontmatter fields are description,
//      mode, model, permissions and name (platform.md F1/F12); no `maxTurns` field and no
//      measurement that this host caps a subagent's turns, or that a cut is observable.
//      `readCap` parses the text; where the text comes from is unmeasured.
//   4. DELIVERING A NOTICE MID-RUN. The source returns `additionalContext` from
//      PostToolUse and measured it reaching the subagent on its next call (source 26-41).
//      F34 measured that a tool result mutated in `execute.after` does not reach the
//      stored transcript; F33 measured that an instructions entry put mid-turn lands only
//      at the next prompt. No plugin carrier is measured to reach a RUNNING subagent's
//      next request. The texts are exported; no delivery path is claimed.
//   5. OBSERVING A PREVIOUS NOTICE. The source's no-state path reads a delivered injection
//      back as a `hook_additional_context` attachment (source 270-294, 560-569). No such
//      row is measured here, so `countTurns` still counts the source's marks but nothing
//      measured writes them. The file claim is the carrier that needs no transcript.
//   6. RESUME. Source resumes with `SendMessage`, which fires no `SubagentStart`, and the
//      next tool call flips `handoff` to `running` (source 977-1013). F9 measured
//      `ctx.session.synthetic` starting a turn, with the prompt hook not running for it.
//      Whether a synthetic message to a CHILD session resumes it, whether it brings a
//      fresh allowance, and whether its later tool calls reach the plugin are unmeasured.
//   7. `stop_reason: end_turn` AND THE HAND-BACK ROW. The source reads an assistant row's
//      `stop_reason == "end_turn"` and a `SubagentHandback` call as round boundaries
//      (source 296-324). This host's transcript carries an `idle` message (F9) and has no
//      `SubagentHandback` tool; no measured row shape says which message ended a turn.
//      `END_TURN` and `HANDBACK_TOOL` are kept as the source's names for the adapter.
//   8. INSIDE-SUBAGENT IDENTITY. The source's spawn guard reads `agent_id` presence
//      (source 1066-1069). F28 measured that a child session carries `parentID`, but no
//      measurement says a tool hook exposes it or any agent id. `guardSpawn` takes the
//      payload; the adapter decides what "inside a subagent" means.
//   9. THE SPAWN-DENIAL CARRIER. F15 measured `ctx.permission.hook("evaluate")` denying a
//      READ with a message the model received. No measurement exists that the same hook
//      sees a `subagent` spawn, or that a denial there reaches the model as the reason the
//      spawn was refused. `guardSpawn` returns `{ deny, held, text }`; the adapter maps it.

// ── the two thresholds (source 74-97) ─────────────────────────────────────────
// EXPRESSED AS A FRACTION OF THE CAP, NOT AS A NUMBER OF TURNS, because the cap differs
// per employee. `(n * 4 + 4) / 5` floored is ceil(0.8n) without importing math:
// 40 -> 32, 80 -> 64, 10 -> 8.
export function warnAt(maxTurns) {
  return Math.floor((maxTurns * 4 + 4) / 5);
}

export function finalAt(maxTurns) {
  return maxTurns - 3;
}

// ── which allowance a cumulative count lands in (source 100-159) ─────────────
// `counted` validates WHERE IT IS READ. The counter sits in scratch another account on
// the host can reach, so a string, a float or a negative reads as 0 rather than raising
// inside a hook.
export function counted(state, key) {
  const value = state && typeof state === "object" ? state[key] : undefined;
  return typeof value === "number" && Number.isInteger(value) && value >= 0 ? value : 0;
}

// One-based on both numbers. Allowance 1 is the first one; the turn inside it is never 0
// after the first call of a round and never past the cap. `start` is the count the
// allowance began at, which is the anchor the later thresholds are scheduled from.
export function turnRound(state, cap) {
  let turns = counted(state, "turns");
  let start = counted(state, "round_start");
  let rounds = counted(state, "round");
  if (!Number.isInteger(cap) || cap < 1) {
    return { inRound: turns, allowance: 1, start: 0 };
  }
  if (start > turns) start = 0; // state that cannot be true is discarded
  let spent = turns - start;
  if (spent > cap) {
    // THE CAP-MULTIPLE BACKSTOP, for a counter written before the anchor existed: when
    // the count has outrun a whole allowance, the ceiling division answers instead.
    const extra = Math.ceil(spent / cap) - 1;
    rounds += extra;
    spent -= extra * cap;
    start = turns - spent;
  }
  return { inRound: spent, allowance: rounds + 1, start };
}

// The claim name for one round of `marker` (source 162-171). ROUND 0 KEEPS THE BARE NAME,
// so a marker file written before rounds were counted is still read by the release that
// counts them. One definition because the claim, the walk back over the claims, and the
// "already gone out" test all build this name; a fourth spelling is how a resumed agent
// claims a marker nobody looks for.
export function keyed(marker, round) {
  return round <= 0 ? marker : marker + "-" + round;
}

// True when THIS round's warning, final notice or hand-back has already gone out (source
// 174-196). `claims` is the store described at `claim`; a falsy store means no directory
// and no marker to ask, and the cap-multiple backstop answers instead.
export function finalPending(claims, state, cap) {
  if (!claims || typeof claims.has !== "function") return false;
  const round = turnRound(state, cap).allowance - 1;
  return ["fired-final", "fired-warn", HANDBACK_MARK].some((marker) =>
    claims.has(keyed(marker, round)));
}

// ── the continuation brief's shape (source 199-294) ──────────────────────────
// The seven headings are a contract with `org.md` rung 12b, which reads the brief and
// RESUMES THE SAME AGENT from it. The instruction lives here and nowhere else; a second
// copy in a handbook template or settings file is the copy that drifts.
export const BRIEF_SECTIONS = [
  "1. The work order, verbatim — the `REQUEST (verbatim):` block unchanged, never summarised",
  "2. Exit criteria, each MET or UNMET, with its evidence",
  "3. What is done, and the file or command that shows it",
  "4. What is left, as the next concrete action; for a job still running, its log path and the line that means it finished",
  "5. What must not be redone, named file by file",
  "6. The commands to re-run, and what each returned last",
  "7. What went wrong or blocked, and what to try instead",
].join("\n");

export const WARN_TEXT = [
  "TURN BUDGET — you are at turn {turns} of {cap}, which is 80% of your limit.",
  "",
  "The limit is enforced by the harness: when it arrives your run ENDS mid-sentence, your",
  "manager receives no report, and every verified thing you have not written down is lost.",
  "This is the only notice you get, and you cannot count your own turns.",
  "",
  "IF YOUR WORK IS ALREADY COMPLETE: finish normally, as your handbook says. Ignore the rest.",
  "",
  "IF A JOB YOU STARTED IS STILL RUNNING (a render, a build, anything in the background):",
  "do not wait for it and do not poll it. Hand back now, with its log path and the line that",
  "means it finished in section 4 of the brief. Your manager watches for that line and",
  "resumes you when it appears; nothing else will wake you.",
  "",
  "OTHERWISE, START NO NEW WORK and do these three things now, in this order:",
  "",
  "1. Write your `OUTPUT.md` at the path your handbook names, with every exit criterion",
  "   marked MET or UNMET and the evidence for each. State UNMET rather than omitting it.",
  "2. Write a continuation brief named `HANDOFF.md` in THE SAME DIRECTORY as that",
  "   `OUTPUT.md` — not at the root of the project — with these seven sections, all filled:",
  "{sections}",
  "3. Return `HANDOFF <path to your OUTPUT.md>` as your verdict, and in that same reply say",
  "   in plain words: RESUME ME with SendMessage — do not start this over with a new agent.",
  "",
  "`HANDOFF` ASKS YOUR MANAGER TO RESUME YOU. It hands your work to nobody, and your brief",
  "is not an order for a replacement. Your manager answers it with `SendMessage` to YOU, and",
  "you continue from that brief with a fresh turn allowance and the context you have already",
  "paid for still in place (`org.md` rung 12b). A turn cap is a checkpoint, not an ending. A",
  "fresh employee of your role is spawned only if you report your context exhausted, and the",
  "work starts over when that happens — which is why your reply has to name the resume. What",
  "you cannot do is give yourself more turns, so a brief you do not write is work that",
  "simply stops.",
].join("\n");

export const FINAL_TEXT = [
  "TURN BUDGET — turn {turns} of {cap}. RETURN NOW, with whatever exists.",
  "",
  "Three turns left. Write nothing new and verify nothing more.",
  "",
  "BOTH FILES IN ONE TURN. Send two `Write` calls in a SINGLE message, in parallel — one",
  "file per turn is how this run ends a sentence short of handing anything back:",
  "",
  "* `OUTPUT.md`, at the path your handbook names, each exit criterion MET or UNMET.",
  "* `HANDOFF.md`, in THE SAME DIRECTORY as that `OUTPUT.md` — not at the root of the",
  "  project — with these seven sections, all filled:",
  "{sections}",
  "",
  "THEN REPLY `HANDOFF <path to your OUTPUT.md>`, then one line: RESUME ME with SendMessage,",
  "do not start this over with a new agent. Nothing else. That reply is the only part your",
  "manager receives — files you wrote and never named are files nobody reads, and a manager",
  "told only that you stopped spawns somebody else to redo the work you already did. A",
  "partial account replied beats a complete one the limit cuts off.",
].join("\n");

// WHAT A DELIVERED INJECTION LOOKS LIKE IN THE TRANSCRIPT, derived from the texts rather
// than restated beside them: a second copy of the opening line is a literal that drifts
// the first time the wording is improved, and the symptom is the paragraph repeating on
// every call.
export const WARN_MARK = WARN_TEXT.split("{turns}")[0];
export const FINAL_MARK = FINAL_TEXT.split("{turns}")[0];

// ASCII ONLY, AND THAT IS NOT TIDINESS (source 284-292). The common prefix ends in an em
// dash, and a transcript writer that escapes non-ASCII spells it `\u2014`, so a needle
// carrying the character itself would match nothing on that host. Everything up to it
// matches either spelling. The final notice's own head is the fallback, because that is
// the injection this exclusion exists for.
function commonPrefix(a, b) {
  let index = 0;
  while (index < a.length && index < b.length && a[index] === b[index]) index += 1;
  return a.slice(0, index);
}

const budgetPrefix = commonPrefix(WARN_MARK, FINAL_MARK) || FINAL_MARK;
export const BUDGET_MARK = budgetPrefix.replace(/[^\x00-\x7F]/g, "").replace(/\s+$/, "");

// The source's `.format` calls (source 1335, 1337). `{sections}` is the brief shape in both
// texts.
export function warnText(turns, cap) {
  return WARN_TEXT.replaceAll("{turns}", String(turns))
    .replaceAll("{cap}", String(cap)).replaceAll("{sections}", BRIEF_SECTIONS);
}

export function finalText(turns, cap) {
  return FINAL_TEXT.replaceAll("{turns}", String(turns))
    .replaceAll("{cap}", String(cap)).replaceAll("{sections}", BRIEF_SECTIONS);
}

// ── the call that ends a run (source 296-324) ─────────────────────────────────
// A HAND-BACK IS THE LAST CALL OF A RUN, SO A NOTICE ON IT IS READ BY THE NEXT ONE.
// Measured session `be539307`, cap 40: run 1 handed back on its 38th call, this hook's
// PostToolUse for that call crossed the final threshold, and the parent then resumed the
// agent with a new order. The newest budget text in its context was "RETURN NOW", from a
// run that was over. It obeyed and handed back without starting the work. So this call
// gets no notice and no mark, and its row is a round boundary like a delivered notice.
export const HANDBACK_TOOL = "SubagentHandback";
export const HANDBACK_MARK = "handed-back";

// A RUN ALSO ENDS WHEN THE AGENT ENDS ITS TURN WITHOUT A CALL: `stop_reason` is
// `end_turn`. Measured with a cap-3 probe: a `WAITING` agent woken by a background task or
// a parent's message made three more calls and ran five turns against a cap of three. A
// prompt row after an `end_turn` is a new allowance, exactly as after a hand-back.
export const END_TURN = "end_turn";

// ── a job started in the last fifth of the budget (source 327-407) ───────────
// Measured run `org-20261022T115924Z-necklacescale`: an IC took the 80% notice on turn 32,
// launched two renders with `nohup ... &` on its NEXT call, and handed back. Both renders
// finished and nothing woke it. The notice had gone out before the job existed. This one
// is said on the call that starts the job, once per round, only at or past 80%.
//
// Its first words are not the budget prefix on purpose: `countTurns` reads a row carrying
// `BUDGET_MARK` as a round ending, and this notice must not move that.
export const JOB_TEXT = [
  "BACKGROUND JOB, near your turn limit. This call started a job in the background.",
  "Do not wait for it and do not poll it: polling spends the turns you have left. Hand back",
  "now, with the job's log path and the line that means it finished in section 4 of your",
  "HANDOFF.md. Your manager watches for that line and resumes you when it appears; nothing",
  "else will wake you.",
].join("\n");

export const JOB_MARK = JOB_TEXT.split(",")[0];

// A HEREDOC BODY OR A QUOTED STRING IS TEXT, NOT A COMMAND, and the IC in the measured run
// wrote its OUTPUT.md through a heredoc. Both are removed before the `&` test. ONE LINEAR
// PASS, NOT A SUBSTITUTION REGEX: a quoted-string pattern with an alternation inside a
// repeat took a measured 73 s on 100 KB of `\"` with no closing quote, in a hook the
// harness waits on. Every character is visited once, and an unclosed quote or heredoc runs
// to the end.
const HEREDOC_HEAD_RX = /<<-?[ \t]*(['"]?)([A-Za-z_]\w*)\1/y;
// A lone `&` ending a command: not `&&`, `|&`, `>&`, `&>` or `\&`, followed by a space, a
// `)` or the end of a line. `nohup`, `setsid` and `disown` count where a command starts.
const BACKGROUND_RX = /(?<![&|>\\])&(?=[ \t)]|$)|(?:^|[;&|(])[ \t]*(?:nohup|setsid|disown)\b/m;

function heredocHeadAt(command, index) {
  HEREDOC_HEAD_RX.lastIndex = index;
  return HEREDOC_HEAD_RX.exec(command);
}

// `command` with its quoted strings and heredoc bodies removed.
export function codeOnly(command) {
  const out = [];
  let index = 0;
  const length = command.length;
  while (index < length) {
    const character = command[index];
    // `<<<` is a here-string, not a heredoc, so a `<` right after a `<` opens nothing.
    const head = character === "<" && command[index - 1] !== "<"
      ? heredocHeadAt(command, index) : null;
    if (character === "'") {
      const close = command.indexOf("'", index + 1);
      index = close < 0 ? length : close + 1;
      out.push("''");
    } else if (character === "\"") {
      let close = index + 1;
      while (close < length && command[close] !== "\"") {
        close += command[close] === "\\" ? 2 : 1;
      }
      index = close + 1;
      out.push("''");
    } else if (head) {
      let newline = command.indexOf("\n", head.index + head[0].length);
      index = newline < 0 ? length : newline + 1;
      while (index < length) { // skip the body, through its closing line
        let endOfLine = command.indexOf("\n", index);
        endOfLine = endOfLine < 0 ? length : endOfLine;
        const line = command.slice(index, endOfLine);
        index = endOfLine + 1;
        if (line.trim() === head[2]) break;
      }
      out.push("\n");
    } else {
      out.push(character);
      index += 1;
    }
  }
  return out.join("");
}

// True when this `Bash` call started a job in the background. The source's payload keys
// are kept (`tool_name`, `tool_input`, `run_in_background`); the measured OpenCode event
// names the first two `tool` and `input` (platform.md F7), so the adapter maps them.
export function launchedBackground(payload) {
  if (!payload || typeof payload !== "object") return false;
  const toolName = payload.tool_name || payload.tool;
  if (toolName !== "Bash" && toolName !== "shell") return false;
  const toolInput = payload.tool_input || payload.input;
  if (!toolInput || typeof toolInput !== "object") return false;
  if (toolInput.run_in_background === true) return true;
  const command = toolInput.command;
  if (typeof command !== "string") return false;
  return BACKGROUND_RX.test(codeOnly(command));
}

// ── the cap and the names it travels under (source 410-484) ─────────────────
// `agent_type` arrives in a payload and becomes a path, so it is validated as a bare name
// and never sanitised into one. REJECTING is right here because every name this validates
// decides whether anything is read or written AT ALL; a name this cannot vouch for means
// no cap, which means no boundary, which is the silent direction.
export const BARE_NAME_RX = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;
export const MAX_TURNS_RX = /^maxTurns:\s*(\d+)\s*$/m;

export function bare(name) {
  return typeof name === "string" && !name.includes("..") && BARE_NAME_RX.test(name);
}

// The `maxTurns` in this handbook's frontmatter, or null. The source reads the frontmatter
// from `.claude/agents/<name>.md` first and then the personal root; no OpenCode measurement
// exists for that file or for a `maxTurns` field (HOST GAPS item 3), so this takes the text
// and lets the adapter choose where it came from.
//
// A cap of 3 or less puts `cap - 3` at or before turn 0, so the final injection would fire
// on the very first call. The bound moved with the threshold (it was `> 2` when the
// threshold was `cap - 2`), and it is the same statement: the boundary has to land at least
// one turn into the run.
export function readCap(text) {
  if (typeof text !== "string" || !text.startsWith("---")) return null;
  const end = text.indexOf("\n---", 3);
  const head = end > 0 ? text.slice(0, end) : text;
  const match = MAX_TURNS_RX.exec(head);
  if (!match) return null;
  const cap = Number(match[1]);
  return Number.isFinite(cap) && cap > 3 ? cap : null;
}

// ── counting the turns (source 487-676) ──────────────────────────────────────
// A TURN IS AN ASSISTANT MESSAGE CARRYING A `tool_use`. An assistant row holding only
// `thinking` is not a turn, and a row holding three `tool_use` blocks is one turn, which is
// the whole reason this counts rows instead of calls.
//
// A ROUND BOUNDARY IS A PROMPT ROW THAT FOLLOWS A DELIVERED NOTICE OR THE END OF A RUN.
// A resume appends a user row carrying TEXT, where every ordinary user row in a subagent's
// transcript carries a `tool_result`; that row is where the host's new allowance begins.
// `pending` is the second half: a prompt row is a boundary only when the current round's
// notice has already gone out, so nothing else can move the anchor mid-round.
//
// ONLY WHOLE LINES ARE CONSUMED. The host batches transcript appends on a 100 ms timer, so
// the tail can be a half-written line; the offset advances to the last newline and the
// partial line is re-read next call rather than parsed once and lost.
//
// `needles` IS HOW THE ONCE-ONLY RULE SURVIVES WITH NO STATE FILE: a delivered injection is
// recorded in the transcript as an attachment, so the transcript can answer "did I already
// say this". It COUNTS the needles rather than noting them, because a resumed agent has to
// be told again: one delivery per round, and a set could only answer "at least once".
//
// `text` is the source's JSONL transcript text (or a Buffer); `offset` is the stored byte
// offset. The host gap is the PATH and the row shape, not this arithmetic.
export const WRITE_TOOLS = new Set(["Write", "Edit", "MultiEdit", "NotebookEdit"]);

function occurrences(needle, chunk) {
  if (needle.length === 0) return chunk.length + 1; // Python bytes.count(b"")
  let count = 0;
  let index = 0;
  while ((index = chunk.indexOf(needle, index)) !== -1) {
    count += 1;
    index += needle.length;
  }
  return count;
}

export function countTurns(text, offset = 0, needles = [], pending = false) {
  const start = Number.isInteger(offset) && offset >= 0 ? offset : 0;
  const unread = { turns: null, off: start, seen: {}, writes: 0, rounds: 0,
                   round_start: 0 };
  if (typeof text !== "string" && !Buffer.isBuffer(text)) return unread;
  const full = Buffer.isBuffer(text) ? text : Buffer.from(text, "utf8");
  // The source seeks the transcript to the stored byte offset and reads the tail. A text
  // caller passes the whole transcript, so the same seek is a slice.
  const chunk = full.subarray(start);
  const seen = {};
  for (const needle of needles) {
    const bytes = Buffer.from(String(needle), "utf8");
    seen[needle] = occurrences(bytes, chunk);
  }
  const cut = chunk.lastIndexOf(0x0a);
  if (cut < 0) return Object.assign({}, unread, { turns: 0, seen });
  let turns = 0;
  let writes = 0;
  let rounds = 0;
  let roundStart = 0;
  let ended = false; // the agent ended its turn (`END_TURN`)
  const rows = chunk.subarray(0, cut + 1).toString("utf8").split("\n");
  for (const line of rows) {
    const raw = line.endsWith("\r") ? line.slice(0, -1) : line;
    if (raw === "") continue;
    let row = null;
    if (raw.includes("\"tool_use\"") || raw.includes("\"end_turn\"")) {
      // cheap reject before any parse
      try {
        row = JSON.parse(raw);
      } catch (error) {
        continue;
      }
      if (row && typeof row === "object" && !Array.isArray(row) &&
          row.type === "assistant") {
        const message = row.message && typeof row.message === "object"
          ? row.message : {};
        const content = message.content;
        const calls = Array.isArray(content)
          ? content.filter((block) => block && typeof block === "object" &&
              block.type === "tool_use")
          : [];
        if (calls.length) {
          turns += 1;
          for (const block of calls) if (WRITE_TOOLS.has(block.name)) writes += 1;
          ended = false;
          if (calls.some((block) => block.name === HANDBACK_TOOL)) pending = true;
        } else if (message.stop_reason === END_TURN) {
          ended = true;
        }
        continue;
      }
      // A USER ROW THAT MERELY QUOTES ONE OF THOSE WORDS falls through to the prompt test
      // below rather than being dropped as an assistant row it is not.
    }
    if (raw.includes(BUDGET_MARK)) {
      // THIS HOOK'S OWN INJECTION, arriving back as an attachment. Not a turn, not a
      // prompt, and the one thing on the transcript that says the round is ending.
      pending = true;
      continue;
    }
    // A PROMPT ROW IS A USER ROW WITH NO `tool_result` IN IT, tested on the raw bytes so an
    // ordinary call parses nothing extra. The byte test is deliberately the whole of the
    // `tool_result` refusal: a resume message that quotes the words `tool_result` is read
    // as one of them and the backstop answers, where a parse that looked past it could
    // read a tool result as a new allowance.
    if (!(pending || ended) || raw.includes("\"tool_result\"") ||
        !raw.includes("\"user\"")) {
      continue;
    }
    try {
      row = JSON.parse(raw);
    } catch (error) {
      continue;
    }
    if (!row || typeof row !== "object" || Array.isArray(row)) continue;
    // A ROW THE HOST ATTACHED TO THE TURN IN PROGRESS IS NOT A PROMPT. A `Skill` call
    // writes the skill's body as a user text row, and reading an image writes
    // `[Image: original ...]` the same way. `sourceToolUseID` names the call that produced
    // the row; `turnCompanion` says it belongs to the current turn. And a row the host
    // writes to keep the same run going is not one either: a meta row with no `origin`.
    if (row.type !== "user" || row.sourceToolUseID || row.turnCompanion ||
        (row.isMeta && !row.origin)) {
      continue;
    }
    const message = row.message && typeof row.message === "object" ? row.message : {};
    const content = message.content;
    let body = "";
    if (typeof content === "string") {
      body = content.trim();
    } else if (Array.isArray(content)) {
      body = content.filter((block) => block && typeof block === "object" &&
        block.type === "text").map((block) => String(block.text || "")).join("").trim();
    } else {
      continue;
    }
    if (!body || (!start && turns === 0)) {
      // THE FIRST PROMPT OF A TRANSCRIPT IS THE ORDER, NOT A RESUME, and a round cannot
      // start on turn 0 because round 1 already did. Without this, a whole-file re-read
      // books the work order itself as a new allowance and every later round is off by one.
      continue;
    }
    rounds += 1;
    roundStart = turns;
    pending = false;
    ended = false;
  }
  return { turns: turns, off: start + cut + 1, seen: seen, writes: writes,
           rounds: rounds, round_start: roundStart };
}

// Apply one `countTurns` read to the stored counters, in place. THE COUNTERS ARE NORMALISED
// FIRST, because a caller can read this state out of a world-writable directory: a string
// or a negative on `turns` must become 0 rather than a TypeError inside a hook. A tail that
// could not be read changes nothing here; the caller with a fallback applies its own.
export function foldTail(state, tail) {
  for (const key of ["turns", "writes", "round", "round_start", "off"]) {
    state[key] = counted(state, key);
  }
  if (!tail || tail.turns === null || tail.turns === undefined) return state;
  if (tail.rounds) {
    // THE NEW ALLOWANCE STARTS WHERE THE PROMPT ROW STOOD, which is the turn count as of
    // the previous read plus whatever this one counted before it.
    state.round += tail.rounds;
    state.round_start = state.turns + tail.round_start;
  }
  state.turns += tail.turns;
  state.writes += tail.writes;
  state.off = tail.off;
  return state;
}

// ── the once-only claim (source 719-878) ────────────────────────────────────
// The source's counter directory lives in a world-writable temp dir and every level is
// verified rather than trusted. That filesystem work is the adapter's; the RULE this file
// carries is the exclusive create and the keys it is filed under.
//
// `claims` is a small store: `has(name)` and `add(name)`. A Set is the test store. A host
// adapter backs it with a private directory, `has` = `existsSync(join(home, name))`, and
// `add` = `fs.openSync(join(home, name), "wx")` (O_CREAT | O_EXCL | O_WRONLY), closing the
// handle. If `add` cannot create, it must throw or not add; `claim` then returns false,
// which reads as "already claimed", the silent direction the source chose.
export function claim(claims, marker) {
  if (!claims || typeof claims.has !== "function" || typeof claims.add !== "function" ||
      typeof marker !== "string" || marker === "") {
    return false;
  }
  try {
    if (claims.has(marker)) return false;
    claims.add(marker);
    return true;
  } catch (error) {
    return false;
  }
}

// WHAT THE COUNTER HOLDS, DECLARED ONCE AND IN ORDER. A key that arrives on state that
// never held it reads as 0, which is the honest answer and the compatible one.
export const STATE_KEYS = ["off", "turns", "calls", "writes", "round", "round_start"];

// The stored counters from the file's text (source 807-829). Unparsable state is
// DISCARDED: the transcript
// is the source of truth and this file is a cache, so throwing it away costs one full
// re-read and never a wrong answer. A hook that raised on scratch somebody else can write
// would print a traceback on every tool call afterwards.
export function readState(text) {
  const state = {};
  for (const key of STATE_KEYS) state[key] = 0;
  let data = null;
  try {
    data = JSON.parse(text);
  } catch (error) {
    return state;
  }
  if (!data || typeof data !== "object" || Array.isArray(data)) return state;
  for (const key of STATE_KEYS) state[key] = counted(data, key);
  return state;
}

// EXACTLY `STATE_KEYS` ARE WRITTEN (source 832-859), validated on the way out as well as on
// the way in. The file is read by more than one reader; a key that only one release wrote
// is a key the other reads as 0 and cannot tell from absent.
export function stateJSON(state) {
  const out = {};
  for (const key of STATE_KEYS) out[key] = counted(state, key);
  return JSON.stringify(out);
}

// ── the hand-off mark on the issue ledger (source 886-974) ──────────────────
// THE CUT AGENT'S WORK HAS TO BE FINISHED, NOT MERELY RECORDED. The injection makes the cut
// readable; it does not make the session continue the agent. At the final threshold this
// marks the agent `handoff` on its issue, and the session's stop names the one action:
// resume THIS agent with `SendMessage`. Measured: resuming a cut coder kept its whole
// context and gave it a fresh turn allowance.
export const AGENT_STATES = ["running", "returned", "handoff"];

// Mark this agent `handoff`, with the work it produced this round. `writes` is its
// cumulative WRITE_TOOLS count; `hasUnmet` is whether the issue's UNMET set is non-empty,
// and `digest` is that set's digest. A mark is `handoff_stalled` only when all three hold:
// there IS an unmet set (an empty one digests to sha256("") and two of those say nothing
// about the agent), that set is the one the previous mark left, and the agent wrote nothing
// new in the round it just spent.
//
// Measured: a cap-10 IC wrote eight files in its first round and eight in its second and
// was flagged stalled at the second cut, because the issue recorded no checklist and the
// agent's actual output was measured by nothing. An absent report is not an unchanged one.
export function markHandoff(agent, { writes = null, digest = "", hasUnmet = false,
  now = Math.floor(Date.now() / 1000) } = {}) {
  const measured = typeof writes === "number" && Number.isInteger(writes) && writes >= 0;
  const previous = counted(agent, "handoff_writes");
  const moved = measured && writes > previous;
  if (measured && hasUnmet && !moved && agent.handoff_digest === digest) {
    agent.handoff_stalled = true;
  }
  agent.state = "handoff";
  // WHEN, BECAUSE A MARK WITH NO AGE CANNOT BE REFUSED. The stamp is what makes the spawn
  // refusal expire by itself; a mark written by a release that did not record one reads as
  // stale and blocks nothing.
  agent.handoff_at = Math.floor(now);
  agent.handoff_digest = digest;
  if (writes !== null && writes !== undefined) agent.handoff_writes = writes;
  return agent;
}

// ── and the other end: a resumed agent is working again (source 977-1069) ───
// A resume fires no `SubagentStart`, so nothing else sees it. Without this, a resumed
// agent's entry sits at `handoff` for the whole second round and the session is asked to
// resume an agent that is already resumed. The first tool call in a later round is the
// only observation that can say so.
export const RESUME_MARK = "resumed-after-";
// A handoff mark expires. The window is wider than any measured gap by three orders of
// magnitude (all three filers in trial e2e3 ran 194 s) and short enough that a session
// picked up the next day is never held by it.
export const HANDOFF_STALE_AFTER = 1800;

// The agent entries on an issue: objects carrying a non-empty string `agent_id`.
export function issueAgents(issue) {
  const agents = issue && typeof issue === "object" ? issue.agents : null;
  if (!Array.isArray(agents)) return [];
  return agents.filter((agent) => agent && typeof agent === "object" &&
    typeof agent.agent_id === "string" && agent.agent_id.trim());
}

// `{ issue, entry }` for the NEWEST entry carrying `agentId`, or null. Newest, because a
// resumed agent is linked again on the issue current at the resume, and its stop belongs
// to that round; oldest-first sent every later stop to the first issue.
export function newestEntry(ledger, agentId) {
  const issues = ledger && Array.isArray(ledger.issues) ? ledger.issues : [];
  for (let i = issues.length - 1; i >= 0; i -= 1) {
    const agents = issueAgents(issues[i]);
    for (let j = agents.length - 1; j >= 0; j -= 1) {
      if (agents[j].agent_id === agentId) return { issue: issues[i], entry: agents[j] };
    }
  }
  return null;
}

// Put a RESUMED agent back to `running` on its own issue, and retire the `handoff` it left
// on an older issue to `returned`: left alone, that mark refuses this role's spawns and the
// old issue asks for a resume of an agent that is running. ONLY FROM `handoff`, so an
// ordinary call of an already-`running` agent writes nothing. Returns the issue id moved,
// or null.
export function agentResumed(ledger, agentId) {
  const newest = newestEntry(ledger, agentId);
  if (!newest) return null;
  const entry = newest.entry;
  let moved = null;
  for (const issue of (ledger && Array.isArray(ledger.issues) ? ledger.issues : [])) {
    for (const old of issueAgents(issue)) {
      if (old !== entry && old.agent_id === agentId && old.state === "handoff") {
        old.state = "returned";
        moved = issue.id;
      }
    }
  }
  if (entry.state === "handoff") {
    entry.state = "running";
    moved = newest.issue.id;
  }
  return moved;
}

// `(turn within this allowance, which allowance, the count it started at)` is `turnRound`.
// This is the resume half: the newest round-keyed `fired-final` claimed before the current
// allowance, or "". Newest first, and `round - 1` bounds the walk: a cut claimed by the
// CURRENT allowance is not a cut this allowance can be the resume of. That bound makes it
// one `has` for an agent that was never cut, and no walk inside a first allowance.
export function lastClaim(claims, marker, rounds) {
  if (!claims || typeof claims.has !== "function") return "";
  for (let round = rounds; round >= 0; round -= 1) {
    const name = keyed(marker, round);
    if (claims.has(name)) return name;
  }
  return "";
}

// The first call in a later round retires the cut, once per cut. KEYED TO THE CUT RATHER
// THAN TO THE ROUND, and that is measured: a cap-10 IC cut at turn 8 and resumed at turn 9
// read as one round by the cap arithmetic and two allowances in fact, so a resume claim
// keyed by round number would have been spent by the cut itself. An agent still inside its
// first allowance has `round === 0`, the walk is empty, and it is never called resumed.
export function resumeAfterCut(claims, round) {
  const cut = lastClaim(claims, "fired-final", round - 1);
  if (cut && claim(claims, RESUME_MARK + cut)) return cut;
  return "";
}

// ── the wrong action, refused where it is taken (source 1052-1136) ─────────
// A CUT AGENT IS RESUMED, NOT REPLACED. Measured trial e2e3: a cap-10 filer was cut, and
// in the same main turn the session spawned a second filer and then a third; both cut
// agents stayed `handoff` and neither was ever resumed. `PreToolUse` is the only event that
// can say no, and a deny reaches the model in the turn it tried, with the agent id it
// should have messaged instead.
//
// THE MAIN SESSION ONLY. A spawn from inside a subagent is not the measured defect and is
// not refused here. It never wedges a session: the issue closing, a resume, the mark ageing
// out, and a spawn of any OTHER role all lift it.
//
// `{action}` IS NOT SPELLED OUT HERE. The source's sentence is `wf-task-tag.resume_action`,
// which the same mechanism reads at the main stop; each file used to carry its own wording
// and the two had already drifted. It is an argument for the same reason.
export const SPAWN_TOOLS = new Set(["Agent", "subagent", "task", "agent"]);

export const DENY_TEXT = [
  "A cut agent of this role is still holding this work, so a fresh one would start it over.",
  "",
  "{who} ({atype}) hit its turn cap in this session and is marked `handoff` on this",
  "session's issue ledger — measured 2026-10-12: a coder cut at 80 tool calls was resumed",
  "rather than replaced, and finished at 129.",
  "",
  "{action}",
  "",
  "`HANDOFF` from an employee is a request to resume THAT agent. It is never a brief for a",
  "replacement. Spawn a fresh {atype} only after the resumed agent reports its context",
  "exhausted, and say so to the user before you do.",
].join("\n");

export function denyText(held, agentType, action) {
  return DENY_TEXT.replaceAll("{who}", held.join(", ")).replaceAll("{atype}", agentType)
    .replaceAll("{action}", action || "");
}

// The ids of `agentType` agents this session cut and has NOT resumed yet, on ONE issue
// (the current one). Empty is the answer for every question this guard should not answer:
// a cut agent of another role, a mark a resume retired, and a mark too old to be about a
// live agent. A caller that gets [] allows the spawn.
//
// ONLY THE CURRENT ISSUE HOLDS A ROLE: a spawn whose order names no issue is linked to the
// newest open issue with work still open, so a cut agent on any other issue is holding
// different work, and a fresh agent of its role now is a new order, not a replacement.
export function heldBy(issue, agentType, now = Math.floor(Date.now() / 1000)) {
  if (!issue || typeof issue !== "object" || typeof agentType !== "string" || !agentType) {
    return [];
  }
  const held = [];
  for (const agent of issueAgents(issue)) {
    if (agent.state !== "handoff" || agent.agent_type !== agentType) continue;
    const at = agent.handoff_at;
    if (!Number.isInteger(at) || !(now - at >= 0 && now - at <= HANDOFF_STALE_AFTER)) {
      continue;
    }
    const id = agent.agent_id;
    if (typeof id === "string" && id && !held.includes(id)) held.push(id);
  }
  return held;
}

// Refuse an `Agent` spawn of a role this session has a cut agent of. Silent for everything
// else: another tool, a spawn from inside a subagent, a `subagent_type` that is not a bare
// name, a project with no ledger, a role nobody was cut on, and a mark `held_by` reads as
// stale. Returns `{ deny, held, text }`; `deny === false` means allow.
//
// THE SOURCE'S PAYLOAD KEYS ARE ACCEPTED (`tool_name`, `agent_id`, `tool_input`), and so
// are the measured OpenCode names for the tool and its input (`tool`, `input`, and the
// spawn input's `agent`) -- platform.md F7 and F28. What "inside a subagent" means is the
// adapter's call (HOST GAPS item 8), exposed here as the source's `agent_id`.
export function guardSpawn(payload, currentIssue, {
  now = Math.floor(Date.now() / 1000), action = "",
} = {}) {
  const allow = { deny: false, held: [], text: "" };
  if (!payload || typeof payload !== "object") return allow;
  // TRUTHINESS, NOT `!== undefined`: the main thread is the payload with NO usable
  // `agent_id`, and an empty string is no more an agent than an absent key is.
  if (payload.agent_id) return allow;
  const toolName = payload.tool_name || payload.tool;
  if (!SPAWN_TOOLS.has(toolName)) return allow;
  const input = payload.tool_input || payload.input;
  const want = input && typeof input === "object"
    ? (input.subagent_type || input.agent) : null;
  if (!bare(want)) return allow;
  // EVERY ID IS VALIDATED BEFORE IT BECOMES TEXT IN FRONT OF THE MODEL. The ids come off a
  // JSON file in the repository, and this output is model context, not a log line.
  const held = heldBy(currentIssue, want, now).filter(bare);
  if (!held.length) return allow;
  return { deny: true, held: held, text: denyText(held, want, action) };
}

// ── deciding which threshold fires (source 1306-1343) ──────────────────────
// BOTH DUE AT ONCE MEANS THE STRONGER ONE SPEAKS, and under `cap - 3` the final one is due
// FIRST for every cap below 15 (`maxTurns: 10` puts the final at 7 and the 80% warn at 8).
// That is handled rather than special-cased: the final branch is tested first and spends
// the warn unspoken, and the final text carries the whole instruction. Emitting two
// paragraphs on one call would spend the budget it is trying to protect.
//
// Returns "final", "warn", "job", "handback" or "none". The claim is taken HERE, so the
// answer and the once-only rule cannot disagree: a second call at the same threshold
// answers "none" without touching the notice text.
//
// THE MARK BEFORE THE TEXT (source 1330-1334). On "final" the caller must call
// `markHandoff` BEFORE it sends `noticeText`'s answer: the injection is what the agent acts
// on and the mark is what the session acts on, and if only one of them can land, the one
// the user is waiting on is the handoff.
export function dueNotice(claims, round, inRound, cap, {
  handback = false, launchedBackground: background = false,
} = {}) {
  if (handback === true) {
    // THE RUN IS OVER, so nothing is said into it and nothing is claimed for a notice: a
    // notice here is read by the NEXT run as its own. The round this call ends is closed
    // by the hand-back row itself, and this mark is what tells `countTurns` so.
    claim(claims, keyed(HANDBACK_MARK, round));
    return "handback";
  }
  if (inRound >= finalAt(cap)) {
    claim(claims, keyed("fired-warn", round)); // spend the quieter one unspoken
    return claim(claims, keyed("fired-final", round)) ? "final" : "none";
  }
  if (inRound >= warnAt(cap) && claim(claims, keyed("fired-warn", round))) return "warn";
  // A JOB STARTED AFTER THE NOTICE, which the notice could not name. Never on a call that
  // already spoke, and never past the final threshold, whose branch above owns the call.
  if (inRound >= warnAt(cap) && background &&
      claim(claims, keyed("fired-job", round))) {
    return "job";
  }
  return "none";
}

// The text for a notice, or "" for a call that says nothing (source 1335, 1337, 1343). Kept
// beside `dueNotice` so a host adapter has one place to ask "what, if anything, does this
// call say".
export function noticeText(kind, inRound, cap) {
  if (kind === "warn") return warnText(inRound, cap);
  if (kind === "final") return finalText(inRound, cap);
  if (kind === "job") return JOB_TEXT;
  return "";
}
