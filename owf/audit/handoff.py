"""handoff: a handoff's work as data, one entry per separate thing.

The defect it prevents, measured by claude-workforce on 2026-12-24 and reproduced here: a handoff
was picked up and the list showed one line for it. The model had done the splitting, so a bullet
that bundled four jobs became one row, and every job stopped at the handoff was left out, because
the step named only two of the three sections. Splitting is now done once, by the session that
knows the work, into `items.json` beside JOB.md; picking up copies it row for row.

  owf handoff check <folder>                 is items.json complete and well formed
  owf handoff render <folder>                write JOB.md's three work sections from it
  owf handoff load <folder> --asks <file>    one row per entry onto this message's checklist
  owf handoff origin <folder>                did a session here write it, as far as git can tell

THE SHAPE is version 1, agreed with claude-workforce so a handoff reads the same in both:
`{"version": 1, "items": [...]}`, unknown fields ignored. Every entry has `id`, `title` (one line,
60 characters), `ask` (one line), `kind` and `done_when`. Kind `resume` also has `resume`, kind
`decision` also has `options`. Optional: `after` (ids) and `replaces` (`[{session, issue, ask}]`,
rows already on a list) and `held` (one line: the user said to wait with it).

A HELD ROW STAYS HELD. Its entry loaded as `open`, and the plugin then ordered work the user had told
the session to wait with. `render` puts `held` on the entry that replaces such a row, and an entry
with `held` loads as `held`. The field is shared with claude-workforce and pi-workforce: the user's
words where the list has them, else `HELD_TEXT`. Pi 1.6.0 refuses anything but text. `true` is read too.

A DECISION LOADS AS `blocked`: an open row here makes the plugin continue the turn by itself, and
nothing can continue a choice only the user can make.

NOTHING IS LEFT BEHIND UNSAID. `render` lists every row still open on the writing session's list
that no entry `replaces`, so forgetting one takes ignoring a line that names it (claude-workforce
1.121.0, `wf-handoff-items`, as are the rules on titles, circles and resume lines).

LOADING TWICE ADDS NOTHING. A loaded row carries `from`, `<folder>#<id>`, and is looked for in the
checklist and in the session's issue record, which also keeps the rows already finished.

Exit 0 done, 1 the file is not valid, 2 usage, unreadable, not a handoff folder or behind a link,
3 git tracks the
handoff or cannot say whether it does, so the user decides (`origin`), 4 no items.json or a newer
version: use the skill's prose step.
Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import errno
import json
import os
import re
import subprocess
import sys

from owf.audit import gitsafe
from owf.audit.survey import MAX_STATE, read_regular

VERSION = 1
KINDS = ("open", "resume", "decision")
ID_RX = re.compile(r"[a-z0-9][a-z0-9-]{0,39}\Z")
TITLE_MAX = 60
# What only the old session, or its account, could use. The paths and ids of both hosts, since a
# handoff can be read by either.
RESUME_BANNED = re.compile(
    r"\b(?:TaskStop|SendMessage|resumeFromRunId|runResume)\b|\ba[0-9a-f]{16}\b|\bses_\w{8,}"
    r"|/tmp/(?:claude-|opencode\b)|(?:~|\$HOME|\$\{HOME\}|/home/[^/\s]+)/"
    r"(?:\.claude|\.config/opencode|\.local/share/opencode)(?:/|\b)")
# `CARRY_ASK` in owf/plugin/asks.js: a longer row is cut there, so it is never written longer.
ROW_MAX = 200
# `HELD` in owf/plugin/asks.js.
HELD_RX = re.compile(r"(?:held|on hold)(?![-\w])|not yet(?! *[-\w])", re.A)
HELD_TEXT = "until the user says go"
HELD_MAX = 120
# The sentence with which a user asks to wait.
HOLD_RX = re.compile(r"\b(?:wait (?:with|until|till|for|before)|hold off|on hold|not yet|(?:until|till) i\b"
                     r"|(?:do not|don['\u2019]?t)\b.*\byet)\b", re.I)
SECTIONS = (("## Stopped at handoff", "resume"), ("## Open items", "open"),
            ("## Waiting on the user", "decision"))
USAGE = ("usage: owf handoff check|render|origin <folder> | "
         "load <folder> --asks <file> [--tracked-ok]\n")


def text_of(path):
    return read_regular(path, MAX_STATE)


def one_line(value):
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value


def read(folder):
    """(items, None), or (None, (exit code, why))."""
    path = os.path.join(folder, "items.json")
    if not os.path.isfile(path) or os.path.islink(path):
        return None, (4, "no items.json in %s" % folder)
    try:
        data = json.loads(text_of(path))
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
    def lower(item):
        return " ".join(str(item.get("title")).split()).lower()
    out, ids = [], [item.get("id") for item in items if isinstance(item, dict)]
    titles = [lower(item) for item in items if isinstance(item, dict)]
    for number, item in enumerate(items, 1):
        if not isinstance(item, dict):
            out.append("item %d is not an object" % number)
            continue
        name = "item %d (%s)" % (number, printable(item.get("id") or "no id", 40))

        def need(ok, why):
            if not ok:
                out.append("%s: %s" % (name, why))
        need(isinstance(item.get("id"), str) and ID_RX.match(item["id"]),
             "id must match [a-z0-9][a-z0-9-]{0,39}")
        need(ids.count(item.get("id")) == 1, "id is used twice")
        need(titles.count(lower(item)) == 1, "title is used twice, and the title is what a row shows")
        need(one_line(item.get("title")) and len(item["title"]) <= TITLE_MAX,
             "title must be one line of at most %d characters" % TITLE_MAX)
        need(one_line(item.get("ask")), "ask must be one line")
        need(one_line(item.get("done_when")), "done_when must be one line")
        need(item.get("kind") in KINDS, "kind must be open, resume or decision")
        if item.get("kind") == "resume":
            need(one_line(item.get("resume")),
                 "a stopped job needs resume, one line: the order or command that continues it")
            need(not RESUME_BANNED.search(str(item.get("resume"))),
                 "resume must work without the old session: no agent, task or session id, and "
                 "no scratchpad or account path")
        if item.get("kind") == "decision":
            options = item.get("options")
            need(isinstance(options, list) and len(options) > 1
                 and all(one_line(o) for o in options), "a decision needs options, two or more")
        need("held" not in item or one_line(item["held"])
             or (item["held"] is True and item.get("kind") == "open"),
             "held must be one line, the user's words, or true on an open item")
        after = item.get("after", [])
        need(isinstance(after, list) and all(a in ids and a != item.get("id") for a in after),
             "after must list ids of other items")
        replaces = item.get("replaces", [])
        need(isinstance(replaces, list) and all(isinstance(r, dict) for r in replaces),
             "replaces must be a list of {session, issue, ask}")
    if not out and in_order(items) is None:
        out.append("after goes round in a circle")
    return out


def bundled(items):
    """The entries whose `replaces` names rows with different words. Loading one closed every row
    it named, so a single entry could close hundreds of requests nobody had looked at."""
    def words(row):
        return " ".join(str(row.get("ask")).split()).lower().rstrip(".,;:!")
    return [i for i in items if len(set(words(r) for r in i.get("replaces", []))) > 1]


def in_order(items):
    """The entries in file order, except that none comes before one it waits on. None when the
    waits go round in a circle."""
    left, done, out = list(items), set(), []
    while left:
        ready = next((i for i in left if all(a in done for a in i.get("after", []))), None)
        if ready is None:
            return None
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
    if item.get("held"):
        parts.append("Held: %s" % (HELD_TEXT if item["held"] is True else item["held"].strip()))
    if item.get("after"):
        parts.append("After: %s" % ", ".join(item["after"]))
    return " ".join(part if part.endswith((".", "?", "!")) else part + "." for part in parts)


def render(folder, items):
    """JOB.md with its three work sections written from the entries. The headings must be there:
    the skill says never to drop one, and guessing where one belongs could overwrite prose."""
    path = os.path.join(folder, "JOB.md")
    text = text_of(path)
    for heading, kind in SECTIONS:
        body = "\n".join(bullet(i) for i in in_order(items)
                         if ("decision" if i.get("held") else i["kind"]) == kind) or "- none"
        rx = re.compile(r"(?ms)^%s[ \t]*$.*?(?=^## |\Z)" % re.escape(heading))
        if len(rx.findall(text)) != 1:
            raise ValueError("JOB.md needs exactly one `%s` heading" % heading)
        text = rx.sub(lambda _m: "%s\n%s\n\n" % (heading, body), text)
    write(path, text.rstrip("\n") + "\n")


def writer_issues(folder):
    """The issues of the session that JOB.md names, or None without a record in this project."""
    found = re.search(r"(?m)^session:[ \t]*([A-Za-z0-9_-]+)[ \t]*$",
                      text_of(os.path.join(folder, "JOB.md")))
    record = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(folder))), "issues",
                          "%s.json" % (found.group(1) if found else ""))
    try:
        return json.loads(text_of(record))["issues"]
    except (IOError, ValueError, KeyError, TypeError):
        return None


def status_word(row):
    return str(row.get("status")).strip(". ").lower()


def hold_words(issue, row):
    """The user's words that hold the row, from the row or from the message he typed, one line."""
    typed = "" if issue.get("peer") or issue.get("child") else issue.get("ask")
    for text in (row.get("ask"), typed):
        for sentence in re.split(r"(?<=[.!?;])\s+", " ".join(str(text or "").split())):
            if HOLD_RX.search(sentence):
                return sentence[:HELD_MAX].strip()
    return HELD_TEXT


