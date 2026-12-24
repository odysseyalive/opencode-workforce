#!/usr/bin/env python3
r"""stamp - the contract stamp, the release state, and the version migration.

    owf stamp [--root DIR] [--agent NAME] [--execute]
    owf stamp --execute --restamp --authority <AMD record | audit run dir>
    owf stamp --versions [--agent NAME] [--execute]
    owf stamp --amended <AMD record> --agent NAME [--execute]
    owf stamp --released <probe report> --agent NAME [--execute]

Ported from `workforce/bin/wf-stamp` (2,997 lines, wave 4). The source's defect, kept
word for word: `contract-stamp` had six readers and none. `org index`, `verify`,
`review`, `checksums`, `amend` and `handbook` each recomputed it, the template shipped a
placeholder, and nothing ever wrote a real one, so CONTRACT-DRIFT (the state that says an
employee's contract moved underneath its evals) was unreachable on every org the product
built. MEASURED 2026-09-05 on playwright-mcp: five of six live employees carried the
literal string `(set at registration)` and the sixth carried no stamp line at all.

WHAT THIS OWNS

  the stamp line      `<!-- contract-stamp: sha256:<hex> -->`, hashed over the normalized
                      `## Procedure` + `## Verification` and the bytes of every script a
                      declared `Check:`/`Negative:` runs. `classify` reports the state of
                      one handbook; `write_stamp` sets the line and never invents a value.
  the ledger          `.opencode/workforce/stamp-ledger.jsonl`, append-only, one JSON
                      object per line. Every write below appends what it replaced and the
                      authority it acted under. `prior_stamp_evidence` reads it, and git
                      HEAD's copy, to tell a never-stamped handbook from one whose stamp
                      line was deleted after its Procedure changed.
  the release state   `release_state` is the `amended` record with no `released` record
                      after it; `--amended` and `--released` write those two events.
  the audit gate      `audit_gate` / `audit_hold`: an audit's authority stamps only text a
                      probe of its own run passed, or a handbook marked DEGRADED for that
                      run. `held_class` names the `held:*` class a run left a handbook in,
                      and rule 5 (two consecutive amendments failing on one section) is
                      reported from the same ledger.
  staged paths        `.opencode/workforce/staging/agents/<name>.md` first, the older
                      `staging/<name>/HANDBOOK.md` second (`staged_paths`), and
                      `select_targets` resolves a name that is not registered yet to its
                      draft, which is where `owf hire` T1 stamps it.
  --versions          `workforce-version:` to the installed release and `handbook-version:`
                      + 1, inside the ORG-RECORD block only, on every handbook stamped
                      older. A handbook AHEAD of the installed release is refused: this
                      install is older than the one that wrote it.

THE RULE THAT MUST NOT BE SOFTENED. Mismatch is flagged and never silently repaired
(`checksums.md` section On mismatch): a differing stamp is either an amendment that did
not restamp or an edit nobody authorized, and the hash cannot tell them apart. So the
default refuses to overwrite, `--restamp` is the separate gesture, and it needs an
authority: an `AMD-*.md` record under `.opencode/workforce/personnel/` that names the
handbook, or an audit run directory under `.opencode/workforce/work/audit-*` whose Step
0.2 backup shows the run moved the file (`contract_was_clean`, `moved_since_backup`).
Writing a FIRST stamp over a placeholder or an absent line is not a repair, so it happens
under plain `--execute`.

ADAPTATIONS, each with the source it replaces

  1. THE TREE. `.claude/agents` becomes `.opencode/agents`, `.claude/workforce` becomes
     `.opencode/workforce` (`owf/audit/lint.AGENTS`, `owf/audit/org_chart.py:116-119`).
  2. THE GOVERNING MARKER. The source's discriminator is the ORG-RECORD block. This
     port's handbooks carry none (`owf/references/handbook.md:30`), so `governed()` also
     accepts the frontmatter line `mode: subagent` that `owf hire` writes, the same
     adaptation `owf/audit/checkrun.py:54-56` makes. An ORG-RECORD still governs when
     present, so a source-shaped handbook is read unchanged.
  3. THE STAMP SITE. `write_stamp` keeps the source's two anchors (after
     `owns-records:`, else before `ORG-RECORD END`) and takes an optional `site`
     callable. The port template has neither anchor, so a live port handbook returns
     None and the caller must refuse rather than place a stamp outside a machine-owned
     block. Choosing a site is GAP 1.
  4. THE LEDGER'S `argv`. The source read `sys.argv` inside `ledger_append`; a library
     must not, so the argv is a parameter (`argv=None`).
  5. THE VERSION SOURCE. `wf-conform.installed_version()` becomes
     `owf/audit/chart.project_version()` (the source's own `wf-org-chart` makes the same
     substitution, `owf/audit/org_chart.py` adaptation 8).
  6. THE BACKUP DIRECTORY. `.claude-backups` becomes `.opencode-backups`, the port's
     root marker. No ported surface writes that directory yet (GAP 5).
  7. TIME PARSING. `datetime.fromisoformat` is Python 3.7+; `when()` parses the same ISO
     forms with a regex and `calendar.timegm`, so the module holds the 3.6 floor.
  8. THE HAND-BUILT RECORD IS REFUSED BEFORE THE WRITE. The source reached a missing
     `ORG-RECORD END` only after printing "would version"; `version_row` decides it up
     front and `stamp_versions` refuses the same way, with the source's own message.
  9. A FAILED WRITE IS COUNTED, NOT RAISED. The source let `open(path, "w")` raise out of
     the report loop. Handbook writes here go through
     `owf/audit/ledger.atomic_write` and an OSError is reported as UNREADABLE.

GAPS - inputs this port does not fake, each taking a parameter instead

  G1. THE STAMP SITE. See adaptation 3. No port handbook carries an ORG-RECORD block, so
      `write_stamp` finds no site and `stamp_contracts` counts the write as an
      unplaceable stamp. The integrating change picks the site (an ORG-RECORD block, or a
      machine-owned line after the frontmatter) and passes it as `write_stamp(site=...)`.
  G2. THE PROBE VERDICT READER. `verdicts`, `outputs` and `open_edges` are parameters of
      `audit_gate`, `audit_hold` and `stamp_contracts`. The source collected them with
      `wf-org-chart.collect_verdicts` over one run: closed `.spawn` edges, the run's
      `probe-verdicts` tables, a `--released` report under the run, and EMP Release
      Record lines. One of those four now has a writer: `owf hire --probe --record`
      files the run's `probe-verdicts.tsv` through `owf/audit/verdicts.py` (2026-12-12).
      Both remaining writers landed 2026-12-12: `owf hire --probe --record` writes the
      `.spawn` edge (`owf/audit/verdicts.py::write_probe`), and this module's `--released`
      records its event through `owf/audit/release.py::release_owner`. A record's shape is
      `{"verdict", "lo", "hi", "date", "where", "open"}`; with no verdicts supplied
      every handbook the run moved is held `held:pending`, which is the safe direction.
  G3. THE RELEASE INDEX FOR RULE 5. `rule5_reason` needs every run's verdicts, not one
      run's. The source cached `wf-org-chart.collect_verdicts` over every run
      (`all_run_verdicts`); here the corpus is the `corpus` parameter of `audit_gate`,
      shaped `{name: [evidence record]}`. None means rule 5 is NOT APPLIED, and that is
      declared in the gate's return value rather than passed silently.
  G4. THE EMP RELEASE RECORD. `is_degraded` reads the DEGRADED mark from the handbook
      and from `EMP-*.md` under `personnel/`. The EMP file's own grammar
      (`wf-org-chart.EMP_RX`, `EMP_TABLE_RX`) is copied here only as the name matcher and
      a whole-text search, because no ported surface writes an EMP Release Record; the
      caller may supply `emp_texts` as `[(basename, text)]` and the directory read is
      used otherwise.
  G5. THE STEP 0.2 BACKUP. `run_backup` and `backup_bytes` are ported (`zipfile`, stdlib),
      but no ported surface writes `.opencode-backups/pre-audit-<run>.zip` or
      `claude-workforce-pre-<UTC>.zip`, because the backup step is a procedure
      (`procedures/backup.md`) this port has not carried. `--restamp` under an audit run
      with no archive is refused, exactly as in the source.
  G6. THE PROBE EDGE OWNERSHIP CHECK FOR `--released`. Ported 2026-12-12 at
      `owf/audit/release.py::release_owner` (source 2809-2849), over the same edge readers
      the chart uses, and `main()` supplies it. A handbook still cannot REACH a release on
      this tree: `--released` only ends an amendment, and no port handbook carries the
      ORG-RECORD block `--amended` stamps (G1), so the event writer is proven by test and
      not yet by a live amendment.
  G7. THE `.directives.sha` HALF, `--floor`, AND THE MIRROR/PIN PASSES ARE NOT PORTED.
      They stamp other artifacts with different mismatch consequences, the source keeps
      them as separate gestures for that reason, and their readers
      (`wf-protect-directives`, `wf-conform`, `wf-census.sacred_scope`) are not all here.
      `owf/audit/checksums.py` is this port's provenance reader; the sidecar generator
      remains unported.
  G8. NOT WIRED INTO THE CLI. `bin/owf` is outside this task's file set, so `main(argv)`
      is a module entry point until `owf/audit/cli.py` gains the subcommand.

Exit codes: 0 clean; 1 something was refused, unreadable, or written with a failed
read-back; 2 refused before any write (no agents tree, an authority that resolves to
neither an AMD record nor an audit run, a report outside a run directory, a missing
argument).

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import argparse
import calendar
import errno
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import zipfile

from owf.audit import chart as chart_module
from owf.audit import ledger as ledger_module
from owf.audit import survey as survey_module

# ── paths ────────────────────────────────────────────────────────────────────────
AGENTS = os.path.join(".opencode", "agents")
WORKFORCE = os.path.join(".opencode", "workforce")
STAGING = os.path.join(WORKFORCE, "staging")
PERSONNEL = os.path.join(WORKFORCE, "personnel")
WORK = os.path.join(WORKFORCE, "work")
LEDGER_REL = os.path.join(WORKFORCE, "stamp-ledger.jsonl")
BACKUPS_REL = ".opencode-backups"

# ── the contract-stamp grammar ───────────────────────────────────────────────────
# CANONICAL GRAMMAR, COPIED VERBATIM FROM `wf-conform` IN THE SOURCE, NOT IMPORTED:
# `checksums.md` rule 1, two readers of one artifact must share one grammar and one
# normalization or they cannot both be right.
ORG_RECORD_RX = re.compile(r"^[ \t]*<!--\s*ORG-RECORD\s+START\b", re.I | re.M)
ORG_RECORD_END_RX = re.compile(r"^[ \t]*<!--\s*ORG-RECORD\s+END\b.*$", re.I | re.M)
TIER_RX = re.compile(r"tier:\s*(\d)")
# The field, and every spelling of it on disk: a real digest, the shipped template
# placeholder, and the `(set at registration)` form real orgs carry. Readers are liberal
# (`checksums.md` rule 1): this matches the LINE, the value is classified afterwards.
STAMP_LINE_RX = re.compile(r"^[ \t]*<!--\s*contract-stamp:\s*(.*?)\s*-->[ \t]*$", re.M)
DIGEST_RX = re.compile(r"^sha256:([0-9a-f]{64})$")
# Anchored on the line the stamp belongs after, so a first stamp lands where the template
# puts it rather than at the top or bottom of the block.
OWNS_RECORDS_RX = re.compile(r"^[ \t]*<!--\s*owns-records:.*-->[ \t]*$", re.M)

# This port's second governing marker (adaptation 2), the same line checkrun reads.
GOVERNED_RX = re.compile(r"^[ \t]*mode:[ \t]*subagent[ \t]*$", re.I | re.M)

NAME_RX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

# The states `classify` may return, in the source's words. STAMP-REMOVED is derived by
# `stamp_contracts` from an UNSTAMPED registered handbook that the ledger or git HEAD
# shows was stamped before; it is a value of the REPORT, not of `classify`.
STATES = ("NO-RECORD", "N/A", "NO-SECTIONS", "UNSTAMPED", "OK", "PRE-FOLD", "MISMATCH")
STAMP_REMOVED = "STAMP-REMOVED"

# ── the version fields ───────────────────────────────────────────────────────────
# `procedures/audit/step-5d-doctrine-refresh.md` Step 5d item 3: "Set `workforce-version:`
# to the installed version, bump `handbook-version:`". Both fields live on the ORG-RECORD
# `hired:` line (`handbook-templates.md`) and are read nowhere else.
WV_RX = re.compile(r"(workforce-version:[ \t]*)(\d+(?:\.\d+)*)")
HV_RX = re.compile(r"(handbook-version:[ \t]*)(\d+)")
HIRED_LINE_RX = re.compile(r"^([ \t]*<!--[^\n]*?\bhired:[^\n]*?)([ \t]*-->[ \t]*)$", re.M)
VERSION_STATES = ("adopted", "failed", "current", "newer", "owed")

CONTRACT_EVENTS = ("stamped", "upgraded", "restamped")

# The DEGRADED mark the Off-the-Street Release Gate writes on a handbook no probe could
# reach. It is the one UNRELEASED state an audit's authority may still stamp. THE MARK
# NAMES ITS RUN: a mark from an earlier run proved only that THAT run could not spawn, and
# honouring it let a later run that could spawn stamp text no probe of its own passed.
DEGRADED_MARK = "not probed (spawning unavailable)"

# A verdict names its section as `FAIL: ## <Heading>: <why>` and only that form names one.
VERDICT_SECTION_RX = re.compile(r"^(?:FAIL|AMBIGUOUS):[ \t]*##[ \t]+(.+?):[ \t]+\S")
FAILED_RX = re.compile(r"^(?:FAIL|AMBIGUOUS)\b")
KNOWN_VERDICT_RX = re.compile(r"^(FAIL|AMBIGUOUS|UNAVAILABLE)\b")

ORG_TRIGGER_RX = re.compile(r"^\*\*Trigger:\*\*.*\bsplit-proposal\b", re.M)
ORG_AFFECTS_RX = re.compile(r"^\*\*Affects:\*\*(.*)$", re.M)
ORG_STATUS_RX = re.compile(r"^\*\*Status:\*\*\s*([A-Za-z-]+)", re.M)
ORG_LIVE_STATUSES = ("proposed", "ratified")
ORG_CLOSED_STATUSES = ("applied", "declined", "reverted")
ORG_CLOSED_RX = re.compile(r"^\*\*Closed:\*\*\s*(\S+)", re.M)
# A pasted non-breaking space after the verdict must not retry the line at every
# character (the source measured 100,000 spaces at 72 seconds); the verdict ends on its
# last character that is not a space or a tab.
REPROBE_LINE_RX = re.compile(
    r"^Cold-executor probe re-run:[ \t]*"
    r"((?:PASS|FAIL|AMBIGUOUS|UNAVAILABLE)(?![/A-Za-z])(?:[^\n]*[^ \t\n])?)[ \t]*$",
    re.M)

HELD_CLASSES = ("held:HELD", "held:UNAVAILABLE", "held:pending")

# EMP file names. The source imported `wf-org-chart.EMP_RX`; the name segment is matched
# exactly so `EMP-...-my-tool.md` never excuses `tool`.
EMP_RX = re.compile(r"^EMP-(?:\d{4}-\d{2}-\d{2}-)?(.+)\.md$")

# Audit run ids and the archives a run's Step 0.2 takes.
RUN_DATE_RX = re.compile(r"(?<!\d)(\d{4})(\d{2})(\d{2})(?:T(\d{6}|\d{4})Z?)?(?!\d)")
BACKUP_RX = re.compile(r"^claude-workforce-pre-(\d{8}T\d{6}Z)\.zip$")
TS_RX = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})"
    r"(?:T(\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?(Z|[+-]\d{2}:\d{2})?)?$")
DAY = 86400
SLACK = 14 * 3600   # a bare date is a local day somewhere between UTC-12 and UTC+14


# ── small readers ────────────────────────────────────────────────────────────────
def read(path):
    """A file's text, or "" when it cannot be read. A diagnostic must not die on the
    input it exists to diagnose."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()
    except (IOError, OSError, UnicodeDecodeError):
        return ""


