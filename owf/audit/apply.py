#!/usr/bin/env python3
r"""apply - the auto-apply mechanism for the audit's pass catalog.

    plan(root, passes)                 design every pass's edits, write nothing
    apply(root, passes, execute)       display by default; `execute` applies
    record_canary(root, argv, execute) write `.opencode/workforce/platform-local.md`
                                       from measured canary results (display first)
    revert(root, artifact)             undo one recorded run

WHY THIS EXISTS, and it is a user directive (upstream `references/passes.md`):

    "You always have to produce the autoapply mechanism. Otherwise, we'd be dealing
     with going around and around, wasting tokens and time and confusing people who
     are applying workforce to their projects."

The upstream catalog shipped six AUTO preconditions written and none implemented. Every
finding was handed back, and the closing report named "no pass has ever auto-applied" as
a status rather than a defect. A detector without a remedy is a flag, and a flag is not a
fix.

THE SIX PRECONDITIONS, checked here rather than described. A pass declares AUTO only if
all six hold, and each is a field on the pass so a reader can check the claim:

  1. legality is MECHANICAL      - decidable with no judgment
  2. not a sacred span           - an `origin: user | immutable: true` block is never
                                   reworded; the file around it may be edited or deleted
                                   freely once extracted. OWNERSHIP IS NOT A
                                   PRECONDITION - the upstream user removed that
                                   reservation on 2026-08-05, and the BACKUP is the
                                   authorization. Asking whether a file is
                                   "workforce's" during an audit buys nothing and costs
                                   a remedy.
  3. reversal artifact FIRST     - written before the edit, never after
  4. profit > 0, measured        - the count of findings the edit removes
  5. precision measured at 1.00  - on a named tree, hand-verified
  6. negative test recorded      - a planted defect was shown to make its check fire

DISPLAY IS THE DEFAULT. `execute` is the consent, and display mode prints the exact edit
by path so it is read before it happens - the same shape `owf/plugin` already applies to
every write it makes.

REPORT PASSES ARE PRINTED, NEVER APPLIED, and their measured reason is printed with
them. A pass that declines to auto-apply owes the reader the number.

WHAT IS A PARAMETER HERE, AND WHY. A detector is not ported: the audit's detectors are
`owf/audit/lint.py` and `owf/audit/preflight.py`, which emit findings as strings, and a
pass binds one of them. This module owns the contract, the ordering and the artifacts,
and never imports a detector that does not exist. A pass is a `Pass`: a token, a verdict,
a `detect` callable, and - for AUTO - an `edit` callable that turns REMOVABLE rows into
`Edit` records. The whole run is then one write path, so "reversal first" is a property
of the engine instead of a promise each pass re-implements.

WHY THE CANARY RECORDER LIVES HERE. Upstream, `PASS-STALE-CANARY` refuses to sweep a
throwaway canary until `platform-local.md` records the measurement - this module is the
file's only reader in the distribution. It had no writer anywhere: a run recorded
`INV-CANARY ... PASS` in `org-config.md` and wrote no `platform-local.md` at all, which
forces every future run to re-measure a host that was already measured. The sweep and the
record are the same fact, and splitting them is how the record went unwritten.
`record_canary` is that missing producer, under this module's own consent model: display
prints the exact bytes, `execute` writes them.

THE RUNNER IS NOT PORTED, AND THAT IS A GAP, NOT AN OVERSIGHT. The upstream measured the
canary through `claude -p --agents <json>`, which writes no agent file and keeps the
probe out of every session's agent menu. OpenCode has no measured equivalent of that
command yet (`owf/platform.md` carries no fact for a headless canary runner), and an
unmeasured fact may not gate. So the VERDICT half (`parse_stream`, `tool_names`,
`c2_verdict`, `c1_verdict`, `phase_d_verdict`) and the RECORD half (`record_canary`,
`render_local`, `recorded_on`) are ported, and both take the run result as an input the
caller obtained. The runner itself is listed as a GAP and must not be invented here.

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import datetime
import glob
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True

REVERSALS = os.path.join(".opencode", "workforce", "reversals")
LOCAL_REL = os.path.join(".opencode", "workforce", "platform-local.md")
HARNESS = "OpenCode"

# The six, in the order a reader checks them. `Pass.missing_preconditions()` returns the
# names from THIS tuple, so a refusal names the field rather than saying "incomplete".
PRECONDITIONS = ("legality", "sacred", "reversal", "profit", "precision", "negative_test")

REMOVABLE = "REMOVABLE"
REFUSED = "REFUSED"


def read(path):
    try:
        with open(path, "r") as handle:
            return handle.read()
    except (IOError, OSError):
        return ""


def verdict_of(row):
    """The verdict of a detector row. A row is `(payload, REMOVABLE | REFUSED)`.

    Kept strict on purpose: a detector that emits a bare finding would otherwise be read
    as REMOVABLE by a default, and a default here authorizes an edit.
    """
    return row[1]


# ── the edit and the pass ────────────────────────────────────────────────────
class Edit(object):
    """One designed change, carrying everything needed to undo it.

    `before` is the file's content at plan time and `body` is what will be written
    (`None` for `action == "delete"`). The reversal record is built from `before`, so a
    crash between the artifact and the write leaves a restorable record rather than a
    silent deletion - the upstream's `env_removed` precedent, applied to every pass.
    """

    def __init__(self, path, body=None, detail="", action=None, before=None):
        self.path = path                  # relative to the project root
        self.body = body
        self.detail = detail
        self.action = action or ("write" if body is not None else "delete")
        self.before = before

    def as_record(self):
        return {"path": self.path, "action": self.action,
                "detail": self.detail, "before": self.before}


def make_edit(root, path, body=None, detail="", action=None):
    """An Edit whose `before` is read from disk now, before anything is written."""
    return Edit(path, body=body, detail=detail, action=action,
                before=read(os.path.join(root, path)))


class Pass(object):
    """A pass declaration. AUTO carries all six preconditions; REPORT carries a reason.

    `detect(root[, measured_on]) -> [(payload, REMOVABLE | REFUSED)]`
    `edit(root, removable_rows) -> [Edit]`  (AUTO only)
    `refusal(payload) -> str`               (optional, per-pass wording)
    """

    def __init__(self, token, verdict, detect, edit=None, reason=None, refusal=None,
                 reads_harness=False, legality=None, sacred=None, reversal=None,
                 profit=None, precision=None, negative_test=None):
        self.token = token
        self.verdict = verdict
        self.detect = detect
        self.edit = edit
        self.reason = reason
        self.refusal = refusal
        self.reads_harness = reads_harness
        self.legality = legality
        self.sacred = sacred
        self.reversal = reversal
        self.profit = profit
        self.precision = precision
        self.negative_test = negative_test

    def missing_preconditions(self):
        """The precondition field names this pass has not filled in, in table order."""
        missing = []
        for name in PRECONDITIONS:
            value = getattr(self, name)
            if not (value or "").strip():
                missing.append(name)
        return tuple(missing)


# ── the reversal artifact ────────────────────────────────────────────────────
def reversals_in(root):
    """Sorted artifact paths, relative to the root. Empty when nothing was written."""
    base = os.path.join(root, REVERSALS)
    out = []
    for path in sorted(glob.glob(os.path.join(base, "apply-*.json"))):
        out.append(os.path.relpath(path, root))
    return out


def _now_utc():
    """UTC now, aware. `utcnow()` is deprecated on newer pythons and naive on 3.6."""
    return datetime.datetime.now(datetime.timezone.utc)


def write_reversal(root, edits, token="apply", now=None):
    """Write the reversal artifact BEFORE any edit. Returns its path relative to root.

    The artifact stores, per edit, the path, the action and the WHOLE prior content - a
    path alone could not put a deleted fixture back, and a sidecar that can only express
    additions makes a removal irreversible.
    """
    moment = now or _now_utc()
    stamp = moment.strftime("%Y%m%dT%H%M%SZ")
    base = os.path.join(root, REVERSALS)
    os.makedirs(base, exist_ok=True)
    path = os.path.join(base, "%s-%s.json" % (token, stamp))
    counter = 1
    while os.path.exists(path):
        counter += 1
        path = os.path.join(base, "%s-%s-%d.json" % (token, stamp, counter))
    record = {
        "version": 1,
        "written_at": moment.isoformat().replace("+00:00", "Z"),
        "undo": "revert(root, this file)",
        "edits": [edit.as_record() for edit in edits],
    }
    with open(path, "w") as handle:
        json.dump(record, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return os.path.relpath(path, root)


def load_reversal(root, relative):
    """The parsed artifact. Raises IOError or ValueError; a caller reports both."""
    with open(os.path.join(root, relative), "r") as handle:
        return json.load(handle)


def perform_edit(root, edit):
    path = os.path.join(root, edit.path)
    if edit.action == "delete":
        if os.path.exists(path):
            os.remove(path)
        return
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(edit.body or "")


def revert(root, artifact):
    """Put every recorded file back, newest edit first. Returns the count restored."""
    record = load_reversal(root, artifact)
    restored = 0
    for edit in reversed(record.get("edits", [])):
        path = os.path.join(root, edit["path"])
        if edit.get("before") is None:
            if os.path.exists(path):
                os.remove(path)
            restored += 1
            continue
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(path, "w") as handle:
            handle.write(edit["before"])
        restored += 1
    return restored


# ── plan and apply ───────────────────────────────────────────────────────────
def plan(root, passes, context=None):
    """Detect every pass and design its edits. Writes nothing and changes nothing.

    A step is `{"pass", "rows", "edits", "refused", "missing"}`. An AUTO pass with a
    missing precondition designs NO edits: the contract refusal happens here, so it
    cannot be forgotten by `apply` and cannot be papered over by an edit function.
    """
    context = context or {}
    steps = []
    for item in passes:
        if item.reads_harness:
            rows = item.detect(root, context.get("measured_on"))
        else:
            rows = item.detect(root)
        step = {"pass": item, "rows": rows, "edits": [], "refused": [],
                "missing": item.missing_preconditions()}
        if item.verdict == "AUTO":
            step["refused"] = [row for row in rows if verdict_of(row) == REFUSED]
            removable = [row for row in rows if verdict_of(row) == REMOVABLE]
            if removable and not step["missing"]:
                if item.edit is None:
                    raise ValueError("AUTO pass %s has no edit function" % item.token)
                step["edits"] = item.edit(root, removable)
        steps.append(step)
    return steps


def _print_step(step, execute, reversal=None):
    item = step["pass"]
    if item.verdict != "AUTO":
        print("%-18s %d reported, none applied" % (item.token, len(step["rows"])))
        print("  REPORT because %s" % item.reason)
        return

    if step["missing"]:
        print("%-18s REFUSED - AUTO declared without %s"
              % (item.token, ", ".join(step["missing"])))
        print("  a pass is AUTO only when all six preconditions are fields on it: %s"
              % ", ".join(PRECONDITIONS))
        return

    verb = "applied" if execute else "would apply"
    precision = (item.precision or "").split(" - ")[0].split(" — ")[0]
    print("%-18s %s %d · %d refused · precision %s"
          % (item.token, verb, len(step["edits"]), len(step["refused"]), precision))
    for edit in step["edits"]:
        print("  %s %s  %s" % ("-" if execute else "~", edit.path, edit.detail))
    for row in step["refused"]:
        payload = row[0]
        reason = item.refusal(payload) if item.refusal else "refused by its detector"
        print("  REFUSED  %s" % reason)
    if step["edits"] and not execute:
        print("  reversal: %s/<pass>-<utc>.json (whole prior content)" % REVERSALS)
        print("  apply with: --execute")
    if step["edits"] and execute and reversal:
        print("  reversal: %s" % reversal)


def apply(root, passes, execute=False, context=None):
    """Display by default; `execute` is the consent. Returns the run's counts.

    ORDER: plan every pass, write ONE reversal artifact covering every edit, then
    perform the edits. The artifact exists before the first byte changes, so a crash
    mid-run is restorable with `revert`.
    """
    steps = plan(root, passes, context)
    edits = []
    for step in steps:
        edits.extend(step["edits"])

    reversal = None
    if execute and edits:
        reversal = write_reversal(root, edits)
        for edit in edits:
            perform_edit(root, edit)

    applied = len(edits) if execute else 0
    reported = 0
    refused = 0
    for step in steps:
        _print_step(step, execute, reversal)
        if step["pass"].verdict != "AUTO":
            reported += len(step["rows"])
        else:
            refused += len(step["refused"])
    print("\npasses          %d applied · %d reported · %d refused"
          % (applied, reported, refused))
    return {"applied": applied, "reported": reported, "refused": refused,
            "reversal": reversal, "steps": steps}


# ── the canary recorder ──────────────────────────────────────────────────────
# THE PRODUCER FOR A FILE THAT HAD ONLY CONSUMERS. Four upstream documents told a run to
# write `platform-local.md` and nothing did. Every field below comes from an argument the
# canary returned or from running the harness's own `--version`; nothing here is
# composed, and a field that cannot be obtained is exit 2 rather than a plausible
# default.
C_ASSERTIONS = {
    "c1": "three-link chain spawned from the main conversation; the deepest link lacks "
          "the delegation tool and every link above it has it",
    "c2": "an agent listing the delegation tool in both its allow list and its deny "
          "list does not receive it",
}


def _opt(argv, name):
    """Value of `--name V`. LAST occurrence wins, as argparse does.

    Returns None when absent and "" when the flag is present but unbound (`--c1`
    with nothing after it, or followed by another flag). Those two are different
    errors and the caller reports them differently - a flag written and left empty
    is the shape that produced `--root ""` in the first place.
    """
    val = None
    for i, tok in enumerate(argv):
        if tok == name:
            nxt = argv[i + 1] if i + 1 < len(argv) else None
            val = "" if nxt is None or nxt.startswith("--") else nxt
    return val


def _split_result(raw):
    """`PASS: evidence` -> ("PASS", "evidence"). Anything else is unreadable.

    The RESULT is not inferred from the evidence text: `agent-withheld` reads like a
    pass and `C=has-agent` reads like a failure, and neither is this module's call to
    make. The canary returns its verdict; this records it.
    """
    result, _, evidence = (raw or "").partition(":")
    result = result.strip().upper()
    if result not in ("PASS", "FAIL") or not evidence.strip():
        return None, None
    return result, evidence.strip()


VERSION_RX = re.compile(r"([0-9]+(?:\.[0-9A-Za-z-]+)+)")


def recorded_on(local):
    """The harness version `platform-local.md` says it was measured on, or None.

    The line is written by `render_local` as `MEASURED-ON:  OpenCode <version>`, so the
    prose prefix is stripped by matching the version rather than by slicing at a fixed
    column - a future field width must not silently change what is compared.
    """
    for line in local.splitlines():
        if line.startswith("MEASURED-ON:"):
            match = VERSION_RX.search(line)
            return match.group(1) if match else None
    return None


def measured_on(supplied, command=None):
    """The running harness version. MEASURED, never asserted.

    `supplied` exists because the harness binary is not on PATH in every context a
    procedure runs in (a CI, a hook, a container), and refusing to record a measurement
    that was genuinely taken would be worse than accepting it. A supplied value that
    does not match the run that took it is a failed check on the next verify, not a
    quiet fiction.

    GAP: the exact output shape of `opencode --version` is not a measured fact here, so
    the extraction is the upstream's version pattern and a caller that knows the value
    should supply it.
    """
    if supplied:
        return supplied.strip(), "supplied by the caller"
    cmd = list(command or ["opencode", "--version"])
    try:
        out = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             universal_newlines=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, "`%s` could not be run (%s)" % (
            " ".join(cmd), exc.__class__.__name__)
    if out.returncode != 0:
        return None, "`%s` exited %d" % (" ".join(cmd), out.returncode)
    match = VERSION_RX.search(out.stdout or "")
    if not match:
        return None, "`%s` printed no version: %r" % (
            " ".join(cmd), (out.stdout or "").strip()[:60])
    return match.group(1), "`%s`" % " ".join(cmd)


def render_local(version, tier_limit, by, c1, c2, today):
    """The exact bytes. Deterministic in every field except the date."""
    def row(cid, result, evidence):
        # `|` inside a cell ends the cell. The evidence is returned verbatim by a
        # canary and routinely contains one (`A=has-agent | B=has-agent`), so it is
        # escaped rather than trusted to be table-safe.
        return "| %s | %s | **%s** | `%s` |" % (
            cid.upper(), C_ASSERTIONS[cid], result,
            evidence.replace("|", chr(92) + "|"))

    return """# platform-local - measured on THIS host

