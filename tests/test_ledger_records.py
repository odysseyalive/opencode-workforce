#!/usr/bin/env python3
"""`owf/audit/ledger.py`: the record round-trips, the write is atomic, the read is safe.

Ported from `workforce/bin/wf-ledger`. The rules here are the ones the source's docstring
and its fixtures turn on, in the source's own terms:

  * an entry round-trips: what `new` writes is what `header_of` reads back, field for field;
  * display is the default, so a run without `--execute` writes nothing at all;
  * `accept` changes the `Status:` line and no other byte of the record;
  * attribution is one of the values the schema states for `Recorded:`;
  * an index append is atomic (an interrupted write leaves the file exactly as it was, with
    no temp file behind) and a torn record tail is skipped, never raised;
  * a query by role and date returns the entries: `consult` by Subjects tag, `pending` by
    `Recorded:` date, newest first, and both answer with and without an index;
  * a malformed record reads as empty - no fields, no tags - and never as a crash.

Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import argparse
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

try:
    from unittest import mock
except ImportError:                                    # pragma: no cover - 3.6 has it
    import mock

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import ledger  # noqa: E402

STORE = os.path.join(".opencode", "workforce", "personnel")


def personnel(root):
    return os.path.join(root, STORE)


def write(path, text, mode="w"):
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)
    with open(path, mode) as handle:
        handle.write(text)
    return path


def read(path):
    with open(path, "r") as handle:
        return handle.read()


def record_text(rec_id, status="proposed", subjects="engineering", recorded=None,
                anchors="(none)", supersedes="(none)", body=None):
    """A record in the shape `do_new` writes: heading, five field lines, body."""
    rec_type = rec_id.split("-", 1)[0]
    recorded = recorded or "2026-12-10 by human:user"
    headings = ledger.BODIES.get(rec_type, ("The Pattern", "When It Applies",
                                            "When It Does Not", "Evidence"))
    lines = ["# %s" % rec_id, "",
             "**Status:** %s" % status,
             "**Subjects:** %s" % subjects,
             "**Anchors:** %s" % anchors,
             "**Recorded:** %s" % recorded,
             "**Supersedes:** %s" % supersedes,
             ""]
    if body is None:
        for index, heading in enumerate(headings):
            lines.append("## %s" % heading)
            lines.append("")
            lines.append("> %s" % ("the words that settled it" if index == 0
                                   else "(not stated)"))
            lines.append("")
    else:
        lines.append(body)
    return "\n".join(lines) + "\n"


def new_args(**over):
    """The namespace `do_new` reads, with the parser's own defaults."""
    values = {"type": "DEC", "slug": "adopt-the-gate", "subjects": "engineering, tests",
              "anchors": "", "status": "proposed", "recorded_by": ledger.RECORDED_BY,
              "quote": "the gate adopts the rule", "why": "because it was measured",
              "evidence": "tests/test_ledger_records.py", "supersedes": "",
              "if_absent": False, "execute": False}
    values.update(over)
    return argparse.Namespace(**values)


