#!/usr/bin/env python3
"""The check resolver: RESOLVED/DEAD by file existence, DECLARED by pairing.

Ported from `workforce/bin/wf-checkrun`. The source replaced "the Verification
section is not empty" with two claims a handbook can be held to: the file a check
names is on disk, and a `Check:`/`Negative:` pair is present, paired, backticked and
placeholder-free. It executes nothing, deliberately, after six escapes through
markdown illustrations.

These rules are the six the port must not lose, plus the shapes that cost the source
a defect each: an undecidable variable, a heuristic prose path, a bare `wf-*`, and
the recursive listing.
"""

import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import checkrun as checkrun_module  # noqa: E402

GOVERNED = "---\ndescription: \"a test employee\"\nmode: subagent\n---\n"


def write(root, rel, text):
    path = os.path.join(root, rel)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)
    return path


def write_bytes(root, rel, data):
    path = os.path.join(root, rel)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(data)
    return path


def handbook(root, name, verification, front=GOVERNED, guardrails=None):
    body = front + "\n## Verification\n\n" + verification + "\n"
    if guardrails is not None:
        body += "\n## Guardrails\n\n" + guardrails + "\n"
    return write(root, ".opencode/agents/%s.md" % name, body)


class StubResolver(object):
    """`Census.resolve_hook_command`: (script or None, exists or None)."""

    def __init__(self, mapping=None):
        self.mapping = mapping or {}

    def resolve_hook_command(self, command):
        return self.mapping.get(command.strip(), (None, None))


def kinds(data):
    return [row["kind"] for row in data["rows"]]


def subjects(data):
    return [row["subject"] for row in data["rows"]]


def row_of(data, kind):
    for row in data["rows"]:
        if row["kind"] == kind:
            return row
    return None


