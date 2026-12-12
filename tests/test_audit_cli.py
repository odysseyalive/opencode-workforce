#!/usr/bin/env python3
"""`owf audit`: review writes nothing, execute writes twice-owned files, drift is reported.

Item 10.4 is narrow. The failures to catch are the ones the invariants name: a
review that quietly creates a file, a second run that clobbers the user's config,
a hand-edited chart overwritten, a declined project that is audited anyway, and a
bare project handed an empty org instead of the charter-first note.
"""

import contextlib
import hashlib
import io
import json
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
from owf.audit import cli as cli_module  # noqa: E402


def write(root, rel, text):
    path = os.path.join(root, rel)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)
    return path


def read(root, rel):
    with open(os.path.join(root, rel), "r") as handle:
        return handle.read()


def snapshot(root, skip_opencode=False):
    out = {}
    for current, dirs, files in os.walk(root):
        if skip_opencode:
            dirs[:] = [d for d in dirs if d not in (".git", ".opencode")]
        else:
            dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            path = os.path.join(current, name)
            rel = os.path.relpath(path, root)
            with open(path, "rb") as handle:
                out[rel] = hashlib.sha256(handle.read()).hexdigest()
    return out


def run_audit(root, *args):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli_module.run(["--root", root] + list(args))
    return code, out.getvalue(), err.getvalue()


