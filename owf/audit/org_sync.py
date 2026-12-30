#!/usr/bin/env python3
"""org_sync - keep an EXISTING chart in step with the agents on disk.

Ported from `workforce/bin/wf-org-sync` (the source runs it on `PostToolUse` and
`SessionStart`). The rule it exists for: an agent file added by hand becomes a listed role
without anyone re-running the audit, and an agent file deleted by hand is marked GHOST
instead of being dispatched to a file that is gone.

Adapted to this port's chart (`owf/audit/chart.py` writes `## Roles`, not the source's
`## Roster`), and to this project's ownership rule (I4): a chart is rewritten only while its
bytes still match `.opencode/workforce/audit.json`, so a hand-edited chart is reported, never
replaced. The sync is idempotent: a second run with nothing to do writes nothing and prints
the same words.

Usage: `owf org --sync` (display) or `owf org --sync --execute` (write).
Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import datetime
import os
import re

from owf.audit import survey as survey_module

WORKFORCE = os.path.join(".opencode", "workforce")
CHART = os.path.join(WORKFORCE, "org-chart.md")
RECORD = os.path.join(WORKFORCE, "audit.json")
AGENTS = os.path.join(".opencode", "agents")
ADOPTED = "(ADOPTED)"
GHOST = "(GHOST)"
MAX_SECONDS = 60    # the plugin starts the sync and looks away, so it ends itself
SYNCED_RE = re.compile(r"^<!-- Synced: [^>]*-->$", re.M)
ROLES_HEAD = "| Role | Department | Tier | Scope (in) | Verification |"


def linked(root):
    """The first link among the chart, its record and the folders that hold them, or None. A clone can
    bring one, and the plugin starts the sync by itself: it wrote through a link over a file of the
    user's, and copied what it read there into the project. `.opencode` itself may be a link."""
    for name in (WORKFORCE, CHART, RECORD):
        if os.path.islink(os.path.join(root, name)):
            return name
    return None


def write(path, text):
    """Beside the file and moved over it, so a link that turns up in between is replaced too."""
    beside = "%s.%d.tmp" % (path, os.getpid())
    try:
        with open(beside, "x", encoding="utf-8") as handle:
            handle.write(text)
        if os.path.isfile(path):
            os.chmod(beside, os.stat(path).st_mode & 0o777)
        os.replace(beside, path)
    finally:
        if os.path.lexists(beside):
            os.remove(beside)


def read(path):
    return survey_module.read_regular(path, survey_module.MAX_OWN)


