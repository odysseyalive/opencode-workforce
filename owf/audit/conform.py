#!/usr/bin/env python3
r"""conform - the decidable half of a handbook audit, on a project tree.

PORTED FROM `workforce/bin/wf-conform` (4,939 lines; wave 4, G5 decided 2026-12-12).
The source split `/workforce verify` into the half a script can decide and the half a
model must: section presence and order, a literal frontmatter key, a resolved path, a
recomputed digest, a line count. This module carries that half. Every check here has a
binary answer or it is not here.

IT REPORTS; IT NEVER REPAIRS. It writes nothing, changes nothing, and it is invoked by no
hook. `owf audit` reads its rows; this module is the between-audit detector.

WHAT A CONFORMATION ASSERTS, section by section, over THIS PORT'S `.opencode/` LAYOUT:

  handbooks (`.opencode/agents/*.md`)
      the frontmatter parses, carries no key the OpenCode agent loader ignores, and a
      chart IC's permissions deny `subagent`; every section is present, in the fixed
      order; `## Directives` resolves or says `(none bound)`; `## Verification` is not
      empty, names one backticked invocation, declares a `Negative:` and (for a code
      role) a `Regression:`; the handbook is under the line and byte ceiling or says
      what its irreducible size is; the probe table covers every section, step and row;
      exit criteria defer to their owner; no step orders a write the same file forbids;
      no step orders a write outside the Guardrails write list; ownership claims do not
      contradict another handbook; a scoped `Skill(<root>:<name>)` resolves here.
  skills (`.opencode/skills/<name>/SKILL.md`, `owf/skills/*/SKILL.md`)
      the frontmatter parses under a strict judge, and every evaluator an audit needs
      carries `CATALOG-ANCHOR.md`.
  integrity
      every sacred block on disk is stamped in `.opencode/workforce/.directives.sha`,
      and a stamped block still hashes to its row.
  records
      a recorded canary PASS has its `platform-local.md`; every DEF names a Class fix
      and reaches the personnel index; a canary record matches the harness it names.

ADAPTATIONS, EACH WITH THE SOURCE LINE IT REPLACES

  1. PATHS. `.claude/agents` -> `.opencode/agents` (`owf/audit/lint.py:31`);
     `.claude/skills` -> `.opencode/skills`; `.claude/workforce/` ->
     `.opencode/workforce/` (`owf/audit/census.py:100-110`).
  2. GOVERNANCE (source 173-178, 4690-4700, 4730). The source's discriminator is the
     `ORG-RECORD` marker. This port carries none (`owf/references/handbook.md:30`). A
     handbook is governed when the ownership record names it or its frontmatter says
     `mode: subagent` - the registration `owf hire` writes - by
     `checkrun.governed_handbook` (`owf/audit/checkrun.py:891`), reused rather than
     restated.
  3. TIER (source 172, 933-938). The source read `tier: N` from the ORG-RECORD. This
     port's chart owns the tier (`owf/audit/chart.py:57-79`), so `chart_tiers()` reads
     the `## Roles` table's Tier cell, and a handbook that states `tier: N` still wins.
  4. THE TOOL CEILING (source 928-1046). OpenCode agents declare `permissions:
     [{action, resource, effect}]`, not `tools:`/`disallowedTools:` (`owf/platform.md`
     F12-F17, `owf/audit/hire.py:197-208`). The source's "dead key" row becomes "no key
     the loader ignores", and its tier-3 pair becomes the measured mechanism: an IC's
     permissions must deny `subagent` and must not allow it (platform F16).
  5. LENGTH (source 350-684). The ceiling is the port's own measured figure, 154 lines
     of authored body (`owf/references/handbook.md:184-196`), not the source's 172.
     `_generated_lines` excludes the generated frontmatter and a `<!-- passages: ... -->`
     line instead of the source's ORG-* block.
  6. MANDATED CLAUSES (source 501-514). Only the two Guardrails clauses this port's
     template carries word for word (`owf/references/handbook.md:135-146`). The Sources
     and Reporting clauses name sections or wording this port does not ship.
  7. THE FRONTMATTER JUDGE (source 836-855). `wf-frontmatter` (553 lines) is unported;
     `frontmatter_errors` is a stdlib-only subset that judges the shapes this port
     writes and the one defect the source measured - a `description:` a strict loader
     refuses. It is named as a GAP below.
  8. THE SOURCES SECTION (source 1061-1135). This port does not ship `## Sources`
     (`owf/references/handbook.md:33-35`), so the two Sources rows and
     `strip_prohibitions` have no population. GAP.
  9. THE REPORTING CONTRACT (source 1391-1454). This port's `## Reporting` is a verdict,
     an artifact path and the commands run (`owf/references/handbook.md:169-179`); the
     upstream REQUEST echo-back, say-the-state and incremental-output clauses are not
     carried. GAP.
 10. INTEGRITY (source 2744-2912). The sidecar path and the census scope are adapted;
     the walk, `.censusignore` read and scratch exclusion are `census.sacred_scope`
     (`owf/audit/census.py:136`), the same function the source delegated to.
 11. THE CANARY RECORD (source 2943-3009). `org-config.md` and `platform-local.md` are
     both in the port (`owf/audit/apply.py:85`), the recorder is `owf apply
     --record-canary`, and the harness row is `opencode --version`.
 12. THE DEFECT RECORDS (source 1691-1825). The store is
     `.opencode/workforce/personnel`; the record and index readers are `owf/audit/ledger.py`
     (`record_ids`, `record_path`, `legacy_records`, `indexed_ids`), one owner.
 13. THE INSTALL ROW (source 2684-2723). This install has no `SKILL.md` version mirror;
     `VERSION` is the anchor (`owf/audit/chart.py:57-79`). The row judges the frontmatter
     of every `SKILL.md` the install ships.

GAPS - a whole section that needs a wave-4 script or a Claude-only surface, skipped by
name with the source line that owns it:

  G1. THE CONVERSION JOURNAL AND THE REMOVAL SET. `swept_undo_paths`, `undo_tree`,
      `check_removal_set`, `check_removal_extraction`, `undo_orig`, `_journal_path_shaped`,
      `_journal_skill_target` and `check_journal` (source 1828-2385) read
      `.claude/workforce/.conversion-journal.md`, `staging/` and a sweep this port does
      not run. No port surface writes those bytes.
  G2. HOOK WIRING. `_personal_root`, `_second_copy`, `check_hook_wiring`, `_hook_rows`
      (source 2430-2551) read `.claude/settings.json`, which this port does not have;
      hooks are plugin files (`owf/plugin/`), and `wf-settings-apply` is DROPped
      (`plan/conversion-inventory.md` §2). The plugin wiring is `owf doctor`'s.
  G3. DATA SKILLS. `is_data_skill`, `data_skills`, `_template_rx`, `record_patterns`,
      `is_record`, `check_data_skill` (source 2554-2742) implement `data-skills.md`,
      which this port does not ship. No skill declares `records-<dataset>` and no
      reference carries the seven-section contract.
  G4. COMPANIONS. `companion_scopes`, `check_companions` (source 3012-3083, 4554-4618)
      assert that an audit materialized `org`, `operating-principles`,
      `personnel-ledger` and the three evaluators. This port materializes no companion
      directory (`wf-companion` is unported, `plan/conversion-inventory.md` §2 DROP).
  G5. ORG EDGES. `org_edges`, `check_org_edges` (source 3086-3156) compare
      `reports-to`/`direct-reports` comment fields. The port chart carries no edge
      (`owf/audit/chart.py:143-170`) and `owf hire` writes no such frontmatter field;
      `org_chart.fan_out` honours one if a project adds it, but no procedure does.
  G6. THE CATALOG ROWS. `check_catalog_read`, `_catread_kept`, `check_retired_kind_read`
      and `check_catalog_pins` (source 3187-3439) resolve catalogs through `wf-catalog`
      (2,943 lines, unported). Their verdicts are the resolver's, never a second list.
  G7. THE ANTI-GASLIGHT CLAUSE. `check_anti_gaslight` (source 3159-3184) is scoped to a
      `## Sources` section this port does not carry.
  G8. THE UPSTREAM STAMP. `passages_advice`, `installed_version` and the
      `workforce-version:` rows (source 72-145, 1456-1508) read an ORG-RECORD this port
      does not have and a stamp no port handbook carries.
  G9. THE CLAUDE TOOL NAMES. The `tools: All tools` row, the phantom `Grep`/`Glob`
      advisory, the `Agent(...)` allowlist row, the body-vs-grant MCP rows and the
      tier-3 skill-spawning row (source 979-1052, 1510-1688) all read keys or servers
      Claude defines. `owf/platform.md` F12-F17 measures the port's permission layer
      instead.
  G10. THE `.spawn` EDGE AND GROUNDING HALVES OF THE WRITE LIST. `check_write_list`
      (source 4373-4518) reads dispatched orders and a grounding file; this port has no
      dispatch layer and `owf audit` writes no grounding. The Procedure/Reporting half
      is ported (source 4324-4371).
  G11. THE `## Backed by peers` SECTION. `peers_problems` (source 774-815) is not
      carried by this port's template (`owf/references/handbook.md:33-35`).

Exit codes, the source's contract unchanged:
    0  every check passed
    1  at least one governed check failed
    2  the tree or a file in it could not be read - NEVER 0 on an unreadable target

Usage
    python3 -m owf.audit.conform [--root DIR] [--json PATH] [--quiet]
    python3 -m owf.audit.conform --def <DEF-record.md>

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import argparse
import fnmatch
import glob
import hashlib
import json
import math
import os
import re
import sys

from owf.audit import apply as apply_module
from owf.audit import census as census_module
from owf.audit import chart as chart_module
from owf.audit import checkrun as checkrun_module
from owf.audit import ledger as ledger_module
from owf.audit import lint as lint_module
from owf.audit import org_chart as org_chart_module

AGENTS = lint_module.AGENTS
SKILLS = os.path.join(".opencode", "skills")
WORKFORCE = os.path.join(".opencode", "workforce")
# The install's own skills, authored at the repository root and shipped by
# `manifest.txt`'s `skill` rows. `check_install` judges them where they are authored.
INSTALL_SKILLS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills")

# Section order is fixed and asserted (`owf/references/handbook.md:214-217`). This port's
# template ships every row to every tier; the source's tier exemptions are kept because
# they can only loosen, and a hand-written Lead must not be failed for omitting a section
# the source's own contract exempts.
SECTIONS = [
    "## Role",
    "## Scope",
    "## Directives",
    "## Chain of Command",
    "## Procedure",
    "## Verification",
    "## Guardrails",
    "## Exit criteria",
    "## Escalation",
    "## Probe",
    "## Reporting",
]

TIER_RX = re.compile(r"tier:\s*(\d)")
# One frontmatter parser for the port: `org_chart.record_fields` (`org_chart.py:240`) is
# the reader `employees()` and the chart use, anchored at column zero so a nested
# `permissions` entry is not mistaken for a top-level key.
FM_RX = org_chart_module.FM_RX
# The FRONTMATTER KEYS THE OPENCODE AGENT LOADER READS, from `owf/audit/hire.py:197-208`
# and `owf/platform.md` F12: `description`, `mode`, `permissions`, and optional
# `name` and `steps` (F49).
# Any other key written here is a Claude key the loader ignores - a ceiling that reads as
# present and grants nothing, which is exactly the source's `allowed-tools:` defect.
LOADED_KEYS = frozenset(("name", "description", "mode", "permissions", "steps"))
# One pass key per line. Both `- action: "x"` and `action: x` are accepted, because a
# hand-edited block may drop the list marker and the loader still reads it.
PERM_ACTION_RX = re.compile(r"^\s*-\s*action:\s*[\"']?([^\"'\n]+?)[\"']?\s*$", re.M)
PERM_EFFECT_RX = re.compile(r"^\s*effect:\s*[\"']?([^\"'\n]+?)[\"']?\s*$", re.M)

# `owf/references/handbook.md:184-196` derives 154 authored lines from the upstream's
# measured 172 minus its 18 generated ORG-RECORD lines. The number is restated here
# because a checker cannot read prose; `--ceiling` exists for a project that measured its
# own. A Lead is not held to it (source 1170-1186).
DEFAULT_LENGTH_CEILING = 154
# The byte budget is the measured ceiling at the measured density (source 364-384).
MEASURED_BYTES_PER_LINE = 113
# HOW FAR ABOVE ITS REACHABLE FLOOR AN IC MAY SIT BEFORE THE SPLIT IS ORDERED DOWN TO THAT
# FLOOR (source 387-397). `_ic_floor` is a lower bound, and a real relocation pass keeps some
# binding prose. Measured upstream on 2026-12-21, not here: ICs already relocated to a
# recorded floor sat 1.12 to 1.70 times their computed one, so under this ratio a handbook
# may already be at its real floor. Also stated in `owf/references/handbook.md` section Caps
# defaults; nothing keeps the two in agreement.
NEAR_FLOOR_RATIO = 1.75

# A MEASURED FLOOR, RECORDED ONCE, READ ON EVERY RUN (source 386-450). The port ships no
# writer for it (G8), but the reader is host-neutral and a project may record one by hand
# in the documented grammar.
LENGTH_FLOORS_REL = os.path.join(WORKFORCE, "length-floors.md")
FLOOR_BASIS = "authored"
FLOOR_ROW_RX = re.compile(
    r"^\|\s*`?([\w.-]+\.md)`?\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*`?([^|`]+?)`?\s*\|"
    r"\s*(\d{4}-\d{2}-\d{2})\s*\|(?:\s*(" + FLOOR_BASIS + r")\s*\|)?\s*$")

RELOCATABLE_SECTIONS = ("Scope", "Procedure", "Verification")

# THE CONTRACT-MANDATED CLAUSES: text the template requires word for word, so no author
# wrote it and none can relocate it (source 488-514). Only the two this port's template
# carries (`owf/references/handbook.md:135-146`).
MANDATED_CLAUSES = (
    ("Guardrails", "if your work order names a tool you do not have"),
    ("Guardrails", "never leave a background shell or process running"),
)
_LIST_ITEM_RX = re.compile(r"^\s*(?:[-*+]|\d+[a-z]?[.)])\s+")
# A machine-written line in the body: the frontmatter and a passages record. The source
# excluded its ORG-* block here; this port's equivalent is the generated frontmatter plus
# any `<!-- passages: ... -->` line (`owf/audit/passages.py:121`).
GENERATED_LINE_RX = re.compile(r"^[ \t]*<!--\s*passages:.*-->[ \t]*$")


def read_length_floors(root):
    """({handbook basename: floor}, [malformed line]) from `LENGTH_FLOORS_REL`.

    A floor is `{lines, bytes, evidence, measured, basis, evidence_ok}`. A floor whose
    evidence cannot be read is an assertion and does not count. Any other line starting
    with `|` is returned as malformed, never silently dropped.
    """
    path = os.path.join(root, LENGTH_FLOORS_REL)
    floors, malformed = {}, []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            body = handle.read()
    except (OSError, UnicodeDecodeError):
        return floors, malformed
    real_root = os.path.realpath(root)
    for line in body.splitlines():
        text = line.strip()
        if (not text.startswith("|") or re.match(r"^\|\s*handbook\s*\|", text)
                or re.match(r"^\|[-|\s:]+\|$", text)):
            continue
        match = FLOOR_ROW_RX.match(text)
        if not match:
            malformed.append(text[:90])
            continue
        evidence = match.group(4).strip()
        absolute = os.path.realpath(os.path.join(root, evidence))
        floors[match.group(1)] = {
            "lines": int(match.group(2)), "bytes": int(match.group(3)),
            "evidence": evidence, "measured": match.group(5),
            "basis": match.group(6),
            "evidence_ok": (not os.path.isabs(evidence)
                            and absolute.startswith(real_root + os.sep)
                            and os.path.isfile(absolute)),
        }
    return floors, malformed


def _generated_lines(body):
    """0-based indexes of the lines no author writes: the frontmatter (the `owf hire`
    writer emits it) and a `<!-- passages: ... -->` line (a recorder writes it)."""
    lines = body.splitlines()
    match = FM_RX.match(body)
    first = match.group(0).count("\n") if match else 0
    out = set(range(first))
    for index in range(first, len(lines)):
        if GENERATED_LINE_RX.match(lines[index]):
            out.add(index)
    return out


def _clause_key(line):
    return re.sub(r"[*_`]", "", _LIST_ITEM_RX.sub("", line, count=1)).strip().lower()


def _clause_extent(lines, index):
    """Lines in the paragraph or list item that starts at `index`."""
    item = bool(_LIST_ITEM_RX.match(lines[index]))
    count = 1
    for line in lines[index + 1:]:
        stripped = line.strip()
        if (not stripped or stripped.startswith("#") or stripped.startswith("<!--")
                or _LIST_ITEM_RX.match(line) or (item and not line[:1].isspace())):
            break
        count += 1
    return count


def _clause_hits(lines):
    """[(clause, first line index, extent)] for every MANDATED_CLAUSES opener, read
    inside the section the clause belongs to."""
    hits, section_name = [], None
    for index, line in enumerate(lines):
        heading = re.match(r"^## (.+?)[ \t]*$", line)
        if heading:
            section_name = heading.group(1)
            continue
        key = _clause_key(line)
        for clause in MANDATED_CLAUSES:
            if (section_name and (section_name == clause[0]
                                  or section_name.startswith(clause[0] + " "))
                    and key.startswith(clause[1])):
                hits.append((clause, index, _clause_extent(lines, index)))
                break
    return hits


_TEMPLATE_CAPS = None


def _template_clause_caps():
    """{clause: lines it spans in the shipped template}, read once from
    `owf/references/handbook.md`. An unreadable template caps that clause at 0, so the
    row counts it as authored - never a guessed size."""
    global _TEMPLATE_CAPS
    if _TEMPLATE_CAPS is None:
        _TEMPLATE_CAPS = {}
        path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "references", "handbook.md")
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        except (OSError, UnicodeDecodeError):
            text = ""
        match = re.search(r"^```markdown\n(.*?)^```\n", text, re.S | re.M)
        if match:
            for clause, _index, extent in _clause_hits(match.group(1).splitlines()):
                _TEMPLATE_CAPS.setdefault(clause, extent)
    return _TEMPLATE_CAPS


def _mandated_clause_lines(body):
    """0-based indexes of the lines `MANDATED_CLAUSES` account for in `body`."""
    caps, out = _template_clause_caps(), set()
    for clause, index, extent in _clause_hits(body.splitlines()):
        out.update(range(index, index + min(extent, caps.get(clause, 0))))
    return out


def _without(body, drop):
    kept = [line for index, line in enumerate(body.splitlines()) if index not in drop]
    return "\n".join(kept) + ("\n" if kept and body.endswith("\n") else "")


def length_measure(body):
    """What the length row measures, and what a recorded floor is measured in.

    `lines`/`bytes` - the AUTHORED body: the handbook less its generated lines (the
    frontmatter `owf hire` writes, a `<!-- passages: ... -->` record) and less its
    contract-mandated clauses. `owf/references/handbook.md:191-196` says the ceiling
    counts the authored body and that the generated frontmatter sits outside it, so this
    port cannot carry the source's ORG-RECORD allowance arithmetic unchanged.
    `clause_lines`/`clause_bytes` - what those clauses came to.
    `floor_lines`/`floor_bytes` - the same authored body; a floor is a statement about
    what an author can still relocate.
    """
    lines = body.splitlines()
    clauses = _mandated_clause_lines(body)
    authored = _without(body, clauses | _generated_lines(body))
    clause_bytes = len("\n".join(lines[index] for index in sorted(clauses)).encode("utf-8"))
    size = len(authored.encode("utf-8"))
    return {
        "lines": len(authored.splitlines()), "bytes": size,
        "clause_lines": len(clauses), "clause_bytes": clause_bytes,
        "floor_lines": len(authored.splitlines()), "floor_bytes": size,
        "counted": authored,
    }


PROBE_CITE_RX = re.compile(r"`##([^`\n]+)`")


def _ic_floor(body):
    """(floor, mandated, breakdown) for an IC handbook's length.

    `body` is the authored body (`length_measure`'s `counted`), so the generated
    frontmatter is already outside it. `mandated` counts the lines this check itself
    requires from an author: each `## Probe` row that cites a section in backticks. The
    port's own frontmatter is generated, so there is no other mandated line to subtract
    (source 616-684 subtracted the ORG-* block; this port has none).
    `floor` is the line count with every RELOCATABLE_SECTIONS section reduced to its
    residue: the heading plus a pointer line, and for `## Verification` its `Check:`/
    `Regression:`/`Negative:` lines.
    """
    lines = body.splitlines()
    mandated = 0
    probe = section(body, "## Probe") or ""
    for line in probe.splitlines():
        cells = line.strip().split("|")
        if line.lstrip().startswith("|") and len(cells) > 2 and PROBE_CITE_RX.search(cells[1]):
            mandated += 1
    blocks, name, count = [], "preamble", 0
    for line in lines:
        heading = re.match(r"^## (.+?)[ \t]*$", line)
        if heading:
            blocks.append((name, count))
            name, count = heading.group(1), 0
        count += 1
    blocks.append((name, count))
    check_residue_rx = re.compile(
        r"^\s*(?:\*\*)?(?:Check|Regression|Negative)\b\s*:", re.I)
    relocatable = 0
    for heading, claimed in blocks:
        if not any(heading == item or heading.startswith(item + " ")
                   for item in RELOCATABLE_SECTIONS):
            continue
        residue = 2                                   # heading + a pointer line
        if heading == "Verification" or heading.startswith("Verification "):
            residue += sum(1 for line in (section(body, "## " + heading) or "").splitlines()
                           if check_residue_rx.match(line))
        relocatable += max(0, claimed - residue)
    breakdown = " \u00b7 ".join("%s %d" % (heading, claimed)
                               for heading, claimed in blocks if claimed)
    return len(lines) - relocatable, mandated, breakdown


class Result(object):
    def __init__(self):
        self.rows = []
        self.unreadable = []
        self.scratch_skipped = 0
        self.counts = []

    def add(self, ok, name, detail=""):
        self.rows.append({"ok": bool(ok), "check": name, "detail": detail})

    def count(self, line):
        """A population count, printed under the summary on EVERY run, zero included.

        A passing row is not printed, so a check that examined nothing and a check that
        found nothing wrong look identical without this channel (`wf-conform` DEF-Q-004).
        """
        self.counts.append(line)

    def advise(self, name, detail=""):
        """A finding that is reported and does NOT set the exit code."""
        self.rows.append({"ok": False, "check": name, "detail": detail,
                          "advisory": True})

    @property
    def failed(self):
        return [row for row in self.rows
                if not row["ok"] and not row.get("adopted") and not row.get("advisory")]

    @property
    def advisory_findings(self):
        return [row for row in self.rows if row.get("advisory")]

    @property
    def adopted_findings(self):
        return [row for row in self.rows if not row["ok"] and row.get("adopted")]

    @property
    def adopted(self):
        return [row for row in self.rows if row.get("adopted")]


def section(body, heading):
    """Text under a HEADING - line-anchored, never a bare substring search.

    A prose mention of `## Verification` before the heading handed every reader the tail
    of `## Procedure` (source 741-771). Trailing text on the heading line is tolerated,
    because `## Verification` is read the same way everywhere. Returns None when the
    heading is absent - distinct from an empty section.
    """
    match = re.search(r"^" + re.escape(heading) + r"[ \t]*[^\n]*$(.*?)(?=^## |\Z)",
                      body, re.S | re.M)
    return match.group(1) if match else None


def read(path, res):
    try:
        with open(path, "r", encoding="utf-8", errors="strict") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError) as exc:
        res.unreadable.append("%s: %s" % (path, type(exc).__name__))
        return None


def _digest(path):
    """sha256 of a file, or None if unreadable. Unreadable is not 'equal'."""
    try:
        with open(path, "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()
    except OSError:
        return None


def frontmatter(body):
    """`{key: value}` from a `---` block's TOP-LEVEL keys, or None when there is none.

    The parser is `org_chart.record_fields` (`owf/audit/org_chart.py:240-262`), the one
    reader this port's chart and roster use. The source's flat reader (857-866) would
    read this port's nested `permissions` entries as top-level keys and report every
    hired agent as carrying dead keys. Keys come back lowercased; every caller here
    compares case-blind.
    """
    return org_chart_module.record_fields(body)


def frontmatter_errors(body):
    """(present, findings) from a stdlib-only judge of the frontmatter block.

    ADAPTATION 7: `wf-frontmatter` (553 lines) is unported. This subset judges the shapes
    this port writes - a list-form `permissions` block, a quoted `description` - and the
    defect the source measured on 2026-11-11: a `description:` a strict YAML loader
    refuses. A line that is not a mapping key, a tab indent, an unterminated quote or
    bracket, a duplicate key, and a plain scalar carrying `: ` are findings.
    """
    match = FM_RX.match(body or "")
    if not match:
        return False, []
    findings, seen = [], set()
    for number, line in enumerate(match.group(1).splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith("\t") or line.lstrip("\t ") != line.lstrip(" "):
            findings.append("line %d: a tab indents a YAML line" % number)
            continue
        stripped = line.strip()
        if stripped.startswith("- "):
            stripped = stripped[2:].strip()
        if ":" not in stripped:
            findings.append("line %d: not a YAML `key: value` line" % number)
            continue
        key, _sep, value = stripped.partition(":")
        key = key.strip()
        value = value.strip()
        if not re.match(r"^[A-Za-z][A-Za-z0-9_-]*$", key):
            findings.append("line %d: %r is not a YAML key" % (number, key[:40]))
            continue
        if not line.startswith((" ", "\t")) and not line.startswith("- "):
            if key in seen:
                findings.append("line %d: duplicate key %r" % (number, key))
            seen.add(key)
        if value[:1] in ("\"", "'") and not _closes(value, value[0]):
            findings.append("line %d: unterminated quoted scalar" % number)
        elif value[:1] in ("[", "{") and not _closes(value, "]" if value[0] == "[" else "}"):
            findings.append("line %d: unterminated flow collection" % number)
        elif value[:1] not in ("\"", "'", "[", "{", "|", ">") and ": " in value:
            findings.append("line %d: an unquoted scalar carries `: `, which YAML refuses"
                            % number)
    return True, findings


def _closes(value, closer):
    """A quoted or bracketed scalar closes on its own line, honouring a backslash."""
    index = 1
    while index < len(value):
        char = value[index]
        if char == "\\" and closer in ("\"", "'"):
            index += 2
            continue
        if char == closer:
            return True
        index += 1
    return False


def permission_pairs(body):
    """[(action, effect)] from the frontmatter's list-form `permissions` block."""
    block = FM_RX.match(body or "")
    if not block:
        return []
    out, current = [], None
    for line in block.group(1).splitlines():
        action = PERM_ACTION_RX.match(line)
        if action:
            if current:
                out.append(current)
            current = [action.group(1).strip(), None]
            continue
        effect = PERM_EFFECT_RX.match(line)
        if effect and current is not None:
            current[1] = effect.group(1).strip()
    if current:
        out.append(current)
    return [(action, effect) for action, effect in out]


def chart_tiers(root):
    """{role slug: tier} from the chart's `## Roles` table, third cell, or {}.

    SOURCE 172/933-938 read `tier: N` from the ORG-RECORD. This port's chart owns it
    (`owf/audit/chart.py:57-79`), and `owf/audit/org_chart.py:264` supplies it the same
    way. The first cell is the role slug, the third the tier in `3 (IC)` form.
    """
    path = os.path.join(root, chart_module.CHART)
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError):
        return {}
    span = re.search(r"(?ms)^## Roles\s*$(.*?)(?=^## |\Z)", text)
    if not span:
        return {}
    out = {}
    for line in span.group(1).splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 3 or cells[0].lower() == "role" or set(cells[0]) <= set("-: "):
            continue
        tier = re.match(r"^T?(\d+)\b", cells[2].strip("`* "))
        if tier:
            out[cells[0].strip("`* ")] = int(tier.group(1))
    return out


