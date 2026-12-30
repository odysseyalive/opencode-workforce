#!/usr/bin/env python3
"""passages - which template passages each handbook holds, named by ID and hash.

Ported from `workforce/bin/wf-passages` (833 lines, wave 4). The source's defect, kept
word for word: `wf-due` decided "is this handbook current?" from its one
`workforce-version:` stamp and its tier. A stamp says which release last wrote the
handbook, and says it about the whole file, so a handbook stamped old that already held
the current text was sent to audit, and an audit that rewrote one paragraph had to
restamp everything or nothing.

A PASSAGE is a unit of template text a handbook is written from. Its ID is derived from
the template's own headings, so a hand edit of the text keeps the ID and changes only
the hash:

  copied   the text inside a role template's ```markdown fence, one passage per `## `
           heading. ID `<role>.<heading>` (`lead.guardrails`, `ic.reporting`). A
           handbook holds this text, placeholders filled, so it can be MATCHED in a
           handbook's own words.
  rule     everything else in a template section: the prose that says how a handbook is
           written, the fences, the author notes. ID `rules.<section>`. A handbook never
           holds this text, so it is never matched; only a step that wrote the handbook
           from it can record it.

WHAT A HANDBOOK HOLDS, in order of evidence:

  recorded  the `<!-- passages: <id>=<hash> ... -->` line in its ORG-RECORD, written by
            the step that wrote the text, through `--record` here. `<id>=?` records a
            passage nobody could tell.
  legacy    no such line. The `workforce-version:` stamp is read as the OLDEST text the
            handbook can hold, never the newest. A passage whose text has not changed
            since that release is held. One that changed is matched: the units of text
            that tell its versions apart are searched for in the handbook. Current text
            found is current; an older version's text found is stale; nothing found is
            missing when the passage did not exist at the stamp, and UNKNOWN otherwise.
            An older unit whose pattern also matches a current unit's text is evidence
            only while that current unit is absent. A rule passage that changed is always
            UNKNOWN. Nothing is guessed current.

A RECORD MEANS RECONCILED, NOT VERBATIM. `<id>=<hash>` says the handbook was brought
into line with that version of the passage and a probe then passed it, in its own words
or the template's. AN ADD-ONLY CHANGE NAMED WITH `--passage` IS ACCEPTED IN OWN WORDS:
when the version the text holds is wholly kept in the current one, which only added to
it, and the text holds no unit any version has since removed or changed, a registered
handbook named with `--passage` is recorded at the current hash, provided the day its
probe passed is not before the day the release that shipped the current version is
dated. `--all` gets no such exception, and neither does a staged draft.

EXIT CODES: 0 = done, 1 = something refused, unreadable, or (report mode) a handbook
not current, 2 = bad arguments.

HOST / PORT GAPS (this port integrates; it does not reach for the source's siblings):

  * TEMPLATE. The source parses `references/handbook-templates.md` sections CEO, Lead
    and IC plus `procedures/org.md`'s ORG-CHAIN. This port ships one role-agnostic
    template, `owf/references/handbook.md`, so `current()` parses its `## The template`
    fence under the ID prefix `handbook` (`PORT_ROLES`), and there is no `org-chain`.
    `parse()` still takes the source's default `ROLES` map, so a source-shaped template
    yields `ceo.*`, `lead.*` and `ic.*` IDs unchanged. The port template's `# <Role>`
    opening, `## Role` and `## Probe` are placeholder-only, so `units()` drops them
    (fewer than three words outside placeholders) and they yield no passage; that is the
    source's rule applied as written, not a parse failure.
  * HISTORY. `changes/passages.json` does not exist here and `bin/gen-changes` is not
    ported. The history is a parameter (`hist`) everywhere below; `history()` returns
    None when the file is absent or malformed, which every caller reads as "past
    versions unknown, so nothing is guessed current". `build_history()` is carried so a
    future generator can write the file in the source's shape.
  * wf-stamp. Registration, `select_targets`, `resolve_authority`, `audit_gate`,
    `run_probe_records`, `authority_covers`, `release_state`, `ledger_read` and
    `staged_paths` are not ported. `record()` therefore takes `authority`, `probed`,
    `staged` and `released` as parameters; an AMD record is refused without the stamp
    layer, and an audit run requires the caller's `probed` date. `select_targets()` falls
    back to `.opencode/agents` and treats every name as `registered` unless it is listed
    in `staged`.
  * wf-changes. `read_index()` is not ported: `too_old()` takes the release date as the
    `released` mapping (or callable) parameter instead.
  * ORG-RECORD. The source's record line lives in an ORG-RECORD block. The port's
    handbooks deliberately carry none (see `owf/references/handbook.md` section What
    this port does not carry), so `record_span()`/`write_record()` find no site in a
    real port handbook and `tier_of()`/`stamp_of()` find nothing. The engine keeps the
    source's rules exactly; a tier source and a record site must be chosen before
    `record()` is useful on live handbooks.
  * HANDBOOKS live in `.opencode/agents`, not `.claude/agents`. `governed()` reads
    that directory and treats every `.md` there as a handbook (the source used the
    ORG-RECORD line to tell workforce-authored files from the rest).

Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import argparse
import hashlib
import json
import os
import re
import sys

from owf.audit import survey as survey_module

_SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES_REL = "references/handbook.md"
ORG_REL = "references/procedures/org.md"
HISTORY_REL = os.path.join("changes", "passages.json")
AGENTS_REL = os.path.join(".opencode", "agents")

ALL_TIERS = (1, 2, 3)
ROLES = {"CEO": "ceo", "Lead": "lead", "IC": "ic"}
# This port's one template: the fence under `## The template` is the handbook body.
PORT_ROLES = {"The template": "handbook"}
ROLE_TIERS = {"ceo": (1, 2), "lead": (2,), "ic": (3,)}
# A Lead carries every section the CEO template shows and section IC's `## Backed by
# peers`; the CEO's opening and `## Scope` are the CEO's own. ORG-CHAIN's text is the
# delegating form, which an IC cannot act on. The port keeps the map for a source-shaped
# template; its own template's passages are carried by every tier.
TIERS = {"ceo.opening": (1,), "ceo.scope": (1,), "ic.backed-by-peers": (2, 3),
         "org-chain": (1, 2)}
RULE_TIERS = {"CEO": (1, 2), "Lead": (2,), "Untrusted-content-facing IC": (3,)}
SESSION_START_SECTIONS = ("Untrusted-content-facing IC",)

FENCE_RX = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
ORG_RECORD_RX = re.compile(r"^[ \t]*<!--\s*ORG-RECORD\s+START\b", re.I | re.M)
ORG_RECORD_END_RX = re.compile(r"^[ \t]*<!--\s*ORG-RECORD\s+END\b.*$", re.I | re.M)
TIER_RX = re.compile(r"tier:\s*(\d)")
WV_RX = re.compile(r"workforce-version:[ \t]*(\d+(?:\.\d+)*)")
RECORD_RX = re.compile(r"^[ \t]*<!--\s*passages:(.*?)-->[ \t]*\n?", re.M)
ENTRY_RX = re.compile(r"^([a-z0-9][a-z0-9.-]*)=([0-9a-f]{12}|\?)$")
CHAIN_RX = re.compile(r"<!-- ORG-CHAIN START[^\n]*\n(.*?)^[ \t]*<!-- ORG-CHAIN END",
                      re.S | re.M)
LIST_RX = re.compile(r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]+")
PLACEHOLDER_RX = re.compile(r"<(?!!--)[^<>\n]{1,120}>")
CODE_RX = re.compile(r"`[^`\n]*`")
SENTENCE_RX = re.compile(
    r"(?:(?<=[.!?])|(?<=[.!?][)\"*])|(?<=[.!?]\*\*))\s+(?=[A-Z*`(\[\"])")
WILD = ".{1,300}?"
DAY_RX = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_UNSET = object()


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def section_key(heading):
    """A `## ` heading's name up to its first ` - ` or ` (`. The source's generator names
    a record's changed sections with this same function."""
    return heading.split(" \u2014 ")[0].split(" (")[0].strip()


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def squash(text):
    return re.sub(r"\s+", " ", text).strip()


