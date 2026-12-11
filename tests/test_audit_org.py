#!/usr/bin/env python3
"""`owf org`: the chart and the agent files agree, or every disagreement is named.

Item 10.7 is narrow. The chart is a derived cache and `.opencode/agents/` is the
set of roles that exist, so either direction of drift is a finding: a chart role
with no seat, and a seat the chart cannot show. A detector that prints nothing on
a clean tree must also print `none`, or silence is indistinguishable from not
running.
"""

import contextlib
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import cli as audit_cli  # noqa: E402
from owf.audit import hire as hire_module  # noqa: E402
from owf.audit import org as org_module  # noqa: E402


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


def run_audit(root):
    code, out, err = quiet(audit_cli.run, ["--root", root, "--execute"])
    assert code == 0, err


class Project(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-org-")
        write(self.root, "src/app.py", "print(1)\n")
        write(self.root, "tests/run.sh", "#!/usr/bin/env bash\nexit 0\n")
        write(self.root, "README.md", "# demo\n")
        run_audit(self.root)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def hire_all(self):
        for slug in ("engineering", "quality", "documentation"):
            code, out, err = quiet(hire_module.run,
                                   ["--root", self.root, slug])
            self.assertEqual(0, code, err)

    def org(self):
        return quiet(org_module.run, ["--root", self.root])


class Clean(Project):
    def test_a_clean_org_says_none_and_exits_zero(self):
        self.hire_all()
        code, out, err = self.org()
        self.assertEqual(0, code, err)
        self.assertIn("(3 role(s))", out)
        self.assertIn("(3 file(s))", out)
        self.assertIn("drift   none", out)

    def test_org_writes_nothing(self):
        self.hire_all()
        before = snapshot(self.root)
        self.org()
        self.assertEqual(before, snapshot(self.root))

    def test_a_non_markdown_file_is_not_an_agent(self):
        self.hire_all()
        write(self.root, ".opencode/agents/notes.txt", "not an agent\n")
        code, out, err = self.org()
        self.assertEqual(0, code, err)
        self.assertIn("drift   none", out)


class Drift(Project):
    def test_a_chart_role_with_no_agent_is_named(self):
        self.hire_all()
        os.remove(os.path.join(self.root, ".opencode", "agents", "quality.md"))
        code, out, err = self.org()
        self.assertEqual(1, code)
        self.assertIn("drift   chart lists quality, no agent file", out)

    def test_an_agent_with_no_chart_role_is_named(self):
        self.hire_all()
        write(self.root, ".opencode/agents/sales.md",
              "---\ndescription: sales\nmode: subagent\n---\n")
        code, out, err = self.org()
        self.assertEqual(1, code)
        self.assertIn("drift   agent sales has no chart role", out)

    def test_both_directions_are_reported_in_one_run(self):
        self.hire_all()
        os.remove(os.path.join(self.root, ".opencode", "agents", "quality.md"))
        write(self.root, ".opencode/agents/sales.md",
              "---\ndescription: sales\nmode: subagent\n---\n")
        code, out, err = self.org()
        self.assertEqual(1, code)
        self.assertIn("chart lists quality", out)
        self.assertIn("agent sales has no chart role", out)

    def test_no_hires_yet_is_three_missing_roles(self):
        code, out, err = self.org()
        self.assertEqual(1, code)
        self.assertEqual(3, out.count("no agent file"))


class Gating(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-org-bare-")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_no_chart_is_refused(self):
        code, out, err = quiet(org_module.run, ["--root", self.root])
        self.assertEqual(2, code)
        self.assertIn("run `owf audit --execute` first", err)

    def test_a_missing_directory_exits_two(self):
        code, out, err = quiet(org_module.run,
                               ["--root", os.path.join(self.root, "absent")])
        self.assertEqual(2, code)


class Dispatcher(Project):
    def test_bin_owf_org_reaches_the_module(self):
        self.hire_all()
        proc = subprocess.Popen(
            [os.path.join(ROOT, "bin", "owf"), "org", "--root", self.root],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        out, err = proc.communicate(timeout=60)
        self.assertEqual(0, proc.returncode, err)
        self.assertIn("drift   none", out)


class Command(unittest.TestCase):
    def test_owf_command_routes_the_org_subcommands(self):
        with open(os.path.join(ROOT, "owf", "commands", "owf.md")) as handle:
            text = handle.read()
        for needle in ("`owf audit`", "`owf org`", "`owf hire <role>`"):
            self.assertIn(needle, text)
        self.assertIn("Exit 1 means", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
