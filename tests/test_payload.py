#!/usr/bin/env python3
"""The payload: every shipped file is declared, and every declaration resolves.

This is the check the source project wrote into its own manifest header and could not enforce
after its `bin/check` was retired: a file that ships without a row, or a row whose file is gone.
Both are silent at install time. Here they fail the suite.
"""

import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), "r") as handle:
        return handle.read()


def manifest_rows():
    rows = []
    for line in read("manifest.txt").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) == 1:
            rows.append((None, parts[0]))
        else:
            rows.append((parts[0], parts[1].strip()))
    return rows


class EveryFileIsDeclared(unittest.TestCase):
    def test_no_shipped_file_is_undeclared(self):
        declared = set(path for _, path in manifest_rows())
        undeclared = []
        for sub in ("skills", "agents", "commands", "bin", "data", "references",
                    "plugin", "audit"):
            base = os.path.join(ROOT, "owf", sub)
            for current, _, files in os.walk(base):
                for name in files:
                    if name.endswith(".pyc") or "__pycache__" in current:
                        continue
                    rel = os.path.relpath(os.path.join(current, name), ROOT)
                    if rel not in declared:
                        undeclared.append(rel)
        self.assertEqual([], sorted(undeclared),
                         "files ship without a manifest row: %s" % undeclared)

    def test_every_declared_file_exists(self):
        for flag, path in manifest_rows():
            if flag == "retired":
                continue
            self.assertTrue(os.path.exists(os.path.join(ROOT, path)),
                            "manifest row with no file: %s" % path)


class Skills(unittest.TestCase):
    def test_fifteen_skills(self):
        """The 13 of the first port, plus decompile (2026-12-21) and app-demo (2026-12-23)."""
        names = sorted(os.listdir(os.path.join(ROOT, "owf", "skills")))
        self.assertEqual(15, len(names), names)

    def test_each_has_frontmatter_with_description(self):
        for name in os.listdir(os.path.join(ROOT, "owf", "skills")):
            path = os.path.join(ROOT, "owf", "skills", name, "SKILL.md")
            self.assertTrue(os.path.exists(path), "%s has no SKILL.md" % name)
            text = read("owf", "skills", name, "SKILL.md")
            self.assertTrue(text.startswith("---\n"), "%s frontmatter is not first" % name)
            self.assertIn("description:", text.split("\n---\n")[0],
                          "%s has no description" % name)

    def test_no_dropped_frontmatter_field_survives(self):
        """OpenCode does not read allowed-tools, lane, strictness, or minimum-effort-level."""
        for name in os.listdir(os.path.join(ROOT, "owf", "skills")):
            head = read("owf", "skills", name, "SKILL.md").split("\n---\n")[0]
            for key in ("allowed-tools", "lane:", "strictness:", "minimum-effort-level"):
                self.assertNotIn(key, head, "%s kept %r in frontmatter" % (name, key))

    def test_no_claude_path_in_a_skill(self):
        """A shipped path must not point into a .claude tree. Prose may name one."""
        for name in os.listdir(os.path.join(ROOT, "owf", "skills")):
            for current, _, files in os.walk(os.path.join(ROOT, "owf", "skills", name)):
                for filename in files:
                    if not filename.endswith((".md", ".py", ".sh")):
                        continue
                    path = os.path.join(current, filename)
                    with open(path, "r") as handle:
                        for lineno, line in enumerate(handle, 1):
                            self.assertNotIn(".claude/", line,
                                             "%s:%d ships a .claude path"
                                             % (os.path.relpath(path, ROOT), lineno))