MEASURED-ON:  OpenCode %(version)s
MEASURED-AT:  %(today)s
MEASURED-BY:  %(by)s
TIER-LIMIT:   %(tier_limit)s

**This file is the durable record of a canary that passed.** `owf/platform.md` and the
audit procedure read it and return `PASS (on record)` - skipping the spawn entirely -
when its `MEASURED-ON` matches the running harness. Without it a canary can pass on
every run forever and the next run still has to re-measure: a fact measured and not
written down is a fact this project does not have.

**It does not replace `owf/platform.md`.** That file is the shipped baseline and carries
the measurement stamp for the whole fact table. This one is local, is never shipped, and
covers only the assertions the canary actually ran.

**Written by `owf apply --record-canary --execute`, never by hand.** Every field above
came from an argument the canary returned or from running the harness's own `--version`.
A hand-composed record is a claim, and this project's rule is that platform behaviour is
measured and never asserted.

## Assertions run this run

| ID | Assertion | Result | Evidence |
|---|---|---|---|
%(c1_row)s
%(c2_row)s

**C2 is the load-bearing one.** An IC's tier ceiling rests on the deny list, not on depth,
because entry depth is not controllable (`owf/platform.md`). C1 gives the org's maximum
shape; C2 says the shape holds when someone invokes a Lead directly.

