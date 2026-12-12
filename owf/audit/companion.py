#!/usr/bin/env python3
"""companion - the producer for the Core-skill force-refresh, which had a rule and none.

    python3 -m owf.audit.companion --root <dir>
        report every Core skill's refresh state, write nothing
    python3 -m owf.audit.companion --root <dir> --execute
        refresh the machine-owned regions that can be refreshed
    python3 -m owf.audit.companion --root <dir> --objective
        the Strategic Objective's state: PLACEHOLDER | DRAFTED | FILLED | ABSENT;
        exit 1 while unfilled
    python3 -m owf.audit.companion --root <dir> --draft-objective <file|->
        [--by TEXT] [--execute]
        draft over the placeholder; never overwrites

PORTED FROM `workforce/bin/wf-companion` (1,426 lines; wave 4, G5 decided 2026-12-12).

THE DEFECT THIS CLOSES (source 11-24). `procedures/audit/step-4-chain-of-command.md`
Step 4 says, in prose: "Force-refresh the Core skills to current shipped source, every
run - never skipped, never offered, never a question", and names the report block it
owes. Nothing performed it. The evaluator half of the same idea already had a producer,
a counted line and a check; the Core half had a paragraph. The paragraph reads exactly
like a step that runs, which is why it survived three audits. MEASURED on the source
repository 2026-09-08: `.claude/skills/org` carried 11 dispatch rungs against the
shipped 15, and `personnel-ledger` listed 4 record types against the shipped 10. A
rule that has not fired across three audits of its own repository is a description.

WHAT IT WILL AND WILL NOT OVERWRITE (source 26-44). A Core skill is routinely
CUSTOMIZED, and "the shipped version is the newcomer; the customization is the
requirement." So this refreshes a MACHINE-OWNED REGION and nothing else: the region is
replaced byte-for-byte from shipped source and everything around it is untouched. A
skill with no region is reported UNMANAGED with its drift signal, or migrated when the
region can be proved into it (source 477-511, DEF-Q-21). An absence with a producer
standing ready is materialized; it is NEVER silently overwritten.

THE SPAN IS LINE-ANCHORED (source 165-179). `procedures/org.md` documents its own
markers in prose one paragraph above the real block. A bare `str.find` matches that
prose line for both markers and returns a few characters containing zero rungs, which
the caller then reports as "0 shipped" and would write over a project's dispatcher.
MEASURED 2026-09-08: that is what the source's first run did. A lone marker is not a
span either: report and skip, never guess where the missing half belongs.

THE FRONTMATTER IS PART OF THE FILE (source 203-214, 456-474). The first generated
`/org` opened `---\n---\nname: org`, because a fenced block that already carried its
own delimiters was wrapped in a second pair. The read-back could not see it: it compared
the CHECKPOINT region and nothing else, so the region was byte-perfect and the file was
unloadable. `frontmatter_ok` is the verifier for the whole file, not the part written
last.

ABSENCE HAD ZERO OWNERS (source 218-233, 1019-1049). Step 0.3 was prose, an invariant
only counted, so `/org` - a GENERATED skill no installer fetches - was missing after a
two-hour audit on a fresh project (MEASURED 2026-09-11). The absent branch calls the
same shipped-source builder the refresh path reads, so a created `/org` and a refreshed
`/org` cannot drift apart.

A SACRED SPAN IS THE USER'S WORDS (source 477-511, 668-691, 764-779). Nothing is
lifted out of an `origin: user | immutable: true` span by position. An item leaves only
when its text equals a text some release shipped, recorded as a sha256 in
`principles-history.md`; a split that cannot be proved becomes a supplement block below
everything and the row says why every run. The proof runs on the file as it would be
written, because the earlier proof compared the kept lines with a list built from those
same lines and could not fail (review of the 1.63.0 fix batch, finding 4).

T2 COMES FIRST (source 793-910). The span being split is written verbatim to
`.opencode/workforce/directives/operating-principles.md` and read back before SKILL.md
is touched; a failed extraction writes nothing. Appending to that file moves a file
handbooks pin, so `wf-stamp.repin` follows it, moving exactly the pins that named the
sha measured just before this run's write (nsayka-wawa DEF-Q-003, source 866-882).

A DATA SKILL GAINS WHAT ITS CONTRACT LACKS (source 1066-1094). A customized ledger is
never overwritten, but a required contract section it lacks is APPENDED from shipped
source without touching a byte already there. Without it a copy authored before a
section became required fails the data-skill contract on every verify and nothing could
clear it.

THE STRATEGIC OBJECTIVE (source 1118-1237). The scaffold leaves the template's
placeholder in place and called that "the audit's own instruction to fill it" - and no
step filled it. `--objective` is the detector; `--draft-objective` is the heal. A draft
is never written inside an `origin: user | immutable: true` span, because that marker
says the user wrote the words; it goes into an `origin: workforce | modifiable: true`
span carrying `drafted-by:`, which the user overturns by editing and ratifies by
changing the opener.

EXIT CODE (source 46-55, 1398-1422). 0 when every Core skill is present-and-current or
present-and-naming its precondition. 1 when a refresh or materialization was owed,
attempted and failed, and 1 in REPORT mode for a Core companion that is simply ABSENT:
the companion is owed and not there. That case is the 2026-09-11 measurement this port
keeps: an absence printed at exit 0 let `/org` go missing through a two-hour audit with
nothing in the run's exit codes to say so. UNMANAGED or NO-REGION is not a failure; it
exits 0 and names its reason.

ADAPTATIONS FROM THE SOURCE, each with the lines it replaces:

  1. INSTALLED PATHS (source 999, 1137): `.claude/skills/<name>/SKILL.md` becomes
     `.opencode/skills/<name>/SKILL.md`, and the directives mirror (source 804, 860)
     becomes `.opencode/workforce/directives/operating-principles.md`.
  2. ROOT TEST (source 1267): `.opencode/` replaces `.claude/`; the `--root` default
     (source 1243) reads `OWF_PROJECT_DIR`, this port's variable.
  3. SHIPPED DOCTRINE ROOT (source 83, 102, 114, 505): the source's `<install>/references/`
     is `owf/references/` here. `wf` stays a parameter on every function that reads it,
     because whether that tree carries the doctrine is a caller's fact, not a constant.
  4. `_conform` (source 391-394, 431-433, 1074-1076): `wf-conform` is not ported (GAP 1),
     so its `DATA_SKILL_SECTIONS` is the `sections` parameter. `contract_gaps` returns
     None when the list is not supplied, and the row says the detector is missing rather
     than guessing either way.
  5. `_sibling` (source 370-394): the source loaded a `bin/` script by path and without
     bytecode. This port imports `owf.audit.<name>` and caches it in `_SIBLINGS`; only
     `ledger` is loadable, and it is the module that already owns `read_exact` and
     `atomic_write` (source 397-414).
  6. `wf-stamp.repin` (source 878): not ported (GAP 2), so it is the `repin` parameter of
     `migrate_write`. When the directives mirror changes and no `repin` was supplied, the
     row reports the pins it could not move and fails, which is the source's own verdict
     for a pin left naming the old sha (source 907-910).
  7. INSTALLED VERSION (source 129-142): `references/version.md` has no counterpart
     here. `chart.project_version()` reads this port's `VERSION` anchor, the adaptation
     `wf-org-chart` already made (source 878 there).
  8. PROGRAM NAME (source 281, 357, 1188, 1270): `wf-companion` becomes `PROG`, the module
     invocation `python3 -m owf.audit.companion`. This port has no `bin/owf` companion
     subcommand (GAP 3), and no printed instruction names a command that does not exist.
  9. GENERATED ORG BODY (source 252, 276-279, 281-284): the chart is
     `.opencode/workforce/org-chart.md`, telemetry is
     `.opencode/workforce/telemetry/<run-id>.jsonl` and never under the global
     `~/.config/opencode`, and the provenance names `PROG`.
 10. DATA-SKILL CITATIONS (source 351-358): the shipped template is cited as
     `owf/references/personnel-templates.md`. The section headings this module SEARCHES
     FOR keep the source's exact characters, em dashes included, because they are
     protocol literals of the doctrine; generated prose uses " - " where the source used
     an em dash.
 11. F-STRINGS (throughout): Python 3.6 floor here means no f-strings, no
     `capture_output=`, no `text=`. Every composed line uses `%` or concatenation.
 12. `--by` DEFAULT (source 1249): "/workforce audit" becomes "owf audit", this port's
     command, so the provenance a reader sees names an address that exists here.

GAPS (each is a named missing dependency, never a fake)

  1. `wf-conform` (4,939 lines) is not ported, so `DATA_SKILL_SECTIONS` does not exist
     here. A data-skill companion therefore reports UNMANAGED with the missing-detector
     reason unless a caller passes `sections=`. The INCOMPLETE append path is ported and
     tested with that list supplied.
  2. `wf-stamp` (2,997 lines) is not ported, so `repin` has no default. A migration that
     changes the directives mirror reports the pins it could not move and fails; nothing
     is assumed about which handbooks pin the file.
  3. No `bin/owf companion` subcommand exists, so the only address is the module
     invocation. Every printed instruction names it.
  4. The shipped doctrine this module reads - `owf/references/templates.md`,
     `owf/references/procedures/org.md`, `owf/references/personnel-templates.md` and
     `owf/references/principles-history.md` - is not present in this port. The builders
     return None (UNREADABLE) and no region can be copied until that doctrine is
     imported. Tests build a fixture tree; the mechanism is what this file ports.
  5. The session-start heal carrier (source 952-989) is not ported here. `refresh_drifted`
     is the callable it would bind: DRIFTED only, creating nothing.
  6. The `/org` mode lines in the generated body are copied from shipped doctrine. No
     measured host fact covers a project slash command in this port (F21 covers skill
     discovery), so the lines are kept verbatim and named here rather than rewritten.

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import argparse
import os
import re
import sys

PROG = "python3 -m owf.audit.companion"

SKILLS_REL = (".opencode", "skills")
DIRECTIVES_REL = (".opencode", "workforce", "directives")
DOCTRINE = ("owf", "references")

# The Core set, per `references/audit-setup.md` Step 0.3 - Companion skills. The
# evaluators are deliberately NOT here: their refresh already has a producer and a
# counted invariant, and two mechanisms for one idea is how rules drift apart.
#
# `region` is the marker PAIR that delimits the machine-owned span, and `source` is the
# shipped file carrying the canonical span between the SAME markers. Reading the
# canonical from between its own markers is what makes this a copy rather than a
# re-composition - `procedures/org.md` step 5: "COPY THE BLOCK. DO NOT WRITE ONE."
CHECKPOINT_MARKERS = ("<!-- ORG-DISPATCH-CHECKPOINT START",
                      "<!-- ORG-DISPATCH-CHECKPOINT END -->")

CORE = [
    {
        "name": "org",
        "materialize": "materialize_org",
        "region": CHECKPOINT_MARKERS,
        "source": ("owf", "references", "procedures", "org.md"),
        # A rung is a numbered top-level item inside the span. Counted only to make the
        # report legible ("11 rungs vs 15"); the REFRESH decision is byte equality,
        # never the count, because two spans can agree on rung count and differ in
        # every rail.
        "unit": "rung",
    },
    {
        "name": "operating-principles",
        "materialize": "materialize_operating_principles",
        # A region exists because a force-refresh that won would delete the project's
        # own ratified items. `templates.md` seams the two halves: the shipped items
        # sit inside `WF-PRINCIPLES`, the project's items below the END marker inside an
        # `origin: user` span, and only the region is replaced.
        "region": ("<!-- WF-PRINCIPLES START", "<!-- WF-PRINCIPLES END -->"),
        "source": ("owf", "references", "templates.md"),
        "unit": "item",
        # An org older than the region gets one on its next audit (DEF-Q-21).
        "migrate": "migrate_operating_principles",
    },
    {
        "name": "personnel-ledger",
        "materialize": "materialize_personnel_ledger",
        # A region here too, for the same reason `operating-principles` gained one: a
        # customized ledger skill was UNMANAGED forever, so the project family, the
        # fourth status and the index rules never reached it (DEF-Q-21, 2026-09-16).
        "region": ("<!-- WF-LEDGER-DOCTRINE START", "<!-- WF-LEDGER-DOCTRINE END -->"),
        "source": ("owf", "references", "personnel-templates.md"),
        "migrate": "migrate_append_region",
        "unit": "record type",
        # A data skill (personnel-templates.md § personnel-ledger). A customized copy
        # is never overwritten, but a required contract section it lacks is appended.
        "contract": "data-skill",
    },
]


def wf_source_root():
    """The shipped tree this module runs from - `<install>/`, grandparent of `audit/`."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def installed_version():
    """The port's WORKFORCE-VERSION anchor, or None. Never the SKILL.md mirror.

    ADAPTATION 7: the source read `references/version.md`; this port reads the `VERSION`
    file through `chart.project_version`, the same anchor `wf-org-chart` uses, so no
    version literal is restated in a script whose whole job is detecting drift.
    """
    from owf.audit import chart as chart_module
    version = chart_module.project_version()
    return None if version == "unknown" else version


