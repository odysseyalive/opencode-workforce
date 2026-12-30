#!/usr/bin/env python3
"""`owf update`: promised by plan/conversion-inventory.md §4 and absent until now.

The command has two jobs and each is checked here against a temporary HOME and config root, so
this tree and the real install are never touched:

* `--check` compares the install with the source tree and writes nothing. A version match is
  not enough, because a skill can change under an unchanged VERSION, so the install's own dry
  run decides. It also asks the tree's remote for a newer version tag: an install that matched an
  old checkout was called up to date. Exit 0 is up to date, 1 differs, not installed or a newer
  release is out, 2 cannot check.
* the default pulls with `--ff-only` and then re-runs the tree's install. A dirty tree or a
  pull that cannot fast-forward stops before the install, so a half-updated host is not a
  state the command can leave behind.

The pull cases use a local bare repository and a stand-in installer, so they need no network
and spend no real install; the real installer is `tests/test_install.py`'s subject.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OWF = os.path.join(ROOT, "bin", "owf")
INSTALL = os.path.join(ROOT, "install")

FAKE_INSTALL = """#!/bin/sh
set -eu
root="${XDG_CONFIG_HOME:-$HOME/.config}/opencode"
for arg in "$@"; do
    if [ "$arg" = "--dry-run" ]; then
        echo "would write  $root/VERSION"
        exit 0
    fi
