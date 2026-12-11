#!/usr/bin/env python3
"""The org survey: it measures the project, it invents nothing, and it writes nothing.

Item 10.2 is narrow. The survey is the evidence `owf audit` designs roles from, so
the failure to catch is a plausible-looking number that no file or command produced:
a language count the walk never made, a test command the project never declared, an
absence omitted instead of reported, or a census that counted its own fixtures.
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
    """Every byte outside .git, so a read that wrote would fail a test."""
    out = {}
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            path = os.path.join(current, name)
            rel = os.path.relpath(path, root)
            with open(path, "rb") as handle:
                out[rel] = hashlib.sha256(handle.read()).hexdigest()
    return out


def git(root, *args):
    env = dict(os.environ)
    env.update({
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    })
    subprocess.check_call(["git", "-C", root] + list(args),
                          stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL,
                          env=env)


class TempCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-survey-")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def report(self):
        return survey_module.survey(self.root)

    def kinds(self, report, kind):
        return [item for item in report["commands"] if item["kind"] == kind]


class NodeProject(TempCase):
    def setUp(self):
        TempCase.setUp(self)
        write(self.root, "package.json", json.dumps({
            "name": "tiny",
            "scripts": {"test": "node test/app.js", "build": "node build.js",
                        "lint": "eslint src"},
        }))
        write(self.root, "src/app.js", "console.log('app')\n")
        write(self.root, "src/util.js", "module.exports = {}\n")
        write(self.root, "test/app.js", "require('../src/app')\n")
        write(self.root, "build.js", "// build\n")
        write(self.root, "README.md", "# tiny\n")
        write(self.root, "CLAUDE.md", "# rules\n\nkeep it small\n")
        write(self.root, "docs/guide.md", "guide\n")
        write(self.root, ".opencode/skills/reviewer/SKILL.md",
              "---\ndescription: review\n---\n")
        write(self.root, ".opencode/agents/qa.md",
              "---\nname: qa-lead\ndescription: tests\n---\nbody\n")
        git(self.root, "init", "-q")
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "first")

    def test_languages_come_from_a_walk_with_examples(self):
        languages = self.report()["languages"]
        javascript = [item for item in languages if item["language"] == "JavaScript"]
        self.assertEqual(1, len(javascript))
        self.assertEqual(4, javascript[0]["files"])
        self.assertIn("src/app.js", javascript[0]["examples"])
        dirs = dict((entry["path"], entry["files"])
                    for entry in javascript[0]["dirs"])
        self.assertEqual({".": 1, "src": 2, "test": 1}, dirs)

    def test_declared_scripts_are_the_commands(self):
        report = self.report()
        test = self.kinds(report, "test")
        self.assertEqual(1, len(test))
        self.assertEqual("npm test", test[0]["command"])
        self.assertIn("package.json scripts.test", test[0]["source"])
        build = self.kinds(report, "build")
        self.assertEqual("npm run build", build[0]["command"])
        self.assertEqual("npm run lint", self.kinds(report, "lint")[0]["command"])

    def test_skills_and_agents_are_found_with_their_paths(self):
        report = self.report()
        self.assertEqual(["reviewer"], [item["id"] for item in report["skills"]])
        self.assertIn(".opencode/skills/reviewer/SKILL.md",
                      report["skills"][0]["path"])
        self.assertEqual(["qa-lead"], [item["name"] for item in report["agents"]])
        self.assertIn(".opencode/agents/qa.md", report["agents"][0]["path"])

    def test_instruction_and_docs_are_measured_not_estimated(self):
        report = self.report()
        claude = [item for item in report["instructions"]
                  if item["name"] == "CLAUDE.md"][0]
        self.assertEqual(3, claude["lines"])
        self.assertGreater(claude["bytes"], 0)
        self.assertIn("README.md", [item["path"] for item in report["docs"]])
        self.assertEqual(1, report["doc_dirs"][0]["files"])
        tree = dict((item["path"], item["files"]) for item in report["top_dirs"])
        self.assertEqual({"src": 2, "test": 1, "docs": 1, ".opencode": 2}, tree)

    def test_git_history_is_measured(self):
        git_report = self.report()["git"]
        self.assertTrue(git_report["present"])
        self.assertTrue(git_report["owns_repo"])
        self.assertEqual(1, git_report["commits"])
        self.assertEqual(10, git_report["tracked"])

    def test_absence_is_reported(self):
        absent = self.report()["absent"]
        self.assertIn("no AGENTS.md", absent)
        self.assertNotIn("no CLAUDE.md", absent)
        self.assertNotIn("no test command", absent)
        self.assertNotIn("no project skills", absent)

    def test_survey_writes_nothing(self):
        before = snapshot(self.root)
        survey_module.survey(self.root)
        self.assertEqual(before, snapshot(self.root), "the survey wrote to the tree")


class BareProject(TempCase):
    def test_empty_directory_claims_nothing(self):
        report = self.report()
        self.assertEqual([], report["languages"])
        self.assertEqual([], report["manifests"])
        self.assertEqual([], report["commands"])
        self.assertEqual([], report["skills"])
        self.assertEqual([], report["agents"])
        self.assertFalse(report["git"]["present"])
        for expected in ("no manifest", "no test command", "no build command",
                          "no CLAUDE.md", "no AGENTS.md", "no README or changelog"):
            self.assertIn(expected, report["absent"])
        rendered = survey_module.render(report)
        self.assertIn("(none found)", rendered)
        self.assertIn("absent (what the roster may not claim)", rendered)


class MakeProject(TempCase):
    def test_make_targets_are_commands(self):
        write(self.root, "Makefile",
              ".PHONY: test build\n"
              "test:\n\techo ok\n"
              "build:\n\techo build\n")
        report = self.report()
        test = self.kinds(report, "test")
        self.assertEqual("make test", test[0]["command"])
        self.assertEqual("Makefile target test", test[0]["source"])
        self.assertEqual("make build", self.kinds(report, "build")[0]["command"])


class ShellSuite(TempCase):
    def test_a_named_runner_is_a_test_command(self):
        write(self.root, "tests/run.sh", "#!/usr/bin/env bash\nset -u\n")
        test = self.kinds(self.report(), "test")
        self.assertEqual(1, len(test))
        self.assertEqual("bash tests/run.sh", test[0]["command"])
        self.assertEqual("", test[0]["cwd"], "the runner path is root-relative")
        self.assertIn("tests/run.sh test runner", test[0]["source"])


class PytestProject(TempCase):
    def test_pytest_configuration_is_evidence_for_the_command(self):
        write(self.root, "pyproject.toml",
              "[tool.pytest.ini_options]\naddopts = \"-q\"\n")
        write(self.root, "tests/test_a.py", "def test_a():\n    assert True\n")
        test = self.kinds(self.report(), "test")
        self.assertEqual("python3 -m pytest", test[0]["command"])
        self.assertIn("pyproject.toml [tool.pytest", test[0]["source"])

    def test_no_config_means_no_invented_test_command(self):
        write(self.root, "tests/test_a.py", "def test_a():\n    assert True\n")
        self.assertEqual([], self.kinds(self.report(), "test"),
                         "a tests/ directory alone is not a declared command")


class DeclaredExclusions(TempCase):
    def test_a_declared_corpus_is_excluded_and_counted(self):
        write(self.root, ".censusignore", "fixtures/\nnever-matches/**\n")
        write(self.root, "src/app.py", "print('app')\n")
        write(self.root, "fixtures/broken.py", "this is deliberately malformed\n")
        report = self.report()
        python = [item for item in report["languages"]
                  if item["language"] == "Python"]
        self.assertEqual(1, python[0]["files"], "the fixture was counted")
        self.assertEqual(1, report["excluded"]["files"])
        patterns = dict((row["pattern"], row["matched"])
                        for row in report["excluded"]["patterns"])
        self.assertEqual(1, patterns["fixtures/"])
        self.assertEqual(0, patterns["never-matches/**"])
        self.assertIn("a dead pattern", survey_module.render(report))

    def test_no_censusignore_surveys_everything(self):
        write(self.root, "fixtures/broken.py", "malformed\n")
        report = self.report()
        self.assertEqual([], report["excluded"]["patterns"])
        self.assertEqual(1, report["languages"][0]["files"])

    def test_a_declared_pattern_applies_to_skill_discovery_too(self):
        write(self.root, ".censusignore", ".claude/skills/voice\n")
        write(self.root, ".claude/skills/voice/SKILL.md", "---\ndescription: v\n---\n")
        write(self.root, ".claude/skills/keep/SKILL.md", "---\ndescription: k\n---\n")
        report = self.report()
        self.assertEqual(["keep"], [item["id"] for item in report["skills"]])
        patterns = dict((row["pattern"], row["matched"])
                        for row in report["excluded"]["patterns"])
        self.assertEqual(1, patterns[".claude/skills/voice"],
                         "the same excluded path was counted twice")


@unittest.skipUnless(shutil.which("git"), "git is not on PATH")
class ParentRepository(TempCase):
    def test_a_parent_repository_is_reported_not_claimed(self):
        project = os.path.join(self.root, "project")
        os.makedirs(project)
        write(self.root, "README.md", "# parent\n")
        write(project, "app.py", "print('app')\n")
        git(self.root, "init", "-q")
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "first")
        info = survey_module.survey(project)["git"]
        self.assertTrue(info["present"])
        self.assertFalse(info["owns_repo"])
        self.assertEqual(1, info["commits"])
        self.assertIn("parent repository", info["reason"])


class CommandLine(TempCase):
    def test_json_mode_is_the_same_report(self):
        write(self.root, "pyproject.toml", "[tool.pytest.ini_options]\n")
        proc = subprocess.Popen(
            [sys.executable, "-m", "owf.audit.survey", "--root", self.root, "--json"],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        out, err = proc.communicate(timeout=30)
        self.assertEqual(0, proc.returncode, err)
        data = json.loads(out)
        self.assertEqual(os.path.realpath(self.root), data["root"])
        self.assertIn("commands", data)

    def test_a_missing_directory_exits_nonzero(self):
        proc = subprocess.Popen(
            [sys.executable, "-m", "owf.audit.survey", "--root",
             os.path.join(self.root, "absent")],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        proc.communicate(timeout=30)
        self.assertEqual(2, proc.returncode)


if __name__ == "__main__":
    unittest.main(verbosity=2)