def read(path):
    """SHIPPED doctrine only, which this module never writes.

    Every file it may rewrite is read with `load`, which keeps bytes; this one forgives
    them, and must never feed a write.
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def span(text, markers):
    """(start_index, end_index) of the machine-owned span INCLUDING both markers.

    None when either marker is missing. A lone marker is NOT treated as a span: that is
    `procedures/org.md` step 5's "one marker without its pair -> REPORT and SKIP", and
    guessing where the missing half belongs is how a partial hand-edit gets overwritten.

    ANCHORED TO THE START OF A LINE, and that is not fussiness (source 165-171).
    `procedures/org.md` DOCUMENTS its own markers in prose one paragraph above the real
    block, on a single backticked line. A bare `str.find` matches that line for both
    markers and returns a span of a few characters containing zero rungs, which the
    caller then reports as "0 shipped" and would happily write over a dispatcher.
    MEASURED 2026-09-08: that is exactly what the source's first run did.
    """
    if not markers:
        return None
    start_tag, end_tag = markers
    m = re.search(r"^" + re.escape(start_tag), text, re.M)
    if not m:
        return None
    i = m.start()
    m2 = re.search(r"^" + re.escape(end_tag), text[i:], re.M)
    if not m2:
        return None
    return (i, i + m2.end())


def count_units(text):
    """Numbered top-level items in a block - the legibility figure, never the verdict."""
    return len(re.findall(r"^\s{0,3}(\d+)\.\s", text, re.M))


def template_frontmatter(wf, heading):
    """The literal ```yaml block under a `templates.md` section heading.

    COPIED, never composed. `templates.md` states the frontmatter as a fenced yaml
    block and the rest of that section as points the body must carry; the block is the
    only part that is byte-canonical, so it is the only part taken verbatim.
    """
    src = read(os.path.join(wf, *DOCTRINE, "templates.md"))
    if src is None:
        return None
    i = src.find(heading)
    if i < 0:
        return None
    m = re.search(r"^```ya?ml\n(.*?)^```\n", src[i:], re.S | re.M)
    if not m:
        return None
    # THE FENCED BLOCK ALREADY CARRIES ITS OWN `---` DELIMITERS (source 203-214).
    # Returning it raw and wrapping it in a second pair produced a file opening
    # `---\n---\nname: org`, which no host parses as frontmatter. Caught by reading the
    # first generated `/org`, not by the read-back - which is why `frontmatter_ok` now
    # exists.
    body = m.group(1).strip("\n")
    lines = body.split("\n")
    if lines and lines[0].strip() == "---":
        lines = lines[1:]
    while lines and lines[-1].strip() == "---":
        lines = lines[:-1]
    return "\n".join(lines)


def materialize_org(wf):
    """The full body of an ABSENT `/org`, assembled from shipped source only.

    THIS IS THE PRODUCER THE RULE NEVER HAD (source 218-233). `audit-setup.md` Step 0.3
    deferred `/org` to `org index`, and `org index` "runs UNCONDITIONALLY", and
    `procedures/org.md` step 2 said "Missing -> bootstrap it there from templates.md".
    Three files stated it and nothing performed it: `/org` is GENERATED, so no installer
    fetches it, and the only mechanism that touched the path refused the absent case.
    MEASURED on a fresh project on a remote host, 2026-09-11: a two-hour audit finished
    and the skill did not exist.

    Every span below is copied from a shipped file. Returns None when either source is
    unreadable, because a receptionist assembled from half its doctrine is worse than an
    absence somebody can see.
    """
    fm = template_frontmatter(wf, "## `/org` — the receptionist")
    if fm is None:
        return None
    src = read(os.path.join(wf, *DOCTRINE, "procedures", "org.md"))
    if src is None:
        return None
    sp = span(src, CHECKPOINT_MARKERS)
    if sp is None:
        return None
    checkpoint = src[sp[0]:sp[1]]

    return """---
%s
---

# org - hand a task to the right employee

Read the org chart at `.opencode/workforce/org-chart.md` and dispatch to the **lowest
competent node**, ties resolving downward. Announcing a dispatch without issuing it is
the failure this skill exists to prevent, so the ladder below is the procedure, not a
summary of one.

%s

## What this receptionist never does

- **Never asks the user to switch models.** Every employee is model-pinned by its own
  handbook frontmatter, so there is no lane preflight to run here and none is to be
  added.
- **Never sets `context: fork`.** A forked skill runs inside a subagent and consumes a
  delegation tier, flattening the chain of command by one level.
- **Never re-specifies the steps** of the work it hands off. The handbook owns the
  procedure; a work order that restates it has two procedures that can disagree.

## Modes

```
/org <ask>        dispatch the ask down the ladder above
/org status [emp] read-only - why routing would choose what it chooses
/org log <ask>    dispatch with run telemetry ON
/org log          read-only - summarize this project's telemetry, write nothing
```

`log` appends one JSON object per line to
`.opencode/workforce/telemetry/<run-id>.jsonl`, in the project and never under the
global `~/.config/opencode`. **The emitter records; it never assesses** - every field is
copied from the `.spawn` edge, the harness's own completion notification, or the
returned `OUTPUT.md`, and a field that cannot be read is written `null` rather than
guessed.

<!-- Generated by `%s` from shipped doctrine: frontmatter from
     `owf/references/templates.md` § `/org`, dispatch ladder from
     `owf/references/procedures/org.md` § Canonical Dispatch CHECKPOINT. Hand-written
     content outside the CHECKPOINT markers is preserved by every later refresh. -->
""" % (fm.strip(), checkpoint, PROG)


def materialize_operating_principles(wf):
    """The constitution SCAFFOLD - the shipped items verbatim, the project's own blank.

    `templates.md` § `operating-principles` is half literal and half placeholder by
    design: the numbered General Operating Principles are shipped text, and the
    Strategic Objective is one page the CEO drafts and the user ratifies. So this
    produces the shipped half byte-for-byte and leaves the project's half as the
    template's own placeholder, wrapped in the `origin: user | immutable: true` spans
    the template specifies. **A scaffold is not a finished constitution and does not
    pretend to be** - the placeholder is the audit's own instruction to fill it, and it
    is visible rather than absent, which is the difference between a step that still has
    to run and a step nothing will ever notice was skipped.
    """
    fm = template_frontmatter(wf, "## `operating-principles` — the Strategic Objective")
    if fm is None:
        return None
    src = read(os.path.join(wf, *DOCTRINE, "templates.md"))
    if src is None:
        return None
    # The structure block is the ```markdown fence inside that same section. Bounded to
    # the section, never to the file: `templates.md` carries several such fences and a
    # bare search would lift whichever came first.
    i = src.find("## `operating-principles` — the Strategic Objective")
    j = src.find("\n## The CLAUDE.md Constitution Gate", i)
    m = re.search(r"^```markdown\n(.*?)^```\n", src[i:j if j > i else len(src)], re.S | re.M)
    if not m:
        return None
    return "---\n%s\n---\n\n%s\n" % (fm.strip(), m.group(1).rstrip())


