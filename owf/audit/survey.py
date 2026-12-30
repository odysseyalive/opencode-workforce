#!/usr/bin/env python3
"""survey - read a project and report the evidence an org is designed from.

Read-only: this module lists directories, opens files and asks git read-only
questions. It has no write path, and it never runs a build or a test.

Every finding names what produced it: a relative path, a manifest key, a Makefile
target or a git command. A category with nothing in it is reported as absent, not
omitted. The rule is the upstream's: an org proposed from guesswork is worse than a
small one proposed from facts (`workforce/references/org-design.md:52-54`).

Test corpora are excluded only when the project declares them in `.censusignore`,
one root-relative glob per line. Every exclusion is counted and a pattern that
matched nothing is named, because a dead pattern looks like coverage and is not
(`workforce/bin/wf-census:677-729`).

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.

Usage:
  python3 -m owf.audit.survey [--root DIR] [--json]

`owf audit` (tracker item 10.4) renders one survey per project; the function here
returns the same facts as a dict so the design step can read them.
"""

import fnmatch
import json
import os
import re
import shutil
import stat
import subprocess
import sys

# Directories that hold a dependency store, a version-control database, a build
# cache or editor state rather than project content. They are reported when found,
# so a reader can see what the walk skipped.
SKIP_DIRS = (
    ".git", ".hg", ".svn",
    "node_modules", "bower_components", "vendor",
    ".venv", "venv", "env", "__pycache__", ".tox", ".nox", ".mypy_cache",
    ".pytest_cache", ".ruff_cache",
    "target", "dist", "build", ".next", ".nuxt", ".turbo", ".cache",
    "coverage", ".gradle", ".idea",
)

# A language is named by the extension that carries it, and the report says so.
# An extension with two homes (`.m`, `.h`) is reported with both names rather than
# a guess.
LANGUAGES = {
    "py": "Python", "pyi": "Python",
    "js": "JavaScript", "mjs": "JavaScript", "cjs": "JavaScript", "jsx": "JavaScript",
    "ts": "TypeScript", "tsx": "TypeScript",
    "rs": "Rust",
    "go": "Go",
    "rb": "Ruby",
    "java": "Java", "kt": "Kotlin", "kts": "Kotlin", "scala": "Scala",
    "c": "C", "cc": "C++", "cpp": "C++", "cxx": "C++", "hpp": "C++", "hh": "C++",
    "h": "C or C++",
    "cs": "C#", "fs": "F#",
    "php": "PHP", "swift": "Swift", "m": "Objective-C or MATLAB", "mm": "Objective-C",
    "sh": "Shell", "bash": "Shell", "zsh": "Shell", "fish": "Shell",
    "lua": "Lua",
    "ex": "Elixir", "exs": "Elixir", "erl": "Erlang",
    "hs": "Haskell", "ml": "OCaml", "mli": "OCaml",
    "clj": "Clojure", "cljs": "Clojure",
    "r": "R", "jl": "Julia", "dart": "Dart", "zig": "Zig", "nim": "Nim",
    "sol": "Solidity", "sql": "SQL",
    "vue": "Vue", "svelte": "Svelte", "astro": "Astro",
    "html": "HTML", "htm": "HTML",
    "css": "CSS", "scss": "SCSS", "sass": "Sass", "less": "Less",
}

# A manifest is a file whose presence declares a stack. The kind is a label for the
# report, not a claim about the whole project.
MANIFESTS = (
    ("package.json", "node"),
    ("package-lock.json", "node (npm lock)"),
    ("pnpm-lock.yaml", "node (pnpm lock)"),
    ("yarn.lock", "node (yarn lock)"),
    ("bun.lockb", "node (bun lock)"),
    ("bun.lock", "node (bun lock)"),
    ("tsconfig.json", "node (typescript)"),
    ("deno.json", "deno"),
    ("deno.jsonc", "deno"),
    ("pyproject.toml", "python"),
    ("setup.py", "python"),
    ("setup.cfg", "python"),
    ("requirements.txt", "python"),
    ("Pipfile", "python"),
    ("poetry.lock", "python (poetry lock)"),
    ("tox.ini", "python (tox)"),
    ("noxfile.py", "python (nox)"),
    ("Cargo.toml", "rust"),
    ("go.mod", "go"),
    ("Gemfile", "ruby"),
    ("Rakefile", "ruby"),
    ("pom.xml", "java (maven)"),
    ("build.gradle", "java (gradle)"),
    ("build.gradle.kts", "java (gradle)"),
    ("settings.gradle", "java (gradle)"),
    ("settings.gradle.kts", "java (gradle)"),
    ("gradlew", "java (gradle wrapper)"),
    ("composer.json", "php"),
    ("mix.exs", "elixir"),
    ("CMakeLists.txt", "cmake"),
    ("meson.build", "meson"),
    ("Makefile", "make"),
    ("GNUmakefile", "make"),
    ("makefile", "make"),
    ("Package.swift", "swift"),
    ("pubspec.yaml", "dart"),
    ("Project.toml", "julia"),
    ("DESCRIPTION", "r"),
)

