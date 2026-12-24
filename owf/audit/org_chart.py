#!/usr/bin/env python3
"""org_chart - read, validate, query and re-stamp `.opencode/workforce/org-chart.md`.

    python3 -m owf.audit.org_chart --root <project>             report, write nothing
    python3 -m owf.audit.org_chart --root <project> --execute   write the header
        [--date YYYY-MM-DD] [--harness <version>]

PORTED FROM `workforce/bin/wf-org-chart` (925 lines; wave 4, G5 decided 2026-12-12).
The source's defect, kept: `org index` was a procedure a model followed by hand, chart line
by chart line. MEASURED 2026-11-29 on odyssey-alive (audit-20261129T180554Z, speed-discovery
F4): the index took 36 minutes, 65 turns and a 708K peak context, because a Lead re-read
185 KB of chart and re-typed 22 detail blocks whose stamps, versions and release lines were
already on disk. A model re-typing a fact is also the one place a probe that never ran can
come out reading PASS. This module is the read side of that script: it parses the chart the
audit wrote, names every disagreement with a line number, answers department and tier
queries, and rewrites the owned lines from disk.

WHAT IT OWNS IN THE PORT'S CHART, and nothing else: the `AUTO-GENERATED`, `Generated:` and
`headcount:` lines, the honesty paragraph ending in the measured Deny line, and, under
`## Per-Employee Detail`, each `### @agent-<name>` block's `- Contract stamp:` and
`- Release:` lines. Every other byte survives verbatim: Chain of Command, Departments,
Roles (the mechanical cells belong to `owf org --sync`), Mechanicals, Notes, and every
block's `- Role:` line.

ADAPTATIONS, each with the source line it replaces:

  1. PATHS (source 93-97): `.claude/workforce/org-chart.md` and `.claude/agents/` become
     `.opencode/workforce/org-chart.md` and `.opencode/agents/` (`owf/audit/chart.py:26-28`).
  2. CHART SHAPE (source 109-119): the port's chart now carries `## Per-Employee Detail`
     and one `### @agent-<name>` block per readable agent (landed 2026-12-12). A role's
     mechanical cells still come from its row in `## Roles`, which `wf-org-sync` owns
     (source `wf-org-sync:82`, port `owf/audit/org_sync.py:82`). The block's `- Role:`
     line is never written here: a new block states UNWRITTEN and a person fills it,
     exactly as the source's producer reported ROLE-UNWRITTEN.
  3. HEADER VERSION (source 103, 809-810): the source wrote `workforce-version:`; this port
     writes `owf-version:` (`owf/audit/chart.py:150`).
  4. HEADCOUNT LINE (source 101-102, 815-816): the source added `worst-case <entry>-entry
     fan-out`; this port has no `reports-to` edge in the chart, so the line is
     `headcount: N | departments: N` (`owf/audit/chart.py:152`). `fan_out` still computes the
     source's recursive cost when a handbook states `reports-to`.
  5. `AUTO_LINE` (source 99): the producer is `owf audit`, not `/workforce org index`
     (`owf/audit/chart.py:44`).
  6. ROOT TEST (source 868): `.opencode/` replaces `.claude/`.
  7. WRITE (source 884-919): the source's `chart_target` plus `atomic_write` becomes
     `chart.write_owned`, because this port's rule I4 refuses to replace a hand-edited chart;
     the ownership record follows the write (`owf/audit/chart.py:114-133`).
  8. INSTALLED VERSION (source 878): `wf-conform.installed_version()` becomes
     `chart.project_version()` (`owf/audit/chart.py:57-79`).
  9. CELL ESCAPING (source 130-132): `SYNC.escape_cell` becomes `chart.cell`.
 10. SIBLING HELPERS: `SYNC.project_agents`, `SYNC._text`, `SYNC.CHART_H1_RX`,
     `SYNC.is_org_chart`, `SYNC.NOT_AN_AGENT` (source 90-92, 127) and `wf-ledger.inside_root`
     (source 135-136) are copied locally, because those surfaces are not all ported yet.
     See GAP 2.
 11. `--root` default (source 862): `OWF_PROJECT_DIR`, this port's variable, not
     `CLAUDE_PROJECT_DIR`.
 12. HARNESS (source 622-633): `claude --version` becomes `opencode --version` (or
     `OWF_HARNESS`); the written line names the host harness without a version, so successive
     writers cannot flip it (`owf/audit/chart.py:150`).
 13. DENY LINE (source 587-619): `.settings-owned.json` belongs to `wf-settings-apply`, which
     this port DROPs. The measured fact here is the role-scoped `effect: "deny"` rules
     `owf hire` writes into each agent's frontmatter (`owf/audit/hire.py:157-194`).
 14. `record_fields` (source 141-155): the source read the handbooks' ORG-RECORD block
     through `wf-stamp.org_record_span`. This port carries org metadata in the chart and
     registration in the agent frontmatter (`owf/references/handbook.md:30`), so the same
     `{key: value}` shape is read from the YAML frontmatter.
 15. `employees` (source 158-177): fields come from the frontmatter merged with the chart
     row's Department and Tier, because the port chart is the only place those live.

GAPS - where the source needs another wave-4 surface or a host fact this port does not have:

  G1. THE RELEASE LINE IS ON THE CHART, AND ALL FOUR RECORDS HAVE A WRITER. The source's
      `collect_verdicts`, `latest_verdicts`, `release_line` and `release_states` (source
      256-582, 776-784) are ported in `owf/audit/release.py`, over the four records:
      `probe-verdicts.tsv`, `.spawn` edges and the probe report (`owf hire --probe
      --record` -> `verdicts.write_probe`), `owf stamp --released` ledger events, and EMP
      Release Records (read only; no ported surface writes one). The detail block (G3)
      writes that line, `audit_text` puts it in the chart the audit itself writes, and
      `owf roster` shows the same state.
  G2. `wf-org-sync.project_agents` (source `wf-org-sync:167-197`) is copied locally rather
      than imported: the ported `owf/audit/org_sync.py:69-79` keeps a flat, stem-named
      reader. The difference is real - this copy is recursive, frontmatter-named and does
      not follow symlinked directories. When org_sync.py grows the full walk, delete the
      copy here.
  G3. THE ROLE LINE IS NOT WRITTEN. `rebuild_block`, `set_detail`, `_block_of` and the
      block constants (source 683-771, 109-119) landed 2026-12-12, so the detail section
      and its stamp/release lines are owned here. The `- Role:` line is the source's
      human-filled line: a new block states UNWRITTEN and the producer reports it until a
      person writes the description. Nothing invents that text.
  G4. `ENTRY_RX` (source 102) and the `<entry>-entry fan-out` word are not carried: this
      port has no reports-to edge and no entry role in the header (adaptation 4).
  G5. THE DENY LINE HAS TWO WRITERS UNTIL INTEGRATION. `owf/audit/chart.py:156-157` renders
      the static sentence "Deny layer: prose only in this release ...", while `transform`
      here writes the measured one. `owf audit --execute` after `org_chart --execute` would
      flip the line back. The integrating change is for chart.py to call `deny_line`.
  G6. WIRED AS `owf chart`. `bin/owf:1154` calls `org_chart.main`, so the header and the
      detail blocks are reachable from the shipped dispatcher. One integration remains:
      `owf audit --execute` writes the chart through `chart.py` and does not chain this
      producer, so an audited chart gains its detail blocks on the next `owf chart
      --execute` (the same two-writer seam G5 names).

Exit codes: 0 current and nothing owed; 1 written or reportable with something owed (a role
row missing Tier or Department, a duplicate row, a quarantined handbook, an unmeasured deny
count); 2 refused, nothing written (no `.opencode/`, no chart, a chart that does not read as
one, a path that resolves outside the root, an ownership conflict, a failed read-back).

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys

from owf.audit import chart as chart_module
from owf.audit import release as release_module
from owf.audit import stamp as stamp_module
from owf.audit import survey as survey_module

WORKFORCE = os.path.join(".opencode", "workforce")
CHART = os.path.join(WORKFORCE, "org-chart.md")
RECORD = os.path.join(WORKFORCE, "audit.json")
AGENTS_REL = os.path.join(".opencode", "agents")

AUTO_LINE = "<!-- AUTO-GENERATED by owf audit. Do not hand-edit. -->"
AUTO_RX = re.compile(r"^<!--\s*AUTO-GENERATED\b.*-->\s*$")
GENERATED_RX = re.compile(r"^<!--\s*Generated:.*-->\s*$")
HEADCOUNT_RX = re.compile(r"^<!--\s*headcount:.*-->\s*$")
PRIOR_WV_RX = re.compile(r"owf-version:\s*(\S+?)[\s>]*-->")
CHART_H1_RX = re.compile(r"^#\s+Org Chart\b", re.M)
HARNESS_RX = re.compile(r"^[0-9A-Za-z._-]{1,40}$")
# Mandatory and verbatim (`org-chart-format.md` § Chart layout). Identical to
# `owf/audit/chart.py:46-49`, and the two must not drift: it is what `is_chart` reads.
HONESTY_LINES = (
    "Chain of command is enforced by prose plus permissions. Prose is advisory; a subagent CAN spawn",
    "an employee its handbook forbids. Treat the org chart as a contract, not a sandbox.",
)
DENY_PREFIX = "Deny layer"

SECTION_RX = re.compile(r"^##\s+(.+?)\s*$")
CHAIN_HEADING = "## Chain of Command"
DEPARTMENTS_HEADING = "## Departments"
ROLES_HEADING = "## Roles"
MECHANICALS_HEADING = "## Mechanicals"
DETAIL_HEADING = "## Per-Employee Detail"
DETAIL_RX = re.compile(r"^##\s+Per-Employee Detail\s*$")
H2_RX = re.compile(r"^##\s")
H3_RX = re.compile(r"^###\s")
BLOCK_RX = re.compile(r"^###\s+@agent-(\S+)\s*$")
STAMP_PREFIX = "- Contract stamp:"
RELEASE_PREFIX = "- Release:"
ROLE_PREFIX = "- Role"
UNWRITTEN = ("- Role: UNWRITTEN - org index writes this line: Role · Scope · Exit criteria · "
             "Verification · Escalates to")
NO_EMPLOYEES = "No employees yet - no handbook under `.opencode/agents/`."
ROLE_COLUMNS = 5
TABLE_HEADERS = frozenset({"role", "department", "kind", "employee", "name"})
CHAIN_ITEM_RX = re.compile(
    r"^-\s+(\S+)\s*(?:\(\s*T?(\d+)\s*(?:,\s*([^)]*?))?\s*\))?\s*$")
TIER_RX = re.compile(r"^T?(\d+)(?:\s*\(([^)]*)\))?")
# A markdown cell ends at the first UNESCAPED pipe; `\|` is the escape. Same rule as
# `owf/audit/ratchet.py:34`, so a value round-trips through chart.cell.
CELL_SPLIT_RX = re.compile(r"(?<!\\)\|")
ORG_MARKER_RX = re.compile(r"<!--\s*(org-setup|org-config-version):\s*([^>]*?)\s*-->")

# WHAT MAY BECOME AN AGENT NAME IN THE CHART (source wf-org-sync:116-121). A name that
# cannot be written in a table cell is reported, never escaped: an escaped cell no longer
# matches the file name, so the role is adopted again on every pass.
NAME_RX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
NOT_AN_AGENT = frozenset({"operator", "ceo", "main session", "main-session", "direct",
                          "none", "unstaffed"})
PLACEHOLDER_DEPTS = frozenset({"", "\u2014", "-", "(none)", "none", "(adopted)"})

FM_RX = re.compile(r"\A---\n(.*?)\n---\n", re.S)
FM_FIELD_RX = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*)\s*:\s*(.*?)\s*$", re.M)
PERM_ACTION_RX = re.compile(r"^-\s*action:\s*\"?([^\"]+?)\"?\s*$")
PERM_EFFECT_RX = re.compile(r"^effect:\s*\"?([^\"]+?)\"?\s*$")


# -- helpers ------------------------------------------------------------------

def _text(path, limit=None):
    """A file's text, or None when it cannot be read as UTF-8. Copied from
    `wf-org-sync._text` (source 134-140); a diagnostic must not die on the input it exists
    to diagnose."""
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            return handle.read(limit) if limit else handle.read()
    except (IOError, OSError, UnicodeDecodeError):
        return None


def _clean(text, limit=160):
    """Untrusted text on its way into a chart line: one line, bounded, comment markers
    defanged. The source delegated to `SYNC.escape_cell` (130-132); the port's equivalent
    is `chart.cell` (adaptation 9)."""
    return chart_module.cell(text)[:limit]


def _inside(root, path):
    """Whether `path` resolves inside `root`. The source read `wf-ledger.inside_root`
    (135-136); wf-ledger's port is a separate wave-4 surface, so the same realpath test
    lives here."""
    real_root = os.path.realpath(root)
    real = os.path.realpath(path)
    try:
        return os.path.commonpath([real_root, real]) == real_root
    except ValueError:
        return False


def is_chart(text):
    """Does this file read as an org chart? The source's test (`wf-org-sync.is_org_chart`,
    quoted at 896-897): an `# Org Chart` heading and the line the format declares
    mandatory and verbatim. Deliberately not the AUTO-GENERATED comment: the audit's chart
    and the index's chart do not both carry it."""
    body = text or ""
    return bool(CHART_H1_RX.search(body)) and HONESTY_LINES[0] in body