class Project(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-audit-")
        write(self.root, "src/app.py", "print(1)\n")
        write(self.root, "tests/run.sh", "#!/usr/bin/env bash\nexit 0\n")
        write(self.root, "README.md", "# demo\n")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def execute(self, *args):
        return run_audit(self.root, "--execute", *args)


class Review(Project):
    def test_prints_the_chart_and_writes_nothing(self):
        before = snapshot(self.root)
        code, out, err = run_audit(self.root)
        self.assertEqual(0, code, err)
        self.assertIn("# Org Chart", out)
        self.assertIn("AUTO-GENERATED", out)
        self.assertRegex(out, r"Generated: \d{4}-\d{2}-\d{2}")
        self.assertIn("## Mechanicals", out)
        self.assertIn("bash tests/run.sh", out)
        self.assertIn("review: nothing written", out)
        self.assertEqual(before, snapshot(self.root))
        self.assertFalse(os.path.exists(os.path.join(self.root, ".opencode")))

    def test_help_names_review_as_the_default(self):
        code, out, err = run_audit(self.root, "--help")
        self.assertEqual(0, code)
        self.assertIn("--review   (default)", out)


class Execute(Project):
    def test_writes_the_config_once_and_the_chart(self):
        outside = snapshot(self.root, skip_opencode=True)
        code, out, err = self.execute()
        self.assertEqual(0, code, err)
        self.assertIn("wrote   .opencode/workforce/org-config.md", out)
        self.assertIn("wrote   .opencode/workforce/org-chart.md", out)
        config = read(self.root, chart_module.CONFIG)
        self.assertIn("<!-- org-setup: configured -->", config)
        with open(os.path.join(ROOT, "VERSION")) as handle:
            version = handle.read().strip()
        self.assertIn("<!-- org-config-version: %s -->" % version, config)
        self.assertIn("| Engineering |", config)
        self.assertIn("| Quality |", config)
        self.assertNotIn("org-setup: unset | configured", config,
                         "the template's documentation fence survived")
        chart = read(self.root, chart_module.CHART)
        self.assertIn("| engineering | Engineering | 3 (IC) |", chart)
        self.assertIn("bash tests/run.sh", chart)
        self.assertEqual(outside, snapshot(self.root, skip_opencode=True),
                         "execute wrote outside .opencode")
        self.assertFalse(os.path.exists(os.path.join(self.root, ".claude")))
        self.assertFalse(os.path.exists(os.path.join(self.root, "CLAUDE.md")))
        record = json.loads(read(self.root, chart_module.RECORD))
        self.assertIn(chart_module.CHART, record["generated"])
        self.assertEqual(64, len(record["generated"][chart_module.CHART]["sha256"]))

    def test_read_config_round_trips(self):
        self.execute()
        config = chart_module.read_config(self.root)
        self.assertEqual("configured", config["setup"])
        with open(os.path.join(ROOT, "VERSION")) as handle:
            self.assertEqual(handle.read().strip(), config["version"])
        self.assertEqual(["Engineering", "Quality", "Documentation"],
                         config["departments"])

    def test_a_second_run_rewrites_nothing(self):
        code, _, err = self.execute()
        self.assertEqual(0, code, err)
        config = read(self.root, chart_module.CONFIG)
        chart = read(self.root, chart_module.CHART)
        code, out, err = self.execute()
        self.assertEqual(0, code, err)
        self.assertIn("same    .opencode/workforce/org-chart.md", out)
        self.assertIn("drift   org-config.md already exists", out)
        self.assertEqual(config, read(self.root, chart_module.CONFIG))
        self.assertEqual(chart, read(self.root, chart_module.CHART))

    def test_existing_config_is_never_rewritten_and_drift_is_named(self):
        self.execute()
        edited = read(self.root, chart_module.CONFIG) + "<!-- user note -->\n"
        with open(os.path.join(self.root, chart_module.CONFIG), "w") as handle:
            handle.write(edited)
        write(self.root, "src/app.css", "body {}\n")
        code, out, err = self.execute()
        self.assertEqual(0, code, err)
        self.assertEqual(edited, read(self.root, chart_module.CONFIG))
        self.assertIn("drift   org-config.md already exists", out)
        self.assertIn("missing department Design", out)
        self.assertIn("| design | Design |", read(self.root, chart_module.CHART))

    def test_unset_config_is_reported_not_rewritten(self):
        path = write(self.root, chart_module.CONFIG,
                     "<!-- org-setup: unset -->\n## Departments\n")
        before = read(self.root, chart_module.CONFIG)
        code, out, err = self.execute()
        self.assertEqual(0, code, err)
        self.assertIn("unset", out)
        self.assertEqual(before, read(self.root, chart_module.CONFIG))
        self.assertTrue(os.path.exists(os.path.join(self.root, chart_module.CHART)))
        self.assertTrue(os.path.exists(path))

    def test_hand_edited_chart_is_a_conflict(self):
        self.execute()
        path = os.path.join(self.root, chart_module.CHART)
        with open(path, "a") as handle:
            handle.write("<!-- user note -->\n")
        edited = read(self.root, chart_module.CHART)
        code, out, err = self.execute()
        self.assertEqual(1, code)
        self.assertIn("edited since the audit wrote it", err)
        self.assertEqual(edited, read(self.root, chart_module.CHART))


class Declined(Project):
    def test_declined_silences_review_and_execute(self):
        write(self.root, chart_module.CONFIG,
              "<!-- org-setup: declined -->\n## Departments\n")
        before = snapshot(self.root)
        for args in ((), ("--execute",)):
            code, out, err = run_audit(self.root, *args)
            self.assertEqual(0, code, err)
            self.assertIn("declined", out)
            self.assertEqual(before, snapshot(self.root), "declined run wrote")


class Bare(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-audit-bare-")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_no_evidence_means_no_org_and_nothing_written(self):
        code, out, err = run_audit(self.root, "--execute")
        self.assertEqual(1, code)
        self.assertIn("no roles were proposed", err)
        self.assertIn("charter-first", err)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".opencode")))

    def test_review_still_reports_the_charter_first_note(self):
        code, out, err = run_audit(self.root)
        self.assertEqual(0, code, err)
        self.assertIn("No roles were proposed.", out)


class Dispatcher(Project):
    def test_bin_owf_audit_reaches_the_cli(self):
        proc = subprocess.Popen(
            [os.path.join(ROOT, "bin", "owf"), "audit", "--root", self.root],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        out, err = proc.communicate(timeout=60)
        self.assertEqual(0, proc.returncode, err)
        self.assertIn("# Org Chart", out)
        with open(os.path.join(ROOT, "VERSION")) as handle:
            version = handle.read().strip()
        self.assertIn("owf-version: %s" % version, out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
