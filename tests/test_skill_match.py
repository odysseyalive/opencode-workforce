#!/usr/bin/env python3
"""The skill matcher's rules: a ranked, reasoned candidate list, never an instruction.

The source's defect: skills that already existed on the host were never matched to the role
that needed them, so the handbook named none of them.
"""

import io
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import skill_match  # noqa: E402


def write(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


def skill(name, desc):
    return "---\nname: %s\ndescription: %s\n---\n\n# %s\n" % (name, desc, name)


class Parse(unittest.TestCase):

    def test_frontmatter_is_read_first(self):
        self.assertEqual(skill_match.parse_skill(skill("ui-design", "visual layout")),
                         ("ui-design", "visual layout"))

    def test_a_hand_written_skill_falls_back_to_heading_and_prose(self):
        text = "# Accessibility audit\n\nChecks contrast and focus order.\n"
        self.assertEqual(skill_match.parse_skill(text),
                         ("Accessibility audit", "Checks contrast and focus order."))

    def test_nothing_to_read_is_none(self):
        self.assertIsNone(skill_match.parse_skill("\n```\n```\n"))


class Match(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-skill-")
        self.config = tempfile.mkdtemp(prefix="owf-skill-config-")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)
        shutil.rmtree(self.config, ignore_errors=True)

    def test_a_name_hit_outranks_two_description_hits(self):
        write(os.path.join(self.root, ".opencode", "skills", "design", "SKILL.md"),
              skill("design", "layout"))
        write(os.path.join(self.config, "skills", "misc", "SKILL.md"),
              skill("misc", "design and visual layout work"))
        found, _scanned = skill_match.collect(self.root, self.config, [])
        matches, read = skill_match.rank(found, skill_match.tokens("design"), [])
        self.assertEqual(read, 2)
        self.assertEqual([m["skill"] for m in matches], ["design", "misc"])

    def test_an_unrecognised_file_and_an_empty_directory_are_reported(self):
        base = os.path.join(self.root, ".opencode", "skills")
        write(os.path.join(base, "loose.md"), "x")
        os.makedirs(os.path.join(base, "no-skill"))
        notes = []
        found = skill_match.scan_container("project", base, notes)
        self.assertEqual(found, [])
        self.assertEqual(len([n for n in notes if n["kind"] == "unresolved"]), 2)

    def test_the_envelope_counts_and_is_deterministic(self):
        write(os.path.join(self.root, ".opencode", "skills", "a", "SKILL.md"),
              skill("alpha", "a thing"))
        write(os.path.join(self.root, ".opencode", "skills", "b", "SKILL.md"),
              skill("alpha", "a thing"))
        first = skill_match.match(self.root, self.config, "alpha", [])
        second = skill_match.match(self.root, self.config, "alpha", [])
        self.assertEqual(json.dumps(first), json.dumps(second))
        self.assertEqual(first["read"], 2)
        self.assertEqual([m["skill"] for m in first["matches"]], ["alpha", "alpha"])

    def test_no_match_is_an_empty_answer_not_an_error(self):
        envelope = skill_match.match(self.root, self.config, "nonexistent", [])
        self.assertEqual(envelope["matches"], [])
        self.assertEqual(envelope["read"], 0)


class Cli(unittest.TestCase):

    def test_no_role_is_a_caller_error(self):
        saved = sys.stdin
        sys.stdin = io.StringIO("")
        try:
            code = skill_match.run(["--root", os.getcwd()])
        finally:
            sys.stdin = saved
        self.assertEqual(code, 2)

    def test_an_empty_root_is_a_caller_error(self):
        self.assertEqual(skill_match.run(["--root", "", "--role", "x"]), 2)

    def test_bad_stdin_json_is_a_caller_error(self):
        saved = sys.stdin
        sys.stdin = io.StringIO("{not json")
        try:
            code = skill_match.run(["--root", os.getcwd()])
        finally:
            sys.stdin = saved
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()

class Overlap(unittest.TestCase):

    def test_tokens_drop_the_stoplist_and_overlap_stems(self):
        self.assertEqual(skill_match.tokens("Design and the layout"), ["design", "layout"])
        hits = skill_match.overlap(skill_match.tokens("design"), ["designer", "layout"])
        self.assertEqual(hits, ["design"])

    def test_a_short_prefix_is_not_a_stem(self):
        self.assertEqual(skill_match.overlap(["ui"], ["uid"]), [])