def _unquote(value):
    value = (value or "").strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def project_agents(root):
    """`({name: relative path}, [unchartable])` for every agent file under
    `.opencode/agents`. Copied from `wf-org-sync.project_agents` (source 167-197), minus
    its `frontmatter` helper, because the ported `org_sync.py` keeps a flat reader (GAP 2).

    Recursive, an `os.walk` that does not follow links: a symlinked directory can form a
    cycle that stalls every session, while a symlinked `.md` file is still read. A name
    that `NAME_RX` refuses is reported, never charted."""
    out, unchartable = {}, []
    base = os.path.join(root, AGENTS_REL)
    shipped = survey_module.shipped_files(root)
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        dirnames.sort()
        for name in sorted(filenames):
            if not name.endswith(".md"):
                continue
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            if not os.path.isfile(path) or rel in shipped:
                continue
            fields = record_fields(_text(path, 4096))
            slug = ((fields or {}).get("name") or os.path.splitext(name)[0]).strip()
            if not NAME_RX.match(slug):
                unchartable.append(rel)
                continue
            out.setdefault(slug, rel)
    return out, sorted(set(unchartable))


def record_fields(body):
    """`{key: value}` from the agent's YAML frontmatter, first occurrence of each key, or
    None when the file carries no frontmatter at all.

    SOURCE 141-155 read the ORG-RECORD HTML block through `wf-stamp.org_record_span`.
    This port has no ORG-RECORD (`owf/references/handbook.md:30`), so the same shape is
    read from the frontmatter `owf hire` writes (`owf/audit/hire.py:197-208`). None keeps
    the source's meaning: a file with no machine record is ADOPTED, and the caller must
    not claim a tier for it. Nested permission keys are ignored because the field pattern
    is anchored at column zero."""
    if body is None:
        return None
    block = FM_RX.match(body)
    if not block:
        return None
    out = {}
    for line in block.group(1).splitlines():
        hit = FM_FIELD_RX.match(line)
        if not hit:
            continue
        out.setdefault(hit.group(1).strip().lower(), _unquote(hit.group(2)))
    return out