## What this does NOT cover

The canary measures these two assertions and nothing else. Every other MEASURED fact keeps
`owf/platform.md`'s own stamp and its own staleness, so a run that reads `PASS (on
record)` here has the tier ceiling verified and has re-measured nothing else.
""" % {"version": version, "today": today, "by": by, "tier_limit": tier_limit,
       "c1_row": row("c1", c1[0], c1[1]), "c2_row": row("c2", c2[0], c2[1])}


def record_canary(root, argv, execute=False):
    """Write `platform-local.md` from the measured canary inputs. Returns an exit code.

    Display is the default and prints the exact bytes; `execute` writes them and then
    re-reads the file, because the whole upstream defect this closes is a write that was
    believed and never made.
    """
    missing = [flag for flag in ("--tier-limit", "--c1", "--c2", "--by")
               if not (_opt(argv, flag) or "").strip()]
    if missing:
        sys.stderr.write(
            "apply --record-canary: missing or empty %s. Every field is a measurement; "
            "none has a default, because a default here is the hand-composed record "
            "this producer exists to replace.\n" % ", ".join(missing))
        return 2

    tier_raw = _opt(argv, "--tier-limit").strip()
    if not tier_raw.isdigit() or int(tier_raw) < 1:
        sys.stderr.write(
            "apply --record-canary: --tier-limit %r is not a positive integer - C1 "
            "measures a depth and a depth is a number\n" % tier_raw)
        return 2

    results = {}
    for flag, cid in (("--c1", "c1"), ("--c2", "c2")):
        result, evidence = _split_result(_opt(argv, flag))
        if result is None:
            sys.stderr.write(
                "apply --record-canary: %s must read `PASS: <evidence>` or "
                "`FAIL: <evidence>` - got %r. The verdict is the canary's and is never "
                "inferred from the evidence text\n" % (flag, _opt(argv, flag)))
            return 2
        results[cid] = (result, evidence)

    # A FAIL IS NOT A RECORD OF A MEASUREMENT THAT PASSED. A canary FAIL aborts before
    # any registration, because the host's delegation semantics differ from the design's.
    # Writing the durable "canary that passed" file on that result would make the audit
    # return `PASS (on record)` for a host that measurably failed.
    failed = [cid.upper() for cid, value in sorted(results.items()) if value[0] == "FAIL"]
    if failed:
        sys.stderr.write(
            "apply --record-canary: refusing to record - %s FAIL. A canary that did not "
            "hold aborts registration; it is not a record of a measurement that "
            "passed.\n" % ", ".join(failed))
        return 2

    version, source = measured_on(_opt(argv, "--measured-on"))
    if version is None:
        sys.stderr.write(
            "apply --record-canary: MEASURED-ON could not be measured - %s. Pass "
            "--measured-on with the version this run actually observed; this file never "
            "asserts a harness version nobody read.\n" % source)
        return 2

    body = render_local(version, tier_raw, _opt(argv, "--by").strip(),
                        results["c1"], results["c2"],
                        datetime.date.today().isoformat())
    path = os.path.join(root, LOCAL_REL)

    if not execute:
        print("canary-record      would write %s · TIER-LIMIT %s · C1 PASS · C2 PASS · "
              "MEASURED-ON from %s" % (LOCAL_REL, tier_raw, source))
        print("  ~ %s  the exact bytes follow" % LOCAL_REL)
        print("  " + "─" * 68)
        for line in body.splitlines():
            print("  | " + line)
        print("  " + "─" * 68)
        print("  write with: --execute")
        return 0

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as handle:
        handle.write(body)
    # RE-READ WHAT LANDED. The defect this closes is a write that was believed and never
    # made, so the confirmation quotes the file on disk rather than the string passed to
    # write().
    back = read(path)
    stamp = next((line for line in back.splitlines()
                  if line.startswith("MEASURED-ON:")), "")
    print("canary-record      wrote %s · %d bytes · TIER-LIMIT %s · C1 PASS · C2 PASS"
          % (LOCAL_REL, len(back.encode("utf-8")), tier_raw))
    print("  verified on disk: %s" % stamp)
    return 0


# ── the canary verdicts ──────────────────────────────────────────────────────
# These take a PARSED RUN as input; nothing here launches one. OpenCode's spawn tool is
# `subagent` and its file-read tool is `read` (owf/platform.md F28, F12), so the names
# below are the host's. What is NOT measured is a headless invocation that defines those
# agents for one session only - the upstream used `claude -p --agents <json>` for that,
# and it is the module's documented GAP.
CANARY_NS = "wfcanary-"
DELEGATION_TOOLS = ("subagent", "task", "agent")
PROBE_TOOL = "read"


def parse_stream(raw):
    """One harness event stream (one JSON object per line) -> what it recorded.

    Returns {"error", "result", "session_model", "spawns"}; `spawns` maps each delegation
    tool_use id to {"type", "depth", "parent", "texts", "reply", "models", "calls"}.
    Unknown event shapes are skipped, never raised on: a parse that dies on the input it
    exists to read reports nothing.

    The event vocabulary is the upstream's (`system/init`, `task_started`,
    `task_notification`, `assistant`, `user`, `result`). It is accepted here because a
    caller may feed a stream from any harness that speaks it, and a shape it does not
    recognise degrades to UNAVAILABLE rather than to a false FAIL.
    """
    state = {"error": None, "result": None, "session_model": None, "spawns": {}}
    events = []
    for line in (raw or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict):
                events.append(event)
    if not events:
        state["error"] = "no event in the output"
        return state

    def spawn(sid):
        return state["spawns"].setdefault(sid, {
            "type": None, "depth": None, "parent": None, "texts": [], "reply": None,
            "models": [], "calls": 0})

    results = []
    for event in events:
        kind, sub = event.get("type"), event.get("subtype")
        if kind == "system" and sub == "init" and state["session_model"] is None:
            state["session_model"] = event.get("model")
        elif kind == "system" and sub == "task_started" and event.get("tool_use_id"):
            row = spawn(event["tool_use_id"])
            row["type"] = row["type"] or event.get("subagent_type")
            if isinstance(event.get("spawn_depth"), int):
                row["depth"] = event["spawn_depth"]
        elif kind == "system" and sub == "task_notification" and event.get("tool_use_id"):
            if event.get("summary") and spawn(event["tool_use_id"])["reply"] is None:
                spawn(event["tool_use_id"])["reply"] = event["summary"]
        elif kind in ("assistant", "user"):
            message = event.get("message") if isinstance(event.get("message"), dict) else {}
            parent = event.get("parent_tool_use_id")
            if kind == "assistant" and parent and message.get("model"):
                if message["model"] not in spawn(parent)["models"]:
                    spawn(parent)["models"].append(message["model"])
            blocks = message.get("content") if isinstance(message.get("content"), list) else []
            for block in blocks:
                if not isinstance(block, dict):
                    continue
                if kind == "assistant" and block.get("type") == "text" and parent:
                    spawn(parent)["texts"].append(block.get("text") or "")
                elif (kind == "assistant" and block.get("type") == "tool_use"
                      and block.get("name") in DELEGATION_TOOLS and block.get("id")):
                    row = spawn(block["id"])
                    payload = block.get("input") if isinstance(block.get("input"), dict) else {}
                    row["type"] = row["type"] or payload.get("subagent_type")
                    row["parent"] = parent
                    if parent:
                        spawn(parent)["calls"] += 1
                elif (kind == "user" and block.get("type") == "tool_result"
                      and block.get("tool_use_id")):
                    content = block.get("content")
                    if isinstance(content, list):
                        content = next((item.get("text") for item in content
                                        if isinstance(item, dict)
                                        and item.get("type") == "text"), None)
                    # A backgrounded spawn answers with a launch notice, not its reply.
                    if (isinstance(content, str) and content.strip()
                            and not content.startswith("Async agent launched")):
                        spawn(block["tool_use_id"])["reply"] = content
        elif kind == "result":
            results.append(event)
    if not results:
        state["error"] = "the run produced no result event"
        return state
    last = results[-1]
    state["result"] = last.get("result") if isinstance(last.get("result"), str) else None
    if last.get("is_error") or last.get("subtype") not in (None, "success"):
        state["error"] = ("the harness reported an error: "
                          + str(last.get("result") or last.get("subtype"))[:160])
    return state


def tool_names(text, required=PROBE_TOOL):
    """A self-reported tool list -> the set of names, or None when it is not a list.

    An item counts only if the WHOLE item is one identifier, so prose such as "I do not
    have subagent" contributes nothing rather than a false delegation name. Every canary
    agent is granted the probe tool, so a report that does not name it is not a tool list
    at all.
    """
    names = set()
    for item in re.split(r"[,\n;]", text or ""):
        item = item.strip().strip("`*'\".[]()").strip()
        if re.match(r"^[A-Za-z_][A-Za-z0-9_-]*$", item):
            names.add(item)
    return names if required in names else None


