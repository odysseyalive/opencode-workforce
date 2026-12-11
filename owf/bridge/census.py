#!/usr/bin/env python3
"""census — enumerate what a Claude Code project has, without touching it.

Every read is a read. If this module ever grows a write, the bridge's guarantee is gone.
"""

import json
import os
import re

AGENTS = os.path.join(".claude", "agents")
COMMANDS = os.path.join(".claude", "commands")
SKILLS = os.path.join(".claude", "skills")
SETTINGS = os.path.join(".claude", "settings.json")


def parse_frontmatter(text):
    """The Claude agent/command frontmatter, parsed without a YAML dependency.

    Only the shape those files actually use: `key: value` lines, quoted or not. A nested list is
    returned as a marker so the caller reports it instead of silently dropping it.
    """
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
            fields.setdefault("_nested", []).append(line.strip())
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        fields[key.strip()] = value
    return fields


def body_after_frontmatter(text):
    if not text.startswith("---\n"):
        return text
    end = text.find("\n---\n", 4)
    return text[end + 5:] if end >= 0 else text


def read(path):
    with open(path, "r") as handle:
        return handle.read()


def markdown_files(root):
    base = os.path.join(root, AGENTS)
    found = []
    if not os.path.isdir(base):
        return found
    for current, _, files in os.walk(base):
        for name in sorted(files):
            if name.endswith(".md"):
                full = os.path.join(current, name)
                found.append((os.path.relpath(full, base), full))
    return found


def command_files(root):
    base = os.path.join(root, COMMANDS)
    found = []
    if not os.path.isdir(base):
        return found
    for current, _, files in os.walk(base):
        for name in sorted(files):
            if name.endswith(".md"):
                full = os.path.join(current, name)
                found.append((os.path.relpath(full, base), full))
    return found


def skill_ids(root):
    base = os.path.join(root, SKILLS)
    ids = []
    if not os.path.isdir(base):
        return ids
    for name in sorted(os.listdir(base)):
        if os.path.isfile(os.path.join(base, name, "SKILL.md")):
            ids.append(name)
    return ids


def settings(root):
    path = os.path.join(root, SETTINGS)
    if not os.path.isfile(path):
        return {"present": False, "hooks": [], "permissions": {}, "path": path}
    try:
        data = json.loads(read(path))
    except ValueError as exc:
        return {"present": True, "error": str(exc), "hooks": [], "permissions": {},
                "path": path}
    hooks = sorted((data.get("hooks") or {}).keys())
    return {
        "present": True,
        "hooks": hooks,
        "hook_count": sum(len(v) for v in (data.get("hooks") or {}).values()
                          if isinstance(v, list)),
        "permissions": data.get("permissions") or {},
        "output_style": data.get("outputStyle"),
        "path": path,
    }


def census(root):
    root = os.path.abspath(root)
    agents = []
    for rel, full in markdown_files(root):
        fields = parse_frontmatter(read(full))
        agents.append({
            "file": rel,
            "name": fields.get("name") or os.path.splitext(os.path.basename(rel))[0],
            "description": fields.get("description", ""),
            "tools": fields.get("tools", ""),
            "disallowed": fields.get("disallowedTools", ""),
            "model": fields.get("model", ""),
            "path": full,
            "fields": fields,
        })
    commands = []
    for rel, full in command_files(root):
        fields = parse_frontmatter(read(full))
        commands.append({
            "file": rel,
            "name": os.path.splitext(os.path.basename(rel))[0],
            "description": fields.get("description", ""),
            "agent": fields.get("agent", ""),
            "allowed_tools": fields.get("allowed-tools", ""),
            "model": fields.get("model", ""),
            "body": body_after_frontmatter(read(full)),
            "path": full,
        })
    return {
        "root": root,
        "agents": agents,
        "commands": commands,
        "skills": skill_ids(root),
        "settings": settings(root),
        "claude_md": os.path.isfile(os.path.join(root, "CLAUDE.md")),
        "agents_md": os.path.isfile(os.path.join(root, "AGENTS.md")),
        "mcp_json": os.path.isfile(os.path.join(root, ".mcp.json")),
        "settings_local": os.path.isfile(os.path.join(root, ".claude", "settings.local.json")),
    }