def tier_of(name, body, tiers):
    """The handbook's tier: a literal `tier: N` wins, then the chart's row, else None."""
    match = TIER_RX.search(body or "")
    if match:
        return int(match.group(1))
    return (tiers or {}).get(name)


def check_adopted(path, body, res):
    """An agent this project did not hire. Report runtime hazards; impose no shape.

    The source's ADOPT rule (869-912): a hand-authored agent was never under the handbook
    contract, so holding it to the template reports a dozen failures about a promise it
    never made. Only a RUNTIME hazard is checked, and it is reported, never enforced.
    """
    name = os.path.basename(path)
    hazards = []
    _present, bad = frontmatter_errors(body)
    if bad:
        hazards.append("frontmatter is not valid YAML, so a strict loader cannot load this "
                       "agent: " + "; ".join(bad))
    fields = frontmatter(body) or {}
    ignored = sorted(key for key in fields if key.lower() not in LOADED_KEYS)
    if ignored:
        hazards.append("declares %s - the OpenCode agent loader reads %s, so these keys "
                       "are silently ignored and any ceiling among them does not exist "
                       "(owf/platform.md F12)"
                       % (", ".join("`%s:`" % key for key in ignored),
                          ", ".join("`%s:`" % key for key in sorted(LOADED_KEYS))))
    res.rows.append({"ok": not hazards,
                     "check": "%s: adopted (not hired by this project)" % name,
                     "detail": "; ".join(hazards), "adopted": True})