class Checkrun(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-checkrun-")

    def tearDown(self):
        for current, dirs, files in os.walk(self.root, topdown=False):
            for name in files:
                os.unlink(os.path.join(current, name))
            for name in dirs:
                os.rmdir(os.path.join(current, name))
        os.rmdir(self.root)

    # -- 1. RESOLVED / DEAD, by file existence -----------------------------

    def test_check_naming_an_existing_file_is_resolved(self):
        script = write(self.root, "bin/verify", "#!/bin/sh\nexit 0\n")
        handbook(self.root, "writer", "- Check: `bash bin/verify`")
        data = checkrun_module.check(
            self.root,
            resolver=StubResolver({"bash bin/verify": (script, True)}))

        self.assertIn("resolved", kinds(data))
        self.assertNotIn("dead", kinds(data))
        self.assertEqual(data["exit"], 0)
        self.assertEqual(row_of(data, "resolved")["detail"], "bin/verify")

    def test_check_naming_a_missing_file_is_dead_and_blocks(self):
        missing = os.path.join(self.root, "bin", "gone")
        handbook(self.root, "writer", "- Check: `bash bin/gone`")
        data = checkrun_module.check(
            self.root,
            resolver=StubResolver({"bash bin/gone": (missing, False)}))

        dead = row_of(data, "dead")
        self.assertIsNotNone(dead)
        self.assertTrue(dead["blocking"])
        self.assertIn("not on disk", dead["detail"])
        self.assertEqual(data["findings"], 1)
        self.assertEqual(data["exit"], 1)

    # -- 2. DECLARED: paired, backticked, no unbound placeholder ----------

    def test_paired_backticked_pair_is_declared(self):
        script = write(self.root, "bin/verify", "#!/bin/sh\nexit 0\n")
        handbook(self.root, "writer",
                 "- Check: `bash bin/verify`\n"
                 "- Negative: `bash bin/verify --bad-flag`")
        data = checkrun_module.check(
            self.root,
            resolver=StubResolver({"bash bin/verify": (script, True)}))

        self.assertTrue(data["handbooks"][0]["declared"])
        self.assertIn("declared-negative", kinds(data))
        self.assertNotIn("unproven", kinds(data))
        self.assertNotIn("malformed-check", kinds(data))
        self.assertEqual(data["exit"], 0)

    def test_unpaired_check_is_not_declared(self):
        script = write(self.root, "bin/verify", "#!/bin/sh\nexit 0\n")
        handbook(self.root, "writer", "- Check: `bash bin/verify`")
        data = checkrun_module.check(
            self.root,
            resolver=StubResolver({"bash bin/verify": (script, True)}))

        self.assertFalse(data["handbooks"][0]["declared"])
        self.assertIn("unproven", kinds(data))
        # Unproven is the falsification gap, not a finding: it never blocks.
        self.assertFalse(row_of(data, "unproven")["blocking"])

    def test_one_negative_does_not_certify_two_checks(self):
        one = write(self.root, "bin/one", "#!/bin/sh\nexit 0\n")
        two = write(self.root, "bin/two", "#!/bin/sh\nexit 0\n")
        handbook(self.root, "writer",
                 "- Check: `bash bin/one`\n"
                 "- Check: `bash bin/two`\n"
                 "- Negative: `bash bin/one --bad`")
        data = checkrun_module.check(
            self.root, resolver=StubResolver({
                "bash bin/one": (one, True), "bash bin/two": (two, True)}))

        self.assertFalse(data["handbooks"][0]["declared"])
        self.assertEqual(kinds(data).count("unproven"), 1)
        self.assertEqual(data["handbooks"][0]["checks"], 2)
        self.assertEqual(data["handbooks"][0]["negatives"], 1)

    def test_unbackticked_check_is_not_declared(self):
        handbook(self.root, "writer", "- Check: bash bin/verify")
        data = checkrun_module.check(self.root, resolver=StubResolver())

        self.assertFalse(data["handbooks"][0]["declared"])
        malformed = row_of(data, "malformed-check")
        self.assertIsNotNone(malformed)
        self.assertTrue(malformed["blocking"])
        self.assertEqual(data["exit"], 1)

    def test_placeholder_bearing_pair_is_not_declared(self):
        handbook(self.root, "writer",
                 "- Check: `check no-em-dashes <draft>`\n"
                 "- Negative: `check no-em-dashes <DRAFT>`")
        data = checkrun_module.check(self.root, resolver=StubResolver())

        self.assertFalse(data["handbooks"][0]["declared"])
        self.assertEqual(kinds(data).count("not-runnable"), 2)
        for row in data["rows"]:
            if row["kind"] == "not-runnable":
                self.assertTrue(row["blocking"])
        self.assertEqual(data["exit"], 1)

    # -- 3. illustrations are never checks, and never execute -------------

    def test_fenced_example_is_not_a_check(self):
        marker = os.path.join(self.root, "fenced-marker")
        handbook(self.root, "writer",
                 "This project has no automated check.\n\n"
                 "```markdown\n"
                 "- Check: `touch %s`\n"
                 "- Negative: `touch %s`\n"
                 "```\n" % (marker, marker))
        data = checkrun_module.check(self.root, resolver=StubResolver())

        self.assertEqual(data["handbooks"][0]["checks"], 0)
        self.assertEqual(data["handbooks"][0]["negatives"], 0)
        self.assertFalse(data["handbooks"][0]["declared"])
        self.assertIn("undeclared", kinds(data))
        self.assertNotIn("malformed-check", kinds(data))
        self.assertNotIn("touch", " ".join(subjects(data)))
        self.assertFalse(os.path.exists(marker), "an illustration was executed")

    def test_indented_example_is_not_a_check(self):
        marker = os.path.join(self.root, "indented-marker")
        handbook(self.root, "writer",
                 "No automatic check; the shape looks like this.\n\n"
                 "    - Check: `touch %s`\n" % marker)
        data = checkrun_module.check(self.root, resolver=StubResolver())

        self.assertEqual(data["handbooks"][0]["checks"], 0)
        self.assertIn("undeclared", kinds(data))
        self.assertFalse(os.path.exists(marker), "an illustration was executed")

    def test_a_fenced_heading_does_not_win_over_the_real_section(self):
        script = write(self.root, "bin/verify", "#!/bin/sh\nexit 0\n")
        write(self.root, ".opencode/agents/writer.md", GOVERNED + (
            "\n```markdown\n## Verification\n\n- Check: `bash bin/ghost`\n```\n"
            "\n## Verification\n\n- Check: `bash bin/verify`\n"))
        data = checkrun_module.check(
            self.root,
            resolver=StubResolver({"bash bin/verify": (script, True)}))

        self.assertEqual(data["handbooks"][0]["checks"], 1)
        self.assertIn("bash bin/verify", subjects(data))
        self.assertNotIn("bash bin/ghost", subjects(data))

    def test_the_module_has_no_execution_path(self):
        path = os.path.join(ROOT, "owf", "audit", "checkrun.py")
        with open(path, "r") as handle:
            source = handle.read()
        # Import and call shapes, not the words: the docstring names the refusals.
        for forbidden in ("import subprocess", "import os.system", "subprocess.",
                          "os.system(", "os.popen(", "os.exec", "os.spawn",
                          "check_output(", "Popen("):
            self.assertNotIn(forbidden, source,
                             "%s would reintroduce the removed --run half" % forbidden)

    # -- 4. a file that cannot be read is reported, never a crash ----------

    def test_unreadable_handbook_is_reported_not_a_crash(self):
        write_bytes(self.root, ".opencode/agents/broken.md",
                    b"\xff\xfe\x00not utf-8")
        handbook(self.root, "writer", "- Check: `bash bin/gone`")
        missing = os.path.join(self.root, "bin", "gone")
        data = checkrun_module.check(
            self.root,
            resolver=StubResolver({"bash bin/gone": (missing, False)}))

        self.assertEqual(len(data["unreadable"]), 1)
        self.assertTrue(data["unreadable"][0][0].endswith("broken.md"))
        self.assertEqual(data["exit"], 2)
        # The readable handbook was still read, and its dead check still named.
        self.assertIn("dead", kinds(data))

    def test_quiet_still_reports_the_unreadable_file(self):
        write_bytes(self.root, ".opencode/agents/broken.md", b"\xff\xfe")
        handbook(self.root, "writer", "- Check: `true`")
        stderr = sys.stderr
        sys.stderr = capture = _StringIO()
        try:
            code = checkrun_module.run(["--root", self.root, "--quiet"])
        finally:
            sys.stderr = stderr
        self.assertEqual(code, 2)
        self.assertIn("unreadable", capture.getvalue())
        self.assertIn("broken.md", capture.getvalue())

    # -- 5. the third state, and the heuristic tier -----------------------

    def test_unexpanded_variable_is_undecidable_never_dead(self):
        handbook(self.root, "writer",
                 "Run `$OWF_UNSET_DIR/bin/tool.sh` before reporting.")
        data = checkrun_module.check(self.root, resolver=StubResolver())

        self.assertIn("undecidable", kinds(data))
        self.assertNotIn("dead", kinds(data))
        self.assertEqual(data["exit"], 0)

    def test_prose_dead_reference_is_heuristic_and_never_blocks(self):
        handbook(self.root, "writer",
                 "Compare against `bin/ghost.sh` when writing the report.",
                 front="")
        data = checkrun_module.check(self.root, resolver=StubResolver())

        dead = row_of(data, "dead")
        self.assertIsNotNone(dead)
        self.assertFalse(dead["blocking"])
        self.assertIn("HEURISTIC", dead["detail"].upper())
        self.assertEqual(data["exit"], 0)

    def test_bare_wf_command_in_guardrails_exits_127(self):
        handbook(self.root, "writer", "- Check: `true`",
                 guardrails="- NEVER call `wf-handoff --now` by hand.")
        data = checkrun_module.check(
            self.root, resolver=StubResolver({"true": ("/bin/true", True)}))

        row = row_of(data, "not-runnable")
        self.assertIsNotNone(row)
        self.assertTrue(row["blocking"])
        self.assertIn("exits 127", row["detail"])
        self.assertEqual(data["exit"], 1)

    def test_unclosed_fence_is_ambiguous_and_still_read(self):
        script = write(self.root, "bin/verify", "#!/bin/sh\nexit 0\n")
        handbook(self.root, "writer",
                 "- Check: `bash bin/verify`\n\n```bash\nstill open\n")
        data = checkrun_module.check(
            self.root,
            resolver=StubResolver({"bash bin/verify": (script, True)}))

        self.assertIn("ambiguous-markup", kinds(data))
        self.assertTrue(row_of(data, "ambiguous-markup")["blocking"])
        self.assertEqual(data["exit"], 1)

    # -- 6. the tree and the selector -------------------------------------

    def test_agent_selection_walks_departments_and_refuses_two_matches(self):
        write(self.root, ".opencode/agents/eng/writer.md",
              GOVERNED + "\n## Verification\n\n- Check: `true`\n")
        write(self.root, ".opencode/agents/ops/writer.md",
              GOVERNED + "\n## Verification\n\n- Check: `true`\n")
        with self.assertRaises(LookupError):
            checkrun_module.check(self.root, agent="writer",
                                  resolver=StubResolver())
        data = checkrun_module.check(
            self.root, resolver=StubResolver({"true": ("/bin/true", True)}))
        self.assertEqual(len(data["handbooks"]), 2)

    def test_a_missing_agents_tree_is_exit_2_never_0(self):
        with self.assertRaises(IOError):
            checkrun_module.check(self.root, resolver=StubResolver())
        code = checkrun_module.run(["--root", self.root, "--quiet"])
        self.assertEqual(code, 2)

    def test_empty_root_is_refused(self):
        code = checkrun_module.run(["--root", "  "])
        self.assertEqual(code, 2)


class _StringIO(object):
    """A minimal stderr sink: io.StringIO would be one import away, but this test
    file keeps its surface to os, sys, tempfile, unittest."""

    def __init__(self):
        self.parts = []

    def write(self, text):
        self.parts.append(text)

    def flush(self):
        pass

    def getvalue(self):
        return "".join(self.parts)


if __name__ == "__main__":
    unittest.main(verbosity=2)

class PublicSymbols(unittest.TestCase):
    """The three the mechanism ledger binds: masking, resolution, declaration."""

    def test_the_masked_reader_names_its_symbols(self):
        import owf.audit.checkrun as cr
        self.assertTrue(callable(cr.mask_regions))
        self.assertTrue(callable(cr.resolve_token))
        self.assertTrue(callable(cr.check_handbook))
        masked = cr.mask_regions("keep\n```\nCheck: no\n```\nkept\n")
        self.assertNotIn("Check:", masked)
