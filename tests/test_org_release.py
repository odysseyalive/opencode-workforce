#!/usr/bin/env python3
"""The release reader: what the verdicts on disk say about a handbook.

The defect this file holds closed: a release was a sentence someone typed, and the four
records that could prove it were never read together. Every case below is a shape the
source's `collect_verdicts` was written for, plus the two refusals that keep it honest:
an open probe is never a pass, and two records that cannot be ordered are reported as a
conflict rather than resolved toward PASS.
"""

import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import release  # noqa: E402

AGENT = """\
---
description: A test role.
mode: subagent
permissions:
  - action: "*"
    resource: "*"
    effect: "deny"
  - action: "read"
    resource: "*"
    effect: "allow"
---
## Scope

- IN: **/*.py
"""


def write(path, text):
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)
    with open(path, "w") as handle:
        handle.write(text)
    return path


class Project(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-release-")
        write(os.path.join(self.root, ".opencode", "agents", "eng.md"), AGENT)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def table(self, run_id, verdict, name="eng"):
        return write(os.path.join(self.root, ".opencode", "workforce", "work", run_id,
                                  "probe-verdicts.tsv"),
                     "handbook\tverdict\treason\n%s\t%s\t-\n" % (name, verdict))

    def edge(self, run_id, text, name="eng"):
        return write(os.path.join(self.root, ".opencode", "workforce", "work", run_id,
                                  "probe-%s.spawn" % name), text)

    def ledger(self, records):
        lines = []
        for record in records:
            record = dict(record)
            record.setdefault("at", "2026-12-12T12:00:00Z")
            lines.append(__import__("json").dumps(record))
        write(os.path.join(self.root, ".opencode", "workforce", "stamp-ledger.jsonl"),
              "\n".join(lines) + "\n")

    def state(self, name="eng"):
        problems = []
        states = release.release_states(self.root, problems)
        return states[name][1], states[name][0], problems


class TheRecords(Project):
    def test_a_pass_table_is_a_pass(self):
        self.table("probe-20261212T120000Z", "PASS")
        state, line, problems = self.state()
        self.assertEqual([], problems)
        self.assertEqual("PASS", state)
        self.assertIn("probe PASS", line)
        self.assertIn("2026-12-12", line)

    def test_a_fail_table_is_not_released_with_its_reason(self):
        self.table("probe-20261212T120000Z", "FAIL")
        state, line, _ = self.state()
        self.assertEqual("NOT-RELEASED", state)
        self.assertIn("FAIL", line)

    def test_no_record_is_not_probed(self):
        state, line, _ = self.state()
        self.assertEqual("NOT-PROBED", state)
        self.assertIn("no verdict on disk", line)

    def test_a_later_fail_supersedes_an_earlier_pass(self):
        self.table("probe-20261210T120000Z", "PASS")
        self.table("probe-20261212T120000Z", "FAIL")
        state, line, _ = self.state()
        self.assertEqual("NOT-RELEASED", state)
        self.assertIn("FAIL", line)

    def test_two_unordered_disagreeing_records_are_a_conflict(self):
        self.table("probe-20261212", "PASS")
        self.table("audit-20261212", "FAIL")
        state, line, _ = self.state()
        self.assertEqual("NOT-RELEASED", state)
        self.assertIn("cannot be ordered", line)

    def test_an_open_probe_edge_is_pending_not_a_pass(self):
        self.edge("audit-20261212T120000Z",
                  "callee: probe-eng\nopened: 2026-12-12T12:00:00Z\n")
        state, line, _ = self.state()
        self.assertEqual("NOT-RELEASED", state)
        self.assertIn("probe pending", line)

    def test_a_closed_probe_edge_carries_its_verdict(self):
        self.edge("audit-20261212T120000Z",
                  "callee: probe-eng\nclosed: 2026-12-12T12:00:00Z returned PASS\n")
        state, _, _ = self.state()
        self.assertEqual("PASS", state)

    def test_a_released_ledger_event_is_a_pass(self):
        self.ledger([{"event": "released", "file": ".opencode/agents/eng.md",
                      "authority": "work/probe-20261212T120000Z/probe-eng/OUTPUT.md"}])
        state, _, _ = self.state()
        self.assertEqual("PASS", state)

    def test_an_amendment_without_a_release_is_unreleased(self):
        self.ledger([{"event": "amended", "file": ".opencode/agents/eng.md",
                      "authority": "AMD-1"}])
        state, line, _ = self.state()
        self.assertEqual("UNRELEASED", state)
        self.assertIn("no re-probe PASS", line)

    def test_an_amendment_with_a_later_release_is_a_pass(self):
        self.ledger([
            {"event": "amended", "file": ".opencode/agents/eng.md",
             "authority": "AMD-1", "at": "2026-12-10T12:00:00Z"},
            {"event": "released", "file": ".opencode/agents/eng.md",
             "authority": "work/probe-20261212T120000Z/probe-eng/OUTPUT.md",
             "at": "2026-12-12T12:00:00Z"},
        ])
        state, _, _ = self.state()
        self.assertEqual("PASS", state)

    def test_an_adopted_agent_is_not_probed_pre_existing(self):
        write(os.path.join(self.root, ".opencode", "agents", "legacy.md"),
              "## No frontmatter\n")
        states = release.release_states(self.root, [])
        self.assertEqual("ADOPTED", states["legacy"][1])

    def test_an_unreadable_agent_is_reported_and_left_out(self):
        with open(os.path.join(self.root, ".opencode", "agents", "broken.md"), "wb") as fh:
            fh.write(b"\xff\xfe not utf-8\n")
        problems = []
        states = release.release_states(self.root, problems)
        self.assertNotIn("broken", states)
        self.assertTrue(any("QUARANTINED" in problem for problem in problems), problems)


class Times(unittest.TestCase):
    def test_a_bare_date_is_a_whole_day_plus_slack(self):
        window = release.when("2026-12-12")
        self.assertIsNotNone(window)
        self.assertAlmostEqual(window[0], window[1] - release.DAY - 2 * release.SLACK)

    def test_an_instant_is_its_own_interval(self):
        window = release.when("2026-12-12T12:00:00Z")
        self.assertEqual(window[0], window[1])

    def test_an_offset_is_converted_to_utc(self):
        utc = release.when("2026-12-12T12:00:00Z")[0]
        plus2 = release.when("2026-12-12T14:00:00+02:00")[0]
        self.assertEqual(utc, plus2)

    def test_a_run_id_names_its_start(self):
        start, date = release.run_start("probe-20261212T120000Z")
        self.assertEqual("2026-12-12", date)
        self.assertEqual(release.when("2026-12-12T12:00:00Z")[0], start)

    def test_a_wave_belongs_to_its_parent_run(self):
        self.assertEqual("audit-20261212T120000Z",
                         release.parent_run("audit-20261212T120000Z-w3"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