MANIFEST_GLOBS = (
    ("*.csproj", "dotnet"),
    ("*.sln", "dotnet"),
    ("*.cabal", "haskell"),
)

SKILL_ROOTS = (".opencode/skills", ".claude/skills", ".agents/skills")
AGENT_ROOTS = (".opencode/agents", ".claude/agents")

INSTRUCTION_FILES = ("CLAUDE.md", "AGENTS.md")
DOC_NAMES = ("README.md", "README.rst", "README.txt", "README",
             "CHANGELOG.md", "CHANGES.md", "HISTORY.md")
DOC_DIRS = ("docs", "doc", "documentation")

# A shell file that declares itself the suite by name. This is how a project with no
# package manifest (this one included) still has a test command the survey can cite.
TEST_RUNNERS = ("tests/run.sh", "tests/run-tests.sh", "test.sh", "run-tests.sh")

COMMAND_KINDS = ("test", "build", "lint", "typecheck")

MAKE_TARGET = re.compile(r"^([A-Za-z0-9][A-Za-z0-9_.-]*)\s*:(?!=)")
PYTEST_SECTIONS = (
    ("pyproject.toml", "[tool.pytest"),
    ("setup.cfg", "[tool:pytest]"),
    ("pytest.ini", "[pytest]"),
    ("tox.ini", "[pytest]"),
)


def read_text(path):
    with open(path, "r") as handle:
        return handle.read()


def rel_join(directory, name):
    return name if directory in ("", ".") else directory + "/" + name


def load_ignore(root):
    """Declared exclusions from `.censusignore`; absence is the normal case."""
    patterns = []
    path = os.path.join(root, ".censusignore")
    if os.path.isfile(path):
        try:
            body = read_text(path)
        except IOError:
            body = ""
        for raw in body.splitlines():
            line = raw.split("#", 1)[0].strip()
            if line:
                patterns.append(line)
    return patterns


class Ignore(object):
    """Counts what each declared pattern excluded, so a dead pattern is visible."""

    def __init__(self, patterns):
        self.patterns = patterns
        self.hits = {}
        self.excluded = 0
        self._seen = set()

    def __call__(self, rel):
        if not self.patterns:
            return False
        for pat in self.patterns:
            path = pat.rstrip("/")
            if (fnmatch.fnmatch(rel, path) or fnmatch.fnmatch(rel, path + "/*")
                    or rel == path or rel.startswith(path + "/")):
                if rel not in self._seen:
                    self._seen.add(rel)
                    self.excluded += 1
                    self.hits[pat] = self.hits.get(pat, 0) + 1
                return True
        return False

    def report(self):
        return [{"pattern": pat,
                 "matched": self.hits.get(pat, 0)}
                for pat in self.patterns]


def frontmatter(text):
    """The `key: value` head of an agent file, parsed without a YAML dependency."""
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}
    fields = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")):
            continue
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip().strip("'\"")
    return fields


def measure(path):
    """A file's size and line count, the two numbers a survey can state exactly."""
    try:
        text = read_text(path)
    except (IOError, UnicodeDecodeError):
        return {"lines": None, "bytes": os.path.getsize(path)}
    lines = len(text.splitlines())
    return {"lines": lines, "bytes": len(text.encode("utf-8"))}


