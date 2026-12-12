#!/usr/bin/env python3
"""convert — write `.opencode/` files from a census. The only module here that writes.

Three rules, all structural:

  1. every destination is inside `<root>/.opencode/`; a path that escapes is refused
  2. nothing is overwritten unless the ownership record says this project wrote it AND its bytes
     still match the record. A hand edit is a conflict to report, never a file to replace
  3. a value that cannot be mapped is reported, never guessed. A model ID, a tool name, and a
     permission string all take this route

Skills are the fourth converter and the one that copies a tree rather than rendering a file. Each
file inside `.claude/skills/<id>/` is written to the same relative path under
`.opencode/skills/<id>/`, and each one is its own ownership-record row, so a hand edit anywhere in
a skill is a conflict rather than a silent overwrite.
"""

import hashlib
import json
import os

RECORD = os.path.join(".opencode", "workforce", "bridge.json")

TOOL_ACTIONS = {
    "Read": "read",
    "Write": "write",
    "Edit": "edit",
    "MultiEdit": "edit",
    "Grep": "grep",
    "Glob": "glob",
    "Bash": "shell",
    "WebFetch": "webfetch",
    "WebSearch": "websearch",
    "Task": "subagent",
    "Agent": "subagent",
    "AskUserQuestion": "question",
    "Skill": "skill",
}

def sha_bytes(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def sha_file(path):
    with open(path, "rb") as handle:
        return sha_bytes(handle.read())


def load_record(root):
    path = os.path.join(root, RECORD)
    if not os.path.isfile(path):
        return {"version": 1, "generated": {}}
    try:
        with open(path) as handle:
            data = json.load(handle)
    except ValueError:
        return {"version": 1, "generated": {}, "unreadable": True}
    data.setdefault("generated", {})
    return data


def save_record(root, record):
    path = os.path.join(root, RECORD)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as handle:
        json.dump(record, handle, indent=2, sort_keys=True)
        handle.write("\n")


def inside_open_code(root, rel):
    """True when rel resolves inside <root>/.opencode. The bridge has no other write target."""
    full = os.path.normpath(os.path.join(root, rel))
    base = os.path.normpath(os.path.join(root, ".opencode"))
    return full == base or full.startswith(base + os.sep)


def write_generated(root, rel, content, record, warnings, dry=False):
    """Write one generated file, honouring the ownership record.

    Returns 'written' | 'same' | 'conflict', or 'would write' when dry is set (every check still
    runs, nothing is written). `content` is text or bytes; a skill file that is not UTF-8 is
    copied byte for byte rather than skipped.
    """
    if not inside_open_code(root, rel):
        warnings.append("refused %s: outside .opencode/" % rel)
        return "conflict"
    data = content.encode("utf-8") if isinstance(content, str) else content
    full = os.path.join(root, rel)
    new_hash = sha_bytes(data)
    entry = record["generated"].get(rel)
    if os.path.exists(full):
        current = sha_file(full)
        if entry is None:
            warnings.append("conflict %s: exists and this bridge did not write it" % rel)
            return "conflict"
        if current != entry.get("sha256"):
            warnings.append("conflict %s: edited since the bridge wrote it" % rel)
            return "conflict"
        if current == new_hash:
            entry.update({"sha256": new_hash})
            return "same"
    if dry:
        return "would write"
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "wb") as handle:
        handle.write(data)
    record["generated"][rel] = dict(entry or {}, sha256=new_hash)
    return "written"


# ── agents ───────────────────────────────────────────────────────────────────────────────────

def permissions_for(agent, warnings):
    tools = [t.strip() for t in agent["tools"].split(",") if t.strip()]
    disallowed = [t.strip() for t in agent["disallowed"].split(",") if t.strip()]
    rules = [{"action": "*", "resource": "*", "effect": "deny"}]
    allowed = []
    if tools:
        for tool in tools:
            action = TOOL_ACTIONS.get(tool)
            if not action:
                warnings.append("%s: tool %r has no OpenCode action; not granted"
                                % (agent["file"], tool))
                continue
            if action not in allowed:
                allowed.append(action)
    else:
        # Fidelity beats caution here. In Claude Code, an absent `tools:` means the agent inherits
        # every tool; converting that to read-only silently cripples an author or a fixer, and the
        # user would find out only when the agent could not do its job. Emit no rules at all, which
        # is the same inherit-everything shape, and say so.
        warnings.append("%s: no tools field; inheriting all tools, as Claude did — review"
                        % agent["file"])
        return []
    for action in allowed:
        rules.append({"action": action, "resource": "*", "effect": "allow"})
    for tool in disallowed:
        action = TOOL_ACTIONS.get(tool)
        if not action:
            warnings.append("%s: disallowedTools %r has no OpenCode action; not denied"
                            % (agent["file"], tool))
            continue
        if action not in ("subagent",):
            # A denied read would make the agent useless; say so rather than ship it.
            warnings.append("%s: disallowing %r is not expressible here; report it"
                            % (agent["file"], tool))
            continue
        rules.append({"action": action, "resource": "*", "effect": "deny"})
    return rules


