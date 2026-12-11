#!/usr/bin/env python3
"""The gate thresholds: the G2 decision written down, with its inheritance visible.

The values are Claude-traffic measurements. This test keeps them from drifting into
"measured here", and keeps the two levels apart: a task-kind docket blocks inside 1.5%,
while the 0.5% level belongs to the reply-claim triggers that are not ported yet.
"""

import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
PATH = os.path.join(ROOT, "owf", "data", "thresholds.json")


class Thresholds(unittest.TestCase):
    def setUp(self):
        with open(PATH, "r") as handle:
            self.data = json.load(handle)

    def test_inherited_not_measured(self):
        self.assertEqual("inherited", self.data["state"])
        self.assertFalse(self.data["measured_on_opencode"])
        self.assertEqual("9f97ce96", self.data["inherited_from"]["commit"])
        self.assertIn("G2", self.data["inherited_from"]["decision"])

    def test_blocking_levels(self):
        self.assertEqual(0.015, self.data["gate"]["blocking_budget"])
        self.assertEqual(0.005, self.data["gate"]["claim_triggers"]["absent_claim"])
        self.assertEqual(0.015, self.data["gate"]["claim_triggers"]["universal_without_set_read"])

    def test_samples(self):
        self.assertEqual(5, self.data["samples"]["audit"])
        self.assertEqual(20, self.data["samples"]["blind"])

    def test_jury_on_after_g3(self):
        self.assertTrue(self.data["jury"]["enabled"])
        self.assertIn("G3", self.data["jury"]["note"])

    def test_names_its_consumers(self):
        consumers = " ".join(self.data["consumed_by"])
        self.assertIn("gate.js", consumers)
        self.assertIn("flags", consumers)
        self.assertIn("seating.js", consumers)


if __name__ == "__main__":
    unittest.main(verbosity=2)
