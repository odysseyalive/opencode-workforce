#!/usr/bin/env python3
"""`owf release` writes the version and the note, and never rewrites a note.

9.5. The failure to catch is a release command that overwrites a changelog someone edited,
or that reports a write it did not make. Every case runs in a copy, never in this tree.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OWF = os.path.join(ROOT, "bin", "owf")
def run(*args):
    proc = subprocess.Popen([sys.executable, OWF] + list(args),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            universal_newlines=True)
    out, err = proc.communicate()
    return proc.returncode, out, err


def read(path):
    with open(path, "r") as handle:
        return handle.read()


class Release(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-release-")
        with open(os.path.join(self.root, "VERSION"), "w") as handle:
            handle.write("0.1.0\n")
        self.addCleanup(shutil.rmtree, self.root, True)

    def write_note(self, version, text):
        os.makedirs(os.path.join(self.root, "changes"), exist_ok=True)
        with open(os.path.join(self.root, "changes", version + ".md"), "w") as handle:
            handle.write(text)

    def test_a_dry_run_writes_nothing(self):
        before = read(os.path.join(self.root, "VERSION"))
        code, out, err = run("release", "0.2.0", "--root", self.root, "--dry-run")
        self.assertEqual(0, code, err)
        self.assertIn("nothing written", out)
        self.assertEqual(before, read(os.path.join(self.root, "VERSION")))
        self.assertFalse(os.path.exists(os.path.join(self.root, "changes")))

    def test_a_release_writes_the_version_and_the_note_only(self):
        code, out, err = run("release", "0.2.0", "--root", self.root)
        self.assertEqual(0, code, err)
        self.assertEqual("0.2.0\n", read(os.path.join(self.root, "VERSION")))
        note = read(os.path.join(self.root, "changes", "0.2.0.md"))
        self.assertIn("# 0.2.0", note)
        self.assertIn("## What changed", note)
        # RESUME.md was deleted as a superseded artifact; a release must not recreate it.
        self.assertFalse(os.path.exists(os.path.join(self.root, "RESUME.md")))

    def test_a_git_that_fails_is_no_clean_tree(self):
        """A failed `status` read as a clean tree, and a failed `log` as no commits. The release root
        is a folder of the repository, so no `.git` stands in it."""
        top = tempfile.mkdtemp(prefix="owf-release-")
        self.addCleanup(shutil.rmtree, top, True)
        subprocess.check_call(["git", "init", "-q", top])
        root = os.path.join(top, "part")
        shutil.copytree(self.root, root)
        code, out, err = run("release", "0.2.0", "--root", root, "--dry-run")
        self.assertEqual(0, code, "a repository without a commit: " + err)
        real = shutil.which("git")
        subprocess.check_call("git add -A && git -c user.name=t -c user.email=t@t commit -qm one",
                              shell=True, cwd=top)
        path = os.environ["PATH"]
        self.addCleanup(os.environ.__setitem__, "PATH", path)
        os.environ["PATH"] = top + os.pathsep + path
        for broken in ("status", "log", "none"):
            with open(os.path.join(top, "git"), "w") as handle:
                handle.write("#!/bin/sh\ncase \" $* \" in *' %s '*) exit 128;; esac\nexec '%s' \"$@\"\n"
                             % (broken, real))
            os.chmod(os.path.join(top, "git"), 0o755)
            code, out, err = run("release", "0.2.0", "--root", root, "--dry-run")
            self.assertEqual((1, True) if broken != "none" else (0, False),
                             (code, "git failed" in err), (broken, out, err))

    def test_an_existing_note_is_not_rewritten(self):
        self.write_note("0.2.0", "# 0.2.0\n\nMine, edited by hand.\n")
        code, out, err = run("release", "0.2.0", "--root", self.root)
        self.assertEqual(0, code, err)
        self.assertIn("keep", out)
        self.assertIn("Mine, edited by hand.", read(
            os.path.join(self.root, "changes", "0.2.0.md")))

    def test_a_bad_version_is_refused(self):
        for bad in ("1.2", "v1.2.3", "1.2.3-rc1", ""):
            code, out, err = run("release", bad, "--root", self.root)
            self.assertEqual(2, code, bad)
        self.assertEqual("0.1.0\n", read(os.path.join(self.root, "VERSION")))

    def test_the_payload_lists_the_command(self):
        code, out, err = run("release", "--help")
        self.assertEqual(0, code, err)
        self.assertIn("owf release", out)


class Bump(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-bump-")
        subprocess.Popen(["git", "init", "-q", self.root]).wait()
        with open(os.path.join(self.root, "VERSION"), "w") as handle:
            handle.write("0.1.0\n")
        self.commit("stage the marker")
        with open(os.path.join(self.root, "a.txt"), "w") as handle:
            handle.write("a\n")
        self.commit("fix: the thing that was broken")
        self.addCleanup(shutil.rmtree, self.root, True)

    def commit(self, message):
        subprocess.Popen(["git", "-C", self.root, "add", "-A"]).wait()
        subprocess.Popen(["git", "-C", self.root, "-c", "user.name=t",
                          "-c", "user.email=t@example.com", "commit", "-q", "-m",
                          message]).wait()

    def test_each_bump_increments_the_right_part(self):
        for bump, want in (("patch", "0.1.1"), ("minor", "0.2.0"),
                           ("major", "1.0.0")):
            with open(os.path.join(self.root, "VERSION"), "w") as handle:
                handle.write("0.1.0\n")
            code, out, err = run("release", "--bump", bump, "--root", self.root)
            self.assertEqual(0, code, err)
            self.assertEqual(want + "\n", read(os.path.join(self.root, "VERSION")))

    def test_the_note_is_written_from_the_commit_subjects(self):
        code, out, err = run("release", "--bump", "patch", "--root", self.root)
        self.assertEqual(0, code, err)
        note = read(os.path.join(self.root, "changes", "0.1.1.md"))
        self.assertIn("fix: the thing that was broken", note)
        self.assertIn("## What changed", note)
        self.assertIn("## What it cost", note)

    def test_a_bad_bump_is_refused(self):
        code, out, err = run("release", "--bump", "sideways", "--root", self.root)
        self.assertEqual(2, code)
        self.assertEqual("0.1.0\n", read(os.path.join(self.root, "VERSION")))


class Wrap(unittest.TestCase):
    def test_the_command_exists_and_drives_the_release(self):
        path = os.path.join(ROOT, "owf", "commands", "wrap.md")
        self.assertTrue(os.path.isfile(path))
        with open(path, "r") as handle:
            text = handle.read()
        for marker in ("release --review", "release --bump", "tests/run.sh",
                       "bin/owf"):
            self.assertIn(marker, text)

    def test_it_commits_checks_and_asks_before_it_publishes(self):
        text = read(os.path.join(ROOT, "owf", "commands", "wrap.md"))
        order = [text.index(step) for step in (
            "git status --short", "tests/run.sh", "Ask one question", 'release --bump <',
            "git commit -m", "git tag -a", "git push origin HEAD", "gh release create")]
        self.assertEqual(sorted(order), order)
        self.assertIn("Never force a push", text)


class Dispatcher(unittest.TestCase):
    def test_help_lists_release(self):
        code, out, err = run("--help")
        self.assertEqual(0, code, err)
        self.assertIn("release", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