def units(lines):
    """The matchable sentences of a copied passage, list markers stripped and whitespace
    collapsed. A sentence with fewer than three words outside its placeholders says
    nothing a handbook could be told apart by, and is dropped."""
    blocks, cur, in_item = [], [], False
    for line in lines:
        lazy = in_item and not line[:1].isspace()   # a line at column 0 after a list item
        if not line.strip():
            if cur:
                blocks.append(cur)
            cur, in_item = [], False
        elif LIST_RX.match(line) or line.lstrip().startswith("#") or lazy:
            if cur:
                blocks.append(cur)
            in_item = bool(LIST_RX.match(line))
            cur = [LIST_RX.sub("", line) if in_item else
                   ("" if line.lstrip().startswith("#") else line)]
        else:
            cur.append(line)
    if cur:
        blocks.append(cur)
    out = []
    for block in blocks:
        text = squash(" ".join(block))
        keep = {}

        def hide(match):
            key = "\0%d\0" % len(keep)
            keep[key] = match.group(0)
            return key

        hidden = CODE_RX.sub(hide, PLACEHOLDER_RX.sub(hide, text))
        for sentence in SENTENCE_RX.split(hidden):
            for key, value in reversed(list(keep.items())):
                sentence = sentence.replace(key, value)
            sentence = sentence.strip()
            if len(re.findall(r"[A-Za-z]{2,}", PLACEHOLDER_RX.sub(" ", sentence))) >= 3:
                out.append(sentence)
    return out