def materialize_personnel_ledger(wf):
    """The personnel data skill, from the contract table `personnel-templates.md` states.

    A data skill's body IS its contract, and that contract is a table in shipped
    doctrine with one row per required section. So the body is generated from those
    rows rather than composed: the section headings and their contents come from the
    table, and the record FORMATS stay where they are, cited rather than copied - two
    canonical copies of a record template is the failure this project refuses
    everywhere.
    """
    src = read(os.path.join(wf, *DOCTRINE, "personnel-templates.md"))
    if src is None:
        return None
    i = src.find("## `personnel-ledger` — the skill that holds these records")
    if i < 0:
        return None
    j = src.find("\n### What makes this better", i)
    rows = re.findall(r"^\| `(## [^`]+)` \| (.*?) \|\s*$",
                      src[i:j if j > i else len(src)], re.M)
    if not rows:
        return None
    body = "\n\n".join("%s\n\n%s" % (h, cell.strip()) for h, cell in rows)
    sp = span(src, LEDGER_MARKERS)
    if sp is None:
        return None
    body += "\n\n" + src[sp[0]:sp[1]]
    return """---
name: personnel-ledger
description: "The org's personnel records - EMP, PERF, DEF, AMD, RFI, ORG, and the project family DEC, INC, PAT, FLW."
when_to_use: "When reading or writing an employee record, a performance record, a defect, or an amendment"
---

# personnel-ledger

The personnel dataset for this org. **Record formats are not restated here** - they are
shipped doctrine at `owf/references/personnel-templates.md`, and a second copy of a
template is a second canonical text.

%s

<!-- Generated by `%s` from `owf/references/personnel-templates.md`
     § `personnel-ledger`. Hand-written content added below is preserved. -->
""" % (body, PROG)


APPEND_NOTE = ("<!-- Appended by `%s` from `owf/references/personnel-templates.md`: "
               "required data-skill contract section(s) this copy lacked "
               "(data-skills.md § Required sections). Everything above is unchanged. -->"
               % PROG)


_SIBLINGS = {}


def _sibling(name):
    """A sibling module in `owf/audit/`, imported once per run.

    ADAPTATION 5: the source loaded a `bin/` script by path without bytecode. This port
    has no `bin/wf-*` scripts; its siblings are modules, and only `ledger` exists.
    """
    if name in _SIBLINGS:
        return _SIBLINGS[name]
    import importlib
    mod_name = "owf.audit." + name.replace("-", "_")
    mod = importlib.import_module(mod_name)
    _SIBLINGS[name] = mod
    return mod


def _ledger():
    """`owf.audit.ledger`. It owns `read_exact` and `atomic_write`, and a second copy of
    either here is how the write path and the read path would drift apart."""
    return _sibling("ledger")


def load(path):
    """(text with LF line ends, eol, error) for a file this module may rewrite.

    `ledger.read_exact` does the reading: strict UTF-8, no newline translation. The text
    is handed to the parsers with CRLF folded to LF, because every marker and item
    pattern here is anchored on `\\n`, and every body built from it is converted back
    with `eol` before it is written, so an untouched CRLF line keeps its bytes. `eol` is
    None when the file mixes the two, and then nothing is written to it.
    """
    text, eol, err = _ledger().read_exact(path)
    return (text.replace("\r\n", "\n") if text is not None else None), eol, err


def write(root, path, text, eol="\n", makedirs=False):
    """Write `text` (LF line ends) atomically with `eol`, inside `root` only.

    Raises OSError, the file keeping its old bytes, on a failed or refused write.
    """
    body = text.replace("\n", eol) if eol != "\n" else text
    _ledger().atomic_write(root, path, body.encode("utf-8"), makedirs=makedirs)


def _sha256(data):
    import hashlib
    return hashlib.sha256(data).hexdigest() if data is not None else None


def raw_bytes(path):
    """The file's bytes, or None. The read-back compares these, never decoded text."""
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def contract_gaps(body, sections=None):
    """The required data-skill sections `body` lacks, or None when undecidable.

    ADAPTATION 4: the source asked `wf-conform.DATA_SKILL_SECTIONS`. That module is not
    ported (GAP 1), so the list arrives as `sections`; None means the detector is
    missing and the caller must say so rather than treat the file as complete.
    """
    if sections is None:
        return None
    return [s for s in sections if ("\n" + s) not in "\n" + body]


def shipped_section(shipped, heading):
    """`heading` and its text from the materialized shipped body, or None."""
    m = re.search(r"^" + re.escape(heading) + r"[ \t]*\n(.*?)(?=^## |^<!-- Generated|\Z)",
                  shipped, re.S | re.M)
    return (heading + "\n" + m.group(1).rstrip("\n")) if m else None


def append_hazard(body):
    """Why appending at end-of-file is unsafe, or None. Text appended after an unclosed
    fence or an unclosed `origin:` span would land inside it, which would edit the
    user's words (directive one)."""
    if sum(1 for l in body.splitlines() if l.lstrip().startswith("```")) % 2:
        return "the file ends inside an unclosed code fence"
    opens = len(re.findall(r"^<!--\s*origin:[^\n]*-->\s*$", body, re.M))
    closes = len(re.findall(r"^<!--\s*/origin\s*-->\s*$", body, re.M))
    if opens > closes:
        return "the file ends inside an unclosed `origin:` span"
    return None


def frontmatter_ok(text):
    """A generated companion opens with exactly one closed frontmatter block.

    THE READ-BACK COULD NOT SEE THE ONE DEFECT THE FIRST GENERATION HAD (source 456-463).
    It compared the CHECKPOINT region and nothing else, so a `/org` whose frontmatter was
    a doubled `---` read back CURRENT - the region was byte-perfect and the file was
    unloadable. A verifier that only checks the part it wrote last is not verifying the
    file.
    """
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return False, "does not open with `---`"
    for k in range(1, len(lines)):
        stripped = lines[k].strip()
        if stripped == "---":
            return (True, "") if k > 1 else (False, "empty frontmatter block (`---` twice)")
        if not stripped or ":" in stripped or stripped.startswith(("#", "-")):
            continue
        return False, "line %d is not a frontmatter key: %r" % (k + 1, lines[k])
    return False, "frontmatter block is never closed"


