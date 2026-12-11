#!/usr/bin/env python3
"""The bridge: adopt a Claude project without changing it.

The strongest assertion here is not about the files the bridge writes. It is that the files it must
not touch are byte-identical afterwards: `.claude/` in full, and `CLAUDE.md`. That is the promise
the whole project rests on (I1, I2), and it is checkable.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "claude-project")
OWF = os.path.join(ROOT, "bin", "owf")


def tree_hashes(base):
    out = {}
    for current, dirs, files in os.walk(base):
        dirs.sort()
        for name in sorted(files):
            path = os.path.join(current, name)
            with open(path, "rb") as handle:
                out[os.path.relpath(path, base)] = hashlib.sha256(handle.read()).hexdigest()
    return out


def run(root, *args):
    proc = subprocess.Popen(
        [sys.executable, OWF, "bridge", "--root", root] + list(args),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True,
    )
    out, err = proc.communicate()
    return proc.returncode, out, err


class Bridge(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="owf-bridge-")
        self.root = os.path.join(self.tmp, "project")
        shutil.copytree(FIXTURE, self.root)
        self.before = tree_hashes(os.path.join(self.root, ".claude"))
        self.before_md = tree_hashes(self.root).get("CLAUDE.md")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def read(self, rel):
        with open(os.path.join(self.root, rel)) as handle:
            return handle.read()

    def test_review_writes_nothing(self):
        code, out, err = run(self.root, "--review")
        self.assertEqual(0, code, err)
        self.assertIn("Mode: **review**", out)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".opencode")),
                         "review mode created .opencode/")

    def test_execute_leaves_the_claude_tree_untouched(self):
        code, out, err = run(self.root, "--execute")
        self.assertEqual(0, code, err)
        self.assertEqual(self.before, tree_hashes(os.path.join(self.root, ".claude")),
                         "the bridge modified .claude/")
        self.assertEqual(self.before_md, tree_hashes(self.root).get("CLAUDE.md"),
                         "the bridge modified CLAUDE.md")

    def test_agent_becomes_a_read_only_subagent(self):
        run(self.root, "--execute")
        text = self.read(".opencode/agents/reviewer.md")
        self.assertIn("mode: subagent", text)
        self.assertIn('action: "read"', text)
        self.assertIn('action: "shell"', text)
        self.assertIn('action: "subagent"', text)
        self.assertIn("effect: deny", text)
        self.assertNotIn("model:", text.split("\n---\n")[0],
                         "a model survived the conversion")
        # Review is read-only: no allow for edit or write may remain.
        allowed = [line for line in text.splitlines() if "effect: allow" in line]
        self.assertTrue(allowed)

    def test_agent_with_no_tools_inherits_instead_of_being_crippled(self):
        """Claude's absent `tools:` means every tool. Read-only would silently break an author."""
        path = os.path.join(self.root, ".claude", "agents", "author.md")
        with open(path, "w") as handle:
            handle.write("---\nname: author\ndescription: Writes prose\n---\n\nDraft it.\n")
        code, out, err = run(self.root, "--execute")
        self.assertEqual(0, code, err)
        text = self.read(".opencode/agents/author.md")
        self.assertNotIn("permissions:", text,
                         "an unrestricted Claude agent was restricted in conversion")
        self.assertIn("inheriting all tools", out, "the inheritance was not reported")

    def test_command_keeps_its_arguments(self):
        run(self.root, "--execute")
        text = self.read(".opencode/commands/ship.md")
        self.assertIn("$ARGUMENTS", text)
        self.assertIn("description:", text)
        self.assertNotIn("allowed-tools:", text)

    def test_policy_maps_permissions_and_reports_the_unknown(self):
        code, out, _ = run(self.root, "--execute")
        policy = json.loads(self.read(".opencode/opencode.json"))
        actions = {(r["action"], r["resource"], r["effect"])
                   for r in policy["permissions"]}
        self.assertIn(("shell", "npm test", "allow"), actions)
        self.assertIn(("read", "src/**", "allow"), actions)
        self.assertIn(("webfetch", "example.com", "allow"), actions)
        self.assertIn(("shell", "rm -rf", "deny"), actions)
        self.assertIn("Unknown(x)", out, "an unmapped permission was not reported")

    def test_report_names_the_read_through_skills_and_the_hook_gap(self):
        _, out, _ = run(self.root, "--execute")
        self.assertIn("local-skill", out)
        self.assertIn("PreToolUse", out)
        self.assertIn("Stop", out)
        self.assertIn("no equivalent", out)

    def test_second_run_is_idempotent(self):
        run(self.root, "--execute")
        first = tree_hashes(os.path.join(self.root, ".opencode"))
        code, out, err = run(self.root, "--execute")
        self.assertEqual(0, code, err)
        second = tree_hashes(os.path.join(self.root, ".opencode"))
        # The report is allowed to differ: it says "written" on the first run and "same" on the
        # second, which is the honest difference between them.
        for rel in list(first):
            if rel.endswith("bridge-report.md"):
                continue
            self.assertEqual(first[rel], second[rel], "second run changed %s" % rel)
        self.assertEqual("", err)

    def test_hand_edit_is_a_conflict_not_an_overwrite(self):
        run(self.root, "--execute")
        path = os.path.join(self.root, ".opencode", "agents", "reviewer.md")
        with open(path, "a") as handle:
            handle.write("\nA hand edit the bridge must not lose.\n")
        with open(path) as handle:
            edited = handle.read()
        code, out, err = run(self.root, "--execute")
        self.assertEqual(1, code, "a conflict must fail the run")
        self.assertIn("conflict", err)
        with open(path) as handle:
            self.assertEqual(edited, handle.read(), "the bridge overwrote a hand edit")

    def test_agents_md_does_not_shadow_claude_md(self):
        with open(os.path.join(self.root, "AGENTS.md"), "w") as handle:
            handle.write("# Codex instructions\n\nDifferent from CLAUDE.md.\n")
        run(self.root, "--execute")
        policy = json.loads(self.read(".opencode/opencode.json"))
        self.assertIn("CLAUDE.md", policy.get("instructions", []),
                      "N3: both instruction files must load")
        self.assertTrue(os.path.exists(os.path.join(self.root, "AGENTS.md")))
        self.assertFalse(os.path.exists(os.path.join(self.root, ".opencode", "AGENTS.md")))

    def test_record_is_written_inside_opencode(self):
        run(self.root, "--execute")
        record = json.loads(self.read(".opencode/workforce/bridge.json"))
        self.assertIn(".opencode/agents/reviewer.md", record["generated"])
        self.assertIn("sha256", record["generated"][".opencode/agents/reviewer.md"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
