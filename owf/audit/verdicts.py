#!/usr/bin/env python3
"""verdicts - the probe verdict writer: one row per handbook under a run directory.

    python3 -m owf.audit.verdicts            (no CLI; called by `owf hire --probe --record`)

THE DEFECT THIS EXISTS TO PREVENT. `owf hire --probe` ran a handbook cold, printed
"could act", and recorded nothing (`owf/audit/probe.py`, `owf/audit/roster.py:15-16`). The
source's chart reads a probe verdict only from a record workforce already writes: a
`probe-verdicts.tsv` row under a run directory, a closed `.spawn` edge, a
`wf-stamp --released` event, or an EMP Release Record (`org-chart-format.md` § What
`wf-org-chart` writes). A verdict that exists only in a terminal reaches none of them, so
every role charted "not probed" and `owf stamp --released` had nothing to release against.
This module writes two of those four records, and the report a release cites: the
`probe-verdicts.tsv` row, the `.spawn` edge, and `probe-<name>/report.md` (`write_probe`,
2026-12-12). The EMP Release Record and the `wf-stamp --released` event belong to the
surfaces that own them.

WHAT IT WRITES, and why the shape is the source's
-------------------------------------------------
    .opencode/workforce/work/<run-id>/probe-verdicts.tsv
    handbook<TAB>verdict<TAB>reason
    engineering<TAB>PASS<TAB>could act

- The file name and its place under `work/<run-id>/` are the source's reader contract
  (`wf-org-chart` `VERDICT_FILE_RX`, `work/` walk). Anywhere under the run directory is
  read, a Lead's subdirectory included; this writer puts it at the run's root.
- The first cell is the handbook's agent name. `read_table` below is the source's
  `_table_rows` rule, ported, so a row this writer emits is read the way the chart will
  read it: the verdict is the second cell, or the column a header row names `verdict`.
  THE HEADER IS NOT DECORATION. A table laid out `handbook / round / verdict / note` read
  its round as the verdict on a live 33-handbook org and charted 27 of them NOT RELEASED
  (measured 2026-12-04). The header names the column, so a later column can be inserted
  without silently becoming the verdict.
- A later row of one file supersedes an earlier one, so a re-probe appends. The writer
  never rewrites or deletes an earlier row.
- The verdict words are the source's: `PASS`, `FAIL`, `AMBIGUOUS`, `UNAVAILABLE`. The
  probe maps `could act` to `PASS` and every refusal to `FAIL` with its reason.

WHAT IT DOES NOT DO. It does not decide whether the probe passed: the caller judges, and
this module records. It does not write a `wf-stamp --released` event or an EMP record;
those belong to the surfaces that own them. It does not port the chart's side:
`collect_verdicts`, `release_line` and `release_states` are in `owf/audit/release.py`
(authored 2026-12-12), and `write_probe` below writes the records that reader reads.

WHY IT REFUSES rather than guesses:
- a handbook name or a run id that is not one safe path segment is refused, because a
  tab or a slash would either break the table or write outside the run directory;
- a run id with no `YYYYMMDD` in it is refused, because the chart times a table from its
  run id (`_run_start`); an undated run would file a verdict that cannot be ordered;
- an existing table that cannot be read as UTF-8 is refused, not replaced, so a verdict
  nobody can read is not deleted to make room for this one;
- the write goes through `owf/audit/ledger.atomic_write`, so a symlinked `work/` that
  leads outside the project is refused and the old bytes stay.

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import datetime
import os
import re

from owf.audit import ledger as ledger_module

WORK = os.path.join(".opencode", "workforce", "work")
FILE = "probe-verdicts.tsv"
HEADER = ("handbook", "verdict", "reason")
VERDICTS = ("PASS", "FAIL", "AMBIGUOUS", "UNAVAILABLE")
# The chart's own name rule (`org_chart.NAME_RX`); one segment, no tab, no slash.
NAME_RX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
# A run id is one path segment. The chart also needs a date in it to time the table, so a
# run id with no `YYYYMMDD` is refused rather than filed as undated.
RUN_RX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
DATE_RX = re.compile(r"(?<!\d)\d{8}(?!\d)")
REASON_MAX = 200


class Refused(ValueError):
    """A write this module will not make, with the reason a caller can print."""


def new_run_id(now=None):
    """`probe-YYYYMMDDTHHMMSSZ`, UTC: the chart's `_run_start` reads the date back."""
    moment = now or datetime.datetime.now(datetime.timezone.utc)
    return "probe-" + moment.strftime("%Y%m%dT%H%M%SZ")


def run_path(root, run_id):
    """The table's path, with both segments validated. Never creates anything."""
    text = str(run_id or "")
    if not RUN_RX.match(text) or not DATE_RX.search(text):
        raise Refused("run id %r is not one path segment carrying a YYYYMMDD date; the "
                      "chart times a verdict table from its run id" % (run_id,))
    return os.path.join(root, WORK, text, FILE)


