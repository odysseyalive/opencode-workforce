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


def run(*args, env=None):
    proc = subprocess.Popen(
        [sys.executable, OWF] + list(args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        env=env,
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
        for name in ("version", "verify", "update", "doctor", "ledger", "flags", "jury",
                     "bridge"):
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


class Jury(unittest.TestCase):
    RECORD = {
        "v": 1, "record": "verdict", "at": "2026-12-11T00:00:00Z",
        "sessionID": "ses_test", "turn": 3, "agent": "build",
        "docket": ["hearing"], "trips": [], "seats": ["hearing"],
        "sampled": False,
        "verdict": {"ok": "no", "reason": "the record was never read.",
                    "notes": "looked twice"},
        "exit": 0, "ms": 1200, "promptChars": 453, "diagnostic": "",
    }

    def write(self, records):
        import json
        import shutil
        import tempfile

        root = tempfile.mkdtemp(prefix="owf-jury-")
        state = os.path.join(root, ".opencode", "workforce", "jury")
        os.makedirs(state)
        path = os.path.join(state, "ses_test.jsonl")
        with open(path, "w") as handle:
            for record in records:
                handle.write(json.dumps(record) + "\n")
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def test_prints_the_last_verdict_and_its_reason(self):
        root = self.write([self.RECORD])
        code, out, err = run("jury", "--last", "--root", root)
        self.assertEqual(code, 0, err)
        self.assertIn("turn 3", out)
        self.assertIn("seats hearing", out)
        self.assertIn("ok: no", out)
        self.assertIn("reason: the record was never read.", out)
        self.assertIn("notes: looked twice", out)

    def test_prints_only_the_last_turn(self):
        earlier = dict(self.RECORD)
        earlier["turn"] = 2
        earlier["verdict"] = {"ok": "yes", "reason": "an earlier pass.", "notes": "none"}
        root = self.write([earlier, self.RECORD])
        code, out, _ = run("jury", "--last", "--root", root)
        self.assertEqual(code, 0)
        self.assertIn("turn 3", out)
        self.assertNotIn("turn 2", out)
        self.assertNotIn("an earlier pass", out)

    def test_json_carries_the_record(self):
        import json
        root = self.write([self.RECORD])
        code, out, _ = run("jury", "--last", "--root", root, "--json")
        self.assertEqual(code, 0)
        records = json.loads(out)
        self.assertEqual(records[0]["verdict"]["ok"], "no")
        self.assertEqual(records[0]["seats"], ["hearing"])

    def test_missing_verdicts_is_reported(self):
        import shutil
        import tempfile
        root = tempfile.mkdtemp(prefix="owf-jury-")
        try:
            code, _, err = run("jury", "--last", "--root", root)
            self.assertEqual(code, 1)
            self.assertIn("no verdicts", err)
        finally:
            shutil.rmtree(root, ignore_errors=True)


class Issues(unittest.TestCase):
    LEDGER = {
        "version": 1, "sessionID": "ses_test", "project": "/tmp/p",
        "updated": "2026-12-11T00:00:02Z",
        "issues": [
            {"id": "i1", "sha256": "a" * 64, "chars": 40, "openedTurn": 1,
             "lastTurn": 2, "kinds": ["existence"], "senses": ["taste"],
             "state": "open",
             "items": [{"ask": "open taste", "channel": "taste", "state": "open",
                        "addedTurn": 1, "doneAt": None}]},
            {"id": "i2", "sha256": "b" * 64, "chars": 20, "openedTurn": 2,
             "lastTurn": 2, "kinds": ["work"], "senses": ["touch"],
             "state": "done", "items": []},
        ],
    }

    def write(self):
        import json
        import shutil
        import tempfile

        root = tempfile.mkdtemp(prefix="owf-issues-")
        state = os.path.join(root, ".opencode", "workforce", "issues")
        os.makedirs(state)
        with open(os.path.join(state, "ses_test.json"), "w") as handle:
            json.dump(self.LEDGER, handle)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def test_prints_each_open_issue_and_what_it_owes(self):
        root = self.write()
        state = os.path.join(root, ".opencode", "workforce", "issues")
        with open(os.path.join(state, ".12.1.ses_test.json"), "w") as handle:
            handle.write('{"sessionID": "left-over", "issues": []}')
        code, out, err = run("issues", "--root", root)
        self.assertNotIn("left-over", out)
        self.assertEqual(code, 0, err)
        self.assertIn("ses_test (2 issue(s), 1 open)", out)
        self.assertIn("i1  turn 2  kinds existence  senses taste", out)
        self.assertIn("owes: open taste", out)
        self.assertNotIn("i2", out)

    def test_the_prompt_words_are_never_in_the_file(self):
        root = self.write()
        code, out, _ = run("issues", "--root", root, "--json")
        self.assertEqual(code, 0)
        self.assertNotIn("prompt", out.lower())

    def test_one_session_can_be_selected(self):
        root = self.write()
        code, out, _ = run("issues", "--root", root, "--session", "ses_test")
        self.assertEqual(code, 0)
        self.assertIn("ses_test", out)

    def test_no_record_is_not_an_error(self):
        import shutil
        import tempfile

        root = tempfile.mkdtemp(prefix="owf-issues-empty-")
        try:
            code, out, err = run("issues", "--root", root)
            self.assertEqual(code, 0, err)
            self.assertIn("issues: none", out)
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

    def test_reports_the_active_state_model(self):
        import json
        import shutil
        import tempfile

        state = tempfile.mkdtemp(prefix="owf-doctor-state-")
        config = tempfile.mkdtemp(prefix="owf-doctor-config-")
        try:
            os.makedirs(os.path.join(state, "opencode"))
            with open(os.path.join(state, "opencode", "model.json"), "w") as handle:
                json.dump({"recent": [{"providerID": "p", "modelID": "m"}],
                           "variant": {}}, handle)
            env = dict(os.environ)
            env.pop("OWF_MODEL", None)
            env["XDG_STATE_HOME"] = state
            env["XDG_CONFIG_HOME"] = config
            code, out, err = run("doctor", env=env)
            self.assertEqual(code, 0, err)
            self.assertIn("model      p/m", out)
        finally:
            shutil.rmtree(state, ignore_errors=True)
            shutil.rmtree(config, ignore_errors=True)

    def test_reports_session_default_with_empty_state_and_config(self):
        import shutil
        import tempfile

        state = tempfile.mkdtemp(prefix="owf-doctor-state-")
        config = tempfile.mkdtemp(prefix="owf-doctor-config-")
        try:
            env = dict(os.environ)
            env.pop("OWF_MODEL", None)
            env["XDG_STATE_HOME"] = state
            env["XDG_CONFIG_HOME"] = config
            code, out, err = run("doctor", env=env)
            self.assertEqual(code, 0, err)
            self.assertIn("model      session default", out)
        finally:
            shutil.rmtree(state, ignore_errors=True)
            shutil.rmtree(config, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