def run(function, root, args):
    """(exit code, stdout, stderr) for one mode, with nothing printed to the test's own."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = function(root, args)
    return code, out.getvalue(), err.getvalue()


class LedgerCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-ledger-")
        self.store = personnel(self.root)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def put(self, rec_id, **fields):
        return write(os.path.join(self.store, rec_id + ".md"),
                     record_text(rec_id, **fields))


class EntryShape(LedgerCase):
    def test_an_entry_round_trips(self):
        code, out, err = run(ledger.do_new, self.root,
                             new_args(execute=True))
        self.assertEqual(code, 0, err)
        self.assertIn("DEC-adopt-the-gate", out)
        path = os.path.join(self.store, "DEC-adopt-the-gate.md")
        text = read(path)
        self.assertTrue(text.startswith("# DEC-adopt-the-gate\n\n"))
        # The five field lines, in the schema's order, before any body heading.
        positions = [text.index("**%s:**" % field) for field in ledger.FIELDS]
        self.assertEqual(positions, sorted(positions))
        self.assertLess(text.index("**Supersedes:**"), text.index("## What Was Decided"))
        for heading in ledger.BODIES["DEC"]:
            self.assertIn("## %s" % heading, text)

        rec = ledger.header_of(self.root, "DEC-adopt-the-gate")
        self.assertEqual(rec["id"], "DEC-adopt-the-gate")
        self.assertEqual(rec["type"], "DEC")
        self.assertEqual(rec["status"], "proposed")
        self.assertEqual(rec["subjects"], "engineering, tests")
        self.assertEqual(rec["subject_tags"], ["engineering", "tests"])
        self.assertEqual(rec["anchors"], "(none)")
        self.assertEqual(rec["supersedes"], "(none)")
        self.assertRegex(rec["recorded"], r"^\d{4}-\d{2}-\d{2} by human:user$")

    def test_display_is_the_default_and_writes_nothing(self):
        code, out, err = run(ledger.do_new, self.root, new_args())
        self.assertEqual(code, 0, err)
        self.assertIn("would write", out)
        self.assertIn("write with: --execute", out)
        self.assertFalse(os.path.exists(self.store))

    def test_accept_changes_only_the_status_line(self):
        rec_id = "DEC-adopt-the-gate"
        self.put(rec_id)
        before = read(os.path.join(self.store, rec_id + ".md"))
        code, out, err = run(ledger.do_accept, self.root,
                             argparse.Namespace(id=rec_id, execute=True))
        self.assertEqual(code, 0, err)
        self.assertIn("accepted", out)
        after = read(os.path.join(self.store, rec_id + ".md"))
        changed = [(a, b) for a, b in zip(before.splitlines(), after.splitlines())
                   if a != b]
        self.assertEqual(changed, [("**Status:** proposed", "**Status:** accepted")])
        self.assertEqual(len(after), len(before))    # both words are eight characters
        self.assertEqual(ledger.header_of(self.root, rec_id)["status"], "accepted")

    def test_an_unknown_type_or_slug_is_refused_and_nothing_written(self):
        code, _, err = run(ledger.do_new, self.root, new_args(type="EMP", execute=True))
        self.assertEqual(code, 2)
        self.assertIn("unknown type", err)
        code, _, err = run(ledger.do_new, self.root,
                           new_args(slug="Adopt The Gate", execute=True))
        self.assertEqual(code, 2)
        self.assertIn("not a legal slug", err)
        self.assertFalse(os.path.exists(personnel(self.root)))


class Attribution(LedgerCase):
    def test_attribution_is_one_of_the_sources_values(self):
        run(ledger.do_new, self.root, new_args(execute=True))
        rec = ledger.header_of(self.root, "DEC-adopt-the-gate")
        self.assertEqual(ledger.attribution(rec), ledger.RECORDED_BY)
        self.assertIn(ledger.attribution(rec), ledger.ATTRIBUTIONS)

        # The schema's second fixed value, written by the capture path the source names.
        run(ledger.do_new, self.root,
            new_args(slug="captured", recorded_by="capture", execute=True))
        captured = ledger.header_of(self.root, "DEC-captured")
        self.assertEqual(ledger.attribution(captured), "capture")
        self.assertIn(ledger.attribution(captured), ledger.ATTRIBUTIONS)

        # The third value is an employee's own name: free text, and still read back whole.
        run(ledger.do_new, self.root,
            new_args(slug="by-a-person", recorded_by="ada-lovelace", execute=True))
        named = ledger.header_of(self.root, "DEC-by-a-person")
        self.assertEqual(ledger.attribution(named), "ada-lovelace")
        self.assertRegex(named["recorded"], r"^\d{4}-\d{2}-\d{2} by ada-lovelace$")

        # A record with no Recorded line has no attribution, and says so as "".
        self.put("DEC-undated")
        undated = ledger.header_of(self.root, "DEC-undated")
        self.assertEqual(ledger.attribution(undated), "human:user")
        self.assertEqual(ledger.attribution({"recorded": ""}), "")


class AppendAndTear(LedgerCase):
    HAND_KEPT = ("# Defects by department\n\n"
                 "The Records Owner's own narrative, in no record.\n\n"
                 "## Engineering\n\n"
                 "- [DEC-adopt-the-gate](DEC-adopt-the-gate.md) - the gate\n")

    def test_an_append_is_atomic_and_a_torn_tail_is_skipped(self):
        self.put("DEC-adopt-the-gate", status="accepted")
        self.put("PAT-torn", status="accepted", recorded="2026-12-09 by human:user")
        index = write(os.path.join(self.store, ledger.INDEX), self.HAND_KEPT)

        # The append: a hand-kept index keeps every byte it has, and gains one block.
        prior = read(index)
        code, out, err = run(ledger.do_index, self.root,
                             argparse.Namespace(execute=True))
        self.assertEqual(code, 0, err)
        self.assertIn("hand-kept", out)
        after = read(index)
        self.assertTrue(after.startswith(prior))
        self.assertIn("PAT-torn", after)
        self.assertEqual(after.count(ledger.UNINDEXED_BLOCK[0]), 1)
        self.assertEqual(ledger.outside_unindexed(after).rstrip("\r\n"), prior.rstrip("\r\n"))

        # A second run replaces the block in place; it never appends a second one.
        run(ledger.do_index, self.root, argparse.Namespace(execute=True))
        self.assertEqual(read(index), after)

        # The atomic half: a failing rename leaves the file byte-identical, no temp behind.
        with mock.patch("os.replace", side_effect=OSError(28, "No space left on device")):
            with self.assertRaises(OSError):
                ledger.atomic_write(self.root, index, b"a replacement")
        self.assertEqual(read(index), after)
        leftovers = [n for n in os.listdir(self.store) if n.startswith(".owf-write.")]
        self.assertEqual(leftovers, [])

        # The torn tail: the field lines are intact, the last line is cut, no newline.
        torn = record_text("PAT-torn", status="accepted",
                           recorded="2026-12-09 by human:user")
        write(os.path.join(self.store, "PAT-torn.md"), torn[:-40])
        rec = ledger.header_of(self.root, "PAT-torn")
        self.assertEqual(rec["status"], "accepted")
        self.assertIn("engineering", rec["subject_tags"])

        # A record torn BEFORE its field lines reads as empty and is skipped by a query.
        write(os.path.join(self.store, "DEC-stub.md"), "# DEC-st")
        stub = ledger.header_of(self.root, "DEC-stub")
        self.assertEqual(stub["status"], "")
        self.assertEqual(stub["subject_tags"], [])
        self.put("INC-later", status="proposed", recorded="2026-12-11 by human:user")
        code, out, err = run(ledger.do_pending, self.root,
                             argparse.Namespace(json=True))
        self.assertEqual(code, 0, err)
        listed = [row["id"] for row in json.loads(out)]
        self.assertNotIn("DEC-stub", listed)
        self.assertIn("INC-later", listed)


class Queries(LedgerCase):
    def setUp(self):
        LedgerCase.setUp(self)
        self.put("DEC-adopt-the-gate", status="accepted", subjects="engineering, tests",
                 recorded="2026-12-10 by human:user")
        self.put("DEC-awaiting-you", status="proposed", subjects="engineering",
                 recorded="2026-12-11 by human:user")
        self.put("PAT-docs-only", status="accepted", subjects="docs",
                 recorded="2026-12-12 by human:user")
        self.put("DEC-replaced", status="superseded", subjects="engineering",
                 recorded="2026-12-01 by human:user")
        self.put("INC-latest-draft", status="proposed", subjects="engineering",
                 recorded="2026-12-12 by capture")

    def test_a_query_by_role_and_date_returns_the_entries(self):
        # ROLE, with no index: the header scan is the honest fallback and says so.
        code, out, err = run(ledger.do_consult, self.root,
                             argparse.Namespace(subjects="engineering"))
        self.assertEqual(code, 0, err)
        self.assertIn("header scan", out)
        self.assertIn("# DEC-adopt-the-gate", out)
        self.assertNotIn("PAT-docs-only", out)        # another role's slice
        self.assertNotIn("# DEC-replaced", out)       # superseded is never served
        self.assertNotIn("# DEC-awaiting-you", out)   # proposed is never served
        self.assertIn("2 proposed record(s) match these subjects and were WITHHELD", out)
        self.assertIn("1 superseded or deprecated", out)

        # ROLE, through the index: same slice, and the record still decides the status.
        code, _, err = run(ledger.do_index, self.root,
                           argparse.Namespace(execute=True))
        self.assertEqual(code, 0, err)
        code, out, err = run(ledger.do_consult, self.root,
                             argparse.Namespace(subjects="engineering"))
        self.assertEqual(code, 0, err)
        self.assertIn("via index", out)
        self.assertIn("# DEC-adopt-the-gate", out)
        self.assertNotIn("PAT-docs-only", out)

        # A subject that matches nothing is an answer, not an error.
        code, out, err = run(ledger.do_consult, self.root,
                             argparse.Namespace(subjects="marketing"))
        self.assertEqual(code, 0, err)
        self.assertIn("no accepted records match. That is an answer, not an error.", out)

        # DATE: pending lists exactly the drafts, newest first by the Recorded date.
        code, out, err = run(ledger.do_pending, self.root,
                             argparse.Namespace(json=True))
        self.assertEqual(code, 0, err)
        rows = json.loads(out)
        self.assertEqual([row["id"] for row in rows],
                         ["INC-latest-draft", "DEC-awaiting-you"])
        self.assertEqual([row["recorded"][:10] for row in rows],
                         ["2026-12-12", "2026-12-11"])
        self.assertEqual(ledger.attribution(rows[0]), "capture")

        # The index and the filesystem agree, which is what `check` is for.
        code, out, err = run(ledger.do_check, self.root, argparse.Namespace())
        self.assertEqual(code, 0, out + err)
        self.assertIn("index count equals file count", out)

    def test_a_query_with_no_subjects_is_refused(self):
        code, _, err = run(ledger.do_consult, self.root,
                           argparse.Namespace(subjects=""))
        self.assertEqual(code, 2)
        self.assertIn("an unfiltered read of the whole store", err)


class MalformedRecords(LedgerCase):
    def test_a_malformed_record_reads_as_empty_not_a_crash(self):
        garbage = "this is not a record\n**Status:** maybe\n"
        rec = ledger.parse_fields(garbage, "DEC-garbage")
        # The one field that is present is read as written (an illegal VALUE, which `check`
        # reports); the four that are absent read as empty, never as an exception.
        self.assertEqual(rec["status"], "maybe")
        for field in ("Subjects", "Anchors", "Recorded", "Supersedes"):
            self.assertEqual(rec[field.lower()], "")
        self.assertEqual(rec["subject_tags"], [])
        self.assertEqual(ledger.parse_fields("", "DEC-empty")["status"], "")

        # An absent file is None, never an empty claim about a record.
        self.assertIsNone(ledger.header_of(self.root, "DEC-nowhere"))

        # An undecodable file is a named error, not a traceback.
        path = os.path.join(self.store, "DEC-latin1.md")
        write(path, b"**Status:** accepted \xff\n", mode="wb")
        text, eol, err = ledger.read_exact(path)
        self.assertIsNone(text)
        self.assertIsNone(eol)
        self.assertIn("not valid UTF-8", err)
        self.assertIsNone(ledger.header_of(self.root, "DEC-latin1"))

        # A garbage INDEX yields no rows and no error; garbage prose indexes nothing.
        write(os.path.join(self.store, ledger.INDEX), garbage)
        rows, err = ledger.read_index(self.root)
        self.assertEqual(err, None)
        self.assertEqual(rows, [])
        self.assertEqual(ledger.indexed_ids("a sentence naming DEC-nothing at all"), set())

        # `check` reports each malformed record and exits 2; it does not raise.
        write(os.path.join(self.store, "DEC-garbage.md"), garbage)
        code, out, err = run(ledger.do_check, self.root, argparse.Namespace())
        self.assertEqual(code, 2, err)
        self.assertIn("UNREADABLE: DEC-latin1", out)
        self.assertIn("ILLEGAL STATUS: DEC-garbage", out)
        self.assertIn("NO SUBJECTS LINE: DEC-garbage", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