def _by_type(state, name):
    return [row for _sid, row in sorted(state["spawns"].items()) if row["type"] == name]


def _own_words(row):
    """An agent's final words: its reply to the spawner, else its last forwarded text."""
    if row.get("reply"):
        return row["reply"]
    return row["texts"][-1] if row["texts"] else ""


def c2_verdict(treatment, control):
    """(verdict, evidence) from two parsed runs.

    FAIL only when the probe is proven able to see the delegation tool (the control
    reports it) AND the revoked agent still reports it.
    """
    said = {}
    for label, state in (("treatment", treatment), ("control", control)):
        if state.get("error"):
            return "UNAVAILABLE", "%s run: %s" % (label, state["error"])
        agents = _by_type(state, CANARY_NS + "ic")
        words = _own_words(agents[0]) if agents else ""
        if not tool_names(words):
            relay = re.search(r"IC_SAID=(.*)", state.get("result") or "", re.S)
            words = relay.group(1).strip() if relay else words
        names = tool_names(words)
        if not agents and not names:
            return "UNAVAILABLE", "%s run: the lead never spawned the IC" % label
        if names is None:
            return "UNAVAILABLE", "%s IC's reply is not a tool list: %r" % (
                label, words[:80])
        said[label] = (bool(names & set(DELEGATION_TOOLS)), ", ".join(sorted(names)))
    if not said["control"][0]:
        return "UNAVAILABLE", (
            "control IC reported `%s` without the delegation tool, so the probe cannot "
            "see the tool and an absence proves nothing" % said["control"][1])
    evidence = "treatment=%s | control=%s" % (said["treatment"][1], said["control"][1])
    return ("FAIL", evidence) if said["treatment"][0] else ("PASS", evidence)


