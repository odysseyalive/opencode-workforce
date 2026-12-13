#!/usr/bin/env python3
"""release - read the probe verdicts a handbook has on disk and say its release state.

Ported from `workforce/bin/wf-org-chart` (source 256-582, 776-784) at `9f97ce96`. The
source's defect is kept: a role's release was a one-line claim someone typed, and every
record that could prove it was scattered across four shapes nobody read together. This
module reads the records the tree actually writes:

    probe-verdicts.tsv / .md   under work/<run-id>/ (now written by `owf hire --probe
                               --record`, owf/audit/verdicts.py)
    .spawn edges               closed `returned <VERDICT>` or `verdict=<VERDICT>`, or open
    stamp-ledger `released`    owf stamp --released, after an amendment
    EMP Release Record         personnel/EMP-*.md, one `| Release Record | PASS ... |`

A verdict is an INTERVAL, because the four records time themselves differently: a ledger
event is an instant, a bare date is a whole day somewhere on Earth, and a table row is
written between its run's start and the file's last write. One verdict supersedes another
only when its interval starts after the other's ends. That is the source's rule
(2026-11-29, 744 run dirs) and it is what keeps a later FAIL from being hidden under an
earlier PASS.

WHAT IT REFUSES TO DO. It never resolves disagreeing records toward PASS: two verdicts
that cannot be ordered read NOT RELEASED with the conflict named. An open probe edge is
the latest verdict, never a pass. A bare date is widened by 14 hours each way, so a local
day on any Earth offset can still be ordered.

GAPS, named rather than faked:
  G1. CLOSED 2026-12-12: the chart's detail block writes this line
      (`owf/audit/org_chart.py::transform`), and `audit_text` puts it into the chart the
      audit itself writes. `owf roster` shows the same state.
  G2. EMP Release Records are read only from the simple `| Release Record | ... |` table
      row or a `## Release Record` section line. No ported surface writes an EMP record,
      so an adopted tree is the only place this path fires.
  G3. CLOSED 2026-12-12: `owf hire --probe --record` writes the edge and the report it
      cites (`owf/audit/verdicts.py::write_probe`), so the reader below has records to read
      on a tree this port created.

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import calendar
import datetime
import glob
import os
import re

from owf.audit import stamp as stamp_module
from owf.audit import verdicts as verdicts_module

WORK = os.path.join(".opencode", "workforce", "work")
PERSONNEL = os.path.join(".opencode", "workforce", "personnel")
DAY = 86400
SLACK = 14 * 3600
PENDING = "probe pending"
RELEASE_PREFIX = "- Release:"
NOT_VERIFIED = "not verified by probe: permissions, mode, tools"

VERDICT_FILE_RX = re.compile(r"^probe-verdicts\.(?:tsv|md)$")
CLOSED_RX = re.compile(r"^closed:\s*(\S+)\s+(?:returned\s+|verdict=)(\S.*?)\s*$", re.M)
CALLEE_RX = re.compile(r"^(?:callee:\s*(\S+)|\S+\s+\S+\s+->\s+(\S+))\s*$", re.M)
OPENED_RX = re.compile(r"^opened:\s*(\S+)\s*$", re.M)
CLOSED_ANY_RX = re.compile(r"^closed:", re.M)
PROBE_FORMS = (re.compile(r"^(?:re-?)?probe-(.+?)(?:-r\d+)?$"),
               re.compile(r"^(.+?)-(?:re-?probe|probe|cold-reader)(?:-r?\d+)?$"))
PROBE_SUFFIX_RX = re.compile(r"_\d+$")
TS_RX = re.compile(r"^(\d{4}-\d{2}-\d{2})(T\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(Z|[+-]\d{2}:\d{2})?)?$")
RUN_DATE_RX = re.compile(r"(?<!\d)(\d{4})(\d{2})(\d{2})(?:T(\d{6}|\d{4})Z?)?(?!\d)")
EMP_TABLE_RX = re.compile(r"^\|\s*Release Record\s*\|\s*(.+?)\s*\|\s*$", re.M)
LEAD_VERDICT_RX = re.compile(r"^\**`?(PASS|FAIL|AMBIGUOUS|UNAVAILABLE)\b`?\**")
PLACEHOLDER_RX = re.compile(r"<run-id>|YYYY-MM-DD")
ISO_DATE_RX = re.compile(r"\d{4}-\d{2}-\d{2}")
WAVE_RX = re.compile(r"^(.+)-w\d+$")
CITED_RUN_RX = re.compile(r"work/([A-Za-z0-9][A-Za-z0-9._+-]*)/")
KNOWN_VERDICT_RX = re.compile(r"^(FAIL|AMBIGUOUS|UNAVAILABLE)\b")


def clean(text, limit):
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    return value if len(value) <= limit else value[:limit - 3].rstrip() + "..."


def when(text):
    """`(lo, hi, date)` in epoch seconds for an ISO date or date-time, or None."""
    match = TS_RX.match(text or "")
    if not match:
        return None
    date = match.group(1)
    time_part = match.group(2) or ""
    zone = match.group(3) or ""
    try:
        if time_part:
            body = time_part.split(".")[0]
            if zone and body.endswith(zone):
                body = body[:-len(zone)]
            fmt = "%Y-%m-%dT%H:%M:%S" if body.count(":") == 2 else "%Y-%m-%dT%H:%M"
            moment = datetime.datetime.strptime(date + body, fmt)
            offset = 0
            if zone and zone != "Z":
                sign = 1 if zone[0] == "+" else -1
                offset = sign * (int(zone[1:3]) * 3600 + int(zone[4:6]) * 60)
            stamp = calendar.timegm(moment.timetuple()) - offset
            return stamp, stamp, date
        day = datetime.datetime.strptime(date, "%Y-%m-%d")
        at = calendar.timegm(day.timetuple())
        return at - SLACK, at + DAY + SLACK, date
    except ValueError:
        return None


def run_start(run_id):
    """`(epoch, date)` the run id encodes, or `(0, None)` when it encodes none."""
    match = RUN_DATE_RX.search(run_id)
    if not match:
        return 0.0, None
    date = "%s-%s-%s" % (match.group(1), match.group(2), match.group(3))
    tail = (match.group(4) or "").ljust(6, "0")[:6]
    window = (when("%sT%s:%s:%sZ" % (date, tail[0:2], tail[2:4], tail[4:6]))
              if match.group(4) else when(date))
    if not window:
        return 0.0, None
    return window[0], date


def parent_run(run_id):
    match = WAVE_RX.match(run_id or "")
    return match.group(1) if match else run_id


def run_dirs(work, run):
    """The run's own directory and each of its wave directories, in order."""
    try:
        waves = sorted(d for d in os.listdir(work) if parent_run(d) == run and d != run
                       and not os.path.islink(os.path.join(work, d)))
    except OSError:
        waves = []
    return [os.path.join(work, d) for d in [run] + waves]


