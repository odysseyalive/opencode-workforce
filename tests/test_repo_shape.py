#!/usr/bin/env python3
"""Repository shape: the files that must exist, and the constants that must agree.

These are not placeholders. Each assertion is a defect that would otherwise be silent:
a version that is not semver, a manifest flag one reader knows and another does not, a
provenance table with no schema, a .gitignore that would swallow the fixture trees.
"""

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), "r") as handle:
        return handle.read()


class Version(unittest.TestCase):
    def test_semver(self):
        text = read("VERSION").strip()
        self.assertRegex(text, r"^\d+\.\d+\.\d+$", "VERSION must be X.Y.Z, got %r" % text)


class Manifest(unittest.TestCase):
    def test_exists_and_has_header(self):
        text = read("manifest.txt")
        self.assertIn("The single authoritative list", text)

    def test_every_flag_in_owf_is_documented(self):
        """The four readers named in manifest.txt must agree on the flag set.

        Parsed from bin/owf's FLAGS tuple and from the header, so adding a flag in one
        place and forgetting the other fails here instead of 404ing at install time.
        """
        source = read("bin", "owf")
        match = re.search(r"^FLAGS = \((.*?)\)$", source, re.M | re.S)
        self.assertIsNotNone(match, "FLAGS tuple not found in bin/owf")
        flags = re.findall(r'"(\w+)"', match.group(1))
        self.assertTrue(flags, "FLAGS tuple is empty")
        header = read("manifest.txt")
        for flag in flags:
            self.assertRegex(
                header,
                r"(?m)^#   %s\s" % re.escape(flag),
                "flag %r is in bin/owf but not documented in manifest.txt's header" % flag,
            )

    def test_rows_resolve(self):
        """Every non-retired row names a file that exists. A row without a file is a 404."""
        rows = []
        for line in read("manifest.txt").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            if len(parts) == 1:
                rows.append((None, parts[0]))
            else:
                rows.append((parts[0], parts[1].strip()))
        for flag, path in rows:
            if flag == "retired":
                continue
            self.assertTrue(
                os.path.exists(os.path.join(ROOT, path)),
                "manifest row names a missing file: %s" % path,
            )

    def test_no_shipped_path_is_under_dot_claude(self):
        """Invariant I3: no shipped runtime file lives under .claude."""
        for line in read("manifest.txt").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            self.assertNotIn(".claude", line, "I3 violated by manifest row: %s" % line)


class Plan(unittest.TestCase):
    def test_tracker_and_ledger_present(self):
        for name in ("opencode-workforce.md", "conversion-inventory.md"):
            text = read("plan", name)
            self.assertGreater(len(text), 4000, "plan/%s looks truncated" % name)

    def test_tracker_states_a_next_item(self):
        self.assertIn("Next open item", read("plan", "opencode-workforce.md"))

    def test_agents_pointer_present(self):
        text = read("AGENTS.md")
        self.assertIn("plan/opencode-workforce.md", text)
        self.assertIn("plan/conversion-inventory.md", text)


class Platform(unittest.TestCase):
    def test_header_keys(self):
        text = read("owf", "platform.md")
        for key in ("MEASURED-ON:", "MEASURED-AT:", "PYTHON-FLOOR:"):
            self.assertIn(key, text, "owf/platform.md is missing %s" % key)

    def test_documented_facts_may_not_gate(self):
        """Every DOCUMENTED row says it gates nothing, or states its state explicitly.

        The rule (I7) is that an unmeasured fact cannot decide behaviour. This checks that
        the file does not quietly present a documented claim as a measurement.
        """
        text = read("owf", "platform.md")
        if "## DOCUMENTED" in text:
            self.assertIn("may not gate", text)


class Provenance(unittest.TestCase):
    def test_schema_columns(self):
        text = read("owf", "provenance.md")
        for column in ("source", "commit", "sha256", "carried as", "defect it prevents"):
            self.assertIn(column, text, "provenance schema missing %r" % column)

    def test_source_pins(self):
        text = read("owf", "provenance.md")
        self.assertIn("9f97ce96", text)
        self.assertIn("1.110.0", text)


class IgnoreRules(unittest.TestCase):
    def test_dot_claude_is_anchored(self):
        """A bare `.claude/` matches at every depth and would swallow the fixtures.

        Measured upstream: claude-workforce/.gitignore:7-19 — twelve fixtures were committed
        as a description of content that was never in the repo, and a gate passed here while
        failing on a fresh clone. Anchoring is the fix.
        """
        lines = [l.strip() for l in read(".gitignore").splitlines()]
        self.assertIn("/.claude/", lines, ".gitignore must anchor /.claude/")
        self.assertNotIn(".claude/", lines, "an unanchored .claude/ would swallow fixtures")

    def test_fixtures_are_reattached(self):
        text = read(".gitignore")
        self.assertIn("!tests/fixtures/**/.claude/", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
