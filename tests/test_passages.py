#!/usr/bin/env python3
"""The passage engine's rules: IDs from headings, units, the record line, and the four
states a handbook's text can be in.

The source's defect: one whole-file `workforce-version:` stamp sent a handbook that held
the current text to audit, and restamped everything when one paragraph changed. A passage
is named by ID and hash so the text, not the stamp, is the evidence.
"""

import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import passages  # noqa: E402

TEMPLATE = (
    "## IC\n\n"
    "This prose says how an IC handbook is written, in several clear words.\n\n"
    "```markdown\n"
    "# <Role>\n\n"
    "You are a careful engineer who owns one craft.\n\n"
    "## Scope\n\n"
    "- Own the quarterly budget for the whole department.\n"
    "- Name every adjacent job that belongs to somebody else.\n\n"
    "## Guardrails\n\n"
    "- NEVER edit a path outside the scope paths this handbook names.\n"
    "```\n")

U1 = "Own the quarterly budget for the whole department."
U2 = "Name every adjacent job that belongs to somebody else."
U3 = "You are a careful engineer who owns one craft."
U4 = "NEVER edit a path outside the scope paths this handbook names."


def handbook(scope_lines, version="0.1.0"):
    return ("---\ndescription: \"an IC\"\nmode: subagent\n---\n\n"
            "# Engineer\n\n"
            + U3 + "\n\n"
            "## Scope\n\n"
            + "".join(line + "\n" for line in scope_lines) + "\n"
            "## Guardrails\n\n"
            "- " + U4 + "\n\n"
            "<!-- ORG-RECORD START -->\ntier: 3\n"
            "workforce-version: " + version + "\n"
            "<!-- ORG-RECORD END -->\n")


def quiet(function, *args, **kwargs):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = function(*args, **kwargs)
    return code, out.getvalue(), err.getvalue()


class Derivation(unittest.TestCase):

    def test_ids_come_from_the_headings(self):
        cur = passages.parse(TEMPLATE)
        self.assertEqual(set(cur), {"ic.opening", "ic.scope", "ic.guardrails", "rules.ic"})
        self.assertEqual(cur["ic.scope"]["units"], [U1, U2])
        self.assertEqual(cur["ic.scope"]["hash"], passages.digest(U1 + "\n" + U2))
        self.assertEqual(cur["ic.guardrails"]["units"], [U4])
        self.assertEqual(cur["rules.ic"]["kind"], "rule")
        self.assertEqual(cur["rules.ic"]["units"], [])

    def test_the_ports_one_template_uses_its_own_prefix(self):
        text = ("# Handbook template\n\n## The template\n\n"
                "Fill every <angle bracket>.\n\n"
                "```markdown\n# <Role>\n\n" + U3 + "\n\n## Scope\n\n- " + U1 + "\n```\n")
        cur = passages.parse(text, roles=passages.PORT_ROLES)
        self.assertIn("handbook.scope", cur)
        self.assertEqual(cur["handbook.scope"]["units"], [U1])
        self.assertIn("rules.the-template", cur)

    def test_section_key_stops_at_an_em_dash_or_a_parenthesis(self):
        self.assertEqual(passages.section_key("Scope \u2014 edit only here"), "Scope")
        self.assertEqual(passages.section_key("Guardrails (never)"), "Guardrails")
        self.assertEqual(passages.section_key("  Procedure  "), "Procedure")

    def test_a_heading_with_no_body_unit_is_not_a_passage(self):
        cur = passages.parse("```markdown\n# <Role>\n\n## Empty\n```\n")
        self.assertNotIn("ic.empty", cur)


class Text(unittest.TestCase):

    def test_squash_collapses_whitespace(self):
        self.assertEqual(passages.squash("  a \n b\t c "), "a b c")

    def test_units_strip_list_markers_and_start_a_block_at_a_lazy_line(self):
        self.assertEqual(
            passages.units(["## Scope", "", "- One two three four.", "",
                            "five six seven eight."]),
            ["One two three four.", "five six seven eight."])

    def test_a_sentence_with_too_few_words_is_dropped(self):
        self.assertEqual(passages.units(["- One <thing>.", ""]), [])
        self.assertEqual(passages.units(["- Run `owf audit` before you commit the change."]),
                         ["Run `owf audit` before you commit the change."])


class Record(unittest.TestCase):

    def body(self, line=None):
        middle = "" if line is None else line + "\n"
        return ("# Engineer\n\n<!-- ORG-RECORD START -->\ntier: 3\n"
                "workforce-version: 0.1.0\n" + middle + "<!-- ORG-RECORD END -->\n")

    def test_a_record_line_round_trips_and_is_idempotent(self):
        record = {"ic.scope": "0123456789ab", "ic.guardrails": "?"}
        body = self.body()
        written = passages.write_record(body, record)
        self.assertEqual(passages.read_record(written), record)
        self.assertEqual(passages.write_record(written, record), written)
        line = [l for l in written.split("\n") if "passages:" in l][0]
        self.assertLess(line.index("ic.guardrails"), line.index("ic.scope"))
        self.assertEqual(passages.tier_of(written), 3)
        self.assertEqual(passages.stamp_of(written), "0.1.0")

    def test_an_unreadable_line_is_false_and_no_line_is_none(self):
        self.assertIsNone(passages.read_record(self.body()))
        self.assertFalse(passages.read_record(self.body("<!-- passages: not-a-hash -->")))
        self.assertIsNone(passages.read_record("# no record block\n"))
        self.assertIsNone(
            passages.write_record("<!-- ORG-RECORD START -->\n", {"ic.scope": "?"}))


