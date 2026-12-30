// stop — the turn that says it is continuing and then ends.
//
// Ported from `workforce/bin/wf-widen` § THE SECOND TRIGGER (source 690-881). It is not a
// sense failure and is filed as its own trigger: the reply promises work ("I'll now wire the
// gate") or a report, and the turn stops anyway. The source blocks once, quoting the promise
// back. A hold is exempt, and the hold needs TWO facts: words that say the turn is waiting
// AND something actually running; words alone are the defect this catches.
//
// The source's `background_tasks` array has no counterpart here; the port uses its own live
// children (the issue ledger's `running` agents). `just_finished` (a completion notification
// opening the turn) has no signal on this host, so it is always false.

export const TAIL = 400;

export const PROMISE = new RegExp(
  "(?:^|[.\\n]\\s*)(?:now[, ]+)?(?:i['\\u2019]?ll|i am|i['\\u2019]?m|let me)\\s+" +
  "(?:now\\s+|then\\s+|just\\s+|go ahead and\\s+)?" +
  "(?:start|continue|keep|carry|build|do|go|move|fix|wire|write|run|land|finish" +
  "|report|add|revise|bring|state|clear)\\b" +
  "|(?:^|[.\\n]\\s*)(?:carrying on|continuing|starting|building|moving on|picking up)\\b",
  "i");

// A conditional promise is a wait, not a stop: "I'll report when the monitor fires".
export const CONDITIONAL = new RegExp(
  "\\b(?:when|once|after|as soon as|if)\\b[^.\\n]{0,60}" +
  "\\b(?:finish|complete|land|fire|return|done|end|arrive|report)", "i");

// A genuine handoff: a question, an offer, a choice the user must make.
export const HANDOFF = new RegExp(
  "\\?|\\byour call\\b|\\bunless you\\b|\\bsay the word\\b|\\blet me know\\b|\\bwant me to\\b" +
  "|\\bwhich (?:one|way)\\b|\\bdo you want\\b|\\bshould i\\b", "i");

// "I'll do the deploy once you say go": a promise that only the user's word can call in. It is
// read only while the list has work he holds, because "tell me if you see more" says nothing of it.
export const HIS_GO = /\b(?:when|once|after|as soon as|if|until|unless)\s+you\b|\byour\s+(?:go|word|ok|okay|signal)\b/i;

export const WAITING = new RegExp(
  "\\b(?:holding|hold)\\b[^.\\n]{0,40}\\b(?:for|until|on)\\b" +
  "|\\bwaiting (?:on|for)\\b|\\bblocked on\\b[^.\\n]{0,60}" +
  "\\b(?:agents?|batch|background|tasks?|run|runs|gate|gates)\\b" +
  "|\\bstill (?:running|in flight|working)\\b" +
  "|\\b(?:let|letting) (?:it|them|those|the \\w+) finish\\b|\\bcontinuing to wait\\b" +
  "|\\b(?:is|are|['\\u2019]s|['\\u2019]re) (?:now |currently )?(?:still )?" +
  "(?:running|checking|reviewing|re-?checking|re-?sweeping|sweeping|gathering" +
  "|verifying|in progress|under way|underway)\\b" +
  "|\\bstill (?:reviewing|checking|verifying|gathering|going)\\b" +
  "|\\b(?:when|once|after|as|until)\\b[^.\\n]{0,40}" +
  "\\b(?:comes? back|passes|lands|stops?|finishes|returns?|reports? back)\\b" +
  "|\\b(?:when|once|after|until)\\b[^.\\n]{0,40}" +
  "\\b(?:runs?|agents?|batch(?:es)?|tasks?|reviews?|checks?|gates?|sweeps?|surveys?)\\b",
  "i");

export const REPORT_BACK = new RegExp(
  "\\bi['\\u2019]?ll report\\b" +
  "|\\bi['\\u2019]?ll (?:post|share|send)\\b[^.\\n]{0,80}\\b(?:when|once)\\b", "i");
export const FUTURE = new RegExp(
  "\\b(?:i['\\u2019]?ll|i will|let me|i['\\u2019]?m going to)\\b", "i");

// True when the tail promises a report-back and nothing else.
export function reportBackOnly(tail) {
  const spans = [];
  let match;
  const finder = new RegExp(REPORT_BACK.source, "gi");
  while ((match = finder.exec(tail)) !== null) spans.push([match.index, finder.lastIndex]);
  if (!spans.length) return false;
  const futures = new RegExp(FUTURE.source, "gi");
  while ((match = futures.exec(tail)) !== null) {
    if (!spans.some((span) => span[0] <= match.index && match.index < span[1])) return false;
  }
  return true;
}

// Why this turn is a declared hold, or null. `running` is how many of the session's
// children are still working; the source also accepts a completion notification opening the
// turn, which this host does not expose.
export function declaredHold(reply, options) {
  const opts = options || {};
  const running = Number(opts.running) > 0;
  const text = String(reply || "");
  if (running && reportBackOnly(text.slice(-TAIL))) {
    return "a task is still running and the turn promised to report on it";
  }
  if (!WAITING.test(text)) return null;
  if (running) return "a task it named is still running";
  return null;
}

// The promise the turn made and did not keep, or null.
export function unfinished(reply, options) {
  const text = String(reply || "");
  if (declaredHold(text, options)) return null;
  const tail = text.slice(-TAIL);
  if (HANDOFF.test(tail) || CONDITIONAL.test(tail)) return null;
  if (options && options.held && HIS_GO.test(tail)) return null;
  const match = new RegExp(PROMISE.source, "i").exec(tail);
  return match ? match[0].replace(/^[\s.\n]+|[\s.\n]+$/g, "") : null;
}
