#!/usr/bin/env python3
"""The verification lint: a check must be a command that can run, or none found.

Item 10.8 is narrow. The upstream shipped `"Review the output for quality"` as a
check and a generated handbook that names a command nobody can run looks verified.
This lint reads each agent's Verification and refuses a prose sentence, a
placeholder, a missing script, a bad `cd` target, and a bare `none found` with no
reason behind it.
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

from owf.audit import cli as audit_cli  # noqa: E402
from owf.audit import hire as hire_module  # noqa: E402
from owf.audit import lint as lint_module  # noqa: E402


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


def quiet(call, argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = call(argv)
    return code, out.getvalue(), err.getvalue()


class Project(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-lint-")
        write(self.root, "src/app.py", "print(1)\n")
        write(self.root, "tests/run.sh", "#!/usr/bin/env bash\nexit 0\n")
        write(self.root, "README.md", "# demo\n")
        code, out, err = quiet(audit_cli.run, ["--root", self.root, "--execute"])
        self.assertEqual(0, code, err)
        for slug in ("engineering", "quality", "documentation"):
            code, out, err = quiet(hire_module.run, ["--root", self.root, slug])
            self.assertEqual(0, code, err)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def path(self, slug):
        return os.path.join(self.root, ".opencode", "agents", slug + ".md")

    def set_check(self, slug, command):
        text = read(self.path(slug))
        line = "- Check: `%s` - expect exit 0." % command
        if re.search(r"(?m)^-\s+Check:.*$", text):
            text = re.sub(r"(?m)^-\s+Check:.*$", line, text, count=1)
        else:
            text = re.sub(r"(?m)^Verification: none found.*$",
                          line, text, count=1)
        write(self.root, os.path.relpath(self.path(slug), self.root), text)

    def lint(self):
        return quiet(lint_module.run, ["--root", self.root])


class Clean(Project):
    def test_generated_agents_pass(self):
        code, out, err = self.lint()
        self.assertEqual(0, code, err)
        self.assertIn("agents  3 checked", out)
        self.assertIn("none found - no documentation check", out)
        self.assertIn("lint: OK", out)

    def test_lint_writes_nothing(self):
        before = snapshot(self.root)
        self.lint()
        self.assertEqual(before, snapshot(self.root))

    def test_no_agents_is_a_zero_count_not_a_silent_pass(self):
        shutil.rmtree(os.path.join(self.root, ".opencode", "agents"))
        code, out, err = self.lint()
        self.assertEqual(0, code, err)
        self.assertIn("agents  0 checked", out)
        self.assertIn("lint: OK", out)


class Findings(Project):
    def finding(self):
        code, out, err = self.lint()
        self.assertEqual(1, code)
        self.assertIn("lint: FAILED (1 finding(s))", out)
        return out

    def test_prose_is_not_a_command(self):
        self.set_check("engineering", "Review the output for quality")
        out = self.finding()
        self.assertIn("not on PATH: Review", out)

    def test_a_missing_script_is_a_finding(self):
        self.set_check("engineering", "bash missing.sh")
        out = self.finding()
        self.assertIn("does not exist: missing.sh", out)

    def test_a_missing_cd_target_is_a_finding(self):
        self.set_check("engineering", "cd nowhere && bash tests/run.sh")
        out = self.finding()
        self.assertIn("cd target does not exist: nowhere", out)

    def test_a_placeholder_is_a_finding(self):
        self.set_check("engineering", "<exact command>")
        out = self.finding()
        self.assertIn("placeholder", out)

    def test_an_empty_backtick_is_a_finding(self):
        text = read(self.path("engineering"))
        text = re.sub(r"(?m)^-\s+Check:.*$", "- Check: ``", text, count=1)
        write(self.root, os.path.relpath(self.path("engineering"), self.root), text)
        out = self.finding()
        self.assertIn("no literal Check command", out)

    def test_none_found_without_a_reason_is_a_finding(self):
        text = read(self.path("documentation"))
        text = text.replace("Verification: none found - no documentation check "
                            "command was found (no markdown lint or docs build "
                            "is declared)", "Verification: none found")
        write(self.root, os.path.relpath(self.path("documentation"), self.root),
              text)
        out = self.finding()
        self.assertIn("without the reason", out)

    def test_a_missing_section_is_a_finding(self):
        text = read(self.path("engineering"))
        start = text.index("## Verification")
        end = text.index("## Guardrails")
        text = text[:start] + text[end:]
        write(self.root, os.path.relpath(self.path("engineering"), self.root), text)
        out = self.finding()
        self.assertIn("no ## Verification section", out)

    def test_a_bad_regression_is_a_finding(self):
        text = read(self.path("engineering"))
        marker = "- Regression:"
        if marker in text:
            text = re.sub(r"(?m)^-\s+Regression:.*$",
                          "- Regression: `bash missing.sh` - expect exit 0.",
                          text, count=1)
        else:
            text = text.replace(
                "- Check: `bash tests/run.sh` - expect exit 0.",
                "- Check: `bash tests/run.sh` - expect exit 0.\n"
                "- Regression: `bash missing.sh` - expect exit 0.", 1)
        write(self.root, os.path.relpath(self.path("engineering"), self.root), text)
        out = self.finding()
        self.assertIn("Regression `bash missing.sh`", out)


class Valid(Project):
    def test_a_cd_prefix_with_an_existing_target_passes(self):
        self.set_check("engineering", "cd tests && bash run.sh")
        code, out, err = self.lint()
        self.assertEqual(0, code, err)
        self.assertIn("lint: OK", out)

    def test_a_relative_executable_path_passes(self):
        self.set_check("engineering", "./tests/run.sh")
        code, out, err = self.lint()
        self.assertEqual(0, code, err)
        self.assertIn("lint: OK", out)

    def test_a_module_invocation_is_not_a_missing_script(self):
        self.set_check("engineering", "python3 -m pytest tests")
        code, out, err = self.lint()
        self.assertEqual(0, code, err)
        self.assertIn("lint: OK", out)


class Gating(unittest.TestCase):
    def test_a_missing_directory_exits_two(self):
        root = tempfile.mkdtemp(prefix="owf-lint-bare-")
        try:
            code, out, err = quiet(lint_module.run,
                                   ["--root", os.path.join(root, "absent")])
            self.assertEqual(2, code)
        finally:
            shutil.rmtree(root, ignore_errors=True)


class Dispatcher(Project):
    def test_bin_owf_lint_reaches_the_module(self):
        proc = subprocess.Popen(
            [os.path.join(ROOT, "bin", "owf"), "lint", "--root", self.root],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        out, err = proc.communicate(timeout=60)
        self.assertEqual(0, proc.returncode, err)
        self.assertIn("lint: OK", out)


class Command(unittest.TestCase):
    def test_owf_command_routes_the_lint(self):
        with open(os.path.join(ROOT, "owf", "commands", "owf.md")) as handle:
            text = handle.read()
        self.assertIn("`owf lint`", text)
        self.assertIn("Exit 1 means a generated Verification cannot run", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