# -- migration: an org older than a region gets one ---------------------------
# DEF-Q-21, 2026-09-16. `operating-principles` gained `WF-PRINCIPLES` in 1.52.0, and an
# org built before that held the shipped items INSIDE the same `origin: user |
# immutable: true` span as its own items, renumbered around them. The source reported
# NO-REGION and skipped it on every audit, so no later shipped item could arrive.
#
# A SACRED SPAN IS THE USER'S WORDS, so nothing is lifted out of one by POSITION. An
# item leaves the span only when its text equals a text some release shipped. Every such
# text is recorded, as a sha256, in `owf/references/principles-history.md`.
# Equal means the item's words line by line, leading and trailing whitespace aside, and
# the number aside: renumbering is what an old audit did to them, and continuation
# indent follows the number's width. Anything else stays in the user span, whatever it
# looks like.
#
# PROVABLE OR NOT DONE. The split is performed only when every shipped item sits in ONE
# user span, or in `origin: workforce` blocks holding nothing else, and the origin
# markers balance. Otherwise the shipped items the file lacks go into a supplement block
# below everything, no existing byte changes, and the row says why every run.
#
# T2 COMES FIRST. The span being split is written verbatim to
# `.opencode/workforce/directives/operating-principles.md` and read back before SKILL.md
# is touched; a failed extraction writes nothing.
PRINCIPLES_MARKERS = ("<!-- WF-PRINCIPLES START", "<!-- WF-PRINCIPLES END -->")
SUPPLEMENT_MARKERS = ("<!-- WF-PRINCIPLES-SUPPLEMENT START", "<!-- WF-PRINCIPLES-SUPPLEMENT END -->")
LEDGER_MARKERS = ("<!-- WF-LEDGER-DOCTRINE START", "<!-- WF-LEDGER-DOCTRINE END -->")
HISTORY_REL = ("owf", "references", "principles-history.md")
GOP_HEADING = "## General Operating Principles"
ITEM_RX = re.compile(r"^(\d+)\. (.*)$")
ORIGIN_OPEN_RX = re.compile(r"^<!--\s*origin:\s*([A-Za-z-]+)\b[^\n]*-->[ \t]*$")
ORIGIN_CLOSE_RX = re.compile(r"^<!--\s*/origin\s*-->[ \t]*$")
HISTORY_ITEM_RX = re.compile(r"^- `([0-9a-f]{64})`", re.M)


def principle_items(lines):
    """[(first, end, number, text)] per numbered item. `end` is exclusive; `text` is the
    comparison form: the words after the number, each line stripped, joined by newlines."""
    out, i = [], 0
    while i < len(lines):
        m = ITEM_RX.match(lines[i])
        if not m:
            i += 1
            continue
        j = i + 1
        while j < len(lines) and lines[j].strip() and lines[j][:1] in " \t":
            j += 1
        text = "\n".join([m.group(2).strip()] + [l.strip() for l in lines[i + 1:j]])
        out.append((i, j, int(m.group(1)), text))
        i = j
    return out


def origin_spans(lines):
    """[(open, close, origin)] by line index, or None when the markers nest or do not pair."""
    out, cur = [], None
    for k, line in enumerate(lines):
        mo = ORIGIN_OPEN_RX.match(line)
        if mo:
            if cur is not None:
                return None
            cur = (k, mo.group(1).lower())
        elif ORIGIN_CLOSE_RX.match(line):
            if cur is None:
                return None
            out.append((cur[0], k, cur[1]))
            cur = None
    return None if cur is not None else out


def item_digest(text):
    """sha256 of an item's comparison form - what `principles-history.md` records."""
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def shipped_texts(wf):
    """The digest of every item text any release shipped, or None when unreadable."""
    hist = read(os.path.join(wf, *HISTORY_REL))
    if hist is None:
        return None
    return set(HISTORY_ITEM_RX.findall(hist))


def lone_marker(text, markers):
    """True when exactly one of a marker pair is present, line-anchored."""
    has = [bool(re.search(r"^" + re.escape(t), text, re.M)) for t in markers]
    return has[0] != has[1]


def _drop_block(text, markers):
    """`text` without a marker block and the blank line before it."""
    sp = span(text, markers)
    if sp is None:
        return text
    start = sp[0]
    while start > 0 and text[start - 1] == "\n" and (start < 2 or text[start - 2] == "\n"):
        start -= 1
    end = sp[1] + 1 if text[sp[1]:sp[1] + 1] == "\n" else sp[1]
    return text[:start] + text[end:]


def _renumbered(canon_lines, item, n):
    """One canonical item's own lines under a new number, continuation re-indented to it."""
    first, end, _num, _t = item
    head = ITEM_RX.match(canon_lines[first])
    pad = " " * len("%d. " % n)
    return ["%d. %s" % (n, head.group(2))] + [pad + l.strip() for l in canon_lines[first + 1:end]]


def _split_plan(lines, spans, items, shipped):
    """(matched, host_of, user_hosts, wf_hosts, why) - which items are shipped text, where
    each one sits, and every reason the split cannot be proved. `why` empty means provable."""
    matched = [it for it in items if item_digest(it[3]) in shipped]
    host_of = {}
    for it in matched:
        host_of[it] = next((sp for sp in spans or () if sp[0] < it[0] and it[1] <= sp[1]), None)
    if spans is None:
        return matched, host_of, [], [], ["its origin markers nest or do not pair"]
    hosts = [h for h in host_of.values() if h]
    user_hosts = sorted({h for h in hosts if h[2] == "user"})
    wf_hosts = sorted({h for h in hosts if h[2] == "workforce"})
    why = []
    if len(user_hosts) > 1:
        why.append("shipped items sit in %d separate user spans" % len(user_hosts))
    if any(h is None for h in host_of.values()):
        why.append("a shipped item sits outside any origin span")
    if any(h[2] not in ("user", "workforce") for h in hosts):
        why.append("a shipped item sits in a span of another origin")
    for sp in wf_hosts:
        covered = {k for it in matched if host_of[it] == sp for k in range(it[0], it[1])}
        if any(lines[k].strip() and k not in covered for k in range(sp[0] + 1, sp[1])):
            why.append("an `origin: workforce` block mixes shipped items with other text")
            break
    return matched, host_of, user_hosts, wf_hosts, why


def _supplement(inst, base, items, canon_lines, reason):
    """The unprovable path: the shipped items the file lacks go into a block below it."""
    present = {it[3] for it in items}
    missing = [it for it in principle_items(canon_lines) if it[3] not in present]
    if not missing:
        if base != inst:
            return ("SUPPLEMENT", "not split (%s); every shipped item is now present, "
                    "so the supplement block is removed" % reason, base, [])
        return ("SUPPLEMENTED", "not split (%s); every current shipped item is "
                "present, and the user span keeps its bytes" % reason, None, [])
    hazard = append_hazard(base)
    if hazard:
        return ("UNMANAGED", "not split (%s), and the %d missing shipped "
                "item(s) cannot be appended: %s" % (reason, len(missing), hazard), None, [])
    n = max([it[2] for it in items] or [0])
    body = ["%s - shipped items this constitution lacks. They are not "
            "in a WF-PRINCIPLES region because %s. Refreshed by every "
            "audit; nothing above is changed. -->"
            % (SUPPLEMENT_MARKERS[0], reason.replace("`", ""))]
    for k, it in enumerate(missing, 1):
        body += _renumbered(canon_lines, it, n + k)
    body.append(SUPPLEMENT_MARKERS[1])
    new = base.rstrip("\n") + "\n\n" + "\n".join(body) + "\n"
    if new == inst:
        return ("SUPPLEMENTED", "not split (%s); %d shipped item(s) are "
                "kept current in the supplement block below the user span"
                % (reason, len(missing)), None, [])
    return ("SUPPLEMENT", "not split (%s); %d missing shipped item(s) "
            "go into a supplement block below, every existing byte kept"
            % (reason, len(missing)), new, [])


def _longest_blank_run(lines):
    longest = run = 0
    for line in lines:
        run = run + 1 if not line.strip() else 0
        longest = max(longest, run)
    return longest


def _tidy(keep, longest):
    """The kept lines with outer blanks trimmed and no blank run longer than `longest`."""
    keep = list(keep)
    while keep and not keep[0].strip():
        keep.pop(0)
    while keep and not keep[-1].strip():
        keep.pop()
    tidy = []
    for line in keep:
        if not line.strip() and len(tidy) >= longest and all(
                not x.strip() for x in tidy[len(tidy) - longest:]):
            continue
        tidy.append(line)
    return tidy


def prove_split(before, lifted, new, canonical):
    """None when `new` is `before` with only the `lifted` lines taken out and the shipped
    region put in; otherwise what failed, naming the line.

    Outside the WF-PRINCIPLES region, the non-blank lines of `new` must be exactly the
    non-blank lines of `before` that were not lifted, in the same order, with nothing
    added but the template's `## General Operating Principles` heading. The region itself
    must be the shipped span byte for byte. Blank lines are the one thing a split may
    change.
    """
    sp = span(new, PRINCIPLES_MARKERS)
    if sp is None or new[sp[0]:sp[1]] != canonical:
        return "the rebuilt file does not carry the shipped WF-PRINCIPLES span exactly"
    want = [l for k, l in enumerate(before) if l.strip() and k not in lifted]
    got = [l for l in (new[:sp[0]] + new[sp[1]:]).split("\n") if l.strip()]
    i = 0
    for line in got:
        if i < len(want) and line == want[i]:
            i += 1
        elif line != GOP_HEADING:
            if i < len(want):
                return "the original line %r is missing or out of order" % want[i][:60]
            return "%r is in the rebuilt file and not in the original" % line[:60]
    if i < len(want):
        return "the original line %r is missing or out of order" % want[i][:60]
    return None