def parse(templates, org=None, roles=None):
    """{id: {"kind", "tiers", "units", "hash"}} for one pair of template texts. Either
    text may be None (the file did not exist at that release); its passages are then
    absent. `roles` maps a section key to its ID prefix (the source's `ROLES` by
    default); the port passes `PORT_ROLES` for its one role-agnostic template."""
    roles = ROLES if roles is None else roles
    copied, rules = {}, {}
    if templates is not None:
        key, fence, role_fence = "opening", None, False
        heading, in_record, in_comment = "opening", False, False
        for line in templates.split("\n"):
            match = FENCE_RX.match(line)
            if fence is None and match:
                fence = match.group(1)
                role_fence = key in roles and match.group(2).strip() == "markdown"
                heading = "opening"
                if key not in SESSION_START_SECTIONS:
                    rules.setdefault(key, []).append(line)
                continue
            if fence is not None and match and match.group(1)[0] == fence[0] \
                    and len(match.group(1)) >= len(fence) and not match.group(2).strip():
                fence, role_fence = None, False
                if key not in SESSION_START_SECTIONS:
                    rules.setdefault(key, []).append(line)
                continue
            if fence is None and line.startswith("## "):
                key = section_key(line[3:])
            if not role_fence:
                if not (fence is not None and key in SESSION_START_SECTIONS):
                    rules.setdefault(key, []).append(line)
                continue
            # Inside a role template's markdown fence: the handbook's own text.
            if ORG_RECORD_RX.match(line):
                in_record = True
            if in_record:
                in_record = not ORG_RECORD_END_RX.match(line)
                continue
            if in_comment or line.lstrip().startswith("<!--"):
                in_comment = "-->" not in line
                rules.setdefault(key, []).append(line)
                continue
            if line.startswith("## "):
                heading = slug(line[3:])
                continue
            copied.setdefault("%s.%s" % (roles[key], heading), []).append(line)
    if org is not None:
        match = CHAIN_RX.search(org)
        if match:
            copied["org-chain"] = match.group(1).split("\n")
    out = {}
    for pid, lines in copied.items():
        found_units = units(lines)
        if found_units:
            out[pid] = {"kind": "copied", "units": found_units,
                        "hash": digest("\n".join(found_units)),
                        "tiers": TIERS.get(
                            pid, ROLE_TIERS.get(pid.split(".")[0], ALL_TIERS))}
    for key, lines in rules.items():
        text = squash("\n".join(lines))
        if text:
            out["rules.%s" % slug(key)] = {
                "kind": "rule", "units": [], "hash": digest(text),
                "tiers": RULE_TIERS.get(key, ALL_TIERS)}
    return out