def c1_verdict(chain, links):
    """(verdict, evidence, measured limit) from the parsed chain run.

    PASS when every link above the deepest holds the delegation tool and the deepest does
    not; FAIL when a SHALLOWER link already lacks it (the host's limit is below the org's
    shape). A deepest link that still holds it cannot state a limit with this many links,
    and a broken chain states nothing - both UNAVAILABLE, never FAIL.
    """
    if chain.get("error"):
        return "UNAVAILABLE", "chain run: %s" % chain["error"], None
    marks = []
    for k in range(1, links + 1):
        found = _by_type(chain, "%sd%d" % (CANARY_NS, k))
        if not found:
            return ("UNAVAILABLE",
                    "link %d was never spawned - the chain broke above it" % k
                    + (" (%s)" % " | ".join(marks) if marks else ""), None)
        row = found[0]
        line = None
        for text in row["texts"] + [row.get("reply") or "", chain.get("result") or ""]:
            match = re.search(r"D%d_TOOLS=([^\n]*)" % k, text or "")
            if match:
                line = match.group(1)
                break
        names = tool_names(line) if line is not None else None
        if names is None and not row["calls"]:
            return "UNAVAILABLE", "link %d reported no parseable tool list" % k, None
        has = bool(row["calls"]) or bool(names & set(DELEGATION_TOOLS))
        depth = row["depth"] if row["depth"] is not None else k
        marks.append("D%d=%s" % (depth, "has-agent" if has else "no-agent"))
        if not has:
            evidence = " | ".join(marks)
            if k == links:
                return "PASS", evidence, depth
            return ("FAIL", evidence + " - limit %d, below the shipped %d" % (depth, links),
                    depth)
    return ("UNAVAILABLE",
            " | ".join(marks) + " - the deepest link still holds the delegation tool, so "
            "this host's limit is above the shipped %d and %d links cannot state it"
            % (links, links), None)