def migrate_operating_principles(inst, wf, canonical):
    """(state, detail, new_body, t2_blocks) for a constitution with no WF-PRINCIPLES region.

    States: MIGRATE (split or insert, provable), SUPPLEMENT (not provable; missing shipped
    items go below), SUPPLEMENTED (not provable and nothing to add), UNMANAGED (cannot
    write at all, with the reason). `t2_blocks` is [(first_line, last_line, block_text)]
    for every user span the write would change, 1-based.
    """
    if lone_marker(inst, PRINCIPLES_MARKERS) or lone_marker(inst, SUPPLEMENT_MARKERS):
        return ("NO-REGION", "installed copy carries one marker without its pair - REPORT "
                "and SKIP, never auto-repair (procedures/org.md step 5)", None, [])
    shipped = shipped_texts(wf)
    if not shipped:
        return ("UNMANAGED", "shipped %s is unreadable, so no item can "
                "be told from the user's own; nothing is moved" % "/".join(HISTORY_REL),
                None, [])
    canon_lines = canonical.split("\n")
    base = _drop_block(inst, SUPPLEMENT_MARKERS)
    lines = base.split("\n")
    spans = origin_spans(lines)
    items = principle_items(lines)
    matched, host_of, user_hosts, wf_hosts, why = _split_plan(lines, spans, items, shipped)
    if why:
        return _supplement(inst, base, items, canon_lines, "; ".join(why))

    edits = []                       # (start, end_exclusive, replacement lines, t2 block)
    lifted = set()                   # line indices of `lines` the split takes out on purpose
    for sp in wf_hosts:
        start = sp[0] - 1 if sp[0] > 0 and not lines[sp[0] - 1].strip() else sp[0]
        edits.append((start, sp[1] + 1, [], None))
        lifted.update(range(sp[0], sp[1] + 1))
    placed = False
    for sp in user_hosts:            # at most one, by the plan
        o, c = sp[0], sp[1]
        removed = {k for it in matched if host_of[it] == sp for k in range(it[0], it[1])}
        content = range(o + 1, c)
        nonblank = [k for k in content if lines[k].strip() and k not in removed]
        lift_heading = bool(nonblank) and lines[nonblank[0]] == GOP_HEADING
        if lift_heading:
            removed.add(nonblank[0])
        tidy = _tidy([lines[k] for k in content if k not in removed],
                     _longest_blank_run(lines[k] for k in content))
        lifted |= removed
        repl = ([GOP_HEADING, ""] if lift_heading else []) + canon_lines
        if any(l.strip() for l in tidy):
            repl += ["", lines[o]] + tidy + [lines[c]]
        else:
            lifted |= {o, c}         # nothing of the user's is left, so the span goes too
        edits.append((o, c + 1, repl, (o + 1, c + 1, "\n".join(lines[o:c + 1]))))
        placed = True
    if not placed:
        heads = [k for k, l in enumerate(lines) if l == GOP_HEADING
                 and not any(s[0] < k < s[1] for s in spans)]
        if heads:
            h = heads[0]
            tail = [""] if h + 1 < len(lines) and lines[h + 1].strip() else []
            edits.append((h + 1, h + 1, [""] + canon_lines + tail, None))
        else:
            hazard = append_hazard(base)
            if hazard:
                return ("UNMANAGED", "no region, and the shipped items cannot be appended: "
                        "%s" % hazard, None, [])
            end = len(lines) - 1 if lines and lines[-1] == "" else len(lines)
            while end > 0 and not lines[end - 1].strip():
                end -= 1
            heading = [] if any(l == GOP_HEADING for l in lines) else [GOP_HEADING, ""]
            edits.append((end, len(lines), [""] + heading + canon_lines + [""], None))
    before = list(lines)
    for start, end, repl, _b in sorted(edits, key=lambda e: e[0], reverse=True):
        lines[start:end] = repl
    new = "\n".join(lines)
    # THE PROOF, on the file as it would be written (source 764-767). The old proof
    # compared the kept lines with a list built from those same lines, so it could not
    # fail, and a splice that dropped the user's own items still read "byte-identical"
    # (review of the 1.63.0 fix batch, finding 4).
    unproved = prove_split(before, lifted, new, canonical)
    if unproved:
        return ("UNMANAGED", "the split could not be proved (%s); nothing is moved"
                % unproved, None, [])
    moved = sum(1 for it in matched if host_of[it] in user_hosts)
    how = ("%d shipped item(s) lifted out of the user span, which keeps every other line"
           % moved if user_hosts else
           "no shipped item in any user span; the region is inserted")
    if wf_hosts:
        how += "; %d workforce block(s) holding only shipped items removed" % len(wf_hosts)
    if base != inst:
        how += "; the supplement block is replaced by the region"
    return ("MIGRATE", how, new, [e[3] for e in edits if e[3]])


def migrate_append_region(inst, wf, canonical):
    """(state, detail, new_body, []) - a customized data skill gains its region at the end."""
    hazard = append_hazard(inst)
    if hazard:
        return ("UNMANAGED", "customized, no machine-owned region, and one cannot be "
                "appended: %s. A customized Core skill is never overwritten "
                "(audit-setup.md § Step 0.3, state 3)" % hazard, None, [])
    return ("MIGRATE", "customized, no machine-owned region; the shipped region is appended "
            "below it, every existing byte kept", inst.rstrip("\n") + "\n\n" + canonical + "\n", [])


def extract_first(root, blocks, source_text, eol="\n"):
    """T2: every block in `blocks` is in the directives file, verbatim, before a write.

    Returns (ok, detail). Appends only; an existing extraction is never rewritten.
    `source_text` is SKILL.md exactly as it is on disk, and every block in `blocks` is in
    that same form, CRLF included, so what lands here is the user's bytes and not a
    re-encoding of them. The file is written by `ledger.atomic_write`, so a symlinked
    `directives/` that leads outside the project is refused rather than followed.
    """
    import datetime
    import hashlib
    rel = OP_REL.replace(os.sep, "/")
    path = os.path.join(root, *(DIRECTIVES_REL + ("operating-principles.md",)))
    prior, _prior_eol, err = _ledger().read_exact(path)
    if err:
        return False, "T2 extraction target %s %s" % (os.path.relpath(path, root), err)
    todo = [b for b in blocks if b[2] not in (prior or "")]
    if not todo:
        return True, "%d of %d span(s) already extracted verbatim" % (len(blocks), len(blocks))
    today = datetime.date.today().isoformat()
    if prior is None:
        sha = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
        head = ("# Directives extracted from `operating-principles`\n\n"
                "Extracted %s by `%s`, before the WF-PRINCIPLES split.\n"
                "Source: `%s` (sha %s).\n\n"
                "%d immutable block(s), verbatim and in original order.\n\n---\n"
                % (today, PROG, rel, sha, len(todo)))
        out = head.replace("\n", eol)
    else:
        out = prior.rstrip("\r\n") + (eol + eol + "---" + eol)
    for _a, _b, text in todo:
        # Cited where the span sits in the file as it is on disk now, never in a working copy.
        a = source_text[:source_text.find(text)].count("\n") + 1 if text in source_text else _a
        b = a + text.count("\n")
        out += ("%s<!-- extracted: %s:%d-%d | by %s %s, before the "
                "WF-PRINCIPLES split -->%s%s%s"
                % (eol, rel, a, b, PROG, today, eol, text, eol))
    try:
        _ledger().atomic_write(root, path, out.encode("utf-8"), makedirs=True)
    except OSError as exc:
        return False, "T2 extraction to %s failed: %s" % (os.path.relpath(path, root),
                                                          exc.strerror)
    back = (raw_bytes(path) or b"").decode("utf-8", "replace")
    if back != out:
        return False, "T2 extraction read back different bytes - nothing else is written"
    return True, "%d of %d span(s) extracted verbatim to %s" % (
        len(blocks), len(blocks), os.path.relpath(path, root))


def _user_blocks(text):
    lines = text.split("\n")
    return ["\n".join(lines[o:c + 1]) for o, c, origin in (origin_spans(lines) or ())
            if origin == "user"]


