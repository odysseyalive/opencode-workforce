#!/usr/bin/env python3
"""The handbook template: fixed section order, runnable checks, no Claude frontmatter.

Item 10.5 is narrow. The template is the thing every hired agent's system prompt
copies, so the failures to catch are the ones that would be copied into every role:
a missing or reordered section, a Verification that can be satisfied by prose, a
guardrail no one can quote, a model field that pins the wrong model, or a Claude
path that steers a write into the wrong tree.
"""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
HANDBOOK = os.path.join(ROOT, "owf", "references", "handbook.md")

SECTIONS = (
    "## Role",
    "## Scope",
    "## Directives",
    "## Chain of Command",
    "## Procedure",
    "## Verification",
    "## Guardrails",
    "## Exit criteria",
    "## Escalation",
    "## Probe",
    "## Reporting",
)


def read(*parts):
    with open(os.path.join(ROOT, *parts), "r") as handle:
        return handle.read()


def template_block():
    text = read("owf", "references", "handbook.md")
    start = text.find("```markdown\n")
    end = text.find("\n```", start + 12)
    if start < 0 or end < 0:
        raise AssertionError("the template has no ```markdown block")
    return text[start + 12:end]


def squash(text):
    return " ".join(text.split())


class Sections(unittest.TestCase):
    def test_every_required_section_is_present_in_order(self):
        block = template_block()
        positions = []
        for heading in SECTIONS:
            self.assertIn(heading, block, "template is missing %r" % heading)
            positions.append(block.index(heading))
        self.assertEqual(sorted(positions), positions,
                         "sections are out of order")

    def test_no_fourth_section_invented(self):
        block = template_block()
        found = re.findall(r"(?m)^## .+$", block)
        self.assertEqual(list(SECTIONS), found,
                         "the template's section list differs from the reference")


class ColdReader(unittest.TestCase):
    def setUp(self):
        self.text = read("owf", "references", "handbook.md")

    def test_the_cold_reader_rule_is_stated(self):
        self.assertIn("The reader is always cold", self.text)
        self.assertIn("fresh context", self.text)

    def test_chain_of_command_encodes_the_permission(self):
        block = squash(template_block())
        self.assertIn("May spawn: <none", block)
        self.assertIn("subagent: deny", block)
        self.assertIn("prose cannot grant what the permission denies", block)

    def test_directives_are_a_pointer(self):
        block = squash(template_block())
        self.assertIn("(none bound)", block)
        self.assertIn("DIRECTIVE-DRIFT", block)
        self.assertIn("Never paste a directive's text", block)


class Verification(unittest.TestCase):
    def setUp(self):
        self.block = template_block()

    def test_a_check_is_a_literal_command(self):
        self.assertIn("- Check: `<exact command>` - expect exit 0", self.block)
        self.assertIn("- Regression:", self.block)

    def test_no_checker_says_none_found_and_unverified(self):
        self.assertIn("Verification: none found", self.block)
        self.assertIn("UNVERIFIED", self.block)
        self.assertIn("never `PASS`", self.block)

    def test_the_protocol_forbids_an_unrun_pass(self):
        self.assertIn("NEVER report PASS on a check you did not run", self.block)
        self.assertIn("PRE-EXISTING", self.block)
        self.assertIn("VACUOUS", self.block)

    def test_a_command_is_never_invented(self):
        self.assertIn("Never invent a command", self.block)
        self.assertIn("refuses a Verification", self.block)


class Guardrails(unittest.TestCase):
    def setUp(self):
        self.block = template_block()

    def test_every_guardrail_can_be_quoted(self):
        section = self.block.split("## Guardrails", 1)[1].split("## Exit criteria", 1)[0]
        bullets = [line for line in section.splitlines()
                   if line.strip().startswith("- ")]
        self.assertGreaterEqual(len(bullets), 5)
        for line in bullets:
            if "<Role-specific" in line:
                continue
            self.assertRegex(line, r"NEVER|MUST NOT|STOP",
                             "a guardrail has no quotable rule: %r" % line)

    def test_scope_outside_is_one_path(self):
        self.assertIn("your `## Scope` IN list", self.block)
        self.assertIn(".opencode/workforce/work/", self.block)
        self.assertIn("NEVER delete a file you did not create", self.block)

    def test_the_claude_tree_is_named_as_never(self):
        self.assertIn("never write into a Claude instruction tree (I1)", self.block)
        self.assertIn("`CLAUDE.md` or `AGENTS.md`", self.block)


class NotCarried(unittest.TestCase):
    """The Claude frontmatter and the upstream-only blocks stay out."""

    def setUp(self):
        self.text = read("owf", "references", "handbook.md")

    def test_no_claude_frontmatter_field(self):
        for key in ("model", "effort", "tools", "disallowedTools", "skills",
                    "maxTurns", "background", "memory"):
            self.assertIsNone(
                re.search(r"(?mi)^\s*%s\s*:" % re.escape(key), self.text),
                "the handbook carries a %r field" % key)

    def test_no_model_identifier(self):
        lowered = self.text.lower()
        for token in ("claude-", "gpt-", "gemini", "opus", "sonnet", "haiku"):
            self.assertNotIn(token, lowered, "the handbook names a model (%r)" % token)

    def test_one_model_is_inherited(self):
        self.assertIn("One model is inherited", self.text)
        self.assertIn("no handbook names a model", self.text)

    def test_no_claude_directory_path(self):
        self.assertNotIn(".claude", self.text, "I3: the handbook names a .claude path")


class Caps(unittest.TestCase):
    def setUp(self):
        self.text = read("owf", "references", "handbook.md")

    def test_defaults_are_present(self):
        self.assertIn("| Max departments | 4 |", self.text)
        self.assertIn("| Max direct reports per Lead | 5 |", self.text)
        self.assertIn("| Handbook length ceiling | 172 lines |", self.text)

    def test_the_org_config_points_here_and_the_file_exists(self):
        self.assertIn("owf/references/handbook.md", read("owf", "data", "org-config.md"))
        self.assertTrue(os.path.isfile(HANDBOOK))

    def test_an_unmeasured_budget_is_labelled(self):
        self.assertIn("No host measurement backs it", self.text)
        self.assertIn("a budget, not a measured gate", self.text)


class Declared(unittest.TestCase):
    def test_manifest_row(self):
        self.assertRegex(read("manifest.txt"),
                         r"(?m)^workforce\s+owf/references/handbook\.md$",
                         "the handbook template is not a manifest row, so it does not ship")

    def test_provenance_row_names_both_sources(self):
        text = read("owf", "provenance.md")
        self.assertIn("workforce/references/handbook-templates.md", text)
        self.assertIn("workforce/references/procedure-for-procedures.md", text)
        self.assertIn("`owf/references/handbook.md`", text)


class Text(unittest.TestCase):
    def setUp(self):
        self.text = read("owf", "references", "handbook.md")

    def test_no_em_or_en_dash(self):
        for char in ("\u2014", "\u2013"):
            self.assertNotIn(char, self.text)

    def test_no_invisible_unicode(self):
        for char in ("\u200b", "\u200c", "\u200d", "\u2060", "\ufeff"):
            self.assertNotIn(char, self.text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
