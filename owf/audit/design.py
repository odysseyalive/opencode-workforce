#!/usr/bin/env python3
"""design - propose an org from the survey, and name every check it will run.

This is the port of the upstream audit's Step 2 judgment
(`workforce/references/procedures/audit/step-2-design.md`,
`workforce/references/org-design.md`) reduced to the facts the survey measures.
It runs no model and spawns no panel: it reads the survey dict and returns the
same shape every time for the same project.

The rules it keeps:

- A role is proposed only for work with a distinct output, a distinct notion of
  done and a distinct way of being wrong. A different directory is not a
  department; a different check is (`org-design.md:124-138`).
- Every role names the literal command its `## Verification` will run, quoted
  from a manifest the project declares. When no check exists, the role says
  `Verification: none found` and gives the reason. It never invents a plausible
  command; the upstream learned that by shipping "Review the output for quality"
  as a check (`step-2-design.md:84-95`).
- Hire the smallest company that can do the work. The plan's 3 to 8 is a bound,
  not a quota: a project that supports one role gets one, and the report says
  why, because an org proposed from guesswork is worse than a small one proposed
  from facts (`org-design.md:52-54`, `:146-165`).
- Deterministic work is a Mechanic, not an employee. Test, build, lint and
  typecheck commands are listed in the chart's Mechanicals table; a role's
  Verification may run one, but a command alone is never hired as a person
  (`owf/data/org-config.md` § Role shapes).

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.

Usage:
  python3 -m owf.audit.design [--root DIR] [--json]
"""

import json
import os
import sys

from owf.audit import survey as survey_module

MIN_ROLES = 3
MAX_ROLES = 8

STYLE_EXTENSIONS = ("html", "htm", "css", "scss", "sass", "less")
DATA_EXTENSIONS = ("sql",)
TEST_DIR_NAMES = ("tests", "test", "spec", "__tests__")
TEST_FILE_GLOBS = ("**/*.test.*", "**/*_test.*", "**/test_*.py", "**/*.spec.*")
GLOBAL_OUT = (".claude/**", "CLAUDE.md", "AGENTS.md")
PAYLOAD_AREAS = (".opencode", ".claude", ".agents")
DOC_AREAS = ("docs", "doc", "documentation")
UI_AREAS = ("src", "app", "web", "public", "ui", "components", "pages",
            "styles", "assets", "static", "frontend", "client")

KIND_ORDER = ("test", "build", "lint", "typecheck")


def is_work_area(name):
    """A directory whose files are the project's own work, not tests, docs or payload."""
    if name == ".":
        return True
    if name in TEST_DIR_NAMES or name in DOC_AREAS:
        return False
    if name in PAYLOAD_AREAS:
        return False
    return True


def work_dirs(item):
    return [entry for entry in item.get("dirs") or []
            if is_work_area(entry["path"])]


def files_word(count):
    return "%s file(s)" % format(count, ",")


def first_command(report, kinds):
    for kind in kinds:
        for item in report.get("commands") or []:
            if item.get("kind") == kind:
                return {
                    "command": item["command"],
                    "cwd": item.get("cwd") or "",
                    "source": item.get("source") or "",
                    "kind": kind,
                }
    return None


def verification(report, kinds, absent_reason):
    found = first_command(report, kinds)
    if found:
        return found
    return {"command": None, "reason": absent_reason}


def verification_line(item):
    if item.get("command"):
        where = " (in %s)" % item["cwd"] if item.get("cwd") else ""
        source = " (%s)" % item["source"] if item.get("source") else ""
        return item["command"] + where + source
    return "none found: " + item["reason"]


def extensions(report, excluded=()):
    found = []
    for item in report.get("languages") or []:
        for ext in item.get("extensions") or []:
            if ext not in excluded and ext not in found:
                found.append(ext)
    return sorted(found)


def test_dirs(report):
    return [item["path"] for item in report.get("top_dirs") or []
            if item["path"] in TEST_DIR_NAMES]


