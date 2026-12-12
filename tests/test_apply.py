#!/usr/bin/env python3
"""The auto-apply contract: display first, reversal before the edit, six preconditions.

The upstream shipped six AUTO preconditions written and none implemented, and every
finding was handed back. These rules hold this port to the mechanism instead of the
prose: display changes nothing, `execute` writes the reversal first, an AUTO pass that
cannot fill a precondition field is refused by name, a REPORT pass is printed and never
applied, a reversal artifact can undo its own run, and the canary recorder is display by
default and byte-identical on a second run.
"""

import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import apply as apply_module  # noqa: E402


def write(root, rel, text):
    path = os.path.join(root, rel)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)
    return path


def read(path):
    with open(path, "r") as handle:
        return handle.read()


def output(callable_, *args, **kwargs):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        result = callable_(*args, **kwargs)
    return result, buf.getvalue()


def sound_pass(token, detect, edit=None, verdict="AUTO", **overrides):
    """A declaration that fills all six preconditions, unless a test removes one."""
    fields = {
        "legality": "MECHANICAL - the planted file either exists or it does not",
        "sacred": "no sacred span; the fixture carries no immutable block",
        "reversal": ".opencode/workforce/reversals/apply-*.json (whole file)",
        "profit": "1 finding removed, measured on the fixture tree",
        "precision": "1.00 - 1 of 1 on the fixture tree, hand-verified",
        "negative_test": "deleting the file makes the detector fire "
                         "(tests/test_apply.py)",
    }
    fields.update(overrides)
    return apply_module.Pass(token=token, verdict=verdict, detect=detect,
                             edit=edit, **fields)


def notes_detector(root):
    if os.path.exists(os.path.join(root, "notes.txt")):
        return [("notes.txt", apply_module.REMOVABLE)]
    return []


def notes_edit(root, rows):
    return [apply_module.make_edit(root, "notes.txt", "two\n",
                                   "fixture rewrite: one line to two")]


class Display(unittest.TestCase):
    """Display mode changes nothing and prints the edit path."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        write(self.root, "notes.txt", "one\n")

    def test_display_prints_the_edit_path_and_changes_nothing(self):
        calls = []
        pass_ = sound_pass("PASS-TEST-WRITE", notes_detector,
                           lambda root, rows: calls.append(root) or notes_edit(root, rows))

        steps = apply_module.plan(self.root, [pass_])
        self.assertEqual(1, len(steps[0]["edits"]))
        self.assertEqual("one\n", read(os.path.join(self.root, "notes.txt")))
        self.assertEqual([], apply_module.reversals_in(self.root))

        result, out = output(apply_module.apply, self.root, [pass_], False)
        self.assertEqual("one\n", read(os.path.join(self.root, "notes.txt")))
        self.assertEqual(0, result["applied"])
        self.assertEqual([], apply_module.reversals_in(self.root))
        self.assertIn("would apply 1", out)
        self.assertIn("~ notes.txt", out)
        self.assertIn("apply with: --execute", out)


class Execute(unittest.TestCase):
    """`execute` writes the reversal first and the edit after."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        write(self.root, "notes.txt", "one\n")

    def test_reversal_exists_before_the_first_byte_changes(self):
        original = apply_module.perform_edit
        seen = {}

        def watching(root, edit):
            seen["artifacts"] = apply_module.reversals_in(root)
            seen["content"] = read(os.path.join(root, edit.path))
            return original(root, edit)

        apply_module.perform_edit = watching
        self.addCleanup(setattr, apply_module, "perform_edit", original)

        pass_ = sound_pass("PASS-TEST-WRITE", notes_detector, notes_edit)
        result, out = output(apply_module.apply, self.root, [pass_], True)

        self.assertEqual(1, result["applied"])
        self.assertEqual(1, len(seen["artifacts"]))
        self.assertEqual("one\n", seen["content"])
        self.assertEqual("two\n", read(os.path.join(self.root, "notes.txt")))
        self.assertIn("- notes.txt", out)
        self.assertIn("reversal: .opencode/workforce/reversals/apply-", out)

        record = apply_module.load_reversal(self.root, result["reversal"])
        self.assertEqual("write", record["edits"][0]["action"])
        self.assertEqual("one\n", record["edits"][0]["before"])


