#!/usr/bin/env python3
r"""lint - check every generated agent's Verification names a command that can run.

The upstream shipped `"Review the output for quality"` as a check, and a check no
one can run is a decoration. This module reads each `.opencode/agents/*.md`,
finds its `## Verification` section, and requires one of two things:

- `Verification: none found - <reason>`, the honest admission; or
- `- Check: \`<command>\`` where the command is literal: its executable is on PATH
  or its script path exists under the project, and a `cd <dir> &&` prefix names a
  directory that exists.

The `- Regression:` line is checked the same way when present. A prose sentence,
a placeholder, an empty command, or a path that escapes the project is a finding.
This command writes nothing.

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import os
import re
import shlex
import shutil
import sys

from owf.audit import survey as survey_module

AGENTS = ".opencode/agents"
CHECK_RE = re.compile(r"^(?:[-*+]|\d+[.)])\s+Check:\s*`([^`]+)`", re.M)
REGRESSION_RE = re.compile(r"^(?:[-*+]|\d+[.)])\s+Regression:\s*`([^`]+)`", re.M)
NONE_RE = re.compile(r"^Verification:\s*none found\s*-\s*(\S.*)$", re.M)
SECTION_RE = re.compile(r"(?ms)^## Verification\s*$(.*?)(?=^## |\Z)")
ENV_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
INTERPRETERS = frozenset(("bash", "sh", "dash", "zsh"))
CODE_FLAGS = frozenset(("-m", "-c", "--eval", "--command"))


def read_text(path):
    with open(path, "r") as handle:
        return handle.read()


def verification_section(text):
    match = SECTION_RE.search(text)
    return match.group(1) if match else None


def inside(root, path):
    full = os.path.normpath(path)
    base = os.path.normpath(root)
    return full == base or full.startswith(base + os.sep)


def validate(root, command):
    """Return None when the command is literal and runnable, else the reason."""
    text = " ".join(command.split())
    if not text:
        return "the command is empty"
    if "<" in text or ">" in text:
        return "the command is a placeholder"

    pieces = [part.strip() for part in text.split("&&") if part.strip()]
    cwd = ""
    while pieces and pieces[0].startswith("cd "):
        target = pieces.pop(0)[3:].strip().strip("'\"")
        cwd = os.path.join(cwd, target) if cwd else target
        if not os.path.isdir(os.path.join(root, cwd)):
            return "cd target does not exist: %s" % cwd
    if not pieces:
        return "the command is only a cd"

    try:
        words = shlex.split(pieces[0])
    except ValueError:
        return "the command does not parse as a shell word list"
    while words and ENV_RE.match(words[0]):
        words.pop(0)
    if not words:
        return "the command has no executable"

    exe = words[0]
    if "/" in exe or exe.startswith("."):
        full = os.path.normpath(os.path.join(root, cwd, exe))
        if not inside(root, full):
            return "path escapes the project: %s" % exe
        if not os.path.isfile(full):
            return "does not exist: %s" % exe
    elif shutil.which(exe) is None:
        return "not on PATH: %s" % exe

    script_like = os.path.basename(exe) in INTERPRETERS
    flag = ""
    for word in words[1:]:
        if word.startswith("-"):
            flag = word
            continue
        skip_operand = flag in CODE_FLAGS
        flag = ""
        if "*" in word or "$" in word:
            return "not a literal path: %s" % word
        if "/" not in word:
            # A shell script may be named without a directory (`bash missing.sh`);
            # a flag's operand (`bash -c "..."`) is not a path, and another
            # program's plain argument (`npm test`) is a target, not a file.
            if script_like and not skip_operand:
                if not os.path.isfile(os.path.join(root, cwd, word)):
                    return "does not exist: %s" % word
            continue
        full = os.path.normpath(os.path.join(root, cwd, word))
        if not inside(root, full):
            return "path escapes the project: %s" % word
        if not os.path.exists(full):
            return "does not exist: %s" % word
    return None


def lint_agent(root, rel):
    """Return {file, ok, detail}. A missing section is a finding, not a skip."""
    text = read_text(os.path.join(root, rel))
    section = verification_section(text)
    if section is None:
        return {"file": rel, "ok": False,
                "detail": "no ## Verification section"}
    found = NONE_RE.search(section)
    if found:
        return {"file": rel, "ok": True,
                "detail": "none found - " + found.group(1).strip()}
    if re.search(r"(?m)^Verification:\s*none found\b", section):
        return {"file": rel, "ok": False,
                "detail": "`none found` without the reason that justifies it"}
    check = CHECK_RE.search(section)
    if not check:
        return {"file": rel, "ok": False,
                "detail": "no literal Check command and no `none found`"}
    command = check.group(1).strip()
    problem = validate(root, command)
    if problem:
        return {"file": rel, "ok": False,
                "detail": "Check `%s`: %s" % (command, problem)}
    regression = REGRESSION_RE.search(section)
    if regression:
        problem = validate(root, regression.group(1).strip())
        if problem:
            return {"file": rel, "ok": False,
                    "detail": "Regression `%s`: %s"
                              % (regression.group(1).strip(), problem)}
    return {"file": rel, "ok": True, "detail": "Check `%s`" % command}


def agent_files(root):
    base = os.path.join(root, AGENTS)
    if not os.path.isdir(base):
        return []
    shipped = survey_module.shipped_files(root)
    return sorted(os.path.join(AGENTS, name) for name in os.listdir(base)
                  if name.endswith(".md") and name != ".md"
                  and not name.startswith(".")
                  and AGENTS + "/" + name not in shipped
                  and os.path.isfile(os.path.join(base, name)))


def lint(root):
    files = agent_files(root)
    results = []
    for rel in files:
        try:
            results.append(lint_agent(root, rel))
        except IOError as exc:
            results.append({"file": rel, "ok": False,
                            "detail": "cannot read: %s" % exc})
    findings = [item for item in results if not item["ok"]]
    return {
        "root": os.path.abspath(root),
        "agents": len(results),
        "results": results,
        "findings": findings,
    }


def print_usage(stream):
    stream.write(
        "usage: owf lint [--root DIR]\n\n"
        "Checks every .opencode/agents/*.md: its ## Verification must name a\n"
        "literal command that exists, or say `none found` with a reason.\n"
        "Writes nothing. Exit 1 means at least one finding.\n")
    stream.flush()


def run(argv):
    root = os.getcwd()
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--root":
            if not args:
                sys.stderr.write("owf lint: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg in ("-h", "--help"):
            print_usage(sys.stdout)
            return 0
        else:
            sys.stderr.write("owf lint: unknown argument %r\n" % arg)
            return 2

    if not os.path.isdir(root):
        sys.stderr.write("owf lint: no such directory: %s\n" % root)
        return 2

    data = lint(root)
    print("lint    %s" % data["root"])
    print("agents  %d checked" % data["agents"])
    for item in data["results"]:
        print("%-8s %-40s %s" % ("ok" if item["ok"] else "finding",
                                 item["file"], item["detail"]))
    if data["findings"]:
        print("lint: FAILED (%d finding(s))" % len(data["findings"]))
        return 1
    print("lint: OK")
    return 0
