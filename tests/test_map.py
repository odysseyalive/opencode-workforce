#!/usr/bin/env python3
"""The map answers where, which, and what covers, without storing or running anything.

Each case is a defect that would otherwise be silent: a line number that points at the
wrong line, a topic list that truncates in file order and hides the best match, a test
file beside the code that the map never looks for, an unknown path that raises instead
of reporting, and output that differs between two runs over the same tree.
"""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.map import cli as map_cli  # noqa: E402

OWF = os.path.join(ROOT, "bin", "owf")

WIDGET_PY = (
    '"""Widget helpers for the fixture."""\n'
    '\n'
    '# ── Loader ─────────────────────────────\n'
    '\n'
    'def load(path):\n'
    '    """Read one widget from path."""\n'
    '    return path\n'
    '\n'
    'class Widget(object):\n'
    '    """One widget."""\n'
    '\n'
    '    def render(self):\n'
    '        return self\n'
)

GUIDE_MD = (
    '# Guide\n'
    '\n'
    'Intro paragraph.\n'
    '\n'
    '<!-- enforcement: yes -->\n'
    '## Install\n'
    '<!-- marker -->\n'
    'Run the installer.\n'
    '### Deep\n'
    'Deep body.\n'
)

APP_JS = (
    '// ── Entry ───────────────────────────\n'
    '\n'
    '// Boot the fixture app.\n'
    'export function boot(options) {\n'
    '  return options;\n'
    '}\n'
    '\n'
    'export class Server {\n'
    '}\n'
)


def write_tree(files):
    root = tempfile.mkdtemp(prefix="owf-map-")
    for rel, text in files.items():
        path = os.path.join(root, rel)
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(path, "w") as handle:
            handle.write(text)
    return root


