#!/usr/bin/env python3
"""The auditable fixture, end to end: audit -> hire -> conflict -> org -> roster -> lint.

10.11. Every earlier item proved one command. This runs them against one small repo with a
real test command, in the order a person would: propose, write, hire, edit by hand, delete,
reconcile. The fixture is copied first, so the tree under `tests/fixtures/` is never mutated.
"""

import contextlib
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
from owf.audit import lint as lint_module  # noqa: E402
from owf.audit import org as org_module  # noqa: E402
from owf.audit import roster as roster_module  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "auditable-project")
CHECK = "bash tests/run.sh"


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


def read(path):
    with open(path, "r") as handle:
        return handle.read()


class AuditableProject(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-e2e-")
        self.project = os.path.join(self.root, "project")
        shutil.copytree(FIXTURE, self.project)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def path(self, rel):
        return os.path.join(self.project, rel)

    def audit(self, *extra):
        return quiet(audit_cli.run, ["--root", self.project] + list(extra))

    def hire(self, slug):
        return quiet(hire_module.run, ["--root", self.project, slug])

    def run_command(self, call, *extra):
        return quiet(call, ["--root", self.project] + list(extra))

    def test_the_fixture_itself_passes_its_own_check(self):
        proc = subprocess.Popen(["bash", "tests/run.sh"], cwd=self.project,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                universal_newlines=True)
        out, err = proc.communicate(timeout=120)
        self.assertEqual(0, proc.returncode, err)
        self.assertIn("fixture-check ok", out)

    def test_review_proposes_roles_with_the_real_command(self):
        code, out, err = self.audit()
        self.assertEqual(0, code, err)
        self.assertFalse(os.path.exists(self.path(".opencode")),
                         "a review wrote into the project")
        for slug in ("engineering", "quality", "documentation"):
            self.assertIn(slug, out)
        self.assertIn(CHECK, out)

    def test_execute_writes_the_chart_and_the_config(self):
        code, out, err = self.audit("--execute")
        self.assertEqual(0, code, err)
        self.assertTrue(os.path.isfile(self.path(".opencode/workforce/org-chart.md")))
        self.assertTrue(os.path.isfile(self.path(".opencode/workforce/org-config.md")))
        chart = read(self.path(".opencode/workforce/org-chart.md"))
        self.assertIn("| engineering |", chart)
        self.assertIn(CHECK, chart)

    def test_hire_writes_permissions_that_match_the_scope(self):
        self.audit("--execute")
        code, out, err = self.hire("engineering")
        self.assertEqual(0, code, err)
        agent = read(self.path(".opencode/agents/engineering.md"))
        self.assertIn("mode: subagent", agent)
        self.assertIn('action: "edit"\n    resource: "**/*.py"\n    effect: "allow"', agent)
        self.assertIn('action: "edit"\n    resource: "tests/**"\n    effect: "deny"', agent)
        self.assertIn('action: "subagent"\n    resource: "*"\n    effect: "deny"', agent)
        self.assertIn("- Check: `%s`" % CHECK, agent)

    def test_a_hand_edited_agent_is_a_conflict_not_an_overwrite(self):
        self.audit("--execute")
        self.hire("engineering")
        path = self.path(".opencode/agents/engineering.md")
        read_text = read(path)
        with open(path, "w") as handle:
            handle.write(read_text + "\n- A line I added by hand.\n")
        edited = read(path)
        code, out, err = self.hire("engineering")
        self.assertEqual(1, code)
        self.assertIn("was edited since the hire wrote it", err)
        self.assertEqual(edited, read(path))

    def test_org_reports_drift_after_one_file_is_deleted(self):
        self.audit("--execute")
        for slug in ("engineering", "quality", "documentation"):
            self.hire(slug)
        code, out, err = self.run_command(org_module.run)
        self.assertEqual(0, code, err)
        self.assertIn("drift   none", out)
        os.remove(self.path(".opencode/agents/quality.md"))
        code, out, err = self.run_command(org_module.run)
        self.assertEqual(1, code)
        self.assertIn("chart lists quality, no agent file", out)

    def test_org_reports_an_agent_with_no_chart_role(self):
        self.audit("--execute")
        for slug in ("engineering", "quality", "documentation"):
            self.hire(slug)
        with open(self.path(".opencode/agents/sales.md"), "w") as handle:
            handle.write("---\ndescription: sales\nmode: subagent\n---\n")
        code, out, err = self.run_command(org_module.run)
        self.assertEqual(1, code)
        self.assertIn("agent sales has no chart role", out)

    def test_the_roster_names_both_findings_and_recovers(self):
        self.audit("--execute")
        for slug in ("engineering", "quality", "documentation"):
            self.hire(slug)
        os.remove(self.path(".opencode/agents/quality.md"))
        code, out, err = self.run_command(roster_module.run)
        self.assertEqual(1, code)
        self.assertIn("no agent file", out)
        code, out, err = self.run_command(roster_module.run, "--write")
        self.assertTrue(os.path.isfile(self.path(".opencode/workforce/roster.md")))
        self.hire("quality")
        code, out, err = self.run_command(roster_module.run)
        self.assertEqual(0, code, err)
        self.assertIn("roster: OK", out)

    def test_every_generated_check_can_run(self):
        self.audit("--execute")
        for slug in ("engineering", "quality", "documentation"):
            self.hire(slug)
        code, out, err = self.run_command(lint_module.run)
        self.assertEqual(0, code, err)
        self.assertIn("agents  3 checked", out)
        self.assertIn("lint: OK", out)

    def test_the_whole_sequence_leaves_one_clean_company(self):
        self.audit("--execute")
        for slug in ("engineering", "quality", "documentation"):
            self.hire(slug)
        self.run_command(roster_module.run, "--write")
        code, out, err = self.run_command(org_module.run)
        self.assertEqual(0, code, err)
        code, out, err = self.run_command(lint_module.run)
        self.assertEqual(0, code, err)
        page = read(self.path(".opencode/workforce/roster.md"))
        self.assertIn("| engineering |", page)
        self.assertIn("Findings: none.", page)


if __name__ == "__main__":
    unittest.main(verbosity=2)