def row_text(handbook, verdict, reason=""):
    """One TSV row, with the fields a table cannot hold removed rather than escaped."""
    name = str(handbook or "").strip()
    if not NAME_RX.match(name):
        raise Refused("handbook %r is not an agent name (letters, digits, dot, underscore "
                      "and hyphen; one segment)" % (handbook,))
    word = str(verdict or "").strip().upper()
    if word not in VERDICTS:
        raise Refused("verdict %r is not one of %s" % (verdict, ", ".join(VERDICTS)))
    note = " ".join(str(reason or "").split())
    if len(note) > REASON_MAX:
        note = note[:REASON_MAX - 3].rstrip() + "..."
    return name + "\t" + word + "\t" + (note or "-")


def write_verdict(root, run_id, handbook, verdict, reason=""):
    """Append one row to the run's table, creating it with a header. Returns the path."""
    path = run_path(root, run_id)
    row = row_text(handbook, verdict, reason)
    text = "\t".join(HEADER) + "\n" + row + "\n"
    if os.path.isfile(path):
        try:
            with open(path, "r") as fh:
                prior = fh.read()
        except (OSError, UnicodeDecodeError) as exc:
            raise Refused("%s cannot be read (%s); it is left alone rather than replaced"
                          % (os.path.relpath(path, root), exc))
        if prior.strip():
            text = prior.rstrip("\n") + "\n" + row + "\n"
        else:
            text = "\t".join(HEADER) + "\n" + row + "\n"
    try:
        ledger_module.atomic_write(root, path, text.encode("utf-8"), makedirs=True)
    except OSError as exc:
        raise Refused("%s not written: %s" % (os.path.relpath(path, root),
                                              exc.strerror or exc))
    return path


def probe_tail(root, run_id, handbook):
    """`""`, `"_2"`, `"_3"` ...: the suffix the next probe of this handbook in this run takes.

    The source's Phase B names a re-probe `probe-<name>_2` (`staging.md`), and the chart
    strips a trailing `_<digits>` from a callee. The edge takes the same suffix as the
    report directory, because `release_owner` matches them by name.
    """
    work = os.path.join(root, WORK, str(run_id))
    for number in range(0, 100):
        tail = "" if number == 0 else "_%d" % (number + 1)
        report_dir = os.path.join(work, "probe-" + str(handbook) + tail)
        edge = os.path.join(work, "audit-to-probe-" + str(handbook) + tail + ".spawn")
        if not os.path.exists(report_dir) and not os.path.exists(edge):
            return tail
    raise Refused("100 probes of %r already sit under run %r; refusing a 101st"
                  % (handbook, run_id))


def _stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def write_probe(root, run_id, handbook, verdict, reason, body, opened=None, closed=None):
    """The row, the report and the `.spawn` edge, under one `probe-<name>[_n]` name.

    Three records, because the chart and `owf stamp --released` read different ones: the
    table row is the verdict, the report is the file a release cites, and the edge is what
    proves the report is this handbook's probe (`release_owner`). Writing only the row, as
    this module did until 2026-12-12, left `.spawn` and the release's own check with
    nothing to read.
    """
    row = write_verdict(root, run_id, handbook, verdict, reason)
    tail = probe_tail(root, run_id, handbook)
    name = str(handbook) + tail
    finished = closed or datetime.datetime.now(datetime.timezone.utc)
    started = opened or finished
    report_rel = os.path.join(WORK, str(run_id), "probe-" + name, "report.md")
    report_path = os.path.join(root, report_rel)
    try:
        ledger_module.atomic_write(root, report_path, body.encode("utf-8"), makedirs=True)
    except OSError as exc:
        raise Refused("%s not written: %s" % (os.path.relpath(report_path, root),
                                              exc.strerror or exc))
    edge_rel = os.path.join(WORK, str(run_id), "audit-to-probe-" + name + ".spawn")
    edge_text = ("opened: %s\ncallee: probe-%s\nclosed: %s returned %s\n"
                 % (_stamp(started), name, _stamp(finished), str(verdict).upper()))
    try:
        ledger_module.atomic_write(root, os.path.join(root, edge_rel),
                                   edge_text.encode("utf-8"), makedirs=True)
    except OSError as exc:
        raise Refused("%s not written: %s" % (edge_rel, exc.strerror or exc))
    return {"table": row, "report": report_path, "edge": os.path.join(root, edge_rel)}


def read_table(path):
    """`[(handbook, verdict)]` in file order, by the source's `_table_rows` rule.

    Ported from `wf-org-chart._table_rows` (source 325-345): the verdict is the second
    cell, or the column a header row names `verdict`. A `.tsv` splits on tabs; a `.md`
    reads a markdown table. This is the rule the chart's release half will use; keeping
    it beside the writer is what proves the writer's own rows parse.
    """
    with open(path, "r") as fh:
        text = fh.read()
    is_md = str(path).endswith(".md")
    rows, col = [], 1
    for line in text.splitlines():
        if is_md:
            if not line.lstrip().startswith("|"):
                continue
            cells = line.strip().strip("|").split("|")
        else:
            cells = line.split("\t")
        cells = [c.strip().strip("`*").strip() for c in cells]
        heads = [c.lower() for c in cells]
        if is_md and all(re.match(r"^:?-{3,}:?$", c) for c in cells if c):
            continue          # the rule row of a markdown table, not a verdict
        if "verdict" in heads[1:]:
            col = heads.index("verdict", 1)
            continue
        if len(cells) > col:
            rows.append((cells[0], cells[col]))
    return rows
