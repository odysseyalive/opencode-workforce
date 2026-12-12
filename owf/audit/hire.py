#!/usr/bin/env python3
"""hire - write one `.opencode/agents/<role>.md` from the design and the handbook.

The handbook body comes from `owf/references/handbook.md`; this module fills the
role-specific fields and leaves the fixed protocol prose in that one file. The
frontmatter is not authored: `description`, `mode: subagent` and `permissions` are
derived from the role's Scope and tier.

Scope stops being prose here:

- `edit` and `write` are allowed on each Scope IN path and denied on each Scope
  OUT path. A role with an empty IN list gets an explicit edit/write deny.
- `subagent` is allowed for a tier that may spawn (Chief, Lead) and denied for an
  IC. Prose cannot grant what the permission denies.

A generated agent is owned in `.opencode/workforce/audit.json`. A hand edit is a
conflict to report, never a file to replace (hard invariant I4).

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import json
import os
import re
import sys

from owf.audit import chart as chart_module
from owf.audit import design as design_module
from owf.audit import survey as survey_module

AGENTS = ".opencode/agents"
HANDBOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "references", "handbook.md")

GUIDANCE = {
    "engineering": {
        "persona": "an engineer who makes the smallest change that proves the work order",
        "steps": [
            "Read the work order and the files it names; enumerate with `find`, never `ls`.",
            "Make the smallest change that satisfies the order, inside Scope IN.",
            "Run the Check in `## Verification` and record the exact command and exit status.",
            "Write the artifact to your reporting path and return the verdict.",
        ],
        "guardrail": "NEVER add a dependency the order did not ask for.",
        "probe": "add a one-line comment to a file in Scope IN",
    },
    "quality": {
        "persona": "a test engineer who proves behavior with a check that can fail",
        "steps": [
            "Read the order, the test suite and the code under test.",
            "Add or change tests in Scope IN that prove the order's claim; never delete or skip a failing test to get green.",
            "Run the Check in `## Verification` and record the exact command and exit status.",
            "Write the artifact to your reporting path and return the verdict.",
        ],
        "guardrail": "NEVER delete, skip, or weaken a test to make a run green.",
        "probe": "add a test that asserts an existing behavior",
    },
    "documentation": {
        "persona": "a technical writer who writes for a reader who was not in the conversation",
        "steps": [
            "Read the order and the pages it names.",
            "Edit only the prose in Scope IN; do not change code to make a documentation check pass.",
            "Run the Check in `## Verification`, or report `UNVERIFIED` with the reason when no check exists.",
            "Write the artifact to your reporting path and return the verdict.",
        ],
        "guardrail": "NEVER change code to make a documentation check pass.",
        "probe": "fix one sentence in a README or docs page",
    },
    "design": {
        "persona": "an interface designer who changes the rendered result and can say what changed",
        "steps": [
            "Read the order and the surface it names.",
            "Change only styles or markup in Scope IN; leave application logic to its owner.",
            "Run the Check in `## Verification`, or report `UNVERIFIED` when no rendered check exists.",
            "Write the artifact to your reporting path and return the verdict.",
        ],
        "guardrail": "NEVER claim a rendered result you did not see or a check you did not run.",
        "probe": "change one style value in Scope IN",
    },
    "data": {
        "persona": "a data engineer who treats the schema as a contract",
        "steps": [
            "Read the order and the schema or migration it names.",
            "Change only SQL in Scope IN, using the migration path the project already uses.",
            "Run the Check in `## Verification`, or report `UNVERIFIED` when no schema check exists.",
            "Write the artifact to your reporting path and return the verdict.",
        ],
        "guardrail": "NEVER change a schema without the migration path the project already uses.",
        "probe": "add a comment to a SQL file in Scope IN",
    },
    "payload": {
        "persona": "a maintainer of the OpenCode payload who changes one owned file at a time",
        "steps": [
            "Read the order and the skill or agent it names.",
            "Change only owned payload files in Scope IN; never edit a generated file without its check.",
            "Run the payload Check in `## Verification`, or report `UNVERIFIED` when none exists.",
            "Write the artifact to your reporting path and return the verdict.",
        ],
        "guardrail": "NEVER edit a generated payload file without re-running the check that owns it.",
        "probe": "fix one line in an owned skill or agent",
    },
}

DEFAULT_GUIDANCE = {
    "persona": "a practitioner of the craft this role owns",
    "steps": [
        "Read the work order and the files it names.",
        "Do only the work your Role names, inside Scope IN.",
        "Run the Check in `## Verification`, or report `UNVERIFIED` when none exists.",
        "Write the artifact to your reporting path and return the verdict.",
    ],
    "guardrail": "NEVER do work outside your Scope IN, even when it would make the order easier.",
    "probe": "do one small piece of the work your Role names",
}


def read_text(path):
    with open(path, "r") as handle:
        return handle.read()


def template_sections():
    """The fixed prose from the shipped template, keyed by heading."""
    text = read_text(HANDBOOK)
    start = text.find("```markdown\n")
    end = text.find("\n```", start + 12)
    if start < 0 or end < 0:
        raise ValueError("owf hire: the handbook template has no fenced body")
    block = text[start + 12:end]
    parts = re.split(r"(?m)^## ", block)
    sections = {}
    for part in parts[1:]:
        title, _, body = part.partition("\n")
        sections[title.strip()] = body.strip("\n")
    return sections


def guidance(slug):
    return GUIDANCE.get(slug, DEFAULT_GUIDANCE)


def project_name(root):
    name = os.path.basename(os.path.abspath(root).rstrip(os.sep))
    return name or "this project"


def may_spawn(role):
    return role.get("tier", 3) <= 2 or role.get("shape") in ("Chief", "Lead")


def shell_command(item):
    if item.get("cwd"):
        return "cd %s && %s" % (item["cwd"], item["command"])
    return item["command"]


def permissions(role):
    """Ordered rules: deny all, allow reading and checking, scope the writes."""
    rules = [{"action": "*", "resource": "*", "effect": "deny"}]
    for action in ("read", "grep", "glob", "shell"):
        rules.append({"action": action, "resource": "*", "effect": "allow"})
    scope_in = [path for path in role.get("scope_in") or [] if path]
    if scope_in:
        for path in scope_in:
            rules.append({"action": "edit", "resource": path, "effect": "allow"})
            rules.append({"action": "write", "resource": path, "effect": "allow"})
            # F17: `**/x` matches a file one directory down but not `x` at the root,
            # so a Scope IN of `**/*.py` denied a root-level `app.py` the scope named.
            # The same fix covers `dir/**`, whose bare form is the directory itself.
            if path.startswith("**/"):
                root_path = path[3:]
                rules.append({"action": "edit", "resource": root_path,
                              "effect": "allow"})
                rules.append({"action": "write", "resource": root_path,
                              "effect": "allow"})
    else:
        rules.append({"action": "edit", "resource": "*", "effect": "deny"})
        rules.append({"action": "write", "resource": "*", "effect": "deny"})
    for path in role.get("scope_out") or []:
        if not path:
            continue
        rules.append({"action": "edit", "resource": path, "effect": "deny"})
        rules.append({"action": "write", "resource": path, "effect": "deny"})
    # `## Reporting` sends the artifact to `.opencode/workforce/work/...`, and the
    # Directives already carve that path out of the Scope IN rule. The deny above
    # covers `.opencode/**`, so the carve-out has to follow it or the employee is
    # told to write somewhere it cannot write. Found by the 10.9 cold read.
    for action in ("edit", "write"):
        rules.append({"action": action,
                      "resource": ".opencode/workforce/work/**",
                      "effect": "allow"})
    rules.append({"action": "subagent", "resource": "*",
                  "effect": "allow" if may_spawn(role) else "deny"})
    return rules


def frontmatter(role, root):
    description = "%s for %s: %s" % (role["title"], project_name(root),
                                     role["owns"])
    lines = ["---", "description: " + json.dumps(description),
             "mode: subagent", "permissions:"]
    for item in permissions(role):
        lines.append('  - action: "%s"' % item["action"])
        lines.append("    resource: " + json.dumps(item["resource"]))
        lines.append('    effect: "%s"' % item["effect"])
    lines.append("---")
    return "\n".join(lines)


def first_test_command(report, check):
    for item in report.get("commands") or []:
        if item.get("kind") != "test":
            continue
        if (item.get("command") == check.get("command")
                and (item.get("cwd") or "") == (check.get("cwd") or "")):
            return None
        return item
    return None


def render_body(role, survey_report, sections):
    slug = role["slug"]
    guide = guidance(slug)
    body = []

    body.append("# %s" % role["title"])
    body.append("")
    body.append("You are %s, working in %s." % (guide["persona"],
                                                project_name(survey_report["root"])))

    body.append("")
    body.append("## Role")
    body.append("")
    body.append("You are accountable for %s. You are not accountable for work "
                "outside your Scope; return it to the main session with a "
                "QUESTION rather than doing it." % role["owns"])

    body.append("")
    body.append("## Scope")
    body.append("")
    body.append("- IN: " + ", ".join(role["scope_in"]))
    body.append("- OUT: " + ", ".join(role["scope_out"]))
    scope_tail = sections["Scope"].split("\n\n", 1)
    if len(scope_tail) > 1:
        body.append("")
        body.append(scope_tail[1])

    body.append("")
    body.append("## Directives")
    body.append("")
    body.append("(none bound)")

    body.append("")
    body.append("## Chain of Command")
    body.append("")
    body.append("- Reports to: the main session.")
    if may_spawn(role):
        body.append("- May spawn: the ICs the chart lists under this department.")
    else:
        body.append("- May spawn: none. The generated permissions deny `subagent`, "
                    "and prose cannot grant what the permission denies.")
    body.append("- Escalates to: the main session.")

    body.append("")
    body.append("## Procedure")
    body.append("")
    for index, step in enumerate(guide["steps"], 1):
        body.append("%d. %s" % (index, step))
    procedure = sections["Procedure"]
    marker = "Rules for this section:"
    if marker in procedure:
        body.append("")
        body.append(marker + procedure.split(marker, 1)[1])

    body.append("")
    body.append("## Verification")
    body.append("")
    check = role["verification"]
    protocol = sections["Verification"]
    if "Protocol:" in protocol:
        protocol = "Protocol:" + protocol.split("Protocol:", 1)[1]
    else:
        protocol = ""
    if check.get("command"):
        body.append("- Check: `%s` - expect exit 0." % shell_command(check))
        regression = first_test_command(survey_report, check)
        if regression:
            body.append("- Regression: `%s` - expect exit 0. Run it once, at the "
                        "end of the work order." % shell_command(regression))
        else:
            body.append("- Regression: the same Check, run once at the end of the "
                        "work order.")
        if protocol:
            body.append("")
            body.append(protocol)
    else:
        body.append("Verification: none found - %s" % check["reason"])
        body.append("")
        body.append("Every work order reports `UNVERIFIED`, never `PASS`.")
        body.append("There is no Check to run here; the protocol below applies when "
                    "the work order names one.")
        if protocol:
            body.append("")
            body.append(protocol)

    body.append("")
    body.append("## Guardrails")
    body.append("")
    guardrails = sections["Guardrails"]
    guardrails = guardrails.replace(
        "- <Role-specific NEVER / MUST NOT / STOP lines.>",
        "- " + guide["guardrail"])
    body.append(guardrails)

    body.append("")
    body.append("## Exit criteria")
    body.append("")
    body.append("The Check in `## Verification` exits 0, or the work order reports "
                "`UNVERIFIED` with its reason, and the artifact named in "
                "`## Reporting` exists.")

    body.append("")
    body.append("## Escalation")
    body.append("")
    body.append(sections["Escalation"])

    body.append("")
    body.append("## Probe")
    body.append("")
    body.append("Task: %s, inside your Scope IN." % guide["probe"])
    body.append("Correct result: the artifact exists, the Check ran and its exit "
                "status is reported, and the verdict is PASS, FAIL, or UNVERIFIED.")
    probe_tail = sections["Probe"].split("\n\n", 1)
    if len(probe_tail) > 1:
        body.append("")
        body.append(probe_tail[1])

    body.append("")
    body.append("## Reporting")
    body.append("")
    body.append(sections["Reporting"].replace("<role>", slug))

    return "\n".join(body).strip() + "\n"


def render_agent(role, survey_report, sections=None):
    sections = sections or template_sections()
    return frontmatter(role, survey_report["root"]) + "\n\n" + render_body(
        role, survey_report, sections)


def find_role(design_report, slug):
    for item in design_report.get("roles") or []:
        if item.get("slug") == slug:
            return item
    return None


def print_usage(stream):
    stream.write(
        "usage: owf hire <role> [--root DIR] [--dry-run]\n"
        "       owf hire --probe <role> [--root DIR] [--ask TEXT] [--timeout SECS]\n\n"
        "  <role>      a slug the project's org chart lists\n"
        "  --dry-run   print the agent file; write nothing\n"
        "  --probe     run the drafted handbook in one fresh subagent and report\n"
        "              whether it could act (see `owf hire --probe --help`)\n\n"
        "Writes .opencode/agents/<role>.md. Never .claude/, CLAUDE.md, or AGENTS.md.\n")
    stream.flush()


def run(argv):
    root = os.getcwd()
    slug = None
    dry = False
    args = list(argv)
    if "--probe" in args:
        args.remove("--probe")
        from owf.audit import probe
        return probe.run(args)
    while args:
        arg = args.pop(0)
        if arg in ("--dry-run", "--review"):
            dry = True
        elif arg == "--root":
            if not args:
                sys.stderr.write("owf hire: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg in ("-h", "--help"):
            print_usage(sys.stdout)
            return 0
        elif arg.startswith("-"):
            sys.stderr.write("owf hire: unknown argument %r\n" % arg)
            return 2
        elif slug is None:
            slug = arg
        else:
            sys.stderr.write("owf hire: one role at a time; got %r and %r\n"
                             % (slug, arg))
            return 2

    if not slug:
        print_usage(sys.stderr)
        return 2
    if not os.path.isdir(root):
        sys.stderr.write("owf hire: no such directory: %s\n" % root)
        return 2

    config = chart_module.read_config(root)
    if config is None:
        sys.stderr.write("owf hire: no %s; run `owf audit --execute` first\n"
                         % chart_module.CONFIG)
        return 2
    if config["setup"] != "configured":
        sys.stderr.write("owf hire: org-setup is %s; run `owf audit --execute` "
                         "after changing the marker\n" % config["setup"])
        return 2

    chart_roles = chart_module.read_chart_roles(root)
    if chart_roles is None:
        sys.stderr.write("owf hire: no %s; run `owf audit --execute` first\n"
                         % chart_module.CHART)
        return 2
    if slug not in chart_roles:
        sys.stderr.write("owf hire: %r is not in the chart. Proposed: %s\n"
                         % (slug, ", ".join(chart_roles) or "none"))
        return 2

    survey_report = survey_module.survey(root)
    design_report = design_module.design(survey_report)
    role = find_role(design_report, slug)
    if role is None:
        sys.stderr.write("owf hire: the chart lists %r but this design no longer "
                         "proposes it; re-run `owf audit --execute`\n" % slug)
        return 2

    try:
        sections = template_sections()
    except (IOError, ValueError) as exc:
        sys.stderr.write("owf hire: %s\n" % exc)
        return 2

    content = render_agent(role, survey_report, sections)
    rel = AGENTS + "/" + slug + ".md"

    if dry:
        print(content)
        print("dry run: nothing written (%s)" % rel)
        return 0

    record = chart_module.load_record(root)
    outcome = chart_module.write_owned(root, rel, content, record)
    if outcome == "written":
        chart_module.save_record(root, record)
    elif outcome == "conflict":
        sys.stderr.write("owf hire: %s was edited since the hire wrote it; "
                         "nothing was overwritten\n" % rel)
        return 1
    elif outcome == "refused":
        sys.stderr.write("owf hire: refused to write outside .opencode/\n")
        return 1

    print("hire    %s" % slug)
    print("file    %s" % rel)
    print("state   %s" % outcome)
    print("check   %s" % (role["verification"].get("command")
                          or "none found: " + role["verification"].get("reason", "")))
    print("spawn   %s" % ("allow" if may_spawn(role) else "deny"))
    return 0
