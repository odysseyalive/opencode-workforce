#!/usr/bin/env python3
"""org_sync's rules, with fixtures.

The defect it prevents: an agent file added by hand is not a chart role (so nothing
dispatches to it), and one deleted by hand is still dispatched to (so the call fails).
Source: `workforce/bin/wf-org-sync`. Adapted to this port's `## Roles` chart and its I4
ownership record.
"""

import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import org_sync  # noqa: E402

CHART = """# Org chart

## Roles

| Role | Department | Tier | Scope (in) | Verification |
|---|---|---|---|---|
| writer | content | 3 (IC) | copy | `owf lint` |

<!-- Synced: 2026-01-01 -->
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


class Sync(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-sync-")
        self.chart = os.path.join(self.root, ".opencode", "workforce", "org-chart.md")
        write(self.chart, CHART)
        write(os.path.join(self.root, ".opencode", "agents", "writer.md"), "# writer\n")
        record = {"version": 1, "generated": {
            os.path.join(".opencode", "workforce", "org-chart.md"):
                {"sha256": org_sync.sha_bytes(CHART)},
        }}
        write(os.path.join(self.root, ".opencode", "workforce", "audit.json"),
              json.dumps(record, indent=2))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_no_chart_is_said_plainly(self):
        os.remove(self.chart)
        notes, changes = org_sync.plan(self.root)
        self.assertEqual(changes, [])
        self.assertIn("no chart", notes[0])

    def test_a_hand_edited_chart_is_a_conflict_not_a_rewrite(self):
        write(self.chart, CHART + "\nhand edit\n")
        notes, changes = org_sync.plan(self.root)
        self.assertEqual(changes, [])
        self.assertIn("not owned", notes[0])

    def test_an_agent_with_no_row_is_adopted_and_a_gone_row_is_a_ghost(self):
        write(os.path.join(self.root, ".opencode", "agents", "editor.md"), "# editor\n")
        os.remove(os.path.join(self.root, ".opencode", "agents", "writer.md"))
        notes, changes = org_sync.plan(self.root)
        self.assertEqual(sorted(c[0] for c in changes), ["adopt", "ghost"])
        self.assertIn("editor", " ".join(notes))

    def test_a_display_run_writes_nothing(self):
        write(os.path.join(self.root, ".opencode", "agents", "editor.md"), "# editor\n")
        before = org_sync.read(self.chart)
        outcome, notes = org_sync.sync(self.root, execute=False)
        self.assertEqual(outcome, "display")
        self.assertTrue(notes)
        self.assertEqual(org_sync.read(self.chart), before)

    def test_a_write_run_adopts_and_marks_the_ghost(self):
        write(os.path.join(self.root, ".opencode", "agents", "editor.md"), "# editor\n")
        os.remove(os.path.join(self.root, ".opencode", "agents", "writer.md"))
        outcome, _notes = org_sync.sync(self.root, execute=True)
        self.assertEqual(outcome, "written")
        text = org_sync.read(self.chart)
        self.assertIn("editor (ADOPTED)", text)
        self.assertIn("writer (GHOST)", text)
        self.assertIn("<!-- Synced:", text)

    def test_a_shipped_agent_an_older_release_adopted_loses_its_row(self):
        for name in ("owf-juror.md", "editor.md"):
            write(os.path.join(self.root, ".opencode", "agents", name), "# x\n")
        org_sync.sync(self.root, execute=True)
        self.assertIn("owf-juror (ADOPTED)", org_sync.read(self.chart))
        # A clone: the record names the path on the machine that installed.
        write(os.path.join(self.root, ".opencode", "workforce", "installed.tsv"),
              "agent\towf/agents/owf-juror.md\t/elsewhere/.opencode/agents/owf-juror.md\tx\n")
        notes, changes = org_sync.plan(self.root)
        self.assertEqual([("drop", "owf-juror")], [c[:2] for c in changes])
        org_sync.sync(self.root, execute=True)
        text = org_sync.read(self.chart)
        self.assertNotIn("owf-juror", text)
        self.assertIn("editor (ADOPTED)", text)
        self.assertEqual("clean", org_sync.sync(self.root, execute=True)[0])

    def test_a_second_run_is_clean(self):
        write(os.path.join(self.root, ".opencode", "agents", "editor.md"), "# editor\n")
        org_sync.sync(self.root, execute=True)
        outcome, notes = org_sync.sync(self.root, execute=True)
        self.assertEqual(outcome, "clean")
        self.assertIn("nothing to sync", notes[0])


if __name__ == "__main__":
    unittest.main()