def capture(argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = map_cli.run(argv)
    return code, out.getvalue(), err.getvalue()


class Fixture(unittest.TestCase):
    def tree(self, files):
        root = write_tree(files)
        self.addCleanup(shutil.rmtree, root, True)
        return root


class Outline(Fixture):
    def test_python_sections_and_defs_carry_line_numbers(self):
        text = WIDGET_PY
        rows = map_cli.outline("src/lib/widget.py", text, "python")
        self.assertEqual(
            [(n, depth, kind, label) for n, depth, kind, label, _ in rows],
            [(3, 0, "§", "Loader"),
             (5, 0, "def", "load"),
             (9, 0, "class", "Widget"),
             (12, 1, "def", "render")],
        )
        notes = [note for _, _, _, _, note in rows]
        self.assertEqual(notes, ["", "Read one widget from path.", "One widget.", ""])

    def test_printed_rows_put_the_line_number_first(self):
        root = self.tree({"src/lib/widget.py": WIDGET_PY})
        code, out, _ = capture(["--root", root, "src/lib/widget.py"])
        self.assertEqual(code, 0)
        self.assertIn(
            "src/lib/widget.py  ·  python · 13 lines · 3 def(s) · 1 section(s)", out)
        self.assertIn("\n     3  § Loader", out)
        self.assertIn("\n     5  def load Read one widget from path.", out)
        self.assertIn("\n     9  class Widget One widget.", out)
        self.assertIn("\n    12  def render", out)

    def test_markdown_headings_and_comment_skip(self):
        rows = map_cli.outline("docs/guide.md", GUIDE_MD, "markdown")
        self.assertEqual(
            [(n, depth, label, note) for n, depth, kind, label, note in rows],
            [(1, 0, "Guide", "Intro paragraph."),
             (6, 1, "Install", "Run the installer."),
             (9, 2, "Deep", "Deep body.")],
        )

    def test_generic_language_finds_exported_defs(self):
        root = self.tree({"src/app.js": APP_JS})
        code, out, _ = capture(["--root", root, "src/app.js"])
        self.assertEqual(code, 0)
        self.assertIn("generic", out)
        self.assertIn("\n     4  function boot Boot the fixture app.", out)
        self.assertIn("\n     8  class Server", out)

    def test_shebang_names_the_language_without_an_extension(self):
        root = self.tree({"bin/tool": "#!/usr/bin/env python3\n\ndef go():\n    pass\n"})
        code, out, _ = capture(["--root", root, "bin/tool"])
        self.assertEqual(code, 0)
        self.assertIn("·  python ·", out)
        self.assertIn("\n     3  def go", out)

    def test_limit_budget_is_spent_shallow_first(self):
        text = ("def top_one():\n    pass\n"
                "\n"
                "class Holder(object):\n"
                "    def nested(self):\n"
                "        pass\n")
        root = self.tree({"src/deep.py": text})
        code, out, _ = capture(["--root", root, "--limit", "2", "src/deep.py"])
        self.assertEqual(code, 0)
        self.assertIn("\n     1  def top_one", out)
        self.assertIn("\n     4  class Holder", out)
        self.assertNotIn("\n     5", out)
        self.assertIn("1 deeper row(s) not shown", out)


class Topic(Fixture):
    def test_ranks_by_words_matched_then_hits_then_path(self):
        root = self.tree({
            "a.md": "alpha beta gamma\n",
            "b.md": "alpha beta\n",
            "c.md": "alpha\n",
        })
        code, out, _ = capture(["--root", root, "--topic", "alpha", "beta", "gamma"])
        self.assertEqual(code, 0)
        self.assertIn("topic: alpha beta gamma  ·  3 file(s) matched (walk, 3 word(s))", out)
        self.assertLess(out.index("a.md"), out.index("b.md"))
        self.assertLess(out.index("b.md"), out.index("c.md"))
        self.assertIn("a.md  ·  1 hit(s) · 3/3 word(s)", out)
        self.assertIn("c.md  ·  1 hit(s) · 1/3 word(s)", out)

    def test_reports_at_most_twelve_files_by_default(self):
        files = {}
        for i in range(15):
            files["doc%02d.md" % i] = "alpha\n"
        root = self.tree(files)
        code, out, _ = capture(["--root", root, "--topic", "alpha"])
        self.assertEqual(code, 0)
        self.assertIn("15 file(s) matched", out)
        self.assertEqual(out.count("1/1 word(s)"), 12)
        self.assertIn("… 3 more file(s) — narrow the words", out)

    def test_limit_bounds_the_file_list_below_the_default(self):
        files = {}
        for i in range(5):
            files["doc%d.md" % i] = "alpha\n"
        root = self.tree(files)
        code, out, _ = capture(["--root", root, "--topic", "alpha", "--limit", "2"])
        self.assertEqual(code, 0)
        self.assertEqual(out.count("1/1 word(s)"), 2)
        self.assertIn("… 3 more file(s)", out)

    def test_reports_three_example_lines_per_file(self):
        root = self.tree({"many.md": "\n".join(
            ["alpha one", "alpha two", "alpha three", "alpha four", "alpha five"]) + "\n"})
        code, out, _ = capture(["--root", root, "--topic", "alpha"])
        self.assertEqual(code, 0)
        self.assertIn("5 hit(s) · 1/1 word(s)", out)
        self.assertIn("alpha three", out)
        self.assertNotIn("alpha four", out)
        self.assertNotIn("alpha five", out)

    def test_a_matching_line_is_one_hit_however_many_words_it_carries(self):
        root = self.tree({"both.md": "alpha beta\n"})
        _, out, _ = capture(["--root", root, "--topic", "alpha", "beta"])
        self.assertIn("both.md  ·  1 hit(s) · 2/2 word(s)", out)

    def test_no_match_says_so_and_exits_zero(self):
        root = self.tree({"only.md": "nothing here\n"})
        code, out, _ = capture(["--root", root, "--topic", "absentword"])
        self.assertEqual(code, 0)
        self.assertIn("nothing matched", out)


class Coverage(Fixture):
    def test_finds_test_files_named_after_the_file(self):
        root = self.tree({
            "src/lib/widget.py": "def load():\n    return 1\n",
            "tests/lib/test_widget.py": "def test_load():\n    pass\n",
            "tests/widget.py": "def test_plain():\n    pass\n",
            "tests/widget_test.py": "def test_other_form():\n    pass\n",
            "tests/lib/test_other.py": "def test_other():\n    pass\n",
        })
        code, out, _ = capture(["--root", root, "--tests", "src/lib/widget.py"])
        self.assertEqual(code, 0)
        self.assertIn("tests covering src/lib/widget.py", out)
        self.assertIn("test files named after it · 3", out)
        self.assertIn("tests/lib/test_widget.py", out)
        self.assertIn("tests/widget.py", out)
        self.assertIn("tests/widget_test.py", out)
        self.assertNotIn("tests/lib/test_other.py", out)

    def test_finds_a_sibling_test_in_the_files_own_directory(self):
        root = self.tree({
            "src/widget.py": "def load():\n    return 1\n",
            "src/widget_test.py": "def test_load():\n    pass\n",
        })
        _, out, _ = capture(["--root", root, "--tests", "src/widget.py"])
        self.assertIn("test files named after it · 1", out)
        self.assertIn("src/widget_test.py", out)

    def test_absent_file_is_not_an_error_for_tests(self):
        root = self.tree({"src/keep.py": "x = 1\n"})
        code, out, _ = capture(["--root", root, "--tests", "src/ghost.py"])
        self.assertEqual(code, 0)
        self.assertIn("test files named after it · 0", out)

    def test_handbook_check_lines_that_name_the_file(self):
        root = self.tree({
            "src/widget.py": "x = 1\n",
            ".opencode/agents/coder.md":
                "# Coder\n"
                "- Check: python3 tests/test_widget.py\n",
        })
        _, out, _ = capture(["--root", root, "--tests", "src/widget.py"])
        self.assertIn("handbook checks · 1", out)
        self.assertIn(".opencode/agents/coder.md:2 Check: python3 tests/test_widget.py", out)


class Errors(Fixture):
    def test_unknown_file_is_an_error_not_a_traceback(self):
        root = self.tree({"src/keep.py": "x = 1\n"})
        code, out, err = capture(["--root", root, "src/ghost.py"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("src/ghost.py is not readable as text", err)
        self.assertNotIn("Traceback", err)

    def test_a_directory_is_named_rather_than_mapped(self):
        root = self.tree({"src/keep.py": "x = 1\n"})
        code, _, err = capture(["--root", root, "src"])
        self.assertEqual(code, 2)
        self.assertIn("is a directory", err)

    def test_a_path_outside_the_root_is_refused_by_name(self):
        root = self.tree({"src/keep.py": "x = 1\n"})
        outside = tempfile.mkdtemp(prefix="owf-map-outside-")
        self.addCleanup(shutil.rmtree, outside, True)
        path = os.path.join(outside, "secret.py")
        with open(path, "w") as handle:
            handle.write("x = 1\n")
        code, _, err = capture(["--root", root, path])
        self.assertEqual(code, 2)
        self.assertIn("outside the root", err)
        self.assertIn(path, err)

    def test_help_exits_zero_and_no_mode_exits_two(self):
        code, out, _ = capture(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("Usage", out)
        self.assertIn("owf map --topic", out)
        code, out, _ = capture([])
        self.assertEqual(code, 2)
        self.assertIn("Usage", out)


class Determinism(Fixture):
    def test_two_runs_are_byte_identical(self):
        root = self.tree({
            "src/lib/widget.py": WIDGET_PY,
            "docs/guide.md": GUIDE_MD,
            "src/app.js": APP_JS,
            "notes.md": "alpha beta\nalpha\n",
        })
        first_code, first_out, _ = capture(["--root", root, "src/lib/widget.py",
                                            "docs/guide.md", "src/app.js"])
        second_code, second_out, _ = capture(["--root", root, "src/lib/widget.py",
                                              "docs/guide.md", "src/app.js"])
        self.assertEqual(first_code, second_code)
        self.assertEqual(first_out, second_out)

        first_code, first_out, _ = capture(["--root", root, "--topic", "alpha"])
        second_code, second_out, _ = capture(["--root", root, "--topic", "alpha"])
        self.assertEqual(first_code, second_code)
        self.assertEqual(first_out, second_out)

    def test_a_run_writes_nothing(self):
        root = self.tree({"src/lib/widget.py": WIDGET_PY})
        before = sorted(os.listdir(root))
        capture(["--root", root, "src/lib/widget.py"])
        capture(["--root", root, "--topic", "widget"])
        self.assertEqual(before, sorted(os.listdir(root)))


class Dispatch(unittest.TestCase):
    def run_owf(self, *args):
        proc = subprocess.Popen(
            [sys.executable, OWF] + list(args),
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
        out, err = proc.communicate()
        return proc.returncode, out, err

    def test_map_is_listed_in_the_command_surface(self):
        code, out, _ = self.run_owf()
        self.assertEqual(code, 0)
        self.assertRegex(out, r"(?m)^\s{2}map\s+")

    def test_maps_a_javascript_file_in_this_repository(self):
        code, out, err = self.run_owf("map", "owf/plugin/asks.js")
        self.assertEqual(code, 0, err)
        self.assertIn("owf/plugin/asks.js  ·  generic", out)
        self.assertIn("function statusWord", out)

    def test_a_topic_run_in_this_repository(self):
        code, out, err = self.run_owf("map", "--topic", "classify", "--limit", "3")
        self.assertEqual(code, 0, err)
        self.assertIn("topic: classify", out)
        self.assertIn("file(s) matched", out)

    def test_maps_a_markdown_file_in_this_repository(self):
        code, out, err = self.run_owf("map", "owf/skills/records-code-map/SKILL.md")
        self.assertEqual(code, 0, err)
        self.assertIn("·  markdown ·", out)
        self.assertIn("§ Records", out)

    def test_maps_a_python_file_in_this_repository(self):
        code, out, err = self.run_owf("map", "owf/map/cli.py")
        self.assertEqual(code, 0, err)
        self.assertIn("·  python ·", out)
        self.assertIn("def run", out)

    def test_help_through_the_subcommand(self):
        code, out, _ = self.run_owf("map", "--help")
        self.assertEqual(code, 0)
        self.assertIn("owf map --tests", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