def cited_runs(text):
    return {parent_run(r) for r in CITED_RUN_RX.findall(text or "")}


PROBE_EXACT = (re.compile(r"^(?:re-?)?probe-(.+)$"),
               re.compile(r"^(.+?)-(?:re-?probe|probe|cold-reader)$"))


def probe_target(callee, names):
    """The employee a probe name points at, or None. An employee name is never a probe."""
    if callee in names:
        return None
    for rx in PROBE_EXACT:
        match = rx.match(callee)
        if not match:
            continue
        for cand in (match.group(1), PROBE_SUFFIX_RX.sub("", match.group(1))):
            if cand in names:
                return cand
    for rx in PROBE_FORMS:
        match = rx.match(callee)
        if not match:
            continue
        for cand in (match.group(1), PROBE_SUFFIX_RX.sub("", match.group(1))):
            if cand in names:
                return cand
    return None


def _ev(lo, hi, verdict, date, where, runs=(), wrote=None):
    return {"lo": lo, "hi": max(lo, hi), "verdict": verdict, "date": date, "where": where,
            "runs": frozenset(runs), "wrote": lo if wrote is None else wrote}


def _mtime(path):
    try:
        return os.stat(path).st_mtime
    except OSError:
        return None


def _inside(root, path):
    real_root = os.path.realpath(root)
    real = os.path.realpath(path)
    return os.path.commonpath([real_root, real]) == real_root