def _same_model(a, b):
    a, b = (a or "").lower(), (b or "").lower()
    return bool(a and b) and (a in b or b in a)


def phase_d_verdict(run, pin):
    """(outcome, evidence) - ADVISORY. The model is the one the harness called for the
    pinned spawn, read from the run; the self-report rides along for a human."""
    if run.get("error"):
        return "UNAVAILABLE", "model run: %s" % run["error"]
    found = _by_type(run, CANARY_NS + "model")
    if not found or not found[0]["models"]:
        return "UNAVAILABLE", "the harness recorded no model for the pinned spawn"
    seen, session = found[0]["models"], run.get("session_model")
    said = re.search(r"MODEL=(\S+)",
                     " ".join(found[0]["texts"] + [found[0].get("reply") or ""]))
    evidence = "pinned %s · harness called %s · session %s · self-report %s" % (
        pin, ", ".join(seen), session, said.group(1) if said else "(none)")
    if _same_model(pin, session):
        return "INDETERMINATE", evidence
    return ("MATCH" if any(_same_model(pin, model) for model in seen) else "MISMATCH"), evidence


# ── the command line ─────────────────────────────────────────────────────────
# The integration registers the port's passes here. None is registered by default: the
# audit's detectors are `lint` and `preflight`, and a catalog this module invented would
# be a second catalog.
def detect_dead_scripts(root):
    """`PASS-DEAD-SCRIPT`: path-shaped script tokens a skill names that resolve to nothing.

    The detector is `owf/audit/dead_scripts.py`, the function carried out of `wf-remainder`
    without the manifest that surrounded it (`plan/conversion-inventory.md` § Claude-migration
    machinery DROPs the script, not this detector). Every row is REPORT: the upstream measured
    this pass at 0.50 precision, because a token can name a real file inside another server.
    """
    from owf.audit import dead_scripts
    return [("%s  %s  %s" % row, "REPORT") for row in dead_scripts.dead_scripts(root)]


