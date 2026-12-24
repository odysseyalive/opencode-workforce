#!/usr/bin/env python3
"""Wave 4: preflight, checksums, hooks and retire, on temporary trees.

Each one closes a named upstream procedure with the defect it prevents:

  preflight  the config the host drops without a word (F13: a map-form permissions block)
  checksums  a provenance row nobody re-read: the pin drifted, or the carried file is gone; and
             an upstream file added after the review, which no row can name
  hooks      "the guard is on" with no file that registers it, or a module nothing imports
  retire     a role removed from one of the two places and left in the other, or a delete of
             a file this project does not own (I4)

Nothing here touches the real config root or `~/lab/claude-workforce`.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OWF = os.path.join(ROOT, "bin", "owf")
sys.path.insert(0, ROOT)

from owf.audit import checksums as checksums_module  # noqa: E402
from owf.audit import hooks as hooks_module  # noqa: E402


def run(args, cwd=None):
    proc = subprocess.Popen([sys.executable, OWF] + list(args),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            universal_newlines=True, cwd=cwd or ROOT)
    out, err = proc.communicate(timeout=120)
    return proc.returncode, out, err


def write(path, text):
    parent = os.path.dirname(path)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    with open(path, "w") as handle:
        handle.write(text)


def read(path):
    with open(path) as handle:
        return handle.read()


def sha(text):
    if not isinstance(text, bytes):
        text = text.encode("utf-8")
    return hashlib.sha256(text).hexdigest()


AGENT_LIST = """---
description: A generated role
mode: subagent
permissions:
  - action: read
    resource: "*"
    effect: allow
---

# Engineering

Body.
"""

AGENT_MAP = """---
description: A hand-written role
mode: subagent
permissions:
  read: allow
---

# Bad

Body.
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="owf-wave4-")
        self.addCleanup(shutil.rmtree, self.tmp, True)


class Preflight(Base):
    def test_a_clean_tree_passes(self):
        write(os.path.join(self.tmp, ".opencode", "agents", "engineering.md"), AGENT_LIST)
        write(os.path.join(self.tmp, ".opencode", "skills", "text-eval", "SKILL.md"), "x\n")
        write(os.path.join(self.tmp, "opencode.json"), json.dumps({"model": "a/b"}))
        code, out, err = run(["preflight", "--root", self.tmp])
        self.assertEqual(0, code, out + err)
        self.assertIn("preflight: OK", out)

    def test_a_map_form_permission_is_the_f13_finding(self):
        write(os.path.join(self.tmp, ".opencode", "agents", "bad.md"), AGENT_MAP)
        code, out, _ = run(["preflight", "--root", self.tmp])
        self.assertEqual(1, code)
        self.assertIn("bad.md", out)
        self.assertIn("F13", out)

    def test_invalid_json_is_a_finding(self):
        write(os.path.join(self.tmp, ".opencode", "opencode.json"), "{not json\n")
        code, out, _ = run(["preflight", "--root", self.tmp])
        self.assertEqual(1, code)
        self.assertIn("not valid JSON", out)

    def test_a_skill_directory_without_a_skill_md_is_a_finding(self):
        os.makedirs(os.path.join(self.tmp, ".opencode", "skills", "empty"))
        code, out, _ = run(["preflight", "--root", self.tmp])
        self.assertEqual(1, code)
        self.assertIn("empty", out)

    def test_a_chart_without_the_marker_is_a_finding(self):
        write(os.path.join(self.tmp, ".opencode", "workforce", "org-chart.md"),
              "# Org Chart\n\n| Role |\n|---|\n| a |\n")
        code, out, _ = run(["preflight", "--root", self.tmp])
        self.assertEqual(1, code)
        self.assertIn("audit marker", out)

    def test_no_directory_exits_2(self):
        code, _, err = run(["preflight", "--root", os.path.join(self.tmp, "none")])
        self.assertEqual(2, code)
        self.assertIn("no such directory", err)


