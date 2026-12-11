#!/usr/bin/env python3
"""The shipped org-config template: the shapes it must carry, and what it must not.

Item 10.1 is narrow. The template carries departments, tiers, role shapes and the markers that
identify a governed tree, and it carries no model or effort table, because this install runs one
model and inherits it. Each assertion below is a way that rule can silently regress: a lane table
copied back in from the upstream template, a marker whose states stop being written down, or a
prose edit that reintroduces an em dash.
"""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
TEMPLATE = os.path.join(ROOT, "owf", "data", "org-config.md")


def read(*parts):
    with open(os.path.join(ROOT, *parts), "r") as handle:
        return handle.read()


class Sections(unittest.TestCase):
    def setUp(self):
        self.text = read("owf", "data", "org-config.md")

    def test_required_sections(self):
        for heading in (
            "## One model, inherited",
            "## Tiers",
            "## Role shapes",
            "## Departments",
            "## Caps",
            "## Per-project markers",
        ):
            self.assertIn(heading, self.text, "template is missing %r" % heading)

    def test_three_tiers_and_no_fourth(self):
        for tier in ("1 (Chief)", "2 (Lead)", "3 (IC)"):
            self.assertIn(tier, self.text, "template is missing tier %r" % tier)
        self.assertNotIn("4 (", self.text, "a fourth tier slipped back in")

    def test_role_shapes(self):
        for shape in ("Chief", "Lead", "IC", "Mechanic", "Orchestrator"):
            self.assertIn("| %s |" % shape, self.text, "template is missing shape %r" % shape)

    def test_department_evidence_is_required(self):
        self.assertIn("| Department | Owns (the output) | Evidence |", self.text)
        self.assertIn("cites evidence", self.text)

    def test_instantiation_path_is_opencode(self):
        self.assertIn(".opencode/workforce/org-config.md", self.text)
        self.assertIn("never clobbers", self.text)


class OneModel(unittest.TestCase):
    """No model ID, no lane table, no effort rung. Q3 is closed until someone reopens it."""

    def setUp(self):
        self.text = read("owf", "data", "org-config.md")

    def test_no_model_identifier(self):
        lowered = self.text.lower()
        for token in ("claude-", "gpt-", "gemini", "fable", "opus", "sonnet", "haiku"):
            self.assertNotIn(token, lowered, "template names a model (%r)" % token)

    def test_no_model_or_effort_field(self):
        self.assertIsNone(
            re.search(r"(?mi)^\s*\|?\s*(model|effort)\s*:", self.text),
            "template carries a model or effort assignment",
        )

    def test_no_effort_ladder(self):
        for rung in ("xhigh", "minimum-effort-level", "maximum-effort-level"):
            self.assertNotIn(rung, self.text.lower(), "template carries effort rung %r" % rung)

    def test_the_decision_is_stated(self):
        self.assertIn("open question 3", self.text)
        self.assertIn("runs on the model the session already chose", self.text)


class Markers(unittest.TestCase):
    def setUp(self):
        self.text = read("owf", "data", "org-config.md")

    def test_org_setup_states(self):
        self.assertIn("`org-setup`", self.text)
        for state in ("`unset`", "`configured`", "`declined`"):
            self.assertIn(state, self.text, "marker state %s is not documented" % state)

    def test_config_version_marker(self):
        self.assertIn("`org-config-version`", self.text)
        self.assertIn("downgraded", self.text, "the newer-version branch is not stated")


class Text(unittest.TestCase):
    def setUp(self):
        self.text = read("owf", "data", "org-config.md")

    def test_no_em_or_en_dash(self):
        for char in ("\u2014", "\u2013"):
            self.assertNotIn(char, self.text, "template carries a dash text-eval blocks")

    def test_no_invisible_unicode(self):
        invisible = ("\u200b", "\u200c", "\u200d", "\u2060", "\ufeff")
        for char in invisible:
            self.assertNotIn(char, self.text, "template carries invisible %r" % char)

    def test_no_claude_path(self):
        self.assertNotIn(".claude", self.text, "I3: a shipped file names a .claude path")


class Declared(unittest.TestCase):
    def test_manifest_row(self):
        self.assertRegex(
            read("manifest.txt"),
            r"(?m)^workforce\s+owf/data/org-config\.md$",
            "the template is not a manifest row, so it does not ship",
        )

    def test_provenance_row(self):
        text = read("owf", "provenance.md")
        self.assertIn("workforce/references/org-config.template.md", text)
        self.assertIn("`owf/data/org-config.md`", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
