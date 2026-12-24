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

The six generic agents (`workforce-coder` and its kind) come straight from the source's
`workforce/agents/`, because no skill here bundles them. Five of them carry no `tools:` field, which
in Claude Code means every tool. They get one rule, the `subagent` answer, and keep the host's and
the user's own permissions for the rest: an `allow` on `*` would overrule a user who set shell to
ask. Only the lead may spawn. The importer stops when a phrase it retargets is gone at the source,
so a reworded agent is read again rather than shipped half converted.
"""

import os
import re
import sys

import port_skill

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SKILLS = os.path.join(ROOT, "owf", "skills", "code-evaluator", "agents")
DEST = os.path.join(ROOT, "owf", "agents")

AGENTS = ["code-design-advisor", "deadcode-gardener"]
READ_ONLY = ("read", "grep", "glob", "shell")

GENERIC_SOURCE = os.path.join(port_skill.SOURCE, "workforce", "agents")
# Per agent, the phrases that are false on this host and what is true instead. The advisor was a
# stronger model; one model is inherited here (tracker Q3), so what it brings is a fresh context.
GENERIC = {
    "workforce-advisor": [
        ("Second opinion from the strongest model in the pool, read-only.",
         "Second opinion from a reader in a fresh context, read-only."),
    ],
    "workforce-coder": [],
    "workforce-designer": [],
    "workforce-lead": [
        ("2. Give each part to the agent whose description fits.",
         "2. Give each part to the agent whose description fits, with the `subagent`\n   tool."),
        ("6. If you hold no tool for spawning agents, do the parts",
         "6. If you have no `subagent` tool, do the parts"),
    ],
    "workforce-worker": [],
    "workforce-writer": [],
}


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


def rule(action, effect):
    return ["  - action: %s" % action, "    resource: \"*\"", "    effect: %s" % effect]


def only(actions):
    """Deny everything, then allow these: the enforced form of a `tools:` list."""
    lines = rule('"*"', "deny")
    for action in actions:
        lines += rule(action, "allow")
    return lines


def generic_rules(name, fields):
    tools = [tool.strip().lower() for tool in fields.get("tools", "").split(",") if tool.strip()]
    if tools:
        return only(tools)
    return rule("subagent", "allow" if name == "workforce-lead" else "deny")


def convert(name, text, permissions):
    fields, body = frontmatter(text)
    description = fields.get("description", "").strip().strip('"')
    persona = fields.get("persona", "").strip().strip('"')
    if ": " in description:
        # Unquoted, a colon and a space start a nested map and the frontmatter does not parse.
        description = '"%s"' % description

    lines = ["---", "description: %s" % description, "mode: subagent", "permissions:"]
    lines += permissions
    lines += ["---", ""]
    if persona:
        lines.append("> *%s*" % persona)
        lines.append("")
    lines.append(body.rstrip() + "\n")
    write(os.path.join(DEST, name + ".md"), "\n".join(lines))


def retarget(name, text):
    for old, new in GENERIC[name]:
        if text.count(old) != 1:
            raise ValueError("%s: the source no longer says %r" % (name, old))
        text = text.replace(old, new)
    return port_skill.rewrite(text)


def main():
    for name in AGENTS:
        src = os.path.join(SKILLS, name, "AGENT.md")
        if not os.path.exists(src):
            sys.stderr.write("missing: %s\n" % src)
            return 2
        convert(name, read(src), only(READ_ONLY))
        print("wrote owf/agents/%s.md" % name)
    for name in sorted(GENERIC):
        src = os.path.join(GENERIC_SOURCE, name, "AGENT.md")
        if not os.path.exists(src):
            sys.stderr.write("missing: %s\n" % src)
            return 2
        text = read(src)
        convert(name, retarget(name, text), generic_rules(name, frontmatter(text)[0]))
        print("wrote owf/agents/%s.md" % name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