def docs_scope(report):
    found = [item["path"] for item in report.get("docs") or []]
    for item in report.get("doc_dirs") or []:
        found.append(item["path"] + "/**")
    return sorted(found)


def has_payload(report, prefix):
    roots = []
    if [item for item in report.get("skills") or []
            if item.get("path", "").startswith(prefix)]:
        roots.append(prefix + "skills/**")
    if [item for item in report.get("agents") or []
            if item.get("path", "").startswith(prefix)]:
        roots.append(prefix + "agents/**")
    return roots


def globs(exts):
    return ["**/*." + ext for ext in exts]


def scope_out(*groups):
    out = []
    for group in groups:
        for item in group:
            if item and item not in out:
                out.append(item)
    for item in GLOBAL_OUT:
        if item not in out:
            out.append(item)
    return out


def role(slug, title, department, owns, scope_in, scope_out_items,
         check, evidence):
    return {
        "slug": slug,
        "title": title,
        "department": department,
        "tier": 3,
        "shape": "IC",
        "owns": owns,
        "scope_in": scope_in,
        "scope_out": scope_out_items,
        "verification": check,
        "evidence": evidence,
    }


def area_label(path):
    return "(root)" if path == "." else path + "/"


def language_evidence(item, exts):
    shared = [ext for ext in item.get("extensions") or [] if ext in exts]
    if not shared:
        return None
    areas = ", ".join("%s (%s)" % (area_label(entry["path"]),
                                   files_word(entry["files"]))
                      for entry in item.get("dirs") or [])
    examples = ", ".join((item.get("examples") or [])[:2])
    return "%s %s in %s; e.g. %s" % (files_word(item["files"]),
                                     item["language"], areas, examples)


def items_with_work(report, exts):
    """Languages carrying an extension, whose files include a non-test, non-payload area."""
    found = []
    for item in report.get("languages") or []:
        if not [ext for ext in item.get("extensions") or [] if ext in exts]:
            continue
        if work_dirs(item):
            found.append(item)
    return found


def items_with_ui(report, exts):
    """Style files in a directory that declares a rendered surface, or at the root."""
    found = []
    for item in report.get("languages") or []:
        if not [ext for ext in item.get("extensions") or [] if ext in exts]:
            continue
        for entry in item.get("dirs") or []:
            if entry["path"] == "." or entry["path"] in UI_AREAS:
                found.append(item)
                break
    return found


def where_found(report, exts):
    parts = []
    for item in report.get("languages") or []:
        if not [ext for ext in item.get("extensions") or [] if ext in exts]:
            continue
        areas = ", ".join(area_label(entry["path"]) for entry in item.get("dirs") or [])
        parts.append("%s %s in %s" % (files_word(item["files"]),
                                      item["language"], areas))
    return "; ".join(parts)