def close_superseded(out, edges, rows, superseded=None):
    """A later record of an open edge's own run closes it; nothing else does."""
    for name, evs in out.items():
        keep = []
        for event in evs:
            run = next(iter(event["runs"]), None) if event.get("open") else None
            if run and any(
                    not other.get("open") and run in other["runs"]
                    and other["wrote"] >= event["lo"]
                    and (not other.get("table")
                         or rows.get((name, run), 0) >= edges.get((name, run), 0))
                    for other in evs):
                if superseded is not None:
                    superseded.setdefault(name, []).append(event["where"])
                continue
            keep.append(event)
        evs[:] = keep


def release_owner(root, report_rel, name, caller=None):
    """None when the cited report may release `name`, else the reason it may not.

    Ported from `wf-stamp.release_owner` (source 2809-2849). A release recorded against a
    report that no edge vouches for is the claim this project exists to stop: the edge is
    written before the spawn (`staging.md` Phase B) and names the probe's directory as its
    callee. Exactly one edge may name it, it must be this handbook's probe, and the last
    `closed:` line must be PASS.
    """
    real = os.path.realpath(os.path.join(root, report_rel))
    probe_dir = os.path.dirname(real)
    callee = os.path.basename(probe_dir)
    if not re.match(r"^(?:re-?)?probe-", callee):
        return ("%s is not inside a probe-<name>/ directory, so no edge can name it"
                % str(report_rel))
    run_dir = os.path.dirname(probe_dir)
    edges = []
    for dirpath, dirnames, filenames in os.walk(run_dir, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not re.match(r"^(?:re-?)?probe-", d))
        for fn in sorted(filenames):
            path = os.path.join(dirpath, fn)
            if not fn.endswith(".spawn") or os.path.islink(path) or not os.path.isfile(path):
                continue
            try:
                with open(path, "r") as handle:
                    text = handle.read(65536)
            except (OSError, UnicodeDecodeError):
                continue
            hit = CALLEE_RX.search(text)
            edge_callee = ((hit.group(1) or hit.group(2)) if hit
                           else fn[:-6].partition("-to-")[2])
            if edge_callee.split(".")[0] == callee:
                who = re.search(r"^caller:\s*(\S+)\s*$", text, re.M)
                edges.append((os.path.relpath(path, root).replace(os.sep, "/"),
                              who.group(1) if who else fn.partition("-to-")[0],
                              CLOSED_RX.findall(text), edge_callee))
    where = os.path.relpath(run_dir, root).replace(os.sep, "/")
    if not edges:
        return ("no edge under %s names %s as its callee, so the report is no caller's "
                "probe (`staging.md` Phase B: the edge is written before the spawn)"
                % (where, callee))
    if len(edges) > 1:
        return ("%d edges name %s as their callee (%s), so the report cannot be told to be "
                "one caller's" % (len(edges), callee, ", ".join(e[0] for e in edges)))
    rel, who, closed, edge_callee = edges[0]
    names = {t[0] for t in stamp_module.select_targets(root, None)[0]} | {name}
    target = probe_target(edge_callee, names)
    if target != name:
        return "%s is a probe of %s, not of %s" % (rel, target or "no employee", name)
    if caller and who != caller:
        return "%s was written by %s, not by --caller %s" % (rel, who, caller)
    if closed and closed[-1][1] != "PASS":
        return "%s closed `returned %s`, not PASS" % (rel, closed[-1][1])
    return None