def render_agent(agent, warnings):
    if agent["model"]:
        warnings.append("%s: model %r dropped — one model is inherited (Q3)"
                        % (agent["file"], agent["model"]))
    description = agent["description"] or ("Ported from .claude/agents/%s" % agent["file"])
    rules = permissions_for(agent, warnings)
    lines = ["---", "description: %s" % description, "mode: subagent"]
    if rules:
        lines.append("permissions:")
        for rule in rules:
            lines.append("  - action: %s" % json.dumps(rule["action"]))
            lines.append("    resource: %s" % json.dumps(rule["resource"]))
            lines.append("    effect: %s" % rule["effect"])
    lines.append("---")
    lines.append("")
    body = agent.get("body", "").strip("\n")
    lines.append(body if body else "# %s" % agent["name"])
    lines.append("")
    return "\n".join(lines)


def convert_agents(root, data, record, warnings, results, dry=False):
    for agent in data["agents"]:
        rel = os.path.join(".opencode", "agents", (agent["name"] or "agent") + ".md")
        outcome = write_generated(root, rel, render_agent(agent, warnings), record, warnings, dry)
        results["agents"].append((agent["file"], rel.replace(os.sep, "/"), outcome))


# ── commands ─────────────────────────────────────────────────────────────────────────────────

def render_command(command, warnings):
    if command["model"]:
        warnings.append("%s: model %r dropped — one model is inherited (Q3)"
                        % (command["file"], command["model"]))
    if command["allowed_tools"]:
        warnings.append("%s: allowed-tools %r dropped — OpenCode does not read it"
                        % (command["file"], command["allowed_tools"]))
    lines = ["---"]
    lines.append("description: %s"
                 % (command["description"] or "Ported from .claude/commands/%s" % command["file"]))
    if command["agent"]:
        lines.append("agent: %s" % command["agent"])
    lines.append("---")
    lines.append("")
    lines.append(command["body"].strip("\n"))
    lines.append("")
    return "\n".join(lines)


def convert_commands(root, data, record, warnings, results, dry=False):
    for command in data["commands"]:
        name = command["name"]
        if os.sep in command["file"]:
            flat = command["file"][:-3].replace(os.sep, "-").replace("/", "-")
            warnings.append("%s: nested command flattened to %r" % (command["file"], flat))
            name = flat
        rel = os.path.join(".opencode", "commands", name + ".md")
        outcome = write_generated(root, rel, render_command(command, warnings), record, warnings, dry)
        results["commands"].append((command["file"], rel.replace(os.sep, "/"), outcome))


# ── skills ───────────────────────────────────────────────────────────────────────────────────

SKILLS = os.path.join(".claude", "skills")

# A copied skill is a tree of files, and any of them may reach back into Claude's own layout: a
# helper script that runs `~/.claude/workforce/bin/...`, a reference page that tells the reader to
# edit `.claude/skills/...`. The bridge copies the bytes and reports the path; rewriting someone's
# script into a shape it was never tested in would trade a visible gap for a hidden one.
CLAUDE_PATHS = (
    ("~/.claude", "Claude's home directory"),
    ("$HOME/.claude", "Claude's home directory"),
    (".claude/", "a Claude path"),
    (".claude\\", "a Claude path"),
    ("CLAUDE.md", "Claude's instruction file"),
)


def claude_references(text):
    """(line number, what it names, the line) for each line that reaches into Claude's layout."""
    hits = []
    for number, line in enumerate(text.splitlines(), 1):
        for marker, label in CLAUDE_PATHS:
            if marker in line:
                hits.append((number, label, line.strip()))
                break
    return hits


def skill_files(root, skill):
    """Every file inside one skill directory, relative to it, in a stable order."""
    base = os.path.join(root, SKILLS, skill)
    found = []
    for current, dirs, files in os.walk(base):
        dirs.sort()
        for name in sorted(files):
            full = os.path.join(current, name)
            found.append(os.path.relpath(full, base))
    return found


def skill_outcome(outcomes):
    """One word for a whole skill tree, so the report has one row per skill."""
    for state in ("conflict", "would write", "written"):
        if state in outcomes:
            return state
    return "same"