class Checksums(Base):
    def setUp(self):
        Base.setUp(self)
        self.upstream = os.path.join(self.tmp, "upstream")
        source = "workforce/skills/x/SKILL.md"
        self.source_text = "source text\n"
        write(os.path.join(self.upstream, source), self.source_text)
        self.git("init", "-q")
        self.base = self.commit()
        self.root = os.path.join(self.tmp, "project")
        write(os.path.join(self.root, "owf", "skills", "x", "SKILL.md"), "ported text\n")
        self.write_table(sha(self.source_text)[:16])

    def git(self, *args):
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        out = subprocess.check_output(
            ["git", "-C", self.upstream, "-c", "user.name=owf test",
             "-c", "user.email=owf@example.invalid"] + list(args), env=env)
        return out.decode("utf-8").strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")
        return self.git("rev-parse", "HEAD")

    def checksums(self, *args):
        return run(["checksums", "--root", self.root, "--upstream", self.upstream] + list(args))

    def dispose(self, *rows):
        path = os.path.join(self.root, "owf", "provenance.md")
        write(path, read(path) + "\n## Reviewed and not carried\n\n"
              "| source | decision | reason |\n|---|---|---|\n" + "".join(rows))

    def write_table(self, digest):
        write(os.path.join(self.root, "owf", "provenance.md"),
              "# Provenance\n\nUPSTREAM-REVIEWED: " + self.base + "\n\n| source | commit | sha256 | carried as | defect |\n"
              "|---|---|---|---|---|\n"
              "| `workforce/skills/x/SKILL.md` | `9f97ce96` | `%s…` | "
              "`owf/skills/x/SKILL.md` | a file imported and never re-read |\n"
              "| `workforce/bin/wf-thing` | `9f97ce96` | `abc…` | tracker item 5.5 | "
              "a mechanism with no carrier |\n" % digest)

    def test_matching_hashes_and_present_carriers_pass(self):
        code, out, err = run(["checksums", "--root", self.root, "--upstream", self.upstream])
        self.assertEqual(0, code, out + err)
        self.assertIn("checksums: OK", out)
        self.assertIn("1 checked", out)

    def test_a_drifted_source_is_stale(self):
        write(os.path.join(self.upstream, "workforce/skills/x/SKILL.md"), "changed\n")
        code, out, _ = run(["checksums", "--root", self.root, "--upstream", self.upstream])
        self.assertEqual(1, code)
        self.assertIn("STALE", out)

    def test_a_missing_carried_file_fails(self):
        os.remove(os.path.join(self.root, "owf/skills/x/SKILL.md"))
        code, out, _ = run(["checksums", "--root", self.root, "--upstream", self.upstream])
        self.assertEqual(1, code)
        self.assertIn("MISSING", out)

    def test_no_upstream_reports_unchecked_not_a_pass(self):
        code, out, _ = run(["checksums", "--root", self.root,
                            "--upstream", os.path.join(self.tmp, "absent")])
        self.assertEqual(0, code)
        self.assertIn("UNCHECKED", out)
        self.assertIn("no upstream", out)
        self.assertNotIn("checksums: OK", out)

    def test_a_new_upstream_file_is_named_until_someone_decides(self):
        write(os.path.join(self.upstream, "workforce/bin/wf-new"), "new\n")
        write(os.path.join(self.upstream, "workforce/changes/9.9.9.md"), "not watched\n")
        self.commit()
        code, out, _ = self.checksums()
        self.assertEqual(1, code)
        self.assertIn("UNREVIEWED workforce/bin/wf-new", out)
        self.assertNotIn("9.9.9", out)
        self.assertEqual(["workforce/bin/wf-new"],
                         json.loads(self.checksums("--json")[1])["unreviewed"])
        self.dispose("| `workforce/bin/wf-new` | not carried | this host has no such thing |\n")
        code, out, _ = self.checksums()
        self.assertEqual(0, code, out)
        self.assertIn("checksums: OK", out)

    def test_a_changed_upstream_file_no_row_names_is_unreviewed(self):
        write(os.path.join(self.upstream, "workforce/references/old.md"), "one\n")
        self.base = self.commit()
        self.write_table(sha(self.source_text)[:16])
        self.assertEqual(0, self.checksums()[0])
        write(os.path.join(self.upstream, "workforce/references/old.md"), "two\n")
        self.commit()
        code, out, _ = self.checksums()
        self.assertEqual(1, code)
        self.assertIn("UNREVIEWED workforce/references/old.md", out)

    def test_a_carried_source_upstream_deleted_is_not_a_pass(self):
        os.remove(os.path.join(self.upstream, "workforce/skills/x/SKILL.md"))
        self.commit()
        out = self.checksums()[1]
        self.assertIn("UNCHECKED workforce/skills/x/SKILL.md", out)
        self.assertNotIn("checksums: OK", out)

    def test_a_disposition_without_a_reason_is_a_problem(self):
        for row in ("| `workforce/bin/wf-new` | not carried | |\n",
                    "| `workforce/bin/wf-new` | whatever | because |\n"):
            self.write_table(sha(self.source_text)[:16])
            self.dispose(row)
            code, out, _ = self.checksums()
            self.assertEqual(1, code)
            self.assertIn("PROBLEM", out)

    def test_a_review_commit_upstream_does_not_have_is_unchecked(self):
        self.base = "0123456789abcdef"
        self.write_table(sha(self.source_text)[:16])
        code, out, _ = self.checksums()
        self.assertEqual(0, code)
        self.assertIn("UNCHECKED new upstream files", out)
        self.assertNotIn("checksums: OK", out)

    def test_this_repositorys_own_dispositions_parse(self):
        text = read(os.path.join(ROOT, "owf", "provenance.md"))
        covered, problems = checksums_module.dispositions(text)
        self.assertTrue(covered)
        self.assertEqual([], problems)
        self.assertTrue(checksums_module.REVIEWED.search(text))
        both = set(covered) & set(row["source"] for row in checksums_module.rows(ROOT))
        self.assertEqual(set(), both, "carried and not carried at once")

    def test_no_provenance_exits_2(self):
        empty = os.path.join(self.tmp, "empty")
        os.makedirs(empty)
        code, _, err = run(["checksums", "--root", empty])
        self.assertEqual(2, code)
        self.assertIn("no owf/provenance.md", err)


