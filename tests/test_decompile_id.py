#!/usr/bin/env python3
"""decompile's identify script names what built an executable, from fixtures with no real bytes.

Each case in tests/fixtures/decompile-id/expectations.json runs `wf-decompile-id` on that case's
`sample.exe`, from a copy of the case folder, and checks the exit code, every `want` line and the
absence of every `not` line. An `env` value of null unsets the variable; `${TREE}` is the copy's
path. The cases and the generator (`make.py`) are carried from claude-workforce's
`fixtures/scripts/decompile-id-*` at 2670d1d8; `test_fixtures_regenerate` proves the generator
still writes the committed bytes.

The defect: a plan that names a packer or compiler nobody checked, then spends a day working
around the wrong one (`owf/skills/decompile/references/traps.md` § 2).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SCRIPT = os.path.join(ROOT, "owf", "skills", "decompile", "bin", "wf-decompile-id")
CASES = os.path.join(ROOT, "tests", "fixtures", "decompile-id")


def load():
    with open(os.path.join(CASES, "expectations.json")) as handle:
        return json.load(handle)


class Identify(unittest.TestCase):
    def test_every_case(self):
        cases = load()
        self.assertEqual(11, len(cases), sorted(cases))
        for name, row in sorted(cases.items()):
            with self.subTest(case=name), tempfile.TemporaryDirectory() as tmp:
                tree = os.path.join(tmp, name)
                shutil.copytree(os.path.join(CASES, name), tree)
                env = dict(os.environ)
                for key, value in row.get("env", {}).items():
                    if value is None:
                        env.pop(key, None)
                    else:
                        env[key] = value.replace("${TREE}", tree)
                if "XDG_DATA_HOME" not in row.get("env", {}):
                    env.pop("XDG_DATA_HOME", None)
                # No case may read this machine's real ledger: point HOME at the copy.
                env["HOME"] = tree
                proc = subprocess.run([sys.executable, "-I", SCRIPT] + row["args"], cwd=tree,
                                      env=env, capture_output=True, text=True, timeout=60)
                out = proc.stdout + proc.stderr
                self.assertEqual(row["exit"], proc.returncode, out)
                for line in row.get("want", []):
                    self.assertIn(line, out)
                for line in row.get("not", []):
                    self.assertNotIn(line, out)

    def test_ledger_is_opencode_workforces_own(self):
        """User's decision, 2026-12-21: a machine with OpenCode and no Claude Code grows its own."""
        with open(SCRIPT) as handle:
            text = handle.read()
        self.assertIn('os.path.join("opencode-workforce", "decompile", "ledger.md")', text)
        self.assertNotIn("claude-workforce", text)

    def test_fixtures_regenerate(self):
        with tempfile.TemporaryDirectory() as tmp:
            gen = os.path.join(tmp, "make.py")
            shutil.copyfile(os.path.join(CASES, "make.py"), gen)
            subprocess.run([sys.executable, "-I", gen], check=True, capture_output=True, timeout=60)
            for name in load():
                for current, _, files in os.walk(os.path.join(tmp, name)):
                    for leaf in files:
                        made = os.path.join(current, leaf)
                        rel = os.path.relpath(made, tmp)
                        with open(made, "rb") as a, open(os.path.join(CASES, rel), "rb") as b:
                            self.assertEqual(a.read(), b.read(), rel)


if __name__ == "__main__":
    unittest.main()
