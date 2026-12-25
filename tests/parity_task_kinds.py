#!/usr/bin/env python3
"""Parity: the JS classifier returns the same kinds and senses as the Python source.

The table is extracted from the Python module, but extraction only proves the pattern text
matches. It does not prove the two regex engines agree, nor that the JS side kept the
source's rules: injected preamble is not an ask, `world` needs a question, head-only kinds
read the first 400 characters, and every hit is kept rather than only the first.

This runs the real `classify` from wf-task-tag and the real `classifyPrompt` from
owf/plugin/classify.js on the same prompts and compares (kind, sense) pairs in order.

Exit 2 when the upstream checkout or node is absent; 1 on a mismatch.

Python 3.6 floor (owf/platform.md § Header): no f-strings.
"""

import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import pinned_task_tag  # noqa: E402

NODE_RUNNER = os.path.join(ROOT, "tests", "classify_parity.mjs")
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "classifier-prompts.json")

# Each prompt is here because it measured a rule, not because it is representative.
CASES = [
    # Two kinds at once: both channels are needed.
    "why was this removed, and does it still work?",
    # judgment
    "is this a good idea to ship the ledger now?",
    # existence
    "are there any other scripts like this?",
    # world, asked
    "what is the latest version of the OpenCode plugin API?",
    # world, stated. The `should be` here also makes it work, so the expected result is
    # work only; `world` must not fire on a statement.
    "the latest version is deprecated and any vestiges should be removed",
    # incident
    "why did the shell command fail?",
    # work
    "please add a test for the classifier",
    # injected preamble
    "Stop hook feedback: why was this removed?",
    "Base directory for this skill: /home/me/skills/text-eval",
    # incident is head-only: this phrase sits past 400 characters and must not tag.
    ("filler " * 70) + " what went wrong here?",
    # work's exclusion: asking for an explanation is not asking for work.
    "can you tell me what this does?",
    # a set claim
    "what's in the src directory?",
]


def load_python_classifier(path):
    namespace = {"__name__": "wf_task_tag_source", "__file__": path}
    with open(path, "r") as handle:
        exec(compile(handle.read(), path, "exec"), namespace)
    return namespace["classify"]


def pairs(hits):
    return [[hit["kind"], hit["sense"]] for hit in hits]


def main():
    table = os.path.join(ROOT, "owf", "data", "task-kinds.json")
    try:
        with open(table, "r") as handle:
            expected = json.load(handle)["source_sha256"]
    except (IOError, ValueError, KeyError):
        sys.stderr.write("parity: cannot read %s\n" % table)
        return 2
    source = pinned_task_tag.pinned_bytes(expected)
    if source is None:
        sys.stderr.write("parity: pinned source not found for %s\n" % expected[:16])
        return 2
    handle = tempfile.NamedTemporaryFile(prefix="owf-task-tag-", suffix=".py", delete=False)
    try:
        handle.write(source)
        handle.close()
        source_path = handle.name
        classify = load_python_classifier(source_path)
    finally:
        os.unlink(handle.name)
    if not os.path.exists(NODE_RUNNER):
        sys.stderr.write("parity: node runner not found: %s\n" % NODE_RUNNER)
        return 2
    try:
        node = subprocess.Popen(["node", "--version"], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, universal_newlines=True)
        node.communicate(timeout=10)
    except Exception:
        sys.stderr.write("parity: node is not on PATH\n")
        return 2

    cases = []
    for prompt in CASES:
        cases.append({"prompt": prompt, "python": pairs(classify(prompt) or [])})

    handle = tempfile.NamedTemporaryFile(prefix="owf-parity-", suffix=".json",
                                         mode="w", delete=False)
    try:
        json.dump({"cases": cases}, handle)
        handle.close()
        proc = subprocess.Popen(
            ["node", NODE_RUNNER, handle.name],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        out, err = proc.communicate(timeout=60)
    finally:
        os.unlink(handle.name)

    if proc.returncode != 0:
        sys.stderr.write("parity: node runner failed:\n%s\n" % err)
        return 1
    try:
        observed = json.loads(out)["cases"]
    except (ValueError, KeyError):
        sys.stderr.write("parity: unreadable node output:\n%s\n" % out)
        return 1

    failures = []
    # 5.8: the fixture's expected values are the upstream's own, not inferred from the
    # table. Run the real classifier on the same five prompts and fail on any drift.
    fixture_failures = []
    try:
        with open(FIXTURE, "r") as handle:
            fixture_cases = json.load(handle)["cases"]
    except (IOError, ValueError, KeyError):
        fixture_cases = []
    for item in fixture_cases:
        got = pairs(classify(item["prompt"]) or [])
        want = [[item["kind"], item["sense"]]]
        if got != want:
            fixture_failures.append((item["prompt"], want, got))

    for expected, actual in zip(cases, observed):
        want = expected["python"]
        got = actual.get("js") or []
        if want != got:
            failures.append((expected["prompt"], want, got))
    if len(observed) != len(cases):
        failures.append(("case count", len(cases), len(observed)))

    print("parity: %d prompts, %d match" % (len(cases), len(cases) - len(failures)))
    for prompt, want, got in fixture_failures:
        print("  FIXTURE MISMATCH %r" % prompt[:80])
        print("    expected %s" % want)
        print("    upstream %s" % got)
    if fixture_cases:
        print("fixture: %d prompts, %d match the upstream classifier"
              % (len(fixture_cases), len(fixture_cases) - len(fixture_failures)))
    failures.extend(fixture_failures)
    for prompt, want, got in failures:
        print("  MISMATCH %r" % prompt[:80])
        print("    python %s" % want)
        print("    js     %s" % got)
    if failures:
        print("parity: FAILED")
        return 1
    print("parity: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
