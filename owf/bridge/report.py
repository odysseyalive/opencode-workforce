#!/usr/bin/env python3
"""report — say what the bridge found, what it wrote, and what it cannot carry.

The report is the product as much as the generated files are. A project owner has to know which
Claude hooks stop working, which skills were copied into `.opencode/skills` and which of their
files still name a Claude path, and whether `AGENTS.md` shadows `CLAUDE.md` in this tree.
"""


def render(data, results, warnings, mode):
    lines = []
    lines.append("# Bridge report — %s" % data["root"])
    lines.append("")
    lines.append("Mode: **%s**. Files are written only under `.opencode/`; nothing under "
                 "`.claude/` and no `CLAUDE.md` or `AGENTS.md` is read for write." % mode)
    lines.append("")

    lines.append("## Found")
    lines.append("")
    lines.append("| Surface | Count |")
    lines.append("|---|---|")
    lines.append("| `.claude/agents` | %d |" % len(data["agents"]))
    lines.append("| `.claude/commands` | %d |" % len(data["commands"]))
    lines.append("| `.claude/skills` | %d |" % len(data["skills"]))
    lines.append("| `settings.json` hooks | %d event(s) |" % len(data["settings"].get("hooks") or []))
    lines.append("| `CLAUDE.md` | %s |" % ("present" if data["claude_md"] else "absent"))
    lines.append("| `AGENTS.md` | %s |" % ("present" if data["agents_md"] else "absent"))
    lines.append("| `.mcp.json` | %s |" % ("present" if data["mcp_json"] else "absent"))
    lines.append("")

    if results["agents"]:
        lines.append("## Agents")
        lines.append("")
        lines.append("| from | to | outcome |")
        lines.append("|---|---|---|")
        for src, dst, outcome in results["agents"]:
            lines.append("| `%s` | `%s` | %s |" % (src, dst, outcome))
        lines.append("")

    if results["commands"]:
        lines.append("## Commands")
        lines.append("")
        lines.append("| from | to | outcome |")
        lines.append("|---|---|---|")
        for src, dst, outcome in results["commands"]:
            lines.append("| `%s` | `%s` | %s |" % (src, dst, outcome))
        lines.append("")

    lines.append("## Skills")
    lines.append("")
    if results["skills"]:
        lines.append("| from | to | outcome |")
        lines.append("|---|---|---|")
        for src, dst, outcome in results["skills"]:
            lines.append("| `.claude/skills/%s` | `%s` | %s |" % (src, dst, outcome))
        lines.append("")
        lines.append("Each skill is copied file by file rather than linked, and every copied file "
                     "is its own row in the ownership record, so a hand edit inside a skill is a "
                     "conflict like any other generated file.")
        lines.append("")
        lines.append("OpenCode reads `.claude/skills` directly only while Claude compatibility "
                     "discovery is on (platform fact F21). An install that sets "
                     "`OPENCODE_DISABLE_CLAUDE_CODE=1` (F39, § Living beside Claude Code N5) turns "
                     "that off, and then this copy under `.opencode/skills` is the one that is "
                     "read. With discovery on, both locations hold the skill and the host's "
                     "search order decides which copy answers; F21 records discovery, not "
                     "precedence.")
    else:
        lines.append("None found in `.claude/skills`.")
    lines.append("")

    if results.get("policy"):
        lines.append("## Policy")
        lines.append("")
        lines.append("`%s`" % results["policy"])
        lines.append("")
        if data["agents_md"] and data["claude_md"]:
            lines.append("This tree has both `AGENTS.md` and `CLAUDE.md`. OpenCode would read only "
                         "`AGENTS.md`, so the policy adds `\"instructions\": [\"CLAUDE.md\"]` and "
                         "both load. Neither file was edited.")
            lines.append("")

    lines.append("## Claude hooks and what happens to them")
    lines.append("")
    from owf.bridge.convert import HOOK_EQUIVALENTS
    gaps = [(event, HOOK_EQUIVALENTS.get(event, "unknown event; report it"))
            for event in data["settings"].get("hooks") or []]
    if gaps:
        lines.append("| Event | Here |")
        lines.append("|---|---|")
        for event, note in gaps:
            lines.append("| `%s` | %s |" % (event, note))
        lines.append("")
        lines.append("The plugin that supplies the equivalents is Stage 5–8 of "
                     "`plan/opencode-workforce.md`; until it ships, a hook in this list does "
                     "nothing under OpenCode. That is reported rather than hidden.")
    else:
        lines.append("None configured in `settings.json`.")
    lines.append("")

    if data["settings"].get("output_style"):
        lines.append("`outputStyle: %s` has no OpenCode equivalent; the style is not carried."
                     % data["settings"]["output_style"])
        lines.append("")

    lines.append("## Warnings")
    lines.append("")
    if warnings:
        for warning in warnings:
            lines.append("- %s" % warning)
    else:
        lines.append("None.")
    lines.append("")
    return "\n".join(lines)