def _rel(root, path):
    return os.path.relpath(path, root).replace(os.sep, "/")


def normalize(text):
    """Trailing whitespace and final newline. Same rule every reader here applies."""
    return "\n".join(line.rstrip() for line in text.strip().splitlines())


def section(body, heading):
    """Text under a HEADING, line-anchored, never a bare substring search.

    Copied from `wf-conform` in the source, whose docstring records why: splitting on the
    first occurrence anywhere hands back the tail of the PREVIOUS section when the heading
    is also mentioned in prose, and a non-empty wrong segment passes every emptiness
    check. Returns None when the heading is absent, distinct from an empty section.
    """
    match = re.search(r"^" + re.escape(heading) + r"[ \t]*[^\n]*$(.*?)(?=^## |\Z)",
                      body, re.S | re.M)
    return match.group(1) if match else None


def governed(body):
    """Whether workforce owns this handbook's machine fields (adaptation 2).

    The source's first test is the ORG-RECORD marker, the same discriminator `wf-conform`
    uses: an adopted agent was censused into the chart with zero bytes changed
    (`conversion-taxonomy.md` ADOPT), and stamping one would write workforce's field into
    a file workforce does not own. This port's handbooks carry `mode: subagent` instead.
    """
    return bool(ORG_RECORD_RX.search(body) or GOVERNED_RX.search(body))


# ── the contract digest and the stamp line ───────────────────────────────────────
def declared_scripts(body, root, checkrun=None, resolver=None):
    """[(project-relative path, sha256 of its bytes or None if absent)] for every script a
    declared `Check:` or `Negative:` in `## Verification` runs, sorted and deduplicated.

    THE CHECK IS WHAT THE SCRIPT DOES, NOT WHAT THE BULLET SAYS (apps-odyssey-alive
    DEF-Q-22): a byte-density split moved long check commands into script files and left
    each bullet reading `bash <script>`, so an edit inside a script changed what the check
    does and a stamp that hashed only the bullet text could not see it.

    WHICH BULLETS AND WHICH SCRIPT ARE `wf-checkrun`'S ANSWER, imported rather than
    restated: the same masking (a `Check:` shown inside a fence or comment is not
    declared), the same section locator, and the same resolver that unwraps `bash <path>`
    and calls an inline `bash -c` or a bare PATH name undecidable. `checkrun` and
    `resolver` are parameters only so a test needs neither the module nor a census. Only
    a script INSIDE the project is folded: a path under an install or `$HOME` differs per
    machine and is not this handbook's contract. A declared script not on disk is folded
    as absent, so deleting it is drift too.
    """
    if root is None:
        return []
    if checkrun is None:
        from owf.audit import checkrun
    masked, _ambiguous = checkrun.mask_regions(body)
    span = checkrun.section_span(masked)
    if not isinstance(span, tuple):
        return []
    declared = masked[span[0]:span[1]]
    cmds = checkrun.CHECK_RX.findall(declared) + checkrun.NEGATIVE_RX.findall(declared)
    if not cmds:
        return []
    if resolver is None:
        from owf.audit.census import Census
        resolver = Census(root)
    real_root = os.path.realpath(root)
    out = {}
    for cmd in cmds:
        script, exists = resolver.resolve_hook_command(cmd)
        if script is None:
            continue
        real = os.path.realpath(script)
        if not real.startswith(real_root + os.sep):
            continue
        rel = os.path.relpath(real, real_root).replace(os.sep, "/")
        sha = None
        if exists and os.path.isfile(real):
            try:
                with open(real, "rb") as handle:
                    sha = hashlib.sha256(handle.read()).hexdigest()
            except OSError:
                sha = None
        out[rel] = sha
    return sorted(out.items())


def contract_digest(body, root=None, scripts=None):
    """sha256 over the normalized `## Procedure` + `## Verification`, plus the bytes of
    every script a declared check in `## Verification` runs (`declared_scripts`).

    Returns None when either section is absent: a handbook missing one has no contract to
    stamp, and `wf-conform` owns that verdict. The two normalized sections are joined by a
    single newline so that moving a line from the end of one to the start of the other
    CHANGES the digest; concatenating them bare would make that edit invisible, and it is
    exactly the kind of edit a drift check exists for.

    A HANDBOOK THAT CALLS NO SCRIPT HASHES EXACTLY AS IT DID BEFORE SCRIPTS WERE FOLDED:
    each script adds one line, `script:<path>:<sha256 or ABSENT>`. `root=None` gives the
    pre-fold text-only digest, which `classify` uses to recognise an older stamp.
    """
    proc, ver = section(body, "## Procedure"), section(body, "## Verification")
    if proc is None or ver is None:
        return None
    payload = normalize(proc) + "\n" + normalize(ver)
    if scripts is None:
        scripts = declared_scripts(body, root)
    for rel, sha in scripts:
        payload += "\nscript:%s:%s" % (rel, sha or "ABSENT")
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def classify(body, root=None):
    """(state, recomputed, recorded) for one handbook body.

    States, all in STATES: NO-RECORD (not governed), N/A (a delegating tier, which
    correctly has no procedure contract), NO-SECTIONS, UNSTAMPED (placeholder or no line
    at all), OK, PRE-FOLD, MISMATCH.

    PRE-FOLD is a stamp an older release wrote over the text alone, on a handbook whose
    checks run scripts. Its text still matches, so nothing a reader could compare has
    moved; calling it MISMATCH would raise CONTRACT-DRIFT across every such handbook the
    day this release installs. It is written under plain `--execute`, like a first stamp:
    the script half never had a prior claim. The cost is stated, not hidden: an edit made
    to a script before its first folded stamp cannot be detected.
    """
    if not governed(body):
        return "NO-RECORD", None, None
    scripts = declared_scripts(body, root)
    want = contract_digest(body, root, scripts)
    if want is None:
        # A DELEGATING TIER HAS NOTHING TO HASH, AND THAT IS THE DESIGN, NOT A DEFECT.
        # `handbook-templates.md` section Lead: `tier: 2` carries no `## Procedure`, and
        # `wf-conform` exempts the section for tier 1 and 2 for the same reason. Reporting
        # those as NO-SECTIONS made INV-STAMP read "no-sections 3", three alarms for three
        # correct handbooks. No hash pair is invented for a Lead.
        match = TIER_RX.search(body)
        if match and match.group(1) in ("1", "2"):
            return "N/A", None, None
        return "NO-SECTIONS", None, None
    match = STAMP_LINE_RX.search(body)
    if match is None:
        return "UNSTAMPED", want, None          # a handbook with no line at all
    recorded = match.group(1)
    hit = DIGEST_RX.match(recorded)
    if not hit:
        return "UNSTAMPED", want, recorded      # the placeholder, or any non-digest
    if hit.group(1) == want:
        return "OK", want, recorded
    if scripts and hit.group(1) == contract_digest(body, None, []):
        return "PRE-FOLD", want, recorded
    return "MISMATCH", want, recorded


