#!/usr/bin/env python3
"""The skills that import outside work write it to the checklist, not into prose.

The defect this pins: a handoff or a plan is read, its open items are discussed, and none of
them reaches the work list, so the next turn cannot see them and the plugin cannot continue
on them. The source states the rule in `handoff` step 5 and `blueprint` step 3; this port adds
the file mechanics in `owf/references/work-list.md` and every importer cites it.

The second defect, measured in a live session on 2026-12-12: the work reached the list as one
row, `continue from the last handoff`. It names no entry, so nothing could be ticked and no
continuation could point at a row. The rule is one row per entry, never one for the block, and
all four importers state it.
"""

import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts)) as handle:
        return handle.read()


class WorkListSkills(unittest.TestCase):

    def test_the_reference_names_the_path_shape_and_statuses(self):
        text = read("owf", "references", "work-list.md")
        for token in (".opencode/workforce/asks/", "\"issue\"", "\"items\"", "\"carried\"",
                      "open", "done", "answered", "dropped", "standing"):
            self.assertIn(token, text, token)

    def test_every_importer_cites_the_reference(self):
        for skill in ("handoff", "blueprint", "working-files"):
            text = read("owf", "skills", skill, "SKILL.md")
            self.assertIn("../../references/work-list.md", text, skill)

    def test_the_two_source_rules_are_present(self):
        handoff = read("owf", "skills", "handoff", "SKILL.md")
        self.assertIn("## Open items", handoff)
        self.assertIn("## Waiting on the user", handoff)
        blueprint = read("owf", "skills", "blueprint", "SKILL.md")
        self.assertIn("current stage's open items", blueprint)

    def test_the_reference_says_the_write_is_the_trigger(self):
        text = read("owf", "references", "work-list.md")
        self.assertIn("write is the trigger", text)
        self.assertIn("continuation cap", text)

    # The second defect, found in a live session on 2026-12-12: the handoff was read in full
    # and the list showed one row, `continue from the last handoff`. It names no entry, so
    # nothing could be ticked, the list could not say what was next, and the continuation had
    # no row to name. Every importer now states the ban.
    def test_the_reference_bans_one_row_for_the_block(self):
        text = read("owf", "references", "work-list.md")
        self.assertIn("never one row for the block", text)
        self.assertIn("`continue the handoff`", text)

    def test_the_handoff_skill_bans_the_summary_row(self):
        text = read("owf", "skills", "handoff", "SKILL.md")
        self.assertIn("Never one summary row", text)
        self.assertIn("`next:` line is not a row", text)

    def test_the_blueprint_skill_bans_one_row_for_the_stage(self):
        text = read("owf", "skills", "blueprint", "SKILL.md")
        self.assertIn("never one row for the", text)
        self.assertIn("never one row for the section", text)


if __name__ == "__main__":
    unittest.main()
