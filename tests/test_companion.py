#!/usr/bin/env python3
"""`owf/audit/companion.py`: the Core-skill force-refresh, region by region.

Ported from `workforce/bin/wf-companion`. The source's defect is kept as the reason every
rule below exists: Step 4 said "force-refresh the Core skills to current shipped source"
in prose, and nothing performed it. The measured evidence was a dispatcher carrying 11
rungs against 15 shipped and a ledger skill listing 4 record types against 10.

These rules hold the port to the mechanisms, not the prose:

  * the span is anchored to the start of a line, so a line that QUOTES both markers is
    not mistaken for the block (the source's first run wrote over a dispatcher);
  * a lone marker is reported and skipped, never repaired;
  * generated frontmatter opens once, because the first `/org` opened `---\\n---`;
  * a customized skill keeps every byte outside the region, and a skill with no region
    and no migration is reported, not rewritten;
  * a malformed file (invalid UTF-8, mixed line ends) is named and left alone, never a
    traceback;
  * a data-skill contract gap is appended, and the existing bytes stay a prefix;
  * a migration lifts only the texts some release shipped, proves the splice, and falls
    back to a supplement block when it cannot;
  * the Strategic Objective is detected, drafted into a workforce span, and never
    overwrites a filled one;
  * report mode exits 1 for an absent companion, and 2 for a tree it could not open.
"""

import contextlib
import io
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import companion as companion_module  # noqa: E402


def put(base, rel, text, mode="w"):
    path = os.path.join(base, rel)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, mode) as handle:
        handle.write(text)
    return path


def put_bytes(base, rel, data):
    return put(base, rel, data, mode="wb")