def design(report):
    """Propose roles from one survey. Pure: reads the dict, never the tree."""
    roles = []
    notes = []
    all_exts = extensions(report)
    code_exts = [ext for ext in all_exts
                 if ext not in STYLE_EXTENSIONS and ext not in DATA_EXTENSIONS]
    style_exts = [ext for ext in all_exts if ext in STYLE_EXTENSIONS]
    data_exts = [ext for ext in all_exts if ext in DATA_EXTENSIONS]
    code_items = items_with_work(report, code_exts)
    style_items = items_with_ui(report, style_exts)
    data_items = items_with_work(report, data_exts)
    tests = test_dirs(report)
    docs = docs_scope(report)
    code_globs = globs(code_exts)
    test_globs = [(path + "/**") for path in tests] or list(TEST_FILE_GLOBS)
    has_test = first_command(report, ("test",)) is not None

    if code_items:
        evidence = []
        for item in code_items:
            evidence.append(language_evidence(item, code_exts))
        for item in report.get("manifests") or []:
            if "lock" in item["kind"]:
                continue
            evidence.append("manifest %s (%s)" % (item["path"], item["kind"]))
        roles.append(role(
            "engineering", "Engineer", "Engineering",
            "the source code: implement the change and keep the declared checks green",
            code_globs,
            scope_out(test_globs, docs, [".opencode/**"]),
            verification(report, ("test", "build", "lint"),
                         "no test, build or lint command is declared in this project"),
            evidence))

    if has_test or tests:
        evidence = []
        if has_test:
            found = first_command(report, ("test",))
            evidence.append("test command %s (%s)" % (found["command"],
                                                      found["source"]))
        if tests:
            evidence.append("test directories: " +
                            ", ".join(path + "/" for path in tests))
        else:
            evidence.append("test files by pattern: " +
                            ", ".join(TEST_FILE_GLOBS))
        roles.append(role(
            "quality", "Quality Engineer", "Quality",
            "the test suite: what it proves, what it misses, and whether a failure means the change is wrong",
            test_globs,
            scope_out(code_globs, docs, [".opencode/**"]),
            verification(report, ("test",),
                         "test files exist but no test command is declared"),
            evidence))

    if docs:
        evidence = []
        for item in report.get("docs") or []:
            evidence.append("%s (%s line(s))" % (item["path"],
                                                 format(item["lines"] or 0, ",")))
        for item in report.get("doc_dirs") or []:
            evidence.append("%s/ (%s file(s))" % (item["path"],
                                                  format(item["files"], ",")))
        roles.append(role(
            "documentation", "Technical Writer", "Documentation",
            "the project's prose: the README, the docs and the changelog",
            docs,
            scope_out(code_globs, test_globs, [".opencode/**"]),
            verification(report, (),
                         "no documentation check command was found (no markdown lint or docs build is declared)"),
            evidence))

    if style_items:
        roles.append(role(
            "design", "Interface Designer", "Design",
            "the rendered interface: layout, styles and the visible result",
            globs(style_exts),
            scope_out(code_globs, test_globs, docs),
            verification(report, (),
                         "no rendered or visual check command was found"),
            [language_evidence(item, style_exts) for item in style_items]))

    if data_items:
        roles.append(role(
            "data", "Data Engineer", "Data",
            "the schema and migrations: what the data model guarantees",
            globs(data_exts),
            scope_out(code_globs, test_globs, docs),
            verification(report, (),
                         "no migration or schema check command was found"),
            [language_evidence(item, data_exts) for item in data_items]))

    payload_roots = has_payload(report, ".opencode/")
    if payload_roots:
        evidence = []
        skills = [item["id"] for item in report.get("skills") or []
                  if item.get("path", "").startswith(".opencode/")]
        agents = [item.get("name") or item["id"]
                  for item in report.get("agents") or []
                  if item.get("path", "").startswith(".opencode/")]
        if skills:
            evidence.append("skills: " + ", ".join(skills))
        if agents:
            evidence.append("agents: " + ", ".join(agents))
        roles.append(role(
            "payload", "Payload Maintainer", "Payload",
            "the OpenCode files this project owns: skills and agents",
            payload_roots,
            scope_out(code_globs, test_globs, docs),
            verification(report, (),
                         "no payload check command was found"),
            evidence))

    notes = []
    if code_exts and not code_items:
        notes.append("code files were found only under tests/, docs/ or .opencode/: %s; "
                     "no Engineering role is proposed for test, documentation or "
                     "payload code." % where_found(report, code_exts))
    if style_exts and not style_items:
        notes.append("style files were found, but not in a UI area (src, app, web, public, "
                     "ui, components, pages, styles, assets, static, frontend, client) and "
                     "not at the root: %s; no Design role is proposed because a reference "
                     "template or payload asset is not a rendered interface."
                     % where_found(report, style_exts))
    if data_exts and not data_items:
        notes.append("SQL files were found only under tests/, docs/ or .opencode/: %s; "
                     "no Data role is proposed for fixture or payload SQL."
                     % where_found(report, data_exts))
    if not roles:
        notes.append("charter-first: no source, manifest, docs or payload evidence was "
                     "found, so no role is proposed. The upstream asks for a stated "
                     "intent before it designs an org (step-1-survey.md § Step 1a); "
                     "inventing three roles here would be the guesswork that rule exists "
                     "to stop.")
    elif len(roles) < MIN_ROLES:
        notes.append("the plan's range is %d to %d roles; this project's evidence "
                     "supports %d. The range is a bound, not a quota, so no role is "
                     "padded to reach the floor." % (MIN_ROLES, MAX_ROLES, len(roles)))
    if not any(item["slug"] == "quality" for item in roles) and not has_test:
        notes.append("no test command and no test directory were found, so Quality "
                     "is not proposed.")
    foreign = [item["id"] for item in report.get("skills") or []
               if not item.get("path", "").startswith(".opencode/")]
    if foreign:
        notes.append("existing skills outside .opencode/ are read-through and not "
                     "owned by any proposed role: " + ", ".join(sorted(foreign)))
    if roles and all(item["verification"]["command"] is None for item in roles):
        notes.append("every proposed role has Verification: none found; hiring them "
                     "would staff work this project cannot yet check.")
    notes.append("no Chief or Lead is proposed: each department has one IC, and this "
                 "port has no dispatcher that would route through a Chief. The chart "
                 "records the tier so a later hire can add one with evidence.")

    departments = []
    for item in roles:
        departments.append({"name": item["department"],
                            "roles": [item["slug"]],
                            "evidence": item["evidence"]})

    mechanicals = []
    for kind in KIND_ORDER:
        for item in report.get("commands") or []:
            if item.get("kind") == kind:
                mechanicals.append({"kind": kind,
                                    "command": item["command"],
                                    "cwd": item.get("cwd") or "",
                                    "source": item.get("source") or ""})

    return {
        "root": report.get("root"),
        "range": {"min": MIN_ROLES, "max": MAX_ROLES, "proposed": len(roles)},
        "roles": roles,
        "departments": departments,
        "mechanicals": mechanicals,
        "notes": notes,
    }


