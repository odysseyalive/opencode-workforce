"""handoff: a handoff's work as data, one entry per separate thing.

The defect it prevents, measured by claude-workforce on 2026-12-24 and reproduced here: a handoff
was picked up and the list showed one line for it. The model had done the splitting, so a bullet
that bundled four jobs became one row, and every job stopped at the handoff was left out, because
the step named only two of the three sections. Splitting is now done once, by the session that
knows the work, into `items.json` beside JOB.md; picking up copies it row for row.

  owf handoff check <folder>                 is items.json complete and well formed
  owf handoff render <folder>                write JOB.md's three work sections from it
  owf handoff load <folder> --asks <file>    one row per entry onto this message's checklist

THE SHAPE is version 1, agreed with claude-workforce so a handoff reads the same in both:
`{"version": 1, "items": [...]}`, unknown fields ignored. Every entry has `id`, `title` (one line,
60 characters), `ask` (one line), `kind` and `done_when`. Kind `resume` also has `resume`, kind
`decision` also has `options`. Optional: `after` (ids) and `replaces` (`[{session, issue, ask}]`,
rows already on a list).

A DECISION LOADS AS `blocked`: an open row here makes the plugin continue the turn by itself, and
nothing can continue a choice only the user can make.

LOADING TWICE ADDS NOTHING. A loaded row carries `from`, `<folder>#<id>`, and is looked for in the
checklist and in the session's issue record, which also keeps the rows already finished.

Exit 0 done, 1 the file is not valid, 2 usage or unreadable, 3 git tracks the handoff, so no session
here wrote it and the user decides, 4 no items.json or a newer version: use the skill's prose step.
Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import json
import os
import re
import subprocess
import sys

VERSION = 1
KINDS = ("open", "resume", "decision")
ID_RX = re.compile(r"[a-z0-9][a-z0-9-]{0,39}\Z")
TITLE_MAX = 60
# `CARRY_ASK` in owf/plugin/asks.js: a longer row is cut there, so it is never written longer.
ROW_MAX = 200
SECTIONS = (("## Stopped at handoff", "resume"), ("## Open items", "open"),
            ("## Waiting on the user", "decision"))
USAGE = "usage: owf handoff check|render <folder> | load <folder> --asks <file> [--tracked-ok]\n"


def one_line(value):
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value


def read(folder):
    """(items, None), or (None, (exit code, why))."""
    path = os.path.join(folder, "items.json")
    if not os.path.isfile(path) or os.path.islink(path):
        return None, (4, "no items.json in %s" % folder)
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (IOError, ValueError) as exc:
        return None, (1, "items.json cannot be read: %s" % exc)
    version = data.get("version") if isinstance(data, dict) else None
    if isinstance(version, int) and version > VERSION:
        return None, (4, "items.json is version %d; this install reads %d" % (version, VERSION))
    if version != VERSION or not isinstance(data.get("items"), list):
        return None, (1, "items.json needs \"version\": 1 and a list of \"items\"")
    found = problems(data["items"])
    return (None, (1, "\n".join(found))) if found else (data["items"], None)


def problems(items):
    out, ids = [], [item.get("id") for item in items if isinstance(item, dict)]
    for number, item in enumerate(items, 1):
        if not isinstance(item, dict):
            out.append("item %d is not an object" % number)
            continue
        name = "item %d (%s)" % (number, item.get("id") or "no id")

        def need(ok, why):
            if not ok:
                out.append("%s: %s" % (name, why))
        need(isinstance(item.get("id"), str) and ID_RX.match(item["id"]),
             "id must match [a-z0-9][a-z0-9-]{0,39}")
        need(ids.count(item.get("id")) == 1, "id is used twice")
        need(one_line(item.get("title")) and len(item["title"]) <= TITLE_MAX,
             "title must be one line of at most %d characters" % TITLE_MAX)
        need(one_line(item.get("ask")), "ask must be one line")
        need(one_line(item.get("done_when")), "done_when must be one line")
        need(item.get("kind") in KINDS, "kind must be open, resume or decision")
        if item.get("kind") == "resume":
            need(isinstance(item.get("resume"), str) and item["resume"].strip(),
                 "a stopped job needs resume, the order or command that continues it")
        if item.get("kind") == "decision":
            options = item.get("options")
            need(isinstance(options, list) and options and all(one_line(o) for o in options),
                 "a decision needs options")
        after = item.get("after", [])
        need(isinstance(after, list) and all(a in ids and a != item.get("id") for a in after),
             "after must list ids of other items")
        replaces = item.get("replaces", [])
        need(isinstance(replaces, list) and all(isinstance(r, dict) for r in replaces),
             "replaces must be a list of {session, issue, ask}")
    return out


def in_order(items):
    """The entries in file order, except that none comes before one it waits on. A circle of
    waits keeps file order."""
    left, done, out = list(items), set(), []
    while left:
        ready = next((i for i in left if all(a in done for a in i.get("after", []))), left[0])
        left.remove(ready)
        done.add(ready["id"])
        out.append(ready)
    return out


def row_text(item):
    """The row the user reads: the title, and the rest while it fits the row."""
    text = {"resume": "Resume: ", "decision": "Decide: "}.get(item["kind"], "") + item["title"]
    ask = " ".join(item["ask"].split())
    more = [ask] if ask.lower() != item["title"].strip().lower() else []
    if item["kind"] == "decision":
        more.append("(" + " / ".join(item["options"]) + ")")
    full = text + (": " + " ".join(more) if more else "")
    return full if len(full) <= ROW_MAX else text


def bullet(item):
    parts = ["- %s: %s" % (item["title"], " ".join(item["ask"].split())),
             "Done when: %s" % item["done_when"]]
    if item["kind"] == "resume":
        parts.append("Resume: %s" % " ".join(item["resume"].split()))
    if item["kind"] == "decision":
        parts.append("Options: %s" % " / ".join(item["options"]))
    if item.get("after"):
        parts.append("After: %s" % ", ".join(item["after"]))
    return " ".join(part if part.endswith((".", "?", "!")) else part + "." for part in parts)


def render(folder, items):
    """JOB.md with its three work sections written from the entries. The headings must be there:
    the skill says never to drop one, and guessing where one belongs could overwrite prose."""
    path = os.path.join(folder, "JOB.md")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    for heading, kind in SECTIONS:
        body = "\n".join(bullet(i) for i in in_order(items) if i["kind"] == kind) or "- none"
        rx = re.compile(r"(?ms)^%s[ \t]*$.*?(?=^## |\Z)" % re.escape(heading))
        if len(rx.findall(text)) != 1:
            raise ValueError("JOB.md needs exactly one `%s` heading" % heading)
        text = rx.sub(lambda _m: "%s\n%s\n\n" % (heading, body), text)
    write(path, text.rstrip("\n") + "\n")


def write(path, text):
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as handle:
        handle.write(text)
    os.replace(tmp, path)


def tracked(folder):
    """True when git tracks the handoff: it came with the repository."""
    try:
        with open(os.devnull, "r+") as null:
            out = subprocess.check_output(["git", "-C", folder, "ls-files", "--", "JOB.md",
                                           "items.json"], stdin=null, stderr=null)
        return bool(out.strip())
    except (OSError, subprocess.CalledProcessError):
        return False


def loaded(asks_path, data):
    """Every `from` this session already has, on this checklist or in its issue record."""
    rows = list(data.get("items") or [])
    session = re.sub(r"\.i[0-9]+\.json\Z", "", os.path.basename(asks_path))
    record = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(asks_path))), "issues",
                          session + ".json")
    try:
        with open(record, encoding="utf-8") as handle:
            for issue in json.load(handle).get("issues") or []:
                rows += issue.get("items") or []
    except (IOError, ValueError, AttributeError):
        pass    # no record yet: the checklist is all there is
    return set(row.get("from") for row in rows if isinstance(row, dict)), session


def load(folder, items, asks_path):
    """Put one row per entry on the checklist. Returns (rows added, rows already there)."""
    with open(asks_path, encoding="utf-8") as handle:
        data = json.load(handle)
    have, session = loaded(asks_path, data)
    name, added, there = os.path.basename(os.path.abspath(folder)), [], 0
    for item in in_order(items):
        source = "%s#%s" % (name, item["id"])
        if source in have:
            there += 1
            continue
        added.append({"ask": row_text(item), "from": source,
                      "status": "blocked" if item["kind"] == "decision" else "open"})
        for old in item.get("replaces", []):
            for row in data.get("carried") or []:
                if (row.get("issue") == old.get("issue") and row.get("ask") == old.get("ask")
                        and old.get("session") in (None, "", session, row.get("session"))):
                    row["status"] = "superseded"
    data["items"] = (data.get("items") or []) + added
    if added and not data.get("title"):
        data["title"] = "Pick up " + name
    write(asks_path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return added, there


def run(argv):
    args = [a for a in argv if a != "--tracked-ok"]
    asks = None
    if "--asks" in args[:-1]:
        at = args.index("--asks")
        asks = args[at + 1]
        del args[at:at + 2]
    if len(args) != 2 or args[0] not in ("check", "render", "load") or \
            (args[0] == "load") != bool(asks):
        sys.stderr.write(USAGE)
        return 2
    command, folder = args
    items, wrong = read(folder)
    if wrong:
        sys.stderr.write("owf handoff: %s\n" % wrong[1])
        if wrong[0] == 4:
            sys.stderr.write("owf handoff: nothing loaded; read JOB.md and add one row per thing\n")
        return wrong[0]
    try:
        if command == "check":
            print("handoff: %d item(s): %s" % (len(items), ", ".join(
                "%d %s" % (sum(i["kind"] == k for i in items), k) for k in KINDS)))
        elif command == "render":
            render(folder, items)
            print("handoff: JOB.md written from %d item(s)" % len(items))
        else:
            if tracked(folder) and "--tracked-ok" not in argv:
                sys.stderr.write("owf handoff: git tracks this handoff, so no session here wrote "
                                 "it. Ask the user, and load it with --tracked-ok on their yes\n")
                return 3
            added, there = load(folder, items, asks)
            print("handoff: %d row(s) added, %d already there" % (len(added), there))
            for row in added:
                print("  %s  %s" % (row["status"], row["ask"]))
    except (IOError, OSError, ValueError) as exc:
        sys.stderr.write("owf handoff: %s\n" % exc)
        return 2
    return 0