def migrate_write(root, wf, entry, path, new_body, t2, repin=None, sections=None):
    """Perform one MIGRATE or SUPPLEMENT, T2 first, and prove it. (ok, detail).

    `new_body` and every block in `t2` are in the file's own line ends already
    (`evaluate` converts them). The write is atomic, so a failed write leaves the old
    bytes where they were; a read-back that disagrees puts them back the same way and
    says whether that worked.

    ADAPTATION 6: `wf-stamp.repin` is the `repin` parameter (GAP 2). When the directives
    mirror changed and no `repin` was supplied, the row names the pins it could not move
    and fails, which is the source's verdict for a pin left naming the old sha.
    """
    before = raw_bytes(path)
    if before is None:
        return False, "unreadable before the write"
    try:
        before_text = before.decode("utf-8")
    except UnicodeDecodeError:
        return False, "stopped decoding as UTF-8 between the read and the write; nothing written"
    eol = "\r\n" if "\r\n" in before_text else "\n"
    detail = "no sacred span changed"
    mirror = os.path.join(root, *(DIRECTIVES_REL + ("operating-principles.md",)))
    mirror_before = _sha256(raw_bytes(mirror))
    if t2:
        ok, detail = extract_first(root, t2, before_text, eol)
        if not ok:
            return False, detail + "; SKILL.md not written"
    # THE EXTRACTION MOVED A FILE HANDBOOKS PIN, AND THIS RUN IS WHAT MOVED IT (source
    # 866-882). Appending to the directives file changes its sha, and every handbook
    # whose `## Directives` pinned the old sha stops on DIRECTIVE-DRIFT at its next
    # spawn. `wf-stamp.repin` moves exactly the pins that equalled the sha measured just
    # before this run's own write, so a pin that was already stale stays for a person to
    # judge. It runs HERE, straight after the extraction and before the SKILL.md write.
    unpinned = []
    mirror_after = _sha256(raw_bytes(mirror))
    if mirror_before and mirror_after and mirror_before != mirror_after:
        rel = os.path.relpath(mirror, root).replace(os.sep, "/")
        if repin is None:
            unpinned = ["every handbook that pinned %s (wf-stamp is not ported - GAP 2)"
                        % rel]
            detail += "; no handbook pin was moved"
        else:
            results = repin(root, rel, mirror_before, mirror_after)
            done = [n for n, err in results if err is None]
            unpinned = ["%s (%s)" % (n, err) for n, err in results if err is not None]
            detail += ("; re-pinned %d handbook(s) to the extracted file's new sha"
                       % len(done) + (": %s" % ", ".join(done) if done else ""))
    want_bytes = new_body.encode("utf-8")
    try:
        write(root, path, new_body)
    except OSError as exc:
        return False, "not written, the file keeps its bytes: %s" % exc.strerror
    back = raw_bytes(path) or b""
    state = evaluate(root, wf, entry, sections, repin)[0]
    back_lf = back.decode("utf-8", "replace").replace("\r\n", "\n")
    before_lf = before_text.replace("\r\n", "\n")
    changed = {b[2].replace("\r\n", "\n") for b in t2}
    lost = [b for b in _user_blocks(before_lf) if b not in changed and b not in back_lf]
    want = "CURRENT" if span(back_lf, entry["region"]) else "SUPPLEMENTED"
    if back != want_bytes or state != want or lost:
        try:
            write(root, path, before_text)
            restored = "the original bytes are restored"
        except OSError as exc:
            restored = "and restoring the original FAILED (%s)" % exc.strerror
        if raw_bytes(path) != before:
            restored = ("and the file does NOT hold its original bytes - restore it from "
                        "version control")
        return False, ("%s; read back %s (want %s), %d other user "
                       "span(s) changed - %s" % (detail, state, want, len(lost), restored))
    kept = len(_user_blocks(before_lf)) - len(changed)
    detail = "%s; %d other user span(s) byte-identical" % (detail, kept)
    if unpinned:
        return False, ("%s; and these pins still name the old sha: "
                       "%s" % (detail, ", ".join(unpinned)))
    return True, detail


def write_and_prove(root, wf, entry, path, new_body, materialize=False, sections=None,
                    repin=None):
    """Write one companion's new body and prove the result. (ok, state_read_back).

    MATERIALIZING CREATES THE DIRECTORY; REFRESHING NEVER DOES. A refresh whose parent is
    missing is a target that moved under the run, and `makedirs` would turn that into a
    confident write to a path nobody named.

    WRITE THROUGH A SYMLINK, NEVER OVER IT, AND NEVER OUT OF THE PROJECT. `write` renames
    a temp file over the link's TARGET, so the link survives, and it refuses a target
    that resolves outside the root: a Core skill symlinked into a shared tree is another
    project's file, and this run was not pointed at that project.

    READ BACK WITH THIS MODULE'S OWN READER. A generator that cannot verify its own
    output has not finished. A MATERIALIZED companion must read back CURRENT or name a
    precondition (UNMANAGED, NO-REGION); what this read-back must establish is that the
    FILE IS THERE AND PARSES - anything stricter would fail every successful creation,
    which is the always-fails-so-nobody-reads-it defect the source already carries a
    scar from.

    ONE DEFINITION, TWO CALLERS: `main`'s `--execute` report and `refresh_drifted`. An
    audit's refresh and a session start's must write and prove identically, or the two
    paths drift and the cheaper one wins by being the one that actually runs. The
    OSError from the write itself is NOT caught here: each caller reports it in its own
    voice.
    """
    write(root, path, new_body, makedirs=materialize)
    if raw_bytes(path) != new_body.encode("utf-8"):
        raise OSError(0, "read back different bytes from the ones written")
    back_state = evaluate(root, wf, entry, sections, repin)[0]
    ok = (back_state == "CURRENT"
          or (materialize and back_state in ("UNMANAGED", "NO-REGION")))
    if ok and materialize:
        fm_ok, why = frontmatter_ok(load(path)[0] or "")
        if not fm_ok:
            ok, back_state = False, "unloadable frontmatter (%s)" % why
    return ok, back_state


def refresh_drifted(root, wf=None, sections=None, repin=None):
    """Refresh every machine-owned region whose bytes differ from shipped source.
    ([(name, detail)], [failure lines]) - it creates nothing and writes nothing else.

    THE REFRESH HALF OF `--execute` WITHOUT ITS REPORT, so a session-start heal carrier
    can run this decision instead of a second copy of it. `/org`'s dispatch rungs are a
    byte-canonical region and `--execute` was their only producer, run by the audit alone
    - so a rung a release changed reached no project until somebody audited it.

    DRIFTED ONLY, and that is the narrowing that makes it safe to run unattended. An
    ABSENT companion is materialized by the audit and never here: a session start is not
    the place to create a skill a project has never had, and `--execute`'s own read-back
    accepts an UNMANAGED result for a creation, which is a judgement that belongs with a
    report somebody is reading. UNMANAGED, NO-REGION, INCOMPLETE, MIGRATE, SUPPLEMENT
    and UNDECODABLE are all left exactly as they are. The region rules are `evaluate`'s,
    unchanged: a customized Core skill is never overwritten, a lone marker is reported
    and skipped, and nothing outside the marker pair is touched.
    """
    wf = wf or wf_source_root()
    refreshed, failures = [], []
    for entry in CORE:
        state, detail, path, new_body, _t2 = evaluate(root, wf, entry, sections, repin)
        if state != "DRIFTED" or new_body is None:
            continue
        try:
            ok, back_state = write_and_prove(root, wf, entry, path, new_body,
                                             sections=sections, repin=repin)
        except OSError as exc:
            failures.append("%s: not written, the file keeps its bytes "
                            "(%s)" % (entry["name"], exc.strerror))
            continue
        if ok:
            refreshed.append((entry["name"], detail))
        else:
            failures.append("%s: refreshed and read back %s" % (entry["name"], back_state))
    return refreshed, failures


def evaluate(root, wf, entry, sections=None, repin=None):
    """One row: (state, detail, installed_path, new_body_or_None, t2_blocks).

    `new_body` and the `t2` block texts come back in the installed file's own line ends.
    The installed file is read strictly (`load`): one that does not decode is
    UNDECODABLE, named, and never written, and one that mixes CRLF and LF is never
    rewritten, because no rewrite of either can keep every byte of an `origin: user`
    span it does not touch.

    `sections` and `repin` are ADAPTATIONS 4 and 6: the two missing wave-4 modules.
    """
    inst_path = os.path.join(root, *(SKILLS_REL + (entry["name"], "SKILL.md")))
    inst, eol, err = load(inst_path)
    if err:
        return ("UNDECODABLE",
                "%s %s - refused: nothing is migrated, "
                "refreshed or appended until it is saved as UTF-8"
                % (os.path.relpath(inst_path, root), err),
                inst_path, None, [])
    row = _evaluate_text(root, wf, entry, inst_path, inst, sections, repin)
    state, detail, _path, new_body, t2 = row
    if new_body is None or inst is None or eol == "\n":
        return row
    if eol is None:
        return ("UNMANAGED",
                "%s - but the file mixes CRLF and LF line ends, so no rewrite can keep "
                "every line's bytes; nothing is written" % detail,
                inst_path, None, [])
    return (state, detail, inst_path, new_body.replace("\n", eol),
            [(a, b, text.replace("\n", eol)) for a, b, text in t2])


