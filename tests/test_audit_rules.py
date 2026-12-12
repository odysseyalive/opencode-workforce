#!/usr/bin/env python3
"""The mechanism audit's rules, with fixtures.

The defect this test keeps closed: a file-level "carried" hiding a dropped mechanism. The
audit is only worth keeping if a PORTED row with no symbol or no test fails, and if a carried
source file with no mechanism row fails.

Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
AUDIT = os.path.join(ROOT, "tools", "audit_rules.py")


def run(args):
    proc = subprocess.Popen(
        [sys.executable, AUDIT] + args,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    out, err = proc.communicate()
    return proc.returncode, out + err


def write(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


HEADER = "mechanism\tsource\tlines\tport\tsymbol\ttest\tstate\tnote\n"


class AuditRules(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.mkdtemp(prefix="owf-rules-")
        self.inventory = os.path.join(self.temp, "inventory.md")
        write(self.inventory, "no carried rows\n")
        self.tsv = os.path.join(self.temp, "mechanisms.tsv")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp, ignore_errors=True)

    def audit(self, *rows):
        write(self.tsv, HEADER + "".join("\t".join(row) + "\n" for row in rows))
        return run(["--file", self.tsv, "--inventory", self.inventory])

    def test_a_ported_row_with_a_real_symbol_and_test_passes(self):
        code, out = self.audit(["real", "workforce/bin/wf-x", "1-2", "owf/plugin/asks.js",
                                "statusWord", "tests/asks.test.mjs", "PORTED", "why"])
        self.assertEqual(code, 0, out)

    def test_a_ported_row_with_no_port_file_fails(self):
        code, out = self.audit(["ghost", "workforce/bin/wf-x", "1-2", "owf/plugin/nope.js",
                                "x", "tests/asks.test.mjs", "PORTED", "why"])
        self.assertEqual(code, 1)
        self.assertIn("port file missing", out)

    def test_a_ported_row_whose_symbol_is_absent_fails(self):
        code, out = self.audit(["ghost", "workforce/bin/wf-x", "1-2", "owf/plugin/asks.js",
                                "noSuchSymbol", "tests/asks.test.mjs", "PORTED", "why"])
        self.assertEqual(code, 1)
        self.assertIn("not defined", out)

    def test_a_symbol_named_only_in_a_comment_is_not_a_binding(self):
        # `absorb_items` is the source's name, cited in asks.js's comments and never defined
        # there. This is the defect measured on 2026-12-12: three rows named `census`, `run`
        # and `validate`, which the port spells `Census`, `main` and `findings`, and the
        # mention-only check passed every one of them.
        code, out = self.audit(["ghost", "workforce/bin/wf-x", "1-2", "owf/plugin/asks.js",
                                "absorb_items", "tests/asks.test.mjs", "PORTED", "why"])
        self.assertEqual(code, 1)
        self.assertIn("not defined", out)

    def test_a_ported_row_with_no_test_fails(self):
        code, out = self.audit(["ghost", "workforce/bin/wf-x", "1-2", "owf/plugin/asks.js",
                                "statusWord", "-", "PORTED", "why"])
        self.assertEqual(code, 1)
        self.assertIn("PORTED with no test", out)

    def test_an_open_row_with_no_line_range_fails(self):
        code, out = self.audit(["ghost", "workforce/bin/wf-x", "", "-", "-", "-", "OPEN", ""])
        self.assertEqual(code, 1)
        self.assertIn("no source citation", out)

    def test_a_carried_file_with_no_mechanism_row_fails(self):
        write(self.inventory, "| `wf-ghost` | 10 | a thing | CARRIED-runtime -> `plugin/x` |\n")
        code, out = self.audit(["real", "workforce/bin/wf-x", "1-2", "-", "-", "-", "OPEN", ""])
        self.assertEqual(code, 1)
        self.assertIn("workforce/bin/wf-ghost", out)

    def test_an_unknown_state_fails(self):
        code, out = self.audit(["real", "workforce/bin/wf-x", "1-2", "-", "-", "-", "DONE", ""])
        self.assertEqual(code, 1)
        self.assertIn("unknown state", out)

    def test_the_real_manifest_is_clean(self):
        code, out = run([])
        self.assertEqual(code, 0, out)
        self.assertIn("audit_rules: OK", out)


if __name__ == "__main__":
    unittest.main()
