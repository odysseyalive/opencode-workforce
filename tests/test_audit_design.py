#!/usr/bin/env python3
"""The org design: every role names its check, and the design invents nothing.

Item 10.3 is narrow. The survey measured the project; this step turns those facts
into a draft chart. The failures to catch are the ones the upstream shipped or had
to rule out: a role with a plausible-looking command nobody declared, a department
inferred from a directory, a roster padded to a quota, and a deterministic command
turned into an employee.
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
sys.path.insert(0, ROOT)

from owf.audit import design as design_module  # noqa: E402
from owf.audit import survey as survey_module  # noqa: E402


def write(root, rel, text):
    path = os.path.join(root, rel)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)
    return path


def snapshot(root):
    out = {}
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            path = os.path.join(current, name)
            rel = os.path.relpath(path, root)
            with open(path, "rb") as handle:
                out[rel] = hashlib.sha256(handle.read()).hexdigest()
    return out


class TempCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-design-")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def proposed(self):
        return design_module.design(survey_module.survey(self.root))

    def by_slug(self, report, slug):
        return [item for item in report["roles"] if item["slug"] == slug][0]


class BareProject(TempCase):
    def test_no_evidence_means_no_invented_roles(self):
        report = self.proposed()
        self.assertEqual([], report["roles"])
        self.assertEqual(0, report["range"]["proposed"])
        notes = " ".join(report["notes"])
        self.assertIn("charter-first", notes)
        self.assertIn("no role is proposed", notes)
        self.assertIn("(no roles proposed)", design_module.render(report))


class PythonProject(TempCase):
    def setUp(self):
        TempCase.setUp(self)
        write(self.root, "src/app.py", "print('app')\n")
        write(self.root, "tests/run.sh", "#!/usr/bin/env bash\n")
        write(self.root, "README.md", "# demo\n\nA demo.\n")

    def test_three_roles_from_three_kinds_of_work(self):
        report = self.proposed()
        self.assertEqual(["engineering", "quality", "documentation"],
                         [item["slug"] for item in report["roles"]])
        self.assertEqual(3, report["range"]["proposed"])
        self.assertEqual(3, len(report["departments"]))

    def test_every_role_names_its_literal_check(self):
        report = self.proposed()
        engineering = self.by_slug(report, "engineering")
        quality = self.by_slug(report, "quality")
        self.assertEqual("bash tests/run.sh",
                         engineering["verification"]["command"])
        self.assertEqual("bash tests/run.sh", quality["verification"]["command"])
        self.assertEqual("tests/run.sh test runner",
                         quality["verification"]["source"])

    def test_no_check_is_said_not_invented(self):
        documentation = self.by_slug(self.proposed(), "documentation")
        self.assertIsNone(documentation["verification"]["command"])
        self.assertIn("no documentation check command",
                      documentation["verification"]["reason"])
        self.assertIn("none found:",
                      design_module.render(self.proposed()))

    def test_scope_separates_the_work(self):
        report = self.proposed()
        engineering = self.by_slug(report, "engineering")
        quality = self.by_slug(report, "quality")
        documentation = self.by_slug(report, "documentation")
        self.assertIn("**/*.py", engineering["scope_in"])
        self.assertIn("tests/**", engineering["scope_out"])
        self.assertIn("README.md", engineering["scope_out"])
        self.assertIn("tests/**", quality["scope_in"])
        self.assertIn("**/*.py", quality["scope_out"])
        self.assertIn("README.md", documentation["scope_in"])
        self.assertIn("**/*.py", documentation["scope_out"])
        for role in (engineering, quality, documentation):
            for never in (".claude/**", "CLAUDE.md", "AGENTS.md"):
                self.assertIn(never, role["scope_out"], "I1/I2 missing from scope")

    def test_a_command_is_a_mechanic_not_a_hire(self):
        report = self.proposed()
        self.assertEqual(1, len(report["mechanicals"]))
        self.assertEqual("test", report["mechanicals"][0]["kind"])
        self.assertEqual("bash tests/run.sh",
                         report["mechanicals"][0]["command"])

    def test_design_writes_nothing_and_is_deterministic(self):
        before = snapshot(self.root)
        first = self.proposed()
        second = self.proposed()
        self.assertEqual(first, second)
        self.assertEqual(before, snapshot(self.root), "the design wrote to the tree")


class NodeStyleProject(TempCase):
    def setUp(self):
        TempCase.setUp(self)
        write(self.root, "package.json", json.dumps({
            "scripts": {"test": "node test/a.js", "build": "node build.js"},
        }))
        write(self.root, "src/app.js", "1\n")
        write(self.root, "src/app.css", "body {}\n")
        write(self.root, "test/a.js", "2\n")

    def test_style_work_is_its_own_department(self):
        report = self.proposed()
        self.assertIn("design", [item["slug"] for item in report["roles"]])
        design = self.by_slug(report, "design")
        self.assertIn("**/*.css", design["scope_in"])
        self.assertIsNone(design["verification"]["command"])
        self.assertIn("no rendered or visual check",
                      design["verification"]["reason"])

    def test_engineering_prefers_the_test_command(self):
        engineering = self.by_slug(self.proposed(), "engineering")
        self.assertEqual("npm test", engineering["verification"]["command"])
        self.assertEqual("test", engineering["verification"]["kind"])


class BuildOnly(TempCase):
    def test_a_build_is_a_fallback_check_and_quality_is_not_invented(self):
        write(self.root, "package.json", json.dumps({
            "scripts": {"build": "node build.js"},
        }))
        write(self.root, "src/app.js", "1\n")
        report = self.proposed()
        engineering = self.by_slug(report, "engineering")
        self.assertEqual("npm run build", engineering["verification"]["command"])
        self.assertEqual("build", engineering["verification"]["kind"])
        self.assertNotIn("quality", [item["slug"] for item in report["roles"]])
        self.assertIn("Quality is not proposed", " ".join(report["notes"]))


class NoChecks(TempCase):
    def test_source_without_a_declared_check_says_so(self):
        write(self.root, "src/app.py", "print(1)\n")
        report = self.proposed()
        self.assertEqual(["engineering"],
                         [item["slug"] for item in report["roles"]])
        engineering = report["roles"][0]
        self.assertIsNone(engineering["verification"]["command"])
        self.assertIn("no test, build or lint command",
                      engineering["verification"]["reason"])
        self.assertIn("supports 1", " ".join(report["notes"]))
        self.assertIn("not a quota", " ".join(report["notes"]))


class PayloadStyle(TempCase):
    def test_reference_html_does_not_make_a_design_role(self):
        write(self.root, "src/app.py", "print(1)\n")
        write(self.root, ".opencode/skills/reviewer/references/template.html",
              "<p>reference</p>\n")
        report = self.proposed()
        self.assertNotIn("design", [item["slug"] for item in report["roles"]])
        self.assertIn("no Design role", " ".join(report["notes"]))
        self.assertIn(".opencode/", " ".join(report["notes"]))


class DataAndPayload(TempCase):
    def setUp(self):
        TempCase.setUp(self)
        write(self.root, "db/schema.sql", "create table t (id int);\n")
        write(self.root, "README.md", "# demo\n")
        write(self.root, ".opencode/skills/reviewer/SKILL.md",
              "---\ndescription: review\n---\n")
        write(self.root, ".opencode/agents/qa.md",
              "---\nname: qa-lead\ndescription: tests\n---\n")

    def test_sql_and_opencode_files_are_proposed_with_their_evidence(self):
        report = self.proposed()
        slugs = [item["slug"] for item in report["roles"]]
        self.assertIn("data", slugs)
        self.assertIn("payload", slugs)
        data = self.by_slug(report, "data")
        self.assertIn("**/*.sql", data["scope_in"])
        self.assertIsNone(data["verification"]["command"])
        payload = self.by_slug(report, "payload")
        self.assertIn(".opencode/skills/**", payload["scope_in"])
        self.assertIn(".opencode/agents/**", payload["scope_in"])
        self.assertIn("reviewer", " ".join(payload["evidence"]))
        self.assertIn(".claude/**", payload["scope_out"])

    def test_claude_owned_skills_are_named_not_owned(self):
        project = os.path.join(self.root, "claude-only")
        os.makedirs(project)
        write(project, ".claude/skills/foreign/SKILL.md",
              "---\ndescription: foreign\n---\n")
        report = design_module.design(survey_module.survey(project))
        self.assertNotIn("payload", [item["slug"] for item in report["roles"]])
        self.assertIn("foreign", " ".join(report["notes"]))
        self.assertIn("read-through", " ".join(report["notes"]))


class Range(TempCase):
    def test_a_rich_project_reports_within_the_bound(self):
        write(self.root, "package.json", json.dumps({
            "scripts": {"test": "node t.js", "build": "node b.js"}}))
        write(self.root, "src/app.js", "1\n")
        write(self.root, "src/app.css", "body{}\n")
        write(self.root, "test/a.js", "2\n")
        write(self.root, "db/schema.sql", "select 1;\n")
        write(self.root, "README.md", "# demo\n")
        write(self.root, ".opencode/skills/reviewer/SKILL.md",
              "---\ndescription: review\n---\n")
        report = self.proposed()
        self.assertEqual(
            ["engineering", "quality", "documentation", "design", "data", "payload"],
            [item["slug"] for item in report["roles"]])
        self.assertLessEqual(report["range"]["proposed"], report["range"]["max"])
        self.assertGreaterEqual(report["range"]["proposed"], report["range"]["min"])


class CommandLine(TempCase):
    def test_json_mode_is_the_same_design(self):
        write(self.root, "src/app.py", "print(1)\n")
        proc = subprocess.Popen(
            [sys.executable, "-m", "owf.audit.design", "--root", self.root,
             "--json"],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        out, err = proc.communicate(timeout=30)
        self.assertEqual(0, proc.returncode, err)
        data = json.loads(out)
        self.assertEqual(["engineering"],
                         [item["slug"] for item in data["roles"]])
        self.assertIn("range", data)

    def test_a_missing_directory_exits_nonzero(self):
        proc = subprocess.Popen(
            [sys.executable, "-m", "owf.audit.design", "--root",
             os.path.join(self.root, "absent")],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        proc.communicate(timeout=30)
        self.assertEqual(2, proc.returncode)


if __name__ == "__main__":
    unittest.main(verbosity=2)
