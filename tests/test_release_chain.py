#!/usr/bin/env python3
"""The release half's chain: probe records -> chart detail block -> a recorded release.

The defect this pins, from `wf-org-chart` (source 217-232, 2809-2849) and `wf-stamp`'s gap
6: a release was a line someone typed, and every record that could prove it was scattered.
Three surfaces now meet:

  owf hire --probe --record   writes the row, the report and the `.spawn` edge
  owf audit --execute         writes the chart's detail block, `- Release:` included
  owf stamp --released        records the event only an edge that closed PASS vouches for

Before this suite, the audit's chart carried no `- Release:` line at all (`owf chart
--execute` was a second command), no ported surface wrote a `.spawn` edge, and
`record_release` refused with no reader supplied, so `--released` could never record.
"""

import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import cli as cli_module  # noqa: E402
from owf.audit import hire as hire_module  # noqa: E402
from owf.audit import org_chart as org_chart_module  # noqa: E402
from owf.audit import release as release_module  # noqa: E402
from owf.audit import stamp as stamp_module  # noqa: E402
from owf.audit import verdicts as verdicts_module  # noqa: E402

RUN = "probe-20261212T120000Z"


def quiet(fn, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fn(argv)
    return code, out.getvalue(), err.getvalue()


class Chain(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-release-chain-")
        for rel, text in (("src/app.py", "print(1)\n"),
                          ("tests/run.sh", "#!/usr/bin/env bash\nexit 0\n"),
                          ("README.md", "# demo\n")):
            path = os.path.join(self.root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as handle:
                handle.write(text)
        self.addCleanup(shutil.rmtree, self.root, True)

    def audit(self):
        return quiet(cli_module.run, ["--root", self.root, "--execute"])

    def hire(self, slug):
        return quiet(hire_module.run, ["--root", self.root, slug])

    def probe(self, verdict="PASS", run=RUN, name="engineering"):
        return verdicts_module.write_probe(
            self.root, run, name, verdict, "could act", "# probe report\nPASS\n")

    def chart(self):
        with open(os.path.join(self.root, ".opencode/workforce/org-chart.md")) as handle:
            return handle.read()

    def release_lines(self):
        return [line for line in self.chart().splitlines() if "- Release:" in line]

    # -- the writer ---------------------------------------------------------
    def test_the_probe_record_is_three_files_under_one_probe_name(self):
        paths = self.probe()
        rels = sorted(os.path.relpath(path, self.root).replace(os.sep, "/")
                      for path in paths.values())
        self.assertEqual(sorted([
            ".opencode/workforce/work/%s/probe-verdicts.tsv" % RUN,
            ".opencode/workforce/work/%s/probe-engineering/report.md" % RUN,
            ".opencode/workforce/work/%s/audit-to-probe-engineering.spawn" % RUN,
        ]), rels)

    def test_a_second_probe_of_one_handbook_takes_the_next_suffix(self):
        self.probe()
        paths = self.probe()
        self.assertIn("/probe-engineering_2/report.md",
                      paths["report"].replace(os.sep, "/"))
        self.assertIn("/audit-to-probe-engineering_2.spawn",
                      paths["edge"].replace(os.sep, "/"))

    def test_the_edge_reads_back_as_a_pass_verdict(self):
        self.probe()
        evidence = release_module.collect_verdicts(
            self.root, {"engineering"}, [], [])
        events = evidence["engineering"]
        self.assertEqual({"PASS"}, {event["verdict"] for event in events})
        self.assertTrue([event for event in events
                         if event["where"].endswith(".spawn")],
                        "the edge is not read as evidence")

    # -- the ownership check ------------------------------------------------
    def test_an_edge_that_closed_pass_owns_the_report(self):
        paths = self.probe()
        rel = os.path.relpath(paths["report"], self.root)
        self.assertIsNone(release_module.release_owner(self.root, rel, "engineering"))

    def test_an_edge_that_closed_fail_cannot_release(self):
        self.hire("engineering")
        paths = self.probe(verdict="FAIL")
        rel = os.path.relpath(paths["report"], self.root)
        reason = release_module.release_owner(self.root, rel, "engineering")
        self.assertIn("not PASS", reason)

    def test_a_report_with_no_edge_is_nobody_s_probe(self):
        self.hire("engineering")
        paths = self.probe()
        os.unlink(paths["edge"])
        rel = os.path.relpath(paths["report"], self.root)
        reason = release_module.release_owner(self.root, rel, "engineering")
        self.assertIn("no edge", reason)

    def test_two_edges_naming_one_probe_cannot_be_told_apart(self):
        self.hire("engineering")
        paths = self.probe()
        copy = os.path.join(os.path.dirname(paths["edge"]), "audit-to-probe-engineering.b.spawn")
        shutil.copyfile(paths["edge"], copy)
        rel = os.path.relpath(paths["report"], self.root)
        reason = release_module.release_owner(self.root, rel, "engineering")
        self.assertIn("2 edges", reason)

    def test_a_report_outside_a_probe_directory_is_refused(self):
        os.makedirs(os.path.join(self.root, ".opencode/workforce/work",
                                 "run-20261212T120000Z"))
        path = os.path.join(self.root, ".opencode/workforce/work",
                            "run-20261212T120000Z", "report.md")
        with open(path, "w") as handle:
            handle.write("PASS\n")
        reason = release_module.release_owner(
            self.root, os.path.relpath(path, self.root), "engineering")
        self.assertIn("not inside a probe-", reason)

    # -- the line and the detail pass --------------------------------------
    def test_a_pass_edge_makes_the_release_line_pass(self):
        self.probe()
        evidence = release_module.collect_verdicts(self.root, {"engineering"}, [], [])
        emp = {"name": "engineering", "rel": ".opencode/agents/engineering.md",
               "fields": {}}
        line, state = release_module.release_line(emp, evidence, [])
        self.assertEqual("PASS", state)
        self.assertIn("probe PASS", line)

    def test_the_detail_pass_adds_the_release_line_to_a_rendered_chart(self):
        self.assertEqual(0, self.audit()[0])
        self.assertEqual(0, self.hire("engineering")[0])
        self.probe()
        text = self.chart()
        refreshed, _report = org_chart_module.audit_text(self.root, text)
        self.assertIn("- Release:", refreshed)

    # -- the chain ----------------------------------------------------------
    def test_the_audit_writes_the_release_line_into_the_chart(self):
        self.assertEqual(0, self.audit()[0])
        self.assertEqual(0, self.hire("engineering")[0])
        self.probe()
        code, out, err = self.audit()
        self.assertEqual(0, code, err)
        lines = self.release_lines()
        self.assertTrue(lines, "the audit's chart carries no - Release: line")
        self.assertIn("probe PASS", lines[0])

    def test_the_stamp_records_the_release_only_for_the_edge(self):
        self.assertEqual(0, self.audit()[0])
        self.assertEqual(0, self.hire("engineering")[0])
        paths = self.probe()
        rel = os.path.relpath(paths["report"], self.root)
        # A release ends an amendment: write the ledger record `--amended` writes, which is
        # the precondition `release_state` reads (the port's handbooks carry no ORG-RECORD
        # block yet, so that command cannot reach here -- GAP 1, named in stamp.py).
        stamp_module.ledger_append(self.root, [{
            "event": "amended", "file": ".opencode/agents/engineering.md",
            "from": 1, "to": 2, "authority": rel}])
        # record_release takes its arguments plainly; call it the way main() does.
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = stamp_module.record_release(
                self.root, rel, ["engineering"], execute=True,
                check=release_module.release_owner)
        self.assertEqual(0, code, err.getvalue())
        records, bad = stamp_module.ledger_read(self.root)
        self.assertEqual(0, bad)
        released = [r for r in records if r.get("event") == "released"]
        self.assertEqual(1, len(released))
        self.assertIn("engineering", released[0].get("file", ""))

    def test_the_stamp_refuses_a_report_no_edge_vouches_for(self):
        self.assertEqual(0, self.audit()[0])
        self.assertEqual(0, self.hire("engineering")[0])
        paths = self.probe()
        os.unlink(paths["edge"])
        rel = os.path.relpath(paths["report"], self.root)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = stamp_module.record_release(
                self.root, rel, ["engineering"], execute=True,
                check=release_module.release_owner)
        self.assertEqual(2, code)
        self.assertIn("no edge", err.getvalue())
        records, _bad = stamp_module.ledger_read(self.root)
        self.assertEqual([], [r for r in records if r.get("event") == "released"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
