#!/usr/bin/env python3
"""`owf/platform.md` keeps its own contract: a fact carries its date, its evidence, its gate.

4.10. The file is the only thing that lets a rule ship, so the table is checked rather than
trusted. A MEASURED row must name a date and a command, and its evidence file must exist. A
DOCUMENTED row may not name a gate, because I7 says an unmeasured fact decides nothing.

This test reads the table, not the prose around it.
"""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
PLATFORM = os.path.join(ROOT, "owf", "platform.md")
DATE = re.compile(r"20\d\d-\d\d-\d\d")
ROW = re.compile(r"^\| (F\d+) \|(.+)\|$")
COMMANDS = ("opencode ", "python3 ", "node ", "bash ", "`")


def table():
    with open(PLATFORM, "r") as handle:
        text = handle.read()
    rows = []
    for line in text.splitlines():
        match = ROW.match(line.strip())
        if not match:
            continue
        safe = line.replace("\\|", "\\u007c")
        cells = [part.strip() for part in safe.strip().strip("|").split("|")]
        if len(cells) != 5:
            rows.append({"id": match.group(1), "cells": cells, "broken": True})
            continue
        rows.append({
            "id": cells[0],
            "claim": cells[1],
            "state": cells[2],
            "evidence": cells[3],
            "gates": cells[4],
            "broken": False,
        })
    return text, rows


class Header(unittest.TestCase):
    def test_the_version_and_date_are_stated_once(self):
        text, _ = table()
        for marker in ("MEASURED-ON:", "MEASURED-AT:", "PYTHON-FLOOR:"):
            self.assertIn(marker, text)


class Rows(unittest.TestCase):
    def setUp(self):
        self.text, self.rows = table()

    def test_every_row_has_five_cells(self):
        broken = [row["id"] for row in self.rows if row["broken"]]
        self.assertEqual([], broken)

    def test_the_ids_are_unique_and_sequential(self):
        numbers = [int(row["id"][1:]) for row in self.rows]
        self.assertEqual(list(range(1, len(numbers) + 1)), numbers)

    def test_every_state_is_measured_or_documented(self):
        for row in self.rows:
            self.assertIn(row["state"], ("MEASURED", "DOCUMENTED"), row["id"])

    def test_a_documented_row_decides_nothing(self):
        for row in self.rows:
            if row["state"] != "DOCUMENTED":
                continue
            self.assertEqual("nothing", row["gates"],
                             "%s is DOCUMENTED but names a gate" % row["id"])

    def test_a_measured_row_names_a_date_and_a_command(self):
        for row in self.rows:
            if row["state"] != "MEASURED":
                continue
            dated = DATE.search(row["evidence"])
            same = row["evidence"].startswith("Same probe")
            self.assertTrue(dated or same,
                            "%s has no date in its evidence" % row["id"])
            self.assertTrue(any(token in row["evidence"] for token in COMMANDS),
                            "%s has no command in its evidence" % row["id"])

    def test_every_cited_evidence_file_exists(self):
        missing = []
        for row in self.rows:
            for rel in re.findall(r"tests/probes/evidence/[A-Za-z0-9_.-]+\.json",
                                  row["evidence"]):
                if not os.path.isfile(os.path.join(ROOT, rel)):
                    missing.append((row["id"], rel))
        self.assertEqual([], missing)


if __name__ == "__main__":
    unittest.main(verbosity=2)