def employees(root, problems, rows=None):
    """`[{name, rel, fields, body}]` for every agent file, sorted by name. `fields` is None
    for an adopted file (no frontmatter); `body` is None for a file that could not be read.

    SOURCE 158-177 charted ORG-RECORD fields. Here the chart's `## Roles` row supplies
    Department and Tier (adaptation 15), because `owf hire` writes neither into the agent."""
    agents, unchartable = project_agents(root)
    for rel in unchartable:
        problems.append("QUARANTINED  %s: its name cannot be written into the chart" % rel)
    by_slug = {}
    for row in rows or []:
        slug = row.get("slug")
        if slug and slug not in by_slug:
            by_slug[slug] = row
    out = []
    for name in sorted(agents):
        rel = agents[name]
        body = _text(os.path.join(root, rel))
        fields = record_fields(body) if body is not None else None
        if body is None:
            problems.append("QUARANTINED  %s: %s could not be read as UTF-8" % (name, rel))
        elif fields is not None and name in by_slug:
            row = by_slug[name]
            fields.setdefault("department", row.get("department") or "")
            fields.setdefault("tier", str(row.get("tier") or ""))
        out.append({"name": name, "rel": rel, "body": body, "fields": fields})
    return out


def _cap(value, n_children):
    """The source's cap read (180-184): no readable cap is no cap. A worst case that
    assumed 0 would understate the fan-out, the one direction a worst case may not err in."""
    m = re.match(r"\s*(\d+)", value or "")
    return int(m.group(1)) if m else n_children


def fan_out(emps):
    """`(headcount, departments, worst-case entry fan-out, orphans)` over governed agents.

    The source (187-214) built the tree from each handbook's `reports-to`. This port's
    chart rows carry no such edge, so a handbook that states one is honoured and every
    other role is a top-level node: the entry pays one spawn per role. The union rule is
    kept: the child's statement is the edge, never a parent's mirror."""
    gov = dict((e["name"], e["fields"]) for e in emps if e.get("fields") is not None)
    kids = dict((name, []) for name in gov)
    tops, orphans = [], []
    for name in sorted(gov):
        fields = gov[name]
        boss = (fields.get("reports-to") or "").strip("` ").lower()
        if boss in gov:
            kids[boss].append(name)
        else:
            tops.append(name)
            if boss and boss not in NOT_AN_AGENT and boss != "(none)":
                orphans.append((name, boss))

    def worst(name, seen):
        if name in seen:
            return 1
        costs = sorted((worst(child, seen | set([name])) for child in kids[name]),
                       reverse=True)
        return 1 + sum(costs[:_cap(gov[name].get("max-direct-spawns"), len(costs))])

    depts = set((fields.get("department") or "").strip("` ").lower()
                for fields in gov.values())
    depts -= PLACEHOLDER_DEPTS
    return (len(gov), len(depts),
            sum(worst(top, frozenset()) for top in tops), sorted(orphans))


