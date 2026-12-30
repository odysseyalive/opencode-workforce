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
import signal
import subprocess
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

    def test_the_chart_and_the_record_keep_their_mode(self):
        write(os.path.join(self.root, ".opencode", "agents", "editor.md"), "# editor\n")
        paths = (self.chart, os.path.join(self.root, ".opencode", "workforce", "audit.json"))
        for path in paths:
            os.chmod(path, 0o600)
        self.assertEqual("written", org_sync.sync(self.root, execute=True)[0])
        for path in paths:
            self.assertEqual(0o600, os.stat(path).st_mode & 0o777, path)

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

    def test_a_link_a_clone_brings_is_neither_read_nor_written(self):
        """The defect, in every release up to 0.8.0: the plugin starts the sync by itself, and it
        wrote the chart and its record through a link, over a file of the user's."""
        write(os.path.join(self.root, ".opencode", "agents", "editor.md"), "# editor\n")
        record = os.path.join(self.root, ".opencode", "workforce", "audit.json")
        for path in (self.chart, record):
            mine = path + ".mine"
            os.rename(path, mine)
            os.symlink(mine, path)
            with open(mine) as handle:
                before = handle.read()
            outcome, notes = org_sync.sync(self.root, execute=True)
            self.assertEqual("clean", outcome)
            self.assertIn("is a link", notes[0])
            with open(mine) as handle:
                self.assertEqual(before, handle.read())
            os.remove(path)
            os.rename(mine, path)
        folder = os.path.join(self.root, ".opencode", "workforce")
        os.rename(folder, folder + "-mine")
        os.symlink(folder + "-mine", folder)
        self.assertIn("is a link", org_sync.sync(self.root, execute=True)[1][0])
        os.remove(folder)
        os.rename(folder + "-mine", folder)
        self.assertEqual("written", org_sync.sync(self.root, execute=True)[0])
        self.assertEqual([], [name for name in os.listdir(folder) if name.endswith(".tmp")])

    def command(self, *code):
        """`owf org --sync --execute` as the plugin starts it, or `code`, in a process of its own
        under a memory cap: without the guard it hangs, or takes all the memory there is."""
        what = ["-c"] + list(code) if code else [os.path.join(ROOT, "bin", "owf"), "org", "--sync",
                                                 "--execute"]
        return subprocess.run(["bash", "-c", 'ulimit -v 3000000 2>/dev/null; exec "$@"', "sh",
                               sys.executable] + what, cwd=self.root, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15,
                              env=dict(os.environ, PYTHONPATH=ROOT))

    def test_a_pipe_a_device_or_a_huge_file_does_not_hold_the_sync(self):
        folder = os.path.join(self.root, ".opencode", "workforce")
        agents = os.path.join(self.root, ".opencode", "agents")
        os.mkfifo(os.path.join(agents, "pipe.md"))
        os.symlink("/dev/zero", os.path.join(agents, "zero.md"))
        os.mkfifo(os.path.join(folder, "timezone"))

        def huge(path):
            with open(path, "w") as handle:
                handle.truncate(1 << 40)
        for name in ("installed.tsv", "org-chart.md", "audit.json"):
            path = os.path.join(folder, name)
            for plant in (os.mkfifo, lambda at: os.symlink("/dev/zero", at), huge):
                kept = path + ".kept"
                if os.path.exists(path):
                    os.rename(path, kept)
                plant(path)
                done = self.command()
                self.assertEqual((0, b""), (done.returncode, done.stderr), name)
                os.remove(path)
                if os.path.exists(kept):
                    os.rename(kept, path)
        text = org_sync.read(self.chart)
        self.assertNotIn("pipe", text)
        self.assertNotIn("zero", text)

    def test_a_small_repository_cannot_unpack_into_all_the_memory(self):
        """A file of 67 million newlines is under 1 MB in git; split into lines it took 2.8 GB."""
        write(os.path.join(self.root, ".opencode", "agents", "editor.md"), "# editor\n")
        path = os.path.join(self.root, ".opencode", "workforce", "installed.tsv")
        write(path, "\n" * 67000000)
        done = self.command()
        self.assertEqual(0, done.returncode, done.stderr[-300:])
        self.assertIn("editor (ADOPTED)", org_sync.read(self.chart))
        done = self.command("import resource, sys; from owf.audit import org; sys.argv = ['x'];"
                            "org.run(['--sync']); print(resource.getrlimit(resource.RLIMIT_DATA)[0])")
        self.assertLessEqual(int(done.stdout.split()[-1]), 1 << 30, done.stderr[-300:])

    def test_a_sync_that_hangs_ends_itself(self):
        """The plugin starts it and looks away, so nobody else would: not the server, which may be
        gone by then."""
        pipe = os.path.join(self.root, "pipe")
        os.mkfifo(pipe)
        done = self.command("from owf.audit import org, org_sync\n"
                            "org_sync.MAX_SECONDS = 1\n"
                            "org_sync.sync = lambda root, execute: open(%r)\n"
                            "org.run(['--sync', '--execute'])" % pipe)
        self.assertEqual(-signal.SIGALRM, done.returncode)

    def test_a_second_run_is_clean(self):
        write(os.path.join(self.root, ".opencode", "agents", "editor.md"), "# editor\n")
        org_sync.sync(self.root, execute=True)
        outcome, notes = org_sync.sync(self.root, execute=True)
        self.assertEqual(outcome, "clean")
        self.assertIn("nothing to sync", notes[0])


if __name__ == "__main__":
    unittest.main()
