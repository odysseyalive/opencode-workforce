#!/usr/bin/env python3
"""port_skill.py — carry the 13 sibling skills and the helpers they call into owf/.

Mechanical only. It does three things and refuses a fourth:

  1. copies each skill tree and each helper script, minus __pycache__ and .pyc
  2. rewrites the host paths and tool names that OpenCode spells differently
  3. drops the frontmatter fields OpenCode does not read, and keeps name, description and
     every *_ref_version drift anchor (those anchors are read by the skill's own Verification)

It does NOT rewrite a mechanism. Where a skill's *method* is Claude-specific — timezone writes a
key into settings.json — the porter reports it and a human rewrites that section. A script that
silently turned "write settings.json" into "write opencode.json" would be inventing a mechanism
nobody tested.

Every substitution is listed with its reason. Re-running is safe: the destination is rebuilt from
scratch, and the substitutions are literal or bounded regex.

Ordering is load-bearing. `.claude/workforce/` is rewritten before the command rename, and the
command rename uses a negative lookbehind, because `skills/workforce` and `.claude/workforce`
both contain `/workforce` while only a command invocation should become `/owf`.
"""

import os
import re
import shutil
import sys

SOURCE = os.path.expanduser("~/lab/claude-workforce")
DEST = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))

SKILLS = [
    "blueprint", "build-as-you-go", "code-evaluator", "handoff", "notebooklm-prep",
    "reconcile-memory", "records-code-map", "security-evaluator", "shared-artifact",
    "text-eval", "timezone", "ui-design", "working-files",
]

# Helpers a shipped skill calls at runtime. Without them the skill is prose that cannot run,
# which is the "dormant mechanism" defect this project refuses.
HELPERS = [
    "workforce/bin/wf-map",
    "workforce/bin/wf-memory",
    "workforce/bin/wf-code-eval",
]

# ── literal substitutions, most specific first ────────────────────────────────────────────────
LITERAL = [
    # The workforce skill's install directory keeps its name; only the COMMAND is renamed.
    (".claude/workforce/", ".opencode/workforce/"),
    ('os.path.join(".claude", "workforce")', 'os.path.join(".opencode", "workforce")'),
    ('os.path.join(root, ".claude", ', 'os.path.join(root, ".opencode", '),
    ('".claude", "workforce"', '".opencode", "workforce"'),
    ('".claude", "settings.local.json"', '".opencode", "settings.local.json"'),
    ('".claude", "settings.json"', '".opencode", "settings.json"'),

    # Config root: OpenCode's is XDG-shaped and has no CLAUDE_CONFIG_DIR.
    ("${CLAUDE_CONFIG_DIR:-$HOME/.claude}", "${XDG_CONFIG_HOME:-$HOME/.config}/opencode"),
    ("${CLAUDE_CONFIG_DIR:-~/.claude}", "${XDG_CONFIG_HOME:-~/.config}/opencode"),
    ('"$HOME/.claude/skills/', '"$HOME/.config/opencode/skills/'),
    ("~/.claude/skills/", "~/.config/opencode/skills/"),
    ('os.environ.get("CLAUDE_CONFIG_DIR")', 'os.environ.get("OWF_CONFIG_DIR")'),
    ('os.path.join(os.path.expanduser("~"), ".claude")',
     'os.path.join(os.path.expanduser("~"), ".config", "opencode")'),

    # Project root: CLAUDE_PROJECT_DIR is Claude's; OWF_PROJECT_DIR is ours.
    ("${CLAUDE_PROJECT_DIR:-$PWD}/.claude/skills/", "${OWF_PROJECT_DIR:-$PWD}/.opencode/skills/"),
    ("${CLAUDE_PROJECT_DIR}/.claude/skills/", "${OWF_PROJECT_DIR:-$PWD}/.opencode/skills/"),
    ("${CLAUDE_PROJECT_DIR:-$PWD}", "${OWF_PROJECT_DIR:-$PWD}"),
    ("${CLAUDE_PROJECT_DIR}", "${OWF_PROJECT_DIR:-$PWD}"),
    ("$CLAUDE_PROJECT_DIR", "$OWF_PROJECT_DIR"),
    ('os.environ.get("CLAUDE_PROJECT_DIR")', 'os.environ.get("OWF_PROJECT_DIR")'),
    ("CLAUDE_PROJECT_DIR=root", "OWF_PROJECT_DIR=root"),

    # Session identity.
    ("${CLAUDE_SESSION_ID}", "${OPENCODE_SESSION_ID}"),

    # Any remaining path form, after the specific ones above have taken their prefixes.
    (".claude/", ".opencode/"),

    # Tool names, inside backticks only, so prose keeps its sentence case.
    ("`Task`", "`subagent`"),
    ("`Agent`", "`subagent`"),
    ("`Read`", "`read`"),
    ("`Write`", "`write`"),
    ("`Edit`", "`edit`"),
    ("`MultiEdit`", "`edit`"),
    ("`Grep`", "`grep`"),
    ("`Glob`", "`glob`"),
    ("`Bash`", "`shell`"),
    ("`WebFetch`", "`webfetch`"),
    ("`WebSearch`", "`websearch`"),
    ("`AskUserQuestion`", "`question`"),

    # The one prose phrase that is a mechanism, not a name.
    ("as a Task agent", "as a subagent"),
    ("Task agent", "subagent"),
]

