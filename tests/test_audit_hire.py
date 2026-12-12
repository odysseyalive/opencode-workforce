#!/usr/bin/env python3
"""`owf hire`: the handbook as the agent body, permissions from the Scope.

Item 10.6 is narrow. The failures to catch are scope that stays prose, a role that
can spawn because nothing denied it, a generated file overwritten after a hand edit,
and a handbook that ships with an angle bracket still in it.
"""

import contextlib
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import chart as chart_module  # noqa: E402
from owf.audit import cli as audit_cli  # noqa: E402
from owf.audit import hire as hire_module  # noqa: E402

SECTIONS = (
    "## Role",
    "## Scope",
    "## Directives",
    "## Chain of Command",
    "## Procedure",
    "## Verification",
    "## Guardrails",
    "## Exit criteria",
    "## Escalation",
    "## Probe",
    "## Reporting",
)
PLACEHOLDERS = ("<persona>", "<One paragraph", "<the literal paths",
                "<Role-specific", "<Verifiable", "<a small", "<the artifact",
                "<role>", "<scope")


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


def snapshot(root):
    out = {}
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            path = os.path.join(current, name)
            with open(path, "rb") as handle:
                out[os.path.relpath(path, root)] = hashlib.sha256(
                    handle.read()).hexdigest()
    return out


def run_hire(root, *args):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = hire_module.run(["--root", root] + list(args))
    return code, out.getvalue(), err.getvalue()


def run_audit(root):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = audit_cli.run(["--root", root, "--execute"])
    assert code == 0, err.getvalue()


def frontmatter(text):
    start = text.find("---\n")
    end = text.find("\n---\n", start + 4)
    return text[start + 4:end]


def body(text):
    end = text.find("\n---\n", 4)
    return text[end + 5:]