class Hooks(Base):
    def test_each_plugin_file_and_its_hook_points(self):
        write(os.path.join(self.tmp, "plugins", "owf", "index.js"),
              'import { x } from "./silent.js";\n'
              'await ctx.session.hook("prompt", x);\nawait ctx.tool.hook("execute.after", y);\n')
        write(os.path.join(self.tmp, "plugins", "owf", "silent.js"), "export const x = 1;\n")
        code, out, _ = run(["hooks", "--root", self.tmp])
        self.assertEqual(0, code)
        self.assertIn("execute.after", out)
        self.assertIn("prompt", out)
        # A sibling of index.js is a module of that plugin, not a silent plugin.
        self.assertIn("module(s)", out)
        self.assertIn("silent.js", out)
        self.assertIn("imported by index.js", out)
        self.assertNotIn("ORPHAN", out)

    def test_a_module_nothing_imports_is_an_orphan(self):
        base = os.path.join(self.tmp, "plugins", "owf")
        write(os.path.join(base, "index.js"),
              'import {\n  a, // don\'t drop\n} from "./direct.js";\n'
              '// import { d } from "./dropped.js";\n/*\nimport "./dropped.js";\n*/\n'
              'const u = "http://x"; // import("./dropped.js")\n'
              'await ctx.session.hook("prompt", a);\n')
        write(os.path.join(base, "direct.js"),
              'export { b as a } from "./chained.js";\nconst c = await import(\n  "./lazy.js");\n')
        for name in ("chained.js", "lazy.js", "dropped.js"):
            write(os.path.join(base, name), "export const b = 1;\n")
        write(os.path.join(base, "package.json"), "{}\n")
        code, out, _ = run(["hooks", "--root", self.tmp])
        self.assertEqual(0, code)
        self.assertIn("ORPHAN", out)
        self.assertIn("dropped.js (nothing index.js imports reaches it", out)
        data = json.loads(run(["hooks", "--root", self.tmp, "--json"])[1])
        self.assertEqual(["chained.js", "direct.js", "lazy.js"], data[0]["modules"])
        self.assertEqual(["dropped.js"], data[0]["orphans"])

    def test_a_plain_directory_holds_separate_plugins_not_orphans(self):
        base = os.path.join(self.tmp, ".opencode", "plugins")
        write(os.path.join(base, "index.js"), 'await ctx.session.hook("prompt", x);\n')
        write(os.path.join(base, "guard.js"), 'await ctx.tool.hook("execute.after", y);\n')
        code, out, _ = run(["hooks", "--root", self.tmp])
        self.assertEqual(0, code)
        self.assertNotIn("ORPHAN", out)
        self.assertIn("execute.after            guard.js", out)

    def test_the_shipped_plugin_has_no_orphan(self):
        plugin = os.path.join(ROOT, "owf", "plugin")
        graph = hooks_module.reachable(os.path.join(plugin, "index.js"))
        names = set(name for name in os.listdir(plugin) if name.endswith(".js"))
        self.assertEqual(set(), names - set(os.path.basename(path) for path in graph))

    def test_a_directory_with_no_entry_names_the_file_that_registers_nothing(self):
        write(os.path.join(self.tmp, "plugins", "owf", "lonely.js"), "export const x = 1;\n")
        code, out, _ = run(["hooks", "--root", self.tmp])
        self.assertEqual(0, code)
        self.assertIn("no hook registered", out)
        self.assertIn("lonely.js", out)

    def test_json_lists_the_files(self):
        write(os.path.join(self.tmp, "plugins", "owf", "index.js"),
              'await ctx.shell.hook("create.before", x);\n')
        code, out, _ = run(["hooks", "--root", self.tmp, "--json"])
        self.assertEqual(0, code)
        data = json.loads(out)
        self.assertEqual(["create.before"], data[0]["events"])

    def test_no_plugin_directory_exits_2(self):
        code, _, err = run(["hooks", "--root", self.tmp])
        self.assertEqual(2, code)
        self.assertIn("no plugin files", err)


