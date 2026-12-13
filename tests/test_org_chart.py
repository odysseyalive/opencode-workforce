#!/usr/bin/env python3
"""`owf/audit/org_chart.py`: the chart parses, validates and answers queries.

The port's chart is written by `owf/audit/chart.py` (a dated header, a chain of command, the
departments, the roles table, the Mechanicals). These rules read it back the way the
integrating session and a person do:

  * a well-formed chart parses, header lines and all;
  * a missing header or marker is a finding that carries the line it should be on;
  * a duplicate role row is reported against the second row, naming the first;
  * a role whose agent file is missing is GHOST, at the row's line;
  * a query by department and/or tier returns exactly the rows selected;
  * a malformed table cell is a finding, never an exception.

Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import contextlib
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import org_chart  # noqa: E402
from owf.audit import chart as chart_module  # noqa: E402


DEFAULT_ROLES = (
    ("chief", "engineering", 1, "Chief", "src", "`python3 -m unittest`"),
    ("engineer", "engineering", 3, "IC", "src", "`python3 -m unittest`"),
    ("reviewer", "quality", 3, "IC", "tests", "`python3 -m unittest`"),
)
DEFAULT_DEPARTMENTS = (
    ("engineering", "the code", "tests/test_cli.py"),
    ("quality", "the proof", "tests/test_org.py"),
)


def chart_text(roles=None, departments=None, chain=None, headcount=None,
               date="2026-12-12", version="1.0.0"):
    """A chart in the shape `owf/audit/chart.py` renders."""
    roles = DEFAULT_ROLES if roles is None else roles
    departments = DEFAULT_DEPARTMENTS if departments is None else departments
    if headcount is None:
        headcount = (len(roles), len(departments))
    lines = [
        "# Org Chart",
        "",
        org_chart.AUTO_LINE,
        "<!-- Generated: %s | harness: opencode | owf-version: %s -->" % (date, version),
        "<!-- headcount: %d | departments: %d -->" % headcount,
        "",
    ]
    lines.extend(org_chart.HONESTY_LINES)
    lines.append("Deny layer: prose only in this release; `owf hire` writes the role "
                 "permissions.")
    lines.append("")
    lines.append("## Chain of Command")
    lines.append("")
    if chain is None:
        for slug, department, tier, _shape, _scope, _check in roles:
            lines.append("- %s (T%d, %s)" % (slug, tier, department))
    else:
        lines.extend(chain)
    lines.append("")
    lines.append("## Departments")
    lines.append("")
    lines.append("| Department | Owns (the output) | Evidence |")
    lines.append("|---|---|---|")
    for name, owns, evidence in departments:
        lines.append("| %s | %s | %s |" % (name, owns, evidence))
    lines.append("")
    lines.append("## Roles")
    lines.append("")
    lines.append("| Role | Department | Tier | Scope (in) | Verification |")
    lines.append("|---|---|---|---|---|")
    for slug, department, tier, shape, scope, check in roles:
        lines.append("| %s | %s | %d (%s) | %s | %s |"
                     % (slug, department, tier, shape, scope, check))
    lines.append("")
    lines.append("## Mechanicals")
    lines.append("")
    lines.append("| Kind | Command | Where | Source |")
    lines.append("|---|---|---|---|")
    lines.append("| test | `python3 -m unittest` | (root) | package.json |")
    lines.append("")
    lines.append("Covers and destructive scope are not derived in this release, so a "
                 "row is not dispatchable on its own.")
    lines.append("")
    return "\n".join(lines)


def agent_text(deny=True):
    lines = ["---", 'description: "an engineer for the project"', "mode: subagent",
             "permissions:"]
    if deny:
        lines.extend(['  - action: "*"', '    resource: "*"', '    effect: "deny"'])
    else:
        lines.extend(['  - action: "read"', '    resource: "*"', '    effect: "allow"'])
    lines.extend(["---", "", "# Engineer", "", "Do the work inside Scope IN.", ""])
    return "\n".join(lines)


def write(root, rel, text):
    path = os.path.join(root, rel)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)
    return path


def make_root(text=None, agents=("chief", "engineer", "reviewer")):
    """A temp project: the chart plus one agent file per slug in `agents`."""
    root = tempfile.mkdtemp()
    write(root, org_chart.CHART, chart_text() if text is None else text)
    for slug in agents:
        write(root, os.path.join(".opencode", "agents", slug + ".md"), agent_text())
    return root


def line_of(text, needle, start=0):
    """The 1-based line of the first line at or after `start` holding `needle`."""
    for index, line in enumerate(text.splitlines(), 1):
        if index > start and needle in line:
            return index
    raise AssertionError("no line holding %r" % needle)


def quiet(call, argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = call(argv)
    return code, out.getvalue(), err.getvalue()


class ParseRules(unittest.TestCase):
    def test_well_formed_chart_parses(self):
        text = chart_text()
        parsed = org_chart.parse_chart(text)
        self.assertTrue(parsed["is_chart"])
        self.assertEqual(parsed["header"]["auto"]["line"], 3)
        self.assertEqual(parsed["header"]["generated"]["line"], 4)
        self.assertEqual(parsed["header"]["generated"]["date"], "2026-12-12")
        self.assertEqual(parsed["header"]["generated"]["version"], "1.0.0")
        self.assertEqual(parsed["header"]["headcount"]["line"], 5)
        self.assertEqual(parsed["header"]["headcount"]["headcount"], 3)
        self.assertEqual(parsed["header"]["headcount"]["departments"], 2)
        self.assertEqual(parsed["header"]["honesty"]["line"], 7)
        self.assertEqual(parsed["header"]["deny"]["line"], 9)
        self.assertEqual([row["slug"] for row in parsed["roles"]],
                         ["chief", "engineer", "reviewer"])
        self.assertEqual([row["slug"] for row in parsed["chain"]],
                         ["chief", "engineer", "reviewer"])
        self.assertEqual([row["name"] for row in parsed["departments"]],
                         ["engineering", "quality"])
        self.assertEqual(parsed["roles"][0]["tier"], 1)
        self.assertEqual(parsed["roles"][0]["shape"], "Chief")
        self.assertEqual(parsed["roles"][1]["tier"], 3)
        self.assertEqual(parsed["markers"], {})
        self.assertTrue(parsed["present"]["mechanicals"])
        self.assertEqual(parsed["findings"], [])

    def test_missing_header_is_a_finding_with_its_line(self):
        parsed = org_chart.parse_chart("Org notes\n\nnothing that is a chart\n")
        self.assertFalse(parsed["is_chart"])
        hits = [item for item in parsed["findings"]
                if item["kind"] == "missing-header"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["line"], 1)
        self.assertIn("# Org Chart", hits[0]["detail"])

    def test_missing_markers_are_findings_with_their_line(self):
        text = chart_text()
        lines = text.splitlines()
        # Drop the three owned header markers and the blank line after them.
        stripped = "\n".join(lines[:2] + lines[5:])
        parsed = org_chart.parse_chart(stripped)
        hits = [item for item in parsed["findings"]
                if item["kind"] == "missing-marker"]
        self.assertEqual(len(hits), 3)
        labels = " ".join(item["detail"] for item in hits)
        self.assertIn("AUTO-GENERATED", labels)
        self.assertIn("Generated:", labels)
        self.assertIn("headcount:", labels)
        for item in hits:
            self.assertEqual(item["line"], 3)
        self.assertIsNone(parsed["header"]["auto"])
        self.assertIsNone(parsed["header"]["generated"])
        self.assertIsNone(parsed["header"]["headcount"])

    def test_duplicate_role_row_is_reported(self):
        text = chart_text()
        row = "| chief | engineering | 1 (Chief) | src | `python3 -m unittest` |"
        duplicated = text.replace(row, row + "\n" + row, 1)
        parsed = org_chart.parse_chart(duplicated)
        hits = [item for item in parsed["findings"]
                if item["kind"] == "duplicate-role"]
        self.assertEqual(len(hits), 1)
        first = line_of(duplicated, row)
        self.assertEqual(hits[0]["line"], first + 1)
        self.assertIn("chief", hits[0]["detail"])
        self.assertIn("first at line %d" % first, hits[0]["detail"])

    def test_malformed_table_cell_does_not_raise(self):
        text = chart_text()
        good = ("| chief | engineering | 1 (Chief) | src | `python3 -m unittest` |")
        broken = ("| chief | engineering |\n"
                  "|  |  | nope | extra | cells | here |\n"
                  "| pipe \\| name | engineering | 3 (IC) | src | check |")
        parsed = org_chart.parse_chart(text.replace(good, broken, 1))
        slugs = [row["slug"] for row in parsed["roles"]]
        self.assertIn("chief", slugs)
        self.assertIn("pipe | name", slugs)
        chief = [row for row in parsed["roles"] if row["slug"] == "chief"][0]
        self.assertEqual(len(chief["cells"]), 5)
        self.assertTrue(chief["malformed"])
        self.assertEqual(chief["tier"], 0)
        pipe = [row for row in parsed["roles"] if row["slug"] == "pipe | name"][0]
        self.assertEqual(pipe["tier"], 3)
        self.assertEqual(pipe["malformed"], [])
        kinds = [item["kind"] for item in parsed["findings"]]
        self.assertIn("malformed-row", kinds)

    def test_parse_returns_none_without_a_chart(self):
        root = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(root, ".opencode"))
            self.assertIsNone(org_chart.parse(root))
        finally:
            shutil.rmtree(root)


class DiskRules(unittest.TestCase):
    def test_role_without_agent_file_is_ghost(self):
        text = chart_text()
        root = make_root(text, agents=("chief", "engineer"))
        try:
            parsed = org_chart.parse(root)
            ghosts = [item for item in parsed["findings"]
                      if item["kind"] == "ghost"]
            self.assertEqual(len(ghosts), 1)
            self.assertIn("reviewer", ghosts[0]["detail"])
            self.assertEqual(ghosts[0]["line"], line_of(text, "| reviewer |"))
        finally:
            shutil.rmtree(root)

    def test_agent_without_role_row_is_orphan(self):
        root = make_root()
        try:
            write(root, os.path.join(".opencode", "agents", "designer.md"),
                  agent_text())
            parsed = org_chart.parse(root)
            orphans = [item for item in parsed["findings"]
                       if item["kind"] == "orphan-role"]
            self.assertEqual(len(orphans), 1)
            self.assertIn("designer", orphans[0]["detail"])
            self.assertEqual(orphans[0]["line"], 0)
        finally:
            shutil.rmtree(root)

    def test_employees_read_frontmatter_and_chart_row(self):
        root = make_root()
        try:
            parsed = org_chart.parse(root)
            problems = []
            emps = org_chart.employees(root, problems, parsed["roles"])
            self.assertEqual(problems, [])
            chief = [emp for emp in emps if emp["name"] == "chief"][0]
            self.assertIsNotNone(chief["body"])
            self.assertEqual(chief["fields"]["description"],
                             "an engineer for the project")
            self.assertEqual(chief["fields"]["department"], "engineering")
            self.assertEqual(chief["fields"]["tier"], "1")
        finally:
            shutil.rmtree(root)

    def test_fan_out_of_a_flat_org(self):
        root = make_root()
        try:
            parsed = org_chart.parse(root)
            emps = org_chart.employees(root, [], parsed["roles"])
            heads, depts, fan, orphans = org_chart.fan_out(emps)
            self.assertEqual(heads, 3)
            self.assertEqual(depts, 2)
            self.assertEqual(fan, 3)
            self.assertEqual(orphans, [])
        finally:
            shutil.rmtree(root)

    def test_deny_line_counts_role_scoped_denies(self):
        root = tempfile.mkdtemp()
        try:
            write(root, os.path.join(".opencode", "agents", "chief.md"),
                  agent_text(deny=True))
            write(root, os.path.join(".opencode", "agents", "reader.md"),
                  agent_text(deny=False))
            problems = []
            line = org_chart.deny_line(root, problems)
            self.assertEqual(problems, [])
            self.assertIn("1 role-scoped deny rule(s) across 2 agent file(s)", line)
        finally:
            shutil.rmtree(root)


class QueryAndChainRules(unittest.TestCase):
    def test_query_by_department_and_tier_returns_rows(self):
        rows = org_chart.parse_chart(chart_text())["roles"]
        self.assertEqual([row["slug"] for row in
                          org_chart.query(rows, department="engineering")],
                         ["chief", "engineer"])
        self.assertEqual([row["slug"] for row in org_chart.query(rows, tier=3)],
                         ["engineer", "reviewer"])
        self.assertEqual([row["slug"] for row in
                          org_chart.query(rows, department="ENGINEERING", tier="T3")],
                         ["engineer"])
        self.assertEqual(org_chart.query(rows, department="quality", tier=1), [])

    def test_chain_disagreement_is_a_finding(self):
        chain = ["- chief (T2, engineering)",
                 "- engineer (T3, engineering)",
                 "- auditor (T3, quality)"]
        text = chart_text(chain=chain)
        parsed = org_chart.parse_chart(text)
        mismatches = [item for item in parsed["findings"]
                      if item["kind"] == "chain-mismatch"]
        self.assertEqual(len(mismatches), 1)
        self.assertEqual(mismatches[0]["line"], line_of(text, chain[0]))
        self.assertIn("T1", mismatches[0]["detail"])
        orphans = [item for item in parsed["findings"]
                   if item["kind"] == "orphan-chain"]
        self.assertEqual([item["line"] for item in orphans],
                         [line_of(text, chain[2])])
        missing = [item for item in parsed["findings"]
                   if item["kind"] == "missing-chain"]
        self.assertEqual([item["line"] for item in missing],
                         [line_of(text, "| reviewer |")])

    def test_headcount_line_disagreeing_with_the_tables(self):
        text = chart_text(headcount=(9, 9))
        parsed = org_chart.parse_chart(text)
        hits = [item for item in parsed["findings"]
                if item["kind"] == "stale-headcount"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["line"], 5)
        self.assertIn("3 / 2", hits[0]["detail"])


class HeaderWriteRules(unittest.TestCase):
    def test_transform_rewrites_header_and_is_idempotent(self):
        text = chart_text()
        root = make_root(text)
        try:
            problems = []
            new, report = org_chart.transform(
                text, root, "2026-12-13", "1.2.3", "9.9.9", problems)
            self.assertIn("<!-- Generated: 2026-12-13 | harness: opencode | "
                          "owf-version: 9.9.9 -->", new)
            self.assertIn("<!-- headcount: 3 | departments: 2 -->", new)
            self.assertIn("| chief | engineering | 1 (Chief) |", new)
            self.assertEqual(report["prior"], "1.0.0")
            self.assertEqual(report["ghost"], [])
            self.assertEqual(report["duplicate"], [])
            self.assertEqual(sorted(report["new"]), ["chief", "engineer", "reviewer"])
            self.assertEqual(sorted(report["release"]), ["NOT-PROBED"])
            self.assertIn("## Per-Employee Detail", new)
            self.assertIn("### @agent-engineer", new)
            self.assertIn("- Contract stamp:", new)
            self.assertIn("- Release:", new)
            self.assertEqual(problems, [])
            self.assertNotEqual(new, text)
            again, _report = org_chart.transform(
                new, root, "2026-12-13", "1.2.3", "9.9.9", [])
            self.assertEqual(again, new)
        finally:
            shutil.rmtree(root)

    def test_a_written_pass_lands_in_the_detail_block(self):
        text = chart_text()
        root = make_root(text)
        try:
            write(root, os.path.join(".opencode", "workforce", "work",
                                     "probe-20261212T120000Z", "probe-verdicts.tsv"),
                  "handbook\tverdict\treason\nengineer\tPASS\tcould act\n")
            new, report = org_chart.transform(
                text, root, "2026-12-13", "1.2.3", "9.9.9", [])
            self.assertEqual(["engineer"], report["release"].get("PASS"))
            self.assertIn("- Release: probe PASS", new)
            self.assertIn("### @agent-engineer", new)
        finally:
            shutil.rmtree(root)

    def test_transform_refuses_text_that_is_not_a_chart(self):
        root = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(root, ".opencode"))
            problems = []
            new, report = org_chart.transform(
                "not a chart\n", root, "2026-12-13", None, "9.9.9", problems)
            self.assertEqual(new, "not a chart\n")
            self.assertTrue(any("NOT-A-CHART" in item for item in problems))
            self.assertEqual(report["ghost"], [])
            self.assertIsNone(report["prior"])
        finally:
            shutil.rmtree(root)

    def test_main_refuses_without_a_chart(self):
        root = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(root, ".opencode"))
            code, _out, err = quiet(org_chart.main, ["--root", root])
            self.assertEqual(code, 2)
            self.assertIn("owf audit --execute", err)
            self.assertFalse(os.path.exists(os.path.join(root, org_chart.CHART)))
        finally:
            shutil.rmtree(root)

    def test_main_execute_writes_through_the_ownership_record(self):
        text = chart_text()
        root = make_root(text)
        try:
            record = {"version": 1,
                      "generated": {org_chart.CHART: {
                          "sha256": hashlib.sha256(
                              text.encode("utf-8")).hexdigest()}}}
            write(root, org_chart.RECORD, json.dumps(record))
            code, out, err = quiet(org_chart.main,
                                   ["--root", root, "--execute", "--date",
                                    "2026-12-13"])
            self.assertEqual(code, 1, err)
            self.assertIn("wrote", out)
            self.assertIn("ROLE-UNWRITTEN", out)
            with open(os.path.join(root, org_chart.CHART), "r") as handle:
                back = handle.read()
            self.assertIn("Generated: 2026-12-13", back)
            kept = chart_module.load_record(root)
            self.assertEqual(kept["generated"][org_chart.CHART]["sha256"],
                             hashlib.sha256(back.encode("utf-8")).hexdigest())
        finally:
            shutil.rmtree(root)

    def test_main_refuses_a_hand_edited_chart(self):
        text = chart_text()
        root = make_root(text)
        try:
            record = {"version": 1,
                      "generated": {org_chart.CHART: {"sha256": "0" * 64}}}
            write(root, org_chart.RECORD, json.dumps(record))
            code, _out, err = quiet(org_chart.main,
                                    ["--root", root, "--execute", "--date",
                                     "2026-12-13"])
            self.assertEqual(code, 2)
            self.assertIn("hand-edited", err)
            with open(os.path.join(root, org_chart.CHART), "r") as handle:
                self.assertEqual(handle.read(), text)
        finally:
            shutil.rmtree(root)


class EngineAgreementRules(unittest.TestCase):
    """The chart `chart.py` WRITES is the chart this module READS.

    Two readers of one file is the risk: `chart.read_chart_roles` serves `owf org`, `owf
    roster`, `owf hire` and `owf retire`, and this module serves `owf chart`. A parse that
    disagrees would have the two commands describe different companies from the same bytes.
    Nothing tested that until this rule, which renders a chart from the engine's own writer
    and reads it back through both readers.
    """

    def test_the_engine_written_chart_parses_with_the_same_roles(self):
        design = {
            "roles": [
                {"slug": "engineer", "tier": 3, "department": "engineering",
                 "shape": "one IC", "owns": "the code", "scope_in": ["src"],
                 "verification": {"command": "python3 -m unittest"}},
                {"slug": "reviewer", "tier": 2, "department": "quality",
                 "shape": "one IC", "owns": "the proof", "scope_in": ["tests"],
                 "verification": {"command": "python3 -m unittest"}},
            ],
            "departments": [
                {"name": "engineering", "evidence": ["src/"]},
                {"name": "quality", "evidence": ["tests/"]},
            ],
            "mechanicals": [], "notes": [],
        }
        text = chart_module.render_chart(design, date="2026-12-12", version="9.9.9")
        root = tempfile.mkdtemp(prefix="owf-agree-")
        try:
            write(root, os.path.join(".opencode", "workforce", "org-chart.md"), text)
            for role in design["roles"]:
                write(root, os.path.join(".opencode", "agents", role["slug"] + ".md"),
                      "---\ndescription: %s\n---\n" % role["slug"])
            engine = chart_module.read_chart_roles(root)
            parsed = org_chart.parse_chart(text, root)
            self.assertEqual([row["slug"] for row in parsed["roles"]], engine)
            self.assertEqual(org_chart.findings(parsed, root), [],
                             "the engine's own chart is not a finding")
        finally:
            shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
