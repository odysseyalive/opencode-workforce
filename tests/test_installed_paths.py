#!/usr/bin/env python3
"""Every wf-* command path named by shipped skills and commands resolves when installed.

The installed payload puts `owf/bin/wf-*` at `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/bin`
and `owf/skills/<name>/...` under `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills/<name>/...`.
A skill that names the old `skills/workforce/bin/wf-*` path sends the session to a file
that is not there. This test resolves each referenced command path against the payload
layout and fails on a missing source file or a disagreement between the code-evaluator
skill and its `/code-eval` command.
"""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
CONFIG = "$CFG"
PROJECT = "$PROJ"


def read(path):
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        return handle.read()


def normalise(text):
    text = text.replace("${XDG_CONFIG_HOME:-$HOME/.config}", CONFIG)
    text = text.replace("${OWF_PROJECT_DIR:-$PWD}", PROJECT)
    text = text.replace("$HOME/.config", CONFIG)
    return text


def assignments(text):
    found = {}
    for match in re.finditer(
            r'(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)=["\']?([^"\'\s;]+)["\']?', text):
        found[match.group(1)] = match.group(2)
    return found


def source_path(path, relpath):
    if path.startswith(CONFIG + "/opencode/"):
        return "owf/" + path[len(CONFIG + "/opencode/"):]
    if path.startswith(PROJECT + "/.opencode/"):
        return "owf/" + path[len(PROJECT + "/.opencode/"):]
    if path.startswith(".opencode/"):
        return "owf/" + path
    if path.startswith("owf/"):
        return path
    if path.startswith("bin/wf-") and relpath.startswith("owf/skills/"):
        parts = relpath.split("/")
        if len(parts) >= 4:
            return "/".join(parts[:3]) + "/" + path
    return None


def command_refs(relpath):
    """`{installed path: source path}` for every wf-* command path in one shipped file."""
    text = normalise(read(os.path.join(ROOT, relpath)))
    variables = assignments(text)
    paths = []
    for match in re.finditer(
            r'\$(?:\{)?([A-Za-z_][A-Za-z0-9_]*)(?:\})?/((?:bin/)?wf-[a-z0-9-]+)',
            text):
        base = variables.get(match.group(1))
        if base:
            paths.append(base.rstrip("/") + "/" + match.group(2))
    for match in re.finditer(r'[A-Za-z0-9_$./{}-]*/wf-[a-z0-9-]+', text):
        path = match.group(0)
        if path.startswith("$") and not (path.startswith(CONFIG + "/")
                                         or path.startswith(PROJECT + "/")):
            continue
        paths.append(path)
    refs = {}
    for path in paths:
        source = source_path(path, relpath)
        if source is None:
            continue
        logical = "opencode/" + source[len("owf/"):] if source.startswith("owf/") else source
        refs[logical] = source
    return refs


def shipped_files():
    paths = []
    for base in ("owf/skills", "owf/commands"):
        for current, dirs, files in os.walk(os.path.join(ROOT, base)):
            dirs[:] = [name for name in dirs if name != "__pycache__"]
            for name in files:
                if name.endswith(".pyc"):
                    continue
                paths.append(os.path.relpath(os.path.join(current, name), ROOT))
    return sorted(paths)


class InstalledPaths(unittest.TestCase):
    def test_every_referenced_wf_command_resolves_in_the_installed_payload(self):
        missing = []
        seen = 0
        for relpath in shipped_files():
            for logical, source in command_refs(relpath).items():
                seen += 1
                if not os.path.isfile(os.path.join(ROOT, source)):
                    missing.append("%s names %s -> missing %s"
                                   % (relpath, logical, source))
        self.assertTrue(seen, "the scan found no wf-* command paths (vacuous check)")
        self.assertEqual([], missing,
                         "shipped command paths do not resolve in the installed payload:\n"
                         + "\n".join(missing))

    def test_code_evaluator_paths_match_the_code_eval_command(self):
        skill = command_refs("owf/skills/code-evaluator/SKILL.md")
        command = command_refs("owf/commands/code-eval.md")
        self.assertEqual({"opencode/bin/wf-code-eval": "owf/bin/wf-code-eval"}, skill)
        self.assertEqual(skill, command)


if __name__ == "__main__":
    unittest.main(verbosity=2)