def keep_holds(folder, items):
    """Mark every entry that replaces a held row as held, in items.json too. A decision is not
    marked: it loads as `blocked`, which is not worked either."""
    rows = dict(((issue.get("id"), str(row.get("ask"))[:ROW_MAX]), hold_words(issue, row))
                for issue in writer_issues(folder) or [] for row in issue.get("items") or []
                if HELD_RX.match(status_word(row)))
    marked = [(i, rows[key]) for i in items if not i.get("held") and i["kind"] != "decision"
              for key in ((r.get("issue"), str(r.get("ask"))[:ROW_MAX]) for r in i.get("replaces", []))
              if key in rows]
    for item, words in marked:
        if item["kind"] != "open":
            raise ValueError("%s: the user holds the row it replaces, so its kind must be open"
                             % item["id"])
        item["held"] = words
    if marked:
        path = os.path.join(folder, "items.json")
        data = json.loads(text_of(path))
        data["items"] = items
        write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def uncovered(folder, items):
    """The rows still open on the writing session's list that no entry replaces, as (issue, ask),
    or None when JOB.md names no session with a record in this project."""
    issues = writer_issues(folder)
    if issues is None:
        return None
    named = set((r.get("issue"), str(r.get("ask"))[:ROW_MAX]) for i in items
                for r in i.get("replaces", []))
    closed = ("done", "answered", "dropped", "superseded", "standing")

    def held(issue):
        """The session's rows; for a user's message it never split, the message itself."""
        rows = [r for r in issue.get("items") or [] if r.get("ask") and not r.get("channel")]
        own = [r for r in rows if not r.get("fallback")]
        return own if own or issue.get("peer") or issue.get("child") else rows
    return [(issue.get("id"), row["ask"] + (" (held)" if HELD_RX.match(status_word(row)) else ""))
            for issue in issues if issue.get("state") == "open"
            for row in held(issue)
            if status_word(row) not in closed
            and (issue.get("id"), row["ask"][:ROW_MAX]) not in named]