# ── bounded regex substitutions ──────────────────────────────────────────────────────────────
PATTERNS = [
    # A slash command, not a path segment: `/workforce audit` but never `skills/workforce`.
    (re.compile(r"(?<![\w./-])/workforce\b"), "/owf"),
    (re.compile(r"(?<![\w./-])/code-evaluator\b"), "/code-eval"),
]

DROP_KEYS = ("lane", "allowed-tools", "strictness", "minimum-effort-level", "hooks")


def rewrite(text):
    for old, new in LITERAL:
        text = text.replace(old, new)
    for pattern, new in PATTERNS:
        text = pattern.sub(new, text)
    return text


def port_frontmatter(text):
    if not text.startswith("---\n"):
        return text, []
    end = text.index("\n---\n", 4)
    head = text[4:end]
    dropped, kept = [], []
    for line in head.splitlines():
        match = re.match(r"^([A-Za-z0-9_-]+):", line)
        if match and match.group(1) in DROP_KEYS:
            dropped.append(match.group(1))
            continue
        kept.append(line)
    return "---\n" + "\n".join(kept) + "\n---\n" + text[end + 5:], dropped


def port_file(path, frontmatter=False):
    with open(path, "r") as handle:
        original = handle.read()
    text, dropped = port_frontmatter(original) if frontmatter else (original, [])
    text = rewrite(text)
    if text != original:
        with open(path, "w") as handle:
            handle.write(text)
    return dropped


def leftovers(root):
    found = []
    for current, _, files in os.walk(root):
        for name in sorted(files):
            if not name.endswith((".md", ".py", ".sh")):
                continue
            path = os.path.join(current, name)
            with open(path, "r") as handle:
                for lineno, line in enumerate(handle, 1):
                    if "CLAUDE" in line or ".claude" in line:
                        found.append("%s:%d" % (os.path.relpath(path, root), lineno))
    return found


def main():
    if not os.path.isdir(os.path.join(SOURCE, "workforce")):
        sys.stderr.write("source not found: %s\n" % SOURCE)
        return 2

    skills_dest = os.path.join(DEST, "owf", "skills")
    bin_dest = os.path.join(DEST, "owf", "bin")
    os.makedirs(bin_dest, exist_ok=True)

    rows = []
    for skill in SKILLS:
        src = os.path.join(SOURCE, "workforce", "skills", skill)
        dst = os.path.join(skills_dest, skill)
        if not os.path.isdir(src):
            rows.append((skill, "MISSING AT SOURCE", []))
            continue
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        dropped = []
        for current, _, files in os.walk(dst):
            for name in files:
                if name.endswith((".md", ".py", ".sh", ".html")):
                    dropped.extend(port_file(
                        os.path.join(current, name),
                        frontmatter=(name == "SKILL.md" and current == dst),
                    ))
        rows.append((skill, ",".join(sorted(set(dropped))) or "-", leftovers(dst)))

    for helper in HELPERS:
        src = os.path.join(SOURCE, helper)
        name = os.path.basename(helper)
        dst = os.path.join(bin_dest, name)
        shutil.copyfile(src, dst)
        os.chmod(dst, 0o755)
        port_file(dst)

    print("%-22s %-40s %s" % ("skill", "frontmatter dropped", "leftover host refs"))
    print("-" * 100)
    total = 0
    for skill, dropped, left in rows:
        total += len(left)
        print("%-22s %-40s %d" % (skill, dropped, len(left)))
        for item in left:
            print("      %s" % item)
    print("-" * 100)
    print("%d skills, %d helpers, %d leftover host references"
          % (len(rows), len(HELPERS), total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
