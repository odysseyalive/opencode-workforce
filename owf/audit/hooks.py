#!/usr/bin/env python3
"""hooks - what is actually enforcing anything here.

Wave 4, from the upstream's `hooks` procedure (inventory §4: "`hooks` becomes 'what plugins are
installed'"). The defect it prevents is a report that says "the guard is on" without naming the
file that registers it, which is how a plugin that failed to load passes for a guard.

Reads the plugin files on this host (or in this checkout) and prints, per file, the hook points
it registers. A plugin file that registers none is named too: it is loaded and does nothing,
which is a finding worth seeing rather than a silence. The files beside an `index.js` are its
modules only when its imports reach them, so the import graph is walked and a module nothing
imports is named as an orphan: it ships, it is counted, and it never runs. That holds for a
directory with a `package.json`, which loads through its entry. In a plain directory a file the
entry does not import is reported as a plugin of its own.

Exit 0 on a report, 2 when there is no plugin directory to read.

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import os
import re
import sys

HOOK = re.compile(r"\.hook\(\s*[\"']([A-Za-z0-9_.-]+)[\"']")
AREA = re.compile(r"ctx\.([A-Za-z0-9_]+)\.hook\(")
# Comments go first, strings kept, so an import that was commented out does not count as one.
COMMENT = re.compile(r"""("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|//[^\n]*|/\*.*?\*/""", re.S)
IMPORT = re.compile(r"\b(?:from|import)\s*\(?\s*[\"'](\.{1,2}/[^\"'\n]+)[\"']")


def read_text(path):
    with open(path, "r") as handle:
        return handle.read()


def plugin_dirs(root):
    """Every directory this host loads plugins from, nearest first, that exists."""
    candidates = [
        os.path.join(root, "plugins", "owf"),
        os.path.join(root, ".opencode", "plugins"),
        os.path.join(root, "owf", "plugin"),
    ]
    found = []
    for path in candidates:
        if os.path.isdir(path) and path not in found:
            found.append(path)
    return found


def reachable(entry):
    """Every file the entry's relative imports lead to, the entry included."""
    seen = set()
    queue = [os.path.normpath(entry)]
    while queue:
        path = queue.pop()
        if path in seen or not os.path.isfile(path):
            continue
        seen.add(path)
        code = COMMENT.sub(lambda match: match.group(1) or " ", read_text(path))
        for target in IMPORT.findall(code):
            queue.append(os.path.normpath(os.path.join(os.path.dirname(path), target)))
    return seen


def scan(path):
    """(file, sorted events, areas) for one plugin file."""
    text = read_text(path)
    events = sorted(set(HOOK.findall(text)))
    areas = []
    for area in AREA.findall(text):
        if area not in areas:
            areas.append(area)
    return {"file": path, "events": events, "areas": areas}


def run(argv):
    root = os.getcwd()
    as_json = False
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--root":
            if not args:
                sys.stderr.write("owf hooks: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg == "--json":
            as_json = True
        elif arg in ("-h", "--help"):
            print("usage: owf hooks [--root DIR] [--json]\n\n"
                  "List every plugin file and the hook points it registers. Read-only.\n")
            return 0
        else:
            sys.stderr.write("owf hooks: unknown argument %r\n" % arg)
            return 2

    if not os.path.isdir(root):
        sys.stderr.write("owf hooks: no such directory %s\n" % root)
        return 2

    report = []
    for directory in plugin_dirs(root):
        names = [name for name in sorted(os.listdir(directory))
                 if os.path.isfile(os.path.join(directory, name)) and name.endswith(".js")]
        entry = "index.js" if "index.js" in names else None
        if entry:
            item = scan(os.path.join(directory, entry))
            item["role"] = "plugin"
            graph = reachable(os.path.join(directory, entry))
            others = [name for name in names if name != entry]
            item["modules"] = [name for name in others
                               if os.path.normpath(os.path.join(directory, name)) in graph]
            rest = [name for name in others if name not in item["modules"]]
            packaged = os.path.isfile(os.path.join(directory, "package.json"))
            item["orphans"] = rest if packaged else []
            item["directory"] = directory
            report.append(item)
            names = [] if packaged else rest
        for name in names:
            item = scan(os.path.join(directory, name))
            item["role"] = "plugin"
            item["modules"] = []
            item["orphans"] = []
            item["directory"] = directory
            report.append(item)

    if not report:
        sys.stderr.write("owf hooks: no plugin files under %s\n" % root)
        return 2

    if as_json:
        import json
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0

    events = {}
    silent = []
    modules = 0
    for item in report:
        modules += len(item.get("modules") or [])
        if not item["events"]:
            silent.append(item["file"])
            continue
        for event in item["events"]:
            events.setdefault(event, []).append(os.path.basename(item["file"]))
    print("hooks: %d plugin file(s), %d module(s), %d hook point(s)"
          % (len(report), modules, len(events)))
    for event in sorted(events):
        print("  %-24s %s" % (event, ", ".join(sorted(set(events[event])))))
    for item in report:
        if item.get("modules"):
            print("  modules                  %s (imported by %s)"
                  % (", ".join(item["modules"]), os.path.basename(item["file"])))
        for name in item["orphans"]:
            print("  ORPHAN                   %s (nothing %s imports reaches it; it never runs)"
                  % (os.path.join(item["directory"], name), os.path.basename(item["file"])))
    for path in silent:
        print("  no hook registered       %s" % path)
    return 0
