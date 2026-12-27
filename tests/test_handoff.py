#!/usr/bin/env python3
"""owf handoff: the entries of a handoff become rows, one per thing.

The defect: a picked-up handoff showed as one line, its bundled bullets as one row each, and its
stopped jobs not at all, because the splitting was left to whoever read the prose.
Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "handoff-bundled")
sys.path.insert(0, ROOT)

from owf.audit import handoff  # noqa: E402


class Handoff(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="owf-handoff-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.folder = os.path.join(self.tmp, "jobs", "handoff-1")
        shutil.copytree(FIXTURE, self.folder)
        for name in ("asks", "issues"):
            os.makedirs(os.path.join(self.tmp, name))
        self.asks = os.path.join(self.tmp, "asks", "ses_a.i1.json")
        self.put(self.asks, {"version": 1, "issue": "i1", "title": "", "items": [],
                             "carried": [{"issue": "i0", "ask": "an old row", "status": "open"}]})

    def put(self, path, data):
        with open(path, "w") as handle:
            json.dump(data, handle)

    def get(self, path):
        with open(path) as handle:
            return json.load(handle)

    def owf(self, *args):
        proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "bin", "owf"), "handoff"]
                                + list(args), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, universal_newlines=True)
        out, err = proc.communicate()
        return proc.returncode, out, err

    def edit(self, change):
        path = os.path.join(self.folder, "items.json")
        data = self.get(path)
        change(data)
        self.put(path, data)

    def load(self, *more):
        return self.owf("load", self.folder, "--asks", self.asks, *more)

    def test_every_entry_is_a_row_and_none_comes_before_what_it_waits_on(self):
        code, _, err = self.load()
        self.assertEqual(0, code, err)
        rows = self.get(self.asks)["items"]
        self.assertEqual(7, len(rows))
        self.assertEqual("handoff-1#pick-region", rows[-1]["from"])
        self.assertEqual(["blocked"], [r["status"] for r in rows if r["ask"].startswith("Decide")])
        self.assertEqual(2, sum(r["ask"].startswith("Resume") for r in rows))

    def test_a_second_load_adds_nothing_even_for_a_finished_row(self):
        self.load()
        data = self.get(self.asks)
        done = data["items"].pop(0)     # the plugin drops a finished row from the file
        self.put(self.asks, data)
        self.put(os.path.join(self.tmp, "issues", "ses_a.json"),
                 {"issues": [{"id": "i1", "items": [dict(done, status="done")]}]})
        self.assertIn("0 row(s) added, 7 already there", self.load()[1])

    def test_a_row_it_replaces_is_closed(self):
        self.edit(lambda d: d["items"][3].update(
            replaces=[{"session": "ses_a", "issue": "i0", "ask": "an old row"}]))
        self.load()
        self.assertEqual("superseded", self.get(self.asks)["carried"][0]["status"])

    def test_a_long_ask_shows_its_title(self):
        self.edit(lambda d: d["items"][3].update(ask="x" * 300))
        self.load()
        rows = [r["ask"] for r in self.get(self.asks)["items"]]
        self.assertIn("Join the orders table", rows)
        self.assertLessEqual(max(len(r) for r in rows), 200)

    def test_what_is_missing_is_named_and_nothing_is_loaded(self):
        def spoil(data):
            data["items"][0].pop("options")
            data["items"][1].pop("resume")
            data["items"][3]["id"] = "Bad Id"
            data["items"][4]["title"] = "t" * 61
            data["items"][5]["after"] = ["nobody"]
        self.edit(spoil)
        code, _, err = self.load()
        self.assertEqual(1, code)
        for word in ("needs options", "needs resume", "id must match", "at most 60", "after must"):
            self.assertIn(word, err)
        self.assertEqual([], self.get(self.asks)["items"])

    def test_an_older_or_newer_handoff_falls_back_to_the_prose(self):
        self.edit(lambda d: d.update(version=2))
        self.assertEqual(4, self.load()[0])
        os.remove(os.path.join(self.folder, "items.json"))
        self.assertEqual(4, self.load()[0])
        self.assertEqual([], self.get(self.asks)["items"])

    def test_a_handoff_git_tracks_waits_for_the_user(self):
        subprocess.check_call(["git", "init", "-q", self.tmp])
        subprocess.check_call(["git", "-C", self.tmp, "add", "jobs"])
        self.assertEqual(3, self.load()[0])
        self.assertEqual([], self.get(self.asks)["items"])
        self.assertEqual(0, self.load("--tracked-ok")[0])

    def test_job_md_is_written_from_the_entries_and_keeps_the_rest(self):
        self.assertEqual(0, self.owf("render", self.folder)[0])
        with open(os.path.join(self.folder, "JOB.md")) as handle:
            text = handle.read()
        parts = dict((p.split("\n", 1)[0], p) for p in text.split("\n## "))
        self.assertEqual(2, parts["Stopped at handoff"].count("\n- "))
        self.assertEqual(4, parts["Open items"].count("\n- "))
        self.assertIn("eu-west / us-east", parts["Waiting on the user"])
        self.assertIn("- none", parts["Pages"])
        self.assertTrue(text.startswith("goal: "))
        self.owf("render", self.folder)
        with open(os.path.join(self.folder, "JOB.md")) as handle:
            self.assertEqual(text, handle.read(), "a second render changed the file")

    def test_a_circle_of_waits_and_a_repeated_title_are_refused(self):
        self.edit(lambda d: d["items"][5].update(after=["join-refunds"]))
        self.assertIn("round in a circle", self.load()[2])
        self.edit(lambda d: d["items"][5].update(after=[], title="join the  ORDERS table"))
        self.assertIn("title is used twice", self.load()[2])

    def test_a_resume_that_needs_the_old_session_is_refused(self):
        for bad in ("TaskStop then rerun", "send it to ses_d59b9b0daffed", "cat /tmp/claude-1000/x",
                    "sh ~/.config/opencode/x.sh", "sh /home/me/.claude/x.sh"):
            self.assertTrue(handoff.RESUME_BANNED.search(bad), bad)
        for good in ("bash render.sh --from 412", "python3 tools/index.py --skip 3"):
            self.assertFalse(handoff.RESUME_BANNED.search(good), good)

    def test_render_names_every_open_row_no_entry_replaces(self):
        rows = [{"ask": "forgotten", "status": "open"}, {"ask": "covered", "status": "blocked"},
                {"ask": "finished", "status": "done"}, {"ask": "rule", "status": "standing"},
                {"ask": "the message", "status": "open", "fallback": True}]
        self.put(os.path.join(self.tmp, "issues", "ses_fixture.json"),
                 {"issues": [{"id": "i2", "state": "open", "items": rows}]})
        self.edit(lambda d: d["items"][3].update(
            replaces=[{"session": "ses_fixture", "issue": "i2", "ask": "covered"}]))
        out = self.owf("render", self.folder)[1]
        self.assertIn("  i2  forgotten\n", out)
        for word in ("covered\n", "finished", "rule", "the message"):
            self.assertNotIn(word, out)

    def test_render_names_a_message_held_only_by_its_fallback(self):
        rows = [{"ask": "move them", "status": "open", "fallback": True}]
        self.put(os.path.join(self.tmp, "issues", "ses_fixture.json"), {"issues": [
            {"id": "i2", "state": "open", "items": rows},
            {"id": "i3", "state": "open", "items": rows, "peer": {"from": "dev"}}]})
        out = self.owf("render", self.folder)[1]
        self.assertIn("  i2  move them\n", out)
        self.assertNotIn("  i3  ", out)

    def test_one_entry_closes_several_rows_only_when_they_say_the_same(self):
        def replaces(*asks):
            self.edit(lambda d: d["items"][3].update(
                replaces=[{"session": "ses_a", "issue": "i0", "ask": a} for a in asks]))
        replaces("fix the report", "send the invoice")
        for command in ("check", "render"):
            code, _, err = self.owf(command, self.folder)
            self.assertEqual(1, code)
            self.assertIn("one entry per row", err)
        code, out, _ = self.load()
        self.assertEqual(0, code)
        self.assertIn("7 row(s) added", out)
        self.assertIn("left open", out)
        self.assertEqual(["open"], [r["status"] for r in self.get(self.asks)["carried"]])

        data = self.get(self.asks)
        self.put(self.asks, dict(data, items=[]))
        replaces("fix the report", "Fix the  report.")
        self.assertEqual(0, self.owf("check", self.folder)[0])
        self.load()
        self.assertEqual(["open"] + ["superseded"] * 2,
                         [r["status"] for r in self.get(self.asks)["carried"]])

    def test_a_replaced_row_of_another_session_is_sent_back_to_it(self):
        self.edit(lambda d: d["items"][3].update(
            replaces=[{"session": "ses_old", "issue": "i4", "ask": "their row"}]))
        self.load()
        self.assertIn({"session": "ses_old", "issue": "i4", "ask": "their row",
                       "status": "superseded"}, self.get(self.asks)["carried"])


if __name__ == "__main__":
    unittest.main()
