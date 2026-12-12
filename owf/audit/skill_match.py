#!/usr/bin/env python3
"""skill_match - which installed skills a role should be told to invoke.

Ported from `workforce/bin/wf-skill-match` (wave 4, G5 decided 2026-12-12). The source's
defect: a website build hired the right titles and wrote the wrong job descriptions, four
skills that already existed on the host were never matched to the role that needed them, and
the handbook named none of them. An employee INVOKES skills; a procedure that names no skill
is a role working from memory next to an installed tool.

THE VERDICT IS `why_matched` AND NOTHING MORE. Description overlap is a heuristic signal,
and the tier caps the action: "look here" evidence, never a merge, a deletion or a rewrite.
A ranked list of candidates with its reasons attached is the deliverable.

CLASSIFY BY EXCLUSION, NEVER BY RECOGNITION. The three sources below are the layouts this
port was measured to have; anything else found while scanning them is REPORTED by path and
counted, because a matcher that silently skips what it does not recognise reports a clean
sweep over what it never looked at.

    project    <root>/.opencode/skills/<name>/SKILL.md
    personal   <config>/skills/<name>/SKILL.md
    plugin     <config>/plugins/**/skills/<name>/SKILL.md

`<config>` is `$XDG_CONFIG_HOME/opencode` or `~/.config/opencode`, or `--config-dir`.

Exit codes: 0 matched or matched nothing; 2 a caller error (no role, empty --root, an
unreadable root, a stdin payload that is not a JSON object).

Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import argparse
import json
import os
import re
import sys

FM_RX = re.compile(r"\A---\n(.*?)\n---\n", re.S)
FM_FIELD_RX = re.compile(r"^(name|description):\s*(.*)$", re.M)
TOKEN_RX = re.compile(r"[a-z0-9]+")

NAME_WEIGHT = 3
DESC_WEIGHT = 1
MIN_TOKEN = 2
STEM_MIN = 4
PLUGIN_DEPTH = 8

STOP = frozenset("""
a an and are as at be by for from has have in into is it its of on or that the
their them then there these this to use used uses using with when what which who
you your skill skills claude agent agents run runs opencode
""".split())


def tokens(text):
    return [t for t in TOKEN_RX.findall((text or "").lower())
            if len(t) >= MIN_TOKEN and t not in STOP]


def overlap(query, field):
    """The distinct query tokens with an exact or stem match in `field`."""
    field = set(field)
    hits = []
    for q in query:
        for t in field:
            if q == t or (min(len(q), len(t)) >= STEM_MIN
                          and (t.startswith(q) or q.startswith(t))):
                hits.append(q)
                break
    return hits


def parse_skill(text):
    """(name, description) from a SKILL.md body, or None when neither is there."""
    name = desc = None
    front = FM_RX.match(text)
    if front:
        for key, val in FM_FIELD_RX.findall(front.group(1)):
            val = val.strip().strip("'\"").strip()
            if not val:
                continue
            if key == "name":
                name = val
            else:
                desc = val
    body = text[front.end():] if front else text
    heading = prose = None
    for line in body.splitlines():
        text = line.strip()
        if not text or text.startswith(("```", "<!--", "---", "===")):
            continue
        if text.startswith("#"):
            if heading is None:
                heading = text.lstrip("#").strip()
        elif prose is None:
            prose = text
        if heading is not None and prose is not None:
            break
    name = name or heading
    desc = desc or prose
    if name is None and desc is None:
        return None
    return name, desc or ""


def note(notes, kind, path, why):
    notes.append({"kind": kind, "path": path, "why": why})


def scan_container(scope, base, notes):
    """Every `<base>/<name>/SKILL.md`. Everything else in `<base>` is reported."""
    out = []
    try:
        entries = sorted(os.listdir(base))
    except OSError as exc:
        note(notes, "unresolved", base, "unreadable skills container (%s)" % exc.strerror)
        return out
    for entry in entries:
        directory = os.path.join(base, entry)
        if not os.path.isdir(directory):
            note(notes, "unresolved", directory,
                 "file directly inside a skills container - not a skill directory")
            continue
        skill = os.path.join(directory, "SKILL.md")
        if os.path.isfile(skill):
            out.append((scope, skill))
        else:
            note(notes, "unresolved", directory,
                 "directory in a skills container with no SKILL.md")
    return out


def scan_plugins(base, notes):
    """Plugin skills by discovery: a SKILL.md whose grandparent is `skills`."""
    out = []
    for dirpath, dirnames, filenames in os.walk(base):
        rel = os.path.relpath(dirpath, base)
        depth = 0 if rel == os.curdir else rel.count(os.sep) + 1
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        truncated = False
        if depth >= PLUGIN_DEPTH:
            truncated = bool(dirnames)
            dirnames[:] = []
        if "SKILL.md" in filenames:
            skill = os.path.join(dirpath, "SKILL.md")
            if os.path.basename(os.path.dirname(dirpath)) == "skills":
                out.append(("plugin", skill))
            else:
                note(notes, "unresolved", skill,
                     "SKILL.md outside a `skills/` container - plugin layout not "
                     "recognised, so it was not matched")
        elif truncated:
            note(notes, "unresolved", dirpath,
                 "deeper than the %d-level plugin scan - not descended" % PLUGIN_DEPTH)
    return out


def default_config():
    root = os.environ.get("XDG_CONFIG_HOME")
    if root:
        return os.path.join(root, "opencode")
    return os.path.expanduser(os.path.join("~", ".config", "opencode"))


def collect(root, config_dir, notes):
    found, scanned = [], []
    for scope, base in (("project", os.path.join(root, ".opencode", "skills")),
                        ("personal", os.path.join(config_dir, "skills"))):
        present = os.path.isdir(base)
        scanned.append({"scope": scope, "path": base, "present": present})
        if present:
            found += scan_container(scope, base, notes)
    plugins = os.path.join(config_dir, "plugins")
    present = os.path.isdir(plugins)
    scanned.append({"scope": "plugin", "path": plugins, "present": present})
    if present:
        found += scan_plugins(plugins, notes)
    return found, scanned


def rank(found, query, notes):
    """Score every readable skill; return the matches, best first."""
    matches, read_ok = [], 0
    for scope, path in found:
        try:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
        except (IOError, OSError, UnicodeDecodeError) as exc:
            note(notes, "quarantined", path, "unreadable (%s)" % type(exc).__name__)
            continue
        parsed = parse_skill(text)
        if parsed is None:
            note(notes, "quarantined", path,
                 "no frontmatter name/description, no heading, no first line")
            continue
        read_ok += 1
        name, desc = parsed
        skill = name or os.path.basename(os.path.dirname(path))
        name_hits = overlap(query, tokens(skill))
        desc_hits = overlap(query, tokens(desc))
        score = NAME_WEIGHT * len(name_hits) + DESC_WEIGHT * len(desc_hits)
        if not score:
            continue
        why = []
        if name_hits:
            why.append("name: " + ", ".join(sorted(set(name_hits))))
        if desc_hits:
            why.append("description: " + ", ".join(sorted(set(desc_hits))))
        matches.append((score, skill, {
            "skill": skill, "path": path, "scope": scope,
            "why_matched": "; ".join(why),
        }))
    matches.sort(key=lambda row: (-row[0], row[1], row[2]["path"]))
    return [row[2] for row in matches], read_ok


def keyword_list(raw):
    if raw is None:
        return []
    if isinstance(raw, (list, tuple)):
        items = raw
    else:
        items = re.split(r"[,\s]+", str(raw))
    return [str(item).strip() for item in items if str(item).strip()]


def match(root, config_dir, role, keywords):
    """The full envelope: query, sources, matches and every note."""
    notes = []
    query, seen = [], set()
    for token in tokens(str(role).replace("-", " ")) + tokens(" ".join(keywords)):
        if token not in seen:
            seen.add(token)
            query.append(token)
    found, scanned = collect(root, config_dir, notes)
    matches, read_ok = rank(found, query, notes)
    return {
        "role": role, "keywords": keywords, "query_tokens": query,
        "root": root, "config_dir": config_dir, "tier": "HEURISTIC",
        "sources": scanned, "read": read_ok,
        "quarantined": sum(1 for n in notes if n["kind"] == "quarantined"),
        "unresolved": sum(1 for n in notes if n["kind"] == "unresolved"),
        "matches": matches, "notes": notes,
    }


def run(argv):
    parser = argparse.ArgumentParser(prog="owf skill-match")
    parser.add_argument("--role")
    parser.add_argument("--keywords")
    parser.add_argument("--root", default=".")
    parser.add_argument("--config-dir", dest="config_dir")
    parser.add_argument("--json", dest="json_path")
    args = parser.parse_args(argv)

    if not (args.root or "").strip():
        print("owf skill-match: --root is empty; pass an explicit path.", file=sys.stderr)
        return 2

    role, keywords = args.role, keyword_list(args.keywords)
    if not role and sys.stdin is not None and not sys.stdin.isatty():
        raw = sys.stdin.read()
        if raw.strip():
            try:
                payload = json.loads(raw)
            except ValueError as exc:
                print("owf skill-match: stdin is not JSON (%s). Expected an object with "
                      "a `role` key." % exc, file=sys.stderr)
                return 2
            if not isinstance(payload, dict):
                print("owf skill-match: stdin JSON is not an object.", file=sys.stderr)
                return 2
            role = payload.get("role")
            if not keywords:
                keywords = keyword_list(payload.get("keywords"))
            if not args.config_dir and payload.get("config_dir"):
                args.config_dir = payload["config_dir"]
            if args.root == "." and payload.get("root"):
                args.root = payload["root"]

    if not str(role or "").strip():
        print("owf skill-match: no role. Pass --role SLUG, or a JSON object on stdin "
              "with a `role` key.", file=sys.stderr)
        return 2

    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        print("owf skill-match: not a directory: %s" % root, file=sys.stderr)
        return 2
    if args.config_dir is not None and not str(args.config_dir).strip():
        print("owf skill-match: --config-dir is empty.", file=sys.stderr)
        return 2
    if args.config_dir:
        config_dir = args.config_dir if os.path.isabs(args.config_dir) \
            else os.path.join(root, args.config_dir)
    else:
        config_dir = default_config()
    config_dir = os.path.abspath(config_dir)

    envelope = match(root, config_dir, role, keywords)
    print(json.dumps(envelope["matches"], indent=2))
    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as handle:
            json.dump(envelope, handle, indent=2)
    print("owf skill-match: tier HEURISTIC - overlap is look-here evidence; the caller "
          "decides.", file=sys.stderr)
    for item in envelope["notes"]:
        print("owf skill-match: %s: %s - %s"
              % (item["kind"], item["path"], item["why"]), file=sys.stderr)
    print("owf skill-match: role %s - %d skill(s) read, %d quarantined, %d unresolved "
          "source(s), %d matched"
          % (role, envelope["read"], envelope["quarantined"], envelope["unresolved"],
             len(envelope["matches"])), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
