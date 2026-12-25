#!/usr/bin/env python3
"""wf-text-scan reads the project's .opencode anchor and ignores CLAUDE_PROJECT_DIR.

The project tightens a text-eval rule in
`.opencode/skills/text-eval/CATALOG-ANCHOR.md`. An earlier path pointed at `.claude`
and defaulted the root to `CLAUDE_PROJECT_DIR`, so an OpenCode project's anchor was
never read.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SCRIPT = os.path.join(ROOT, "owf", "skills", "text-eval", "bin", "wf-text-scan")
ANCHOR = "<!-- origin: user | added: 2026-11-10 | text-scan: em-dash=0 -->\n"


def write(path, text):
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)
    with open(path, "w") as handle:
        handle.write(text)


def scan(args=(), cwd=None, env=None, text="a \u2014 b\n"):
    proc = subprocess.Popen(
        [sys.executable, SCRIPT] + list(args),
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        universal_newlines=True, cwd=cwd, env=env)
    out, err = proc.communicate(text)
    return proc.returncode, out, err


class Anchor(unittest.TestCase):
    def test_the_project_opencode_anchor_governs_the_scan(self):
        root = tempfile.mkdtemp(prefix="owf-text-root-")
        self.addCleanup(shutil.rmtree, root, True)
        anchor = os.path.join(root, ".opencode", "skills", "text-eval",
                              "CATALOG-ANCHOR.md")
        write(anchor, ANCHOR)
        env = dict(os.environ)
        env.pop("OWF_PROJECT_DIR", None)
        env.pop("CLAUDE_PROJECT_DIR", None)
        code, out, err = scan(["--root", root, "-"], env=env)
        self.assertEqual(1, code, out + err)
        self.assertIn("House rules: " + anchor, out)
        self.assertIn("em-dash=0", out)
        self.assertIn("MUST FIX", out)

    def test_the_default_root_does_not_follow_claude_project_dir(self):
        real = tempfile.mkdtemp(prefix="owf-text-real-")
        decoy = tempfile.mkdtemp(prefix="owf-text-decoy-")
        self.addCleanup(shutil.rmtree, real, True)
        self.addCleanup(shutil.rmtree, decoy, True)
        real_anchor = os.path.join(real, ".opencode", "skills", "text-eval",
                                   "CATALOG-ANCHOR.md")
        write(real_anchor, ANCHOR)
        # The decoy catches either old behaviour: the old `.claude` anchor path
        # (tight rule) and a root that follows CLAUDE_PROJECT_DIR (looser rule ignored).
        write(os.path.join(decoy, ".claude", "skills", "text-eval",
                           "CATALOG-ANCHOR.md"), ANCHOR)
        write(os.path.join(decoy, ".opencode", "skills", "text-eval",
                           "CATALOG-ANCHOR.md"),
              "<!-- origin: user | added: 2026-11-10 | text-scan: em-dash=1 -->\n")
        env = dict(os.environ)
        env.pop("OWF_PROJECT_DIR", None)
        env["CLAUDE_PROJECT_DIR"] = decoy
        code, out, err = scan(["-"], cwd=real, env=env)
        self.assertEqual(1, code, out + err)
        self.assertIn("House rules: " + real_anchor, out)
        self.assertNotIn(decoy, out)

    def test_the_script_names_no_claude_anchor_or_project_dir(self):
        with open(SCRIPT, "r") as handle:
            text = handle.read()
        self.assertNotIn("CLAUDE_PROJECT_DIR", text)
        self.assertNotIn(".claude/", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