def check_handbook(path, body, res, ceiling, floors=None, tiers=None):
    name = os.path.basename(path)
    fields = frontmatter(body)
    present, bad = frontmatter_errors(body)
    res.add(fields is not None and not bad, "%s: frontmatter parses" % name,
            "; ".join(bad) if bad else "no `---` frontmatter block opens the file")
    if fields is None:
        return

    tier = tier_of(name[:-3], body, tiers)

    # THE DEAD-KEY CEILING (source 924-931, adapted 4). `owf hire` writes `description`,
    # `mode` and `permissions`; a Claude key is ignored with no signal, so a ceiling
    # written under one is no ceiling at all.
    ignored = sorted(key for key in fields if key.lower() not in LOADED_KEYS)
    res.add(not ignored, "%s: frontmatter declares only keys the agent loader reads" % name,
            "declares %s; the OpenCode agent loader reads %s, so these keys are ignored "
            "with no error and any ceiling among them does not exist "
            "(owf/platform.md F12-F13)"
            % (", ".join("`%s:`" % key for key in ignored),
               ", ".join("`%s:`" % key for key in sorted(LOADED_KEYS))))

    res.add(tier is not None, "%s: the chart states a tier" % name,
            "no `tier: N` in the handbook and no row in the chart's `## Roles` table; "
            "the tier drives every tier-conditional rule here (owf/audit/chart.py:57)")

    # Section presence and order (`owf/references/handbook.md:214-217`), with the
    # source's two tier-conditional exemptions (940-974).
    expected = [
        item for item in SECTIONS
        if not (tier in (1, 2) and item == "## Procedure")
        and not (tier == 3 and item == "## Chain of Command")
    ]
    positions, missing = [], []
    for item in expected:
        index = body.find("\n" + item)
        if index < 0:
            missing.append(item)
        else:
            positions.append((index, item))
    res.add(not missing, "%s: every required section present" % name,
            "missing: %s" % missing)
    ordered = [item for _index, item in sorted(positions)]
    res.add(ordered == [item for item in expected if item not in missing],
            "%s: sections in the fixed order" % name,
            "found order: %s" % ordered)

    if tier == 3:
        # SKILL.md rule 3, the port's measured mechanism: an IC's ceiling is its deny
        # list (`owf/platform.md` F16), and `owf hire` writes `subagent: deny`
        # (`owf/audit/hire.py:157-194`).
        pairs = permission_pairs(body)
        denies = any(action.lower() == "subagent" and (effect or "").lower() == "deny"
                     for action, effect in pairs)
        allows = any(action.lower() == "subagent" and (effect or "").lower() != "deny"
                     for action, effect in pairs)
        res.add(denies and not allows,
                "%s: IC permissions deny `subagent`" % name,
                "an IC cannot delegate, and the measured mechanism is the permission "
                "deny, not prose or depth (owf/platform.md F16). Add "
                "`- action: \"subagent\"` / `effect: \"deny\"`, and no allow for it")

    # Directives reach the employee, or say plainly that none bind it.
    directives = section(body, "## Directives")
    if directives is not None:
        res.add("(none bound)" in directives
                or (os.path.join(WORKFORCE, "directives") + "/") in directives,
                "%s: Directives section resolves or declares none" % name,
                "a blank Directives section reads as 'none bound' and is not "
                "(owf/references/handbook.md:73-78)")

    # THE LENGTH ROWS (source 1151-1317). The ceiling is the port's own 154-line
    # authored-body figure, a Lead is observed rather than judged, and a recorded floor
    # replaces the order while it holds.
    measure = length_measure(body)
    counted = measure["counted"]
    body_lines = measure["lines"]
    body_bytes = measure["bytes"]
    byte_budget = ceiling * MEASURED_BYTES_PER_LINE
    over_bytes = body_bytes > byte_budget
    density = "%s B (%d B/line)" % ("{:,}".format(body_bytes),
                                    body_bytes // max(body_lines, 1))
    clause_note = ("" if not measure["clause_lines"] else
                   "; %d line(s) / %s B of contract-mandated clauses not counted "
                   "(owf/references/handbook.md:184-196)"
                   % (measure["clause_lines"], "{:,}".format(measure["clause_bytes"])))
    density += clause_note
    floor, mandated, breakdown = _ic_floor(counted)
    if tier == 2:
        res.advise(
            "%s: Lead handbook length OBSERVED, not judged" % name,
            "%d lines, %s. The %d-line ceiling was measured on an IC handbook; no Lead "
            "floor has ever been measured, so none is asserted and no relocation is "
            "ordered here. Why, and what measurement is owed: "
            "owf/references/handbook.md:193-196. ADVISORY: this row blocks nothing"
            % (body_lines, density, ceiling))
    elif body_lines <= ceiling and not over_bytes:
        res.add(True, "%s: within the %d-line ceiling" % (name, ceiling))
    elif body_lines > ceiling and floor > ceiling and body_lines < NEAR_FLOOR_RATIO * floor:
        res.advise(
            "%s: IC handbook length OBSERVED - the required content alone exceeds the "
            "ceiling" % name,
            "%d lines, %s: %d are lines this check itself requires (the Probe rows "
            "citing a section; the generated frontmatter sits outside this measure), "
            "and %d are authored. With the relocatable sections reduced to the heading, "
            "a pointer and Verification's Check/Regression/Negative lines it would be "
            "%d, over %d, so no relocation is ordered: it cannot reach the ceiling, and "
            "under %g times that floor (an order starts at %d lines) it may already be at "
            "its real one. By section: %s. ADVISORY: this row blocks nothing"
            % (body_lines, density, mandated, body_lines - mandated, floor, ceiling,
               NEAR_FLOOR_RATIO, math.ceil(NEAR_FLOOR_RATIO * floor), breakdown))
    else:
        # Far above a floor that is itself over the ceiling, the target is that floor: no
        # relocation reaches the ceiling, so the row never names it as one.
        to_floor = body_lines > ceiling and floor > ceiling
        if to_floor:
            why = ("%d lines, %s. The ceiling is out of reach: with the relocatable "
                   "sections at their irreducible residue it would be %d lines, its "
                   "reachable floor, and %d is at least %g times that, so the floor is the "
                   "target (%d lines required by this check, %d authored. By section: %s)"
                   % (body_lines, density, floor, body_lines, NEAR_FLOOR_RATIO, mandated,
                      body_lines - mandated, breakdown))
        elif body_lines > ceiling and over_bytes:
            why = ("%d lines AND %s, against %d lines / %s B"
                   % (body_lines, density, ceiling, "{:,}".format(byte_budget)))
        elif body_lines > ceiling:
            why = "%d lines, against %d%s" % (body_lines, ceiling, clause_note)
        else:
            longest = max([len(line) for line in counted.splitlines()] or [0])
            shape = ("the weight is concentrated - longest line %s characters"
                     % "{:,}".format(longest) if longest > 4 * MEASURED_BYTES_PER_LINE
                     else "the prose is uniformly dense - longest line %s characters"
                          % "{:,}".format(longest))
            why = ("%s - WITHIN the %d-line count and over the %s B the same ceiling buys "
                   "at the density it was measured at (%d B/line); %s"
                   % (density, ceiling, "{:,}".format(byte_budget),
                      MEASURED_BYTES_PER_LINE, shape))
        if body_lines > ceiling and not to_floor:
            why += (" (%d of them required by this check, %d authored; %d with the "
                    "relocatable sections at their irreducible residue. By section: %s)"
                    % (mandated, body_lines - mandated, floor, breakdown))
        recorded = (floors or {}).get(name)
        if recorded and recorded.get("basis") == FLOOR_BASIS:
            now_lines, now_bytes = measure["floor_lines"], measure["floor_bytes"]
            unit = " of authored body (frontmatter and mandated clauses excluded)"
        else:
            now_lines = len(body.splitlines())
            now_bytes = len(body.encode("utf-8"))
            unit = " (whole file)"
        if (recorded and recorded["evidence_ok"] and now_lines <= recorded["lines"]
                and now_bytes <= recorded["bytes"]):
            res.advise(
                "%s: IC handbook length at its MEASURED FLOOR - no split ordered" % name,
                "%s. A relocation pass stopped at a measured floor of %d lines / %s B%s "
                "on %s; evidence %s (%s). This row reports that floor instead of ordering "
                "the same split again. ADVISORY: this row blocks nothing"
                % (why, recorded["lines"], "{:,}".format(recorded["bytes"]), unit,
                   recorded["measured"], recorded["evidence"], LENGTH_FLOORS_REL))
        else:
            floor_note = ""
            if recorded and not recorded["evidence_ok"]:
                floor_note = ("The floor recorded for it cites %s, which is not a file "
                              "inside this project, so it does not count. "
                              % recorded["evidence"])
            elif recorded:
                floor_note = ("A floor of %d lines / %s B%s was recorded on %s, and this "
                              "handbook is now past it (%+d lines, %+d B), so the floor "
                              "no longer counts. "
                              % (recorded["lines"], "{:,}".format(recorded["bytes"]),
                                 unit, recorded["measured"],
                                 now_lines - recorded["lines"],
                                 now_bytes - recorded["bytes"]))
            res.advise(
                "%s: IC handbook length over its reachable floor" % name if to_floor
                else "%s: within the %d-line ceiling" % (name, ceiling),
                "%s - %sthe split is owed, and `owf audit` performs it: relocate the "
                "heavy material (worked examples, mapping tables, reference data) "
                "verbatim into a data skill%s, leaving a lean core that reads it on "
                "demand. Never trimmed, never condensed, never handed back as a question. "
                "ADVISORY: this row blocks nothing"
                % (why, floor_note, ", down to %d lines" % floor if to_floor else ""))

    # THE VERIFICATION ROWS (source 1319-1389; `owf/references/verification.md:50-116`).
    verification = section(body, "## Verification")
    if verification is not None:
        res.add(bool(verification.strip()), "%s: Verification section is not empty" % name)
        res.add(bool(re.search(r"`[^`\n]+`", verification)),
                "%s: Verification names at least one literal invocation" % name,
                "no backticked command anywhere in the section - a prose description of "
                "a category is not a check (owf/references/verification.md:24-33)")
        if CODE_ROLE_RX.search(body) and "Regression:" not in verification:
            res.advise(
                "%s: Verification names no Regression: line" % name,
                "a code role with only a `Check:` line has ONE proof available, so the "
                "full suite is what it reruns after every edit. Add a `Regression:` line "
                "naming the full suite, run ONCE at the end of the work order "
                "(owf/references/verification.md:50-59). ADVISORY: this row blocks "
                "nothing")
        if "Negative:" not in verification:
            res.advise(
                "%s: Verification declares no negative case" % name,
                "no `Negative:` line - this check has never been observed failing, so it "
                "is indistinguishable from one that cannot fail. Declare a `Negative:` "
                "line naming a command expected to exit non-zero "
                "(owf/references/verification.md:283-316).")

    # THE MECHANICAL HALF OF THE AUTHORING CHECKLIST (owf/references/handbook.md:222):
    # "no restated cap, and no model or effort field anywhere". A model key is already
    # reported by the dead-key row above; this names the rule it breaks.
    if any(key.lower() in ("model", "effort") for key in fields):
        res.add(False, "%s: names no model or effort field" % name,
                "this port inherits one model from the session (plan Q3); a handbook "
                "that pins one is a second source of truth "
                "(owf/references/handbook.md:222)")


# A code role is one wired to the code catalog, read from the handbook's own text.
CODE_ROLE_RX = re.compile(r"\bcode-evaluator\b|\bwf-catalog\b[^\n]*-{2}kind[ =]code\b")


def check_defects(root, res):
    """Every DEF record names its class fix, and every record reaches the index.

    The field stops instance-only fixing, and the index is what makes a record findable
    (`wf-conform` 1691-1776). Where the records are is `owf/audit/ledger.py`'s answer:
    its `record_ids` walks the filesystem and `legacy_records` names a record filed in a
    subfolder, so a host that followed either layout is read. ADVISORY at this command,
    because history cannot be re-asked; `--def` is the blocking gate at write time.
    """
    ledger = ledger_module
    flat = [(rid, ledger.record_path(root, rid)) for rid in ledger.record_ids(root)
            if rid.startswith("DEF-")]
    legacy = [(rid, path) for rid, path in ledger.legacy_records(root)
              if rid.startswith("DEF-")]
    res.count("DEF records: %d checked \u00b7 %d flat \u00b7 %d in a legacy subfolder"
              % (len(flat) + len(legacy), len(flat), len(legacy)))
    for rid, path in legacy:
        res.advise("%s: legacy layout - the schema files records flat"
                   % os.path.relpath(path, root),
                   "checked here, but `owf ledger index` and `consult` cannot see it until "
                   "it sits at %s. ADVISORY: this row blocks nothing"
                   % os.path.relpath(ledger.record_path(root, rid), root))
    names = [(rid, path) for rid, path in sorted(flat + legacy)]
    if not names:
        return

    index_path = os.path.join(ledger.store_dir(root), ledger.INDEX)
    index = (read(index_path, res) or "") if os.path.exists(index_path) else None
    no_fix, bad_fix, unindexed = [], [], []
    for stem, path in names:
        body = read(path, res)
        if body is None:
            continue
        for ok, name, _detail in def_record_findings(stem, body, index):
            if ok:
                continue
            if name.endswith("names a Class fix"):
                no_fix.append(stem)
            elif name.endswith("reasoned INSTANCE-ONLY"):
                bad_fix.append(stem)
            else:
                unindexed.append(stem)
    total = len(names)
    if no_fix or bad_fix:
        res.advise(
            "%d of %d DEF records carry no Class fix - historical; the field is enforced "
            "where a DEF is authored" % (len(no_fix), total)
            + (" \u00b7 %d carry one naming no file" % len(bad_fix) if bad_fix else ""),
            "%s - `owf conform --def <path>` fails a new record on this field. ADVISORY: "
            "this row blocks nothing"
            % str((no_fix + bad_fix)[:5]))
    if index is None:
        res.advise("no personnel index - %d DEF record(s) on disk and none indexed" % total,
                   "rebuild it from the filesystem with `owf ledger index --execute`. "
                   "ADVISORY: this row blocks nothing")
    elif unindexed:
        res.advise("%d of %d DEF records are not in the personnel index"
                   % (len(unindexed), total),
                   "%s - rebuild it from the filesystem with `owf ledger index "
                   "--execute`. ADVISORY: this row blocks nothing"
                   % str(unindexed[:5]))


_CLASS_FIX_LINE_RX = re.compile(r"^\*\*Class fix:\*\*[ \t]*(.*)$", re.M)


def class_fix_value(body):
    """The `Class fix` field's value, or None when the record carries none."""
    match = _CLASS_FIX_LINE_RX.search(body)
    if match:
        return match.group(1).strip()
    span = section(body, "## Class fix")
    if span is not None:
        for line in span.splitlines():
            if line.strip():
                return line.strip()
        return ""
    return None


def def_record_findings(stem, body, index):
    """[(ok, name, detail)] for one DEF record: the grammar `--def` reads, blocking."""
    out = []
    value = class_fix_value(body)
    out.append((bool(value), "%s: names a Class fix" % stem,
                "a defect in a generated org is evidence about the generator; without "
                "this field the shape recurs in the next project"))
    if value:
        if value.upper().startswith("INSTANCE-ONLY"):
            ok = len(value) > len("INSTANCE-ONLY") + 4
            detail = "`INSTANCE-ONLY` with no reason is not a disposition"
        else:
            ok = bool(re.search(r"[\w./-]+\.(md|py|sh)\b|`[^`]+`", value))
            detail = ("names an intention rather than a file - a class fix is a change to "
                      "a named workforce file, or it is INSTANCE-ONLY with a reason")
        out.append((ok, "%s: Class fix is a file or a reasoned INSTANCE-ONLY" % stem,
                    detail))
    out.append((index is not None and stem in ledger_module.indexed_ids(index),
                "%s: appears in the personnel index" % stem,
                "a record nothing points at is one the next reader never finds"))
    return out


def check_catalogs(root, res):
    """Every evaluator carries a catalog anchor before a succession can remove the source.

    An evaluator is a NAME this distribution ships, never a substring (source 2387-2417).
    """
    base = os.path.join(root, SKILLS)
    if not os.path.isdir(base):
        return
    evaluators = sorted(entry for entry in os.listdir(base)
                        if os.path.isdir(os.path.join(base, entry))
                        and entry in CATALOG_KIND)
    for entry in evaluators:
        anchor = os.path.join(base, entry, "CATALOG-ANCHOR.md")
        res.add(os.path.isfile(anchor),
                "catalogs: %s carries a reconciliation anchor" % entry,
                "no CATALOG-ANCHOR.md - reads as v0, never reconciled. A succession "
                "removes the predecessor and with it the only thing this could be "
                "compared against (owf/references/evaluators.md:458-472)")


# Catalog skill directory name -> the kind the resolver serves. Only kinds this
# distribution ships, never a name that would outrun `evaluators.md`.
CATALOG_KIND = {
    "text-eval": "text",
    "code-evaluator": "code",
    "security-evaluator": "security",
    "ui-design": "ui",
    "design-eval": "ui",
}


def check_skill_frontmatter(root, res):
    """Every project skill's `SKILL.md` frontmatter, judged as YAML.

    No row checked a skill's frontmatter upstream, so a `description:` a strict loader
    refuses was invisible (source 2653-2681). A SKILL.md with no `---` block is not
    judged: there is nothing to parse, and this row is about parsing.
    """
    base = os.path.join(root, SKILLS)
    try:
        names = sorted(os.listdir(base))
    except OSError:
        names = []
    seen = bad = 0
    for name in names:
        path = os.path.join(base, name, "SKILL.md")
        if not os.path.isfile(path):
            continue
        body = read(path, res)
        if body is None:
            continue
        present, found = frontmatter_errors(body)
        if not present:
            continue
        seen += 1
        bad += bool(found)
        res.add(not found, "%s/%s/SKILL.md: frontmatter parses" % (SKILLS.replace(os.sep, "/"), name),
                "; ".join(found) + " - a harness with a strict YAML loader cannot load "
                "this skill")
    res.count("SKILL.md frontmatter: %d project skill(s) \u00b7 %d not valid YAML "
              "(judged by the stdlib judge)" % (seen, bad))


def check_install(res):
    """The install this script runs from: the frontmatter of every `SKILL.md` it ships.

    ADAPTATION 13: the source also compared the install's `SKILL.md` `version:` mirror
    against `references/version.md` (2684-2723). This port has no `SKILL.md` mirror:
    `VERSION` is the anchor (`owf/audit/chart.py:57-79`). The frontmatter half is carried.

    WHICH DIRECTORY. The source tree authors skills under `owf/skills/`, and a `skill`
    manifest row installs each into `<config-root>/skills/<name>/`. The source-tree
    directory is read where it exists; an installed host has no `owf/skills/` beside this
    module, so the fallback is the config root's own skill scope, and the count line names
    which was read - a row that examined nothing must never read as one that passed.
    """
    base = INSTALL_SKILLS
    if not os.path.isdir(base):
        base = os.path.join(census_module.config_root(), "skills")
    files = sorted(glob.glob(os.path.join(base, "*", "SKILL.md")))
    if not files:
        return
    found = []
    for path in files:
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                _present, errors = frontmatter_errors(handle.read())
        except (OSError, UnicodeDecodeError) as exc:
            errors = ["unreadable (%s)" % type(exc).__name__]
        found += ["%s: %s" % (os.path.relpath(path, base), error)
                  for error in errors]
    res.add(not found, "this install: every SKILL.md it ships has valid frontmatter",
            "; ".join(found) + " - a harness with a strict YAML loader cannot load it")
    res.count("this install: %d SKILL.md file(s) under %s \u00b7 %d with frontmatter that "
              "is not valid YAML"
              % (len(files), base, len(set(item.split(":", 1)[0] for item in found))))


# CANONICAL SIDECAR GRAMMAR - identical to the source's and to any other reader of the
# artifact. Two readers of one artifact must share one grammar and one normalization.
BLOCK_RX = re.compile(
    r"^<!--\s*origin:\s*user\b[^>]*immutable:\s*true[^>]*-->$(.*?)^<!--\s*/origin\s*-->$",
    re.S | re.M)
ROW_RX = re.compile(r"^\s*([0-9a-f]{64})\s+(\S+?)(?::directive:(\d+))?\s*$", re.I)


def normalize(text):
    """Trailing whitespace and final newline. Same rule both readers apply."""
    return "\n".join(line.rstrip() for line in text.strip().splitlines())


def check_sidecar(root, res):
    """Verify immutable-block digests against the sidecar, in the CANONICAL format.

    One row per BLOCK, sha over the NORMALIZED block content:

        <sha256>  <path-relative-to-project-root>

    KEYED BY CONTENT, NOT POSITION (source 2744-2912): a block that moves still matches,
    and an inserted block is only unstamped. Stamped text that is gone fails. The
    coverage denominator comes from the TREE through `census.sacred_scope`, never from
    the sidecar's own row set, because counting against the sidecar reports N of N while
    short.

    GAP: no writer ships for this sidecar in this release (`wf-stamp`, 2,997 lines, is
    unported), so on a fresh port tree the absent row is the only one that runs.
    """
    sidecar = os.path.join(root, WORKFORCE, ".directives.sha")
    if not os.path.exists(sidecar):
        res.add(True, "sidecar: absent (no directives extracted yet)",
                "absent is a first-class state, not an error")
        return
    body = read(sidecar, res)
    if body is None:
        return

    data = [line for line in body.splitlines()
            if line.strip() and not line.startswith("#")]
    rows, malformed, legacy = {}, [], 0
    for line in data:
        match = ROW_RX.match(line)
        if match:
            rows.setdefault(match.group(2), set()).add(match.group(1).lower())
            legacy += match.group(3) is not None
        else:
            malformed.append(line.strip()[:70])

    if data and not rows:
        res.add(False, "sidecar: parses",
                "%d data line(s), none parseable - this is the state that reports clean "
                "about blocks it never examined" % len(data))
        return
    for bad in malformed:
        res.add(False, "sidecar: malformed row %r" % bad,
                "canonical grammar: <sha256>  <path>")

    for rel, blocks in sorted(rows.items()):
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            res.add(False, "sidecar: %s present" % rel,
                    "a stamped row names a file that is gone")
            continue
        file_body = read(path, res)
        if file_body is None:
            continue
        found = [hashlib.sha256(normalize(match.group(1)).encode("utf-8")).hexdigest()
                 for match in BLOCK_RX.finditer(file_body)]
        gone = sorted(blocks - set(found))
        new = [(index, digest) for index, digest in enumerate(found, 1)
               if digest not in blocks]
        for index, digest in enumerate(found, 1):
            if digest in blocks:
                res.add(True, "sidecar: %s:directive:%d digest matches" % (rel, index))
            elif gone:
                res.add(False, "sidecar: %s:directive:%d digest matches" % (rel, index),
                        "a sacred block changed after it was stamped (stamped sha256:"
                        "%s... is gone) - flag, never repair" % gone[0][:12])
        for digest in gone[len(new):]:
            res.add(False, "sidecar: %s stamped sha256:%s... present"
                    % (rel, digest[:12]),
                    "the sidecar stamps a block the file no longer has")
    if legacy:
        res.advise("sidecar: %d row(s) keyed by position" % legacy,
                   "read by content here; rewrite them by content with every digest "
                   "carried. ADVISORY: this row blocks nothing")

    unstamped = []
    files, skipped = census_module.sacred_scope(root)
    for path in files:
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                found = [hashlib.sha256(normalize(match.group(1)).encode("utf-8")).hexdigest()
                         for match in BLOCK_RX.finditer(handle.read())]
        except (OSError, UnicodeDecodeError):
            continue
        mine = rows.get(rel, set())
        # A file that lost stamped text had its unstamped blocks failed above as drift.
        if mine - set(found):
            continue
        for index, digest in enumerate(found, 1):
            if digest not in mine:
                unstamped.append("%s:directive:%d" % (rel, index))
    res.scratch_skipped = skipped
    scope = (" \u00b7 %d file(s) in run scratch not scanned" % skipped if skipped else "")
    res.add(not unstamped,
            "sidecar: every sacred block on disk is stamped (%d unstamped%s)"
            % (len(unstamped), scope),
            "%s - a block the sidecar does not name is guarded by nothing, and coverage "
            "counted against the sidecar's own row set reports N of N while short. "
            "Regenerate the sidecar with the checksums command" % unstamped[:5])


INV_CANARY_LINE_RX = re.compile(r"^.*INV-CANARY.*$", re.M)
RECORDED_PASS_RX = re.compile(r"\bPASS\b")
HARNESS_RX = re.compile(
    r"opencode --version`?\s*(?:\u2192|->)\s*\**([0-9]+(?:\.[0-9A-Za-z]+)+)")
MEASURED_ON_RX = re.compile(r"^MEASURED-ON:.*$", re.M)
RECORD_CMD = ("owf apply --root <tree> --record-canary --tier-limit <N> "
              "--c1 'PASS: ...' --c2 'PASS: ...' --by '<run>' --execute")


def check_canary_record(root, res):
    """A recorded canary PASS must have the durable record it licenses.

    Three states are clean and each says so rather than returning silently - a check that
    skips is indistinguishable from a check that passed (source 2943-3009, adapted 11).
    """
    config_path = os.path.join(root, WORKFORCE, "org-config.md")
    if not os.path.exists(config_path):
        res.add(True, "canary record: no org-config.md - nothing has been recorded yet",
                "absent is a first-class state, not an error")
        return
    config = read(config_path, res)
    if config is None:
        return

    rows = INV_CANARY_LINE_RX.findall(config)
    if not rows:
        res.add(True, "canary record: org-config.md records no INV-CANARY row",
                "an unrun canary owes no record")
        return
    if not any(RECORDED_PASS_RX.search(row) for row in rows):
        res.add(True, "canary record: INV-CANARY records no PASS - nothing to reconcile",
                "UNAVAILABLE and FAIL record no measurement, so neither owes a file")
        return

    local_path = os.path.join(root, apply_module.LOCAL_REL)
    if not os.path.exists(local_path):
        res.add(False, "canary record: INV-CANARY records PASS and platform-local.md "
                       "exists",
                "`%s` is ABSENT while org-config.md records %r. The measurement was "
                "taken and never written down, so the audit can never return `PASS (on "
                "record)` and every future run re-measures a host that was already "
                "measured. Write it: %s"
                % (apply_module.LOCAL_REL, rows[0].strip()[:90], RECORD_CMD))
        return
    local = read(local_path, res)
    if local is None:
        return

    stamp = MEASURED_ON_RX.search(local)
    if not stamp:
        res.add(False, "canary record: platform-local.md carries a MEASURED-ON stamp",
                "the record exists and names no harness version, so nothing can decide "
                "whether it matches the running harness")
        return

    harness = HARNESS_RX.search(config)
    if not harness:
        res.add(True, "canary record: platform-local.md exists (org-config.md records no "
                      "harness version to reconcile against)",
                "the existence half is checked; the version half has no second reading to "
                "compare with, and that boundary is stated rather than assumed")
        return

    got = apply_module.recorded_on(local)
    res.add(bool(got) and got == harness.group(1),
            "canary record: platform-local.md MEASURED-ON matches the recorded harness "
            "(%s)" % harness.group(1),
            "org-config.md records harness `%s`; platform-local.md says `%s`. A record "
            "stamped with a different harness than the run that took it cannot answer "
            "whether it matches the running one. Re-record it: %s"
            % (harness.group(1), stamp.group(0).strip(), RECORD_CMD))


DESIGN_RECORD_RX = re.compile(r"\.opencode/design/direction\.md")
DIRECT_STEP_RX = re.compile(
    r"ui-design\s+direct\s+(?:<[^>`\n]+>|--component\b|[^\s`<>]+`)")


def check_design_direction(name, body, res, tally):
    """A UI-producing handbook carries both halves of the direction contract for its tier.

    `owf/references/evaluators.md` wires the design record into `## Sources` and the
    `/ui-design direct <surface>` step into `## Procedure` for an IC, or into a Lead's
    orders because a delegating tier has no Procedure. The population is a handbook that
    already carries ONE half, never one that cites the catalog (source 3342-3388,
    adapted path 1). ADVISORY; `owf audit` is the fix.
    """
    if not (DESIGN_RECORD_RX.search(body) or DIRECT_STEP_RX.search(body)):
        return
    tally["under"] += 1
    match = TIER_RX.search(body)
    lead = bool(match) and int(match.group(1)) in (1, 2)
    sources = section(body, "## Sources") or ""
    if lead:
        segment = sources + "\n" + (section(body, "## Guardrails") or "")
    else:
        segment = section(body, "## Procedure") or ""
    missing = []
    if not DESIGN_RECORD_RX.search(sources):
        missing.append("`## Sources` names no design record "
                       "(`.opencode/design/direction.md`)")
    if not DIRECT_STEP_RX.search(segment):
        missing.append(
            "no `## Sources` or `## Guardrails` line makes an order for a first UI build "
            "on a surface not READY until it carries `/ui-design direct <surface>` - a "
            "delegating tier has no `## Procedure`, so the step lands on the orders it "
            "writes" if lead else
            "`## Procedure` carries no `/ui-design direct <surface>` step before the "
            "first UI build on a surface")
    if not missing:
        return
    tally["flagged"] += 1
    res.advise("%s: design direction contract is half-wired (%s form)"
               % (name, "Lead" if lead else "IC"),
               "; ".join(missing) + ". The handbook carries the other half, so its role "
               "produces UI by its own account. See `owf/references/evaluators.md`; the "
               "fix is `owf audit`. ADVISORY: this row blocks nothing")


# ── the probe substitution table (owf/references/handbook.md:159-167) ─────────────
PROBE_SPAN_RX = re.compile(r"(?<!\w)(\d+)\b(?:\s*(?:[-\u2013]|\bto\b)\s*(\d+)\b)?")
PROBE_STEP_RX = re.compile(
    r"\bsteps?\s+(\d+(?:\s*(?:[-\u2013,&]|\bto\b|\band\b)\s*\d+\b)*)", re.I)
PROBE_EXEMPT_RX = re.compile(r"^(Procedure|Verification|Probe)\b")


def _unfenced_lines(text):
    """Lines outside fenced code blocks.

    A FENCE IS QUOTED MATERIAL, never something the handbook says in its own voice: a
    heading in an example is not a section, and a worked example showing a forbidden
    command is documentation of the ban. Every reader here shares this one rule.
    """
    fenced = False
    for line in (text or "").splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            yield line


def _unfenced_headings(body):
    """Every `## ` heading outside a fence."""
    out = []
    for line in _unfenced_lines(body):
        match = re.match(r"^## (.+?)[ \t]*$", line)
        if match:
            out.append(match.group(1))
    return out


def _same_heading(a, b):
    """`## Verification` cites the section headed `## Verification (mechanical)`."""
    return a == b or a.startswith(b + " ") or b.startswith(a + " ")


def _substitution_coverage(probe):
    """{cited heading -> the set of step/row numbers that citation covers}."""
    covered = {}
    for line in probe.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        left = stripped.strip("|").split("|")[0].strip()
        if not left or set(left) <= set("-: "):
            continue
        cites = list(PROBE_CITE_RX.finditer(left))
        head = left[:cites[0].start()] if cites else left
        for step in PROBE_STEP_RX.finditer(head):
            _add_spans(covered.setdefault("Procedure", set()), step.group(1))
        for index, match in enumerate(cites):
            end = cites[index + 1].start() if index + 1 < len(cites) else len(left)
            _add_spans(covered.setdefault(match.group(1).strip(), set()),
                       left[match.end():end])
    return covered


def _add_spans(nums, text):
    for span in PROBE_SPAN_RX.finditer(text):
        first = int(span.group(1))
        last = int(span.group(2) or span.group(1))
        # A span is a step range, and no handbook has 50 of them. An unbounded range off a
        # typo (`1-9999`) would cover every step by accident - the one failure a coverage
        # check must never have.
        nums.update(range(first, last + 1) if 0 <= last - first <= 50 else (first, last))


def _covered_nums(covered, label):
    nums = set()
    for cite, values in covered.items():
        if _same_heading(cite, label):
            nums |= values
    return nums


def check_probe_substitution(name, body, res):
    """Every section, Procedure step and Verification row has a row in the probe's
    substitution table.

    The table's existence is the gate; whether the probe SUBSTITUTES its context is
    judgment. ADVISORY, because the coverage parse reads free-form table prose (source
    3561-3618).
    """
    probe = section(body, "## Probe")
    if probe is None:
        return
    covered = _substitution_coverage(probe)
    # Two citations, not one: a probe whose task line happens to name one section in a
    # table-shaped row has not declared a mapping.
    if len(covered) < 2:
        return

    missing = []
    for head in _unfenced_headings(body):
        if PROBE_EXEMPT_RX.match(head):
            continue
        if not any(_same_heading(head, cite) for cite in covered):
            missing.append("`## %s`" % head)
    for label, unit in (("Procedure", "step"), ("Verification", "row")):
        segment = section(body, "## %s" % label)
        if segment is None:                   # a Lead carries no `## Procedure` at all
            continue
        nums = _covered_nums(covered, label)
        missing += ["`## %s` %s %s" % (label, unit, match.group(1))
                    for match in re.finditer(r"^(\d+)\.", segment, re.M)
                    if int(match.group(1)) not in nums]
    if not missing:
        return
    res.advise("%s: probe substitution table leaves %d item(s) uncovered"
               % (name, len(missing)),
               "uncovered by the substitution table: " + ", ".join(missing[:8])
               + (" ..." if len(missing) > 8 else "")
               + ". An item with no row is a promise the handbook breaks - and the "
                 "reader who finds it returns a QUESTION instead of the work. Give each "
                 "one a row naming it on the left (owf/references/handbook.md:159-167); "
                 "the fix for a shipped handbook is `owf audit`. ADVISORY: this row "
                 "blocks nothing")


def _bullets(text):
    """Each markdown list item in `text`, joined across the lines it wraps onto.

    A WRAPPED BULLET IS ONE BULLET. A blank line closes an item and nothing else does;
    only a marker at column 0 opens the next item (source 3621-3650).
    """
    out, current = [], None
    for line in (text or "").splitlines():
        if re.match(r"^[-*]\s", line):
            if current:
                out.append(current)
            current = line[2:].strip()
        elif current is not None:
            if line.strip():
                current += " " + line.strip()
            else:
                out.append(current)
                current = None
    if current:
        out.append(current)
    return out


EXIT_PREAMBLE_RX = re.compile(r"never restates what they mean", re.I)
EXIT_DEFER_RX = re.compile(
    r"exactly as |that section |that step |those steps |the section that owns", re.I)


def check_exit_criteria_defers(name, body, res):
    """A `## Exit criteria` that promises it never restates a value must not write one.

    Scoped to the preamble, so it is opt-in by construction (source 3661-3711). The port
    template ships no such preamble, so this reads a handbook that opted in.
    """
    criteria = section(body, "## Exit criteria")
    if criteria is None or not EXIT_PREAMBLE_RX.search(criteria):
        return
    bullets = _bullets(criteria)
    # The trailing space is the phrase boundary - `that section ` must not match a bullet
    # that merely contains the word `section`.
    bad = [bullet for bullet in bullets if not EXIT_DEFER_RX.search(bullet + " ")]
    if not bad:
        return
    res.advise("%s: exit criteria restates a value another section owns (%d bullet(s))"
               % (name, len(bad)),
               "this section's own preamble says it never restates what a condition "
               "means, and these bullets state one instead of citing its owner: %r"
               % bad[0][:70]
               + (" and %d more" % (len(bad) - 1) if len(bad) > 1 else "")
               + ". Name the condition and defer - `exactly as that section states` - so "
                 "the value has one author. ADVISORY: this row blocks nothing")


SCOPE_IN_RX = re.compile(r"^\*{0,2}IN\*{0,2}\s*:", re.I)
SCOPE_OUT_RX = re.compile(r"^\*{0,2}OUT\*{0,2}\s*:", re.I)
ATTRIBUTION_RX = re.compile(
    r"`([A-Za-z0-9][\w-]*)`\s+owns\b|\bowned by\s+`([A-Za-z0-9][\w-]*)`")
EXCLUSIVE_RX = re.compile(
    r"\byou own (?:these|this|it)\b|\bexclusiv|\bsolely\b|\bsole owner\b|\bonly you\b"
    r"|\bnobody else\b|\bno one else\b", re.I)
BACKTICKED_RX = re.compile(r"`([^`\n]+)`")
QUALIFIED_CLAIM_RX = re.compile(
    r"\bonly\b|\banywhere under\b|\bappearing\b|\bwherever\b|\bstrings\b|\btokens\b"
    r"|\bpart of\b|\bportion\b|\baspect\b|\binside any\b", re.I)
INSTRUMENT_RX = re.compile(r"\b(?:by|via|using|through)\s+`[^`\n]+`")


def _path_tokens(text):
    """Backticked tokens that name a file or a tree, normalized for comparison.

    PATH-SHAPED ONLY: a token qualifies only if it carries a `/`, a `*`, or a file
    extension, and never if it contains a space. Trailing punctuation only - stripping a
    leading `.` ate the dot of every `.opencode/...` path (source 3747-3771).
    """
    out = set()
    for token in BACKTICKED_RX.findall(text or ""):
        token = token.strip().rstrip(",;.").strip()
        if not token or " " in token:
            continue
        if "/" not in token and "*" not in token and not re.search(r"\.[A-Za-z0-9]{1,5}$",
                                                                   token):
            continue
        out.add(token.rstrip("/") or token)
    return out


# A `## Scope` bullet is a LITERAL path list by contract (`owf/references/handbook.md:57`),
# and this port's `owf hire` writes it BARE - `- IN: **/*.py, **/*.sh` - while the template
# prose backticks its placeholders. A backtick-only reader therefore found no Scope path
# in a generated handbook, and the write-list row reported `0 handbook(s) name one` on a
# handbook carrying the contract's own carve-out. This reader is scoped to the IN/OUT
# bullet, where bare paths are declared; `_path_tokens` remains the guard on prose.
SCOPE_MARK_RX = re.compile(r"^\*{0,2}(?:IN|OUT)\*{0,2}\s*:\s*", re.I)


def _scope_tokens(bullet):
    """Backticked AND bare path tokens in one `## Scope` IN/OUT bullet."""
    out = _path_tokens(bullet)
    text = SCOPE_MARK_RX.sub("", bullet, count=1)
    for token in re.split(r"[,\s]+", text):
        token = token.strip("`;,").rstrip(".")
        if not token or " " in token:
            continue
        if ("/" in token or "*" in token
                or re.search(r"\.[A-Za-z0-9]{1,5}$", token)):
            out.add(token.rstrip("/") or token)
    return out


def ownership_claims(body):
    """(claimed, attributed, exclusive) - what this handbook says about who owns what."""
    claimed, attributed, exclusive = {}, {}, set()
    for bullet in _bullets(section(body, "## Scope")):
        tokens = _scope_tokens(bullet)
        if SCOPE_IN_RX.match(bullet):
            if QUALIFIED_CLAIM_RX.search(bullet):
                continue
            tokens -= _path_tokens(" ".join(INSTRUMENT_RX.findall(bullet)))
            for token in tokens:
                claimed.setdefault(token, bullet)
            if EXCLUSIVE_RX.search(bullet):
                exclusive |= tokens
        elif SCOPE_OUT_RX.match(bullet):
            match = ATTRIBUTION_RX.search(bullet)
            if match:
                for token in tokens:
                    attributed.setdefault(token, (match.group(1) or match.group(2),
                                                  bullet))
    # A guardrail is the other place an owner is named.
    for bullet in _bullets(section(body, "## Guardrails")):
        match = ATTRIBUTION_RX.search(bullet)
        if match:
            for token in _path_tokens(bullet):
                attributed.setdefault(token, (match.group(1) or match.group(2), bullet))
    return claimed, attributed, exclusive


def _quote(text, limit=110):
    """One line of evidence, short enough to read in a report."""
    flat = " ".join((text or "").split())
    return flat if len(flat) <= limit else flat[:limit - 1] + "\u2026"


def check_ownership_conflicts(claims, res):
    """One concern, two handbooks, two different owners - the org's routing, contradicted.

    TWO FIRING FORMS: an EXCLUSIVE claim both handbooks make FAILS, and a DISPUTED
    attribution is ADVISORY because an org may overlap a tree with an aspect of it on
    purpose (source 3812-3902).
    """
    names = sorted(claims)
    contested = 0
    disputed = {}
    for a in names:
        claimed_a, _attributed_a, exclusive_a = claims[a]
        for b in names:
            if b == a:
                continue
            claimed_b, attributed_b, exclusive_b = claims[b]
            for token in sorted(claimed_a):
                owner, line_b = attributed_b.get(token, (None, None))
                # A claim that names the other party agrees with it.
                if (owner and owner != a and owner in claims
                        and owner not in claimed_a[token]):
                    disputed.setdefault((a, token, owner), (line_b, []))[1].append(b)
                if (a < b and token in claimed_b
                        and (token in exclusive_a or token in exclusive_b)):
                    contested += 1
                    res.add(False,
                            "%s and %s: both claim `%s`, one of them alone"
                            % (a, b, token),
                            "`%s` - \"%s\" - and `%s` - \"%s\". One of these bullets "
                            "claims `%s` to the exclusion of everyone else, and the other "
                            "claims it too. Shared READING of a path is fine; a stated "
                            "exclusive is a promise the other handbook breaks."
                            % (a, _quote(claimed_a[token]), b, _quote(claimed_b[token]),
                               token))
    for (a, token, owner), (line_b, bystanders) in sorted(disputed.items()):
        contested += 1
        said_by = ", ".join(sorted(bystanders)[:3])
        if len(bystanders) > 3:
            said_by += " (+%d more)" % (len(bystanders) - 3)
        res.advise("%s: `%s` is claimed here and given to %s by %s"
                   % (a, token, owner, said_by),
                   "`%s` claims it - \"%s\" - while `%s` sends it elsewhere: \"%s\". One "
                   "concern has two owners of record, so work on `%s` routes to whichever "
                   "handbook the dispatcher happened to read. Each file is internally "
                   "consistent and only the pair is wrong; fix whichever line is stale. "
                   "ADVISORY: this row blocks nothing - an org may also overlap a tree "
                   "with an ASPECT of it on purpose, and this check cannot always tell "
                   "the two apart"
                   % (a, _quote(claims[a][0][token]), said_by, _quote(line_b), token))
    if names:
        res.add(True, "ownership: %d handbook(s) \u00b7 %d contested concern(s) across "
                      "them" % (len(names), contested))


WRITE_VERB_RX = re.compile(
    r"\b(writ|edit|creat|modif|overwrit|append|delet|remov|commit|push|run|ran|invok"
    r"|stag|sync|bump|touch|regenerat|publish|install)\w*\b", re.I)
PROHIBITION_STRICT_RX = re.compile(
    r"(?<![\w-])(?:NEVER|MUST NOT|STOP|do NOT)(?![\w-])")
CARVE_OUT_RX = re.compile(
    r"\boutside\b|\bexcept\b|\bunless\b|\bother than\b|\bbeyond\b|\bapart from\b"
    r"|\bwithout\b|\brather than\b|\binstead of\b|\bonly\b", re.I)
NEGATION_RX = re.compile(
    r"\bnever\b|\bnot\b|\bno\b|\bnothing\b|\bdon't\b|\bcannot\b|\bcan't\b"
    r"|\brather than\b|\binstead of\b|\bwithout\b", re.I)
LOCATION_RX = re.compile(r"\b(?:under|inside|within|beneath|below|across)\b", re.I)
SENTENCE_SPLIT_RX = re.compile(r"(?<=[.;:!?])[*_`)]*\s+")


def split_sentences(text):
    """`text` cut into sentences, except inside a code span or a glob."""
    out, start = [], 0
    for match in SENTENCE_SPLIT_RX.finditer(text):
        if text.count("`", 0, match.start()) % 2:
            continue
        if (text[match.start() - 1] == "." and match.group(0).startswith("*")
                and not match.group(0).startswith("**")):
            continue
        out.append(text[start:match.start()])
        start = match.end()
    out.append(text[start:])
    return out


def _unfenced_sentences(text):
    """Sentences outside fenced code, each as one line of readable evidence."""
    out = []
    for line in _unfenced_lines(text):
        if not line.strip():
            continue
        out += [sentence.strip() for sentence in split_sentences(line.strip())
                if sentence.strip()]
    return out


def _banned_objects(sentence):
    """Path tokens this sentence forbids acting on, or an empty set.

    The ban's object, never everything the ban mentions: the prohibition keyword, then
    the act, then the thing acted on, stopping at the first locational preposition.
    """
    match = PROHIBITION_STRICT_RX.search(sentence)
    if not match or CARVE_OUT_RX.search(sentence):
        return set()
    tail = sentence[match.end():]
    verb = WRITE_VERB_RX.search(tail)
    if not verb:
        return set()
    span = tail[verb.end():]
    cut = LOCATION_RX.search(span)
    return _path_tokens(span[:cut.start()] if cut else span)


def _ordered_objects(sentence):
    """Path tokens this sentence orders an act ON, or an empty set."""
    if NEGATION_RX.search(sentence):
        return set()
    verb = WRITE_VERB_RX.search(sentence)
    if not verb:
        return set()
    return _path_tokens(sentence[verb.end():])


def _forbids(banned, target):
    """True when a banned token covers a target token - exact, or a `/**` prefix."""
    if banned == target:
        return True
    for suffix in ("/**", "/*", "**", "*"):
        if banned.endswith(suffix):
            prefix = banned[:-len(suffix)].rstrip("/")
            if prefix and (target == prefix or target.startswith(prefix + "/")):
                return True
    return False


def check_self_contradiction(name, body, res, tally):
    """A handbook that orders a write its own guardrail forbids.

    FIRES ON ONE SHAPE ONLY: a path token is the object of a shouted prohibition and the
    object of an act ordered in `## Procedure` or `## Reporting`. Five guards keep it off
    the ambiguous cases (source 4022-4079).
    """
    tally["checked"] += 1
    banned = {}
    for sentence in _unfenced_sentences(body):
        for token in _banned_objects(sentence):
            banned.setdefault(token, sentence)
    if not banned:
        return
    found = []
    for label in ("## Procedure", "## Reporting"):
        for sentence in _unfenced_sentences(section(body, label)):
            for token in sorted(_ordered_objects(sentence)):
                for banned_token, ban_sentence in sorted(banned.items()):
                    if _forbids(banned_token, token):
                        found.append((label, token, banned_token, sentence, ban_sentence))
    if not found:
        return
    tally["flagged"] += 1
    label, token, ban, step, ban_sentence = found[0]
    res.add(False, "%s: %s orders a write this handbook forbids (`%s`)"
            % (name, label, token),
            "%s says \"%s\" and the same file says \"%s\""
            % (label, _quote(step), _quote(ban_sentence))
            + (" - `%s` covers `%s`" % (ban, token) if ban != token else "")
            + (", plus %d more pair(s)" % (len(found) - 1) if len(found) > 1 else "")
            + ". One document gives an order and forbids it, so the employee holding it "
              "either stops and returns a QUESTION or picks a side and is wrong. Only the "
              "author can say which line is right; amend that one.")


EDIT_VERB_RX = re.compile(
    r"\b(writ|edit|creat|modif|overwrit|append|delet|remov|touch|renam|rewrit|updat)\w*\b"
    r"(?!-)", re.I)
ALLOW_CUT_RX = re.compile(
    r"\boutside(?: of)?\b|\bother than\b|\bapart from\b|\bbeyond\b|\bexcept(?: for| in)?\b",
    re.I)
GLOB_CHARS_RX = re.compile(r"[*?\[]")
LIST_BY_REFERENCE_RX = re.compile(r"\b(?:above|below|listed|those|these)\b", re.I)
REPORTING_DIR = os.path.join(WORKFORCE, "work")
PERSONNEL_REL = os.path.join(WORKFORCE, "personnel")


def _permitted_objects(sentence):
    """For "NEVER edit files outside A, B and C": {A, B, C} - where writing IS allowed.
    None when the sentence is not a write carve-out at all."""
    match = PROHIBITION_STRICT_RX.search(sentence)
    if not match:
        return None
    tail = sentence[match.end():]
    verb = EDIT_VERB_RX.search(tail)
    if not verb:
        return None
    cut = ALLOW_CUT_RX.search(tail, verb.end())
    if not cut or len(tail[verb.end():cut.start()].split()) > 4:
        return None
    return _path_tokens(tail[cut.end():])


def write_allow_list(body):
    """(tokens, sentence) - the write list a `## Guardrails` carve-out names."""
    allow, said = set(), None
    for bullet in _bullets(section(body, "## Guardrails")):
        flat = re.sub(r"\([^()]*\)", " ", bullet)
        for sentence in split_sentences(flat):
            tokens = _permitted_objects(sentence)
            if tokens is None:
                continue
            if LIST_BY_REFERENCE_RX.search(sentence):
                return set(), None
            if re.search(r"\bscope\b", sentence, re.I):
                scoped = set()
                for item in _bullets(section(body, "## Scope")):
                    if re.match(r"^\*{0,2}IN\b", item):
                        scoped |= _scope_tokens(item)
                if not scoped:
                    return set(), None
                tokens |= scoped
            allow |= tokens | set((REPORTING_DIR,))
            said = said or bullet
    return allow, said


def _split_glob(token):
    """(directory, pattern) - pattern None for a token with no glob component."""
    parts = token.split("/")
    for index, part in enumerate(parts):
        if GLOB_CHARS_RX.search(part):
            return "/".join(parts[:index]), "/".join(parts[index:])
    return token, None


def _covers(allow, target):
    """True when a write-list token covers a target token."""
    allow, target = (re.sub(r"<[^<>/]+>", "*", value) for value in (allow, target))

    def one(item, wanted):
        if _forbids(item, wanted) or fnmatch.fnmatchcase(wanted, item):
            return True
        return (not GLOB_CHARS_RX.search(item)
                and wanted.startswith(item.rstrip("/") + "/"))

    if one(allow, target):
        return True
    if target.startswith((".", "/", "~", "$")):
        return False
    count = len(target.split("/"))
    return (count < len(allow.split("/"))
            and one("/".join(allow.split("/")[-count:]), target))


def _managed_ics(root, lead, body):
    """The ICs `lead` manages: every other handbook whose frontmatter names `lead` as its
    `reports-to`. `owf/audit/org_chart.py:264-292` honours that field for fan-out, so it
    is the one edge this port reads even though `owf hire` does not write it (G5)."""
    out = set()
    agents = os.path.join(root, AGENTS)
    if not os.path.isdir(agents):
        return out
    for entry in sorted(os.listdir(agents)):
        if not entry.endswith(".md") or entry[:-3] == lead:
            continue
        try:
            with open(os.path.join(agents, entry), "r", encoding="utf-8",
                      errors="replace") as handle:
                text = handle.read()
        except OSError:
            continue
        boss = re.search(r"^reports-to:\s*[\"']?([\w.-]+)", text, re.M)
        if boss and boss.group(1) == lead:
            out.add(entry[:-3])
    return out


def _narrow_lead_list(lead, allow):
    """The Lead's personnel and work carve-outs are its own (source 4289-4307, paths
    adapted)."""
    out = set(allow)
    if PERSONNEL_REL in out and set(("AMD-*", "EMP-*")) & out:
        out -= set((PERSONNEL_REL, "AMD-*", "EMP-*"))
        out |= set(("%s/AMD-*<ic>*" % PERSONNEL_REL,
                    "%s/EMP-<ic>.md" % PERSONNEL_REL,
                    "%s/EMP-*-<ic>.md" % PERSONNEL_REL))
    if any(item.endswith("-to-*.spawn") for item in out):
        out = set(item for item in out
                  if item != REPORTING_DIR and not item.startswith("<run-dir>"))
        work = REPORTING_DIR + "/*"
        out |= set(("%s/%s/*" % (work, lead), "%s/%s-to-*.spawn" % (work, lead),
                    "%s/probe-<ic>/*" % work, "%s/probe-<ic>_*/*" % work))
    return out


def _bind_ic_slots(root, lead, body, allow):
    """The amend-path carve-out is bound to the Lead's own ICs. `<ic>` becomes each
    managed IC's name; a Lead that manages none keeps no `<ic>` token at all."""
    slots = set(item for item in allow if "<ic>" in item)
    if not slots:
        return allow
    ics = _managed_ics(root, lead, body)
    return ((allow - slots)
            | set(item.replace("<ic>", ic) for item in slots for ic in ics))


REFERENCE_CUT_RX = re.compile(
    r"\b(?:in the (?:shape|format|form) of|shaped like|per|according to|from|using|"
    r"following|against|like|via|by|as|the same way|mirroring|matching|read|consult|see)\b"
    r"|\(", re.I)


def check_write_list(root, name, body, res, tally, index=None):
    """The `## Guardrails` write list, held against what orders this employee to write.

    THE PROCEDURE AND REPORTING HALF ONLY. The source also reads dispatched `.spawn`
    orders and a grounding file (4324-4518); this port has no dispatch layer and no
    grounding writer, so those thirds are GAP 10. The path half is the one that fires on
    a handbook's own text.
    """
    allow, said = write_allow_list(body)
    if not allow:
        return
    allow = _bind_ic_slots(root, name, body, _narrow_lead_list(name, allow))
    tally["lists"] += 1
    found = []
    for label in ("## Procedure", "## Reporting"):
        for sentence in _unfenced_sentences(section(body, label)):
            for clause in re.split(r",\s*(?:and\s+)?then\b|\bthen\b|;\s", sentence):
                verb = EDIT_VERB_RX.search(clause)
                if not verb or NEGATION_RX.search(clause):
                    continue
                obj = clause[verb.end():]
                reference = REFERENCE_CUT_RX.search(obj)
                for token in sorted(_path_tokens(obj[:reference.start()]
                                                  if reference else obj)):
                    # `/tile-index` is a command, not a path.
                    if ("/" in token and re.search(r"\w", token) and "://" not in token
                            and not token.startswith("$")
                            and not re.fullmatch(r"/[\w:-]+", token)
                            and not any(_covers(item, token) for item in allow)):
                        found.append((label, token, clause))
    if found:
        tally["flagged"] += 1
        label, token, clause = found[0]
        res.add(False, "%s: %s orders a write outside its own Guardrails write list (`%s`)"
                % (name, label, token),
                "%s says \"%s\"; the write list says \"%s\", and no path in it covers "
                "`%s`" % (label, _quote(clause), _quote(said), token)
                + (", plus %d more" % (len(found) - 1) if len(found) > 1 else "")
                + ". Either the order or the list is wrong; widen the list or drop the "
                  "order.")


SCOPED_SKILL_RX = re.compile(r"\bSkill\(\s*([\w./-]+):([\w-]+)\s*\)")


def check_skill_scope_names(root, path, name, body, res):
    """A skill named in a form only another root resolves (source 4525-4551).

    A handbook registered in two orgs by symlink wrote `Skill(parent:name)`; the parent
    root lists the nested skill under that scope, this root lists it bare, so a probe
    run here fails. Fires when the skill is local to THIS root, the scope is not a
    directory here that holds it, and the bare form is not also named.
    """
    linked = os.path.islink(path)
    text = "\n".join(_unfenced_lines(body))
    for scope, skill in sorted(set(SCOPED_SKILL_RX.findall(text))):
        if not os.path.isfile(os.path.join(root, SKILLS, skill, "SKILL.md")):
            continue
        if re.search(r"\bSkill\(\s*" + re.escape(skill) + r"\s*\)", text):
            continue
        if os.path.isfile(os.path.join(root, scope, SKILLS, skill, "SKILL.md")):
            continue
        res.add(False, "%s: names `Skill(%s:%s)`, which this root lists as `Skill(%s)`"
                % (name, scope, skill, skill),
                ("this handbook is a symlink to `%s`, so it is read from more than one "
                 "root. " % os.path.realpath(path) if linked else "")
                + "`%s` is this project's own skill; the `%s:` prefix is how a parent "
                  "root lists a nested project's skill, and from here it resolves to "
                  "nothing (owf/references/handbook.md:102)" % (skill, scope))


def print_usage(stream):
    stream.write(
        "usage: owf conform [--root DIR] [--json PATH] [--quiet] "
        "[--ceiling N] [--strict-adopted]\n"
        "       owf conform --def <DEF-record.md>\n\n"
        "  Reports the decidable half of a handbook audit. Writes nothing.\n"
        "  Exit 0 clean, 1 findings, 2 an unreadable tree or file.\n")
    stream.flush()


def run(argv):
    parser = argparse.ArgumentParser(prog="owf conform", add_help=False)
    parser.add_argument("--root", default=".")
    parser.add_argument("--json", dest="json_path")
    parser.add_argument("--ceiling", type=int, default=DEFAULT_LENGTH_CEILING)
    parser.add_argument("--strict-adopted", action="store_true",
                        help="hold adopted agents to the full handbook contract too "
                             "(they are exempt by default: this project did not hire them)")
    parser.add_argument("--quiet", action="store_true")
    parser.add_argument("--def", dest="def_path",
                        help="check ONE DEF record strictly, at the moment it is written: "
                             "exit 1 on a missing or ill-formed Class fix, or a record "
                             "not in the personnel index")
    parser.add_argument("-h", "--help", action="store_true")
    try:
        args = parser.parse_args(list(argv))
    except SystemExit:
        return 2
    if args.help:
        print_usage(sys.stdout)
        return 0

    # AN EMPTY --root IS A CALLER ERROR, NEVER A SILENT RETARGET TO CWD (source 4636-4648).
    if not (args.root or "").strip():
        sys.stderr.write(
            "owf conform: --root is empty. OWF_PROJECT_DIR is unset outside a hook; pass "
            "an explicit path.\n")
        return 2

    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        sys.stderr.write("owf conform: not a directory: %s\n" % root)
        return 2

    # WRITE-TIME ENFORCEMENT OF THE DEF FIELDS. This is where the Class fix blocks: on
    # the record just written, while its author still holds the defect.
    if args.def_path:
        def_path = (args.def_path if os.path.isabs(args.def_path)
                    else os.path.join(root, args.def_path))
        stem = os.path.basename(def_path)[:-3] if def_path.endswith(".md") else ""
        if not stem.startswith("DEF-"):
            sys.stderr.write("owf conform --def: %s is not a DEF-<slug>.md record\n"
                             % args.def_path)
            return 2
        try:
            with open(def_path, "r", encoding="utf-8") as handle:
                body = handle.read()
        except (OSError, UnicodeDecodeError) as exc:
            sys.stderr.write("owf conform --def: cannot read %s (%s)\n"
                             % (def_path, type(exc).__name__))
            return 2
        index_path = os.path.join(root, ledger_module.store_dir(root), ledger_module.INDEX)
        try:
            with open(index_path, "r", encoding="utf-8") as handle:
                index = handle.read()
        except (OSError, UnicodeDecodeError):
            index = None
        rows = def_record_findings(stem, body, index)
        bad = [row for row in rows if not row[0]]
        print("owf conform --def %s: %d check(s) \u00b7 %d failed"
              % (stem, len(rows), len(bad)))
        for _ok, name, detail in bad:
            print("  \u2717 %s\n      %s" % (name, detail))
        return 1 if bad else 0

    res = Result()
    handbooks = checkrun_module.agent_paths(root)

    owned = checkrun_module.owned_handbooks(root)
    tiers = chart_tiers(root)
    governed_n = 0
    floors, floor_bad = read_length_floors(root)
    for bad in floor_bad:
        res.advise("length floors: malformed row %r" % bad,
                   "%s grammar: | `<handbook>.md` | <lines> | <bytes> | "
                   "`<evidence path>` | <YYYY-MM-DD> | [%s |]. A row that does not parse "
                   "records no floor. ADVISORY: this row blocks nothing"
                   % (LENGTH_FLOORS_REL.replace(os.sep, "/"), FLOOR_BASIS))
    direct = {"under": 0, "flagged": 0}
    selfcon = {"checked": 0, "flagged": 0}
    write_list = {"lists": 0, "flagged": 0, "orders": 0}
    org_map = {}
    own_map = {}
    for path in sorted(handbooks):
        body = read(path, res)
        if body is None:
            continue
        if checkrun_module.governed_handbook(path, body, root, owned):
            governed_n += 1
            check_handbook(path, body, res, args.ceiling, floors, tiers)
            name = os.path.basename(path)[:-3]
            check_design_direction(name, body, res, direct)
            # GOVERNED ONLY: a probe table and an exit-criteria preamble are shapes this
            # skill writes, and neither is a contract for a file it did not author.
            check_probe_substitution(name, body, res)
            check_exit_criteria_defers(name, body, res)
            check_self_contradiction(name, body, res, selfcon)
            check_write_list(root, name, body, res, write_list)
            check_skill_scope_names(root, path, name, body, res)
            own_map[name] = ownership_claims(body)
        elif args.strict_adopted:
            check_handbook(path, body, res, args.ceiling, floors, tiers)
        else:
            check_adopted(path, body, res)

    # STAGING IS FROZEN AT REGISTRATION, AND THE REGISTERED BYTES ARE THE TRUTH
    # (source 4761-4829). `owf hire` writes live, so this compares only when a project
    # carries the source's staging layout; divergence is ADVISORY because an amendment
    # moves the released file and nothing resyncs staging.
    staging = os.path.join(WORKFORCE, "staging", "agents")
    compared = 0
    if os.path.isdir(staging):
        for path in sorted(handbooks):
            staged = os.path.join(staging, os.path.basename(path))
            if not os.path.isfile(staged):
                continue
            live_digest, staged_digest = _digest(path), _digest(staged)
            if live_digest is None or staged_digest is None:
                continue
            live_lines = len((read(path, res) or "").splitlines())
            staged_lines = len((read(staged, res) or "").splitlines())
            compared += 1
            if live_digest == staged_digest:
                res.add(True, "%s: staged draft matches the registered bytes"
                        % os.path.basename(path))
                continue
            res.advise(
                "%s: staged draft differs from the registered bytes (live %d lines, "
                "staged %d)" % (os.path.basename(path), live_lines, staged_lines),
                "NORMAL after an amendment - it edits the released file and nothing "
                "resyncs staging. Reported so the draft is never mistaken for "
                "authoritative: the REGISTERED file is the one that was probed. Never let "
                "a staged draft overwrite released bytes on the strength of being shorter "
                "or cleaner")
    if os.path.isdir(staging) and compared == 0:
        res.advise("staging/agents exists but no handbook paired with a staged draft",
                   "this check compared NOTHING. Either the tree uses a different "
                   "staging layout or the drafts were cleaned; either way the divergence "
                   "question went unanswered rather than answered clean")

    check_skill_frontmatter(root, res)
    check_install(res)
    check_sidecar(root, res)
    check_canary_record(root, res)
    check_ownership_conflicts(own_map, res)

    if governed_n:
        res.count("write instructions: %d handbook(s) \u00b7 %d ordering an act the same "
                  "file forbids" % (selfcon["checked"], selfcon["flagged"]))
        res.count("write lists: %d handbook(s) name one \u00b7 %d ordering a write "
                  "outside it" % (write_list["lists"], write_list["flagged"]))
        direct_line = ("design direction: %d handbook(s) carry a half \u00b7 %d missing "
                       "their tier's other half"
                       % (direct["under"], direct["flagged"]))
        if direct["flagged"]:
            res.advise(direct_line, "rows above name each one; the fix is `owf audit`. "
                       "ADVISORY: this row blocks nothing")
        else:
            res.count(direct_line)
    check_defects(root, res)
    check_catalogs(root, res)

    if args.json_path:
        try:
            with open(args.json_path, "w") as handle:
                json.dump({"rows": res.rows, "unreadable": res.unreadable}, handle,
                          indent=2)
        except OSError as exc:
            sys.stderr.write("owf conform: cannot write %s (%s)\n"
                             % (args.json_path, type(exc).__name__))
            return 2

    if not args.quiet:
        governed = len(handbooks) - len(res.adopted)
        print("owf conform - %s" % root)
        print("  %d governed \u00b7 %d adopted (exempt) \u00b7 %d checks \u00b7 %d failed "
              "\u00b7 %d adopted-agent note(s) \u00b7 %d advisory \u00b7 %d unreadable"
              % (governed, len(res.adopted), len(res.rows), len(res.failed),
                 len(res.adopted_findings), len(res.advisory_findings),
                 len(res.unreadable)))
        for line in res.counts:
            print("  %s" % line)
        if res.scratch_skipped:
            directories = ",".join(os.path.basename(item)
                                   for item in census_module.SACRED_SCRATCH)
            print("  %d file(s) under %s/{%s}/ not scanned for sacred blocks - run "
                  "scratch holds copies whose originals are guarded at source"
                  % (res.scratch_skipped, WORKFORCE.replace(os.sep, "/"), directories))
        for row in res.failed:
            print("  \u2717 %s" % row["check"]
                  + ("\n      %s" % row["detail"] if row["detail"] else ""))
        for row in res.advisory_findings:
            print("  ~ %s" % row["check"]
                  + ("\n      %s" % row["detail"] if row["detail"] else ""))
        for row in res.adopted_findings:
            print("  \u00b7 %s" % row["check"]
                  + ("\n      %s" % row["detail"] if row["detail"] else ""))
        for item in res.unreadable:
            print("  ! unreadable %s" % item)
        if res.adopted and not args.strict_adopted:
            print("  (%d adopted agent(s) checked for runtime hazards only - this project "
                  "did not hire them. `--strict-adopted` to hold them to the full "
                  "contract.)" % len(res.adopted))

    if res.unreadable:
        return 2
    return 1 if res.failed else 0


def main(argv=None):
    return run(sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