def linked(folder, asks):
    """The first link between the project's folder and what a handoff holds, or "".

    The skill moves from and deletes a folder that `origin` calls HERE, so no folder outside the
    project may pass for one. The project's own folder may be a link; `.opencode` may not, unlike for
    the plugin's notes, because nothing is
    deleted there."""
    jobs = os.path.dirname(folder)
    ours = [os.path.dirname(os.path.dirname(jobs)), os.path.dirname(jobs), jobs, folder,
            os.path.join(folder, "JOB.md"), os.path.join(folder, "items.json")]
    if asks:
        there = os.path.dirname(os.path.abspath(asks))
        ours += [os.path.dirname(there), there]
    return next((at for at in ours if os.path.islink(at)), "")


def write(path, text):
    """Beside the file under a name nobody else holds, then moved over it, so a link at either name
    is never written through. The name ends as the file's own does, for the ignore rules."""
    tmp = os.path.join(os.path.dirname(path), ".%d.%s" % (os.getpid(), os.path.basename(path)))
    mode = os.stat(path).st_mode & 0o777 if os.path.isfile(path) and not os.path.islink(path) else None
    out = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
    try:
        with os.fdopen(out, "w", encoding="utf-8") as handle:
            handle.write(text)
        if mode is not None:
            os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        os.remove(tmp)
        raise


