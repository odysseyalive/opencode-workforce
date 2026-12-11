#!/usr/bin/env python3
"""port_agents.py — turn the skills' bundled AGENT.md files into OpenCode subagents.

The source agent frontmatter is Claude Code's: `tools:` is an advisory comma list and
`disallowedTools:` is a subtraction from it. OpenCode has no such pair. It has an ordered
`permissions` list, which is ENFORCED, and that is the whole reason to convert rather than copy:
`tools: Read, Bash` becomes "deny everything, then allow read, grep, glob and shell", and
`disallowedTools: Agent` becomes a deny on `subagent`.

`model:` is deliberately NOT converted. The source pins `claude-opus-5-5` at high effort, and a
translated ID (`anthropic/claude-opus-5-5#high`) is a guess: the provider ID on a given machine is
whatever that machine's `opencode models` says. An agent carrying a guessed model either resolves
to the wrong model or fails to load, so the port omits `model` and the subagent inherits the
session's. Tracker Q3 decides the lane table later, filled from `opencode models` by `owf doctor`.

`persona:` has no OpenCode field. It is folded into the body as the epigraph it reads as, rather
than deleted: it is the voice the handbook was written in.
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SKILLS = os.path.join(ROOT, "owf", "skills", "code-evaluator", "agents")
DEST = os.path.join(ROOT, "owf", "agents")

AGENTS = ["code-design-advisor", "deadcode-gardener"]


def read(path):
    with open(path, "r") as handle:
        return handle.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


def frontmatter(text):
    if not text.startswith("---\n"):
        return {}, text
    end = text.index("\n---\n", 4)
    fields = {}
    for line in text[4:end].splitlines():
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if match:
            fields[match.group(1)] = match.group(2).strip()
    return fields, text[end + 5:].lstrip("\n")


def convert(name):
    src = os.path.join(SKILLS, name, "AGENT.md")
    fields, body = frontmatter(read(src))
    description = fields.get("description", "").strip().strip('"')
    persona = fields.get("persona", "").strip().strip('"')

    lines = [
        "---",
        "description: %s" % description,
        "mode: subagent",
        "permissions:",
        "  - action: \"*\"",
        "    resource: \"*\"",
        "    effect: deny",
        "  - action: read",
        "    resource: \"*\"",
        "    effect: allow",
        "  - action: grep",
        "    resource: \"*\"",
        "    effect: allow",
        "  - action: glob",
        "    resource: \"*\"",
        "    effect: allow",
        "  - action: shell",
        "    resource: \"*\"",
        "    effect: allow",
        "---",
        "",
    ]
    if persona:
        lines.append("> *%s*" % persona)
        lines.append("")
    lines.append(body.rstrip() + "\n")
    write(os.path.join(DEST, name + ".md"), "\n".join(lines))


def main():
    for name in AGENTS:
        src = os.path.join(SKILLS, name, "AGENT.md")
        if not os.path.exists(src):
            sys.stderr.write("missing: %s\n" % src)
            return 2
        convert(name)
        print("wrote owf/agents/%s.md" % name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