def sha_bytes(data):
    import hashlib
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def load_record(root):
    path = os.path.join(root, RECORD)
    if not os.path.isfile(path):
        return None
    try:
        import json
        data = json.loads(survey_module.read_regular(path, survey_module.MAX_STATE))
    except (IOError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def owned(root, chart_path, text):
    """Whether the record still owns this chart. A hand edit is a conflict (I4)."""
    record = load_record(root)
    if record is None:
        return False
    entry = (record.get("generated") or {}).get(CHART)
    if not entry:
        return False
    return entry.get("sha256") == sha_bytes(text)


def agent_slugs(root):
    base = os.path.join(root, AGENTS)
    shipped = survey_module.shipped_files(root)
    found = {}
    for current, _dirs, files in os.walk(base):
        for name in files:
            if not name.endswith(".md") or not os.path.isfile(os.path.join(current, name)):
                continue
            slug = name[:-3]
            rel = os.path.relpath(os.path.join(current, name), root).replace(os.sep, "/")
            if rel not in shipped:
                found[slug] = rel
    return found


def role_rows(text):
    """The chart's Roles table as (slug, row text, line index) for rows with a role."""
    lines = text.splitlines()
    try:
        start = lines.index(ROLES_HEAD)
    except ValueError:
        return lines, []
    rows = []
    for index in range(start + 2, len(lines)):
        line = lines[index]
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells or not cells[0]:
            continue
        rows.append((re.sub(r"\s*\((?:ADOPTED|GHOST)\)$", "", cells[0]), index, cells))
    return lines, rows


def plan(root):
    """The changes the sync would make, as words a person reads. Never writes."""
    chart_path = os.path.join(root, CHART)
    link = linked(root)
    if link:
        return ["%s is a link: not read and not written. Delete it if you did not make it" % link], []
    if not os.path.isfile(chart_path):
        return ["no chart at %s: run `owf audit --execute` first" % CHART], []
    try:
        text = read(chart_path)
    except (IOError, ValueError) as exc:
        return ["%s cannot be read, not rewritten: %s" % (CHART, exc)], []
    if not owned(root, chart_path, text):
        return ["%s is not owned by the audit record, or was hand-edited: not rewritten"
                % CHART], []
    lines, rows = role_rows(text)
    if not rows:
        return ["%s has no ## Roles table: nothing to sync" % CHART], []
    listed = dict((slug, index) for slug, index, _cells in rows)
    agents = agent_slugs(root)
    shipped = survey_module.shipped_files(root)
    notes = []
    changes = []
    for slug in sorted(agents):
        if slug not in listed:
            notes.append("adopt %s from %s" % (slug, agents[slug]))
            changes.append(("adopt", slug, None))
    for slug, index, cells in rows:
        if slug in agents:
            continue
        # An earlier release adopted the agents a `--project` install ships. Their files are
        # there, so the row is taken out; calling them ghosts would be false.
        if ADOPTED in cells[0] and AGENTS.replace(os.sep, "/") + "/" + slug + ".md" in shipped:
            notes.append("drop %s: the install ships it, nobody hired it" % slug)
            changes.append(("drop", slug, index))
            continue
        if cells[0].endswith(GHOST):
            continue
        notes.append("mark %s ghost: %s is gone" % (slug, agents.get(slug, "its file")))
        changes.append(("ghost", slug, index))
    if not notes:
        return ["nothing to sync: %d agent(s), %d role row(s)" % (len(agents), len(rows))], []
    return notes, changes


def sync(root, execute=False):
    """Apply the plan. Returns (outcome, notes)."""
    notes, changes = plan(root)
    if not changes:
        return "clean", notes
    if not execute:
        return "display", notes
    chart_path = os.path.join(root, CHART)
    text = read(chart_path)
    lines, rows = role_rows(text)
    agents = agent_slugs(root)
    by_slug = dict((slug, index) for slug, index, _cells in rows)
    # Adopted rows go after the last role row, in the table's column shape.
    insert_at = max([index for _slug, index, _cells in rows]) + 1 if rows else None
    adopted = []
    for action, slug, index in changes:
        if action == "adopt":
            specialist = "3 (IC)"
            adopted.append("| %s %s | (adopted) | %s | %s | %s |"
                           % (slug, ADOPTED, specialist, agents[slug],
                              "(declared in its handbook)"))
        elif action == "ghost" and index is not None:
            cells = lines[index].strip().strip("|").split("|")
            cells[0] = " " + cells[0].strip() + " " + GHOST + " "
            lines[index] = "|" + "|".join(cells) + "|"
    if adopted:
        lines[insert_at:insert_at] = adopted
    for index in sorted((i for action, _slug, i in changes if action == "drop"), reverse=True):
        del lines[index]
    stamp = "<!-- Synced: %s -->" % datetime.date.today().isoformat()
    body = "\n".join(lines)
    if SYNCED_RE.search(body):
        body = SYNCED_RE.sub(stamp, body, count=1)
    else:
        body = body.rstrip("\n") + "\n\n" + stamp + "\n"
    write(chart_path, body)
    # The sync's own write must not break ownership for the next run: the record follows.
    record = load_record(root)
    if record is not None:
        record.setdefault("generated", {})[CHART] = {
            "sha256": sha_bytes(body),
        }
        import json
        write(os.path.join(root, RECORD), json.dumps(record, indent=2, sort_keys=True) + "\n")
    return "written", notes