def project_of(folder):
    """The project of the job folder `<project>/.opencode/workforce/jobs/<folder>`, or None for
    anything else. A file in it, or a path that does not exist, is tracked by nobody, and `origin`
    answered HERE for it."""
    path = os.path.abspath(folder)
    parts = path.split(os.sep)
    if not folder or parts[-4:-1] != [".opencode", "workforce", "jobs"] or not os.path.isdir(path):
        return None
    return os.sep.join(parts[:-4]) or os.sep


def printable(text, limit=160):
    """Words from a file or from git, on one line and short, so they cannot pass for ours."""
    return "".join(c for c in str(text) if c.isprintable())[:limit]


def git_holders(project, folder):
    """Every folder from `folder` up that holds a `.git`, nearest first, ending with the project's
    own repository. Found by name, because git asked from `folder` answers for the nearest
    repository, and an archive or a clone can plant one there."""
    top, at, found = os.path.realpath(project), os.path.realpath(folder), []
    while True:
        if os.path.lexists(os.path.join(at, ".git")):
            found.append(at)
            if (top + os.sep).startswith(at.rstrip(os.sep) + os.sep):
                return found
        if os.path.dirname(at) == at:
            return found
        at = os.path.dirname(at)


def ask_git(root, args, env):
    """(output, "") from git in the repository at `root`, or (None, why it could not answer)."""
    try:
        done = gitsafe.run(root, args, env, 20)
    except subprocess.TimeoutExpired:
        return None, "git took over 20 seconds in %s" % root
    except OSError as exc:
        if exc.errno == errno.ENOENT:
            return None, "git is not installed, and %s holds a .git" % root
        return None, "git could not start: %s" % exc.strerror
    said = done.stderr.decode("utf-8", "replace")
    # Git can fail to read a part of the index, say so, and still exit 0.
    if done.returncode == 0 and not re.search(r"(?m)^(?:error|fatal):", said):
        return done.stdout.decode("utf-8", "replace"), ""
    if "dubious ownership" in said:
        return None, "git will not read the repository at %s, because another user owns it" % root
    # Quoted as git's words: a planted `.git` file can put any text in them. Git may print a hint or
    # a warning before the error.
    lines = said.strip().split("\n")
    first = next((x for x in lines if x.startswith(("error:", "fatal:"))), lines[0])
    first = printable(first).replace('"', "'")
    return None, "git in %s said \"%s\"" % (root, first)


def origin(folder):
    """("here" | "tracked" | "unknown", why): did a session here write the handoff?

    The defect: a git that failed, and a repository planted nearer than the project's own, both
    read as "not tracked", so a cloned handoff was loaded with nobody asked. Every repository up to
    the project's own is now asked about itself alone, and "here" means that each one answered and
    none tracks it, or that there is none, where git can say nothing (claude-workforce 1.126.1)."""
    real, tracked, unknown = os.path.realpath(folder), False, ""
    for root in git_holders(project_of(folder), folder):
        # The ceiling makes a broken `.git` an error, never a walk up to another repository.
        env = {"GIT_CEILING_DIRECTORIES": os.path.dirname(root)}
        top, why = ask_git(root, ["rev-parse", "--show-toplevel"], env)
        if top is not None and os.path.realpath(top.rstrip("\n")) != root:
            top, why = None, "git at %s answers for another folder" % root
        if top is not None:
            # Any file in the folder counts. icase: a disk that ignores case reads job.md as JOB.md.
            name = ":(literal,icase)" + os.path.relpath(real, root)
            listed, why = ask_git(root, ["ls-files", "-z", "--", name], env)
            tracked = tracked or bool(listed)
        unknown = unknown or why
    if tracked:
        return "tracked", "git tracks this handoff, so no session here wrote it"
    if unknown:
        return "unknown", "git could not say whether this handoff came with the repository (%s)" \
            % printable(unknown, 600)
    return "here", ""


def loaded(asks_path, data):
    """Every `from` this session already has, on this checklist or in its issue record."""
    rows = list(data.get("items") or [])
    session = re.sub(r"\.i[0-9]+\.json\Z", "", os.path.basename(asks_path))
    record = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(asks_path))), "issues",
                          session + ".json")
    try:
        for issue in json.loads(text_of(record)).get("issues") or []:
            rows += issue.get("items") or []
    except (IOError, ValueError, AttributeError):
        pass    # no record yet: the checklist is all there is
    return set(row.get("from") for row in rows if isinstance(row, dict)), session