def walk_project(root, ignore):
    """One read-only walk: languages, manifests, instructions and docs."""
    data = {
        "files": 0,
        "skipped_dirs": set(),
        "languages": {},
        "manifests": [],
        "instructions": [],
        "docs": [],
        "doc_dirs": {},
        "runners": [],
        "top_dirs": {},
    }
    for current, dirs, files in os.walk(root):
        rel_dir = os.path.relpath(current, root).replace(os.sep, "/")
        if rel_dir == ".":
            rel_dir = ""
        keep = []
        for name in sorted(dirs):
            rel = rel_join(rel_dir, name)
            if name in SKIP_DIRS:
                data["skipped_dirs"].add(name)
                continue
            keep.append(name)
        dirs[:] = keep

        first = rel_dir.split("/")[0] if rel_dir else ""
        for name in sorted(files):
            rel = rel_join(rel_dir, name)
            if ignore(rel):
                continue
            data["files"] += 1

            if first:
                bucket = data["top_dirs"].setdefault(first, {"files": 0})
                bucket["files"] += 1

            if first in DOC_DIRS:
                bucket = data["doc_dirs"].setdefault(first, {"files": 0, "bytes": 0})
                bucket["files"] += 1
                try:
                    bucket["bytes"] += os.path.getsize(os.path.join(current, name))
                except OSError:
                    pass

            if "." in name:
                ext = name.rsplit(".", 1)[1].lower()
                language = LANGUAGES.get(ext)
                if language:
                    entry = data["languages"].setdefault(
                        language, {"language": language, "files": 0,
                                   "extensions": set(), "examples": [],
                                   "dirs": {}})
                    entry["files"] += 1
                    entry["extensions"].add(ext)
                    entry["dirs"][first or "."] = entry["dirs"].get(first or ".", 0) + 1
                    if len(entry["examples"]) < 3:
                        entry["examples"].append(rel)

            kind = manifest_kind(name)
            if kind:
                data["manifests"].append({"path": rel, "kind": kind})

            if not rel_dir and name in INSTRUCTION_FILES:
                item = {"name": name, "path": rel}
                item.update(measure(os.path.join(root, rel)))
                data["instructions"].append(item)

            if not rel_dir and name in DOC_NAMES:
                item = {"path": rel}
                item.update(measure(os.path.join(root, rel)))
                data["docs"].append(item)

            if rel in TEST_RUNNERS:
                data["runners"].append(rel)

    languages = []
    for entry in data["languages"].values():
        languages.append({
            "language": entry["language"],
            "files": entry["files"],
            "extensions": sorted(entry["extensions"]),
            "examples": entry["examples"],
            "dirs": [{"path": name, "files": count}
                     for name, count in sorted(entry["dirs"].items())],
        })
    languages.sort(key=lambda item: (-item["files"], item["language"]))
    data["languages"] = languages
    data["skipped_dirs"] = sorted(data["skipped_dirs"])
    data["top_dirs"] = [{"path": name, "files": bucket["files"]}
                        for name, bucket in sorted(data["top_dirs"].items())]
    return data


def manifest_kind(name):
    for candidate, kind in MANIFESTS:
        if name == candidate:
            return kind
    for pattern, kind in MANIFEST_GLOBS:
        if fnmatch.fnmatch(name, pattern):
            return kind
    return None


def command(kind, text, cwd, source):
    return {"kind": kind, "command": text, "cwd": cwd, "source": source}


def node_commands(root, rel, commands):
    """Scripts declared in package.json, run by the lockfile's package manager."""
    path = os.path.join(root, rel)
    directory = os.path.dirname(rel)
    try:
        data = json.loads(read_text(path))
    except (IOError, ValueError):
        return
    scripts = data.get("scripts") if isinstance(data, dict) else None
    if not isinstance(scripts, dict):
        return
    runner = "npm"
    for lock, name in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"),
                       ("bun.lockb", "bun"), ("bun.lock", "bun"),
                       ("package-lock.json", "npm")):
        if os.path.isfile(os.path.join(root, directory, lock)):
            runner = name
            break
    for kind in COMMAND_KINDS:
        value = scripts.get(kind)
        if not isinstance(value, str) or not value.strip():
            continue
        if runner == "npm":
            text = "npm test" if kind == "test" else "npm run " + kind
        elif runner == "bun":
            text = "bun run " + kind
        else:
            text = runner + " " + ("test" if kind == "test" else "run " + kind)
        source = rel + " scripts." + kind
        if runner != "npm" or os.path.isfile(os.path.join(root, directory,
                                                          "package-lock.json")):
            source += " (" + runner + " lockfile)"
        commands.append(command(kind, text, directory, source))