def write_stamp(body, digest, site=None):
    """The body with the stamp line set to `digest`, or None if it cannot be placed.

    Replaces the line in place when one exists. When none does, inserts it where the
    template puts it: after `owns-records:`, else immediately before `ORG-RECORD END`, so
    a handbook that never had the line ends up shaped like one that did. The line is
    NEVER written outside the machine-owned block: the block is what marks the fields as
    safe to replace.

    `site` is adaptation 3's hook: a callable `(body, line)` returning the new body, for
    the tree this module's anchors do not fit. It is called only when neither anchor is
    present, and its absence from the default is GAP 1.
    """
    line = "<!-- contract-stamp: sha256:%s -->" % digest
    if STAMP_LINE_RX.search(body):
        return STAMP_LINE_RX.sub(lambda _m: line, body, count=1)
    anchor = OWNS_RECORDS_RX.search(body)
    if anchor:
        return body[:anchor.end()] + "\n" + line + body[anchor.end():]
    end = ORG_RECORD_END_RX.search(body)
    if end:
        return body[:end.start()] + line + "\n" + body[end.start():]
    if site is not None:
        return site(body, line)
    return None


# ── which handbooks a run touches ────────────────────────────────────────────────
def staged_paths(root, name):
    """Every place a staged draft of `name` may be, canonical first.

    `staging/agents/<name>.md` is where `hire.md` T1 writes and what `wf-conform` pairs
    against the registered file. `staging/<name>/HANDBOOK.md` is the layout the source
    alone used to read (odyssey-alive PL-U3); older orgs still carry it, so both are read.
    """
    base = os.path.join(root, STAGING)
    return [os.path.join(base, "agents", name + ".md"),
            os.path.join(base, name, "HANDBOOK.md")]


def select_targets(root, names):
    """([(name, path, kind)], [unresolved names]). `kind` is `registered` or `staged`.

    No `--agent`: every `.opencode/agents/*.md`. With it: only those names, the
    per-handbook target the hire carve-out needed (odyssey-alive PL-U2), so stamping a
    new hire no longer also upgrades every PRE-FOLD stamp in the tree. A named handbook
    that is not registered yet is looked for as its staged draft, which is where T1
    stamps it (PL-U3). A name carrying a path separator is refused rather than joined.
    """
    agents = os.path.join(root, AGENTS)
    if not names:
        shipped = survey_module.shipped_files(root)
        return [(os.path.basename(p)[:-3], p, "registered")
                for p in sorted(glob.glob(os.path.join(agents, "*.md")))
                if os.path.relpath(p, root).replace(os.sep, "/") not in shipped], []
    out, unresolved = [], []
    for raw in names:
        name = raw[:-3] if raw.endswith(".md") else raw
        if not NAME_RX.match(name):
            unresolved.append(raw)
            continue
        registered = os.path.join(agents, name + ".md")
        if os.path.isfile(registered):
            out.append((name, registered, "registered"))
            continue
        staged = [p for p in staged_paths(root, name) if os.path.isfile(p)]
        if staged:
            out.append((name, staged[0], "staged"))
        else:
            unresolved.append(raw)
    return out, unresolved


# ── the ledger ───────────────────────────────────────────────────────────────────
def ledger_read(root):
    """([record], unreadable line count). Readers are liberal: a line that does not parse
    is counted and reported, never taken as evidence of anything."""
    out, bad = [], 0
    try:
        with open(os.path.join(root, LEDGER_REL), "r", encoding="utf-8") as handle:
            body = handle.read()
    except FileNotFoundError:
        return out, 0
    except (OSError, UnicodeDecodeError):
        return out, 1
    for line in body.splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if isinstance(rec, dict) and rec.get("event") and rec.get("file"):
            out.append(rec)
        else:
            bad += 1
    return out, bad