done
mkdir -p "$root"
cp "$(dirname "$0")/VERSION" "$root/VERSION"
echo "installed stand-in"
"""


def run(argv, env=None, cwd=None):
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            universal_newlines=True, env=env, cwd=cwd)
    out, err = proc.communicate(timeout=300)
    return proc.returncode, out, err


def read(path):
    with open(path) as handle:
        return handle.read()


def write(path, text):
    parent = os.path.dirname(path)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    with open(path, "w") as handle:
        handle.write(text)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="owf-update-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.config = os.path.join(self.tmp, "config")
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.env = dict(os.environ, XDG_CONFIG_HOME=self.config, HOME=self.home,
                        GIT_AUTHOR_NAME="owf test", GIT_AUTHOR_EMAIL="owf@example.invalid",
                        GIT_COMMITTER_NAME="owf test",
                        GIT_COMMITTER_EMAIL="owf@example.invalid",
                        # This checkout's own remote is a real one, and no test may ask it.
                        GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.path.join(self.tmp, "gitconfig"))
        self.install_root = os.path.join(self.config, "opencode")

    def update(self, *args, **kwargs):
        return run([sys.executable, OWF, "update"] + list(args), env=self.env,
                   cwd=kwargs.get("cwd") or self.tmp)

    def install(self, *args):
        return run(["bash", INSTALL, "--user"] + list(args), env=self.env, cwd=ROOT)

    def git(self, cwd, *args):
        code, out, err = run(["git", "-C", cwd] + list(args), env=self.env)
        if code != 0:
            raise AssertionError("git %s failed in %s: %s%s" % (args, cwd, out, err))
        return out

    def source_tree(self, version="0.2.0"):
        """A stand-in source tree: VERSION plus the installer update is allowed to run."""
        path = os.path.join(self.tmp, "source")
        write(os.path.join(path, "VERSION"), version + "\n")
        write(os.path.join(path, "install"), FAKE_INSTALL)
        os.chmod(os.path.join(path, "install"), 0o755)
        return path

    def git_tree(self, version="0.2.0"):
        """A bare origin, a checkout of it, and a way to push a later commit."""
        bare = os.path.join(self.tmp, "origin.git")
        work = os.path.join(self.tmp, "work")
        self.git(self.tmp, "init", "--bare", bare)
        self.git(self.tmp, "init", work)
        write(os.path.join(work, "VERSION"), version + "\n")
        write(os.path.join(work, "install"), FAKE_INSTALL)
        os.chmod(os.path.join(work, "install"), 0o755)
        self.git(work, "add", "VERSION", "install")
        self.git(work, "commit", "-m", "initial")
        self.git(work, "remote", "add", "origin", bare)
        self.git(work, "push", "-u", "origin", "HEAD")
        return bare, work

    def push_version(self, bare, version):
        other = os.path.join(self.tmp, "other")
        self.git(self.tmp, "clone", bare, other)
        write(os.path.join(other, "VERSION"), version + "\n")
        self.git(other, "add", "VERSION")
        self.git(other, "commit", "-m", "release " + version)
        self.git(other, "push", "origin", "HEAD")


class Check(Base):
    def test_not_installed_exits_1(self):
        source = self.source_tree("9.9.9")
        code, out, err = self.update("--source", source, "--check")
        self.assertEqual(1, code, err)
        self.assertIn("not installed", out)

    def test_a_different_version_is_reported(self):
        source = self.source_tree("9.9.9")
        write(os.path.join(self.install_root, "VERSION"), "0.1.0\n")
        code, out, err = self.update("--source", source, "--check")
        self.assertEqual(1, code, err)
        self.assertIn("0.1.0 -> 9.9.9", out)
        self.assertIn(source, out)
        self.assertIn(self.install_root, out)

    def test_a_real_install_checks_clean(self):
        code, out, err = self.install()
        self.assertEqual(0, code, err)
        code, out, err = self.update("--source", ROOT, "--check")
        self.assertEqual(0, code, err)
        self.assertIn("up to date", out)

    def test_a_changed_file_is_caught_under_the_same_version(self):
        code, out, err = self.install()
        self.assertEqual(0, code, err)
        victim = os.path.join(self.install_root, "skills", "text-eval", "SKILL.md")
        write(victim, read(victim) + "\nhand edit\n")
        code, out, err = self.update("--source", ROOT, "--check")
        self.assertEqual(1, code, err)
        self.assertIn("would change", out)

    def test_check_writes_nothing(self):
        self.install()
        before = []
        for current, _dirs, files in os.walk(self.install_root):
            for name in files:
                path = os.path.join(current, name)
                before.append((path, os.path.getsize(path)))
        code, out, err = self.update("--source", ROOT, "--check")
        self.assertIn(code, (0, 1), err)
        self.assertIn("update:", out)
        after = []
        for current, _dirs, files in os.walk(self.install_root):
            for name in files:
                path = os.path.join(current, name)
                after.append((path, os.path.getsize(path)))
        self.assertEqual(sorted(before), sorted(after), "--check changed the install")


class NewerRelease(Base):
    """The defect: `--check` compared with the local checkout only, so an old install beside an old
    checkout was called up to date while a newer release was out."""

    def setUp(self):
        super(NewerRelease, self).setUp()
        self.bare, self.work = self.git_tree("0.9.0")
        # In step with the checkout: the dry run of its installer would write nothing.
        write(os.path.join(self.work, "install"), "#!/bin/sh\nexit 0\n")
        write(os.path.join(self.install_root, "VERSION"), "0.9.0\n")

    def tag(self, *names, **where):
        for name in names:
            self.git(self.work, "push", where.get("to", "origin"), "HEAD:refs/tags/" + name)

    def check(self, *args):
        return self.update("--source", self.work, "--check", *args)

    def files(self):
        found = {}
        for top in (self.work, self.config, self.home, self.bare):
            for current, _dirs, names in os.walk(top):
                for name in names:
                    with open(os.path.join(current, name), "rb") as handle:
                        found[os.path.join(current, name)] = handle.read()
        return found

    def fake_git(self, case):
        fake = os.path.join(self.tmp, "fake")
        write(os.path.join(fake, "git"), "#!/bin/sh\ncase \" $* \" in %s;; esac\nexec '%s' \"$@\"\n"
              % (case, shutil.which("git")))
        os.chmod(os.path.join(fake, "git"), 0o755)
        self.env["PATH"] = fake + os.pathsep + os.environ["PATH"]

    def test_a_newer_tag_is_said_and_nothing_is_written(self):
        self.tag("0.2.0", "0.10.0")
        before = self.files()
        code, out, err = self.check()
        self.assertEqual(1, code, out + err)
        self.assertIn("update: release 0.10.0 is out on origin, and the source has 0.9.0", out)
        self.assertNotIn("up to date", out)
        self.assertNotIn("local checkout only", out)
        self.assertEqual(before, self.files())

    def test_only_a_newer_version_tag_counts(self):
        self.tag("0.8.0", "0.9.0", "v9.9.9", "9.9.9-rc1", "9.9", "old/9.9.9", "1%s.0.0" % ("0" * 20),
                 "0.9.1")
        self.assertIn("release 0.9.1 is out", self.check()[1])
        self.git(self.work, "push", "origin", ":refs/tags/0.9.1")
        code, out, err = self.check()
        self.assertEqual((0, True, False), (code, "update: up to date" in out, "is out" in out), out + err)
        self.assertNotIn("local checkout only", out)

    def test_a_local_difference_does_not_hide_it(self):
        self.tag("1.0.0")
        write(os.path.join(self.install_root, "VERSION"), "0.8.0\n")
        for line in ("update: 0.8.0 -> 0.9.0 available", "update: not installed here"):
            code, out, err = self.check()
            self.assertEqual(1, code, err)
            self.assertIn(line, out)
            self.assertIn("release 1.0.0 is out", out)
            shutil.rmtree(self.install_root, True)

    def test_the_remote_the_branch_follows_is_asked(self):
        other = os.path.join(self.tmp, "upstream.git")
        self.git(self.tmp, "init", "--bare", other)
        self.git(self.work, "remote", "add", "upstream", other)
        self.git(self.work, "push", "upstream", "HEAD")
        self.tag("1.0.0", to="upstream")
        self.assertEqual(0, self.check()[0])
        self.git(self.work, "push", "-u", "upstream", "HEAD")
        code, out, _err = self.check()
        self.assertEqual((1, True), (code, "release 1.0.0 is out on upstream" in out), out)

    def test_the_advice_works_from_another_branch_or_none(self):
        """It said to run `owf update`, whose pull fails there or brings another branch."""
        self.push_version(self.bare, "0.10.0")
        self.git(os.path.join(self.tmp, "other"), "push", "origin", "HEAD:refs/tags/0.10.0")
        main = self.git(self.work, "symbolic-ref", "--short", "HEAD").strip()
        self.assertIn("the source has 0.9.0; run `owf update`", self.check()[1])
        for known in (False, True):
            if known:
                self.git(self.work, "remote", "set-head", "origin", main)
            for name, there in (("detached", ["checkout", "--detach"]), ("side", ["checkout", "-B", "side"]),
                                ("pushed", ["push", "-u", "origin", "HEAD:side"])):
                self.git(self.work, *there)
                code, out, _err = self.check()
                advice = re.search("Run (git -C .* switch .*), then `owf update`", out)
                self.assertEqual((1, True), (code, bool(advice)), out)
            code, out, err = run(["sh", "-c", advice.group(1)], env=self.env)
            self.assertEqual(0, code, err)
            self.assertIn("the source has 0.9.0; run `owf update`", self.check()[1])
        self.assertEqual("0.10.0\n", self.pulled())

    def advised(self):
        """Do what the report says, as it is written, and see that the update then brings the release."""
        out = self.check()[1]
        advice = re.search("Run (git -C .*), then `owf update`", out)
        self.assertTrue(advice, out)
        code, _out, err = run(["sh", "-c", advice.group(1)], env=self.env)
        self.assertEqual(0, code, (advice.group(1), err))
        self.assertEqual("0.10.0\n", self.pulled())
        self.git(self.work, "reset", "--hard", "HEAD~1")
        write(os.path.join(self.work, "install"), "#!/bin/sh\nexit 0\n")
        write(os.path.join(self.install_root, "VERSION"), "0.9.0\n")
        return advice.group(1)

    def released(self):
        """0.10.0 is out on the default branch of origin. Returns that branch."""
        self.push_version(self.bare, "0.10.0")
        self.git(os.path.join(self.tmp, "other"), "push", "origin", "HEAD:refs/tags/0.10.0")
        return self.git(self.work, "symbolic-ref", "--short", "HEAD").strip()

    def test_the_right_branch_that_follows_nothing(self):
        """It said to switch to a placeholder, or to the branch that was checked out already."""
        main = self.released()
        follow = "git -C %s branch --set-upstream-to=origin/%s" % (os.path.realpath(self.work), main)
        for known in (False, True):
            if known:
                self.git(self.work, "remote", "set-head", "origin", main)
            self.git(self.work, "branch", "--unset-upstream")
            self.assertEqual(follow, self.advised())
            self.git(self.work, "branch", "--unset-upstream")
            self.git(self.work, "checkout", "-B", "side")
            self.assertEqual("git -C %s switch %s && %s" % (os.path.realpath(self.work), main, follow), self.advised())

    def test_a_branch_that_follows_another_one_there(self):
        """Without origin/HEAD it said to run `owf update`, which pulls origin/side for ever."""
        main = self.released()
        self.git(self.work, "checkout", "-b", "side")
        self.git(self.work, "push", "-u", "origin", "side")
        self.assertTrue(self.advised().endswith(" switch " + main))
        self.git(self.work, "checkout", "side")
        self.git(self.work, "branch", "-D", main)
        self.git(self.work, "remote", "add", "second", self.bare)
        self.git(self.work, "fetch", "second")
        self.assertTrue(self.advised().endswith(" switch -c %s --track origin/%s" % (main, main)))
        self.git(self.work, "checkout", "side")
        self.git(self.work, "branch", "-D", main)
        self.git(self.work, "update-ref", "-d", "refs/remotes/origin/" + main)
        self.assertIn("Fetch the branch %s of origin, switch to it, then `owf update`" % main, self.check()[1])

    def test_a_right_branch_that_nobody_names_is_said_to_be_unknown(self):
        self.released()
        for name in ("none", "-x", "a\x1b[31m"):
            write(os.path.join(self.bare, "HEAD"), "ref: refs/heads/%s\n" % name)
            for there, says in ((["checkout", "-B", "side"], "what is checked out follows none"),
                                (["push", "-u", "origin", "side"], "`owf update` pulls only side")):
                self.git(self.work, *there)
                code, out, err = self.check()
                self.assertEqual(1, code, out + err)
                self.assertIn("which branch of origin has it is not known here, and " + says, out)
                self.assertNotRegex(out, "<|git -C|\x1b")
            self.git(self.work, "branch", "--unset-upstream")

    def pulled(self):
        self.git(self.work, "checkout", "--", "install")
        self.update("--source", self.work)
        return read(os.path.join(self.work, "VERSION"))

    def test_without_an_answer_it_says_what_it_compared_with(self):
        shutil.move(self.bare, self.bare + ".gone")
        for why in ("origin gave no answer (", "there is no git remote to ask"):
            if "no git remote" in why:
                self.git(self.work, "remote", "remove", "origin")
            write(os.path.join(self.install_root, "VERSION"), "0.9.0\n")
            code, out, err = self.check()
            self.assertEqual((0, True), (code, "update: up to date" in out), out + err)
            self.assertIn("compared with the local checkout only: " + why, out)
            write(os.path.join(self.install_root, "VERSION"), "0.8.0\n")
            code, out, _err = self.check()
            self.assertEqual((1, True), (code, "local checkout only: " + why in out), out)

    def test_its_answer_holds_no_login(self):
        self.git(self.work, "remote", "set-url", "origin", "https://user:p@SECRET@127.0.0.1:1/x.git")
        self.env["GIT_ALLOW_PROTOCOL"] = "https"
        self.assertRegex(self.check()[1], "origin gave no answer .*https://127.0.0.1:1/x")

    def test_a_remote_that_keeps_silent_is_not_waited_for(self):
        self.fake_git("*' ls-remote '*) sleep 30")
        code, out, err = run([sys.executable, "-c",
                              "import sys, time; sys.path.insert(0, sys.argv[1]); from owf.audit import publish\n"
                              "publish.REMOTE_LIMIT, begin = 1, time.time()\n"
                              "print(publish.newer(sys.argv[2], ['origin'], '0.9.0'), time.time() - begin < 15)",
                              ROOT, self.work], env=self.env)
        self.assertEqual("(None, 'origin', 'origin gave no answer (no answer in 1 seconds)', None) True", out.strip(), err)

    def test_a_git_that_fails_is_not_up_to_date(self):
        for broken in ("rev-parse", "remote"):
            self.fake_git("*' %s '*) exit 128" % broken)
            write(os.path.join(self.install_root, "VERSION"), "0.9.0\n")
            code, out, err = self.check()
            self.assertEqual((2, False), (code, "up to date" in out), (broken, out, err))
            self.assertIn("git cannot read the repository", out)
            write(os.path.join(self.install_root, "VERSION"), "0.8.0\n")
            code, out, err = self.check()
            self.assertEqual((1, True, True), (code, "0.8.0 -> 0.9.0" in out, "git cannot read" in out), (broken, out, err))
            code, out, err = self.update("--source", self.work, "--dry-run")
            self.assertEqual((1, True, ""), (code, "git cannot read" in err, "".join(
                line for line in out.splitlines() if line.startswith("would"))), (broken, out, err))

    def test_a_copy_of_the_command_alone_still_compares(self):
        self.tag("1.0.0")
        lone = os.path.join(self.tmp, "lone", "bin", "owf")
        write(lone, read(OWF))
        code, out, err = run([sys.executable, lone, "update", "--source", self.work, "--check"],
                             env=self.env, cwd=self.tmp)
        self.assertEqual((0, True), (code, "local checkout only: cannot load owf/audit" in out), out + err)


class Pull(Base):
    def test_a_fast_forward_pull_lands_the_new_version(self):
        bare, work = self.git_tree("0.2.0")
        self.push_version(bare, "0.3.0")
        code, out, err = self.update("--source", work)
        self.assertEqual(0, code, err)
        self.assertIn("pulling", out)
        self.assertIn("0.3.0", read(os.path.join(self.install_root, "VERSION")))
        self.assertEqual("0.3.0\n", read(os.path.join(work, "VERSION")))

    def test_a_dirty_tree_stops_before_the_install(self):
        _bare, work = self.git_tree("0.2.0")
        write(os.path.join(work, "NOTES.md"), "uncommitted\n")
        code, _out, err = self.update("--source", work)
        self.assertEqual(1, code)
        self.assertIn("uncommitted", err)
        self.assertIn("not touched", err)
        self.assertFalse(os.path.exists(self.install_root),
                         "the install ran despite the dirty tree")

    def test_a_git_that_fails_stops_before_the_install(self):
        """A failed answer read as no repository, no remote or a clean tree, and the install went on."""
        _bare, work = self.git_tree("0.2.0")
        fake = os.path.join(self.tmp, "fake")
        os.makedirs(fake)
        real = shutil.which("git")
        for broken in ("rev-parse", "remote", "status"):
            with open(os.path.join(fake, "git"), "w") as handle:
                handle.write("#!/bin/sh\ncase \" $* \" in *' %s '*) exit 128;; esac\nexec '%s' \"$@\"\n"
                             % (broken, real))
            os.chmod(os.path.join(fake, "git"), 0o755)
            self.env["PATH"] = fake + os.pathsep + os.environ["PATH"]
            code, _out, err = self.update("--source", work)
            self.assertEqual((1, True), (code, "git cannot" in err), (broken, err))
            self.assertFalse(os.path.exists(self.install_root), broken)
        # The command it prints works as it stands, whatever the paths hold.
        with open(os.path.join(fake, "git"), "w") as handle:
            handle.write("#!/bin/sh\nexit 128\n")
        spaced, project = os.path.join(self.tmp, "my src"), os.path.join(self.tmp, "my 'project")
        shutil.move(work, spaced)
        os.makedirs(project)
        write(os.path.join(spaced, "install"), "#!/bin/sh\necho \"RAN in $PWD with $*\"\n")
        for scope, where in (("--project", os.path.realpath(project)), ("--user", "/")):
            code, out, err = self.update("--source", spaced, scope, cwd=project)
            self.assertEqual((1, True, False), (code, "its install script" in err, "RAN" in out + err), err)
            code, out, err = run(["sh", "-c", err.strip().splitlines()[-1]], env=self.env, cwd="/")
            self.assertEqual((0, "RAN in %s with %s" % (where, scope)), (code, out.strip()), err)

    def test_no_remote_installs_the_local_tree(self):
        work = os.path.join(self.tmp, "work")
        self.git(self.tmp, "init", work)
        write(os.path.join(work, "VERSION"), "0.2.1\n")
        write(os.path.join(work, "install"), FAKE_INSTALL)
        os.chmod(os.path.join(work, "install"), 0o755)
        self.git(work, "add", "VERSION", "install")
        self.git(work, "commit", "-m", "initial")
        code, out, err = self.update("--source", work)
        self.assertEqual(0, code, err)
        self.assertIn("no git remote", out)
        self.assertEqual("0.2.1\n", read(os.path.join(self.install_root, "VERSION")))

    def test_a_dry_run_pulls_nothing_and_installs_nothing(self):
        bare, work = self.git_tree("0.2.0")
        self.push_version(bare, "0.3.0")
        code, out, err = self.update("--source", work, "--dry-run")
        self.assertEqual(0, code, err)
        self.assertIn("would pull", out)
        self.assertIn("--dry-run", out)
        self.assertEqual("0.2.0\n", read(os.path.join(work, "VERSION")))
        self.assertFalse(os.path.exists(self.install_root),
                         "a dry run ran the installer for real")

    def test_a_pull_that_cannot_fast_forward_leaves_the_install_alone(self):
        bare, work = self.git_tree("0.2.0")
        self.push_version(bare, "0.3.0")
        write(os.path.join(work, "VERSION"), "0.2.0-local\n")
        self.git(work, "add", "VERSION")
        self.git(work, "commit", "-m", "a local commit that diverges")
        code, _out, err = self.update("--source", work)
        self.assertEqual(1, code)
        self.assertIn("pull failed", err)
        self.assertFalse(os.path.exists(self.install_root),
                         "the install ran after a failed pull")


class WhichCopy(Base):
    """The defect, measured on 0.7.0: run from a project's copy, `owf update` printed that copy's
    version as the installed one and then wrote the user copy."""

    def setUp(self):
        super(WhichCopy, self).setUp()
        self.project = os.path.join(self.tmp, "project")
        os.makedirs(self.project)
        for scope in ("--project", "--user"):
            code, out, err = run(["bash", INSTALL, scope, "--quiet"], env=self.env, cwd=self.project)
            self.assertEqual(0, code, out + err)
        self.copies = {"project": os.path.join(self.project, ".opencode"), "user": self.install_root}
        for name, root in self.copies.items():
            write(os.path.join(root, "VERSION"), "0.0.%d\n" % len(name))

    def owf(self, copy, *args):
        # From a third folder: where the command is run must not decide which copy is written.
        return run([sys.executable, os.path.join(self.copies[copy], "bin", "owf"), "update",
                    "--source", ROOT] + list(args), env=self.env, cwd=self.tmp)

    def versions(self):
        return dict((name, read(os.path.join(root, "VERSION")).strip())
                    for name, root in self.copies.items())

    def test_each_copy_checks_and_names_itself(self):
        for name, root in self.copies.items():
            code, out, _ = self.owf(name, "--check")
            self.assertEqual(1, code)
            self.assertIn("installed   %s (0.0.%d)" % (root, len(name)), out)
            out = self.owf(name, "--dry-run")[1]
            self.assertIn("would write  %s/VERSION" % root, out)
            other = self.copies["user" if name == "project" else "project"]
            self.assertNotIn("would write  %s/" % other, out)

    def test_a_flag_chooses_the_other_copy(self):
        self.assertIn("installed   %s (" % self.install_root, self.owf("project", "--user", "--check")[1])
        out = run([sys.executable, os.path.join(self.install_root, "bin", "owf"), "update", "--source",
                   ROOT, "--project", "--dry-run"], env=self.env, cwd=self.project)[1]
        self.assertIn("would write  %s/VERSION" % self.copies["project"], out)

    def test_a_project_copy_beside_a_user_copy_says_which_one_runs(self):
        self.assertIn("the user copy's plugin runs", self.owf("project", "--check")[1])
        self.assertNotIn("plugin runs", self.owf("user", "--check")[1])

    def test_a_project_whose_folder_is_a_link_updates_that_project(self):
        shared = os.path.join(self.tmp, "shared-folder")
        os.rename(self.copies["project"], shared)
        os.symlink(shared, self.copies["project"])
        code, out, _ = self.owf("project", "--check")
        self.assertIn("installed   %s (0.0.7)" % self.copies["project"], out)
        link = os.path.join(self.tmp, "owf-link")
        os.symlink(os.path.join(self.copies["project"], "bin", "owf"), link)
        out = run([sys.executable, link, "update", "--source", ROOT, "--check"], env=self.env,
                  cwd=self.tmp)[1]
        self.assertIn("installed   %s (0.0.7)" % self.copies["project"], out)

    def test_a_user_folder_that_is_a_link_is_still_the_user_copy(self):
        dotfiles = os.path.join(self.tmp, "dotfiles", ".opencode")
        os.makedirs(os.path.dirname(dotfiles))
        os.rename(self.install_root, dotfiles)
        os.symlink(dotfiles, self.install_root)
        self.assertIn("installed   %s (0.0.4)" % self.install_root, self.owf("user", "--check")[1])

    def test_the_help_says_which_copy(self):
        out = self.owf("user", "--help")[1]
        self.assertIn("the copy this command was started from", out)
        self.assertIn("current folder's .opencode", out)

    def test_the_update_writes_the_copy_it_printed(self):
        source = self.source_tree()
        write(os.path.join(source, "install"), "#!/bin/sh\necho \"$1 $PWD\"\n")
        out = run([sys.executable, os.path.join(self.copies["project"], "bin", "owf"), "update",
                   "--source", source], env=self.env, cwd=self.tmp)[1]
        self.assertIn("--project %s\n" % os.path.realpath(self.project), out)


class Refusals(Base):
    def test_an_installed_host_needs_a_source(self):
        installed = os.path.join(self.tmp, "installed")
        write(os.path.join(installed, "VERSION"), "0.2.0\n")
        write(os.path.join(installed, "bin", "owf"), read(OWF))
        code, _out, err = run([sys.executable, os.path.join(installed, "bin", "owf"),
                               "update"], env=self.env)
        self.assertEqual(2, code)
        self.assertIn("--source", err)

    def test_a_directory_without_a_version_is_not_a_source_tree(self):
        empty = os.path.join(self.tmp, "empty")
        os.makedirs(empty)
        code, _out, err = self.update("--source", empty)
        self.assertEqual(2, code)
        self.assertIn("not a source tree", err)

    def test_an_unknown_argument_is_refused(self):
        code, _out, err = self.update("--nonsense")
        self.assertEqual(2, code)
        self.assertIn("unknown argument", err)


if __name__ == "__main__":
    unittest.main(verbosity=2)