def make_commands(root, rel, commands):
    """Targets a Makefile actually declares. `.PHONY` and pattern rules are skipped."""
    try:
        text = read_text(os.path.join(root, rel))
    except IOError:
        return
    targets = set()
    for line in text.splitlines():
        match = MAKE_TARGET.match(line)
        if match:
            targets.add(match.group(1))
    directory = os.path.dirname(rel)
    source_prefix = rel + " target "
    for kind, names in (("test", ("test", "check")),
                        ("build", ("build", "all")),
                        ("lint", ("lint",)),
                        ("typecheck", ("typecheck", "types"))):
        for name in names:
            if name in targets:
                commands.append(command(kind, "make " + name, directory,
                                        source_prefix + name))


def pytest_commands(root, rel, commands):
    try:
        text = read_text(os.path.join(root, rel))
    except IOError:
        return
    label = None
    for name, section in PYTEST_SECTIONS:
        if name == os.path.basename(rel) and section in text:
            label = section
            break
    if label:
        commands.append(command("test", "python3 -m pytest", os.path.dirname(rel),
                                rel + " " + label))
    if os.path.basename(rel) == "tox.ini" and "[tox]" in text:
        commands.append(command("test", "tox", os.path.dirname(rel), rel + " [tox]"))


def manifest_commands(root, manifests, commands):
    """Ecosystem commands that a manifest itself declares."""
    for item in manifests:
        rel = item["path"]
        name = os.path.basename(rel)
        directory = os.path.dirname(rel)

        if name == "package.json":
            node_commands(root, rel, commands)
        elif name in ("Makefile", "GNUmakefile", "makefile"):
            make_commands(root, rel, commands)
        elif name in ("pyproject.toml", "setup.cfg", "pytest.ini", "tox.ini"):
            pytest_commands(root, rel, commands)
        elif name == "noxfile.py":
            commands.append(command("test", "nox", directory, rel))
        elif name == "Cargo.toml":
            commands.append(command("test", "cargo test", directory, rel))
            commands.append(command("build", "cargo build", directory, rel))
        elif name == "go.mod":
            commands.append(command("test", "go test ./...", directory, rel))
            commands.append(command("build", "go build ./...", directory, rel))
            commands.append(command("lint", "go vet ./...", directory, rel))
        elif name == "pom.xml":
            commands.append(command("test", "mvn test", directory, rel))
            commands.append(command("build", "mvn package", directory, rel))
        elif name in ("build.gradle", "build.gradle.kts"):
            wrapper = os.path.join(root, directory, "gradlew")
            if os.path.isfile(wrapper):
                exe = "./gradlew"
            else:
                exe = "gradle"
            commands.append(command("test", exe + " test", directory, rel))
            commands.append(command("build", exe + " build", directory, rel))
        elif name == "composer.json":
            try:
                data = json.loads(read_text(os.path.join(root, rel)))
            except (IOError, ValueError):
                data = None
            scripts = data.get("scripts") if isinstance(data, dict) else None
            if isinstance(scripts, dict):
                for kind in COMMAND_KINDS:
                    if isinstance(scripts.get(kind), str) and scripts[kind].strip():
                        commands.append(command(
                            kind, "composer run-script " + kind, directory,
                            rel + " scripts." + kind))
        elif name in ("deno.json", "deno.jsonc"):
            try:
                data = json.loads(read_text(os.path.join(root, rel)))
            except (IOError, ValueError):
                data = None
            tasks = data.get("tasks") if isinstance(data, dict) else None
            if isinstance(tasks, dict):
                for kind in COMMAND_KINDS:
                    if isinstance(tasks.get(kind), str) and tasks[kind].strip():
                        commands.append(command(
                            kind, "deno task " + kind, directory,
                            rel + " tasks." + kind))