def read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def read_text(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


CHECKPOINT = ("<!-- ORG-DISPATCH-CHECKPOINT START -->\n"
              "1. first rung\n"
              "2. second rung\n"
              "<!-- ORG-DISPATCH-CHECKPOINT END -->")

TEMPLATES = """## `/org` — the receptionist

```yaml
---
name: org
description: "Dispatch a task to the right employee."
---
```

## `operating-principles` — the Strategic Objective

```yaml
---
name: operating-principles
description: "The constitution of this org."
---
```

```markdown
# operating-principles

<!-- WF-PRINCIPLES START -->
1. Shipped one.
2. Shipped two.
<!-- WF-PRINCIPLES END -->

<!-- origin: user | immutable: true -->
## Strategic Objective

The template's placeholder objective.
<!-- /origin -->
```

## The CLAUDE.md Constitution Gate
"""

ORG_PROC = """`procedures/org.md` documents its own markers one paragraph above the block:
`<!-- ORG-DISPATCH-CHECKPOINT START -->` / `<!-- ORG-DISPATCH-CHECKPOINT END -->`.

%s
""" % CHECKPOINT

PERSONNEL = """## `personnel-ledger` — the skill that holds these records

| Section | What it carries |
| --- | --- |
| `## Records` | One row per record type. |
| `## Index` | The index rules. |
| `## Schema` | The flat layout. |

<!-- WF-LEDGER-DOCTRINE START -->
The fourth status and the project family live here.
<!-- WF-LEDGER-DOCTRINE END -->

### What makes this better
"""


def doctrine():
    """A shipped tree laid out the way this port reads it: `owf/references/...`."""
    wf = tempfile.mkdtemp()
    put(wf, "owf/references/templates.md", TEMPLATES)
    put(wf, "owf/references/procedures/org.md", ORG_PROC)
    put(wf, "owf/references/personnel-templates.md", PERSONNEL)
    put(wf, "owf/references/principles-history.md", "- `%s`\n- `%s`\n" % (
        companion_module.item_digest("Shipped one."),
        companion_module.item_digest("Shipped two.")))
    return wf


def project():
    root = tempfile.mkdtemp()
    os.makedirs(os.path.join(root, ".opencode"))
    return root


def canonical_principles(wf):
    body = companion_module.materialize_operating_principles(wf)
    sp = companion_module.span(body, companion_module.PRINCIPLES_MARKERS)
    return body[sp[0]:sp[1]]


class SpanAndFrontmatter(unittest.TestCase):
    """The two read rules the source paid a defect for."""

    def test_span_ignores_a_prose_line_that_quotes_both_markers(self):
        text = ("The markers are `%s` / `%s` on one line.\n\n%s\n" % (
            "<!-- ORG-DISPATCH-CHECKPOINT START -->",
            "<!-- ORG-DISPATCH-CHECKPOINT END -->", CHECKPOINT))
        found = companion_module.span(text, companion_module.CHECKPOINT_MARKERS)
        self.assertIsNotNone(found)
        # A bare find would have stopped at the prose line, several lines earlier.
        self.assertLess(text.find("<!-- ORG-DISPATCH-CHECKPOINT START"), found[0])
        body = text[found[0]:found[1]]
        self.assertEqual(2, companion_module.count_units(body))
        self.assertIn("1. first rung", body)
        self.assertNotIn("The markers are", body)

    def test_one_marker_without_its_pair_is_not_a_span(self):
        text = "<!-- WF-PRINCIPLES START -->\ntext\n"
        self.assertIsNone(companion_module.span(
            text, companion_module.PRINCIPLES_MARKERS))
        self.assertTrue(companion_module.lone_marker(
            text, companion_module.PRINCIPLES_MARKERS))

    def test_generated_org_opens_with_one_frontmatter_block(self):
        wf = doctrine()
        body = companion_module.materialize_org(wf)
        ok, why = companion_module.frontmatter_ok(body)
        self.assertTrue(ok, why)
        self.assertEqual("name: org", body.split("\n")[1])
        self.assertNotIn("---\n---", body)
        # The canonical ladder is copied, not re-composed.
        self.assertEqual(1, body.count("ORG-DISPATCH-CHECKPOINT START"))
        self.assertIn("1. first rung", body)

    def test_doubled_frontmatter_is_unloadable(self):
        ok, why = companion_module.frontmatter_ok("---\n---\nname: org\n---\n")
        self.assertFalse(ok)
        self.assertIn("empty frontmatter block", why)


class EvaluateAndRefresh(unittest.TestCase):
    """Absence has a producer; a customized skill is never overwritten."""

    def test_absent_companion_is_materialized_and_reads_back_current(self):
        wf = doctrine()
        root = project()
        entry = companion_module.CORE[0]
        state, _detail, path, body, _t2 = companion_module.evaluate(root, wf, entry)
        self.assertEqual("ABSENT", state)
        self.assertTrue(body)
        ok, back = companion_module.write_and_prove(
            root, wf, entry, path, body, materialize=True)
        self.assertTrue(ok, back)
        self.assertEqual("CURRENT", back)
        self.assertTrue(os.path.isfile(path))
        ok, why = companion_module.frontmatter_ok(read_text(path))
        self.assertTrue(ok, why)

    def test_customized_text_outside_the_region_is_kept(self):
        wf = doctrine()
        root = project()
        entry = companion_module.CORE[0]
        installed = ("# org - my project's own dispatcher\n\nmy note\n\n"
                     "<!-- ORG-DISPATCH-CHECKPOINT START -->\n"
                     "1. an old rung\n"
                     "<!-- ORG-DISPATCH-CHECKPOINT END -->\n\nmy footer\n")
        put(root, ".opencode/skills/org/SKILL.md", installed)
        state, detail, _path, new_body, _t2 = companion_module.evaluate(root, wf, entry)
        self.assertEqual("DRIFTED", state)
        self.assertIn("1 rungs installed vs 2 shipped", detail)
        self.assertTrue(new_body.startswith("# org - my project's own dispatcher"))
        self.assertTrue(new_body.endswith("my footer\n"))
        self.assertIn("2. second rung", new_body)
        self.assertNotIn("an old rung", new_body)

    def test_a_skill_with_no_region_is_reported_not_rewritten(self):
        wf = doctrine()
        root = project()
        entry = companion_module.CORE[0]
        put(root, ".opencode/skills/org/SKILL.md", "# org\n\nno markers here\n")
        state, detail, _path, new_body, _t2 = companion_module.evaluate(root, wf, entry)
        self.assertEqual("NO-REGION", state)
        self.assertIsNone(new_body)
        self.assertIn("REPORT and SKIP", detail)

    def test_mixed_line_ends_are_never_rewritten(self):
        wf = doctrine()
        root = project()
        entry = companion_module.CORE[0]
        raw = (b"---\r\nname: org\r\n---\n"
               b"<!-- ORG-DISPATCH-CHECKPOINT START -->\r\n"
               b"1. old\n"
               b"<!-- ORG-DISPATCH-CHECKPOINT END -->\r\n")
        path = put_bytes(root, ".opencode/skills/org/SKILL.md", raw)
        state, detail, _p, new_body, _t2 = companion_module.evaluate(root, wf, entry)
        self.assertEqual("UNMANAGED", state)
        self.assertIn("mixes CRLF and LF", detail)
        self.assertIsNone(new_body)
        self.assertEqual(raw, read_bytes(path))

    def test_malformed_utf8_is_named_and_never_crashes(self):
        wf = doctrine()
        root = project()
        path = put_bytes(root, ".opencode/skills/org/SKILL.md",
                         b"---\nname: org\n---\n\x80 not utf-8\n")
        state, detail, _p, body, _t2 = companion_module.evaluate(
            root, wf, companion_module.CORE[0])
        self.assertEqual("UNDECODABLE", state)
        self.assertIn("not valid UTF-8", detail)
        self.assertIsNone(body)
        self.assertEqual(b"---\nname: org\n---\n\x80 not utf-8\n", read_bytes(path))
        # The objective reader is strict the same way and returns a state, not a crash.
        state, _d, _p, _t, _m = companion_module.objective_state(root, wf)
        self.assertIn(state, ("UNREADABLE", "ABSENT"))

    def test_refresh_drifted_refreshes_only_drifted_and_creates_nothing(self):
        wf = doctrine()
        root = project()
        put(root, ".opencode/skills/org/SKILL.md",
            "# org\n\n<!-- ORG-DISPATCH-CHECKPOINT START -->\n"
            "1. old\n<!-- ORG-DISPATCH-CHECKPOINT END -->\n")
        refreshed, failures = companion_module.refresh_drifted(root, wf)
        self.assertEqual([], failures)
        self.assertEqual("org", refreshed[0][0])
        self.assertIn("2. second rung", read_text(
            os.path.join(root, ".opencode/skills/org/SKILL.md")))
        self.assertFalse(os.path.exists(
            os.path.join(root, ".opencode/skills/operating-principles")))


class DataSkillContract(unittest.TestCase):
    """A required section is appended; the file it was appended to is a prefix."""

    def _installed(self, root):
        installed = ("---\nname: personnel-ledger\ndescription: \"ours\"\n---\n\n"
                     "# personnel-ledger\n\n## Records\n\nOnly what we wrote.\n")
        put(root, ".opencode/skills/personnel-ledger/SKILL.md", installed)
        return installed

    def test_missing_contract_section_is_appended_from_shipped_source(self):
        wf = doctrine()
        root = project()
        entry = companion_module.CORE[2]
        installed = self._installed(root)
        state, detail, _path, new_body, _t2 = companion_module.evaluate(
            root, wf, entry, sections=["## Records", "## Schema"])
        self.assertEqual("INCOMPLETE", state)
        self.assertIn("## Schema", detail)
        self.assertTrue(new_body.startswith(installed))
        self.assertIn(companion_module.APPEND_NOTE, new_body)
        self.assertIn("## Schema\n\nThe flat layout.", new_body)
        self.assertIn("WF-LEDGER-DOCTRINE START", new_body)
        self.assertIn("Only what we wrote.", new_body)

    def test_undecidable_contract_names_the_missing_detector(self):
        wf = doctrine()
        root = project()
        entry = companion_module.CORE[2]
        self._installed(root)
        state, detail, _path, new_body, _t2 = companion_module.evaluate(root, wf, entry)
        self.assertEqual("UNMANAGED", state)
        self.assertIn("wf-conform", detail)
        self.assertIn("GAP 1", detail)
        self.assertIsNone(new_body)

    def test_a_data_skill_migration_reads_back_with_its_contract_detector(self):
        wf = doctrine()
        root = project()
        entry = companion_module.CORE[2]
        installed = ("---\nname: personnel-ledger\ndescription: \"ours\"\n---\n\n"
                     "# personnel-ledger\n\n## Records\n\nOnly what we wrote.\n")
        path = put(root, ".opencode/skills/personnel-ledger/SKILL.md", installed)
        state, _detail, _p, new_body, t2 = companion_module.evaluate(
            root, wf, entry, sections=["## Records"])
        self.assertEqual("MIGRATE", state)
        ok, why = companion_module.migrate_write(
            root, wf, entry, path, new_body, t2, sections=["## Records"])
        self.assertTrue(ok, why)
        self.assertIn("WF-LEDGER-DOCTRINE START", read_text(path))
        self.assertTrue(read_text(path).startswith(installed))


class Migration(unittest.TestCase):
    """A sacred span is the user's words; a split is proved or not done."""

    def test_migration_lifts_only_shipped_text_out_of_a_user_span(self):
        wf = doctrine()
        canonical = canonical_principles(wf)
        installed = ("# operating-principles\n\n"
                     "<!-- origin: user | immutable: true -->\n"
                     "## General Operating Principles\n"
                     "1. Shipped one.\n"
                     "2. Our own rule.\n"
                     "<!-- /origin -->\n")
        state, detail, new_body, t2 = companion_module.migrate_operating_principles(
            installed, wf, canonical)
        self.assertEqual("MIGRATE", state, detail)
        self.assertIn(canonical, new_body)
        self.assertIn("Our own rule.", new_body)
        self.assertNotIn("1. Shipped one.\n2. Shipped two.", new_body[:new_body.find(
            companion_module.PRINCIPLES_MARKERS[0])])
        # The user's own item stays inside its user span, and T2 has the block to extract.
        self.assertIn("<!-- origin: user | immutable: true -->\n2. Our own rule.",
                      new_body)
        self.assertEqual(1, len(t2))
        self.assertIn("Our own rule.", t2[0][2])

    def test_prove_split_names_a_dropped_user_line(self):
        canonical = ("<!-- WF-PRINCIPLES START -->\n1. Shipped.\n"
                     "<!-- WF-PRINCIPLES END -->")
        before = ["# title", "1. Shipped.", "<!-- origin: user -->",
                  "our own line", "<!-- /origin -->"]
        good = ("# title\n\n" + canonical + "\n\n<!-- origin: user -->\n"
                "our own line\n<!-- /origin -->\n")
        self.assertIsNone(companion_module.prove_split(before, {1}, good, canonical))
        dropped = ("# title\n\n" + canonical + "\n\n<!-- origin: user -->\n"
                   "<!-- /origin -->\n")
        why = companion_module.prove_split(before, {1}, dropped, canonical)
        self.assertTrue(why)
        self.assertIn("our own line", why)

    def test_unprovable_split_becomes_a_supplement_block(self):
        wf = doctrine()
        put(wf, "owf/references/principles-history.md", "- `%s`\n- `%s`\n- `%s`\n" % (
            companion_module.item_digest("Shipped one."),
            companion_module.item_digest("Shipped two."),
            companion_module.item_digest("Shipped three.")))
        canonical = ("<!-- WF-PRINCIPLES START -->\n"
                     "1. Shipped one.\n2. Shipped two.\n3. Shipped three.\n"
                     "<!-- WF-PRINCIPLES END -->")
        installed = ("# operating-principles\n\n"
                     "<!-- origin: user | immutable: true -->\n"
                     "1. Shipped one.\n<!-- /origin -->\n\n"
                     "<!-- origin: user | immutable: true -->\n"
                     "2. Shipped two.\n3. Ours.\n<!-- /origin -->\n")
        state, detail, new_body, t2 = companion_module.migrate_operating_principles(
            installed, wf, canonical)
        self.assertEqual("SUPPLEMENT", state, detail)
        self.assertIn("2 separate user spans", detail)
        self.assertTrue(new_body.startswith(installed))
        self.assertIn("WF-PRINCIPLES-SUPPLEMENT START", new_body)
        self.assertIn("4. Shipped three.", new_body)
        self.assertIn("3. Ours.", new_body)
        self.assertEqual([], t2)

    def test_append_region_refuses_an_unclosed_fence(self):
        wf = doctrine()
        installed = "# personnel-ledger\n\n```\nunclosed\n"
        state, detail, new_body, _t2 = companion_module.migrate_append_region(
            installed, wf, "<!-- WF-LEDGER-DOCTRINE START -->\nx\n"
            "<!-- WF-LEDGER-DOCTRINE END -->")
        self.assertEqual("UNMANAGED", state)
        self.assertIn("unclosed code fence", detail)
        self.assertIsNone(new_body)


class StrategicObjective(unittest.TestCase):
    """Detect the placeholder; draft beside the user's words, never over them."""

    def _root_with_scaffold(self, wf, extra=""):
        root = project()
        body = companion_module.materialize_operating_principles(wf)
        put(root, companion_module.OP_REL, body + extra)
        return root

    def test_placeholder_is_detected_and_drafted_into_a_workforce_span(self):
        wf = doctrine()
        extra = ("\n<!-- origin: user | immutable: true -->\n"
                 "A project principle that must survive.\n<!-- /origin -->\n")
        root = self._root_with_scaffold(wf, extra)
        path = os.path.join(root, companion_module.OP_REL)
        before = read_bytes(path)

        state, _detail, _p, _text, match = companion_module.objective_state(root, wf)
        self.assertEqual("PLACEHOLDER", state)
        self.assertIsNotNone(match)
        self.assertEqual(0, companion_module.draft_objective(
            root, wf, "Ship the thing.", "/audit", execute=False))
        self.assertEqual(before, read_bytes(path))

        self.assertEqual(0, companion_module.draft_objective(
            root, wf, "Ship the thing.", "/audit", execute=True))
        after = read_text(path)
        self.assertIn("<!-- origin: workforce | modifiable: true | drafted-by: /audit -->",
                      after)
        self.assertIn("Ship the thing.", after)
        self.assertIn("A project principle that must survive.", after)
        self.assertEqual("DRAFTED", companion_module.objective_state(root, wf)[0])

    def test_a_filled_objective_is_not_overwritten(self):
        wf = doctrine()
        root = self._root_with_scaffold(wf)
        path = os.path.join(root, companion_module.OP_REL)
        text = read_text(path).replace(
            "The template's placeholder objective.", "Our ratified objective.")
        put(root, companion_module.OP_REL, text)
        before = read_bytes(path)
        self.assertEqual("FILLED", companion_module.objective_state(root, wf)[0])
        self.assertEqual(0, companion_module.draft_objective(
            root, wf, "A model draft.", "/audit", execute=True))
        self.assertEqual(before, read_bytes(path))

    def test_a_comment_marker_in_the_draft_is_refused(self):
        wf = doctrine()
        root = self._root_with_scaffold(wf)
        path = os.path.join(root, companion_module.OP_REL)
        before = read_bytes(path)
        self.assertEqual(2, companion_module.draft_objective(
            root, wf, "<!-- origin: user -->\nnot a draft", "/audit", execute=True))
        self.assertEqual(before, read_bytes(path))


class ExitCodes(unittest.TestCase):
    """An absent companion is a non-zero exit; an unopened tree is 2."""

    def test_report_mode_exits_one_for_an_absent_companion(self):
        wf = doctrine()
        root = project()
        original = companion_module.wf_source_root
        saved = sys.argv
        companion_module.wf_source_root = lambda: wf
        sys.argv = ["companion", "--root", root]
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = companion_module.main()
        finally:
            companion_module.wf_source_root = original
            sys.argv = saved
        self.assertEqual(1, code)
        self.assertIn("INV-CORE", out.getvalue())
        self.assertIn("absent 3", out.getvalue())

    def test_a_tree_without_the_layout_exits_two(self):
        root = tempfile.mkdtemp()
        saved = sys.argv
        sys.argv = ["companion", "--root", root]
        err = io.StringIO()
        try:
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                code = companion_module.main()
        finally:
            sys.argv = saved
        self.assertEqual(2, code)
        self.assertIn("no .opencode", err.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