def convert_skills(root, data, record, warnings, results, dry=False):
    for skill in data["skills"]:
        outcomes = []
        for rel_inside in skill_files(root, skill):
            source = os.path.join(root, SKILLS, skill, rel_inside)
            rel = os.path.join(".opencode", "skills", skill, rel_inside)
            with open(source, "rb") as handle:
                content = handle.read()
            try:
                text = content.decode("utf-8")
            except UnicodeDecodeError:
                text = None
            if text is not None:
                for number, label, line in claude_references(text):
                    warnings.append("%s:%d names %s, copied unchanged — check it at runtime: %s"
                                    % (os.path.join(SKILLS, skill, rel_inside).replace(os.sep, "/"),
                                       number, label, line))
            outcome = write_generated(root, rel, content, record, warnings, dry)
            outcomes.append(outcome)
            if outcome == "written" and not dry:
                # A helper script that lost its executable bit would be a silent behaviour change.
                mode = os.stat(source).st_mode
                if mode & 0o111:
                    os.chmod(os.path.join(root, rel), mode)
        if outcomes:
            results["skills"].append(
                (skill, os.path.join(".opencode", "skills", skill).replace(os.sep, "/"),
                 skill_outcome(outcomes)))


# ── policy ───────────────────────────────────────────────────────────────────────────────────

def parse_permission_string(value, warnings):
    """`Bash(npm test:*)` -> ('shell', 'npm test'). Unknown shapes are reported, not guessed."""
    value = value.strip()
    if "(" not in value:
        return TOOL_ACTIONS.get(value), "*"
    tool, _, rest = value.partition("(")
    spec = rest.rsplit(")", 1)[0].strip()
    action = TOOL_ACTIONS.get(tool.strip())
    if not action:
        return None, spec
    if spec.endswith(":*"):
        spec = spec[:-2]
    if spec.startswith("domain:"):
        spec = spec[len("domain:"):]
    return action, spec or "*"


def build_policy(root, data, warnings):
    perms = data["settings"].get("permissions") or {}
    rules = []
    for effect, key in (("allow", "allow"), ("deny", "deny")):
        for entry in perms.get(key) or []:
            action, resource = parse_permission_string(entry, warnings)
            if not action:
                warnings.append("settings.json permission %r has no OpenCode action; skipped"
                                % entry)
                continue
            rules.append({"action": action, "resource": resource, "effect": effect})

    policy = {}
    existing = os.path.join(root, ".opencode", "opencode.json")
    if os.path.isfile(existing):
        try:
            with open(existing) as handle:
                policy = json.load(handle)
        except ValueError:
            warnings.append(".opencode/opencode.json exists but is not JSON; not merged")
            policy = {}
    policy.setdefault("$schema", "https://opencode.ai/config.json")
    if rules:
        merged = list(policy.get("permissions") or [])
        for rule in rules:
            if rule not in merged:
                merged.append(rule)
        policy["permissions"] = merged
    # N3: a project that already has AGENTS.md would shadow CLAUDE.md. Load the Claude file
    # explicitly instead of writing a competing AGENTS.md.
    if data["agents_md"] and data["claude_md"]:
        instructions = list(policy.get("instructions") or [])
        if "CLAUDE.md" not in instructions:
            instructions.append("CLAUDE.md")
        policy["instructions"] = instructions
    return policy


def convert_policy(root, data, record, warnings, results, dry=False):
    policy = build_policy(root, data, warnings)
    if not policy.get("permissions") and not policy.get("instructions"):
        results["policy"] = "nothing to write"
        return
    rel = os.path.join(".opencode", "opencode.json")
    content = json.dumps(policy, indent=2, sort_keys=True) + "\n"
    outcome = write_generated(root, rel, content, record, warnings, dry)
    results["policy"] = "%s %s" % (rel.replace(os.sep, "/"), outcome)


# ── hooks the bridge cannot carry ────────────────────────────────────────────────────────────

HOOK_EQUIVALENTS = {
    "PreToolUse": "a permission hook (plugin)",
    "PostToolUse": "a tool hook (plugin)",
    "UserPromptSubmit": "a session prompt hook (plugin)",
    "SessionStart": "a session event subscriber (plugin)",
    "Stop": "no equivalent; the nearest is a synthetic continuation on idle (unmeasured)",
    "SubagentStop": "no equivalent",
    "PreCompact": "a compaction hook (plugin)",
    "Notification": "no equivalent",
}


def hook_gaps(data):
    gaps = []
    for event in data["settings"].get("hooks") or []:
        gaps.append((event, HOOK_EQUIVALENTS.get(event, "unknown event; report it")))
    return gaps