def discover_roots(root, roots, marker, with_frontmatter, ignore):
    """Skills are directories holding `marker`; agents are every `.md` below a root.

    A declared exclusion applies here too. The first survey of claude-workforce found
    `voice` in the skill list while `.censusignore` declared it out: the file walk
    honored the declaration and this second walk did not, which is the census
    reporting on the corpus it was told not to read.
    """
    found = []
    checked = []
    for rel_root in roots:
        base = os.path.join(root, rel_root)
        entry = {"root": rel_root, "present": os.path.isdir(base), "items": []}
        checked.append(entry)
        if not entry["present"]:
            continue
        for current, dirs, files in os.walk(base):
            rel_dir = os.path.relpath(current, base).replace(os.sep, "/")
            if rel_dir == ".":
                rel_dir = ""
            if rel_dir.count("/") >= 3:
                dirs[:] = []
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            if marker:
                if marker in files:
                    path = os.path.relpath(current, root).replace(os.sep, "/")
                    if not ignore(path + "/" + marker):
                        entry["items"].append({"id": os.path.basename(current),
                                               "path": path + "/" + marker})
                    dirs[:] = []
                continue
            for name in sorted(files):
                if not name.endswith(".md"):
                    continue
                path = os.path.join(current, name)
                rel = os.path.relpath(path, root).replace(os.sep, "/")
                if ignore(rel):
                    continue
                item = {"id": os.path.splitext(name)[0], "path": rel}
                if with_frontmatter:
                    try:
                        fields = frontmatter(read_text(path))
                    except (IOError, UnicodeDecodeError):
                        fields = {}
                    if fields.get("name"):
                        item["name"] = fields["name"]
                    if fields.get("description"):
                        item["description"] = fields["description"]
                entry["items"].append(item)
        found.extend(entry["items"])
    return found, checked