def load(folder, items, asks_path):
    """Put one row per entry on the checklist. Returns (rows added, rows already there)."""
    data = json.loads(text_of(asks_path))
    have, session = loaded(asks_path, data)
    name, added, there = os.path.basename(os.path.abspath(folder)), [], 0
    many = bundled(items)
    for item in in_order(items):
        source = "%s#%s" % (name, item["id"])
        if source in have:
            there += 1
            continue
        added.append({"ask": row_text(item), "from": source,
                      "status": "held" if item.get("held")
                      else "blocked" if item["kind"] == "decision" else "open"})
        for old in [] if item in many else item.get("replaces", []):
            supersede(data, old, session)
    data["items"] = (data.get("items") or []) + added
    if added and not data.get("title"):
        data["title"] = "Pick up " + name
    write(asks_path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return added, there


def supersede(data, old, session):
    """Close the row an entry replaces, where it lives. The plugin writes a carried row that names
    another session back into that session's own record."""
    ask = str(old.get("ask"))[:ROW_MAX]
    theirs = old.get("session") if old.get("session") != session else None
    carried = data.setdefault("carried", [])
    for row in carried:
        if (row.get("issue"), row.get("ask"), row.get("session") or None) == \
                (old.get("issue"), ask, theirs):
            row["status"] = "superseded"
            return
    row = {"issue": old.get("issue"), "ask": ask, "status": "superseded"}
    carried.append(dict(row, session=theirs) if theirs else row)


def run(argv):
    args = [a for a in argv if a != "--tracked-ok"]
    asks = None
    if "--asks" in args[:-1]:
        at = args.index("--asks")
        asks = args[at + 1]
        del args[at:at + 2]
    if len(args) != 2 or args[0] not in ("check", "render", "load", "origin") or \
            (args[0] == "load") != bool(asks):
        sys.stderr.write(USAGE)
        return 2
    command, folder = args
    if project_of(folder) is None:
        sys.stderr.write("owf handoff: \"%s\" is not a handoff folder; name the folder itself, "
                         "<project>/.opencode/workforce/jobs/<name>\n" % printable(folder))
        return 2
    folder = os.path.abspath(folder)
    link = linked(folder, asks)
    if link:
        sys.stderr.write("owf handoff: STOP, %s is a link: save, move and delete nothing there, and "
                         "tell the user\n" % printable(link, 600))
        return 2
    # Asked before items.json is read, so nothing of a handoff that came with a repository is shown.
    why = origin(folder)[1] if command in ("origin", "load") else ""
    if command == "origin":
        print("NOT FROM HERE: %s" % why if why else "HERE")
        return 3 if why else 0
    if why and "--tracked-ok" not in argv:
        sys.stderr.write("owf handoff: %s. Ask the user, and load it with --tracked-ok on their "
                         "yes\n" % why)
        return 3
    items, wrong = read(folder)
    many = [] if wrong else bundled(items)
    if many and command != "load":
        wrong = (1, "\n".join("%s: replaces names rows with different words; write one entry per "
                              "row, or name several only when they say the same" % i["id"]
                              for i in many))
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
            keep_holds(folder, items)
            render(folder, items)
            print("handoff: JOB.md written from %d item(s)" % len(items))
            left = uncovered(folder, items)
            if left is None:
                print("handoff: open rows not compared, JOB.md names no session recorded here")
            elif left:
                print("STILL OPEN on this session's list, and no entry replaces it (add an entry "
                      "for each, or tell the user it is left out on purpose):")
                for issue, ask in left:
                    print("  %s  %s" % (issue, ask))
            else:
                print("handoff: every open row on this session's list is covered")
        else:
            added, there = load(folder, items, asks)
            print("handoff: %d row(s) added, %d already there" % (len(added), there))
            for row in added:
                print("  %s  %s" % (row["status"], row["ask"]))
            if many:
                print("handoff: %s: replaces names rows with different words, so those rows were "
                      "left open; close each one its entry covers"
                      % ", ".join(i["id"] for i in many))
    except (IOError, OSError, ValueError) as exc:
        sys.stderr.write("owf handoff: %s\n" % exc)
        return 2
    return 0