def _evaluate_text(root, wf, entry, inst_path, inst, sections=None, repin=None):
    """`evaluate` on the installed text with LF line ends; None when there is no file."""
    if inst is None:
        # ABSENT IS THIS MODULE'S JOB NOW, AND THAT IS THE FIX, NOT AN EXPANSION OF
        # SCOPE (source 1022-1049). Step 0.3 was PROSE, the invariant only COUNTED, and
        # absence therefore had ZERO owners. Giving it one owner is what removes the
        # disagreement: the refresh path and the create path read the same shipped
        # source through the same `span()`, so a `/org` this module creates and one it
        # later refreshes cannot drift apart.
        #
        # MEASURED 2026-09-11: a two-hour audit on a fresh project on a remote host
        # finished with no org SKILL.md. Nothing failed - the row printed its
        # precondition and the run returned 0, because an absent companion was "a
        # reported state with a named reason."
        builder = globals().get(entry.get("materialize") or "")
        if builder is None:
            return ("UNPRODUCIBLE",
                    "no SKILL.md and no shipped producer for this companion - "
                    "`audit-setup.md` Step 0.3 must materialize it by hand",
                    inst_path, None, [])
        body = builder(wf)
        if body is None:
            return ("UNREADABLE",
                    "no SKILL.md, and the shipped doctrine it would be built from is "
                    "unreadable - a companion assembled from half its source is worse "
                    "than an absence somebody can see",
                    inst_path, None, [])
        return ("ABSENT", "no SKILL.md; a producer exists for it", inst_path, body, [])

    src_path = os.path.join(wf, *entry["source"])
    src = read(src_path)
    if src is None:
        return ("UNREADABLE", "shipped source %s unreadable" % os.path.join(*entry["source"]),
                inst_path, None, [])

    src_span = span(src, entry["region"])
    if src_span is None:
        return ("UNREADABLE",
                "shipped %s carries no canonical span "
                "between %r and its END marker" % (os.path.join(*entry["source"]),
                                                   entry["region"][0]),
                inst_path, None, [])
    canonical = src[src_span[0]:src_span[1]]
    inst_span = span(inst, entry["region"])

    # A DATA-SKILL COMPANION GAINS WHAT ITS CONTRACT LACKS, AND NOTHING ELSE (source
    # 1066-1094). The file is customized and is never overwritten, but a required
    # contract section it is missing can be APPENDED from shipped source without
    # touching one byte that is already there. Without this, a copy authored before a
    # section became required fails the data-skill contract on every verify, and
    # nothing could clear it.
    if entry.get("contract") == "data-skill":
        gaps = contract_gaps(inst, sections)
        if gaps is None:
            return ("UNMANAGED",
                    "customized, and whether it lacks a required contract section "
                    "cannot be decided: wf-conform's DATA_SKILL_SECTIONS is not ported "
                    "(GAP 1); pass sections= to evaluate()",
                    inst_path, None, [])
        if gaps:
            builder = globals().get(entry.get("materialize") or "")
            shipped = builder(wf) if builder else None
            blocks = [shipped_section(shipped or "", h) for h in gaps]
            why_not = append_hazard(inst)
            if any(b is None for b in blocks) or why_not:
                return ("UNMANAGED",
                        "customized, and missing contract section(s) %s that cannot "
                        "be appended: %s"
                        % (gaps, why_not or "the shipped template carries no text for them"),
                        inst_path, None, [])
            new_body = (inst.rstrip("\n") + "\n\n" + APPEND_NOTE + "\n\n"
                        + "\n\n".join(blocks) + "\n")
            if inst_span is None and not lone_marker(inst, entry["region"]):
                new_body += "\n" + canonical + "\n"
            return ("INCOMPLETE",
                    "customized; missing %s - append from shipped "
                    "source, every existing byte kept" % ", ".join(gaps),
                    inst_path, new_body, [])

    if inst_span is None:
        migrate = globals().get(entry.get("migrate") or "")
        if migrate is None or lone_marker(inst, entry["region"]):
            return ("NO-REGION",
                    "installed copy carries no marker pair (or only one of the two) - "
                    "REPORT and SKIP, never auto-repair (procedures/org.md step 5)",
                    inst_path, None, [])
        state, detail, new_body, t2 = migrate(inst, wf, canonical)
        return (state, detail, inst_path, new_body, t2)

    current = inst[inst_span[0]:inst_span[1]]
    if current == canonical:
        return ("CURRENT", "region matches shipped (%d "
                           "%ss)" % (count_units(current), entry["unit"]),
                inst_path, None, [])

    detail = ("region differs from shipped "
              "(%d %ss installed vs %d shipped)"
              % (count_units(current), entry["unit"], count_units(canonical)))
    new_body = inst[:inst_span[0]] + canonical + inst[inst_span[1]:]
    return ("DRIFTED", detail, inst_path, new_body, [])


# -- the Strategic Objective: detect the placeholder, and draft over it -------
# `materialize_operating_principles` leaves the template's placeholder in place and its
# docstring called that "the audit's own instruction to fill it" - and no audit step
# filled it. On a customer host (1.59.1) a Lead's first cold-read probe FAILED against
# the placeholder, which the failure-attribution gate then charged to the handbook.
# `--objective` is the detector (a run PRECONDITION); `--draft-objective` is the heal.
#
# THE DRAFT IS NEVER WRITTEN INSIDE AN `origin: user | immutable: true` SPAN. That marker
# says the user wrote the words: T2 extraction lifts such a span verbatim as a user
# directive and the directives guard treats it as one, so a model's draft inside it
# would be frozen and later quoted back as the user's. It goes into an
# `origin: workforce | modifiable: true` span carrying `drafted-by:`, which the user
# overturns by editing and ratifies by changing that opener to the user marker.
USER_SPAN_RX = re.compile(
    r"^<!--\s*origin:\s*user\b[^>]*immutable:\s*true[^>]*-->$(.*?)^<!--\s*/origin\s*-->$",
    re.S | re.M)
DRAFTED_RX = re.compile(r"^<!--\s*origin:\s*workforce\b[^>]*\bdrafted-by:", re.M)
OBJ_HEADING = "## Strategic Objective"
OP_REL = os.path.join(*SKILLS_REL + ("operating-principles", "SKILL.md"))


def objective_placeholder(wf):
    """The template's placeholder text, read from shipped `templates.md` - never restated."""
    body = materialize_operating_principles(wf) or ""
    i = body.find(OBJ_HEADING + "\n")
    j = body.find("\n<!-- /origin -->", i)
    return body[i + len(OBJ_HEADING) + 1:j].strip() if i >= 0 and j > i else None


def _flat(text):
    return " ".join((text or "").split())


def objective_state(root, wf):
    """(state, detail, path, text, placeholder-span-match-or-None)."""
    path = os.path.join(root, OP_REL)
    text, _eol, err = load(path)
    ph = objective_placeholder(wf)
    if err:
        return "UNREADABLE", "%s %s" % (OP_REL, err), path, None, None
    if text is None:
        return "ABSENT", "no operating-principles/SKILL.md", path, None, None
    if ph is None:
        return "UNREADABLE", "the shipped templates.md placeholder cannot be read", path, text, None
    if DRAFTED_RX.search(text):
        return "DRAFTED", "a workforce-drafted objective is in place, not yet ratified", path, text, None
    if OBJ_HEADING not in text:
        return "ABSENT", "no `%s` section" % OBJ_HEADING, path, text, None
    for m in USER_SPAN_RX.finditer(text):
        if _flat(ph) in _flat(m.group(1)):
            return "PLACEHOLDER", "the section still holds the template's placeholder", path, text, m
    if _flat(ph) in _flat(text):
        return "PLACEHOLDER", "the template's placeholder sits outside any span", path, text, None
    return "FILLED", "the section holds an objective", path, text, None