CHART = """\
# Org Chart

<!-- AUTO-GENERATED by owf audit. Do not hand-edit. -->
<!-- Generated: 2026-12-12 | harness: opencode | owf-version: 0.2.0 -->

## Roles

| Role | Department | Tier | Scope (in) | Verification |
|---|---|---|---|---|
| engineering | Engineering | 3 (IC) | **/*.py | bash tests/run.sh |
| quality | Quality | 3 (IC) | tests/** | bash tests/run.sh |

## Mechanicals
"""


class Retire(Base):
    def setUp(self):
        Base.setUp(self)
        self.chart = os.path.join(self.tmp, ".opencode", "workforce", "org-chart.md")
        write(self.chart, CHART)
        self.agent = os.path.join(self.tmp, ".opencode", "agents", "engineering.md")
        write(self.agent, AGENT_LIST)
        other = os.path.join(self.tmp, ".opencode", "agents", "quality.md")
        write(other, AGENT_LIST)
        record = {
            "version": 1,
            "generated": {
                ".opencode/workforce/org-chart.md": {
                    "sha256": sha(read(self.chart))},
                ".opencode/agents/engineering.md": {
                    "sha256": sha(read(self.agent))},
                ".opencode/agents/quality.md": {
                    "sha256": sha(read(other))},
            },
        }
        write(os.path.join(self.tmp, ".opencode", "workforce", "audit.json"),
              json.dumps(record, indent=2) + "\n")

    def test_a_hired_role_is_removed_from_both_places(self):
        code, out, err = run(["retire", "engineering", "--root", self.tmp])
        self.assertEqual(0, code, out + err)
        self.assertFalse(os.path.exists(self.agent))
        chart = read(self.chart)
        self.assertNotIn("| engineering |", chart)
        self.assertIn("| quality |", chart)
        self.assertIn("retired", out)

    def test_a_hand_edited_agent_is_not_deleted(self):
        write(self.agent, read(self.agent) + "\nhand edit\n")
        code, _, err = run(["retire", "engineering", "--root", self.tmp])
        self.assertEqual(1, code)
        self.assertIn("edited since", err)
        self.assertTrue(os.path.exists(self.agent))

    def test_an_unowned_agent_is_not_deleted(self):
        record_path = os.path.join(self.tmp, ".opencode", "workforce", "audit.json")
        record = json.loads(read(record_path))
        record["generated"].pop(".opencode/agents/quality.md")
        write(record_path, json.dumps(record))
        code, _, err = run(["retire", "quality", "--root", self.tmp])
        self.assertEqual(1, code)
        self.assertIn("not owned", err)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, ".opencode", "agents",
                                                    "quality.md")))

    def test_an_unknown_role_exits_2(self):
        code, _, err = run(["retire", "sales", "--root", self.tmp])
        self.assertEqual(2, code)
        self.assertIn("not in the chart", err)

    def test_a_dry_run_writes_nothing(self):
        before = (sha(read(self.agent)), sha(read(self.chart)))
        code, out, _ = run(["retire", "engineering", "--root", self.tmp, "--dry-run"])
        self.assertEqual(0, code)
        self.assertIn("would delete", out)
        after = (sha(read(self.agent)), sha(read(self.chart)))
        self.assertEqual(before, after)

    def test_no_chart_exits_2(self):
        os.remove(self.chart)
        code, _, err = run(["retire", "engineering", "--root", self.tmp])
        self.assertEqual(2, code)
        self.assertIn("no chart", err)


class DoctrineAgent(unittest.TestCase):
    def test_the_promised_agent_ships_read_only(self):
        path = os.path.join(ROOT, "owf", "agents", "doctrine-auditor.md")
        text = read(path)
        self.assertIn("mode: subagent", text)
        self.assertIn("action: \"*\"", text)
        self.assertIn("effect: deny", text)
        self.assertNotIn("model:", text)
        self.assertIn("UNENFORCED", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