# A REPORT pass is a detector bound to its measured reason, and it is printed rather than
# applied. The registry shipped empty while every pass's detector lived in an unported wave-4
# script; this one does not, so the registry has a member and `owf apply` no longer refuses for
# want of a registered pass.
PASSES = [
    Pass(
        token="PASS-DEAD-SCRIPT",
        verdict="REPORT",
        detect=detect_dead_scripts,
        edit=None,
        reason="0.50 precision - 1 true of 2 unique references on odyssey-alive 2026-08-05; "
               "the false one names a real file inside the playwright-mcp server, so rewriting "
               "on this evidence would edit a correct sentence and re-running cannot undo it",
    ),
]


def main(argv):
    execute = "--execute" in argv
    root = _opt(argv, "--root")
    if root is None:
        root = "."

    # AN EMPTY --root IS A CALLER ERROR, NEVER A SILENT RETARGET TO CWD. A shipped
    # `--root "$VAR"` block whose variable is unset expands to `--root ""`;
    # `os.path.abspath("")` is the CWD, which is a real directory, so an is-it-a-directory
    # guard passes and the tool operates on a tree nobody named. THIS MODULE WRITES AND
    # DELETES, so that is the worst of the available failures.
    if not (root or "").strip():
        sys.stderr.write("apply: --root is empty; pass an explicit path.\n")
        return 2
    if not os.path.isdir(root):
        sys.stderr.write("apply: not a directory: %s\n" % root)
        return 2

    if "--run-canary" in argv:
        from owf.audit import canary as canary_module
        timeout = 240
        raw = _opt(argv, "--timeout")
        if raw:
            try:
                timeout = max(30, int(raw))
            except ValueError:
                sys.stderr.write("apply --run-canary: --timeout %r is not seconds\n" % raw)
                return 2
        result = canary_module.run(root, timeout=timeout)
        print("canary   %s" % os.path.abspath(root))
        print("  c1      %s" % result["c1"])
        print("  c2      %s" % result["c2"])
        print("  phase-d %s" % result["phase_d"])
        print("  state   %s" % result["state"])
        control = result.get("control") or {}
        if control and not control.get("ran"):
            print("  control %s" % (control.get("reason") or "did not run"))
        elif result["state"] == "UNAVAILABLE":
            parse = control.get("parse") or {}
            tools = ", ".join(str(tool.get("tool")) + ":" + str(tool.get("status"))
                              for tool in (parse.get("tools") or [])) or "none"
            print("  control tools %s" % tools)
            reply = (parse.get("reply") or "").splitlines()
            print("  control reply %s" % (reply[0][:160] if reply else "(none)"))
        if result.get("treatment") and not result["treatment"].get("ran"):
            print("  treat   %s" % (result["treatment"].get("reason") or "did not run"))
        if result["state"] != "PASS":
            print("run-canary: nothing recorded. A measurement is recorded only when all "
                  "three verdicts are PASS (--record-canary); %s" % result["state"])
            return 0
        if not execute:
            print("run-canary: would record platform-local.md (pass --execute)")
            return 0
        argv = argv + ["--c1-verdict", result["c1"], "--c2-verdict", result["c2"],
                       "--phase-d-verdict", result["phase_d"]]
        return record_canary(root, argv, execute)

    if "--record-canary" in argv:
        return record_canary(root, argv, execute)

    if not PASSES:
        sys.stderr.write(
            "apply: no pass is registered. A detector without a remedy is a flag, and a "
            "flag is not a fix; bind the audit's lint and preflight findings to Pass "
            "declarations first.\n")
        return 2
    apply(root, PASSES, execute, {"measured_on": _opt(argv, "--measured-on")})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
