#!/usr/bin/env python3
"""The mutator's own rules: a definition is renamed in place and nothing else moves.

The tool it tests runs a test file in a throwaway worktree, which is a release check, not a
unit. What can be tested here is the only part that touches source text: the rename must hit
the definition once, keep the file parseable, and refuse a symbol it cannot find (an error,
never a silent pass).
"""

import ast
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import audit_mutations as mutations


class MutatePythonTest(unittest.TestCase):

    def test_a_function_is_renamed_and_stays_parseable(self):
        text = "def plan(root):\n    return root\n"
        out, ok = mutations.mutate_python(text, "plan")
        self.assertTrue(ok)
        self.assertIn("def plan__mutated(root):", out)
        self.assertIn("return root", out)
        ast.parse(out)

    def test_a_class_is_renamed(self):
        text = "class Pass(object):\n    pass\n"
        out, ok = mutations.mutate_python(text, "Pass")
        self.assertTrue(ok)
        self.assertIn("class Pass__mutated(object):", out)

    def test_a_module_constant_is_renamed(self):
        text = "PASSES = {}\n"
        out, ok = mutations.mutate_python(text, "PASSES")
        self.assertTrue(ok)
        self.assertIn("PASSES__mutated = {}", out)

    def test_a_missing_symbol_is_refused(self):
        out, ok = mutations.mutate_python("def other():\n    pass\n", "plan")
        self.assertFalse(ok)
        self.assertEqual(out, "def other():\n    pass\n")


class MutateJavascriptTest(unittest.TestCase):

    def test_a_function_is_renamed(self):
        text = "export function decide(a) {\n  return a;\n}\n"
        out, ok = mutations.mutate_javascript(text, "decide")
        self.assertTrue(ok)
        self.assertIn("function decide__mutated(a)", out)
        self.assertIn("return a;", out)

    def test_a_const_is_renamed(self):
        text = "export const SHOW_LIST = \"x\";\n"
        out, ok = mutations.mutate_javascript(text, "SHOW_LIST")
        self.assertTrue(ok)
        self.assertIn("SHOW_LIST__mutated", out)

    def test_a_class_is_renamed(self):
        text = "export class Thing {\n}\n"
        out, ok = mutations.mutate_javascript(text, "Thing")
        self.assertTrue(ok)
        self.assertIn("class Thing__mutated", out)

    def test_a_missing_symbol_is_refused(self):
        text = "export function other() {}\n"
        out, ok = mutations.mutate_javascript(text, "decide")
        self.assertFalse(ok)
        self.assertEqual(out, text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
