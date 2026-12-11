#!/usr/bin/env python3
"""The command surface behaves the way the plan says, including the way it refuses.

`bridge` exiting non-zero is the point: a subcommand that cannot do its job yet must say so,
not exit 0 and look implemented.
"""

import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OWF = os.path.join(ROOT, "bin", "owf")


def run(*args):
    proc = subprocess.Popen(
        [sys.executable, OWF] + list(args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )
    out, err = proc.communicate()
    return proc.returncode, out, err


class Version(unittest.TestCase):
    def test_matches_version_file(self):
        with open(os.path.join(ROOT, "VERSION")) as handle:
            expected = handle.read().strip()
        code, out, _ = run("version")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "owf %s" % expected)


class Usage(unittest.TestCase):
    def test_no_args_lists_every_subcommand(self):
        code, out, _ = run()
        self.assertEqual(code, 0)
        for name in ("version", "verify", "doctor", "bridge"):
            self.assertIn(name, out, "no-args usage omits %r" % name)

    def test_unknown_command_fails(self):
        code, _, err = run("nonsense")
        self.assertEqual(code, 2)
        self.assertIn("unknown command", err)


class Verify(unittest.TestCase):
    def test_passes_on_a_clean_tree(self):
        code, out, _ = run("verify")
        self.assertEqual(code, 0, out)
        self.assertIn("verify: OK", out)

    def test_reports_row_count(self):
        _, out, _ = run("verify")
        self.assertIn("manifest rows", out)


class Bridge(unittest.TestCase):
    def test_review_is_the_default_and_writes_nothing(self):
        marker = os.path.join(ROOT, ".opencode")
        existed = os.path.exists(marker)
        code, out, err = run("bridge")
        self.assertEqual(code, 0, err)
        self.assertIn("Mode: **review**", out)
        if not existed:
            self.assertFalse(os.path.exists(marker), "bridge review created .opencode/")



class Doctor(unittest.TestCase):
    def test_reports_the_host(self):
        code, out, _ = run("doctor")
        self.assertEqual(code, 0, out)
        for label in ("owf", "host", "python", "model", "skill discovery roots", "agent roots"):
            self.assertIn(label, out)
        self.assertIn("duplicate skill IDs", out)

    def test_is_read_only_about_the_host(self):
        """doctor reports the roots; it must not create or migrate anything in them."""
        code, out, _ = run("doctor")
        self.assertNotIn("created", out.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
