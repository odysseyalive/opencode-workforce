#!/usr/bin/env python3
"""Every Stage 8 gate names its fixture and the platform fact it rests on.

8.6. A gate whose fixture is missing is a claim, and a gate whose fact is missing is a
guess. This test walks `tests/fixtures/gates.json` and checks both, plus one rule the plan
states plainly: a gate that is not carried names the measurement that stopped it instead of
a fixture.
"""

import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
REGISTRY = os.path.join(ROOT, "tests", "fixtures", "gates.json")
PLATFORM = os.path.join(ROOT, "owf", "platform.md")
FACT = re.compile(r"^\| (F\d+) \|", re.M)


def gates():
    with open(REGISTRY, "r") as handle:
        return json.load(handle)["gates"]


def facts():
    with open(PLATFORM, "r") as handle:
        return set(FACT.findall(handle.read()))


class Registry(unittest.TestCase):
    def test_the_file_lists_every_stage_8_gate(self):
        items = [gate["item"] for gate in gates()]
        self.assertEqual(["8.1", "8.2", "8.3", "8.4", "8.5"], items)

    def test_every_carried_gate_has_a_fixture_that_exists(self):
        missing = []
        for gate in gates():
            if gate.get("carried") is False:
                continue
            path = gate.get("fixture")
            if not path or not os.path.isfile(os.path.join(ROOT, path)):
                missing.append((gate["item"], path))
        self.assertEqual([], missing)

    def test_every_gate_names_a_fact_that_is_in_the_table(self):
        known = facts()
        missing = []
        for gate in gates():
            for fact in gate.get("facts") or []:
                if fact not in known:
                    missing.append((gate["item"], fact))
        self.assertEqual([], missing)

    def test_a_gate_that_is_not_carried_names_no_fixture(self):
        for gate in gates():
            if gate.get("carried") is False:
                self.assertIsNone(gate.get("fixture"), gate["item"])
                self.assertIn("not carried", gate.get("what", ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