class Project(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-hire-")
        write(self.root, "src/app.py", "print(1)\n")
        write(self.root, "tests/run.sh", "#!/usr/bin/env bash\nexit 0\n")
        write(self.root, "README.md", "# demo\n")
        run_audit(self.root)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def agent(self, slug):
        return read(os.path.join(self.root, ".opencode", "agents",
                                 slug + ".md"))

    def hire(self, slug, *args):
        return run_hire(self.root, slug, *args)


class Agent(Project):
    def test_writes_the_agent_with_mode_and_description(self):
        code, out, err = self.hire("engineering")
        self.assertEqual(0, code, err)
        self.assertIn("file    .opencode/agents/engineering.md", out)
        text = self.agent("engineering")
        head = frontmatter(text)
        self.assertIn("mode: subagent", head)
        self.assertIn("description: \"Engineer for", head)
        self.assertIn("permissions:", head)

    def test_body_has_every_section_in_order(self):
        self.hire("engineering")
        text = body(self.agent("engineering"))
        positions = []
        for heading in SECTIONS:
            match = re.search(r"(?m)^" + re.escape(heading) + r"$", text)
            self.assertIsNotNone(match, "the generated body is missing %r" % heading)
            positions.append(match.start())
        self.assertEqual(sorted(positions), positions)

    def test_no_placeholder_survives(self):
        self.hire("engineering")
        text = self.agent("engineering")
        for needle in PLACEHOLDERS:
            self.assertNotIn(needle, text, "a placeholder survived: %s" % needle)

    def test_the_design_check_is_the_verification(self):
        self.hire("engineering")
        text = self.agent("engineering")
        self.assertIn("- Check: `bash tests/run.sh` - expect exit 0.", text)
        self.assertNotIn("Verification: none found", text)

    def test_no_checker_says_none_found(self):
        self.hire("documentation")
        text = self.agent("documentation")
        self.assertIn("Verification: none found - no documentation check", text)
        self.assertIn("`UNVERIFIED`", text)

    def test_a_second_hire_is_the_same_file(self):
        self.hire("engineering")
        before = self.agent("engineering")
        code, out, err = self.hire("engineering")
        self.assertEqual(0, code, err)
        self.assertIn("state   same", out)
        self.assertEqual(before, self.agent("engineering"))

    def test_a_hand_edit_is_a_conflict(self):
        self.hire("engineering")
        path = os.path.join(self.root, ".opencode", "agents", "engineering.md")
        with open(path, "a") as handle:
            handle.write("<!-- user note -->\n")
        edited = read(path)
        code, out, err = self.hire("engineering")
        self.assertEqual(1, code)
        self.assertIn("edited since the hire wrote it", err)
        self.assertEqual(edited, read(path))

    def test_the_body_is_under_the_authored_ceiling(self):
        self.hire("engineering")
        self.assertLessEqual(len(body(self.agent("engineering")).splitlines()),
                             154)


class Permissions(Project):
    def rules(self, slug):
        self.hire(slug)
        head = frontmatter(self.agent(slug))
        return head

    def test_edit_is_scoped_to_each_scope_in_path(self):
        head = self.rules("engineering")
        self.assertIn('action: "edit"\n    resource: "**/*.py"\n    effect: "allow"',
                      head)
        self.assertIn('action: "write"\n    resource: "**/*.py"\n    effect: "allow"',
                      head)

    def test_scope_out_is_denied_after_the_allow(self):
        head = self.rules("engineering")
        self.assertIn('action: "edit"\n    resource: "tests/**"\n    effect: "deny"',
                      head)
        allow = head.index('resource: "**/*.py"\n    effect: "allow"')
        deny = head.index('resource: "tests/**"\n    effect: "deny"')
        self.assertLess(allow, deny, "the scope-out deny does not follow the allow")

    def test_an_ic_cannot_spawn(self):
        head = self.rules("engineering")
        self.assertIn('action: "subagent"\n    resource: "*"\n    effect: "deny"',
                      head)

    def test_a_documentation_role_cannot_edit_code(self):
        head = self.rules("documentation")
        self.assertIn('action: "edit"\n    resource: "README.md"\n    effect: "allow"',
                      head)
        self.assertIn('action: "edit"\n    resource: "**/*.py"\n    effect: "deny"',
                      head)

    def test_a_root_level_file_is_allowed_by_a_double_star_scope(self):
        # F17: the host does not treat `**/*.py` as covering `app.py` at the root.
        head = self.rules("engineering")
        self.assertIn('action: "edit"\n    resource: "*.py"\n    effect: "allow"', head)

    def test_the_reporting_path_is_writable_after_the_opencode_deny(self):
        # Found by the 10.9 cold read: `## Reporting` names
        # `.opencode/workforce/work/...`, which the `.opencode/**` deny covers, so the
        # employee was told to write where its own permissions forbade it.
        head = self.rules("engineering")
        carve_out = ('resource: ".opencode/workforce/work/**"\n    effect: "allow"')
        self.assertIn(carve_out, head)
        deny = head.index('resource: ".opencode/**"\n    effect: "deny"')
        allow = head.index(carve_out)
        self.assertLess(deny, allow, "the reporting carve-out does not follow the deny")


class PermissionMapping(unittest.TestCase):
    def test_a_role_with_no_scope_cannot_edit(self):
        rules = hire_module.permissions({"scope_in": [], "scope_out": [],
                                         "tier": 3, "shape": "IC"})
        self.assertIn({"action": "edit", "resource": "*", "effect": "deny"}, rules)
        self.assertIn({"action": "write", "resource": "*", "effect": "deny"}, rules)

    def test_a_tier_that_may_spawn_gets_the_permission(self):
        rules = hire_module.permissions({"scope_in": ["docs/**"], "scope_out": [],
                                         "tier": 2, "shape": "Lead"})
        self.assertIn({"action": "subagent", "resource": "*", "effect": "allow"},
                      rules)

    def test_reading_and_checking_are_always_allowed(self):
        rules = hire_module.permissions({"scope_in": [], "scope_out": [],
                                         "tier": 3, "shape": "IC"})
        for action in ("read", "grep", "glob", "shell"):
            self.assertIn({"action": action, "resource": "*", "effect": "allow"},
                          rules)


class Gating(Project):
    def test_a_project_without_an_org_is_refused(self):
        bare = tempfile.mkdtemp(prefix="owf-hire-bare-")
        try:
            write(bare, "app.py", "print(1)\n")
            code, out, err = run_hire(bare, "engineering")
            self.assertEqual(2, code)
            self.assertIn("run `owf audit --execute` first", err)
            self.assertFalse(os.path.exists(os.path.join(bare, ".opencode")))
        finally:
            shutil.rmtree(bare, ignore_errors=True)

    def test_a_slug_not_in_the_chart_is_refused(self):
        code, out, err = self.hire("sales")
        self.assertEqual(2, code)
        self.assertIn("not in the chart", err)
        self.assertIn("engineering", err)
        self.assertFalse(os.path.exists(os.path.join(
            self.root, ".opencode", "agents", "sales.md")))

    def test_declined_refuses(self):
        write(self.root, chart_module.CONFIG, "<!-- org-setup: declined -->\n")
        code, out, err = self.hire("engineering")
        self.assertEqual(2, code)
        self.assertIn("declined", err)
        self.assertFalse(os.path.exists(os.path.join(
            self.root, ".opencode", "agents", "engineering.md")))

    def test_dry_run_writes_nothing(self):
        before = snapshot(self.root)
        code, out, err = self.hire("engineering", "--dry-run")
        self.assertEqual(0, code, err)
        self.assertIn("mode: subagent", out)
        self.assertIn("dry run: nothing written", out)
        self.assertEqual(before, snapshot(self.root))


class Dispatcher(Project):
    def test_bin_owf_hire_reaches_the_module(self):
        proc = subprocess.Popen(
            [os.path.join(ROOT, "bin", "owf"), "hire", "engineering",
             "--root", self.root, "--dry-run"],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        out, err = proc.communicate(timeout=60)
        self.assertEqual(0, proc.returncode, err)
        self.assertIn("mode: subagent", out)
        self.assertIn("description: \"Engineer for", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