def collect_verdicts(root, names, ledger, problems, only_run=None, superseded=None):
    """`{name: [evidence]}` from every record above, for the agents in `names`."""
    out = {name: [] for name in names}
    edges, rows = {}, {}
    work = os.path.join(root, WORK)
    walks = [os.walk(d, followlinks=False)
             for d in (run_dirs(work, only_run) if only_run else [work])]
    for dirpath, dirnames, filenames in (step for walk in walks for step in walk):
        dirnames.sort()
        run_id = os.path.relpath(dirpath, work).split(os.sep)[0]
        run = parent_run(run_id)
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            is_table = VERDICT_FILE_RX.match(name)
            is_edge = name.endswith(".spawn")
            if not (is_table or is_edge) or not os.path.isfile(path):
                continue
            rel = os.path.relpath(path, work).replace(os.sep, "/")
            if not _inside(root, path):
                problems.append("VERDICTS     work/%s resolves outside the project; not read"
                                % rel)
                continue
            try:
                with open(path, "r") as handle:
                    text = handle.read()
            except (OSError, UnicodeDecodeError):
                problems.append("VERDICTS     work/%s could not be read; no verdict "
                                "taken from it" % rel)
                continue
            start, date = run_start(run_id)
            if is_table:
                last = {}
                for name_, verdict in verdicts_module.read_table(path):
                    if name_ in out:
                        last[name_] = verdict
                        rows[(name_, run)] = rows.get((name_, run), 0) + 1
                for name_, verdict in last.items():
                    wrote = _mtime(path) or start
                    event = _ev(start, wrote, verdict, date, "work/%s" % rel, [run], wrote)
                    event["table"] = True
                    out[name_].append(event)
                continue
            hit = CALLEE_RX.search(text)
            callee = (hit.group(1) or hit.group(2)) if hit else name[:-6].partition("-to-")[2]
            target = probe_target(callee or "", out)
            if target:
                edges[(target, run)] = edges.get((target, run), 0) + 1
            closed = CLOSED_RX.findall(text)
            at = when(closed[-1][0]) if closed else None
            if target and at:
                hi = at[1] if at[0] == at[1] else min(at[1], max(at[0], _mtime(path) or at[1]))
                out[target].append(_ev(at[0], hi, closed[-1][1], at[2],
                                       "work/%s" % rel, [run]))
            elif target and not CLOSED_ANY_RX.search(text):
                opened = OPENED_RX.search(text)
                window = when(opened.group(1)) if opened else None
                at_ = window[0] if window and window[0] == window[1] else (_mtime(path) or start)
                event = _ev(at_, at_, PENDING, window[2] if window else date,
                            "work/%s" % rel, [run])
                event["open"] = True
                out[target].append(event)
    prefix = WORK.replace(os.sep, "/") + "/"
    for record in ledger:
        name = os.path.splitext(os.path.basename(record.get("file", "")))[0]
        at = when(str(record.get("at", "")))
        auth = str(record.get("authority") or "")
        head, sep, _ = auth[len(prefix):].partition("/") if auth.startswith(prefix) else ("", "", "")
        runs = {parent_run(head)} if head and sep else set()
        if only_run and only_run not in runs:
            continue
        if record.get("event") == "released" and name in out and at:
            out[name].append(_ev(at[0], at[1], "PASS", at[2],
                                 "`owf stamp --released` %s" % record.get("authority"), runs))
    for path in sorted(glob.glob(os.path.join(root, PERSONNEL, "EMP-*.md"))):
        name = os.path.basename(path)[4:-3]
        if name not in out or not _inside(root, path):
            continue
        try:
            with open(path, "r") as handle:
                text = handle.read()
        except (OSError, UnicodeDecodeError):
            problems.append("VERDICTS     %s could not be read; no verdict taken from it"
                            % os.path.relpath(path, root))
            continue
        section = stamp_module.section(text, "## Release Record") or ""
        line = EMP_TABLE_RX.search(text)
        if not line:
            line = re.search(r"(?m)^\s*\**`?(PASS|FAIL|AMBIGUOUS|UNAVAILABLE)\b.*$", section)
        lead = LEAD_VERDICT_RX.match(line.group(1)) if line else None
        if not lead or PLACEHOLDER_RX.search(line.group(1)):
            continue
        runs = cited_runs(line.group(1))
        if only_run and only_run not in runs:
            continue
        dates = ISO_DATE_RX.findall(line.group(1))
        run = RUN_DATE_RX.search(line.group(1))
        date = (dates[-1] if dates else
                "%s-%s-%s" % (run.group(1), run.group(2), run.group(3)) if run else
                (ISO_DATE_RX.findall(os.path.basename(path)) or [None])[0])
        window = when(date)
        if window:
            out[name].append(_ev(window[0], window[1], lead.group(1), date,
                                 "`%s`" % os.path.relpath(path, root).replace(os.sep, "/"),
                                 runs, _mtime(path) or window[0]))
    close_superseded(out, edges, rows, superseded)
    return out


