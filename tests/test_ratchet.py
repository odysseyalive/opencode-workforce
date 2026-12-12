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

from owf.audit import dead_scripts  # noqa: E402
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


class DeadScripts(unittest.TestCase):
    """The ported `wf-remainder.dead_scripts`, bound under the source's own pass token.

    The defect: a SKILL.md tells its reader to run `scripts/x.sh` after the file is renamed,
    and the instruction still reads as a live command. Each filter below is a false positive
    the source already paid for, so each gets its own case rather than one happy path.
    """

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-dead-")
        self.addCleanup(shutil.rmtree, self.root, True)

    def skill(self, name, body, files=()):
        base = os.path.join(self.root, ".opencode", "skills", name)
        write(os.path.join(base, "SKILL.md"), body)
        for rel in files:
            write(os.path.join(base, rel), "x\n")

    def test_a_resolving_script_is_not_a_finding(self):
        self.skill("ok", "Run `scripts/one.sh`.\n", ["scripts/one.sh"])
        self.assertEqual([], dead_scripts.dead_scripts(self.root))

    def test_a_missing_script_is_unresolved(self):
        self.skill("bad", "Run `scripts/gone.sh`.\n")
        skill_md = os.path.join(".opencode", "skills", "bad", "SKILL.md")
        self.assertEqual([(skill_md, "scripts/gone.sh", "UNRESOLVED")],
                         dead_scripts.dead_scripts(self.root))

    def test_a_bare_filename_is_a_mention_not_a_path(self):
        self.skill("mentions", "Pass `ping.sh` to the helper.\n")
        self.assertEqual([], dead_scripts.dead_scripts(self.root))

    def test_a_script_moved_elsewhere_is_misrouted_and_names_where(self):
        self.skill("moved", "Run `scripts/forge.sh`.\n")
        write(os.path.join(self.root, "tools", "forge.sh"), "x\n")
        rows = dead_scripts.dead_scripts(self.root)
        self.assertEqual(1, len(rows))
        self.assertEqual("scripts/forge.sh", rows[0][1])
        self.assertTrue(rows[0][2].startswith("MISROUTED  -> "))
        self.assertIn(os.path.join("tools", "forge.sh"), rows[0][2])

    def test_a_bin_row_is_maintainer_only_when_asked_for(self):
        self.skill("maintainer", "Run `bin/tool.py`.\n")
        self.assertEqual([], dead_scripts.dead_scripts(self.root))
        rows = dead_scripts.dead_scripts(self.root, include_maintainer=True)
        self.assertEqual("MAINTAINER", rows[0][2])

    def test_the_claude_root_is_scanned_while_discovery_can_be_on(self):
        base = os.path.join(self.root, ".claude", "skills", "claude-side")
        write(os.path.join(base, "SKILL.md"), "Run `scripts/gone.sh`.\n")
        rows = dead_scripts.dead_scripts(self.root)
        self.assertEqual(1, len(rows))
        self.assertEqual(os.path.join(".claude", "skills", "claude-side", "SKILL.md"),
                         rows[0][0])

    def test_ratchet_reports_the_row_under_the_source_token(self):
        self.skill("bad", "Run `scripts/gone.sh`.\n")
        found = ratchet.findings(self.root)
        self.assertIn(("PASS-DEAD-SCRIPT",
                       os.path.join(".opencode", "skills", "bad", "SKILL.md"),
                       "scripts/gone.sh", "UNRESOLVED"), found)
        self.assertIn("PASS-DEAD-SCRIPT", ratchet.KNOWN,
                      "a finding under an unknown token would read as INHERITED forever")

    def test_the_finding_is_a_regression_against_a_baseline_without_it(self):
        self.assertEqual(ratchet.run(["--root", self.root, "--capture"]), 0)
        self.skill("bad", "Run `scripts/gone.sh`.\n")
        import io
        saved = sys.stdout
        sys.stdout = io.StringIO()
        try:
            code = ratchet.run(["--root", self.root])
            out = sys.stdout.getvalue()
        finally:
            sys.stdout = saved
        self.assertEqual(1, code)
        self.assertIn("REGRESSION", out)
        self.assertIn("scripts/gone.sh", out)


if __name__ == "__main__":
    unittest.main()