class MissingPrecondition(unittest.TestCase):
    """An AUTO pass missing any of the six is refused with the missing field named."""

    def test_every_missing_field_is_named_and_nothing_is_written(self):
        self.assertEqual(6, len(apply_module.PRECONDITIONS))
        for field in apply_module.PRECONDITIONS:
            root = tempfile.mkdtemp()
            try:
                write(root, "notes.txt", "one\n")
                calls = []
                pass_ = sound_pass(
                    "PASS-TEST-WRITE", notes_detector,
                    lambda r, rows: calls.append(r) or notes_edit(r, rows),
                    **{field: None})

                self.assertEqual((field,), pass_.missing_preconditions())

                result, out = output(apply_module.apply, root, [pass_], True)
                self.assertEqual(0, result["applied"])
                self.assertEqual([], calls)
                self.assertEqual([], apply_module.reversals_in(root))
                self.assertEqual("one\n", read(os.path.join(root, "notes.txt")))
                self.assertIn("REFUSED", out)
                self.assertIn(field, out)
            finally:
                shutil.rmtree(root, True)


class ReportPass(unittest.TestCase):
    """A REPORT pass is printed with its reason and never applied."""

    def test_reason_is_printed_and_no_edit_happens(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        write(root, "notes.txt", "one\n")
        hits = []

        def detect(root_):
            hits.append(root_)
            return [("src/stealth.ts", "REPORT")]

        pass_ = apply_module.Pass(
            token="PASS-DEAD-SCRIPT", verdict="REPORT", detect=detect,
            reason="0.50 - 1 true of 2 unique references on odyssey-alive 2026-08-05",
            edit=None)

        for execute in (False, True):
            result, out = output(apply_module.apply, root, [pass_], execute)
            self.assertEqual(0, result["applied"])
            self.assertEqual(1, result["reported"])
            self.assertIn("1 reported, none applied", out)
            self.assertIn("REPORT because 0.50", out)
        self.assertEqual([], apply_module.reversals_in(root))
        self.assertEqual("one\n", read(os.path.join(root, "notes.txt")))


class ReversalRoundTrip(unittest.TestCase):
    """A reversal artifact round-trips: the edit can be undone."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        write(self.root, "notes.txt", "one\n")
        write(self.root, "gone.txt", "delete me\n")

    def test_revert_restores_a_rewrite_and_a_deletion(self):
        def gone_detector(root):
            if os.path.exists(os.path.join(root, "gone.txt")):
                return [("gone.txt", apply_module.REMOVABLE)]
            return []

        def gone_edit(root, rows):
            return [apply_module.make_edit(root, "gone.txt", detail="residue",
                                           action="delete")]

        passes = [sound_pass("PASS-TEST-WRITE", notes_detector, notes_edit),
                  sound_pass("PASS-TEST-DELETE", gone_detector, gone_edit)]

        result, _out = output(apply_module.apply, self.root, passes, True)
        self.assertEqual(2, result["applied"])
        self.assertEqual("two\n", read(os.path.join(self.root, "notes.txt")))
        self.assertFalse(os.path.exists(os.path.join(self.root, "gone.txt")))
        self.assertEqual(1, len(apply_module.reversals_in(self.root)))

        restored = apply_module.revert(self.root, result["reversal"])
        self.assertEqual(2, restored)
        self.assertEqual("one\n", read(os.path.join(self.root, "notes.txt")))
        self.assertEqual("delete me\n", read(os.path.join(self.root, "gone.txt")))


class CanaryRecord(unittest.TestCase):
    """The canary writer is display-by-default and byte-identical on a second run."""

    ARGV = ["--tier-limit", "2", "--c1", "PASS: D1=has-agent | D2=no-agent",
            "--c2", "PASS: treatment=read | control=read, subagent",
            "--by", "tests/test_apply.py", "--measured-on", "2.4.6"]

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.path = os.path.join(self.root, apply_module.LOCAL_REL)

    def test_display_prints_the_bytes_and_writes_nothing(self):
        code, out = output(apply_module.record_canary, self.root, self.ARGV, False)
        self.assertEqual(0, code)
        self.assertFalse(os.path.exists(self.path))
        self.assertIn("would write", out)
        self.assertIn("MEASURED-ON:  OpenCode 2.4.6", out)
        self.assertIn("TIER-LIMIT:   2", out)
        self.assertIn("D1=has-agent \\| D2=no-agent", out)

    def test_execute_is_byte_identical_on_a_second_run(self):
        first, _out = output(apply_module.record_canary, self.root, self.ARGV, True)
        self.assertEqual(0, first)
        body = read(self.path)
        self.assertIn("| **PASS** |", body)
        self.assertIn("D1=has-agent \\| D2=no-agent", body)
        self.assertEqual("2.4.6", apply_module.recorded_on(body))

        second, _out = output(apply_module.record_canary, self.root, self.ARGV, True)
        self.assertEqual(0, second)
        self.assertEqual(body, read(self.path))

    def test_a_failing_canary_is_refused_rather_than_recorded(self):
        argv = list(self.ARGV)
        argv[argv.index("--c2") + 1] = "FAIL: control IC reported subagent"
        code, _out = output(apply_module.record_canary, self.root, argv, True)
        self.assertEqual(2, code)
        self.assertFalse(os.path.exists(self.path))


class Registry(unittest.TestCase):
    """The registry binds a detector instead of shipping empty.

    The defect the row names: every pass the source ships detects through an unported wave-4
    script, so `owf apply` refused with "no pass is registered" - a flag with no remedy. The
    dead-script detector is the one that did come across, so the registry has a member and the
    refusal is gone.
    """

    def test_the_registry_binds_the_dead_script_pass(self):
        tokens = [item.token for item in apply_module.PASSES]
        self.assertIn("PASS-DEAD-SCRIPT", tokens)
        item = [p for p in apply_module.PASSES if p.token == "PASS-DEAD-SCRIPT"][0]
        self.assertEqual("REPORT", item.verdict)
        self.assertTrue(item.reason, "a REPORT pass owes its measured reason")
        self.assertIsNone(item.edit, "a REPORT pass never edits")

    def test_the_detector_reports_a_dead_script_and_spares_a_live_one(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        write(root, os.path.join(".opencode", "skills", "bad", "SKILL.md"),
              "Run `scripts/gone.sh`.\n")
        write(root, os.path.join(".opencode", "skills", "good", "SKILL.md"),
              "Run `scripts/one.sh`.\n")
        write(root, os.path.join(".opencode", "skills", "good", "scripts", "one.sh"), "x\n")
        rows = apply_module.detect_dead_scripts(root)
        self.assertEqual(1, len(rows), "only the unresolved script is a finding")
        self.assertIn("scripts/gone.sh", rows[0][0])
        self.assertEqual("REPORT", rows[0][1])
        self.assertNotIn("scripts/one.sh", rows[0][0])

    def test_main_no_longer_refuses_for_want_of_a_pass(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        code, out = output(apply_module.main, ["--root", root])
        self.assertEqual(0, code)
        self.assertIn("PASS-DEAD-SCRIPT", out)
        self.assertNotIn("no pass is registered", out)


class PythonFloor(unittest.TestCase):
    """The module runs on python3.6: no f-strings, no 3.7-only subprocess keywords."""

    def test_apply_module_holds_the_floor(self):
        source = read(os.path.join(ROOT, "owf", "audit", "apply.py"))
        parts = source.split('"""')
        code = parts[0] + "".join(parts[2:])   # drop the module docstring
        self.assertIsNone(re.search(r"\bf['\"]", code))
        self.assertNotIn("capture_output=", code)
        self.assertIsNone(re.search(r"\btext\s*=", code))


if __name__ == "__main__":
    unittest.main()
