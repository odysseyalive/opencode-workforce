#!/usr/bin/env python3
"""The task-kind table: seven kinds, the filters that decide what is an ask, and the source
it was read from.

A hand copy of a regex is a silent classification difference. This test regenerates the
table from the pinned Python source and compares it byte for byte. On a machine without the
upstream checkout it still checks the committed table's structure, and says loudly that the
byte comparison did not run.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
TABLE = os.path.join(ROOT, "owf", "data", "task-kinds.json")
sys.path.insert(0, os.path.join(ROOT, "tests"))
import pinned_task_tag  # noqa: E402

EXPECTED = ["history", "world", "behaviour", "judgment", "existence", "incident", "work"]
SENSES = {"sight", "hearing", "taste", "touch"}


def load():
    with open(TABLE, "r") as handle:
        return json.load(handle)


class Structure(unittest.TestCase):
    def setUp(self):
        self.table = load()

    def test_seven_kinds_in_source_order(self):
        self.assertEqual(EXPECTED, [kind["name"] for kind in self.table["kinds"]])

    def test_each_kind_is_complete(self):
        for kind in self.table["kinds"]:
            self.assertTrue(kind["pattern"], "%s has no pattern" % kind["name"])
            self.assertIn(kind["sense"], SENSES, "%s names sense %r" % (kind["name"], kind["sense"]))
            self.assertTrue(kind["why"], "%s has no reason" % kind["name"])
            self.assertEqual("i", kind["flags"], "%s lost its case-insensitive flag" % kind["name"])

    def test_filters_are_present(self):
        for name in ("asking", "injected", "notification"):
            self.assertIn(name, self.table["filters"], "filter %r is missing" % name)
            self.assertTrue(self.table["filters"][name]["pattern"])

    def test_head_and_gates(self):
        self.assertEqual(400, self.table["head"])
        self.assertEqual(["incident", "work"], self.table["head_only"])
        self.assertEqual(["work"], self.table["jury_only"])

    def test_every_pattern_compiles(self):
        for kind in self.table["kinds"]:
            re.compile(kind["pattern"], re.I)
        for block in self.table["filters"].values():
            re.compile(block["pattern"], re.I | (re.S if "s" in block["flags"] else 0))

    def test_source_pin(self):
        self.assertEqual("30a2aa3c", self.table["commit"])
        self.assertRegex(self.table["source_sha256"], r"^[0-9a-f]{64}$")


class MatchesSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = pinned_task_tag.pinned_bytes(load()["source_sha256"])
        if cls.source is None:
            raise unittest.SkipTest("pinned source content is not present")

    def test_source_hash(self):
        digest = hashlib.sha256(self.source).hexdigest()
        self.assertEqual(load()["source_sha256"], digest)

    def test_regeneration_is_byte_identical(self):
        scratch = tempfile.mkdtemp(prefix="owf-kinds-")
        try:
            source = os.path.join(scratch, "wf-task-tag")
            with open(source, "wb") as handle:
                handle.write(self.source)
            out = os.path.join(scratch, "task-kinds.json")
            proc = subprocess.Popen(
                [sys.executable, os.path.join(ROOT, "tools", "extract_task_kinds.py"),
                 "--source", source, "--out", out],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
            _, err = proc.communicate()
            self.assertEqual(0, proc.returncode, err)
            with open(out, "r") as handle:
                regenerated = json.load(handle)
            expected = load()
            # The generated `source` names the output path relative to the tree, so it
            # differs for the scratch copy; every classifier field must match byte for byte.
            expected["source"] = regenerated["source"]
            self.assertEqual(expected, regenerated)
        finally:
            import shutil
            shutil.rmtree(scratch, ignore_errors=True)


class Parity(unittest.TestCase):
    def test_js_classifier_matches_python(self):
        import shutil

        if pinned_task_tag.pinned_bytes(load()["source_sha256"]) is None:
            self.skipTest("pinned source content is not present")
        self.assertIsNotNone(shutil.which("node"), "node is not on PATH")
        proc = subprocess.Popen(
            [sys.executable, os.path.join(ROOT, "tests", "parity_task_kinds.py")],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        out, err = proc.communicate(timeout=120)
        self.assertEqual(0, proc.returncode, out + err)
        self.assertIn("parity: OK", out)


if __name__ == "__main__":
    if pinned_task_tag.pinned_bytes(load()["source_sha256"]) is None:
        sys.stderr.write("test_task_kinds: SKIP the byte comparison; pinned %s not found\n"
                         % pinned_task_tag.SOURCE)
    unittest.main(verbosity=2)