def deny_line(root, problems):
    """The measured deny line: role-scoped deny rules live in the generated handbooks.

    SOURCE 587-619 measured `.settings-owned.json` against `.claude/settings*.json`.
    `wf-settings-apply` is DROPped in this port and the project settings carry no deny
    layer, so the measurable fact is the `effect: "deny"` rules `owf hire` writes into
    each agent's frontmatter (`owf/audit/hire.py:157-194`). An unreadable handbook is
    UNMEASURED, never zero."""
    base = os.path.join(root, AGENTS_REL)
    rules, files = 0, 0
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        dirnames.sort()
        for name in sorted(filenames):
            if not name.endswith(".md"):
                continue
            path = os.path.join(dirpath, name)
            if not os.path.isfile(path):
                continue
            text = _text(path)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            if text is None:
                problems.append("DENY         %s could not be read; the count is UNMEASURED"
                                % rel)
                return ("Deny layer measured this index: UNMEASURED - `%s` could not be "
                        "read." % rel)
            files += 1
            rules += _deny_rules(text)
    if rules == 0:
        line = "Deny layer measured this index: NONE - prose-only on this install."
    else:
        line = ("Deny layer measured this index: %d role-scoped deny rule(s) across %d "
                "agent file(s)." % (rules, files))
        line += (" The project settings carry no deny layer in this port; `owf hire` "
                 "writes each role's.")
    return line


def _deny_rules(text):
    """How many permission rules one handbook denies. Frontmatter only; a nested `action`
    pairs with the `effect` that follows it."""
    block = FM_RX.match(text or "")
    if not block:
        return 0
    count, action = 0, None
    for line in block.group(1).splitlines():
        stripped = line.strip()
        hit = PERM_ACTION_RX.match(stripped)
        if hit:
            action = _unquote(hit.group(1))
            continue
        hit = PERM_EFFECT_RX.match(stripped)
        if hit:
            if action is not None and _unquote(hit.group(1)) == "deny":
                count += 1
            action = None
    return count


