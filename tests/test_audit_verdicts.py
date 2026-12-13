#!/usr/bin/env python3
"""The probe verdict writer: one `probe-verdicts.tsv` row the org chart can read.

The writer exists because a probe verdict printed to a terminal reached no record the
chart reads, so every role charted "not probed". These tests hold the four things that
make the row usable: its place and name, its two segments (handbook, verdict), the
source's own column rule, and a refusal that leaves a table it cannot read alone. No
model call and no host: the probe's own wiring is exercised in `test_audit_probe.py`.
"""

import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import verdicts  # noqa: E402

# The source's run-id time reader (`wf-org-chart.RUN_DATE_RX`), copied so the writer's
# generated id is proven parseable by the rule the chart will use.
RUN_DATE_RX = re.compile(r"(?<!\d)(\d{4})(\d{2})(\d{2})(?:T(\d{6}|\d{4})Z?)?(?!\d)")


class Table(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-verdicts-")
        self.run_id = "probe-20261212T162500Z"

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def table(self, run_id=None):
        return verdicts.run_path(self.root, run_id or self.run_id)

    def test_a_verdict_lands_where_the_chart_walks(self):
        path = verdicts.write_verdict(
            self.root, self.run_id, "engineering", "PASS", "could act")
        rel = os.path.relpath(path, self.root).replace(os.sep, "/")
        self.assertEqual(".opencode/workforce/work/%s/probe-verdicts.tsv" % self.run_id, rel)
        with open(path, "r") as fh:
            lines = fh.read().splitlines()
        self.assertEqual(["handbook", "verdict", "reason"], lines[0].split("\t"))
        self.assertEqual(["engineering", "PASS", "could act"], lines[1].split("\t"))

    def test_the_table_reads_back_as_the_source_reads_it(self):
        verdicts.write_verdict(self.root, self.run_id, "engineering", "PASS")
        self.assertEqual([("engineering", "PASS")], verdicts.read_table(self.table()))

    def test_a_re_probe_appends_and_the_later_row_wins(self):
        verdicts.write_verdict(self.root, self.run_id, "engineering", "FAIL", "no call")
        verdicts.write_verdict(self.root, self.run_id, "engineering", "PASS", "could act")
        rows = verdicts.read_table(self.table())
        self.assertEqual([("engineering", "FAIL"), ("engineering", "PASS")], rows)
        latest = {}
        for name, word in rows:
            latest[name] = word
        self.assertEqual({"engineering": "PASS"}, latest)

    def test_a_fail_carries_its_reason_on_one_line(self):
        path = verdicts.write_verdict(
            self.root, self.run_id, "engineering", "FAIL", "no tool call;\nasked a question")
        self.assertEqual([("engineering", "FAIL")], verdicts.read_table(path))
        with open(path, "r") as fh:
            row = fh.read().splitlines()[1]
        self.assertEqual("engineering\tFAIL\tno tool call; asked a question", row)

    def test_a_long_reason_is_cut_not_wrapped(self):
        path = verdicts.write_verdict(
            self.root, self.run_id, "engineering", "FAIL", "x" * 500)
        self.assertEqual([("engineering", "FAIL")], verdicts.read_table(path))
        with open(path, "r") as fh:
            cell = fh.read().splitlines()[1].split("\t")[2]
        self.assertEqual(verdicts.REASON_MAX, len(cell))
        self.assertTrue(cell.endswith("..."))

    def test_the_generated_run_id_is_dated_for_the_chart(self):
        rid = verdicts.new_run_id()
        self.assertRegex(rid, r"^probe-[0-9]{8}T[0-9]{6}Z$")
        self.assertIsNotNone(RUN_DATE_RX.search(rid))

    def test_an_existing_table_is_never_replaced(self):
        path = self.table()
        os.makedirs(os.path.dirname(path))
        with open(path, "wb") as fh:
            fh.write(b"engineering\tPASS\tcaf\xe9\n")   # not UTF-8
        with self.assertRaises(verdicts.Refused):
            verdicts.write_verdict(self.root, self.run_id, "engineering", "FAIL")
        with open(path, "rb") as fh:
            self.assertEqual(b"engineering\tPASS\tcaf\xe9\n", fh.read())

    def test_a_table_under_a_symlinked_work_dir_is_refused(self):
        outside = tempfile.mkdtemp(prefix="owf-verdicts-outside-")
        try:
            os.makedirs(os.path.join(self.root, ".opencode", "workforce"))
            os.symlink(outside, os.path.join(self.root, ".opencode", "workforce", "work"))
            with self.assertRaises(verdicts.Refused):
                verdicts.write_verdict(self.root, self.run_id, "engineering", "PASS")
            self.assertFalse(os.path.exists(os.path.join(outside, self.run_id)))
        finally:
            shutil.rmtree(outside, ignore_errors=True)


class Refusals(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-verdicts-")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_a_run_id_that_is_not_one_dated_segment_is_refused(self):
        for bad in ("../escape", "audit", "probe-2026", "probe/../../x", ""):
            with self.assertRaises(verdicts.Refused):
                verdicts.write_verdict(self.root, bad, "engineering", "PASS")

    def test_a_handbook_that_is_not_a_name_is_refused(self):
        for bad in ("a\tb", "../x", "", "has space", "x" * 65):
            with self.assertRaises(verdicts.Refused):
                verdicts.write_verdict(self.root, "probe-20261212T162500Z", bad, "PASS")

    def test_a_verdict_outside_the_source_set_is_refused(self):
        for bad in ("yes", "ok", "PASS (pending)", ""):
            with self.assertRaises(verdicts.Refused):
                verdicts.write_verdict(
                    self.root, "probe-20261212T162500Z", "engineering", bad)


class Reader(unittest.TestCase):
    """The source's `_table_rows` rule, proven from the shapes it was written for."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="owf-verdicts-read-")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w") as fh:
            fh.write(text)
        return path

    def test_a_headerless_two_cell_table_is_read(self):
        path = self.write("probe-verdicts.tsv", "engineering\tPASS\nwriter\tFAIL\n")
        self.assertEqual([("engineering", "PASS"), ("writer", "FAIL")],
                         verdicts.read_table(path))

    def test_the_verdict_column_is_the_one_the_header_names(self):
        path = self.write(
            "probe-verdicts.tsv",
            "handbook\tround\tverdict\tnote\nengineering\t2\tFAIL\tno run\n")
        self.assertEqual([("engineering", "FAIL")], verdicts.read_table(path))

    def test_a_markdown_table_is_read(self):
        path = self.write(
            "probe-verdicts.md",
            "| handbook | verdict |\n|---|---|\n| engineering | PASS |\n")
        # The separator row has no data under the verdict column; it is skipped by length.
        self.assertEqual([("engineering", "PASS")], verdicts.read_table(path))


if __name__ == "__main__":
    unittest.main(verbosity=2)
