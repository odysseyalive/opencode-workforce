#!/usr/bin/env python3
"""The ratchet's four verdicts, its baseline round-trip, and its exit code.

The source's defect: a count cannot tell "fixed one, introduced one" from "nothing changed",
and a capture that hardcodes OPEN/empty silently destroys the state/why a human wrote.
"""

import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import ratchet  # noqa: E402


def write(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


class Verdicts(unittest.TestCase):

    def test_the_four_verdicts(self):
        then = [("PASS-A", "x", "1"), ("PASS-A", "y", "2")]
        found = [("PASS-A", "y", "2", "REPORT"), ("PASS-B", "z", "3", "REPORT")]
        result = ratchet.verdicts(["PASS-A"], then, found)
        self.assertEqual(result["improved"], {("PASS-A", "x", "1")})
        self.assertEqual(result["carried"], {("PASS-A", "y", "2")})
        self.assertEqual(result["inherited"], {("PASS-B", "z", "3")})
        self.assertEqual(result["regressed"], set())

    def test_a_new_finding_under_a_known_pass_is_a_regression(self):
        found = [("PASS-A", "x", "1", "REPORT")]
        result = ratchet.verdicts(["PASS-A"], [], found)
        self.assertEqual(result["regressed"], {("PASS-A", "x", "1")})
        result = ratchet.verdicts([], [], found)
        self.assertEqual(result["inherited"], {("PASS-A", "x", "1")})


class Baseline(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-ratchet-")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_capture_round_trips_a_state_and_a_why_with_a_pipe(self):
        path = ratchet.capture(self.root, [("PASS-A", "x", "1", "REPORT")])
        text = open(path).read()
        text = text.replace("| OPEN | |", "| ACCEPTED | cite `a \\| b` |")
        write(path, text)
        self.assertEqual(ratchet.annotations(text)[("PASS-A", "x", "1")],
                         ("ACCEPTED", "cite `a | b`"))
        ratchet.capture(self.root, [("PASS-A", "x", "1", "REPORT")])
        again = open(path).read()
        self.assertIn("ACCEPTED", again)
        self.assertIn("a \\| b", again)

    def test_a_fixed_finding_drops_and_a_new_one_is_written_open(self):
        ratchet.capture(self.root, [("PASS-A", "x", "1", "REPORT")])
        path = os.path.join(self.root, ratchet.BASELINE)
        text = open(path).read().replace("| OPEN | |", "| ACCEPTED | why |")
        write(path, text)
        ratchet.capture(self.root, [("PASS-A", "y", "2", "REPORT")])
        again = open(path).read()
        self.assertNotIn("`x`", again)
        self.assertIn("`y`", again)
        self.assertIn("| OPEN | |", again)

    def test_a_missing_baseline_is_no_baseline_not_a_pass(self):
        self.assertEqual(ratchet.load_baseline(self.root), (None, []))


class Cli(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-ratchet-cli-")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_a_first_run_says_there_is_no_baseline(self):
        import io
        saved = sys.stdout
        sys.stdout = io.StringIO()
        try:
            code = ratchet.run(["--root", self.root])
            out = sys.stdout.getvalue()
        finally:
            sys.stdout = saved
        self.assertEqual(code, 0)
        self.assertIn("NO BASELINE", out)

    def test_a_capture_then_a_new_finding_exits_1(self):
        self.assertEqual(ratchet.run(["--root", self.root, "--capture"]), 0)
        write(os.path.join(self.root, "opencode.json"), "{not json")
        import io
        saved = sys.stdout
        sys.stdout = io.StringIO()
        try:
            code = ratchet.run(["--root", self.root])
            out = sys.stdout.getvalue()
        finally:
            sys.stdout = saved
        self.assertEqual(code, 1)
        self.assertIn("REGRESSION", out)


if __name__ == "__main__":
    unittest.main()
