#!/usr/bin/env python3
"""The roster: who works here, one line per role, reconciled against the chart.

10.10. The failure this test guards is the upstream's own: a roster that silently
drops what it could not parse. A ghost, an orphan, an agent the host cannot load
(F13) and a check that disagrees with the chart are each a row.
"""

import contextlib
import hashlib
import io
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import cli as audit_cli  # noqa: E402
from owf.audit import hire as hire_module  # noqa: E402
from owf.audit import roster as roster_module  # noqa: E402

LIST_AGENT = """\
---
description: "Sales for the fixture"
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

- IN: docs/**

## Verification

- Check: `bash tests/run.sh` - expect exit 0.
"""


def write(path, text):
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)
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
    old_out, old_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = out, err
    try:
        code = call(argv)
    finally:
        sys.stdout, sys.stderr = old_out, old_err
    return code, out.getvalue(), err.getvalue()


class Project(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-roster-")
        write(os.path.join(self.root, "src", "app.py"), "print(1)\n")
        write(os.path.join(self.root, "tests", "run.sh"),
              "#!/usr/bin/env bash\nexit 0\n")
        write(os.path.join(self.root, "README.md"), "# demo\n")
        code, out, err = quiet(audit_cli.run, ["--root", self.root, "--execute"])
        self.assertEqual(0, code, err)
        for slug in ("engineering", "quality", "documentation"):
            code, out, err = quiet(hire_module.run, ["--root", self.root, slug])
            self.assertEqual(0, code, err)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def agent(self, slug):
        return os.path.join(self.root, ".opencode", "agents", slug + ".md")

    def page(self):
        return os.path.join(self.root, ".opencode", "workforce", "roster.md")

    def roster(self, *extra):
        return quiet(roster_module.run, ["--root", self.root] + list(extra))


class Rows(Project):
    def test_one_line_per_chart_role(self):
        code, out, err = self.roster()
        self.assertEqual(0, code, err)
        self.assertIn("chart   .opencode/workforce/org-chart.md (3 role(s))", out)
        for slug in ("engineering", "quality", "documentation"):
            self.assertIn(slug, out)
        self.assertIn("Check bash tests/run.sh", out)
        self.assertIn("roster: OK", out)

    def test_a_role_with_no_command_says_none_found(self):
        code, out, err = self.roster()
        line = [row for row in out.splitlines() if "documentation" in row][0]
        self.assertIn("none found", line)
        self.assertNotIn("no check", line)

    def test_a_tier_that_may_spawn_is_shown(self):
        text = read(self.agent("engineering")).replace(
            'action: "subagent"\n    resource: "*"\n    effect: "deny"',
            'action: "subagent"\n    resource: "*"\n    effect: "allow"')
        write(self.agent("engineering"), text)
        data = roster_module.build(self.root)
        state = data["states"]["engineering"]
        self.assertTrue(state["spawns"])


class Findings(Project):
    def test_a_ghost_is_named_not_omitted(self):
        os.remove(self.agent("quality"))
        code, out, err = self.roster()
        self.assertEqual(1, code)
        self.assertIn("quality", out)
        self.assertIn("no agent file", out)
        self.assertIn("ghost", roster_module.render(roster_module.build(self.root)))

    def test_an_orphan_is_named(self):
        write(self.agent("sales"), LIST_AGENT)
        code, out, err = self.roster()
        self.assertEqual(1, code)
        self.assertIn("sales", out)
        self.assertIn("no chart role", out)

    def test_a_map_form_agent_is_unloadable(self):
        write(self.agent("sales"), LIST_AGENT.replace(
            """permissions:
  - action: "*"
    resource: "*"
    effect: "deny"
  - action: "read"
    resource: "*"
    effect: "allow"
""", "permissions:\n  read: allow\n"))
        code, out, err = self.roster()
        self.assertEqual(1, code)
        self.assertIn("permissions is a map", out)

    def test_a_check_that_disagrees_with_the_chart_is_drift(self):
        text = read(self.agent("engineering")).replace(
            "- Check: `bash tests/run.sh`", "- Check: `bash tests/other.sh`")
        write(self.agent("engineering"), text)
        code, out, err = self.roster()
        self.assertEqual(1, code)
        self.assertIn("chart says `bash tests/run.sh`", out)
        self.assertIn("the agent runs `bash tests/other.sh`", out)

    def test_findings_are_rows_in_the_page(self):
        os.remove(self.agent("quality"))
        data = roster_module.build(self.root)
        page = roster_module.render(data)
        self.assertIn("- **ghost** `quality`", page)
        self.assertIn("## Findings", page)


class Writing(Project):
    def test_write_writes_the_page_and_second_run_is_same(self):
        code, out, err = self.roster("--write")
        self.assertEqual(0, code, err)
        self.assertIn("(written)", out)
        self.assertTrue(os.path.isfile(self.page()))
        page = read(self.page())
        self.assertIn("<!-- AUTO-GENERATED by owf roster.", page)
        self.assertIn("| Employee | T | Department | Chart | Check | Spawns |", page)
        self.assertIn("## Not claimed here", page)
        code, out, err = self.roster("--write")
        self.assertEqual(0, code, err)
        self.assertIn("(same)", out)

    def test_a_hand_edited_page_is_a_conflict(self):
        self.roster("--write")
        before = read(self.page())
        write(self.page(), before + "\nA line I added by hand.\n")
        edited = read(self.page())
        code, out, err = self.roster("--write")
        self.assertEqual(1, code)
        self.assertIn("(conflict)", out)
        self.assertIn("nothing was overwritten", err)
        self.assertEqual(edited, read(self.page()))

    def test_nothing_is_written_without_the_flag(self):
        before = snapshot(self.root)
        self.roster()
        self.assertEqual(before, snapshot(self.root))

    def test_the_page_names_what_it_does_not_claim(self):
        self.roster("--write")
        page = read(self.page())
        self.assertIn("cold read", page)
        self.assertIn("owf hire --probe", page)
        self.assertIn("one model is inherited", page)


class Gating(unittest.TestCase):
    def test_a_project_without_a_chart_exits_two(self):
        root = tempfile.mkdtemp(prefix="owf-roster-bare-")
        try:
            code, out, err = quiet(roster_module.run, ["--root", root])
            self.assertEqual(2, code)
            self.assertIn("run `owf audit --execute` first", err)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_a_bad_root_exits_two(self):
        code, out, err = quiet(roster_module.run,
                               ["--root", "/nonexistent/owf-roster"])
        self.assertEqual(2, code)


class ChartCell(unittest.TestCase):
    def test_a_command_keeps_the_text_before_the_source_suffix(self):
        self.assertEqual(
            "bash tests/run.sh",
            roster_module.chart_command("bash tests/run.sh (tests/run.sh test runner)"))

    def test_a_cd_prefix_is_kept(self):
        self.assertEqual(
            "cd tests && bash run.sh",
            roster_module.chart_command("cd tests && bash run.sh (in tests)"))

    def test_none_found_is_not_a_command(self):
        self.assertIsNone(roster_module.chart_command("none found: no docs build"))


class Dispatcher(Project):
    def test_bin_owf_roster_reaches_the_module(self):
        import subprocess
        proc = subprocess.Popen(
            [os.path.join(ROOT, "bin", "owf"), "roster", "--root", self.root],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        out, err = proc.communicate(timeout=60)
        self.assertEqual(0, proc.returncode, err)
        self.assertIn("roster: OK", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