def render(design_report):
    """The draft chart a person reads. Every role shows its check and its evidence."""
    lines = []
    lines.append("design  %s" % (design_report.get("root") or "-"))
    bound = design_report["range"]
    lines.append("roles   %d (plan range %d to %d; the range is a bound, not a quota)"
                 % (bound["proposed"], bound["min"], bound["max"]))
    lines.append("")
    if not design_report["roles"]:
        lines.append("(no roles proposed)")
    for item in design_report["roles"]:
        lines.append("%s  (%s, tier %d)" % (item["department"], item["shape"],
                                            item["tier"]))
        lines.append("  slug        %s" % item["slug"])
        lines.append("  owns        %s" % item["owns"])
        lines.append("  in          %s" % ", ".join(item["scope_in"]))
        lines.append("  out         %s" % ", ".join(item["scope_out"]))
        lines.append("  verifies    %s" % verification_line(item["verification"]))
        for line in item["evidence"]:
            lines.append("  evidence    %s" % line)
        lines.append("")

    lines.append("mechanicals (commands, not hires)")
    if design_report["mechanicals"]:
        for item in design_report["mechanicals"]:
            where = " (in %s)" % item["cwd"] if item["cwd"] else ""
            lines.append("  %-9s %-30s %s%s"
                         % (item["kind"], item["command"], item["source"], where))
    else:
        lines.append("  (none found)")

    lines.append("")
    lines.append("notes")
    if design_report["notes"]:
        for note in design_report["notes"]:
            lines.append("  " + note)
    else:
        lines.append("  none")
    return "\n".join(lines)


def main(argv):
    root = os.getcwd()
    as_json = False
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--root":
            if not args:
                sys.stderr.write("design: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg == "--json":
            as_json = True
        elif arg in ("-h", "--help"):
            sys.stdout.write(
                "usage: python3 -m owf.audit.design [--root DIR] [--json]\n\n"
                "Surveys the project and prints the roles its evidence supports.\n"
                "Writes nothing and runs none of the project's commands.\n")
            return 0
        else:
            sys.stderr.write("design: unknown argument %r\n" % arg)
            return 2
    if not os.path.isdir(root):
        sys.stderr.write("design: no such directory: %s\n" % root)
        return 2
    report = design(survey_module.survey(root))
    if as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