def ledger_append(root, records, argv=None):
    """Append `records`, then read the file back. Raises OSError when refused or when the
    file does not end with exactly what was appended (`checksums.md` rule 2).

    Refused when the ledger resolves outside the project: a symlinked
    `.opencode/workforce` must not carry this project's record into somebody else's tree.
    The argv is a parameter (adaptation 4), not `sys.argv`.
    """
    if not records:
        return
    path = os.path.join(root, LEDGER_REL)
    if not ledger_module.inside_root(root, path):
        raise OSError(errno.EPERM,
                      "resolves outside the project root; nothing is written there", path)
    at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    argv = list(sys.argv[1:] if argv is None else argv)
    blob = ""
    for rec in records:
        record = {"at": at}
        record.update(rec)
        record["argv"] = argv
        blob += json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        with open(path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            if handle.tell():
                handle.seek(-1, os.SEEK_END)
                if handle.read(1) != b"\n":
                    blob = "\n" + blob
    except FileNotFoundError:
        pass
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(blob)
        handle.flush()
        os.fsync(handle.fileno())
    if not read(path).endswith(blob):
        raise OSError(0, "read back a ledger that does not end with the lines appended", path)


def git_head_stamp(root, path):
    """The real digest git HEAD's copy of `path` carries, or None.

    None on every failure: not a repository, the file untracked or ignored, no `git`. An
    absent answer is never read as "never stamped", only as no evidence from git.
    """
    try:
        result = subprocess.run(
            ["git", "-C", root, "show", "HEAD:./" + _rel(root, path)],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    match = STAMP_LINE_RX.search(result.stdout.decode("utf-8", "replace"))
    return match.group(1) if match and DIGEST_RX.match(match.group(1)) else None


def prior_stamp_evidence(root, path, ledger):
    """Why an UNSTAMPED registered handbook is known to have been stamped before, or None.

    THE DISTINCTION odyssey-alive PL-U1 found missing. A never-stamped handbook and one
    whose stamp line was deleted after its `## Procedure` changed both classify UNSTAMPED,
    and plain `--execute` stamped the second as a first stamp, which erases the only
    evidence that the contract moved. Two records can say a stamp existed: this script's
    own ledger, and the committed copy in git HEAD. Either one is enough. Staged drafts
    are never asked: a draft being written at T1 is new by definition.
    """
    rel = _rel(root, path)
    for rec in reversed(ledger):
        if rec.get("file") == rel and rec.get("event") in CONTRACT_EVENTS:
            return ("%s records `%s` %s... at %s"
                    % (LEDGER_REL.replace(os.sep, "/"), rec["event"],
                       str(rec.get("to", ""))[:19], rec.get("at", "?")))
    head = git_head_stamp(root, path)
    if head:
        return "git HEAD carries %s..." % head[:19]
    return None


# ── time, run ids and the Step 0.2 backup ────────────────────────────────────────
def _epoch(y, mo, d, hh=0, mi=0, ss=0):
    return calendar.timegm((int(y), int(mo), int(d), int(hh), int(mi), int(ss), 0, 0, 0))


def when(text):
    """`(lo, hi, date)` in epoch seconds for an ISO date or date-time, or None.

    `datetime.fromisoformat` is Python 3.7+, so the same forms are parsed here with a
    regex and `calendar.timegm` (adaptation 7). A bare date spans a local day somewhere
    between UTC-12 and UTC+14, which is what SLACK is for.
    """
    match = TS_RX.match(text or "")
    if not match:
        return None
    y, mo, d, hh, mi, ss, zone = match.groups()
    date = "%s-%s-%s" % (y, mo, d)
    if hh is None:
        base = _epoch(y, mo, d)
        return base - SLACK, base + DAY + SLACK, date
    base = _epoch(y, mo, d, hh, mi, ss or 0)
    if zone and zone != "Z":
        offset = int(zone[1:3]) * 3600 + int(zone[4:6]) * 60
        base -= offset if zone[0] == "+" else -offset
    return base, base, date


def run_start(run_id):
    """`(epoch, date)` the run id encodes, or `(0, None)` when it encodes none.

    Copied from `wf-org-chart._run_start` (source 275-283), which `wf-stamp` imported.
    """
    match = RUN_DATE_RX.search(run_id or "")
    if not match:
        return 0.0, None
    date = "%s-%s-%s" % (match.group(1), match.group(2), match.group(3))
    clock = (match.group(4) or "").ljust(6, "0")
    found = when("%sT%s:%s:%sZ" % (date, clock[:2], clock[2:4], clock[4:6])) \
        if match.group(4) else when(date)
    return found[0], date


def audit_run_start(rel):
    """The epoch the audit run `rel` names began, or None when its id encodes no time."""
    start, _date = run_start(os.path.basename(rel))
    return start or None


def run_backup(root, run_rel):
    """(an open zipfile.ZipFile, project-relative path) for the audit run's Step 0.2
    archive, or (None, the reason there is none).

    The archive is `.opencode-backups/pre-audit-<run-id>.zip` when one names the run, else
    the earliest `claude-workforce-pre-<UTC stamp>.zip` stamped at or after the run began:
    Step 0.2 takes it after the run id is read and before the first write, and a later one
    holds the run's own writes. Only the name's stamp is read, never a file time.
    """
    run = os.path.basename(run_rel)
    start = audit_run_start(run_rel)
    bdir = os.path.join(root, BACKUPS_REL)
    path = os.path.join(bdir, "pre-audit-" + run + ".zip")
    if not os.path.isfile(path):
        found = []
        for cand in glob.glob(os.path.join(bdir, "claude-workforce-pre-*.zip")):
            match = BACKUP_RX.match(os.path.basename(cand))
            stamp = run_start(match.group(1))[0] if match else 0
            if match and stamp >= start:
                found.append((stamp, cand))
        if not found:
            return None, ("no Step 0.2 archive for %s: neither %s/pre-audit-%s.zip nor a "
                          "%s/claude-workforce-pre-<UTC stamp>.zip stamped at or after the "
                          "run began" % (run, BACKUPS_REL, run, BACKUPS_REL))
        path = min(found)[1]
    try:
        return zipfile.ZipFile(path), _rel(root, path)
    except (OSError, zipfile.BadZipFile) as exc:
        return None, "%s is not a readable zip archive (%s)" % (_rel(root, path), exc)


def backup_bytes(archive, rel):
    """("absent" | "present" | "unresolved", bytes or None) for project-relative `rel` in
    the archive. A symlink stored as a link (`zip -y`) is followed inside the archive; one
    that leaves it, or a loop, is `unresolved` and proves nothing."""
    import posixpath
    names = {}
    for name in archive.namelist():
        names[name[2:] if name.startswith("./") else name] = name
    if rel not in names:
        return "absent", None
    for _hop in range(8):
        if rel not in names:
            return "unresolved", None
        info = archive.getinfo(names[rel])
        data = archive.read(info)
        if (info.external_attr >> 16) & 0o170000 != 0o120000:
            return "present", data
        rel = posixpath.normpath(posixpath.join(posixpath.dirname(rel),
                                                data.decode("utf-8", "replace")))
    return "unresolved", None


def contract_was_clean(archive, rel, state, root):
    """(True, "") when the backed-up handbook agreed with its recorded stamp, or the run
    created it, so this run moved it; (False, why) when it was already drifted before."""
    kind, data = backup_bytes(archive, rel)
    if kind == "absent":
        return True, ""
    if kind == "unresolved":
        return False, "its backed-up copy is a link the archive cannot resolve"
    back_state = classify(data.decode("utf-8", "replace"), root)[0]
    if state == STAMP_REMOVED and back_state not in ("OK", "PRE-FOLD"):
        return False, "its backed-up copy already read %s" % back_state
    if state == "MISMATCH" and back_state == "MISMATCH":
        return False, "its backed-up copy already disagreed with its recorded stamp"
    return True, ""


def moved_since_backup(archive, rel, body):
    """True when this run moved `rel`: the archive lacks it, holds a link it cannot
    resolve, or holds other bytes. With no archive at all nothing proves it unmoved, so
    True."""
    if archive is None:
        return True
    kind, data = backup_bytes(archive, rel)
    return kind != "present" or data != body.encode("utf-8")


# ── release state ────────────────────────────────────────────────────────────────
def release_state(ledger, rel):
    """The `amended` record that has no `released` after it, or None."""
    amended = None
    for rec in ledger:
        if rec.get("file") != rel:
            continue
        if rec.get("event") == "amended":
            amended = rec
        elif rec.get("event") == "released":
            amended = None
    return amended


def degraded_mark_rx(run):
    return re.compile(re.escape(DEGRADED_MARK) + r" in run " + re.escape(run)
                      + r"(?![A-Za-z0-9_-])")


def _emp_texts(root, emp_texts):
    if emp_texts is not None:
        return list(emp_texts)
    out = []
    for path in sorted(glob.glob(os.path.join(root, PERSONNEL, "EMP-*.md"))):
        out.append((os.path.basename(path), read(path)))
    return out


def is_degraded(root, name, body, run, emp_texts=None):
    """True when the handbook, or its EMP file's Release Record, carries the DEGRADED mark
    for this `run`. A mark naming another run, or a bare mark, counts for no run."""
    rx = degraded_mark_rx(run)
    if rx.search(body):
        return True
    for basename, text in _emp_texts(root, emp_texts):
        match = EMP_RX.match(basename)
        if not match or match.group(1) != name:
            continue
        if rx.search(text or ""):
            return True
    return False


# ── the run's verdicts, as records a caller supplies (GAP 2) ─────────────────────
# THE THREE VERDICT READERS ARE COPIES FROM `wf-org-chart` (latest_verdicts 526-529,
# `_kind` 509-512, `_at`/`_shown` 515-523), because `owf/audit/org_chart.py` G1 defers
# that half and `wf-stamp` imported them rather than restating them. The RECORDS are
# parameters; the RULES are not invented here. Delete these three and import them from
# org_chart when it grows the release half.
def verdict_kind(verdict):
    if verdict == "PASS":
        return "PASS"
    return "UNAVAILABLE" if (verdict or "").startswith("UNAVAILABLE") else "NOT"


def latest_verdicts(evs):
    """The verdicts nothing supersedes: one supersedes another only when its time starts
    after the other's ends."""
    return [e for e in evs if not any(o["lo"] > e["hi"] for o in evs)]


def _at(ev):
    return "%s (%s)" % (ev.get("date") or "undated", chart_module.cell(ev.get("where"))[:120])


def shown(ev):
    value = chart_module.cell(ev.get("verdict"))[:120]
    if verdict_kind(ev.get("verdict")) == "NOT" and not KNOWN_VERDICT_RX.match(ev.get("verdict") or ""):
        value = "unrecognized verdict `%s`" % value
    return "%s %s" % (value, _at(ev))


def held_class(evs, probe_open=False):
    """The `held:*` class the run's verdicts for one handbook put it in. A probe still out
    is the latest verdict, so it makes the class `held:pending`."""
    if probe_open:
        return "held:pending"
    latest = latest_verdicts(evs) if evs else []
    if latest and set(verdict_kind(e["verdict"]) for e in latest) == set(["UNAVAILABLE"]):
        return "held:UNAVAILABLE"
    if any(FAILED_RX.match(e["verdict"]) for e in latest):
        return "held:HELD"
    return "held:pending"


# ── ORG records: a live split proposal, and rule 5's amendment ledger ────────────
def _org_records(root):
    """[(relative path, text)] for every `ORG-*.md` under the personnel store."""
    out = []
    for path in sorted(glob.glob(os.path.join(root, PERSONNEL, "ORG-*.md"))):
        out.append((_rel(root, path), read(path), path))
    return out


def split_record(root, name):
    """The project-relative ORG record whose Trigger is `split-proposal`, whose Status is
    `proposed` or `ratified`, and whose Affects line names the handbook, or None."""
    token = re.compile(r"(?<![A-Za-z0-9._-])" + re.escape(name) + r"(?![A-Za-z0-9_-])")
    for rel, text, _path in _org_records(root):
        affects = ORG_AFFECTS_RX.search(text)
        status = ORG_STATUS_RX.search(text)
        live = (status.group(1).lower() if status else "proposed") in ORG_LIVE_STATUSES
        if ORG_TRIGGER_RX.search(text) and affects and token.search(affects.group(1)) and live:
            return rel
    return None


def split_closed_at(root, name):
    """(epoch seconds the handbook's latest closed split-proposal ORG record closed, or 0;
    [closed records that carry no readable `**Closed:** <UTC>` line]). Only that line says
    when: a file's mtime resets on a checkout or a copy, so a record without the line does
    not restart the count, and the reason that cites rule 5 names it."""
    token = re.compile(r"(?<![A-Za-z0-9._-])" + re.escape(name) + r"(?![A-Za-z0-9_-])")
    latest, undated = 0.0, []
    for rel, text, _path in _org_records(root):
        affects = ORG_AFFECTS_RX.search(text)
        status = ORG_STATUS_RX.search(text)
        if not (ORG_TRIGGER_RX.search(text) and affects and token.search(affects.group(1))
                and status and status.group(1).lower() in ORG_CLOSED_STATUSES):
            continue
        closed = ORG_CLOSED_RX.search(text)
        found = when(closed.group(1)) if closed else None
        if found:
            latest = max(latest, found[1])
        else:
            undated.append(rel)
    return latest, undated


def verdict_section(verdict):
    """The normalised section a FAIL or AMBIGUOUS verdict names, or None."""
    match = VERDICT_SECTION_RX.match(verdict or "")
    if not match:
        return None
    sec = re.sub(r"[`*\"'\u00a7#]", " ", match.group(1)).strip().lower()
    return re.sub(r"\s+", " ", sec) or None


def same_section(a, b):
    sa, sb = verdict_section(a), verdict_section(b)
    return sa is None or sb is None or sa == sb


def amd_verdicts(root, name, ledger, names, corpus):
    """[(AMD authority, verdict evidence or None)] for the handbook's amendments since its
    latest closed split record, oldest first. `corpus` is every run's verdict records,
    the source's `all_run_verdicts` supplied by the caller (GAP 3)."""
    rel = "%s/%s.md" % (AGENTS.replace(os.sep, "/"), name)
    since, _undated = split_closed_at(root, name)
    amds = []
    for rec in ledger or []:
        if rec.get("event") != "amended" or rec.get("file") != rel:
            continue
        found = when(str(rec.get("at", "")))
        if found and found[0] > since:
            amds.append((found[0], str(rec.get("authority") or "")))
    amds.sort()
    if not amds:
        return []
    evs = [e for e in (corpus or {}).get(name, [])
           if not e.get("open") and "/EMP-" not in e.get("where", "")
           and not e.get("where", "").startswith("work/review-")]
    out = []
    for i, (stamp, auth) in enumerate(amds):
        end = amds[i + 1][0] if i + 1 < len(amds) else float("inf")
        recorded = None
        path = os.path.realpath(os.path.join(root, auth))
        inside = path.startswith(os.path.realpath(root) + os.sep)
        if auth and inside and os.path.isfile(path):
            gate = section(read(path), "## Re-Release Gate") or ""
            found = REPROBE_LINE_RX.search(gate)
            if found:
                verdict = found.group(1).rpartition(" \u2014 ")[0] or found.group(1)
                recorded = {"lo": stamp, "hi": stamp, "verdict": verdict.strip(),
                            "date": None, "where": auth}
        if recorded is None:
            window = sorted((e for e in evs if stamp <= e["lo"] < end),
                            key=lambda e: (e["lo"], e["hi"]))
            settled = [e for e in window if verdict_kind(e["verdict"]) != "UNAVAILABLE"]
            recorded = settled[0] if settled else (window[-1] if window else None)
        out.append((auth, recorded))
    return out


def rule5_reason(root, name, ledger, names, corpus):
    """The reason rule 5 applies, when the handbook's last two amendments both FAILed on
    one section and no live ORG record proposes its split, or None.

    RULE 5 COUNTS AMENDMENTS, NEVER PROBES: each `amended` ledger event is one AMD, and
    each AMD counts once, by its re-probe verdict. The count covers the amendments since
    the handbook's latest closed split-proposal record, so a revert or a decline starts it
    again. Two consecutive AMDs whose verdicts FAIL on one section are rule 5. Verdicts
    come from every run, because one pair can span two audits.
    """
    per = amd_verdicts(root, name, ledger or [], names or set([name]), corpus)
    if len(per) < 2:
        return None
    (a1, e1), (a2, e2) = per[-2:]
    if not (e1 and e2 and FAILED_RX.match(e1["verdict"]) and FAILED_RX.match(e2["verdict"])
            and same_section(e1["verdict"], e2["verdict"])):
        return None
    shown_rows = "; ".join("`%s`: %s" % (a, chart_module.cell(e["verdict"])[:120])
                           for a, e in ((a1, e1), (a2, e2)))
    undated = split_closed_at(root, name)[1]
    note = (" (%s is closed but carries no `**Closed:** <UTC>` line, so it does not "
            "restart the count)" % ", ".join(undated) if undated else "")
    return ("two consecutive amendments' re-probes FAILed on one section (%s), and no ORG "
            "record under %s that is proposed or ratified proposes its split, which the "
            "release gate's rule 5 owes%s"
            % (shown_rows, PERSONNEL.replace(os.sep, "/"), note))


# ── the audit gate ──────────────────────────────────────────────────────────────
def audit_gate(root, name, body, verdicts, outputs, run, open_edges=None, ledger=None,
               names=None, corpus=None):
    """None when an audit's authority may stamp this handbook, else (class, reason).

    An ORG split proposal still `proposed` or `ratified` makes it `stopped`, in any run
    (R136). A probe edge of it still open makes it `held:pending` (R145). Otherwise its
    latest verdicts in this run must all be exactly PASS. With no verdict in this run,
    only a DEGRADED handbook is stamped, and only when no probe of it ran in this run: one
    handbook that could not be probed in a run that could spawn is UNAVAILABLE and held,
    whatever mark it carries.

    `verdicts` (`{name: [record]}`), `outputs` (`{name: [report]}`), `open_edges`
    (`{name: [edge]}`) and `corpus` (`{name: [record]}` over every run) are GAP 2 and GAP
    3: no ported surface writes them. `corpus=None` means rule 5 is NOT APPLIED, and this
    docstring is where that is declared: holding every handbook because the rule's corpus
    is missing would be a false `held:pending`, not a safe gate.
    """
    org = split_record(root, name)
    if org:
        return "stopped", ("%s proposes its split and is not declined, so amending stopped "
                           "under the release gate's rule 5 until the user decides it" % org)
    still_out = (open_edges or {}).get(name)
    if still_out:
        return "held:pending", ("its probe edge %s has no `closed:` line, so its latest "
                                "verdict is not yet read" % still_out[-1])
    evs = (verdicts or {}).get(name) or []
    if not evs:
        ran = (outputs or {}).get(name) or []
        if is_degraded(root, name, body, run) and not ran:
            return None
        return "held:pending", ("no PASS is recorded for it in this run"
                               + (": %s exists and no closed edge or Release Record carries "
                                  "its verdict" % ran[-1] if ran else ""))
    latest = latest_verdicts(evs)
    if set(verdict_kind(e["verdict"]) for e in latest) == set(["PASS"]):
        return None
    shown_rows = "its latest verdict in this run is " + "; ".join(
        shown(e) for e in sorted(latest, key=lambda e: -e["hi"])[:3])
    owed = None
    if corpus is not None:
        owed = rule5_reason(root, name, ledger, names or set([name]), corpus)
    if owed:
        return "held:pending", owed
    return held_class(evs), shown_rows


def audit_hold(root, name, body, rel, ledger, verdicts, outputs, run, open_edges, names=None,
               corpus=None):
    """None, or (class, reason, unreleased record) for a handbook an audit's authority may
    not stamp. ONE ORDER FOR BOTH COMMANDS (R146/R148): `stopped` first, so a
    rule-5-stopped handbook with an `amended` record is never held as UNRELEASED; then an
    `amended` record with no release on a handbook not DEGRADED for this run, in command
    1's UNSTAMPED path exactly as in command 2's MISMATCH path; then the run's verdicts.

    THE RULE-5 TEST RUNS BEFORE THE HELD CLASS (R207): an `amended` record that went
    straight to `held_class` read `held:HELD`, a hold Step 5-STAMP excuses, instead of
    `held:pending`, the wait it does not.
    """
    gate = audit_gate(root, name, body, verdicts, outputs, run, open_edges, ledger, names,
                      corpus)
    if gate and gate[0] == "stopped":
        return gate[0], gate[1], None
    rec = release_state(ledger or [], rel)
    if rec and not is_degraded(root, name, body, run):
        owed = rule5_reason(root, name, ledger, names or set([name]), corpus) \
            if corpus is not None else None
        if owed:
            return "held:pending", owed, rec
        return held_class((verdicts or {}).get(name),
                          bool((open_edges or {}).get(name))), None, rec
    return (gate[0], gate[1], None) if gate else None


# ── authority ───────────────────────────────────────────────────────────────────
def resolve_authority(root, arg):
    """(kind, project-relative path, text) or (None, the reason it was refused, None).

    THE GATE odyssey-alive PL-U4 asked for. `--restamp` erases the evidence a MISMATCH is,
    so it is accepted on exactly the two authorities the procedures name: an `AMD` record
    under the personnel store (`amend.md` Step 7), which then reaches only the handbooks
    it names, or an audit's run directory under `work/audit-*`
    (`procedures/audit/step-5-stamp.md`). An order dispatched by `/org` holds neither, so
    an employee cannot restamp inside one without citing a record a later reader can open.
    """
    if not arg:
        return None, ("no --authority given. --restamp needs the AMD record that authorized "
                      "the amendment, or the audit run directory"), None
    real_root = os.path.realpath(root)
    real = os.path.realpath(arg if os.path.isabs(arg) else os.path.join(root, arg))
    if not real.startswith(real_root + os.sep):
        return None, "--authority %r is not inside %s" % (arg, root), None
    rel = _rel(real_root, real)
    personnel = os.path.join(real_root, PERSONNEL) + os.sep
    work = os.path.join(real_root, WORK)
    base = os.path.basename(real)
    if (real.startswith(personnel) and base.startswith("AMD-") and base.endswith(".md")
            and os.path.isfile(real)):
        try:
            with open(real, "r", encoding="utf-8", errors="replace") as handle:
                return "amd", rel, handle.read()
        except OSError as exc:
            return None, "--authority %s unreadable (%s)" % (rel, exc.strerror), None
    if os.path.dirname(real) == work and base.startswith("audit-") and os.path.isdir(real):
        if not audit_run_start(rel):
            return None, ("--authority %s names no start time. An audit run id is "
                          "`audit-<UTC stamp>` (audit-setup.md Step 0.01), and the stamp is "
                          "how this run's Step 0.2 backup is found" % rel), None
        return "audit", rel, None
    return None, ("--authority %r is neither an AMD-*.md record under %s nor an audit-* run "
                  "directory under %s"
                  % (arg, PERSONNEL.replace(os.sep, "/"), WORK.replace(os.sep, "/"))), None


def authority_covers_path(authority, rel):
    """An audit run covers every file; an AMD record covers the files it names by path."""
    kind, _path, statement = authority
    return kind == "audit" or rel in (statement or "")


def authority_covers(authority, name):
    return authority_covers_path(authority, "%s/%s.md" % (AGENTS.replace(os.sep, "/"), name))


# ── the contract half ───────────────────────────────────────────────────────────
def symlink_census(agents):
    """{basename: resolved target} for every symlinked handbook in the agents directory.

    THE DETECTOR SKILL.md RULE 3 PRESCRIBES AND NOTHING PERFORMED. Python's `open(path,
    "w")` follows a symlink, so it truncates and writes the TARGET and the link survives;
    the destroyer is the rename-in-place family, which replaces the link with a regular
    file even when the pattern matched nothing. Returns a dict rather than a count so a
    RETARGETED link is caught too: a count alone reports that case clean.
    """
    out = {}
    for path in sorted(glob.glob(os.path.join(agents, "*.md"))):
        if os.path.islink(path):
            try:
                out[os.path.basename(path)] = os.path.realpath(path)
            except OSError:
                out[os.path.basename(path)] = "<unresolvable>"
    return out


def report_symlink_drift(before, after):
    """Print INV-SYMLINK and return the rows that regressed. Empty is the good case."""
    lost, retargeted = [], []
    for name, target in before.items():
        if name not in after:
            lost.append((name, target))
        elif after[name] != target:
            retargeted.append((name, target, after[name]))
    print("\nINV-SYMLINK  %d symlinked handbook(s) before | %d after | lost %d | retargeted %d"
          % (len(before), len(after), len(lost), len(retargeted)))
    for name, target in lost:
        sys.stderr.write("  ! LINK LOST    %s  was a symlink to %s; it is a regular file "
                         "now. The registration has stopped tracking the file that owns "
                         "it.\n" % (name, target))
    for name, was, now in retargeted:
        sys.stderr.write("  ! RETARGETED   %s  pointed at %s, now points at %s\n"
                         % (name, was, now))
    return lost + retargeted


def write_handbook(root, path, body):
    """Write the handbook's bytes atomically, through a symlink and never over it.

    The source's `_write_handbook` used `open(path, "w")`, which follows the link (the
    sanctioned form `symlink_census` records the reasoning for) but truncates before it
    writes. `owf/audit/ledger.atomic_write` keeps the link, refuses a path outside the
    root or a second hard link, and leaves the old bytes in place when anything fails
    (adaptation 9).
    """
    ledger_module.atomic_write(root, path, body.encode("utf-8"))


def _all_names(root, targets):
    """The project's whole name set, whatever `--agent` filters (R212). With `--agent
    tool` a set of {tool} read `probe-tool-r2`, the probe of `tool-r2`, as tool's."""
    names = set(t[0] for t in select_targets(root, None)[0])
    names |= set(t[0] for t in targets)
    for path in glob.glob(os.path.join(root, STAGING, "agents", "*.md")):
        names.add(os.path.basename(path)[:-3])
    return names


def stamp_contracts(root, names=None, execute=False, restamp=False, authority_arg=None,
                    verdicts=None, outputs=None, open_edges=None, corpus=None, argv=None,
                    site=None):
    """Report every handbook's stamp state; write a first stamp under `execute`.

    Returns a process exit code. `names` is `--agent` (repeatable); `authority_arg` is
    `--authority`; `verdicts`/`outputs`/`open_edges`/`corpus` are GAP 2 and GAP 3's
    records, supplied by whoever can write them.
    """
    agents = os.path.join(root, AGENTS)
    if not os.path.isdir(agents):
        # NEVER 0 ON AN UNREADABLE TARGET. A validator exiting clean on a tree it could
        # not open reports health it did not measure.
        sys.stderr.write("owf stamp: no %s under %s\n" % (AGENTS, root))
        return 2
    authority = None
    if restamp or authority_arg:
        kind, why, statement = resolve_authority(root, authority_arg)
        if kind is None:
            sys.stderr.write("owf stamp: --restamp REFUSED, nothing written: %s\n" % why)
            return 2
        if not restamp and kind != "audit":
            sys.stderr.write(
                "owf stamp: --authority without --restamp takes only an audit run directory, "
                "which gates the first stamps; %s is an AMD record. Nothing written\n" % why)
            return 2
        authority = (kind, why, statement)
    targets, unresolved = select_targets(root, names)
    if unresolved:
        sys.stderr.write(
            "owf stamp: no registered handbook and no staged draft for %s (looked in %s and "
            "%s)\n" % (", ".join(unresolved), AGENTS,
                       os.path.join(STAGING, "agents").replace(os.sep, "/")))
        return 2
    ledger, bad = ledger_read(root)
    verdicts, outputs, open_edges = verdicts or {}, outputs or {}, open_edges or {}
    archive, where = None, None
    if authority and authority[0] == "audit":
        archive, where = run_backup(root, authority[1])
        if archive is None and not restamp:
            # COMMAND 1 WITH NO BACKUP CANNOT TELL WHAT THE RUN MOVED, so every UNSTAMPED
            # or PRE-FOLD handbook goes through the gate: the safe direction is a stamp
            # withheld.
            print("  ! %s. Every UNSTAMPED or PRE-FOLD handbook is gated as moved by this "
                  "run" % where)
        elif archive is None:
            sys.stderr.write(
                "owf stamp: --restamp REFUSED, nothing written: %s. Without the run's backup "
                "a stamp this run moved cannot be told from drift it found, so no MISMATCH "
                "is restamped under its authority\n" % where)
            return 2

    print("owf stamp - %s" % root)
    if authority:
        print("  authority: %s (%s)" % (authority[1], authority[0]))
    if archive:
        print("  backup: %s, the content before this run's first write" % where)
    if bad:
        print("  ! %s: %d unreadable line(s), not taken as evidence of anything"
              % (LEDGER_REL.replace(os.sep, "/"), bad))
    all_names = _all_names(root, targets)
    counts = dict((key, 0) for key in
                  ("OK", "MISMATCH", "UNSTAMPED", "N/A", "NO-SECTIONS", "NO-RECORD",
                   "STAMPED", "UNREADABLE", STAMP_REMOVED, "UNRELEASED"))
    refused = []
    ledger_failed = False
    excused = {}
    links_before = symlink_census(agents)

    for name, path, kind in targets:
        label = name if kind == "registered" else "%s (staged %s)" % (name, _rel(root, path))
        try:
            with open(path, "r", encoding="utf-8") as handle:
                body = handle.read()
        except (OSError, UnicodeDecodeError) as exc:
            counts["UNREADABLE"] += 1
            print("  ! UNREADABLE  %s  (%s)"
                  % (label, getattr(exc, "strerror", None) or type(exc).__name__))
            continue

        state, want, recorded = classify(body, root)

        if state == "NO-RECORD":
            counts[state] += 1
            print("  . adopted     %s  no ORG-RECORD and no `mode: subagent`, so workforce "
                  "did not author it, not stamped" % label)
            continue
        if state == "N/A":
            counts[state] += 1
            print("  . n/a         %s  delegating tier, a coordinator's job is judgment, so "
                  "there is no ## Procedure to hash and no contract to stamp" % label)
            continue
        if state == "NO-SECTIONS":
            counts[state] += 1
            print("  ~ NO-SECTIONS %s  ## Procedure or ## Verification absent, nothing to "
                  "hash; wf-conform owns that verdict" % label)
            continue
        if state == "OK":
            counts[state] += 1
            print("  + OK          %s  sha256:%s..." % (label, want[:12]))
            continue

        evidence = None
        if state == "UNSTAMPED" and kind == "registered":
            evidence = prior_stamp_evidence(root, path, ledger)
            if evidence:
                state = STAMP_REMOVED

        if state in ("MISMATCH", STAMP_REMOVED):
            why, gate, held_as, held_why = None, None, None, None
            moved = (contract_was_clean(archive, _rel(root, path), state, root) if archive
                     else (True, ""))
            if not restamp:
                why = "flag"
            elif not authority_covers(authority, name):
                why = "authority"
            elif authority[0] == "amd" and release_state(ledger, _rel(root, path)):
                why = "unreleased"
            elif not moved[0] and not (authority[0] == "audit" and split_record(root, name)):
                # A LIVE SPLIT RECORD IS `stopped` BEFORE IT IS `pre-existing` (R208).
                why = "pre-existing"
            elif authority[0] == "audit":
                # AN AUDIT'S AUTHORITY IS NOT A RELEASE. It covers every handbook, so
                # before the release check it stamped over an amendment whose re-probe
                # FAILED or had not run, and the stamp then read as the eval baseline of
                # text no probe passed.
                hold = audit_hold(root, name, body, _rel(root, path), ledger, verdicts,
                                  outputs, os.path.basename(authority[1]), open_edges,
                                  all_names, corpus)
                if hold and hold[2]:
                    why, held_as, held_why = "held", hold[0], hold[1]
                elif hold:
                    gate = hold[:2]
                    why = gate[0]
            if why:
                counts[state] += 1
                refused.append(name)
                if gate:
                    excused.setdefault(gate[0], []).append(name)
                    tail = (" It is excused, charted UNRELEASED, and the ORG record decides "
                            "what happens next." if gate[0] == "stopped" else
                            " A PASS recorded in this run lets this command stamp it.")
                    print("  ~ %-11s %s  %s, and %s. An audit's authority does not stamp "
                          "text no probe has passed, so the %s stays.%s"
                          % (gate[0].split(":")[0], name, state, gate[1], state, tail))
                    continue
                if why == "pre-existing":
                    excused.setdefault(why, []).append(name)
                    print("  ~ pre-existing %s  %s this run did not move: %s in %s. Left in "
                          "place for the operator: `review %s`, and where an authorized "
                          "amendment moved it, `owf stamp --execute --restamp --authority "
                          "<AMD record> --agent %s`."
                          % (name, state, moved[1], where, name, name))
                    continue
                if why == "held":
                    excused.setdefault(held_as, []).append(name)
                    rec = release_state(ledger, _rel(root, path))
                    print("  ~ held        %s  UNRELEASED since `%s` and not marked `%s in "
                          "run %s`%s: an audit's authority does not stamp text no probe has "
                          "passed. The MISMATCH stays. After the re-probe passes, restamp it "
                          "under its AMD: `owf stamp --execute --restamp --authority <AMD "
                          "record> --agent %s`."
                          % (name, rec.get("authority") if rec else "?", DEGRADED_MARK,
                             os.path.basename(authority[1]),
                             ", and " + held_why if held_why else "", name))
                    continue
                if state == "MISMATCH":
                    print("  x MISMATCH    %s" % label)
                    print("      recorded sha256:%s... | recomputed sha256:%s..."
                          % (recorded[7:19], want[:12]))
                else:
                    print("  x STAMP-REMOVED %s" % label)
                    print("      %s now, and %s. A stamp existed and is gone, so the contract "
                          "it described may have moved with it."
                          % ("placeholder" if recorded else "no stamp line", evidence))
                if why == "flag":
                    print("      the contract moved since this stamp was written, so the eval "
                          "baseline is stale. FLAGGED, NEVER REPAIRED (checksums.md section "
                          "On mismatch): a legitimate amendment and an unauthorized edit are "
                          "indistinguishable from the hash, and re-stamping erases the only "
                          "evidence. Run `review %s`; where the amendment IS the "
                          "authorization, `owf stamp --execute --restamp --authority <AMD "
                          "record> --agent %s`." % (name, name))
                elif why == "authority":
                    print("      --authority %s does not name %s/%s.md, so it does not "
                          "authorize this one. Not written."
                          % (authority[1], AGENTS.replace(os.sep, "/"), name))
                else:
                    rec = release_state(ledger, _rel(root, path))
                    print("      UNRELEASED since `%s` (%s): the re-probe is not recorded, "
                          "so the amendment is not finished. Record the PASS with "
                          "`--released <probe report> --agent %s` first (amend.md Step 6). "
                          "Not written."
                          % (rec.get("authority") if rec else "?", rec.get("at") if rec else "?",
                             name))
                continue

        # COMMAND 1 UNDER AN AUDIT'S AUTHORITY GATES A FIRST STAMP THE SAME WAY (T2).
        # Plain `--execute` stamped every UNSTAMPED and PRE-FOLD handbook, so a new hire
        # or a 5d/5e/5h edit whose probe FAILED or never returned had its text stamped as
        # the eval baseline before `--restamp` ever looked at it. A handbook the run moved,
        # by content against the Step 0.2 backup, is stamped only when `audit_gate` clears
        # it; one the backup holds unchanged was not this run's to gate.
        if (state in ("UNSTAMPED", "PRE-FOLD") and authority and authority[0] == "audit"
                and moved_since_backup(archive, _rel(root, path), body)):
            hold = audit_hold(root, name, body, _rel(root, path), ledger, verdicts, outputs,
                              os.path.basename(authority[1]), open_edges, all_names, corpus)
            if hold:
                counts["UNSTAMPED"] += 1
                refused.append(name)
                excused.setdefault(hold[0], []).append(name)
                if hold[2]:
                    reason = ("UNRELEASED since `%s` with no re-probe recorded%s"
                              % (hold[2].get("authority"),
                                 ", and " + hold[1] if hold[1] else ""))
                else:
                    reason = hold[1]
                print("  ~ %-11s %s  %s, and %s. An audit's authority does not stamp text no "
                      "probe has passed, so it stays %s."
                      % (hold[0].split(":")[0], name, state, reason, state))
                continue

        # THE DEGRADED CLASS (R152): a handbook this command stamps under the run's
        # DEGRADED mark, with no verdict in the run, is named so Step 5-STAMP's final
        # check names each DEGRADED excuse from this line rather than from the mark alone.
        if (authority and authority[0] == "audit" and not verdicts.get(name)
                and is_degraded(root, name, body, os.path.basename(authority[1]))):
            excused.setdefault("degraded", []).append(name)
        verb, future = {"MISMATCH": ("restamped", "restamp"),
                        STAMP_REMOVED: ("restamped", "restamp"),
                        "PRE-FOLD": ("upgraded", "upgrade")}.get(state, ("stamped", "stamp"))
        if not execute:
            # PRE-FOLD COUNTS AS UNSTAMPED: its script half has never been stamped, and
            # plain `--execute` is what writes it.
            counts[state if state in ("MISMATCH", STAMP_REMOVED) else "UNSTAMPED"] += 1
            had = "placeholder" if recorded else "no stamp line"
            if state == "MISMATCH":
                had = "sha256:%s..." % recorded[7:19]
            elif state == "PRE-FOLD":
                had = ("sha256:%s... (text-only stamp from before check scripts were "
                       "folded; the text still matches, so this is not drift)" % recorded[7:19])
            print("  ~ would %-9s %s  %s -> sha256:%s..." % (future, label, had, want[:12]))
            continue

        updated = write_stamp(body, want, site)
        if updated is None:
            counts["UNREADABLE"] += 1
            print("  ! %s  no ORG-RECORD END marker, no owns-records line and no site: "
                  "refusing to place a stamp outside a machine-owned block" % label)
            continue
        try:
            write_handbook(root, path, updated)
        except OSError as exc:
            counts["UNREADABLE"] += 1
            print("  ! %s  the stamp could not be written: %s"
                  % (label, exc.strerror or exc))
            continue

        # READ BACK AND RE-PARSE WITH THIS MODULE'S OWN READER (`checksums.md` rule 2): a
        # generator that cannot verify its own output has not finished. STAMPED is never
        # printed on a write that was not re-read.
        back, _, _ = classify(read(path), root)
        if back != "OK":
            counts["UNREADABLE"] += 1
            print("  ! %s  wrote the stamp and read back %s, not counted as stamped"
                  % (label, back))
            continue
        auth = authority[1] if verb == "restamped" else None
        records = [{"event": verb, "file": _rel(root, path), "from": recorded,
                    "to": "sha256:%s" % want, "authority": auth}]

        also = ""
        for staged in (staged_paths(root, name) if kind == "registered" else []):
            if not os.path.isfile(staged):
                continue
            staged_body = read(staged)
            if contract_digest(staged_body, root) != want:
                also += " (staged %s has a different contract, left alone)" % _rel(root, staged)
                continue
            staged_updated = write_stamp(staged_body, want, site)
            if staged_updated is not None and staged_updated != staged_body:
                try:
                    write_handbook(root, staged, staged_updated)
                except OSError as exc:
                    also += " (staged copy NOT written: %s)" % (exc.strerror or exc)
                    continue
                old_line = STAMP_LINE_RX.search(staged_body)
                records.append({"event": verb, "file": _rel(root, staged),
                                "from": old_line.group(1) if old_line else None,
                                "to": "sha256:%s" % want, "authority": auth})
                also += " (staged copy too)"
            elif staged_updated == staged_body:
                also += " (staged copy already agreed)"
        try:
            ledger_append(root, records, argv)
        except OSError as exc:
            ledger_failed = True
            sys.stderr.write("  ! %s  stamped, and the ledger was NOT written: %s. The trace "
                             "this write owes is missing\n" % (label, exc.strerror or exc))
        counts["STAMPED"] += 1
        print("  + %s   %s  sha256:%s...%s" % (verb, label, want[:12], also))

    # THE UNRELEASED PASS, whatever the stamp above read: an amended handbook with a
    # current stamp would have left the loop before any gate.
    for name, path, kind in targets:
        rec = release_state(ledger, _rel(root, path)) if kind == "registered" else None
        if not rec:
            continue
        counts["UNRELEASED"] += 1
        print("  ! UNRELEASED  %s  amended under `%s` at %s; no re-probe recorded since. An "
              "amended-but-unprobed handbook may not be delegated to (amend.md Step 6). "
              "Record the PASS with `owf stamp --released <probe report> --agent %s "
              "--execute`." % (name, rec.get("authority"), rec.get("at"), name))
        if authority and authority[0] == "audit" and not any(
                name in excused.get(cls, []) for cls in HELD_CLASSES + ("stopped", "degraded")):
            run = os.path.basename(authority[1])
            hold = audit_hold(root, name, read(path), _rel(root, path), ledger, verdicts,
                              outputs, run, open_edges, all_names, corpus)
            if hold:
                cls = hold[0]
            else:
                cls = "degraded" if is_degraded(root, name, read(path), run) else "held:pending"
            excused.setdefault(cls, []).append(name)

    total = len(targets)
    print("\nINV-STAMP  %d handbook(s) | stamped %d | ok %d | unstamped %d | mismatch %d | "
          "n/a %d | no-sections %d | adopted %d | unreadable %d | stamp-removed %d | "
          "unreleased %d"
          % (total, counts["STAMPED"], counts["OK"], counts["UNSTAMPED"],
             counts["MISMATCH"], counts["N/A"], counts["NO-SECTIONS"], counts["NO-RECORD"],
             counts["UNREADABLE"], counts[STAMP_REMOVED], counts["UNRELEASED"]))
    if authority and authority[0] == "audit":
        print("LEFT UNSTAMPED under %s: %s" % (authority[1], " | ".join(
            "%s %d%s" % (cls, len(excused.get(cls, [])),
                         " (%s)" % ", ".join(excused[cls]) if excused.get(cls) else "")
            for cls in HELD_CLASSES + ("stopped", "pre-existing", "degraded"))))
    if archive is not None:
        archive.close()

    if not execute and counts["UNSTAMPED"]:
        print("Re-run with --execute to write the stamps. Until a handbook carries a real "
              "digest, CONTRACT-DRIFT cannot fire for it: org index, verify and review all "
              "compare a recomputation against a placeholder and find nothing.")
    if (counts["MISMATCH"] or counts[STAMP_REMOVED]) and not restamp:
        print("A MISMATCH or STAMP-REMOVED is not written by --execute. Resolve it with "
              "`review <employee>`, or, where an authorized amendment is what moved the "
              "contract, `owf stamp --execute --restamp --authority <AMD record | audit run "
              "dir>`.")
    drift = report_symlink_drift(links_before, symlink_census(agents))
    if refused or counts["UNRELEASED"] or ledger_failed:
        return 1
    # A LOST LINK OUTRANKS A CLEAN STAMP REPORT: every handbook can stamp OK and the
    # registration still be broken, so this fails the run on its own.
    return 1 if drift else 0


# ── the version stamps ──────────────────────────────────────────────────────────
def org_record_span(body):
    start = ORG_RECORD_RX.search(body)
    if not start:
        return None
    end = ORG_RECORD_END_RX.search(body, start.end())
    return (start.start(), end.end()) if end else None


def read_versions(body):
    """(workforce-version or None, handbook-version int or None), ORG-RECORD only.

    Nothing outside the block is read: the fields are machine-owned and a hand-written
    `workforce-version:` elsewhere is prose, not a claim. A record with no END line reads
    as (None, None), which is what makes a truncated record visible rather than guessed.
    """
    span = org_record_span(body)
    if span is None:
        return None, None
    block = body[span[0]:span[1]]
    wv, hv = WV_RX.search(block), HV_RX.search(block)
    return ((wv.group(2) if wv else None),
            (int(hv.group(2)) if hv else None))


def set_versions(body, workforce_version=None, bump=False):
    """Body with `workforce-version:` set and/or `handbook-version:` bumped, inside the
    ORG-RECORD block only; None when the block has no END marker.

    An absent `workforce-version:` is added to the `hired:` line, where the template puts
    it and where `wf-conform`'s advisory tells a reader to add it; with no `hired:` line
    it gets its own line before `ORG-RECORD END`. An absent `handbook-version:` is NOT
    invented: nothing recorded what number it would follow from.
    """
    span = org_record_span(body)
    if span is None:
        return None
    start, end = span
    block = body[start:end]
    if workforce_version is not None:
        wv = WV_RX.search(block)
        if wv:
            block = block[:wv.start(2)] + workforce_version + block[wv.end(2):]
        else:
            hired = HIRED_LINE_RX.search(block)
            if hired:
                block = (block[:hired.end(1)] + " | workforce-version: " + workforce_version
                         + block[hired.end(1):])
            else:
                tail = ORG_RECORD_END_RX.search(block)
                block = (block[:tail.start()] + "<!-- workforce-version: " + workforce_version
                         + " -->\n" + block[tail.start():])
    if bump:
        hv = HV_RX.search(block)
        if hv:
            block = block[:hv.start(2)] + str(int(hv.group(2)) + 1) + block[hv.end(2):]
    return body[:start] + block + body[end:]


def version_tuple(text):
    """`1.13.0` -> (1, 13, 0); None if it is not a dotted numeric version.

    Copied from `wf-conform.version_tuple` (source 95-107), compared as INTEGERS: `1.9.0`
    is older than `1.13.0` and a string compare says the opposite. Unequal lengths compare
    correctly because Python pads nothing.
    """
    if not text:
        return None
    parts = text.strip().split(".")
    if not parts or not all(part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts)


def version_row(body, installed):
    """The decision `stamp_versions` makes for one handbook body, before any write.

    {"state", "workforce_version", "handbook_version", "handbook_to", "detail"} with
    `state` in VERSION_STATES:

      adopted  no ORG-RECORD: workforce did not author it, so there is no version to move
      failed   the ORG-RECORD has no END line (a hand edit removed it): refused whole
      current  already at the installed release
      newer    AHEAD of the installed release: a DOWNGRADE, refused (adaptation 8's order)
      owed     older: workforce-version moves to `installed`, handbook-version + 1
    """
    if not ORG_RECORD_RX.search(body):
        return {"state": "adopted", "workforce_version": None, "handbook_version": None,
                "handbook_to": None, "detail": "no ORG-RECORD"}
    if org_record_span(body) is None:
        return {"state": "failed", "workforce_version": None, "handbook_version": None,
                "handbook_to": None, "detail": "ORG-RECORD has no END marker"}
    want = version_tuple(installed)
    if want is None:
        return {"state": "failed", "workforce_version": None, "handbook_version": None,
                "handbook_to": None,
                "detail": "the installed release %r is not a dotted numeric version"
                          % (installed,)}
    wv, hv = read_versions(body)
    have = version_tuple(wv) if wv else None
    hv_to = hv + 1 if hv is not None else None
    detail = ("workforce-version %s -> %s | handbook-version %s"
              % (wv or "(absent)", installed,
                 "%s -> %s" % (hv, hv_to) if hv is not None else "absent, not invented"))
    if have is not None and have == want:
        state = "current"
    elif have is not None and have > want:
        state = "newer"
    else:
        state = "owed"
    return {"state": state, "workforce_version": wv, "handbook_version": hv,
            "handbook_to": hv_to, "detail": detail}


def stamp_versions(root, installed=None, names=None, execute=False, argv=None):
    """Set `workforce-version:` to the installed release and bump `handbook-version:` on
    every handbook stamped older (audit Step 5d item 3). Returns an exit code.

    `installed` is this port's own release (adaptation 5); None means read it, and an
    unreadable release is refused rather than stamped as "unknown". A handbook AHEAD of
    it is left alone: this install is older than the one that wrote that handbook, and
    moving it backwards would claim a release that never wrote it. A hand-edited record
    with no END line is refused whole (adaptation 8).
    """
    agents = os.path.join(root, AGENTS)
    if not os.path.isdir(agents):
        sys.stderr.write("owf stamp: no %s under %s\n" % (AGENTS, root))
        return 2
    if installed is None:
        installed = chart_module.project_version()
    want = version_tuple(installed)
    if want is None or installed == "unknown":
        # NONE MEANS NO WRITE. A script that cannot read its own release has no business
        # stamping one into a project's handbooks.
        sys.stderr.write("owf stamp: the installed release version is unreadable; nothing "
                         "stamped\n")
        return 2
    targets, unresolved = select_targets(root, names)
    targets = [t for t in targets if t[2] == "registered"]
    if unresolved or (names and not targets):
        sys.stderr.write("owf stamp: no registered handbook for %s\n"
                         % ", ".join(unresolved or names))
        return 2
    print("owf stamp --versions - %s  |  installed release %s" % (root, installed))
    counts = dict((key, 0) for key in
                  ("versioned", "current", "newer", "adopted", "failed", "owed"))
    links_before = symlink_census(agents)
    for name, path, _kind in targets:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                body = handle.read()
        except (OSError, UnicodeDecodeError) as exc:
            counts["failed"] += 1
            print("  ! UNREADABLE  %s  (%s)"
                  % (name, getattr(exc, "strerror", None) or type(exc).__name__))
            continue
        row = version_row(body, installed)
        if row["state"] == "adopted":
            counts["adopted"] += 1
            print("  . adopted     %s  no ORG-RECORD, workforce did not author it" % name)
            continue
        if row["state"] == "failed":
            counts["failed"] += 1
            print("  ! %s  %s; nothing written" % (name, row["detail"]))
            continue
        if row["state"] == "current":
            counts["current"] += 1
            print("  = current     %s  workforce-version %s | handbook-version %s"
                  % (name, row["workforce_version"], row["handbook_version"]))
            continue
        if row["state"] == "newer":
            counts["newer"] += 1
            print("  ! newer       %s  workforce-version %s is AHEAD of the installed %s; "
                  "left alone, this install is older than the one that wrote it"
                  % (name, row["workforce_version"], installed))
            continue
        if not execute:
            counts["owed"] += 1
            print("  ~ would version %s  %s" % (name, row["detail"]))
            continue
        new = set_versions(body, installed, bump=True)
        if new is None:
            counts["failed"] += 1
            print("  ! %s  ORG-RECORD has no END marker; nothing written" % name)
            continue
        try:
            write_handbook(root, path, new)
        except OSError as exc:
            counts["failed"] += 1
            print("  ! %s  the versions could not be written: %s"
                  % (name, exc.strerror or exc))
            continue
        back = read_versions(read(path))
        if back != (installed, row["handbook_to"]):
            counts["failed"] += 1
            print("  ! %s  wrote the versions and read back %s, not counted" % (name, back))
            continue
        try:
            ledger_append(root, [{"event": "versioned", "file": _rel(root, path),
                                  "from": "workforce-version %s | handbook-version %s"
                                          % (row["workforce_version"],
                                             row["handbook_version"]),
                                  "to": "workforce-version %s | handbook-version %s"
                                        % (installed, row["handbook_to"]),
                                  "authority": None}], argv)
        except OSError as exc:
            counts["failed"] += 1
            sys.stderr.write("  ! %s  versioned, and the ledger was NOT written: %s\n"
                             % (name, exc.strerror or exc))
            continue
        counts["versioned"] += 1
        print("  + versioned   %s  %s" % (name, row["detail"]))
    print("\nINV-VERSION  %d handbook(s) | installed %s | versioned %d | owed %d | current "
          "%d | newer %d | adopted %d | failed %d"
          % (len(targets), installed, counts["versioned"], counts["owed"], counts["current"],
             counts["newer"], counts["adopted"], counts["failed"]))
    if counts["owed"]:
        print("Re-run with --versions --execute to write them. This is the stamp audit Step "
              "5d item 3 sets after it applies the shipped deltas, never before.")
    drift = report_symlink_drift(links_before, symlink_census(agents))
    return 1 if (counts["failed"] or drift) else 0


# ── amendment and release ───────────────────────────────────────────────────────
def record_amendment(root, amended, names, execute=False, argv=None):
    """`--amended <AMD> --agent <name>`: bump `handbook-version:` and record the amendment,
    so the handbook reads UNRELEASED until `--released` records its re-probe."""
    kind, rel, statement = resolve_authority(root, amended)
    if kind != "amd":
        sys.stderr.write("owf stamp: --amended REFUSED: %s\n"
                         % (rel if kind is None else
                            "--amended takes an AMD record, not a run directory"))
        return 2
    if not names:
        sys.stderr.write("owf stamp: --amended needs --agent <name>\n")
        return 2
    targets, unresolved = select_targets(root, names)
    targets = [t for t in targets if t[2] == "registered"]
    if unresolved or len(targets) != len(names):
        sys.stderr.write("owf stamp: --amended reaches registered handbooks only; not "
                         "registered: %s\n" % ", ".join(unresolved or names))
        return 2
    print("owf stamp --amended - %s  |  %s" % (root, rel))
    failed = 0
    for name, path, _kind in targets:
        if not authority_covers((kind, rel, statement), name):
            failed += 1
            print("  x %s  %s does not name %s/%s.md, not recorded"
                  % (name, rel, AGENTS.replace(os.sep, "/"), name))
            continue
        body = read(path)
        if not ORG_RECORD_RX.search(body):
            failed += 1
            print("  x %s  no ORG-RECORD, an adopted agent has no version to bump" % name)
            continue
        _wv, hv = read_versions(body)
        hv_to = hv + 1 if hv is not None else None
        bump = ("handbook-version %s -> %s" % (hv, hv_to) if hv is not None
                else "handbook-version absent, not invented")
        if not execute:
            print("  ~ would record amended %s  %s; it then reads UNRELEASED" % (name, bump))
            continue
        if hv is not None:
            new = set_versions(body, bump=True)
            if new is None:
                failed += 1
                print("  ! %s  ORG-RECORD has no END marker; nothing written" % name)
                continue
            try:
                write_handbook(root, path, new)
            except OSError as exc:
                failed += 1
                print("  ! %s  the bump could not be written: %s"
                      % (name, exc.strerror or exc))
                continue
            if read_versions(read(path))[1] != hv_to:
                failed += 1
                print("  ! %s  bumped and read back a different handbook-version, not "
                      "recorded" % name)
                continue
        try:
            ledger_append(root, [{"event": "amended", "file": _rel(root, path),
                                  "from": hv, "to": hv_to, "authority": rel}], argv)
        except OSError as exc:
            failed += 1
            sys.stderr.write("  ! %s  ledger NOT written (%s); the amendment is not "
                             "recorded\n" % (name, exc.strerror or exc))
            continue
        print("  + amended     %s  %s | UNRELEASED until its re-probe is recorded with "
              "--released" % (name, bump))
    return 1 if failed else 0


def release_run_dir(root, real):
    """`<root>/<WORK>/<run-id>` holding the report `real`, or None when it is not inside
    one. Both paths are already resolved."""
    work = os.path.join(root, WORK)
    parts = os.path.relpath(real, work).split(os.sep)
    if len(parts) < 2 or parts[0] in (os.curdir, os.pardir):
        return None
    return os.path.join(work, parts[0])


def record_release(root, report, names, execute=False, check=None, argv=None):
    """`--released <probe report> --agent <name>`: the re-probe PASS that ends UNRELEASED.

    THE REPORT BELONGS TO ONE EDGE, and `check(root, report_rel, name)` is that edge's
    reader: the source's `release_owner` requires exactly one `.spawn` edge naming the
    report's probe directory as its callee, the probe of this handbook and not another, not
    closed on anything but PASS. That reader needs records no ported surface writes (GAP
    6), so with `check=None` this function REFUSES to record anything: a release nobody's
    edge vouches for is the claim this module exists to stop.
    """
    real_root = os.path.realpath(root)
    real = os.path.realpath(report if os.path.isabs(report) else os.path.join(root, report))
    if not real.startswith(real_root + os.sep) or not os.path.isfile(real):
        sys.stderr.write("owf stamp: --released REFUSED: %r is not a file inside %s. Cite "
                         "the probe report that returned PASS\n" % (report, root))
        return 2
    run_dir = release_run_dir(real_root, real)
    if run_dir is None:
        sys.stderr.write("owf stamp: --released REFUSED: %r is not under %s/<run-id>/. Cite "
                         "the probe report in the run directory that wrote its edge\n"
                         % (report, WORK.replace(os.sep, "/")))
        return 2
    if not names:
        sys.stderr.write("owf stamp: --released needs --agent <name>\n")
        return 2
    targets, unresolved = select_targets(root, names)
    targets = [t for t in targets if t[2] == "registered"]
    if unresolved or len(targets) != len(names):
        sys.stderr.write("owf stamp: --released reaches registered handbooks only; not "
                         "registered: %s\n" % ", ".join(unresolved or names))
        return 2
    if check is None:
        sys.stderr.write(
            "owf stamp: --released REFUSED, nothing written: no probe-edge reader is "
            "supplied, so nothing can show this report is the probe of %s and closed on "
            "PASS (GAP 6). A release is recorded only against an edge that names it.\n"
            % ", ".join(name for name, _p, _k in targets))
        return 2
    evidence = _rel(real_root, real)
    for name, _path, _kind in targets:
        owner = check(root, evidence, name)
        if owner:
            sys.stderr.write("owf stamp: --released REFUSED, nothing written: %s\n" % owner)
            return 2
    ledger, _bad = ledger_read(root)
    print("owf stamp --released - %s  |  %s" % (root, evidence))
    failed = 0
    for name, path, _kind in targets:
        rec = release_state(ledger, _rel(root, path))
        if rec is None:
            print("  . %s  not UNRELEASED, no amendment is waiting on a probe; nothing "
                  "recorded" % name)
            continue
        if not execute:
            print("  ~ would release %s  amended under `%s`" % (name, rec.get("authority")))
            continue
        try:
            ledger_append(root, [{"event": "released", "file": _rel(root, path),
                                  "from": rec.get("authority"), "to": evidence,
                                  "authority": evidence}], argv)
        except OSError as exc:
            failed += 1
            sys.stderr.write("  ! %s  ledger NOT written (%s); still UNRELEASED\n"
                             % (name, exc.strerror or exc))
            continue
        print("  + released    %s  amended under `%s`, re-probed: %s"
              % (name, rec.get("authority"), evidence))
    return 1 if failed else 0


# ── the command line ───────────────────────────────────────────────────────────
def main(argv=None):
    parser = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Write and check the records a handbook carries about itself.\n\n"
            "  (default)      contract-stamp: report; --execute writes a first stamp;\n"
            "                 --restamp --authority <AMD|audit run dir> overwrites a MISMATCH\n"
            "  --versions     ORG-RECORD workforce-version -> installed release, and\n"
            "                 handbook-version + 1, on every handbook stamped older\n"
            "  --amended AMD  record an amendment: handbook-version + 1, UNRELEASED until\n"
            "  --released R   records the re-probe PASS\n\n"
            "Nothing is written without --execute. Every write is appended to\n"
            ".opencode/workforce/stamp-ledger.jsonl."))
    parser.add_argument("--root", default=os.environ.get("OWF_PROJECT_DIR") or os.getcwd())
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--restamp", action="store_true",
                        help="also overwrite a MISMATCH, the authorized-amendment path; the "
                             "contract half needs --authority")
    parser.add_argument("--authority", metavar="PATH",
                        help="with --restamp: the AMD record that names the handbook, or the "
                             "audit run dir whose Step 0.2 backup shows the run moved it")
    parser.add_argument("--agent", action="append", metavar="NAME",
                        help="only this handbook (repeatable). Unregistered: its staged draft")
    parser.add_argument("--versions", action="store_true",
                        help="set workforce-version to the installed release and bump "
                             "handbook-version where the handbook is stamped older")
    parser.add_argument("--amended", metavar="AMD",
                        help="record an amendment under this AMD record; needs --agent")
    parser.add_argument("--released", metavar="REPORT",
                        help="record the re-probe PASS in this report, which must sit under "
                             "work/<run-id>/; needs --agent")
    args = parser.parse_args(argv)

    root = os.path.abspath(args.root)
    modes = [m for m in ("versions", "amended", "released") if getattr(args, m)]
    if len(modes) > 1:
        sys.stderr.write("owf stamp: --%s are separate gestures; run them apart\n"
                         % " and --".join(modes))
        return 2
    if args.versions:
        return stamp_versions(root, None, args.agent, args.execute)
    if args.amended:
        return record_amendment(root, args.amended, args.agent, args.execute)
    if args.released:
        from owf.audit import release as release_module
        return record_release(root, args.released, args.agent, args.execute,
                              check=release_module.release_owner)
    return stamp_contracts(root, args.agent, args.execute, args.restamp, args.authority)


if __name__ == "__main__":
    sys.exit(main())
