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
        for name in ("version", "verify", "doctor", "ledger", "flags", "bridge"):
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


class Ledger(unittest.TestCase):
    def test_reports_a_turn_from_the_plugin_file(self):
        import json
        import shutil
        import tempfile

        root = tempfile.mkdtemp(prefix="owf-ledger-")
        try:
            state = os.path.join(root, ".opencode", "workforce", "ledger")
            os.makedirs(state)
            path = os.path.join(state, "ses_test.jsonl")
            records = [
                {"record": "turn", "sessionID": "ses_test", "turn": 1, "source": "prompt",
                 "agent": "build", "at": "2026-12-11T00:00:00Z",
                 "prompt": {"chars": 12, "sha256": "a" * 64}},
                {"record": "tool", "sessionID": "ses_test", "turn": 1, "tool": "read",
                 "target": "README.md", "senses": ["sight"], "ok": True},
                {"record": "tool", "sessionID": "ses_test", "turn": 1, "tool": "shell",
                 "target": "make test", "senses": ["touch"], "ok": False, "exit": 1},
            ]
            with open(path, "w") as handle:
                for record in records:
                    handle.write(json.dumps(record) + "\n")
            code, out, err = run("ledger", "--root", root)
            self.assertEqual(code, 0, err)
            self.assertIn("sight 1", out)
            self.assertIn("touch 1", out)
            self.assertIn("README.md", out)
            self.assertIn("failures 1", out)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_missing_ledger_is_reported(self):
        import shutil
        import tempfile

        root = tempfile.mkdtemp(prefix="owf-ledger-")
        try:
            code, _, err = run("ledger", "--root", root)
            self.assertEqual(code, 1)
            self.assertIn("no records", err)
        finally:
            shutil.rmtree(root, ignore_errors=True)


class Flags(unittest.TestCase):
    def test_prints_a_flag_and_its_reason(self):
        import json
        import shutil
        import tempfile

        root = tempfile.mkdtemp(prefix="owf-flags-")
        try:
            state = os.path.join(root, ".opencode", "workforce")
            os.makedirs(state)
            path = os.path.join(state, "flags.jsonl")
            record = {
                "v": 1, "at": "2026-12-11T00:00:00Z", "sessionID": "ses_test",
                "turn": 3, "missing": ["hearing"], "kinds": ["history"],
                "counts": {"sight": 2, "hearing": 0, "taste": 0, "touch": 1},
                "reason": "A gate check, not a new request.",
            }
            with open(path, "w") as handle:
                handle.write(json.dumps(record) + "\n")
            code, out, err = run("flags", "--root", root)
            self.assertEqual(code, 0, err)
            self.assertIn("missing hearing", out)
            self.assertIn("kinds history", out)
            self.assertIn("hearing 0", out)
            self.assertIn("A gate check", out)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_no_flags_is_not_an_error(self):
        import shutil
        import tempfile

        root = tempfile.mkdtemp(prefix="owf-flags-")
        try:
            code, out, _ = run("flags", "--root", root)
            self.assertEqual(code, 0)
            self.assertIn("flags: none", out)
        finally:
            shutil.rmtree(root, ignore_errors=True)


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