def git_run(root, args):
    exe = shutil.which("git")
    if not exe:
        return None, "git is not on PATH"
    try:
        proc = subprocess.Popen(
            [exe, "-C", root] + args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
        out, err = proc.communicate(timeout=20)
    except Exception as exc:
        return None, str(exc)
    if proc.returncode != 0:
        return None, (err or "").strip() or "git exited %d" % proc.returncode
    return out, None


def git_info(root):
    """Commits, dates and tracked files for this directory, not its parent repo."""
    top, error = git_run(root, ["rev-parse", "--show-toplevel"])
    if top is None:
        return {"present": False, "reason": error}
    top = top.strip()
    info = {
        "present": True,
        "toplevel": top,
        "owns_repo": os.path.realpath(top) == os.path.realpath(root),
        "commits": 0,
        "tracked": 0,
        "first": None,
        "last": None,
        "reason": None,
    }
    count, error = git_run(root, ["rev-list", "--count", "HEAD", "--", "."])
    if count is None:
        info["reason"] = "repository has no commits yet" if "HEAD" in (error or "") else error
    else:
        try:
            info["commits"] = int(count.strip())
        except ValueError:
            info["commits"] = 0
    tracked, _ = git_run(root, ["ls-files", "--", "."])
    if tracked is not None:
        info["tracked"] = len([line for line in tracked.splitlines() if line.strip()])
    last, _ = git_run(root, ["log", "-1", "--format=%cs", "--", "."])
    if last is not None and last.strip():
        info["last"] = last.strip()
    history, _ = git_run(root, ["log", "--format=%cs", "--", "."])
    if history is not None:
        lines = [line for line in history.splitlines() if line.strip()]
        if lines:
            info["first"] = lines[-1].strip()
    if not info["owns_repo"]:
        info["reason"] = "inside a parent repository at " + top
    return info


MAX_OWN = 1024 * 1024           # what a person writes; as in owf/plugin/files.js
MAX_STATE = 64 * MAX_OWN        # what this project's own tools write


def read_regular(path, cap, errors="strict"):
    """The text of a regular file of at most `cap` characters, else IOError.

    The plugin starts the chart sync by itself in every project. A clone can bring a pipe or a link
    to a device at the name of a file it reads: the first held the process for good, the second
    filled the memory. The type is asked of the open file, so nothing can take its place."""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOCTTY", 0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise IOError("%s is not a regular file" % path)
        with open(fd, "r", encoding="utf-8", errors=errors, closefd=False) as handle:
            text = handle.read(cap + 1)
    finally:
        os.close(fd)
    if len(text) > cap:
        raise IOError("%s is over %d characters" % (path, cap))
    return text


def shipped_files(root):
    """The project-relative paths a `--project` install wrote, from its own record.

    `install --project` puts the shipped subagents and skills in `.opencode/`, beside the
    employees `owf hire` writes. A reader that takes every file there for the project's own
    charts `owf-juror` as an employee. The record holds absolute paths from the machine that
    installed, so only the part after `.opencode/` is read: the tree may be a clone.
    """
    try:
        text = read_regular(os.path.join(root, ".opencode", "workforce", "installed.tsv"),
                            MAX_STATE, "replace")
    except IOError:
        return frozenset()
    rows = [line.split("\t") for line in text.split("\n")]
    return frozenset(".opencode/" + row[2].rpartition("/.opencode/")[2]
                     for row in rows if len(row) == 4)


def survey(root):
    """Measure one project. Returns a dict; writes nothing and executes no project code."""
    root = os.path.abspath(root)
    ignore = Ignore(load_ignore(root))
    walked = walk_project(root, ignore)
    shipped = shipped_files(root)

    def not_theirs(rel):
        return rel in shipped or ignore(rel)

    skills, skill_roots = discover_roots(root, SKILL_ROOTS, "SKILL.md", False, not_theirs)
    agents, agent_roots = discover_roots(root, AGENT_ROOTS, None, True, not_theirs)
    commands = []
    manifest_commands(root, walked["manifests"], commands)
    for rel in walked["runners"]:
        commands.append(command("test", "bash " + rel, "", rel + " test runner"))

    absent = []
    if not walked["languages"]:
        absent.append("no source files with a known extension")
    if not walked["manifests"]:
        absent.append("no manifest")
    for kind in COMMAND_KINDS:
        if not [item for item in commands if item["kind"] == kind]:
            absent.append("no " + kind + " command")
    if not skills:
        absent.append("no project skills")
    if not agents:
        absent.append("no project agents")
    if not [item for item in walked["instructions"]
            if item["name"] == "CLAUDE.md"]:
        absent.append("no CLAUDE.md")
    if not [item for item in walked["instructions"]
            if item["name"] == "AGENTS.md"]:
        absent.append("no AGENTS.md")
    if not walked["docs"]:
        absent.append("no README or changelog")
    if not walked["doc_dirs"]:
        absent.append("no docs directory")

    return {
        "root": root,
        "files": walked["files"],
        "languages": walked["languages"],
        "manifests": walked["manifests"],
        "commands": commands,
        "skills": skills,
        "skill_roots": skill_roots,
        "agents": agents,
        "agent_roots": agent_roots,
        "instructions": walked["instructions"],
        "docs": walked["docs"],
        "doc_dirs": [{"path": name,
                      "files": bucket["files"],
                      "bytes": bucket["bytes"]}
                     for name, bucket in sorted(walked["doc_dirs"].items())],
        "top_dirs": walked["top_dirs"],
        "excluded": {"files": ignore.excluded, "patterns": ignore.report()},
        "skipped_dirs": walked["skipped_dirs"],
        "git": git_info(root),
        "absent": absent,
    }


def one_line(text):
    return " ".join(str(text or "").split())


def render(report):
    """The report a person reads. Each section shows its evidence, absent included."""
    lines = []
    lines.append("survey  %s" % report["root"])
    scanned = "scanned %s file(s)" % format(report["files"], ",")
    if report["skipped_dirs"]:
        scanned += "; skipped %s dependency/VCS/cache dir(s): %s" % (
            len(report["skipped_dirs"]), ", ".join(report["skipped_dirs"]))
    patterns = report["excluded"]["patterns"]
    if patterns:
        scanned += "; %d declared pattern(s) excluded %d file(s)" % (
            len(patterns), report["excluded"]["files"])
    else:
        scanned += "; no .censusignore, everything surveyed"
    lines.append(scanned)
    if patterns:
        for row in patterns:
            note = "" if row["matched"] else "  (matched nothing: a dead pattern)"
            lines.append("  %-30s %d file(s)%s" % (row["pattern"], row["matched"], note))

    git = report["git"]
    if git["present"]:
        span = " .. ".join([part for part in (git["first"], git["last"]) if part])
        if not span:
            span = "no dated commits"
        where = "this directory" if git["owns_repo"] else git["toplevel"]
        lines.append("git     %s commit(s), %s, %s tracked file(s) (%s)"
                     % (format(git["commits"], ","), span,
                        format(git["tracked"], ","), where))
        if git.get("reason"):
            lines.append("        %s" % git["reason"])
    else:
        lines.append("git     absent: %s" % (git.get("reason") or "not a repository"))

    lines.append("")
    lines.append("languages (by extension)")
    if report["languages"]:
        for item in report["languages"]:
            lines.append("  %-18s %5s   %s  [%s]"
                         % (item["language"], format(item["files"], ","),
                            ", ".join(item["examples"]),
                            ", ".join(item["extensions"])))
    else:
        lines.append("  (none found)")

    lines.append("")
    lines.append("manifests")
    if report["manifests"]:
        for item in report["manifests"]:
            lines.append("  %-36s %s" % (item["path"], item["kind"]))
    else:
        lines.append("  (none found)")

    lines.append("")
    lines.append("tree (first-level directories)")
    if report.get("top_dirs"):
        for item in report["top_dirs"][:20]:
            lines.append("  %-36s %s file(s)" % (item["path"] + "/",
                                                format(item["files"], ",")))
    else:
        lines.append("  (no subdirectories)")

    lines.append("")
    lines.append("commands (test, build, lint, typecheck)")
    for kind in COMMAND_KINDS:
        found = [item for item in report["commands"] if item["kind"] == kind]
        if not found:
            lines.append("  %-9s (none found)" % kind)
            continue
        for item in found:
            where = " (in %s)" % item["cwd"] if item["cwd"] else ""
            lines.append("  %-9s %-30s %s%s"
                         % (kind, item["command"], item["source"], where))

    lines.append("")
    lines.append("skills")
    if report["skills"]:
        for item in report["skills"]:
            lines.append("  %-24s %s" % (item["id"], item["path"]))
    else:
        lines.append("  (none found)")
    for entry in report["skill_roots"]:
        if not entry["present"]:
            lines.append("  checked %-28s absent" % entry["root"])

    lines.append("")
    lines.append("agents")
    if report["agents"]:
        for item in report["agents"]:
            name = item.get("name") or item["id"]
            lines.append("  %-24s %s" % (name, item["path"]))
    else:
        lines.append("  (none found)")
    for entry in report["agent_roots"]:
        if not entry["present"]:
            lines.append("  checked %-28s absent" % entry["root"])

    lines.append("")
    lines.append("instructions")
    if report["instructions"]:
        for item in report["instructions"]:
            lines.append("  %-16s %s line(s), %s byte(s)"
                         % (item["name"], format(item["lines"] or 0, ","),
                            format(item["bytes"], ",")))
    else:
        lines.append("  (none found)")

    lines.append("")
    lines.append("docs")
    if report["docs"]:
        for item in report["docs"]:
            lines.append("  %-16s %s line(s), %s byte(s)"
                         % (item["path"], format(item["lines"] or 0, ","),
                            format(item["bytes"], ",")))
    if report["doc_dirs"]:
        for item in report["doc_dirs"]:
            lines.append("  %-16s %s file(s), %s byte(s)"
                         % (item["path"] + "/", format(item["files"], ","),
                            format(item["bytes"], ",")))
    if not report["docs"] and not report["doc_dirs"]:
        lines.append("  (none found)")

    lines.append("")
    lines.append("absent (what the roster may not claim)")
    if report["absent"]:
        for item in report["absent"]:
            lines.append("  " + item)
    else:
        lines.append("  nothing in the checked categories is missing")
    return "\n".join(lines)


def main(argv):
    root = os.getcwd()
    as_json = False
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--root":
            if not args:
                sys.stderr.write("survey: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg == "--json":
            as_json = True
        elif arg in ("-h", "--help"):
            sys.stdout.write(
                "usage: python3 -m owf.audit.survey [--root DIR] [--json]\n\n"
                "Reads the project and prints the evidence an org is designed from.\n"
                "Writes nothing and runs none of the project's commands.\n")
            return 0
        else:
            sys.stderr.write("survey: unknown argument %r\n" % arg)
            return 2
    if not os.path.isdir(root):
        sys.stderr.write("survey: no such directory: %s\n" % root)
        return 2
    report = survey(root)
    if as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