def _read(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except (IOError, OSError, UnicodeDecodeError):
        return None


def current(skill=None, template=None, org=None):
    """The installed template's passages, or None when it cannot be read. Pass `template`
    as text to parse a template the caller already holds; a source-shaped template is
    then parsed with `parse(template, org)` and the default `ROLES` map."""
    if template is None:
        root = skill or _SKILL
        template = _read(os.path.join(root, TEMPLATES_REL))
        if template is None:
            return None
        if org is None:
            org = _read(os.path.join(root, ORG_REL))
    return parse(template, org, PORT_ROLES)


def unpack_history(data):
    """{id: [(since, hash or None, [unit text])]} oldest first, from the JSON object
    `build_history()` writes."""
    texts, out = data["units"], {}
    for pid, versions in data["passages"].items():
        out[pid] = [(v["since"], v["hash"], [texts[u] for u in v.get("units", [])])
                    for v in versions]
    return out


def history(path=None, data=None):
    """{id: [(since, hash or None, [unit text])]} oldest first, or None when the history
    is absent or malformed: past versions are then unknown, never empty. An empty `{}` is
    a readable history that says nothing changed, and would make every stamped passage
    read current through the untouched-since-stamp shortcut, so absence returns None."""
    if data is not None:
        return unpack_history(data)
    try:
        with open(path or os.path.join(_SKILL, HISTORY_REL), encoding="utf-8") as handle:
            return unpack_history(json.load(handle))
    except (IOError, OSError, UnicodeDecodeError, ValueError, KeyError, TypeError):
        return None


def build_history(releases):
    """The `changes/passages.json` object for [(version, passages)] oldest first: each
    passage's versions as (since, hash, units), a hash of None while it is absent, and
    every unit's text stored once. Carried from `bin/gen-changes`'s writer."""
    texts, passages = {}, {}
    ids = sorted(set(pid for _version, ps in releases for pid in ps))
    for pid in ids:
        versions, last = [], "unset"
        for version, ps in releases:
            passage = ps.get(pid)
            passage_hash = passage["hash"] if passage else None
            if passage_hash == last:
                continue
            last = passage_hash
            refs = []
            for unit in (passage["units"] if passage else []):
                unit_hash = digest(unit)
                texts[unit_hash] = unit
                refs.append(unit_hash)
            versions.append({"since": version, "hash": passage_hash, "units": refs})
        passages[pid] = versions
    return {"format": 1, "passages": passages, "units": texts}


def vkey(version):
    return tuple(int(part) for part in re.findall(r"\d+", version or ""))


def read_record(body):
    """({id: hash or '?'} from the ORG-RECORD's `passages:` line, None when it has none),
    or False when the line is there and does not parse: a record nobody can read."""
    span = record_span(body)
    if span is None:
        return None
    match = RECORD_RX.search(body, span[0], span[1])
    if not match:
        return None
    out = {}
    for token in match.group(1).split():
        entry = ENTRY_RX.match(token)
        if not entry:
            return False
        out[entry.group(1)] = entry.group(2)
    return out


def record_span(body):
    start = ORG_RECORD_RX.search(body)
    if not start:
        return None
    end = ORG_RECORD_END_RX.search(body, start.end())
    return (start.start(), end.end()) if end else None


def write_record(body, record):
    """The body with its `passages:` line set to `record`, inside the ORG-RECORD block
    just before its END line; None when the block has no END."""
    span = record_span(body)
    if span is None:
        return None
    line = "<!-- passages: " + " ".join(
        "%s=%s" % (key, record[key]) for key in sorted(record)) + " -->\n"
    block = body[span[0]:span[1]]
    match = RECORD_RX.search(block)
    if match:
        block = block[:match.start()] + line + block[match.end():]
    else:
        end = ORG_RECORD_END_RX.search(block)
        block = block[:end.start()] + line + block[end.start():]
    return body[:span[0]] + block + body[span[1]:]


def tier_of(body):
    span = record_span(body)
    match = TIER_RX.search(body[span[0]:span[1]]) if span else None
    return int(match.group(1)) if match else None


def stamp_of(body):
    span = record_span(body)
    match = WV_RX.search(body[span[0]:span[1]]) if span else None
    return match.group(1) if match else None


def expected(cur, tier):
    return sorted(pid for pid, passage in cur.items() if tier in passage["tiers"])


def _regex(unit):
    parts = PLACEHOLDER_RX.split(unit)
    longest = max(parts, key=len).strip()
    return longest, re.compile(WILD.join(re.escape(part) for part in parts))


def finder(body):
    """found(unit) over the handbook's text with whitespace collapsed."""
    flat = squash(body)
    seen = {}

    def found(unit):
        if unit not in seen:
            longest, rx = _regex(unit)
            seen[unit] = longest in flat and bool(rx.search(flat))
        return seen[unit]
    return found


def evidence(found, units_now):
    """found(unit), except that a unit the current version no longer has counts only
    where no current unit explains its match. A placeholder is a wildcard, so a removed
    unit's pattern can match a current unit's own template text. Such a removed unit is
    not found while that current unit is. Whether the text holds the older VERSION is
    `match()`'s question, not this one's."""
    now = set(units_now)
    subs = {}

    def held(unit):
        if unit in now or not found(unit):
            return found(unit)
        if unit not in subs:
            rx = _regex(unit)[1]
            subs[unit] = [c for c in units_now if rx.search(squash(c))]
        return not any(found(c) for c in subs[unit])
    return held


def versions_for(pid, cur, hist, floor=None):
    """[(since, hash or None, units)] the handbook can hold, oldest first, current last.
    `floor` is its stamp: versions that ended before it are left out. None when the
    history cannot be read, since the past versions are then unknown."""
    if hist is None:
        return None
    past = hist.get(pid, [])
    if floor is not None and past and vkey(past[0][0]) <= vkey(floor):
        start = max(i for i, version in enumerate(past) if vkey(version[0]) <= vkey(floor))
        past = past[start:]
    out = [version for version in past if version[1] != cur["hash"]]
    return out + [("current", cur["hash"], cur["units"])]


def introduced_with(chain, since, gone):
    """The units brought in by each release that dropped one of `gone` from version
    `since` of a passage. `chain` is its [(since, hash or None, units)] oldest first,
    current last."""
    index = next(k for k, version in enumerate(chain) if version[0] == since)
    out = set()
    for unit in gone:
        later = next((k for k in range(index + 1, len(chain)) if unit not in chain[k][2]),
                     None)
        if later is not None:
            out |= set(chain[later][2]) - set(chain[later - 1][2])
    return out


def match(pid, cur, hist, found, floor=None):
    """(state, since): which version of a passage the handbook's text holds. state is
    current, stale, missing or unknown; `since` names the version found or the floor.

    When every unit the current version adds is found, it is current. Otherwise the
    newest older version v the text holds is stale v, where it holds v when it holds
    what v said:

      - v had units the current version no longer has (`dv`): all of them are found, and
        none of the units the release that dropped them brought in is. Text holding a
        replacement holds that release's change, so a `dv` match beside it is the
        handbook's own wording of the replacement, not v.
      - the current version only added to v: all of v's units are found and none of the
        units added since is.

    Text that holds no version reads unknown, or missing when the passage did not exist
    at the oldest version and none of its text is found."""
    versions = versions_for(pid, cur, hist, floor)
    if versions is None:
        return "unknown", None
    if len(versions) == 1 and floor is not None:
        return "current", floor            # its text has not changed since the stamp
    if cur["kind"] == "rule":
        return "unknown", None             # changed, and never held verbatim
    units_now = cur["units"]
    found = evidence(found, units_now)
    older = [version for version in versions[:-1] if version[1] is not None]
    if not older:                          # nothing earlier to tell it from
        if all(found(unit) for unit in units_now):
            return "current", None
        if versions[0][1] is None and not any(found(unit) for unit in units_now):
            return "missing", None
        return "unknown", None
    inter = set(units_now).intersection(*[set(version[2]) for version in older])
    mine = [unit for unit in units_now if unit not in inter]
    gone = set(unit for version in older for unit in version[2]) - set(units_now)
    if mine and all(found(unit) for unit in mine):
        return "current", None
    if not mine and not any(found(unit) for unit in gone):
        return "current", None             # the change only removed text, and none is left
    chain = hist.get(pid, [])
    if not chain or chain[-1][1] != cur["hash"]:
        chain = chain + [("current", cur["hash"], units_now)]
    for version in reversed(older):
        dropped = [unit for unit in version[2] if unit not in units_now]
        unlike = (introduced_with(chain, version[0], dropped) if dropped
                  else [unit for unit in units_now if unit not in version[2]])
        if all(found(unit) for unit in (dropped or version[2])) \
                and not any(found(unit) for unit in unlike):
            return "stale", version[0]
    if versions[0][1] is None and not any(found(unit) for unit in mine or units_now):
        return "missing", None
    return "unknown", None


def holdings(body, cur, hist):
    """{id: (state, evidence, since)} for every passage the handbook's tier carries, or a
    str naming why it cannot be told. evidence is `recorded` or `matched`."""
    tier = tier_of(body)
    if tier is None:
        return "its ORG-RECORD names no `tier:`, so which passages it carries is unknown"
    record = read_record(body)
    if record is False:
        return "its `passages:` line does not parse"
    out = {}
    known = {}
    for pid, versions in (hist or {}).items():
        for since, passage_hash, _units in versions:
            if passage_hash:
                known.setdefault((pid, passage_hash), since)
    found = finder(body) if record is None else None
    floor = stamp_of(body)
    for pid in expected(cur, tier):
        passage = cur[pid]
        if record is not None:
            passage_hash = record.get(pid)
            if passage_hash is None:
                out[pid] = ("missing", "recorded", None)
            elif passage_hash == passage["hash"]:
                out[pid] = ("current", "recorded", None)
            elif (pid, passage_hash) in known:
                out[pid] = ("stale", "recorded", known[(pid, passage_hash)])
            else:
                out[pid] = ("unknown", "recorded", None)
        elif floor is None:
            out[pid] = ("unknown", "matched", None)
        else:
            state, since = match(pid, passage, hist, found, floor)
            out[pid] = (state, "matched", since)
    return out


def governed(root):
    """([(name, path, body)], [unreadable name]) for the handbooks the project holds.

    The source selected a file by its ORG-RECORD line. This port's handbooks carry none,
    so every `.md` file in `.opencode/agents` is a handbook, and one that cannot be read
    is reported."""
    directory = os.path.join(root, AGENTS_REL)
    out, bad = [], []
    try:
        shipped = survey_module.shipped_files(root)
        names = sorted(name for name in os.listdir(directory)
                       if name.endswith(".md")
                       and AGENTS_REL.replace(os.sep, "/") + "/" + name not in shipped)
    except OSError:
        return out, bad
    for name in names:
        path = os.path.join(directory, name)
        body = _read(path)
        if body is None:
            bad.append(name[:-3])
        else:
            out.append((name[:-3], path, body))
    return out, bad


def report(root, cur=None, hist=_UNSET):
    if cur is None:
        cur = current()
    if hist is _UNSET:
        hist = history()
    if cur is None:
        sys.stderr.write("owf passages: %s cannot be read; nothing to compare against\n"
                         % TEMPLATES_REL)
        return 1
    handbooks, bad = governed(root)
    note = "" if hist is not None \
        else "  \u00b7  %s absent or unreadable: no past versions" % HISTORY_REL
    print("owf passages \u2014 %s  \u00b7  %d passage(s) in the installed templates%s"
          % (root, len(cur), note))
    if hist is None:
        print("  no history: nothing is guessed current; only a recorded line or a "
              "version's text can say which passage a handbook holds")
    behind = len(bad)
    for name in bad:
        print("  ! %s  unreadable" % name)
    for name, _path, body in handbooks:
        held = holdings(body, cur, hist)
        if isinstance(held, str):
            behind += 1
            print("  ? %s  %s" % (name, held))
            continue
        off = dict((key, value) for key, value in held.items() if value[0] != "current")
        behind += bool(off)
        how = ("recorded" if read_record(body)
               else "matched, stamp %s" % (stamp_of(body) or "(none)"))
        print("  %s %s  %d/%d current (%s)"
              % ("~" if off else "=", name, len(held) - len(off), len(held), how))
        for pid, (state, _evidence, since) in sorted(off.items()):
            print("      %-8s %s" % (state, pid)
                  + ("  (holds the %s text)" % since if since else ""))
    return 1 if behind else 0


def show(root, agent, pid, cur=None, hist=_UNSET):
    if cur is None:
        cur = current()
    if hist is _UNSET:
        hist = history()
    if cur is None or pid not in cur:
        sys.stderr.write("owf passages: no passage `%s` in the installed templates\n" % pid)
        return 2
    passage = cur[pid]
    if agent and not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", agent):
        sys.stderr.write("owf passages: %r is not an employee name\n" % agent)
        return 2
    if not agent:
        print("%s  %s  hash %s  tiers %s"
              % (pid, passage["kind"], passage["hash"],
                 ",".join(map(str, passage["tiers"]))))
        for unit in passage["units"]:
            print("  %s" % unit)
        return 0
    body = _read(os.path.join(root, AGENTS_REL, agent + ".md"))
    if body is None:
        sys.stderr.write("owf passages: %s/%s.md cannot be read\n" % (AGENTS_REL, agent))
        return 2
    found = finder(body)
    held = holdings(body, cur, hist)
    state = (held if isinstance(held, str)
             else held.get(pid, ("not carried by its tier",))[0])
    print("%s \u00b7 %s  %s  \u00b7  current hash %s" % (agent, pid, state, passage["hash"]))
    was = (read_record(body) or {}).get(pid)
    before = next((us for _s, h, us in (hist or {}).get(pid, []) if h == was), None)
    if was and was != passage["hash"] and before is not None:
        # A RECORDED HANDBOOK MAY WORD THE PASSAGE ITS OWN WAY, so its edit list is what
        # the template changed since the version it was reconciled against, not a text
        # search.
        print("  changed since the recorded %s: bring the handbook's own wording of each "
              "line below into line with it" % was)
        for unit in passage["units"]:
            if unit not in before:
                print("  + %s" % unit)
        for unit in before:
            if unit not in passage["units"]:
                print("  - %s" % unit)
        return 0
    found = evidence(found, passage["units"])
    for unit in passage["units"]:
        print("  %s %s" % ("=" if found(unit) else "+", unit))
    old = set(unit for _s, _h, us in (hist or {}).get(pid, []) for unit in us) \
        - set(passage["units"])
    for unit in sorted(old):
        if found(unit):
            print("  - %s" % unit)
    return 0


def add_only(pid, passage, hist, found, since):
    """(the hash of version `since`, whether the current version only added to it and the
    text holds no unit any version has since removed or changed). The subset test is the
    rule; the removed-unit test keeps text that also holds a unit some version dropped on
    the strict side."""
    if not hist or pid not in hist:
        return None, False
    old_hash, old_units = next((h, u) for s, h, u in hist[pid] if s == since)
    found = evidence(found, passage["units"])
    gone = any(found(unit) for _s, _h, units in hist[pid] for unit in units
               if unit not in passage["units"])
    return old_hash, set(old_units) <= set(passage["units"]) and not gone


def _release_date(released, version):
    if released is None or version is None:
        return None
    if callable(released):
        return released(version)
    return released.get(version)


def too_old(pid, passage, hist, probed=None, released=None):
    """Why an own-words record of `pid` on this authority is held, or None. The day its
    probe passed the handbook must be on or after the day the release that shipped the
    current version is dated. Either date unreadable holds it.

    Adapted: `probed` is the authority's date (the source read an audit run's id stamp or
    the stamp ledger's last `released` event), and `released` is the release index the
    source read from `wf-changes` (a {version: date} mapping, or a callable)."""
    if not hist:
        return ("the release history is absent, so the day the release that shipped the "
                "current %s is dated cannot be read, and its own words are not recorded "
                "as current" % pid)
    since = next((s for s, h, _u in reversed(hist.get(pid, []))
                  if h == passage["hash"]), None)
    shipped = _release_date(released, since)
    if not (shipped and probed and DAY_RX.match(shipped) and DAY_RX.match(probed)):
        return ("the day its probe passed (%s) or the day %s that shipped the current %s "
                "is dated (%s) cannot be read, so its own words are not recorded as "
                "current" % (probed or "unreadable", since or "the release", pid,
                             shipped or "unreadable"))
    if probed < shipped:
        return ("its probe passed on %s, before %s shipped the current %s on %s, so that "
                "probe never read it; its own words are not recorded as current"
                % (probed, since, pid, shipped))
    return None


def resolve_authority(path):
    """('audit' | 'amd', path) by shape, or (None, why). `wf-stamp.resolve_authority` is
    not ported; a directory is read as an audit run and a file as an AMD record."""
    if os.path.isdir(path):
        return ("audit", path)
    if os.path.isfile(path):
        return ("amd", path)
    return (None, "no such audit run directory or AMD record: %s" % path)


def select_targets(root, agent, stamp=None, staged=None):
    """([(name, path, kind)], [missing]) for the handbooks named, or every one. With a
    stamp layer this is the source's call; without one the kind is `registered` unless
    the name is listed in `staged`."""
    if stamp is not None:
        return stamp.select_targets(root, agent)
    staged = staged or ()
    directory = os.path.join(root, AGENTS_REL)
    out, unresolved = [], []
    if agent:
        # `--agent` can be given more than once, so it is a list. A name is no path.
        for name in [agent] if isinstance(agent, str) else agent:
            path = os.path.join(directory, name + ".md")
            if os.path.basename(name) == name and os.path.isfile(path):
                out.append((name, path, "staged" if name in staged else "registered"))
            else:
                unresolved.append(name)
        return out, unresolved
    try:
        names = sorted(name[:-3] for name in os.listdir(directory)
                       if name.endswith(".md"))
    except OSError:
        names = []
    for name in names:
        out.append((name, os.path.join(directory, name + ".md"),
                    "staged" if name in staged else "registered"))
    return out, unresolved


def record(root, args, cur=None, hist=_UNSET, stamp=None, authority=None,
           probed=None, released=None, staged=None):
    if cur is None:
        cur = current()
    if hist is _UNSET:
        hist = history()
    if cur is None:
        sys.stderr.write("owf passages: %s cannot be read; nothing recorded\n"
                         % TEMPLATES_REL)
        return 1
    if authority is not None and not isinstance(authority, tuple):
        authority = resolve_authority(authority)
    targets, unresolved = select_targets(root, args.agent, stamp, staged)
    if unresolved or not args.agent:
        sys.stderr.write("owf passages: no handbook for %s\n"
                         % (", ".join(unresolved) or "(no --agent)"))
        return 2
    if authority is None and getattr(args, "authority", None):
        if stamp is not None:
            authority = stamp.resolve_authority(root, args.authority)
        else:
            authority = resolve_authority(args.authority)
        if authority[0] is None:
            sys.stderr.write("owf passages: REFUSED: %s\n" % authority[1])
            return 2
    gate = None
    if stamp is not None and authority and authority[0] == "audit":
        names = set(name for name, _p, _k in select_targets(root, None, stamp)[0])
        run = os.path.basename(authority[1])
        verdicts, outputs, _probs, open_edges = stamp.run_probe_records(
            root, run, names, stamp.ledger_read(root)[0])
        gate = (verdicts, outputs, run, open_edges)
    failed = 0
    for name, path, kind in targets:
        body = _read(path)
        if body is None or record_span(body) is None:
            failed += 1
            print("  ! %s  no readable ORG-RECORD with an END line; nothing recorded"
                  % name)
            continue
        if kind == "registered":
            why = None
            if authority is None:
                why = ("a registered handbook is recorded only on an authority a probe "
                       "passed: --authority <audit run dir | AMD record>")
            elif authority[0] == "amd":
                if stamp is None:
                    why = ("an AMD record is read through wf-stamp, which this port does "
                           "not carry; pass an audit run directory or the stamp layer")
                elif not stamp.authority_covers(authority, name):
                    why = "%s does not name %s/%s.md" % (authority[1], AGENTS_REL, name)
                elif stamp.release_state(stamp.ledger_read(root)[0],
                                         stamp._rel(root, path)):
                    why = "it is UNRELEASED: its amendment has no recorded re-probe PASS"
            else:
                if stamp is not None:
                    held = stamp.audit_gate(root, name, body, gate[0], gate[1],
                                            gate[2], gate[3])
                    if held:
                        why = "%s: %s" % (held[0], held[1])
                elif probed is None:
                    why = ("wf-stamp.audit_gate is not ported; the day this audit's "
                           "probe passed the handbook must be supplied as `probed`")
            if why:
                failed += 1
                print("  ~ held %s  %s" % (name, why))
                continue
        tier = tier_of(body)
        if tier is None:
            failed += 1
            print("  ! %s  its ORG-RECORD names no `tier:`; nothing recorded" % name)
            continue
        want = expected(cur, tier)
        named = set(want) if getattr(args, "all", False) \
            else set(getattr(args, "passage", None) or [])
        stray = named - set(want)
        if stray:
            failed += 1
            print("  ! %s  tier %d carries none of: %s"
                  % (name, tier, ", ".join(sorted(stray))))
            continue
        old = read_record(body) or {}
        held = holdings(body, cur, hist)
        if isinstance(held, str):
            held = {}
        found = finder(body)
        new, lines, hold = {}, [], None
        for pid in want:
            passage = cur[pid]
            if pid in named:
                state, since = (match(pid, passage, hist, found)
                                if passage["kind"] == "copied"
                                else ("unknown", None))
                if state == "stale":
                    old_hash, only_added = add_only(pid, passage, hist, found, since)
                    if only_added and getattr(args, "all", False) \
                            and old.get(pid) == passage["hash"]:
                        new[pid] = passage["hash"]
                        lines.append(
                            "      = %s=%s  kept: its record already holds the current "
                            "version, which only added to the %s one its text holds "
                            "verbatim" % (pid, passage["hash"], since))
                        continue
                    if only_added and not getattr(args, "all", False) \
                            and kind == "registered":
                        hold = too_old(pid, passage, hist, probed, released)
                        if hold:
                            break
                        new[pid] = passage["hash"]
                        lines.append(
                            "      + %s=%s  reconciled in its own words: the current "
                            "version only added to the %s one its text holds verbatim, "
                            "and the probe of the authority passed it"
                            % (pid, passage["hash"], since))
                        continue
                    failed += 1
                    new[pid] = old_hash
                    lines.append(
                        "      ! %s=%s  its text holds the version first shipped in %s, "
                        "not the current one, so that is recorded"
                        % (pid, new[pid], since))
                    continue
                if state != "current" and not getattr(args, "all", False) \
                        and kind == "registered":
                    # Text that matches no version is credited on the probe alone, so the
                    # probe must be one that could have read the current version.
                    hold = too_old(pid, passage, hist, probed, released)
                    if hold:
                        break
                new[pid] = passage["hash"]
                lines.append(
                    "      + %s=%s  " % (pid, passage["hash"])
                    + ("its text matches the current version" if state == "current"
                       else "reconciled against the current template; its wording is "
                            "its own"))
            elif pid in old:
                new[pid] = old[pid]
            else:
                state, _evidence, since = held.get(pid, ("unknown", None, None))
                if state == "current":
                    new[pid] = passage["hash"]
                elif state == "stale" and hist and pid in hist:
                    new[pid] = next(h for s, h, _u in hist[pid] if s == since)
                elif state == "unknown":
                    new[pid] = "?"
                lines.append("      . %s=%s  %s, from its text"
                             % (pid, new.get(pid, "(missing)"), state))
        if hold:
            failed += 1
            print("  ~ held %s  %s" % (name, hold))
            continue
        updated = write_record(body, new)
        if updated == body:
            # An older hash it already records is still a refusal, and a current one kept
            # against its text is still a decision, so say which.
            print("\n".join(["  = %s  already records this" % name]
                            + [line for line in lines
                               if line.startswith(("      ! ", "      = "))]))
            continue
        if not getattr(args, "execute", False):
            print("  ~ would record %s" % name)
            print("\n".join(lines))
            continue
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(updated)
        also = ""
        for staged_path in (stamp.staged_paths(root, name)
                            if kind == "registered" and stamp is not None else []):
            if _read(staged_path) == body:
                with open(staged_path, "w", encoding="utf-8") as handle:
                    handle.write(updated)
                also = " (staged %s too)" % stamp._rel(root, staged_path)
        print("  + recorded %s%s" % (name, also))
        print("\n".join(lines))
    return 1 if failed else 0


USAGE = """owf passages - which template passages each handbook holds, by ID and hash.

    owf passages --root <dir>                     every handbook: each passage its tier
                                                  carries, and whether it holds the
                                                  current text. Writes nothing
    owf passages --show <id>                     the current text of one passage
    owf passages --root <dir> --agent <name> --show <id>
                                                  that handbook's edit list for it
    owf passages --root <dir> --record --agent <name>
                 [--passage <id> ... | --all] [--authority <audit run | AMD record>]
                 [--execute]                      write the handbook's `passages:` line

--template PATH  parse another template (default: owf/references/handbook.md)
--history PATH   read another history JSON (default: changes/passages.json)
--staged NAME    treat that handbook as an unregistered draft`
"""


def run(argv):
    parser = argparse.ArgumentParser(prog="owf passages",
                                     description="Template passages each handbook holds.")
    parser.add_argument("--root", default=os.getcwd())
    parser.add_argument("--agent", action="append")
    parser.add_argument("--show", metavar="ID")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--passage", action="append", metavar="ID")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--authority")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--template")
    parser.add_argument("--history")
    parser.add_argument("--staged", action="append", metavar="NAME")
    args = parser.parse_args(argv)
    root = os.path.abspath(args.root)
    template = _read(args.template) if args.template else None
    cur = current(template=template)
    hist = history(path=args.history) if args.history else history()
    if args.show:
        return show(root, (args.agent or [None])[0], args.show, cur=cur, hist=hist)
    if args.record:
        if args.all and args.passage:
            sys.stderr.write("owf passages: --all and --passage are two answers to one "
                             "question; give one\n")
            return 2
        return record(root, args, cur=cur, hist=hist, staged=args.staged)
    return report(root, cur=cur, hist=hist)


def main():
    return run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
