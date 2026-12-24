#!/usr/bin/env python3
"""audit_mutations -- does the test that names a mechanism kill it when the mechanism is gone?

The defect this answers, 2026-12-12 (plan 11.7): `audit_rules.py` proves a PORTED row names a
definition and a test, but not that the test FAILS when the definition is removed. A test can
name a symbol in a comment, in a fixture string, or in a helper it never reaches, and the row
still reads PORTED.

The mutation is a rename at the definition, in a temporary git worktree: the symbol becomes
`<name>__mutated`, every import and reference of the old name breaks, and the row's own test
file is run. A test that still passes is a SURVIVOR. Nothing in the working tree is touched.

This is a release check, not an every-commit suite: it runs one test file per PORTED row.

Usage: python3 tools/audit_mutations.py [--tsv FILE] [--base REV] [--only SUBSTR]
                                      [--timeout SECONDS] [--verbose] [--keep]
Exit 0 when every PORTED row was killed, 1 on any survivor or mutation error.
"""

import argparse
import ast
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import audit_rules  # noqa: E402  (same directory, the row parser)

ROOT = audit_rules.ROOT


def mutate_python(text, symbol):
    """(mutated text, ok): rename the module-level def, class or assignment named symbol."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return text, False
    target = None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name == symbol:
                target = node
                break
        elif isinstance(node, ast.Assign):
            for item in node.targets:
                if isinstance(item, ast.Name) and item.id == symbol:
                    target = node
                    break
            if target is not None:
                break
    if target is None:
        return text, False
    lines = text.splitlines(True)
    index = target.lineno - 1
    if index < 0 or index >= len(lines):
        return text, False
    pattern = re.compile(r"\b%s\b" % re.escape(symbol))
    lines[index] = pattern.sub(symbol + "__mutated", lines[index], count=1)
    return "".join(lines), lines[index] != text.splitlines(True)[index]


JS_DEF = [
    re.compile(r"(?m)^(\s*(?:export\s+)?(?:async\s+)?function\s+)(%s)\b"),
    re.compile(r"(?m)^(\s*(?:export\s+)?(?:const|let|var)\s+)(%s)\b"),
    re.compile(r"(?m)^(\s*(?:export\s+)?class\s+)(%s)\b"),
]


def mutate_javascript(text, symbol):
    """(mutated text, ok): rename the top-level function, const/let/var or class."""
    for base in JS_DEF:
        pattern = re.compile(base.pattern.replace("%s", re.escape(symbol)))
        match = pattern.search(text)
        if not match:
            continue
        out = text[:match.start(2)] + symbol + "__mutated" + text[match.end(2):]
        return out, out != text
    return text, False


def mutate(path, symbol):
    text = audit_rules.read(path)
    if path.endswith(".py") or text.startswith("#!/usr/bin/env python3"):
        return mutate_python(text, symbol)
    return mutate_javascript(text, symbol)


def run_test(worktree, test, timeout):
    """(passed, output): whether the test file exits 0 in the worktree."""
    if test.endswith(".py"):
        command = [sys.executable, test]
    elif test.endswith(".mjs") or test.endswith(".js"):
        command = ["node", "--test", test]
    else:
        command = ["bash", test]
    try:
        done = subprocess.run(command, cwd=worktree, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True,
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "timed out after %ss" % timeout
    except OSError as error:
        return False, str(error)
    return done.returncode == 0, done.stdout or ""


def worktree_add(worktree, base):
    command = ["git", "-C", ROOT, "worktree", "add", "--detach", worktree, base]
    done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          universal_newlines=True)
    if done.returncode != 0:
        raise SystemExit("audit_mutations: cannot make a worktree at %s:\n%s"
                         % (base, done.stdout))


def worktree_remove(worktree):
    subprocess.run(["git", "-C", ROOT, "worktree", "remove", "--force", worktree],
                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                   universal_newlines=True)


def main(argv):
    parser = argparse.ArgumentParser(description="Mutate every PORTED symbol and run its test.")
    parser.add_argument("--tsv", default=audit_rules.DEFAULT_TSV)
    parser.add_argument("--base", default="HEAD", help="the commit the worktree is cut from")
    parser.add_argument("--only", default="", help="run only mechanisms containing this text")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--verbose", action="store_true", help="print every killed row")
    parser.add_argument("--keep", action="store_true", help="keep the worktree for inspection")
    args = parser.parse_args(argv)

    rows, problems = audit_rules.parse(args.tsv)
    if problems:
        for problem in problems:
            print("audit_mutations: " + problem)
        return 1
    rows = [row for row in rows if row["state"] == "PORTED"
            and row["port"] not in ("", "-") and row["symbol"] not in ("", "-")
            and row["test"] not in ("", "-")]
    if args.only:
        rows = [row for row in rows if args.only in row["mechanism"]]
    if not rows:
        print("audit_mutations: no PORTED rows to mutate")
        return 1

    dirty = subprocess.run(["git", "-C", ROOT, "status", "--porcelain"],
                           stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()
    if dirty:
        print("audit_mutations: the working tree is not clean; the worktree is %s, "
              "not your uncommitted tree" % args.base)

    worktree = tempfile.mkdtemp(prefix="owf-mutations-")
    worktree_add(worktree, args.base)
    killed = []
    survivors = []
    errors = []
    try:
        for row in rows:
            port = os.path.join(worktree, row["port"])
            test = row["test"]
            if not os.path.isfile(port):
                errors.append((row["mechanism"], "port file missing in the worktree: " + row["port"]))
                continue
            if not os.path.isfile(os.path.join(worktree, test)):
                errors.append((row["mechanism"], "test file missing in the worktree: " + test))
                continue
            original = audit_rules.read(port)
            mutated, changed = mutate(port, row["symbol"])
            if not changed:
                errors.append((row["mechanism"], "cannot mutate %s in %s"
                               % (row["symbol"], row["port"])))
                continue
            with open(port, "w") as handle:
                handle.write(mutated)
            passed, output = run_test(worktree, test, args.timeout)
            with open(port, "w") as handle:
                handle.write(original)
            if passed:
                survivors.append((row["mechanism"], row["symbol"], test, output))
                print("SURVIVOR %s: %s passed with %s renamed"
                      % (row["mechanism"], test, row["symbol"]))
            else:
                killed.append(row["mechanism"])
                if args.verbose:
                    print("killed   %s: %s failed without %s"
                          % (row["mechanism"], test, row["symbol"]))
    finally:
        if args.keep:
            print("audit_mutations: worktree kept at " + worktree)
        else:
            worktree_remove(worktree)

    print("")
    print("audit_mutations: %d PORTED rows, %d killed, %d survivors, %d errors"
          % (len(rows), len(killed), len(survivors), len(errors)))
    for name, why in errors:
        print("ERROR %s: %s" % (name, why))
    if survivors:
        print("The test proves the symbol is there; it does not prove the code is.")
    return 0 if not survivors and not errors else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