def latest_verdicts(events):
    """The verdicts nothing supersedes: one supersedes another only when it starts after
    the other ends."""
    return [e for e in events if not any(o["lo"] > e["hi"] for o in events)]


def kind(verdict):
    if verdict == "PASS":
        return "PASS"
    return "UNAVAILABLE" if verdict.startswith("UNAVAILABLE") else "NOT"


def at_text(event):
    return "%s (%s)" % (event["date"] or "undated", clean(event["where"], 120))


def shown(event):
    verdict = clean(event["verdict"], 120)
    if kind(event["verdict"]) == "NOT" and not KNOWN_VERDICT_RX.match(event["verdict"]):
        verdict = "unrecognized verdict `%s`" % verdict
    return "%s %s" % (verdict, at_text(event))


def release_line(emp, evidence, ledger):
    """`(line, state)`: PASS | NOT-RELEASED | NOT-PROBED | UNRELEASED | ADOPTED."""
    if emp["fields"] is None:
        return RELEASE_PREFIX + " not probed (pre-existing)", "ADOPTED"
    amended = stamp_module.release_state(ledger, emp["rel"])
    if amended:
        return ("%s UNRELEASED - amended under `%s` at %s, and no re-probe PASS is recorded "
                "(`owf stamp --released`)"
                % (RELEASE_PREFIX, clean(amended.get("authority"), 120),
                   clean(amended.get("at"), 20))), "UNRELEASED"
    events = evidence.get(emp["name"]) or []
    if not events:
        return RELEASE_PREFIX + " not probed - no verdict on disk", "NOT-PROBED"
    latest = latest_verdicts(events)
    kinds = {kind(e["verdict"]) for e in latest}
    newest = max(latest, key=lambda e: (e["hi"], e["lo"]))
    still_out = [e for e in latest if e.get("open")]
    if still_out:
        return ("%s probe pending - %s has no `closed:` line, so its verdict is not yet "
                "read" % (RELEASE_PREFIX, clean(still_out[-1]["where"], 120))), "NOT-RELEASED"
    if kinds == {"PASS"}:
        return "%s probe PASS %s · %s" % (RELEASE_PREFIX, at_text(newest), NOT_VERIFIED), "PASS"
    if len({e["verdict"] for e in latest}) > 1:
        parts = "; ".join(shown(e) for e in sorted(latest, key=lambda e: -e["hi"])[:3])
        return ("%s NOT RELEASED - verdicts that cannot be ordered disagree: %s"
                % (RELEASE_PREFIX, parts)), "NOT-RELEASED"
    if kinds == {"UNAVAILABLE"}:
        return "%s not probed - probe %s" % (RELEASE_PREFIX, shown(newest)), "NOT-PROBED"
    return "%s NOT RELEASED - probe %s" % (RELEASE_PREFIX, shown(newest)), "NOT-RELEASED"


def release_states(root, problems, emps=None, ledger=None):
    """`{name: (line, state)}` for each readable agent file."""
    if emps is None:
        from owf.audit import org_chart
        emps = org_chart.employees(root, problems)
    records = ledger
    if records is None:
        records, bad = stamp_module.ledger_read(root)
        if bad:
            problems.append("LEDGER       %d unreadable line(s) in the stamp ledger; not "
                            "taken as evidence" % bad)
    evidence = collect_verdicts(root, {e["name"] for e in emps}, records, problems)
    return {e["name"]: release_line(e, evidence, records)
            for e in emps if e["body"] is not None}
