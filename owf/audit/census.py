#!/usr/bin/env python3
"""census - the registry, marker, hook and chart census `audit` runs on a project.

Ported from `workforce/bin/wf-census` (1,275 lines, wave 4) function for function. The
source's defect and its rule are kept: this project's own CLAUDE.md recorded the ledger
count being wrong three times, and every time the hand count was the thing that was
wrong, not the target. A census that can be re-run is the only kind that can be compared,
and the rule it ships to users is "No count in this project is hand-derived."

READS AND REPORTS; NEVER REPAIRS. It writes exactly one artifact, the manifest it is
asked for, and only when `--execute` is passed. Without `--execute` the manifest is
printed instead of written, so a run cannot change a tree by accident. It never edits an
agent, a skill, a plugin file or a chart.

Exit codes
    0  census complete, no blocking condition
    2  a blocking condition: an unresolved name or slug collision, or a path it could
       not read. NEVER 0 on an unreadable tree. A validator exiting 0 on a directory it
       could not open reports health it did not measure.

LAYOUT, ADAPTED FROM THE SOURCE
    agents       `.opencode/agents` (project) and `<config-root>/agents` (personal),
                 plus `AGENT.md` under `.opencode/skills` (in-skill templates).
    skills       `.opencode/skills/<name>/SKILL.md`.
    markers      every `.md` under the root, START/END families and `origin:` spans.
    chart        `.opencode/workforce/org-chart.md`, its AUTO-GENERATED line and the
                 Generated/headcount comments `owf audit` writes.
    hooks        the plugin files under `owf/plugin`, `.opencode/plugins` and
                 `<config-root>/plugins/owf`. OpenCode registers hooks in code, not in a
                 settings JSON, so each file's `.hook("...")` literals are listed and a
                 file that registers none is named too.
    config root  `$XDG_CONFIG_HOME/opencode`, else `~/.config/opencode` (the install's
                 own destination; platform.md F1, F8).

GAPS (each needs a measured host fact or another wave-4 script before it can gate)
    1. `census_hooks` replaces the source's settings-JSON reader. A hook point named by
       a computed expression instead of a string literal is counted as `dynamic` and not
       guessed. A `.hook(` inside a JS comment is counted, the same limitation
       `owf/audit/hooks.py` has; masking JS comments is not done here.
    2. The source's `workforce_hook` resolved `${CLAUDE_CONFIG_DIR:-$HOME/.claude}`. This
       port resolves the XDG session root, and keeps the CLAUDE project forms only for a
       tree adopted from Claude. No project-scope workforce-bin row is produced by this
       install, so that branch is carried but unexercised.
    3. `sacred_scope` and `RECORD_DIRS` name `.opencode/workforce/{work,staging,retired}`
       and `.opencode/workforce/personnel`. Their consumers (`wf-stamp`, `wf-conform`,
       `wf-ledger`) are not ported yet, so nothing in this release calls them.
    4. `census_chart` is an addition, not a source function: the source's marker census
       only paired START/END families, and the chart's generated markers are comments of
       another shape. It reports presence and the parsed header; it never writes.
    5. The source took an agent's identity solely from `name:`. This port also reports a
       duplicate file SLUG as a collision, because `install` registers an agent as
       `<config-root>/agents/<slug>.md`, which makes the filename an address (F1, F12).
    6. The source wrote `--json` and `--manifest` unconditionally. Both writes here need
       `--execute`, and both are display-by-default.
    7. `.claude/skills` is still discovered by the host in an adopted project (F21). This
       census measures the `.opencode` tree this install owns and names the other in the
       report as outside its scope rather than silently merging the two.

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import argparse
import fnmatch
import hashlib
import json
import os
import re
import shlex
import sys


def config_root():
    """Personal config root: `$XDG_CONFIG_HOME/opencode`, else `~/.config/opencode`.

    The source read `$CLAUDE_CONFIG_DIR` because that relocates the whole `~/.claude`
    tree. OpenCode's equivalent is XDG's config home, which the installers and every
    probe on this host already use, so user-scope agents and plugins are read here.
    """
    home = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config")
    return os.path.join(home, "opencode")


# The ONE workforce-row resolver, carried from the source. "Is this row a workforce row,
# which script does it name, and where does that script resolve?" had three answers
# upstream and they disagreed. One function answers it, and every reader calls it.
PER_SESSION_ROOT = "${XDG_CONFIG_HOME:-$HOME/.config}/opencode"
WF_BIN_RX = re.compile(r"^(?P<prefix>.*?)/skills/workforce/bin/(?P<script>wf-[a-z0-9-]+)$")
_WF_PREFIXES = (("${OPENCODE_PROJECT_DIR}", "project"), ("$OPENCODE_PROJECT_DIR", "project"),
                ("${CLAUDE_PROJECT_DIR}", "project"), ("$CLAUDE_PROJECT_DIR", "project"),
                (PER_SESSION_ROOT, "session"), ("${HOME}", "home"), ("$HOME", "home"))
_WF_META = set("$`\"';&|<>(){}*?[]!#~\n\t")


# The one sacred-block scope, carried from the source. Which files `.directives.sha` must
# hold a row for: `wf-stamp` writes rows over this set and `wf-conform` demands rows over
# it, so it is answered here once. The run scratch holds COPIES whose originals are
# guarded at source, and `retired/` is an archive whose spans were lifted before it was
# moved, so stamping any of them guards nothing.
SACRED_SCRATCH = (os.path.join(".opencode", "workforce", "work"),
                  os.path.join(".opencode", "workforce", "staging"),
                  os.path.join(".opencode", "workforce", "retired"))

# A record is not a reader. A tool's own output quotes paths by the dozen and reads none
# of them, so a scan sidecar or a manifest is not evidence that something is still live.
# The basename answers that wherever the file sits; the personnel store answers it by
# path, and the directory (not the `AMD-` prefix) is named because record types are open.
RECORD_SUFFIXES = (".json", ".sha", ".lock")
RECORD_NAMES = ("deferred.md", "dispositions.md")
RECORD_DIRS = (os.path.join(".opencode", "workforce", "personnel"),)


def is_record_file(path):
    """True when `path` is a record of what happened rather than something a reader reads."""
    base = os.path.basename(path).lower()
    if (base in RECORD_NAMES or "manifest" in base or base.endswith(RECORD_SUFFIXES)):
        return True
    norm = path.replace(os.sep, "/")
    return any(("/" + d.replace(os.sep, "/") + "/") in ("/" + norm.lstrip("/"))
               for d in RECORD_DIRS)


def report_rows(rows, key=None):
    """Every row set the report prints, in a STABLE order. One helper, called by all rows.

    The order used to be the filesystem's: these maps and lists are filled in `os.walk`
    order, so a report followed the directory entries of whatever tree was read, and a
    fresh copy of one tree enumerates in a different order than the original. A census
    whose rows move on their own makes every comparison a diff of noise.
    """
    out = list(rows.items() if hasattr(rows, "items") else rows)
    out.sort(key=key)
    return out


def sacred_scope(root):
    """(files, scratch_skipped): every `.md` under `<root>/.opencode` whose sacred blocks
    the sidecar must stamp, sorted, plus the number of `.md` files in run scratch left out.

    Excluded, and nothing else: the run scratch (`SACRED_SCRATCH`), which holds copies
    whose originals are guarded at source, and whatever `.censusignore` declares. It is
    DECLARED, never inferred, and read through `Census.ignored`, the one matcher.
    """
    opencode = os.path.join(root, ".opencode")
    scratch = tuple(os.path.join(root, s) for s in SACRED_SCRATCH)
    census = Census(root)
    census.load_ignore()
    skipped = 0
    for s in scratch:
        for _dp, _dn, fns in census.walk(s):
            skipped += len([f for f in fns if f.endswith(".md")])
    files = []
    for dirpath, dirnames, filenames in census.walk(opencode):
        if any(dirpath == d or dirpath.startswith(d + os.sep) for d in scratch):
            dirnames[:] = []
            continue
        dirnames[:] = sorted(d for d in dirnames
                             if not census.ignored(os.path.join(dirpath, d)))
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            if fn.endswith(".md") and not census.ignored(p):
                files.append(p)
    return sorted(files), skipped


def workforce_hook(command, root):
    """A workforce hook row, resolved, or None. Never raises.

    Accepts exactly the forms the installers write, each optionally inside one pair of
    quotes: an absolute path, `${OPENCODE_PROJECT_DIR}/...` (resolved to `root`; the
    CLAUDE spelling is accepted for an adopted tree), the per-session XDG root
    (resolved to THIS process's config root), and `$HOME/...`. The rest of the path must
    end in `/skills/workforce/bin/wf-<name>` and carry no shell syntax, no other variable
    and no unquoted space. A `..` component is allowed and NEVER normalised: every
    decision downstream is a kernel stat or a realpath of the joined path.

    Returns {"script", "cfg", "bin", "path", "exists", "form"}; `form` is one of
    absolute, project, session, home.
    """
    if not isinstance(command, str):
        return None
    c = command.strip()
    quoted = len(c) >= 2 and c[0] == c[-1] and c[0] in "\"'"
    if quoted:
        c = c[1:-1]
    if os.sep == "\\":
        c = c.replace("\\", "/")
    m = WF_BIN_RX.match(c)
    if not m:
        return None
    prefix, form, base = m.group("prefix"), "absolute", ""
    for token, kind in _WF_PREFIXES:
        if prefix.startswith(token):
            prefix, form = prefix[len(token):], kind
            base = {"project": root or "", "session": config_root(),
                    "home": os.path.expanduser("~")}[kind]
            break
    if (any(ch in _WF_META for ch in prefix) or (" " in prefix and not quoted)
            or (form == "project" and not root)):
        return None
    cfg = base + prefix
    if not os.path.isabs(cfg):
        return None
    bin_dir = os.path.join(cfg, "skills", "workforce", "bin")
    path = os.path.join(bin_dir, m.group("script"))
    return {"script": m.group("script"), "cfg": cfg, "bin": bin_dir, "path": path,
            "exists": os.path.exists(path), "form": form}


# Anchored for the same reason MARKER_RX is: a file DOCUMENTING the marker convention
# mentions it in prose and inside backticks. Unanchored, this reported 10 of 21 immutable
# blocks "unpaired" on a real project, and an unpaired sacred block is the most alarming
# thing this census can say, because the extraction gate blocks every deletion on it.
# PAIRING IS OVER ALL ORIGIN BLOCKS; the user-immutable count is a SUBSET of them.
ORIGIN_OPEN = re.compile(r"^\s*<!--\s*origin:\s*[^>]*-->\s*$", re.M)
ORIGIN_CLOSE = re.compile(r"^\s*<!--\s*/origin\s*-->\s*$", re.M)
# LINE-ANCHORED AT COLUMN 0, and the indent is the discriminator. In markdown a line
# indented four spaces IS a code block, so an indented marker is documentation ABOUT the
# format, never a span opener. Measured upstream: 68 naive against 37 anchored.
IMMUTABLE_OPEN = re.compile(
    r"^<!--\s*origin:\s*user\b[^>]*immutable:\s*true[^>]*-->$", re.M)
# Reported, never silently dropped: a number that shrank without explanation is its own
# defect.
IMMUTABLE_MENTION = re.compile(
    r"^[ \t]+<!--\s*origin:\s*user\b[^>]*immutable:\s*true[^>]*-->[ \t]*$", re.M)
NAME_RX = re.compile(r"^name:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", re.M)
# `FOO=bar cmd`: a command prefixed by environment assignments. The VALUE very often
# contains a slash, which is exactly what makes an assignment mistakable for the path.
ENV_ASSIGN_RX = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")

# ONE LEADING INTERPRETER OPTION, per interpreter family. Each grammar returns
# (consumed, why): `why` set means the call runs no file; `consumed` 0 means `t` is the
# operand; _END means `t` ends the options and the next token is the operand; otherwise
# it is how many tokens the option takes, its argument included. Skipping the argument
# is what keeps `python3 -W ignore x.py` from naming `ignore`.
_END = -1
_SH_ARG_LONG = ("--rcfile", "--init-file")
_NODE_INLINE = ("-e", "--eval", "-p", "--print", "-pe", "-ep")
_NODE_ARG = ("-r", "--require", "--import", "--loader", "--experimental-loader",
             "-C", "--conditions")
_PWSH_INLINE = ("-c", "-command", "-e", "-ec", "-encodedcommand", "-cwa",
                "-commandwithargs")
_PWSH_FILE = ("-f", "-file")
_PWSH_ARG = ("-ex", "-ep", "-executionpolicy", "-wd", "-workingdirectory", "-config",
             "-configurationname", "-o", "-of", "-outputformat", "-if", "-inputformat",
             "-w", "-windowstyle", "-settingsfile", "-custompipename")


def _sh_option(interp, t):
    """sh/bash/zsh: a short cluster holding `c` is inline (`-ec`, `-xc`)."""
    if t == "-":  # a lone `-` ends the options, as `--` does
        return _END, None
    if t.startswith("--"):
        return (2 if t in _SH_ARG_LONG else 1), None
    if len(t) < 2 or t[0] not in "-+":
        return 0, None
    flags = t[1:]
    if t[0] == "-" and "c" in flags:
        return 0, "inline script (`%s %s`)" % (interp, t)
    if t[0] == "-" and "s" in flags:
        return 0, "script read from stdin (`%s %s`)" % (interp, t)
    return 1 + flags.count("o") + flags.count("O"), None  # each takes the next token


def _python_option(interp, t):
    """python: `c` in a cluster is inline (`-c`, `-Bc`); `-W`/`-X` take an argument."""
    if t == "-":
        return 0, "script read from stdin (`%s -`)" % interp
    if t.startswith("--"):
        return (2 if t == "--check-hash-based-pycs" else 1), None
    if not t.startswith("-"):
        return 0, None
    for j, ch in enumerate(t[1:], 1):
        if ch == "c":
            return 0, "inline script (`%s %s`)" % (interp, t[:j + 1])
        if ch == "m":
            return 0, "module run (`%s %s`), not a file" % (interp, t[:j + 1])
        if ch in "WX":
            # The rest of the cluster is the argument, or else the next token is.
            return (2 if j == len(t) - 1 else 1), None
    return 1, None


def _node_option(interp, t):
    """node: `-e`, `--eval`, `-p`, `--print` are inline."""
    if t == "-":
        return 0, "script read from stdin (`%s -`)" % interp
    if t in _NODE_INLINE or t.startswith(("--eval=", "--print=")):
        return 0, "inline script (`%s %s`)" % (interp, t.split("=", 1)[0])
    if not t.startswith("-"):
        return 0, None
    return (2 if t in _NODE_ARG else 1), None


def _pwsh_option(interp, t):
    """pwsh: `-Command`/`-c` are inline; `-File` names the script. Case-insensitive."""
    low = t.lower()
    if low in _PWSH_INLINE:
        return 0, "inline script (`%s %s`)" % (interp, t)
    if low in _PWSH_FILE:
        return _END, None
    if not t.startswith("-"):
        return 0, None
    return (2 if low in _PWSH_ARG else 1), None


# Interpreters whose script operand is the file a command runs. perl and ruby are
# deliberately absent: their `-e` and option grammar are not modelled, so they stay bare
# names resolved on PATH, which is undecidable and never dead.
_OPTION_GRAMMAR = {"sh": _sh_option, "bash": _sh_option, "zsh": _sh_option,
                   "python": _python_option, "python3": _python_option,
                   "node": _node_option, "pwsh": _pwsh_option}

# Marker families are open-ended by design: a foreign generator invents its own, so an
# unknown family is reported rather than dropped. A REAL marker is a standalone HTML
# comment on its own line; a marker NAMED inside prose or backticks is documentation
# about markers. Measured upstream: the unanchored form reported 11 unpaired "sweep
# hazards" against a real project, ALL FALSE.
MARKER_RX = re.compile(
    r"^\s*<!--\s*/?([A-Za-z][\w-]*(?:-[A-Za-z][\w-]*)*)\s+(START|END)\b[^>]*-->\s*$",
    re.I | re.M,
)

# The chart `owf audit` writes, as ported from `owf/audit/chart.py`. These are comments
# of a different shape from a START/END family, so the marker census would not see them.
CHART = os.path.join(".opencode", "workforce", "org-chart.md")
AUTO_LINE = "<!-- AUTO-GENERATED by owf audit. Do not hand-edit. -->"
CHART_HEAD_RX = re.compile(
    r"^<!--\s*Generated:\s*(\S+)\s*\|\s*harness:\s*([A-Za-z0-9_.-]+)"
    r"\s*\|\s*owf-version:\s*([^\s>-]+)\s*-->$", re.M)
HEADCOUNT_RX = re.compile(
    r"^<!--\s*headcount:\s*(\d+)\s*\|\s*departments:\s*(\d+)\s*-->$", re.M)

# A hook point registered from a plugin file. Literal names only; a computed one is
# counted as `dynamic` and never guessed (GAP 1).
HOOK_RX = re.compile(r"\.hook\(\s*[\"']([A-Za-z0-9_.-]+)[\"']")
AREA_RX = re.compile(r"ctx\.([A-Za-z0-9_]+)\.hook\(")
CALL_RX = re.compile(r"\.hook\(")


class Census:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.unreadable = []
        self.agents = []
        self.skill_agents = []
        self.markers = {}
        self.unpaired = []
        self.hooks = []
        self.plugin_dirs = []
        self.chart = {"path": os.path.join(self.root, CHART), "exists": False,
                      "marker": False, "date": None, "version": None,
                      "headcount": None, "departments": None}
        self.immutable_blocks = []
        self.skills = []
        self.ignore_patterns = []
        self.ignore_hits = {}
        self.ignored_files = 0

    # -- reading -------------------------------------------------------------
    def walk(self, top):
        """`os.walk`, except a directory it could not open is RECORDED.

        The source inherited `os.walk`'s silent skip, which is the one direction this
        script is written against: an unreadable tree that exits 0 reports health it
        never measured. Every walk in this class goes through here.
        """
        if not os.path.isdir(top):
            return
        recorded = set()

        def onerror(exc):
            path = getattr(exc, "filename", None) or top
            row = (path, type(exc).__name__)
            if row not in recorded:
                recorded.add(row)
                self.unreadable.append(row)

        for item in os.walk(top, onerror=onerror):
            yield item

    def read(self, path):
        try:
            with open(path, encoding="utf-8", errors="strict") as fh:
                return fh.read()
        except (OSError, UnicodeDecodeError) as exc:
            # Absent, empty, unreadable and malformed are four distinct states and each
            # is answered. "Nothing to check" is not one of them.
            self.unreadable.append((path, type(exc).__name__))
            return None

    # -- agents --------------------------------------------------------------
    def census_agents(self):
        """Both resolving locations, plus AGENT.md under skills.

        Identity comes solely from `name:`; subfolders do NOT namespace, so a name
        occupied ANYWHERE in the union is occupied. The install also registers an agent
        as `<config-root>/agents/<slug>.md`, which makes the filename an address too, so
        a duplicate slug is split out separately (see `_by_slug`).
        """
        locations = [
            (os.path.join(self.root, ".opencode", "agents"), "project"),
            (os.path.join(config_root(), "agents"), "personal"),
        ]
        for base, scope in locations:
            if not os.path.isdir(base):
                continue
            for dirpath, dirnames, filenames in self.walk(base):
                dirnames[:] = sorted(dirnames)
                for fn in sorted(filenames):
                    if not fn.endswith(".md"):
                        continue
                    p = os.path.join(dirpath, fn)
                    self.agents.append(self._agent_row(p, scope))

        skills = os.path.join(self.root, ".opencode", "skills")
        if os.path.isdir(skills):
            for dirpath, dirnames, filenames in self.walk(skills):
                dirnames[:] = sorted(dirnames)
                for fn in sorted(filenames):
                    if fn == "AGENT.md":
                        p = os.path.join(dirpath, fn)
                        self.skill_agents.append(self._agent_row(p, "in-skill"))

    def _agent_row(self, path, scope):
        slug = os.path.splitext(os.path.basename(path))[0]
        row = {
            "path": path,
            "scope": scope,
            "slug": slug,
            "is_symlink": os.path.islink(path),
            "link_target": None,
            "resolved": None,
            "dangling": False,
            "name": None,
        }
        if row["is_symlink"]:
            row["link_target"] = os.readlink(path)
            resolved = os.path.realpath(path)
            row["resolved"] = resolved
            row["dangling"] = not os.path.exists(resolved)
        body = self.read(path)
        if body is not None:
            m = NAME_RX.search(body)
            row["name"] = m.group(1).strip() if m else None
        return row

    def collisions(self):
        """A name occupied anywhere in the union is occupied, plus a duplicate slug.

        DEDUPE BY REAL PATH FIRST. A symlink in `agents/` pointing at an in-skill
        `AGENT.md` is the SAME FILE reached two ways, the standard install pattern for
        skills that ship agents, not a name conflict. Counting both ends produced three
        false collisions on the first real target upstream, and a collision is BLOCKING.

        THE REMAINING SPLIT IS BY CONTENT. Two byte-identical copies resolve to the same
        behaviour whichever wins, so nothing can be wrong: that is a DUPLICATE, advisory
        with the remedy named. Different bytes under one name in resolving locations is a
        COLLISION, blocking, because one shadows the other and nobody can see which.

        AND ONE COPY PER SCOPE IS `shadowed`, advisory. `install` registers a shipped
        evaluator's agent into the agents directory of the scope it installed into, so a
        project keeping its own copy of that evaluator registers the same name at project
        scope. The pair is produced by the install and neither the install nor an audit
        may edit the other scope away. SAME SCOPE IS STILL BLOCKING.
        """
        col = self._by_name(self.agents)[0]
        for slug, paths in self._by_slug()[0].items():
            if any(sorted(paths) == sorted(other) for other in col.values()):
                continue
            col["slug:" + slug] = paths
        return col

    def duplicates(self):
        """Same name, resolving locations, BYTE-IDENTICAL. Advisory, see collisions()."""
        dup = self._by_name(self.agents)[1]
        for slug, paths in self._by_slug()[1].items():
            if any(sorted(paths) == sorted(other) for other in dup.values()):
                continue
            dup["slug:" + slug] = paths
        return dup

    def shadowed(self):
        """One copy per SCOPE, differing bytes. Advisory, see collisions()."""
        sha = self._by_name(self.agents)[2]
        for slug, paths in self._by_slug()[2].items():
            if any(sorted(paths) == sorted(other) for other in sha.values()):
                continue
            sha["slug:" + slug] = paths
        return sha

    def _by_name(self, rows):
        """(collisions, duplicates, shadowed) for one key, split by content then scope."""
        return self._by_key(rows, "name")

    def _by_slug(self):
        """The same split by FILE SLUG. The filename is the registration (F12)."""
        return self._by_key(self.agents, "slug")

    def _by_key(self, rows, attr):
        """(collisions, duplicates, shadowed) keyed on one attribute of a row.

        Split first by whether the copies differ, then by whether a differing pair is one
        per scope. Unreadable is NOT identical: a copy nobody can read is a copy nobody
        can prove harmless, so it lands on the blocking side.
        """
        scope_of = {}
        for row in rows:
            scope_of.setdefault(row["path"], row["scope"])
        seen = {}
        for row in rows:
            if not row.get(attr):
                continue
            try:
                key = os.path.realpath(row["path"])
            except OSError:
                key = row["path"]
            seen.setdefault(row[attr], {})[key] = row["path"]

        collisions, duplicates = {}, {}
        for name, paths in seen.items():
            if len(paths) < 2:
                continue
            found = sorted(paths.values())
            digests = set()
            for p in found:
                try:
                    with open(p, "rb") as fh:
                        digests.add(hashlib.sha256(fh.read()).hexdigest())
                except OSError:
                    digests.add("unreadable:" + p)
            (duplicates if len(digests) == 1 else collisions)[name] = found

        # THE CROSS-SCOPE SPLIT RUNS AFTER THE CONTENT SPLIT, never instead of it: a
        # differing pair is still a disagreement and is still reported by key. What moves
        # is the VERDICT, and only for exactly one project copy and one personal copy.
        shadowed = {}
        for name in sorted(collisions):
            found = collisions[name]
            scopes = [scope_of.get(p) for p in found]
            if len(found) == 2 and sorted(s or "" for s in scopes) == ["personal",
                                                                      "project"]:
                shadowed[name] = collisions.pop(name)
        return collisions, duplicates, shadowed

    def namespace(self):
        """Same-named in-skill templates. ADVISORY, reported, never blocking.

        These constrain what workforce may name a new employee. They do not mean anything
        is wrong with the tree.
        """
        live = set(self.collisions()) | set(self.shadowed())
        return {
            n: paths
            for n, paths in self._dedupe_all().items()
            if n not in live
        }

    def _dedupe_all(self):
        seen = {}
        for row in self.agents + self.skill_agents:
            if not row["name"]:
                continue
            try:
                key = os.path.realpath(row["path"])
            except OSError:
                key = row["path"]
            seen.setdefault(row["name"], {})[key] = row["path"]
        return {n: sorted(p.values()) for n, p in seen.items() if len(p) > 1}

    def aliases(self):
        """Distinct paths resolving to one file. Reported, never a collision."""
        by_real = {}
        for row in self.agents + self.skill_agents:
            try:
                by_real.setdefault(os.path.realpath(row["path"]), []).append(row["path"])
            except OSError:
                pass
        return {r: p for r, p in by_real.items() if len(p) > 1}

    # -- skills --------------------------------------------------------------
    def census_skills(self):
        """Every installed skill, by directory holding a SKILL.md.

        The first real audit's opening banner said "46 skills present" against an actual
        45, hand-counted five minutes before the census that exists so counts are not
        hand-derived. The count was never wrong because anyone was careless; it was wrong
        because nothing produced it.
        """
        base = os.path.join(self.root, ".opencode", "skills")
        if not os.path.isdir(base):
            return
        try:
            entries = sorted(os.listdir(base))
        except OSError as exc:
            self.unreadable.append((base, type(exc).__name__))
            return
        for entry in entries:
            d = os.path.join(base, entry)
            if os.path.isdir(d) and os.path.exists(os.path.join(d, "SKILL.md")):
                self.skills.append(entry)

    # -- markers -------------------------------------------------------------
    def load_ignore(self):
        """Declared corpus exclusions from `.censusignore`. Absent is the normal case.

        DECLARED, NEVER INFERRED: there is no heuristic here, no `fixtures/` default. A
        project says what its corpus is, or says nothing and everything is surveyed, which
        stays the normal case. Every exclusion is COUNTED and every pattern that matched
        nothing is NAMED, because a silent exclusion is how a census reports health it
        did not measure, and a dead pattern looks like coverage and is not.
        """
        path = os.path.join(self.root, ".censusignore")
        body = None
        if os.path.isfile(path):
            body = self.read(path)
        if not body:
            return
        for raw in body.splitlines():
            s = raw.split("#", 1)[0].strip()
            if s:
                self.ignore_patterns.append(s)

    def ignored(self, path):
        """True if `path` matches a declared pattern. Records which pattern hit.

        PUBLIC, because it has consumers outside this file: `wf-conform` reads the same
        declaration through it so that "what counts as project content" is answered once.
        """
        if not self.ignore_patterns:
            return False
        rel = os.path.relpath(path, self.root).replace(os.sep, "/")
        for pat in self.ignore_patterns:
            p = pat.rstrip("/")
            if (fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(rel, p + "/*")
                    or rel == p or rel.startswith(p + "/")):
                self.ignore_hits[pat] = self.ignore_hits.get(pat, 0) + 1
                return True
        return False

    def census_markers(self):
        """Every marker family, and pairing.

        An unpaired marker is a sweep hazard: a lone START means a removal pass has no end
        boundary and takes the rest of the file with it. Report, never repair.
        """
        for dirpath, dirnames, filenames in self.walk(self.root):
            dirnames[:] = sorted(d for d in dirnames
                                 if d not in (".git", "node_modules", ".venv"))
            for fn in sorted(filenames):
                if not fn.endswith(".md"):
                    continue
                p = os.path.join(dirpath, fn)
                if self.ignored(p):
                    self.ignored_files += 1
                    continue
                body = self.read(p)
                if body is None:
                    continue
                # ORDER MATTERS, so this walks rather than sums. `END ... START`
                # balances to 0 under +1/-1 arithmetic and is a REAL hazard: a sweep
                # keyed on the opener finds no boundary and takes the rest of the file.
                depth, opened = {}, {}
                for m in MARKER_RX.finditer(body):
                    fam, side = m.group(1).upper(), m.group(2).upper()
                    self.markers[fam] = self.markers.get(fam, 0) + 1
                    if side == "START":
                        opened[fam] = opened.get(fam, 0) + 1
                        depth[fam] = depth.get(fam, 0) + 1
                    else:
                        if opened.get(fam, 0) == 0:
                            self.unpaired.append(
                                {"file": p, "family": fam,
                                 "imbalance": "END before START"})
                        else:
                            opened[fam] -= 1
                        depth[fam] = depth.get(fam, 0) - 1
                for fam, d in depth.items():
                    if d > 0:
                        self.unpaired.append(
                            {"file": p, "family": fam,
                             "imbalance": "%d unclosed" % d})
                # WALK, do not count. Two constructs share the `origin:` prefix: a PAIRED
                # block closed by `<!-- /origin -->`, and a SINGLE-LINE annotation with no
                # close. Counting opens against closes cannot tell them apart.
                sacred = unterminated = mentions = 0
                sacred_lines = []
                pending = False
                for lineno, line in enumerate(body.splitlines(), 1):
                    if ORIGIN_CLOSE.match(line):
                        pending = False
                    # BEFORE ORIGIN_OPEN, which is whitespace-tolerant and would
                    # otherwise claim the line and report 0 mentions forever.
                    elif IMMUTABLE_MENTION.match(line):
                        mentions += 1          # indented: an example, not an opener
                    elif ORIGIN_OPEN.match(line):
                        if pending:
                            unterminated += 1      # a sacred open, then another open
                        is_sacred = bool(IMMUTABLE_OPEN.match(line))
                        sacred += is_sacred
                        # The LINE, not just the count: an extraction record cites
                        # `file:line`, so a coverage check with only a total can compare
                        # two numbers and never tell WHICH span is missing.
                        if is_sacred:
                            sacred_lines.append(lineno)
                        pending = is_sacred
                if pending:
                    unterminated += 1              # sacred open, EOF, no close
                if sacred or unterminated or mentions:
                    self.immutable_blocks.append(
                        {"file": p, "sacred": sacred, "lines": sacred_lines,
                         "mentions": mentions,
                         "unterminated": unterminated, "paired": unterminated == 0}
                    )

    # -- chart ---------------------------------------------------------------
    def census_chart(self):
        """The org chart's generated marker and header, or its absence.

        Reported, never rewritten: `owf audit --execute` owns that file, and a census that
        edits what it measures can no longer be compared against a second run.
        """
        path = os.path.join(self.root, CHART)
        row = self.chart
        row["exists"] = os.path.isfile(path)
        if not row["exists"]:
            return
        body = self.read(path)
        if body is None:
            return
        row["marker"] = AUTO_LINE in body
        m = CHART_HEAD_RX.search(body)
        if m:
            row["date"], row["version"] = m.group(1), m.group(3)
        h = HEADCOUNT_RX.search(body)
        if h:
            row["headcount"], row["departments"] = int(h.group(1)), int(h.group(2))

    # -- hooks ---------------------------------------------------------------
    @staticmethod
    def shell_segments(raw):
        """The commands in a shell line, in execution order, unwrapped.

        ONE PRODUCER FOR THE OPERATOR GRAMMAR. `shlex.split` is a WORD splitter, not a
        shell parser: it knows nothing about `;`, `&&`, `||`, `|` or `&`, so it fuses a
        trailing separator onto the preceding word. Measured upstream, both directions:
        `bash bin/real.sh; echo done` tokenized to `bin/real.sh;`, a live script reported
        dead; and `cd "$X" && bash bin/real.sh` never examined the real script at all.

        `shlex.shlex(punctuation_chars=True)` is used rather than a regex split because
        the separator must be recognised OUTSIDE quotes only: a regex over the raw text
        severs `bash -c "a; b"` mid-string. Returns [] when the line does not lex, since
        an unbalanced quote is undecidable, never a guess.
        """
        try:
            lex = shlex.shlex(raw, posix=True, punctuation_chars=True)
        except TypeError:                  # Python without punctuation_chars support
            return []
        lex.whitespace_split = True
        try:
            tokens = list(lex)
        except ValueError:
            return []
        segments, current = [], []
        for t in tokens:
            if t in (";", "&", "&&", "|", "||", "\n"):
                if current:
                    segments.append(current)
                current = []
                continue
            # Grouping and redirection are not commands.
            if t in ("(", ")", "{", "}", ">", ">>", "<", ">&", "<&"):
                continue
            current.append(t)
        if current:
            segments.append(current)
        return segments

    def resolve_hook_command(self, cmd):
        """The script a hook command would run, and whether it is on disk.

        Returns (resolved_path, exists). BOTH ARE None WHEN THE COMMAND CANNOT BE
        DECIDED: an inline shell pipeline, a bare name found on PATH, anything this
        cannot reduce to one file. An undecidable command is never reported as dead: a
        false "dead wiring" row invites someone to delete a working registration.

        THE FIRST DECIDABLE SEGMENT WINS, and the loop is the point. A line's leading
        segment is very often a `cd`, a `test -f` or a `mkdir -p`, bare names on PATH and
        undecidable by design, and stopping there is what made the real script behind
        `&&` invisible.
        """
        raw = (cmd or "").strip()
        if not raw:
            return None, None
        wh = workforce_hook(raw, self.root)
        if wh is not None:
            return wh["path"], wh["exists"]

        for tokens in self.shell_segments(raw):
            resolved = self._resolve_segment(tokens)
            if resolved is not None:
                return resolved, os.path.exists(resolved)
        return None, None

    def undecidable_why(self, hook, cmd):
        """Why a registration resolved to no file, in words a reader can act on.

        A COUNT NAMES NOTHING. The census printed `1 undecidable` and stopped, so a
        reader could neither find the registration nor tell a `type: agent` hook (no
        command at all, correct) from a script path hidden behind a variable this
        process cannot expand (possibly dead). The reason comes from the SAME segment
        grammar `resolve_hook_command` walks, so the explanation and the verdict cannot
        disagree.
        """
        htype = (hook or {}).get("type") or "command"
        if htype != "command":
            return "`type: %s` hook: it runs no command, so there is no script to find" % htype
        raw = (cmd or "").strip()
        if not raw:
            return "empty `command`"
        segments = self.shell_segments(raw)
        if not segments:
            return "the command does not lex (unbalanced quote)"
        whys = []
        for tokens in segments:
            why = self._segment_verdict(tokens)[1]
            if why and why not in whys:
                whys.append(why)
        return "; ".join(whys) or "no segment names a script"

    def _resolve_segment(self, tokens):
        """The one file a single command runs, or None when it cannot be decided."""
        return self._segment_verdict(tokens)[0]

    def _segment_verdict(self, tokens):
        """(path, None) for the one file a single command runs, or (None, why).

        AN ENVIRONMENT PREFIX IS NOT THE COMMAND. `FOO=bar cmd` and `env FOO=bar cmd`
        both run `cmd`; the assignments are shell grammar sitting in front of it. Measured
        upstream the moment segment-walking landed: `... | CLAUDE_PROJECT_DIR=/home/...
        bash .claude/.../hook.sh` reached segment two, whose first token was the
        ASSIGNMENT, which carries a slash and read as a path, so a live hook looked dead.
        """
        while tokens and (ENV_ASSIGN_RX.match(tokens[0])
                          or (tokens[0] == "env" and len(tokens) > 1)):
            tokens = tokens[1:]
        if not tokens:
            return None, "only environment assignments, no command"
        first = tokens[0]
        # An interpreter invocation runs its script argument, not itself.
        if os.path.basename(first) in _OPTION_GRAMMAR:
            first, why = self._interpreter_operand(os.path.basename(first), tokens[1:])
            if first is None:
                return None, why

        if "/" not in first:
            # resolved via PATH; not ours to judge
            return None, "`%s` is a bare name resolved on PATH" % first

        path = first
        for var in ("${OPENCODE_PROJECT_DIR}", "$OPENCODE_PROJECT_DIR",
                    "${CLAUDE_PROJECT_DIR}", "$CLAUDE_PROJECT_DIR"):
            path = path.replace(var, self.root)
        path = os.path.expandvars(os.path.expanduser(path))
        if "$" in path:
            # an env var this process cannot know
            return None, "`%s` carries a variable this process cannot expand" % first
        if not os.path.isabs(path):
            path = os.path.join(self.root, path)
        # NEVER NORMALISED LEXICALLY. `os.path.normpath` resolves `..` against the TEXT,
        # so across a symlinked directory it names a different file than the shell runs
        # and called a live row dead. The kernel's resolution, which `os.path.exists` uses
        # on the joined path, is physically correct across links.
        return path, None

    @staticmethod
    def _interpreter_operand(interp, args):
        """(script_token, None) for the file an interpreter runs, or (None, why).

        THE OPTIONS BEFORE THE FIRST OPERAND DECIDE IT, not `args[0]` alone. Only an
        exact `-c` in first position used to count as inline, so a handbook check
        `node -e ...` or `bash -ec '...'` named its CODE as the script and reported a
        dead check that blocked. Walking the leading options also skips their arguments,
        so `python3 -W ignore x.py` names `x.py` and not `ignore`.
        """
        grammar = _OPTION_GRAMMAR[interp]
        i, n = 0, len(args)
        while i < n:
            if args[i] == "--":
                i += 1
                break
            consumed, why = grammar(interp, args[i])
            if why:
                return None, why
            if consumed == 0:
                break
            if consumed == _END:
                i += 1
                break
            i += consumed
        if i >= n:
            return None, "`%s` with no script argument" % interp
        return args[i], None

    def owning_skill(self, resolved):
        """Which skill directory this hook's script lives in, exactly.

        `sweep` must relocate the hooks belonging to THE TARGET it is about to unlink,
        and that is a per-skill question. The old `in_skill_dir` boolean answered "some
        skill, probably" and cannot answer "this one." Returns the skill NAME, or None
        when the path is outside `.opencode/skills/` or the command was undecidable.
        Compares real paths, so a symlinked skill directory still reports its true owner.
        """
        if not resolved:
            return None
        base = os.path.realpath(os.path.join(self.root, ".opencode", "skills"))
        target = os.path.realpath(resolved)
        if not target.startswith(base + os.sep):
            return None
        rest = target[len(base) + 1:].split(os.sep)
        return rest[0] if rest and rest[0] else None

    def find_plugin_dirs(self):
        """Every plugin directory this host loads from, nearest first, that exists.

        A checkout keeps them under `owf/plugin`; a project may keep its own under
        `.opencode/plugins`; an install puts them under `<config-root>/plugins/owf`. All
        existing ones are read, because a file loaded from any of them is live.
        """
        candidates = [
            os.path.join(self.root, "owf", "plugin"),
            os.path.join(self.root, ".opencode", "plugins"),
            os.path.join(config_root(), "plugins", "owf"),
        ]
        found = []
        for path in candidates:
            if os.path.isdir(path) and path not in found:
                found.append(path)
        return found

    def census_hooks(self):
        """Every plugin file, and the hook points it registers.

        A plugin file that registers none is named too: it is loaded and does nothing,
        which is a finding worth seeing rather than a silence. A hook point named by a
        computed expression is counted as `dynamic` rather than guessed, because an event
        name this cannot read is undecidable, not absent.
        """
        self.plugin_dirs = self.find_plugin_dirs()
        for directory in self.plugin_dirs:
            try:
                names = sorted(name for name in os.listdir(directory)
                               if name.endswith(".js")
                               and os.path.isfile(os.path.join(directory, name)))
            except OSError as exc:
                self.unreadable.append((directory, type(exc).__name__))
                continue
            entry = "index.js" if "index.js" in names else None
            for name in names:
                p = os.path.join(directory, name)
                body = self.read(p)
                if body is None:
                    continue
                events = sorted(set(HOOK_RX.findall(body)))
                areas = []
                for area in AREA_RX.findall(body):
                    if area not in areas:
                        areas.append(area)
                calls = len(CALL_RX.findall(body))
                is_plugin = entry is None or name == entry
                self.hooks.append({
                    "file": p,
                    "dir": directory,
                    "role": "plugin" if is_plugin else "module",
                    "events": events,
                    "areas": sorted(areas),
                    "registered": bool(events),
                    "dynamic": max(0, calls - len(HOOK_RX.findall(body))),
                    "modules": [n for n in names if n != entry] if is_plugin else [],
                })

    # -- report --------------------------------------------------------------
    def summary(self):
        col = self.collisions()
        unreadable = sorted(set(self.unreadable))
        return {
            "root": self.root,
            "skills": {"count": len(self.skills), "names": self.skills},
            "agents": {
                "project": sum(1 for a in self.agents if a["scope"] == "project"),
                "personal": sum(1 for a in self.agents if a["scope"] == "personal"),
                "in_skill": len(self.skill_agents),
                "symlinks": sum(1 for a in self.agents if a["is_symlink"]),
                "dangling": sum(1 for a in self.agents if a["dangling"]),
            },
            "collisions": col,
            "duplicates": self.duplicates(),
            "shadowed": self.shadowed(),
            "ignored": {
                "patterns": list(self.ignore_patterns),
                "files": self.ignored_files,
                "dead": [p for p in self.ignore_patterns if p not in self.ignore_hits],
            },
            "aliases": self.aliases(),
            "namespace": self.namespace(),
            "marker_families": dict(sorted(self.markers.items())),
            "unpaired_markers": self.unpaired,
            "immutable_blocks": {
                "files": len([b for b in self.immutable_blocks if b["sacred"]]),
                "blocks": sum(b["sacred"] for b in self.immutable_blocks),
                "mentions": sum(b.get("mentions", 0) for b in self.immutable_blocks),
                "unterminated": sum(b["unterminated"] for b in self.immutable_blocks),
                "unpaired": [b for b in self.immutable_blocks if not b["paired"]],
                # PER-FILE, WITH LINE NUMBERS, because the aggregate answers the wrong
                # question: the extraction gate for one directory asks whether every
                # sacred span INSIDE that directory was extracted before it is unlinked.
                "by_file": sorted(
                    ({"file": b["file"], "sacred": b["sacred"],
                      "lines": b.get("lines", []), "mentions": b["mentions"],
                      "unterminated": b["unterminated"]}
                     for b in self.immutable_blocks if b["sacred"]),
                    key=lambda b: b["file"]),
            },
            "chart": self.chart,
            "hooks": self.hooks,
            "plugin_dirs": self.plugin_dirs,
            "unreadable": unreadable,
        }


def manifest_text(census):
    """The registry census as TSV: kind, link, resolved, scope, name, state.

    SORTED BY SCOPE THEN PATH. The source wrote the rows in `os.walk` order, so a second
    run over an unchanged tree could emit a different file. A manifest is compared
    against the previous one, and rows that move on their own make that comparison noise.
    """
    lines = ["# agent registry census: kind, link, resolved, scope, name, state"]
    rows = sorted(census.agents + census.skill_agents,
                  key=lambda a: (a["scope"], a["path"]))
    for a in rows:
        lines.append("\t".join([
            "symlink" if a["is_symlink"] else "file",
            a["path"],
            a["link_target"] or "-",
            a["resolved"] or "-",
            a["scope"],
            a["name"] or "(no name:)",
            "DANGLING" if a["dangling"] else "ok",
        ]))
    return "\n".join(lines) + "\n"


def write_text(path, text, execute):
    """Write `text` to `path` only with `execute`; otherwise print it. True when written.

    Display by default is the whole contract: a census run without `--execute` reports
    what it would write and leaves the tree alone.
    """
    if not execute:
        sys.stdout.write(text)
        return False
    directory = os.path.dirname(os.path.abspath(path))
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(prog="owf census")
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", dest="json_path")
    ap.add_argument("--manifest", dest="manifest_path")
    ap.add_argument("--execute", action="store_true",
                    help="write --json/--manifest; without it they are printed")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    # AN EMPTY --root IS A CALLER ERROR, NEVER A SILENT RETARGET TO CWD. A project-dir
    # variable is unset outside a hook, so a shipped `--root "$VAR"` block expands to
    # `--root ""`; `os.path.abspath("")` is the CWD, which is a real directory, so an
    # is-it-a-directory guard passes and the tool examines a tree nobody named.
    if not (args.root or "").strip():
        print("owf census: --root is empty. Pass an explicit path.", file=sys.stderr)
        return 2

    if not os.path.isdir(args.root):
        print("owf census: not a directory: %s" % args.root, file=sys.stderr)
        return 2

    c = Census(args.root)
    c.load_ignore()
    c.census_agents()
    c.census_skills()
    c.census_markers()
    c.census_chart()
    c.census_hooks()
    s = c.summary()

    if args.json_path:
        text = json.dumps(s, indent=2, sort_keys=True) + "\n"
        write_text(args.json_path, text, args.execute)

    if args.manifest_path:
        write_text(args.manifest_path, manifest_text(c), args.execute)

    if not args.quiet:
        ag = s["agents"]
        # THE TITLE LINE FIRST, and every body row under it. A row printed above the
        # header names no tree, and a count whose scope the reader has not been told is
        # exactly the hand-count defect this script exists to end.
        print("owf census - %s" % s["root"])
        # Always all counts, including the zeroes. A zero is a measurement; silence is
        # not.
        print("  skills      %d installed" % s["skills"]["count"])
        print(
            "  agents      %d project | %d personal | %d in-skill | %d symlinks | "
            "%d dangling" % (ag["project"], ag["personal"], ag["in_skill"],
                             ag["symlinks"], ag["dangling"]))
        print(
            "  markers     %d families | %d markers | %d unpaired (sweep hazards)"
            % (len(s["marker_families"]), sum(s["marker_families"].values()),
               len(s["unpaired_markers"])))
        ib = s["immutable_blocks"]
        print(
            "  immutable   %d sacred blocks in %d files | %d unterminated "
            "(extraction hazards) | %d indented mention(s) not counted"
            % (ib["blocks"], ib["files"], ib["unterminated"], ib["mentions"]))
        ch = s["chart"]
        print(
            "  chart       %s | generated marker %s | version %s | %s role(s)"
            % ("present" if ch["exists"] else "absent",
               "present" if ch["marker"] else ("missing" if ch["exists"] else "-"),
               ch["version"] or "-",
               ch["headcount"] if ch["headcount"] is not None else "-"))
        live_hooks = sum(len(h["events"]) for h in s["hooks"])
        print(
            "  hooks       %d plugin file(s) | %d hook point(s) | %d file(s) "
            "registering none | %d dynamic"
            % (len(s["hooks"]), live_hooks,
               sum(1 for h in s["hooks"] if not h["registered"]),
               sum(h["dynamic"] for h in s["hooks"])))
        # A plugin that registers nothing is NAMED, never just counted: "1 silent" is not
        # actionable.
        for h in s["hooks"]:
            if not h["registered"]:
                print("                NONE  %s" % h["file"])
            else:
                print("                %-24s %s"
                      % (",".join(h["events"]), h["file"]))
        for h in s["hooks"]:
            if h["dynamic"]:
                print("                DYNAMIC (%d)  %s: event name is computed, "
                      "not read" % (h["dynamic"], h["file"]))
        print("  aliases     %d file(s) reachable by >1 path (symlinks, not collisions)"
              % len(s["aliases"]))
        print("  namespace   %d in-skill template name(s) shared "
              "(advisory, loaded by path, not resolved by name)" % len(s["namespace"]))
        ig = s["ignored"]
        if ig["patterns"]:
            print("  excluded    %d file(s) by %d declared pattern(s) in .censusignore"
                  % (ig["files"], len(ig["patterns"])))
            for p in ig["patterns"]:
                print("    - %s" % p)
            for p in ig["dead"]:
                print("    ! DEAD pattern (matched nothing): %s" % p)
        print("  duplicates  %d name(s) in BOTH scopes, byte-identical "
              "(advisory, same behaviour whichever resolves)" % len(s["duplicates"]))
        for name, paths in report_rows(s["duplicates"]):
            print("    - %s: %s" % (name, ", ".join(paths)))
        print("  shadowed    %d name(s) in BOTH scopes and DIFFERING "
              "(advisory, one copy per scope; remove the one you do not want)"
              % len(s["shadowed"]))
        for name, paths in report_rows(s["shadowed"]):
            print("    - %s: %s" % (name, ", ".join(paths)))
        print("  collisions  %d live (one scope, resolving locations only)"
              % len(s["collisions"]))
        for name, paths in report_rows(s["collisions"]):
            print("    ! %s: %s" % (name, ", ".join(paths)))
        for name, paths in report_rows(s["namespace"]):
            print("    - %s: %d in-skill copies, advisory; workforce may not claim "
                  "this name" % (name, len(paths)))
        for f in report_rows(s["unpaired_markers"],
                             key=lambda r: (r["file"], r["family"])):
            print("    ! unpaired %s in %s (imbalance %s)"
                  % (f["family"], f["file"], f["imbalance"]))
        for p, why in report_rows(s["unreadable"]):
            print("    ! unreadable %s: %s" % (p, why))

    # A collision is blocking: it resolves silently by read order, so a run that continues
    # past one has registered an employee that may never load. An unreadable path is
    # blocking for the reason the exit codes state: never 0 on a tree it could not read.
    return 2 if (s["collisions"] or s["unreadable"]) else 0


if __name__ == "__main__":
    sys.exit(main())