def harness_version(arg):
    """`arg` when given, else `OWF_HARNESS`, else the installed opencode's version, else
    None. SOURCE 622-633 asked `claude --version`; there is no Claude harness here
    (adaptation 12)."""
    if arg:
        return arg
    value = (os.environ.get("OWF_HARNESS") or "").strip()
    if value and HARNESS_RX.match(value):
        return value
    exe = shutil.which("opencode")
    if not exe:
        return None
    try:
        proc = subprocess.Popen([exe, "--version"], stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL)
        out, _err = proc.communicate(timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    hit = re.search(r"\d+\.\d+\.\d+", (out or b"").decode("utf-8", "replace"))
    return hit.group(0) if hit else None


# -- the chart, read back -----------------------------------------------------

def _cells(line):
    """One table row's cells, tolerant by construction: a missing leading or trailing
    pipe, an escaped pipe inside a value, an empty cell. Never raises; a caller decides
    which shape is a finding."""
    text = (line or "").strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|") and not text.endswith("\\|"):
        text = text[:-1]
    return [part.strip().replace("\\|", "|") for part in CELL_SPLIT_RX.split(text)]


def _section(lines, heading):
    """`(heading index, end index)` for a `## heading`, end exclusive, or `(None, None)`.
    Line-anchored, never a substring search: prose that mentions the heading must not
    hand back the tail of the previous section."""
    for index, line in enumerate(lines):
        if line.strip() == heading:
            end = index + 1
            while end < len(lines) and not SECTION_RX.match(lines[end]):
                end += 1
            return index, end
    return None, None


def _has_section(lines, heading):
    return _section(lines, heading)[0] is not None


def table_rows(lines, heading):
    """`[(index, cells)]` for the data rows under `## heading`, or None when the section is
    absent. The header row and separator are skipped; a row is kept even when it is short,
    wide or empty, because a parser that drops what it cannot read reports a clean chart
    over a table it never saw."""
    start, end = _section(lines, heading)
    if start is None:
        return None
    rows, header_seen = [], False
    for index in range(start + 1, end):
        stripped = lines[index].strip()
        if not stripped.startswith("|"):
            continue
        cells = _cells(stripped)
        flat = "".join(cells).replace(" ", "")
        if not flat or set(flat) <= set("-: "):
            continue
        if not header_seen:
            header_seen = True
            if (cells[0] if cells else "").strip().lower() in TABLE_HEADERS:
                continue
        rows.append((index, cells))
    return rows


def role_rows(lines):
    """The `## Roles` table as dicts: `slug, department, tier, shape, scope,
    verification, line, cells, malformed`.

    Row shape ported from `wf-org-sync.role_rows` (source 82-98), which is what
    `wf-org-chart` read its roster through. `line` is 1-based for a person reading the
    chart. A short or wide row is padded/truncated to the five columns AND named in
    `malformed`; nothing here raises."""
    out = []
    for index, cells in table_rows(lines, ROLES_HEADING) or []:
        malformed = []
        if len(cells) < ROLE_COLUMNS:
            malformed.append("short row: %d of %d cells" % (len(cells), ROLE_COLUMNS))
        elif len(cells) > ROLE_COLUMNS:
            malformed.append("wide row: %d of %d cells" % (len(cells), ROLE_COLUMNS))
        cells = (cells + [""] * ROLE_COLUMNS)[:ROLE_COLUMNS]
        slug = cells[0].strip()
        if not slug:
            malformed.append("empty role cell")
        tier, shape, tier_text = 0, "", cells[2].strip()
        hit = TIER_RX.match(tier_text)
        if hit:
            tier = int(hit.group(1))
            shape = hit.group(2) or ""
        elif tier_text:
            malformed.append("tier cell %r is not a tier" % tier_text)
        out.append({"slug": slug, "department": cells[1].strip(), "tier": tier,
                    "shape": shape, "scope": cells[3].strip(),
                    "verification": cells[4].strip(), "line": index + 1,
                    "cells": cells, "malformed": malformed})
    return out


def chain_rows(lines):
    """The `## Chain of Command` entries, or None when the section is absent. An entry is
    `- <slug> (T<n>, <department>)`; a bare `- <slug>` is kept with tier 0 so the caller
    can name the disagreement instead of dropping the line."""
    start, end = _section(lines, CHAIN_HEADING)
    if start is None:
        return None
    rows = []
    for index in range(start + 1, end):
        stripped = lines[index].strip()
        if not stripped.startswith("-"):
            continue
        hit = CHAIN_ITEM_RX.match(stripped)
        if not hit:
            rows.append({"slug": stripped.lstrip("- ").strip(), "tier": 0,
                         "department": "", "line": index + 1, "malformed": True})
            continue
        rows.append({"slug": hit.group(1), "tier": int(hit.group(2) or 0),
                     "department": (hit.group(3) or "").strip(),
                     "line": index + 1, "malformed": False})
    return rows


def department_rows(lines):
    """The `## Departments` table as `name, owns, evidence, line, malformed`."""
    out = []
    for index, cells in table_rows(lines, DEPARTMENTS_HEADING) or []:
        malformed = []
        if len(cells) < 3:
            malformed.append("short row: %d of 3 cells" % len(cells))
        cells = (cells + [""] * 3)[:3]
        out.append({"name": cells[0].strip(), "owns": cells[1].strip(),
                    "evidence": cells[2].strip(), "line": index + 1,
                    "malformed": malformed})
    return out


def read_header(lines):
    """The chart's dated header and honesty paragraph, each with its line number.

    `auto`, `generated`, `headcount`, `honesty` and `deny` are `None` when absent; the
    Generated entry is parsed into `date`, `harness` and `version`."""
    info = {"auto": None, "generated": None, "headcount": None,
            "honesty": None, "deny": None}
    for index, line in enumerate(lines):
        stripped = line.strip()
        if info["auto"] is None and AUTO_RX.match(stripped):
            info["auto"] = {"line": index + 1, "text": stripped}
        elif info["generated"] is None and GENERATED_RX.match(stripped):
            info["generated"] = _generated(stripped, index + 1)
        elif info["headcount"] is None and HEADCOUNT_RX.match(stripped):
            info["headcount"] = _headcount(stripped, index + 1)
        if info["honesty"] is None and stripped.startswith(HONESTY_LINES[0][:40]):
            info["honesty"] = {"line": index + 1, "text": stripped}
    if info["honesty"] is not None:
        index = info["honesty"]["line"]
        while index < len(lines) and lines[index].strip() \
                and not lines[index].startswith("#"):
            if lines[index].strip().startswith(DENY_PREFIX):
                info["deny"] = {"line": index + 1, "text": lines[index].strip()}
                break
            index += 1
    return info


def _generated(text, line):
    inner = text[4:]
    if inner.endswith("-->"):
        inner = inner[:-3]
    out = {"line": line, "text": text, "date": None, "harness": None, "version": None}
    for part in inner.split("|"):
        key, sep, value = part.partition(":")
        if not sep:
            continue
        key = key.strip().lower()
        value = value.strip()
        if key == "generated":
            out["date"] = value
        elif key == "harness":
            out["harness"] = value
        elif key in ("owf-version", "workforce-version"):
            out["version"] = value
    return out


def _headcount(text, line):
    roles = re.search(r"headcount:\s*(\d+)", text)
    depts = re.search(r"departments:\s*(\d+)", text)
    return {"line": line, "text": text,
            "headcount": int(roles.group(1)) if roles else None,
            "departments": int(depts.group(1)) if depts else None}


def markers(text):
    """The org markers the chart carries, `{name: {value, line}}`. This port's chart carries
    none of its own (they live in `org-config.md`, `owf/data/org-config.md`), but a chart
    copied from another tree may, and a reader must not call it clean while ignoring them."""
    out = {}
    for hit in ORG_MARKER_RX.finditer(text or ""):
        out[hit.group(1)] = {
            "value": hit.group(2).strip(),
            "line": (text or "").count("\n", 0, hit.start()) + 1,
        }
    return out


def _finding(kind, line, detail):
    return {"kind": kind, "line": line, "detail": detail}


def findings(parsed, root=None):
    """Every disagreement the chart can prove, each with a line number.

    Kinds: `missing-header`, `missing-marker`, `malformed-marker`, `stale-headcount`,
    `missing-section`, `duplicate-role`, `malformed-row`, `orphan-chain`, `missing-chain`,
    `chain-mismatch`, and, with `root`, `ghost` (a role row with no agent file) and
    `orphan-role` (an agent file with no role row; line 0, it is a file-level fact).

    Findings are sorted by line, then kind, so a reader can walk the chart once."""
    found = []
    header = parsed["header"]
    lines = parsed["lines"]
    h1 = next((i for i, line in enumerate(lines) if CHART_H1_RX.match(line)), None)
    if h1 is None:
        found.append(_finding("missing-header", 1, "no `# Org Chart` heading"))
        expected = 3
    else:
        # `set_header` inserts after the blank line under the H1; the 1-based line is
        # the 0-based index plus one.
        expected = h1 + 3
    for key, label in (("auto", "AUTO-GENERATED marker"),
                       ("generated", "Generated: line"),
                       ("headcount", "headcount: line")):
        if header[key] is None:
            found.append(_finding("missing-marker", expected, "%s is absent" % label))
    if header["honesty"] is None:
        found.append(_finding("missing-marker", expected,
                              "the chain-of-command honesty paragraph is absent"))
    generated = header["generated"]
    if generated is not None:
        if not generated["date"] or not re.match(r"^\d{4}-\d{2}-\d{2}$",
                                                 generated["date"]):
            found.append(_finding("malformed-marker", generated["line"],
                                  "Generated: carries no YYYY-MM-DD date"))
    counted = len([row for row in parsed["roles"] if row["slug"]])
    departments = len([row for row in parsed["departments"] if row["name"]])
    headcount = header["headcount"]
    if headcount is not None:
        if headcount["headcount"] != counted or headcount["departments"] != departments:
            found.append(_finding(
                "stale-headcount", headcount["line"],
                "says %s role(s) / %s department(s); the tables hold %d / %d"
                % (headcount["headcount"], headcount["departments"],
                   counted, departments)))
    for key, heading in (("chain", CHAIN_HEADING), ("departments", DEPARTMENTS_HEADING),
                         ("roles", ROLES_HEADING)):
        if not parsed["present"][key]:
            found.append(_finding("missing-section", len(lines),
                                  "%s is absent" % heading))
    seen = {}
    for row in parsed["roles"]:
        slug = row["slug"]
        if not slug:
            continue
        if slug in seen:
            found.append(_finding(
                "duplicate-role", row["line"],
                "second role row for `%s` (first at line %d)" % (slug, seen[slug])))
        else:
            seen[slug] = row["line"]
    for row in parsed["roles"]:
        for why in row["malformed"]:
            found.append(_finding("malformed-row", row["line"], why))
    by_slug = dict((row["slug"], row) for row in parsed["roles"] if row["slug"])
    if parsed["present"]["chain"]:
        chained = {}
        for item in parsed["chain"]:
            slug = item["slug"]
            chained[slug] = item["line"]
            if not slug:
                continue
            row = by_slug.get(slug)
            if row is None:
                found.append(_finding(
                    "orphan-chain", item["line"],
                    "`%s` is on the chain of command but has no role row"
                    % _clean(slug, 80)))
                continue
            if item["tier"] and row["tier"] and item["tier"] != row["tier"]:
                found.append(_finding(
                    "chain-mismatch", item["line"],
                    "chain says T%d, the role row at line %d says T%d"
                    % (item["tier"], row["line"], row["tier"])))
            elif (item["department"] and row["department"]
                  and item["department"].strip().lower()
                  != row["department"].strip().lower()):
                found.append(_finding(
                    "chain-mismatch", item["line"],
                    "chain says `%s`, the role row says `%s`"
                    % (_clean(item["department"], 60),
                       _clean(row["department"], 60))))
        for row in parsed["roles"]:
            if row["slug"] and row["slug"] not in chained:
                found.append(_finding(
                    "missing-chain", row["line"],
                    "`%s` has a role row but no chain-of-command line"
                    % _clean(row["slug"], 80)))
    if root is not None:
        agents, _unchartable = project_agents(root)
        for row in parsed["roles"]:
            if row["slug"] and row["slug"] not in agents:
                found.append(_finding(
                    "ghost", row["line"],
                    "`%s` has no `%s/%s.md`" % (_clean(row["slug"], 80),
                                                AGENTS_REL.replace(os.sep, "/"),
                                                _clean(row["slug"], 80))))
        listed = set(row["slug"] for row in parsed["roles"])
        for slug in sorted(agents):
            if slug not in listed:
                found.append(_finding(
                    "orphan-role", 0,
                    "`%s` is in %s with no role row" % (_clean(slug, 80),
                                                        agents[slug])))
    found.sort(key=lambda item: (item["line"], item["kind"], item["detail"]))
    return found


def parse_chart(text, root=None):
    """The chart as data: header, markers, chain, departments, roles, Mechanicals,
    findings. Pure over its inputs; `root` only adds the disk comparisons (ghost, orphan)."""
    text = text or ""
    lines = text.splitlines()
    parsed = {"text": text, "lines": lines, "is_chart": is_chart(text),
              "header": read_header(lines), "markers": markers(text),
              "chain": chain_rows(lines) or [],
              "departments": department_rows(lines), "roles": role_rows(lines),
              "present": {"chain": _has_section(lines, CHAIN_HEADING),
                          "departments": _has_section(lines, DEPARTMENTS_HEADING),
                          "roles": _has_section(lines, ROLES_HEADING),
                          "mechanicals": _has_section(lines, MECHANICALS_HEADING)}}
    parsed["findings"] = findings(parsed, root)
    return parsed


def parse(root):
    """The chart on disk, or None when there is none or it cannot be read as UTF-8."""
    path = os.path.join(root, CHART)
    if not os.path.isfile(path):
        return None
    text = _text(path)
    if text is None:
        return None
    return parse_chart(text, root)


def query(rows, department=None, tier=None):
    """The role rows a department and/or a tier selects. Case-insensitive department; a
    tier may be `1`, `"1"`, `"T1"` or the cell's `"1 (Chief)"`. An empty role cell is never
    returned. This is the chart's question surface; the source had no query because it
    rewrote rather than answered."""
    want_tier = None
    if tier is not None and str(tier).strip():
        digits = re.match(r"^[Tt]?\s*(\d+)", str(tier).strip())
        want_tier = int(digits.group(1)) if digits else None
    want = (department or "").strip().lower()
    out = []
    for row in rows:
        if not row["slug"]:
            continue
        if want and row["department"].strip().lower() != want:
            continue
        if want_tier is not None and row["tier"] != want_tier:
            continue
        out.append(row)
    return out


# -- the header, rewritten ----------------------------------------------------

def set_header(lines, gen_line, head_fn, deny):
    """Rewrite the owned header lines in place. Returns the prior `owf-version`, or None.

    Identical to SOURCE 636-678 except for the headcount line's shape (adaptation 4) and
    the version key it reads (adaptation 3). The honesty paragraph is replaced wholesale,
    including any continuation prose, so the Deny line is the last line of it."""
    h = next(i for i, line in enumerate(lines) if CHART_H1_RX.match(line))
    p = next(i for i, line in enumerate(lines)
             if line.startswith(HONESTY_LINES[0][:40]))
    q = p
    while q < len(lines) and lines[q].strip() and not lines[q].startswith("#"):
        q += 1
    lines[p:q] = list(HONESTY_LINES) + [deny]

    def find(rx):
        return next((i for i in range(h + 1, p) if rx.match(lines[i])), None)

    prior = None
    gi = find(GENERATED_RX)
    if gi is not None:
        hit = PRIOR_WV_RX.search(lines[gi])
        prior = hit.group(1) if hit else None
    hi = find(HEADCOUNT_RX)
    head = head_fn(None)
    ai = find(AUTO_RX)
    if ai is None:
        at = h + 2 if h + 1 < len(lines) and not lines[h + 1].strip() else h + 1
        lines.insert(at, AUTO_LINE)
        ai = at
        gi = gi + 1 if gi is not None and gi >= at else gi
        hi = hi + 1 if hi is not None and hi >= at else hi
    else:
        lines[ai] = AUTO_LINE
    if gi is None:
        gi = ai + 1
        lines.insert(gi, gen_line)
        hi = hi + 1 if hi is not None and hi >= gi else hi
    else:
        lines[gi] = gen_line
    if hi is None:
        lines.insert(gi + 1, head)
    else:
        lines[hi] = head
    p = next(i for i, line in enumerate(lines) if line == HONESTY_LINES[0])
    if lines[p - 1].strip():
        lines.insert(p, "")
    return prior


def stamp_line(emp, root):
    """`(line, drift)` - the contract-stamp state, as `wf-stamp` computes it (source 564-582)."""
    if emp["fields"] is None:
        return STAMP_PREFIX + " - (adopted; no record)", False
    state, want, recorded = stamp_module.classify(emp["body"], root)
    wv, hv = stamp_module.read_versions(emp["body"])
    tail = " · handbook-version %s · workforce-version %s" % (
        hv if hv is not None else "-", wv or "-")
    if state in ("OK", "PRE-FOLD"):
        head = "sha256:%s… (matches; wf-stamp %s)" % ((want or "")[:12], state)
    elif state == "MISMATCH":
        head = ("CONTRACT-DRIFT - recorded sha256:%s…, recomputed sha256:%s…; queue a "
                "`review`" % ((recorded or "sha256:")[7:19], (want or "")[:12]))
    elif state == "N/A":
        head = "n/a (delegating tier - no ## Procedure contract to hash)"
    elif state == "UNSTAMPED":
        head = ("UNSTAMPED - recomputed sha256:%s…" % (want or "")[:12]
                if want else "UNSTAMPED")
    else:
        head = "%s - ## Procedure or ## Verification absent" % state
    return "%s %s%s" % (STAMP_PREFIX, head, tail), state == "MISMATCH"


def rebuild_block(chunk, stamp, release):
    """A block with its two owned lines replaced, the Role line left as it was (source 683-708)."""
    out = [chunk[0]]
    have_stamp = have_rel = skipping = False
    for line in chunk[1:]:
        if skipping and line[:1] in (" ", "\t") and line.strip():
            continue
        skipping = False
        if line.startswith(STAMP_PREFIX) or line.startswith(RELEASE_PREFIX):
            is_stamp = line.startswith(STAMP_PREFIX)
            if not (have_stamp if is_stamp else have_rel):
                out.append(stamp if is_stamp else release)
            have_stamp = have_stamp or is_stamp
            have_rel = have_rel or not is_stamp
            skipping = True
            continue
        out.append(line)
    role = next((i for i, line in enumerate(out) if line.startswith(ROLE_PREFIX)), None)
    if role is None:
        out.insert(1, UNWRITTEN)
        role = 1
    if not have_stamp:
        out.insert(role + 1, stamp)
    if not have_rel:
        at = next(i for i, line in enumerate(out) if line == stamp)
        out.insert(at + 1, release)
    return out


def _block_of(lines, name):
    head = "### @agent-%s" % name
    try:
        start = lines.index(head)
    except ValueError:
        return []
    end = next((k for k in range(start + 1, len(lines))
                if H3_RX.match(lines[k]) or H2_RX.match(lines[k])), len(lines))
    return lines[start:end]


def set_detail(lines, rendered, keep, report):
    """Rewrite `## Per-Employee Detail` in place (source 711-760).

    `rendered` is `{name: (stamp, release)}`; a block named in `keep` (an agent on disk
    that could not be read) is left byte for byte. The port's chart has no skills heading,
    so a missing section is appended at the end of the file instead of before one.
    """
    start = next((i for i, line in enumerate(lines) if DETAIL_RX.match(line)), None)
    if start is None:
        at = len(lines)
        while at > 0 and not lines[at - 1].strip():
            at -= 1
        lines[at:at] = ["", DETAIL_HEADING, ""]
        start = at + 1
    end = next((i for i in range(start + 1, len(lines)) if H2_RX.match(lines[i])), len(lines))
    body = lines[start + 1:end]
    cuts = [i for i, line in enumerate(body) if H3_RX.match(line)] + [len(body)]
    pre = [line for line in body[:cuts[0]] if line != NO_EMPLOYEES]
    chunks, seen = [], set()
    for first, last in zip(cuts, cuts[1:]):
        chunk = body[first:last]
        match = BLOCK_RX.match(chunk[0])
        name = match.group(1) if match else None
        if name is None or name in keep:
            chunks.append(chunk)
            continue
        if name not in rendered:
            report["ghost"].append(name)
            continue
        if name in seen:
            report["duplicate"].append(name)
            chunks.append(chunk)
            continue
        seen.add(name)
        new = rebuild_block(chunk, *rendered[name])
        report["updated" if new != chunk else "unchanged"].append(name)
        chunks.append(new)
    for name in sorted(set(rendered) - seen):
        if chunks and chunks[-1] and chunks[-1][-1].strip():
            chunks[-1] = chunks[-1] + [""]
        chunks.append(["### @agent-%s" % name, UNWRITTEN, *rendered[name], ""])
        report["new"].append(name)
    if not rendered:
        pre = [line for line in pre if line.strip()] + ["", NO_EMPLOYEES, ""]
    while pre and not pre[-1].strip():
        pre.pop()
    while pre and not pre[0].strip():
        pre.pop(0)
    pre = [""] + pre + ([""] if pre else [])
    flat = pre + [line for chunk in chunks for line in chunk]
    if end < len(lines) and flat and flat[-1].strip():
        flat.append("")
    lines[start + 1:end] = flat
    report["unwritten"] = sorted(name for name in rendered if UNWRITTEN in _block_of(lines, name))


def transform(text, root, today, harness, version, problems):
    """`(new text, report)`. Pure over its inputs, so a second pass is a no-op."""
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    report = dict((key, []) for key in
                  ("new", "updated", "unchanged", "ghost", "duplicate", "drift",
                   "quarantined", "unwritten"))
    report.update(release={}, headcount=0, departments=0, fanout=0, orphans=[],
                  deny="", prior=None)
    if not is_chart(text):
        problems.append("NOT-A-CHART  the text does not read as an org chart; the header "
                        "was not rewritten")
        return text, report
    rows = role_rows(lines)
    emps = employees(root, problems, rows)
    releases = release_module.release_states(root, problems, emps=emps)
    rendered = {}
    for emp in emps:
        if emp["body"] is None:
            report["quarantined"].append(emp["name"])
            continue
        stamp, drift = stamp_line(emp, root)
        if drift:
            report["drift"].append(emp["name"])
        line, state = releases[emp["name"]]
        report["release"].setdefault(state, []).append(emp["name"])
        rendered[emp["name"]] = (stamp, line)
    readable = [emp for emp in emps if emp["body"] is not None]
    heads, depts, fan, orphans = fan_out(readable)
    report.update(headcount=heads, departments=depts, fanout=fan, orphans=orphans)
    gen = ("<!-- Generated: %s | harness: opencode | owf-version: %s -->"
           % (today, version))
    deny = deny_line(root, problems)
    report["deny"] = deny
    report["prior"] = set_header(
        lines, gen,
        lambda _entry: "<!-- headcount: %d | departments: %d -->" % (heads, depts),
        deny)
    set_detail(lines, rendered, set(report["quarantined"]), report)
    return nl.join(lines), report



def print_report(rel_chart, version, harness, today, rep, problems):
    """The source's report (824-856). ORPHAN is the source's reports-to orphan, which stays
    empty unless a handbook states that field; a chain disagreement is a `findings` kind,
    not this counter."""
    trans = ("indexed by %s, now %s" % (rep["prior"], version)
             if rep["prior"] and rep["prior"] != version
             else "unchanged at %s" % version if rep["prior"] else "no prior stamp")
    print("org_chart - %s  ·  owf-version %s (%s)" % (rel_chart, version, trans))
    print("  header      Generated %s · harness opencode %s · headcount %d · "
          "departments %d" % (today, harness or "(version unread)",
                              rep["headcount"], rep["departments"]))
    print("  deny        %s" % rep["deny"])
    for name in rep["new"]:
        print("  + NEW       %s  agent file with no detail block" % name)
    for name in rep["ghost"]:
        print("  - GHOST     %s  detail block dropped: no agent file on disk" % name)
    for name in rep["updated"]:
        print("  ~ UPDATED   %s" % name)
    print("  = UNCHANGED %d" % len(rep["unchanged"]))
    for name in rep["duplicate"]:
        print("  ! DUPLICATE %s  a second `### @agent-%s` block, left as it is"
              % (name, name))
    for name in rep["drift"]:
        print("  ! CONTRACT-DRIFT %s  queue a `review`" % name)
    for name, boss in rep["orphans"]:
        print("  ! ORPHAN    %s  reports-to `%s` names nobody on disk; counted under the "
              "entry" % (name, _clean(boss, 60)))
    rel = rep["release"]
    print("  release     " + " · ".join(
        "%s %d" % (state, len(rel.get(state, [])))
        for state in ("PASS", "NOT-RELEASED", "UNRELEASED", "NOT-PROBED", "ADOPTED")))
    for state in ("NOT-RELEASED", "UNRELEASED", "NOT-PROBED"):
        if rel.get(state):
            print("      %s: %s" % (state, ", ".join(rel[state])))
    for problem in problems:
        print("  ! %s" % problem)
    if rep["unwritten"]:
        print("  ROLE-UNWRITTEN %d: %s - write each block's `- Role:` line; a re-run "
              "keeps what is written there"
              % (len(rep["unwritten"]), ", ".join(rep["unwritten"])))


# -- the run ------------------------------------------------------------------

def audit_text(root, text, problems=None):
    """`transform` a chart the audit has just rendered, so `owf audit --execute` writes the
    detail block in the same command that creates the chart.

    Before this, the render and the detail pass were two commands (`owf audit --execute`
    then `owf chart --execute`), so an audit-written chart carried no `- Release:` line at
    all and the release half was reachable only if a person knew to run the second one.
    """
    return transform(text, root, chart_module.today(), harness_version(None),
                     chart_module.project_version(),
                     problems if problems is not None else [])


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Read, validate and rewrite the org chart's header and detail blocks "
                    "from disk.")
    parser.add_argument("--root",
                        default=os.environ.get("OWF_PROJECT_DIR") or os.getcwd())
    parser.add_argument("--execute", action="store_true",
                        help="write the chart (default: report only)")
    parser.add_argument("--date", help="the Generated: date, YYYY-MM-DD (default: today)")
    parser.add_argument("--harness", help="the harness version (default: OWF_HARNESS "
                                          "or `opencode --version`)")
    args = parser.parse_args(argv)
    root = os.path.abspath(args.root)
    if not os.path.isdir(os.path.join(root, ".opencode")):
        sys.stderr.write("org_chart: no .opencode/ under %s; nothing written\n" % root)
        return 2
    today = args.date or chart_module.today()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", today):
        sys.stderr.write("org_chart: --date %r is not YYYY-MM-DD\n" % args.date)
        return 2
    if args.harness and not HARNESS_RX.match(args.harness):
        sys.stderr.write("org_chart: --harness %r is not a version\n" % args.harness)
        return 2
    version = chart_module.project_version()
    chart = os.path.join(root, CHART)
    if not os.path.lexists(chart):
        sys.stderr.write("org_chart: no %s; run `owf audit --execute` first\n" % CHART)
        return 2
    if not _inside(root, chart):
        sys.stderr.write("org_chart: %s resolves outside the project root; nothing "
                         "written\n" % CHART)
        return 2
    text = _text(chart)
    if text is None:
        sys.stderr.write("org_chart: %s could not be read as UTF-8; nothing written\n"
                         % CHART)
        return 2
    if not is_chart(text):
        sys.stderr.write("org_chart: %s does not read as an org chart (no `# Org Chart` "
                         "heading, or no line opening with the chain-of-command "
                         "sentence); nothing written\n" % CHART)
        return 2
    harness = harness_version(args.harness)
    problems = []
    new, rep = transform(text, root, today, harness, version, problems)
    print_report(CHART, version, harness, today, rep, problems)
    if new == text:
        print("  unchanged   %s" % CHART)
    elif not args.execute:
        print("  would write %s (run with --execute)" % CHART)
    else:
        record = chart_module.load_record(root)
        outcome = chart_module.write_owned(root, CHART, new, record)
        if outcome in ("conflict", "refused"):
            sys.stderr.write("org_chart: %s was hand-edited or is outside .opencode/; "
                             "nothing was overwritten\n" % CHART)
            return 2
        chart_module.save_record(root, record)
        back = _text(chart)
        again, _report = transform(back or "", root, today, harness, version, [])
        if back != new or again != back:
            sys.stderr.write("org_chart: READ-BACK FAILED - %s does not hold what was "
                             "written, or a second pass would change it\n" % CHART)
            return 2
        print("  wrote       %s (read back and re-derived: no change)" % CHART)
    owed = (rep["unwritten"] or rep["quarantined"] or rep["duplicate"] or problems)
    return 1 if owed else 0


if __name__ == "__main__":
    sys.exit(main())
