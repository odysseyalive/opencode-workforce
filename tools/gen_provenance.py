#!/usr/bin/env python3
"""gen_provenance.py — write owf/provenance.md's row table from the tree and the source commit.

One row per imported file: source path, source commit, sha256 of the SOURCE bytes, where it was
carried to, and the defect it exists to prevent. The hash is of the source, not of the carried file,
because the carried file is edited for OpenCode and its own hash would prove nothing about the
import.

The defect column is written per skill rather than per file on purpose: every file inside a skill
serves that skill's one rule, and restating it 41 times would be noise, not evidence. A file whose
skill cannot state its defect does not cross (plan/conversion-inventory.md § The stopping rule).
"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SOURCE = os.path.expanduser("~/lab/claude-workforce")
COMMIT = "9f97ce96"
# A skill imported after the first port is pinned to the commit it was taken from.
SKILL_COMMITS = {"decompile": "2670d1d8", "app-demo": "4af850a5"}
MARKER = "| source | commit | sha256 | carried as | defect it prevents |"

DEFECTS = {
    "blueprint": "a plan written as prose in chat, gone at the next compaction, with no file anyone can resume from",
    "build-as-you-go": "a page built in one burst and republished blind, so the user never shapes it",
    "code-evaluator": "dead code, duplication and complexity merged because nothing checked for them",
    "handoff": "work that dies at a session boundary with no record of where it stopped",
    "notebooklm-prep": "material prepped by hand each time, in a different shape each time",
    "reconcile-memory": "a rule saved in one place that never reaches the project that needs it",
    "records-code-map": "a search that re-reads the tree on every call instead of reading the map the files already hold",
    "security-evaluator": "an input-to-sink flaw reviewed by eye, once, with no catalog",
    "shared-artifact": "an artifact that misses the house style on every publish, one page at a time",
    "text-eval": "prose that reads as generated and ships because nobody scanned it",
    "timezone": "timestamps in the wrong zone on a UTC server, argued about instead of set",
    "ui-design": "an interface graded by taste, after it shipped, with no direction set before it was built",
    "working-files": "scratch files in the repo root that nobody can tell from the deliverable",
    "decompile": "a plan that names a packer or compiler nobody checked, and code read before any index exists, so a decompile spends days on the wrong problem",
    "app-demo": "a request for a clickable mock-up answered with a page people read about it",
}

HELPER_DEFECTS = {
    "wf-map": "answering 'where in the code' by searching again rather than reading the map the files already hold",
    "wf-memory": "a rule kept only in a config store, invisible to the project and to every other session",
    "wf-code-eval": "a review gate that stays closed after a review, or whose script is gone, with nobody told",
}

AGENT_DEFECTS = {
    "code-design-advisor": "an abstraction added before anyone asked whether it already exists or will rot",
    "deadcode-gardener": "dead code kept because deleting it needed a second, unbiased reader",
    "owf-juror": "a claim of work that no independent reader checked against the evidence",
}


def manifest_rows():
    rows = []
    with open(os.path.join(ROOT, "manifest.txt")) as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            if len(parts) == 2:
                rows.append((parts[0], parts[1].strip()))
    return rows


def commit_for(path):
    parts = path.split("/")
    if parts[:2] == ["workforce", "skills"] and len(parts) > 2:
        return SKILL_COMMITS.get(parts[2], COMMIT)
    return COMMIT


def blob_sha(path):
    """sha256 of the source bytes at the pinned commit, not of the working tree."""
    proc = subprocess.Popen(
        ["git", "-C", SOURCE, "show", "%s:%s" % (commit_for(path), path)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    out, _ = proc.communicate()
    if proc.returncode != 0:
        return None
    import hashlib
    return hashlib.sha256(out).hexdigest()


def source_for(flag, path):
    if flag == "skill":
        return "workforce/skills/" + path[len("owf/skills/"):]
    if flag == "exec":
        return "workforce/bin/" + os.path.basename(path)
    if flag == "agent":
        name = os.path.basename(path)[:-3]
        return "workforce/skills/code-evaluator/agents/%s/AGENT.md" % name
    return None


def defect_for(flag, path):
    if flag == "skill":
        skill = path[len("owf/skills/"):].split("/")[0]
        return DEFECTS.get(skill, "UNSTATED — this row must not ship")
    if flag == "exec":
        return HELPER_DEFECTS.get(os.path.basename(path), "UNSTATED — this row must not ship")
    if flag == "agent":
        return AGENT_DEFECTS.get(os.path.basename(path)[:-3], "UNSTATED — this row must not ship")
    return None


def main():
    rows = []
    authored = []
    missing = 0
    for flag, path in manifest_rows():
        if flag == "agent" and os.path.basename(path) == "owf-juror.md":
            authored.append(
                "| `%s` | authored here | — | prompt ported from "
                "`workforce/bin/wf-settings-apply:329` (`AGENT_HOOKS[\"wf-widen-agent\"]`) |"
                % path)
            continue
        source = source_for(flag, path)
        if not source:
            continue
        digest = blob_sha(source)
        if digest is None:
            rows.append("| `%s` | `%s` | MISSING AT SOURCE | `%s` | — |" % (source, commit_for(source), path))
            missing += 1
            continue
        carried = "`%s`" % path
        note = ""
        if flag == "agent":
            note = " (rewritten by `tools/port_agents.py`; registration, not a copy)"
        elif flag == "skill" and "/agents/" in path:
            note = " (bundled definition)"
        rows.append("| `%s` | `%s` | `%s` | %s%s | %s |"
                    % (source, commit_for(source), digest[:16] + "…", carried, note, defect_for(flag, path)))

    target = os.path.join(ROOT, "owf", "provenance.md")
    with open(target) as handle:
        text = handle.read()
    head, _, tail = text.partition(MARKER)
    if not tail:
        sys.stderr.write("marker not found in provenance.md\n")
        return 2
    _, _, rest = tail.partition("\n## Source pins")
    body = MARKER + "\n|" + "---|" * 5 + "\n" + "\n".join(rows)
    if authored:
        body += ("\n\n### Authored here, not imported\n\n"
                 "These ship but claim no source hash, because there is no source file to hash.\n\n"
                 "| carried as | provenance | hash | note |\n|---|---|---|---|\n"
                 + "\n".join(authored))
    body += "\n\n## Source pins" + rest
    with open(target, "w") as handle:
        handle.write(head + body)

    print("wrote %d imported rows and %d authored rows to owf/provenance.md (%d missing)"
          % (len(rows), len(authored), missing))
    return 0 if missing == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