def draft_objective(root, wf, draft, by, execute):
    """Write `draft` over the placeholder. Exit code; never overwrites a filled objective."""
    state, detail, path, text, m = objective_state(root, wf)
    rel = os.path.relpath(path, root)
    if state in ("DRAFTED", "FILLED"):
        print("objective          %s · %s · not overwritten - %s" % (state, rel, detail))
        return 0
    if state != "PLACEHOLDER" or m is None:
        print("objective          %s · %s · cannot draft: %s" % (state, rel, detail),
              file=sys.stderr)
        return 1
    draft = (draft or "").strip()
    if (not draft or re.search(r"^<!--", draft, re.M)
            or _flat(objective_placeholder(wf)) in _flat(draft)):
        print("%s --draft-objective: the draft is empty, carries a comment marker, "
              "or is the placeholder itself" % PROG, file=sys.stderr)
        return 2
    # `>` in the provenance would close the comment early and leave the span unopened.
    opener = ("<!-- origin: workforce | modifiable: true | drafted-by: "
              "%s -->" % " ".join(re.sub(r"[<>]", "", by).split()))
    later = len(USER_SPAN_RX.findall(text[m.end():]))
    # The placeholder is shipped template text, not the user's words, so the whole span
    # is replaced. Its directives row then reads MISSING. Sacred blocks after it keep
    # their rows, because rows are keyed by content and their CONTENT is untouched - the
    # read-back below proves it byte-for-byte.
    heading = OBJ_HEADING + "\n" if OBJ_HEADING in m.group(1) else ""   # template shape
    new = text[:m.start()] + "%s\n%s%s\n<!-- /origin -->" % (opener, heading, draft) + text[m.end():]
    how = ("placeholder span replaced; %d later sacred block(s) keep their bytes and "
           "keep their rows, which are keyed by content" % later if later else
           "placeholder span replaced; no later sacred block moved")
    if not execute:
        print("objective          PLACEHOLDER · %s · would draft - %s" % (rel, how))
        for line in (opener + "\n" + draft).splitlines():
            print("  | %s" % line)
        print("  write with: --execute")
        return 0
    eol = load(path)[1]
    if eol is None:
        print("objective          PLACEHOLDER · %s · cannot draft: the file mixes CRLF and LF "
              "line ends, so no rewrite can keep the other sacred blocks' bytes" % rel,
              file=sys.stderr)
        return 1
    try:
        write(root, path, new, eol)       # atomic; through a symlink, never over it
    except OSError as exc:
        print("objective          FAILED · %s · not written, the file keeps its bytes: %s"
              % (rel, exc.strerror), file=sys.stderr)
        return 1
    back = objective_state(root, wf)
    kept = [s for s in USER_SPAN_RX.findall(text)
            if _flat(objective_placeholder(wf)) not in _flat(s)]
    ok = back[0] == "DRAFTED" and all(s in USER_SPAN_RX.findall(back[3] or "") for s in kept)
    print("objective          %s · %s · %s · read back "
          "%s, %d other sacred block(s) byte-identical"
          % ("drafted" if ok else "FAILED", rel, how, back[0], len(kept)))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Refresh the Core skills' machine-owned regions from shipped source.\n\n"
            "  (default)   report every Core skill's refresh state; exit 1 while one is absent\n"
            "  --execute   refresh, materialize, append or migrate. A migration extracts the\n"
            "              user's spans verbatim to .opencode/workforce/directives/ first.\n"
            "              Re-pinning the handbooks that named that file's old sha needs\n"
            "              wf-stamp, which is not ported (GAP 2): a migration that changes\n"
            "              the file reports the pins it could not move and fails\n"
            "  --objective / --draft-objective   the Strategic Objective"))
    ap.add_argument("--root", default=os.environ.get("OWF_PROJECT_DIR") or os.getcwd())
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--objective", action="store_true",
                    help="report the Strategic Objective's state; exit 1 while unfilled")
    ap.add_argument("--draft-objective", metavar="FILE",
                    help="draft the objective from FILE ('-' = stdin) over the placeholder")
    ap.add_argument("--by", default="owf audit",
                    help="provenance written into the drafted span's opener")
    args = ap.parse_args()
    if args.objective or args.draft_objective:
        root = os.path.abspath(args.root)
        if args.draft_objective:
            src = (sys.stdin.read() if args.draft_objective == "-"
                   else read(args.draft_objective))
            if src is None:
                print("%s: cannot read %s" % (PROG, args.draft_objective), file=sys.stderr)
                return 2
            return draft_objective(root, wf_source_root(), src, args.by, args.execute)
        state, detail, path, _t, _m = objective_state(root, wf_source_root())
        print("objective          %s · %s · %s" % (state, os.path.relpath(path, root), detail))
        return 1 if state in ("PLACEHOLDER", "ABSENT", "UNREADABLE") else 0

    root = os.path.abspath(args.root)
    wf = wf_source_root()
    if not os.path.isdir(os.path.join(root, ".opencode")):
        # NEVER 0 ON AN UNREADABLE TARGET - a validator exiting clean on a tree it could
        # not open reports health it did not measure.
        print("%s: no .opencode under %s" % (PROG, root), file=sys.stderr)
        return 2

    ver = installed_version()
    print("%s - %s" % (PROG, root))
    print("  shipped source: %s  ·  version "
          "%s\n" % (wf, ver if ver else "<unreadable - no staleness claim made>"))

    refreshed = unrefreshed = current = appended = 0
    materialized = absent = migrated = supplemented = 0
    failed = False
    print("CORE SKILLS")
    for entry in CORE:
        state, detail, path, new_body, t2 = evaluate(root, wf, entry)
        name = entry["name"]

        if state == "CURRENT":
            current += 1
            print("  = %-22s current   %s" % (name, detail))
            continue

        if state == "INCOMPLETE":
            # APPEND-ONLY, and proven so: the read-back requires the file to START with
            # every byte it had before, and to carry no contract gap afterwards.
            if not args.execute:
                unrefreshed += 1
                print("  ~ %-22s %-10s %s - would append" % (name, state, detail))
                continue
            try:
                write(root, path, new_body)
            except OSError as exc:
                failed = True
                unrefreshed += 1
                print("  ! %-22s FAILED    not written, the file keeps its bytes: %s"
                      % (name, exc.strerror), file=sys.stderr)
                continue
            back = raw_bytes(path)
            if back != new_body.encode("utf-8") or contract_gaps(load(path)[0] or ""):
                failed = True
                unrefreshed += 1
                print("  ! %-22s FAILED    appended and read back with a contract gap "
                      "or changed bytes - not counted" % name, file=sys.stderr)
                continue
            appended += 1
            print("  + %-22s appended  "
                  "%s (from shipped source; the customized text above is unchanged)"
                  % (name, detail.split("; missing ", 1)[-1].split(" - ")[0]))
            continue

        if state == "SUPPLEMENTED":
            # Named every run: the shipped items arrived, and the reason the file has no
            # region is still true. Not a failure and not silent.
            supplemented += 1
            print("  = %-22s supplemented %s" % (name, detail))
            continue

        if state in ("MIGRATE", "SUPPLEMENT"):
            if not args.execute:
                unrefreshed += 1
                print("  ~ %-22s %-10s %s - would %s"
                      % (name, state, detail,
                         "migrate" if state == "MIGRATE" else "supplement"))
                continue
            ok, why = migrate_write(root, wf, entry, path, new_body, t2)
            if not ok:
                failed = True
                unrefreshed += 1
                print("  ! %-22s FAILED    %s" % (name, why), file=sys.stderr)
                continue
            if state == "MIGRATE":
                migrated += 1
                print("  + %-22s migrated  %s · %s" % (name, detail, why))
            else:
                supplemented += 1
                print("  + %-22s supplemented %s · %s" % (name, detail, why))
            if t2:
                print("      the split changed a sacred span: re-stamp the directives rows "
                      "so `.directives.sha` follows it")
            continue

        if state in ("DRIFTED", "ABSENT"):
            verb, past = (("refresh", "refreshed") if state == "DRIFTED"
                          else ("materialize", "materialized"))
            if not args.execute:
                unrefreshed += 1
                if state == "ABSENT":
                    absent += 1
                print("  ~ %-22s %-9s %s - would %s" % (name, state, detail, verb))
                continue
            try:
                # THE WRITE, THE SYMLINK RULE AND THE READ-BACK ARE `write_and_prove`'s,
                # shared with `refresh_drifted` so that what an audit refreshes and what a
                # session start refreshes cannot come apart.
                ok, back_state = write_and_prove(root, wf, entry, path, new_body,
                                                 materialize=(state == "ABSENT"))
                if not ok:
                    failed = True
                    unrefreshed += 1
                    print("  ! %-22s FAILED    %s and read back "
                          "%s - not counted" % (name, past, back_state), file=sys.stderr)
                    continue
                if verb == "materialize":
                    materialized += 1
                else:
                    refreshed += 1
                print("  + %-22s %-13s %s" % (name, past, detail))
            except OSError as exc:
                failed = True
                unrefreshed += 1
                print("  ! %-22s FAILED    %s" % (name, exc.strerror), file=sys.stderr)
            continue

        # ABSENT / UNMANAGED / NO-REGION / UNREADABLE all land here, and each one PRINTS
        # ITS PRECONDITION. The invariant is NOT upheld only when an unrefreshed row
        # cites nothing - the uncited-refusal shape the other invariants use, so a run
        # cannot skip the refresh silently and still close clean.
        unrefreshed += 1
        if state in ("UNPRODUCIBLE", "UNREADABLE") and not os.path.exists(path):
            absent += 1
        if state == "UNDECODABLE":
            # NEVER 0 ON A FILE THIS RUN COULD NOT READ - the rule `main` states for the
            # tree, applied to the one file. The row names the file and the byte.
            failed = True
            print("  ! %-22s %-9s %s" % (name, state, detail), file=sys.stderr)
            continue
        print("  ~ %-22s %-9s %s" % (name, state, detail))

    total = len(CORE)
    # MATERIALIZED AND REFRESHED ARE PRINTED APART: a run that created three companions
    # and a run that refreshed three regions are different events, and one number cannot
    # tell a reader which happened.
    print("\nINV-CORE  %d core skill(s) · current %d · refreshed %d "
          "· materialized %d · appended %d · unrefreshed %d "
          "· absent %d · migrated %d · supplemented %d "
          "· each unrefreshed names its precondition"
          % (total, current, refreshed, materialized, appended, unrefreshed,
             absent, migrated, supplemented))
    if not args.execute and unrefreshed:
        print("Re-run with --execute to materialize the absent companions and refresh the "
              "machine-owned regions. A row reading UNMANAGED or NO-REGION is not "
              "refreshed by --execute either: it names the precondition instead, because "
              "a customized Core skill is never overwritten.")
    # AN ABSENT CORE COMPANION IS A NON-ZERO EXIT IN BOTH MODES (source 1411-1422). The
    # companion is owed and not there. Report mode exits 1; `--execute` exits 1 only if
    # creating it then failed, which is the actionable distinction between "not done yet"
    # and "cannot be done."
    return 1 if (failed or absent) else 0


if __name__ == "__main__":
    sys.exit(main())