class States(unittest.TestCase):

    def setUp(self):
        self.cur = passages.parse(TEMPLATE)
        old = {"ic.scope": {"kind": "copied", "tiers": (3,), "units": [U1],
                            "hash": passages.digest(U1)}}
        self.hist = passages.history(
            data=passages.build_history([("0.1.0", old), ("0.2.0", self.cur)]))

    def test_the_current_text_is_current(self):
        body = handbook([U1, U2])
        self.assertEqual(
            passages.match("ic.scope", self.cur["ic.scope"], self.hist,
                           passages.finder(body), "0.1.0"),
            ("current", None))
        held = passages.holdings(body, self.cur, self.hist)
        self.assertEqual(held["ic.scope"], ("current", "matched", None))

    def test_an_older_versions_text_is_stale(self):
        body = handbook([U1])
        self.assertEqual(
            passages.match("ic.scope", self.cur["ic.scope"], self.hist,
                           passages.finder(body), "0.1.0"),
            ("stale", "0.1.0"))

    def test_no_history_at_the_stamp_is_unknown(self):
        body = handbook([U1, U2])
        self.assertEqual(
            passages.match("ic.scope", self.cur["ic.scope"], None,
                           passages.finder(body), "0.1.0"),
            ("unknown", None))

    def test_absent_at_the_stamp_and_nothing_found_is_missing(self):
        hist = passages.history(
            data=passages.build_history([("0.1.0", {}), ("0.2.0", self.cur)]))
        body = handbook([])
        self.assertEqual(
            passages.match("ic.scope", self.cur["ic.scope"], hist,
                           passages.finder(body), "0.1.0"),
            ("missing", None))

    def test_text_that_matches_no_version_is_unknown(self):
        body = handbook([])
        self.assertEqual(
            passages.match("ic.scope", self.cur["ic.scope"], self.hist,
                           passages.finder(body), "0.1.0"),
            ("unknown", None))

    def test_a_rule_passage_is_never_matched(self):
        old = {"rules.ic": {"kind": "rule", "tiers": (1, 2, 3), "units": [],
                            "hash": passages.digest("an older way of saying it")}}
        hist = passages.history(
            data=passages.build_history([("0.1.0", old), ("0.2.0", self.cur)]))
        body = handbook([U1, U2])
        self.assertEqual(
            passages.match("rules.ic", self.cur["rules.ic"], hist,
                           passages.finder(body), "0.1.0"),
            ("unknown", None))
        self.assertEqual(passages.holdings(body, self.cur, hist)["rules.ic"],
                         ("unknown", "matched", None))


class Reputation(unittest.TestCase):
    """`--record`: the add-only exception and the gate that holds it."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-passages-")
        self.path = os.path.join(self.root, passages.AGENTS_REL, "ic-engineer.md")
        os.makedirs(os.path.dirname(self.path))
        self.cur = passages.parse(TEMPLATE)
        old = {"ic.scope": {"kind": "copied", "tiers": (3,), "units": [U1],
                            "hash": passages.digest(U1)}}
        self.hist = passages.history(
            data=passages.build_history([("0.1.0", old), ("0.2.0", self.cur)]))
        self.authority = ("audit", os.path.join(self.root, ".opencode", "workforce",
                                                "audit", "run-1"))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def args(self, all_passages=False, passage=None):
        return type("Args", (object,), {
            "agent": "ic-engineer", "passage": passage, "all": all_passages,
            "execute": True, "authority": None})()

    def record(self, probed, all_passages=False, passage=("ic.scope",)):
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(handbook([U1]))
        code, _out, _err = quiet(
            passages.record, self.root,
            self.args(all_passages=all_passages,
                      passage=None if all_passages else list(passage)),
            cur=self.cur, hist=self.hist, authority=self.authority, probed=probed,
            released={"0.2.0": "2026-12-01"}, staged=())
        with open(self.path, encoding="utf-8") as handle:
            return code, passages.read_record(handle.read())

    def test_an_add_only_change_named_with_passage_is_recorded_current(self):
        code, record = self.record("2026-12-12")
        self.assertEqual(code, 0)
        self.assertEqual(record["ic.scope"], self.cur["ic.scope"]["hash"])

    def test_a_probe_before_the_release_is_held_and_nothing_is_written(self):
        code, record = self.record("2026-11-01")
        self.assertEqual(code, 1)
        self.assertIsNone(record)

    def test_all_records_the_older_hash_and_refuses(self):
        code, record = self.record("2026-12-12", all_passages=True)
        self.assertEqual(code, 1)
        self.assertEqual(record["ic.scope"], passages.digest(U1))


class Report(unittest.TestCase):

    def test_no_history_is_said_out_loud(self):
        root = tempfile.mkdtemp(prefix="owf-passages-report-")
        try:
            code, out, _err = quiet(
                passages.report, root, cur=passages.parse(TEMPLATE), hist=None)
        finally:
            shutil.rmtree(root, ignore_errors=True)
        self.assertEqual(code, 0)
        self.assertIn("no past versions", out)
        self.assertIn("no history", out)


if __name__ == "__main__":
    unittest.main()