class Agents(unittest.TestCase):
    def test_the_shipped_subagents(self):
        names = sorted(f for f in os.listdir(os.path.join(ROOT, "owf", "agents"))
                       if f.endswith(".md"))
        self.assertEqual(sorted(self.READ_ONLY + self.WORKING), names)

    # `workforce-advisor` reviews; the other five generic agents do the work they are named for.
    READ_ONLY = ["code-design-advisor.md", "deadcode-gardener.md", "doctrine-auditor.md",
                 "owf-juror.md", "workforce-advisor.md"]
    WORKING = ["workforce-coder.md", "workforce-designer.md", "workforce-lead.md",
               "workforce-worker.md", "workforce-writer.md"]

    def test_the_frontmatter_is_what_the_host_loads(self):
        """A map form (F13) or an unquoted `: ` in a description makes the agent vanish."""
        for name in self.READ_ONLY + self.WORKING:
            head = read("owf", "agents", name).split("\n---\n")[0]
            self.assertIn("\nmode: subagent\npermissions:\n  - action: ", head, name)
            description = re.search(r"^description: (.*)$", head, re.M).group(1)
            if not description.startswith('"'):
                self.assertNotIn(": ", description, name)

    def test_only_the_lead_may_spawn(self):
        """One rule each, so the host's and the user's own answers stand for everything else."""
        for name in self.WORKING:
            rules = re.findall(r"- action: (\S+)\n\s+resource: \"\*\"\n\s+effect: (\w+)",
                               read("owf", "agents", name))
            wanted = "allow" if name == "workforce-lead.md" else "deny"
            self.assertEqual([("subagent", wanted)], rules, name)

    def test_the_advisor_has_no_shell(self):
        self.assertNotIn("action: shell", read("owf", "agents", "workforce-advisor.md"))

    def test_each_reviewer_is_a_read_only_subagent(self):
        for name in self.READ_ONLY:
            text = read("owf", "agents", name)
            self.assertIn("mode: subagent", text, name)
            self.assertIn('action: "*"', text, name)
            self.assertIn("effect: deny", text, name)
            # Read-only is carried by the deny-all first rule plus an allow list that names
            # only read/grep/glob (the juror has no shell). An allow for edit or write
            # would break it.
            allowed = re.findall(r"action: (\w+)\n\s+resource: \"\*\"\n\s+effect: allow", text)
            self.assertTrue(allowed, "%s allows nothing, so it cannot read" % name)
            for forbidden in ("edit", "write", "subagent"):
                self.assertNotIn(forbidden, allowed,
                                 "%s grants %r, which is not read-only" % (name, forbidden))

    def test_no_guessed_model(self):
        """No shipped agent may select a model or an effort level.

        One model, inherited (plan Q3, resolved 2026-12-11). A `model:` here would be a second
        source of truth beside the session's choice, and on a local install it would name a model
        that is not loaded.
        """
        paths = [os.path.join(ROOT, "owf", "agents", name)
                 for name in os.listdir(os.path.join(ROOT, "owf", "agents"))]
        bundled = os.path.join(ROOT, "owf", "skills", "code-evaluator", "agents")
        for name in os.listdir(bundled):
            candidate = os.path.join(bundled, name, "AGENT.md")
            if os.path.exists(candidate):
                paths.append(candidate)
        for path in paths:
            head = read(os.path.relpath(path, ROOT)).split("\n---\n")[0]
            for field in ("model:", "effort:", "lane:", "minimum-effort-level:"):
                self.assertNotIn(field, head,
                                 "%s selects a model or effort (%r)"
                                 % (os.path.relpath(path, ROOT), field))


class Commands(unittest.TestCase):
    def test_every_command_with_description(self):
        """Every ported skill has a command entry, so it is invocable and in the menu."""
        names = sorted(os.listdir(os.path.join(ROOT, "owf", "commands")))
        self.assertEqual(["app-demo.md", "blueprint.md", "build-as-you-go.md", "code-eval.md",
                          "decompile.md", "handoff.md", "notebooklm-prep.md", "owf.md",
                          "reconcile-memory.md", "records-code-map.md",
                          "security-evaluator.md", "shared-artifact.md",
                          "text-eval.md", "timezone.md", "ui-design.md",
                          "workforce.md", "working-files.md", "wrap.md"], names)
        for name in names:
            self.assertIn("description:", read("owf", "commands", name), name)


class Installer(unittest.TestCase):
    def test_dry_run_writes_nothing(self):
        """A dry run against an empty config root must report writes and create nothing."""
        import shutil
        import tempfile

        scratch = tempfile.mkdtemp(prefix="owf-install-")
        try:
            env = dict(os.environ, XDG_CONFIG_HOME=scratch)
            proc = subprocess.Popen(
                [os.path.join(ROOT, "install"), "--user", "--dry-run"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                universal_newlines=True, env=env,
            )
            out, err = proc.communicate()
            self.assertEqual(0, proc.returncode, err)
            self.assertIn("would write", out)
            self.assertIn("dry run", out)
            self.assertEqual([], os.listdir(scratch),
                             "a dry run created files under the config root")
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def test_refuses_to_write_under_dot_claude(self):
        text = read("install")
        self.assertIn("/.claude/", text, "install no longer guard I1")
        self.assertIn("REFUSED", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
