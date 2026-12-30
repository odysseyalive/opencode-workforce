"""`owf release`: cut a version, write its note from the git subjects, and say what /wrap publishes.

`--review` prints the census and writes nothing; `--bump patch|minor|major` or an explicit version
writes `VERSION` and creates `changes/<version>.md` without rewriting an existing note.

For /wrap, and only read: `--state` says where the project stands with its last release, what a
push would publish and what is in the way; `--ready` prints what the publishing commands of
owf/commands/wrap.md need, or why nothing may be published. `--draft DIR` takes the note, the
summary and the version lines from files. Nothing here commits, tags or pushes.

Ported from pi-workforce 207d167 (pwf/bin/release_engine.py). `release.py` beside this file is
something else, the release state of a handbook. Python 3.6 floor (owf/platform.md).
"""
import hashlib
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile

from owf.audit import gitsafe, ledger

NUMBER = r"\d+\.\d+\.\d+"
STAGED_AND_CHANGED = "[AMRC][MD]"  # the two letters of git status
BUMPS = ("patch", "minor", "major")
LIMIT = 90  # seconds for one question to git or gh
REMOTE_LIMIT = 20  # for a question of `owf update --check`, which /owf asks at every status
# A remote's address can name a program of its own; only these may carry a question to it.
PROTOCOLS = "file:git:http:https:ssh"
# The signature at the end of a tag. Its lines have no room for words.
SIGNATURE = re.compile(r"^-----BEGIN ((?:PGP|SSH) SIGNATURE|PGP MESSAGE|SIGNED MESSAGE)-----\n"
                       r"(?:Version: GnuPG v[\d.]+\n)?(?:[A-Za-z0-9+/=]*\n)*-----END \1-----\s*\Z", re.M)
# How the user reads the commits. The settings that leave a part out are outranked here, as in `commits`.
SHOW = ("git --no-replace-objects -c log.showRoot=true -c diff.relative=false log -p -c --pretty=fuller "
        "--no-ext-diff --no-textconv --ignore-submodules=none")


def ask(command, root, env=None, limit=None, preexec=None):
    """(exit code, output, first line of the error). 127: no such program, 124: no answer."""
    limit = LIMIT if limit is None else limit
    env = dict(env or os.environ, GIT_TERMINAL_PROMPT="0", GIT_LITERAL_PATHSPECS="1",
               # What git shows in the place of a commit is not what a push sends.
               GIT_NO_REPLACE_OBJECTS="1", GH_PROMPT_DISABLED="1")
    # Files, not pipes: a helper that stays behind and holds a pipe would be waited for.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            proc = subprocess.Popen(command, cwd=root, env=env, stdin=subprocess.DEVNULL,
                                    stdout=out, stderr=err, start_new_session=True,
                                    preexec_fn=preexec)
        except OSError as error:
            return 127, "", str(error)
        try:
            proc.wait(timeout=limit)
        except BaseException as stop:
            # Its helpers too, or ssh outlives the limit. After a good end they stay: git keeps a
            # login in one.
            if hasattr(os, "killpg"):
                os.killpg(proc.pid, signal.SIGKILL)
            else:     # Windows
                proc.kill()
            proc.wait()
            if not isinstance(stop, subprocess.TimeoutExpired):
                raise
            return 124, "", "no answer in %d seconds" % limit
        out.seek(0)
        err.seek(0)
        lines = err.read().decode("utf-8", "replace").strip().splitlines()
        return proc.returncode, out.read().decode("utf-8", "replace"), lines[0] if lines else ""


def ask_git(root, args, limit=None):
    """`ask` for one git call that reads no working tree. Only ls-remote may reach a remote."""
    # Settings the user gives in the environment count for the push, so they must for the look: one
    # that rewrites an address sent the push to a remote that was never asked.
    more = {name: value for name, value in os.environ.items()
            if re.match(r"GIT_CONFIG_(COUNT|PARAMETERS|(KEY|VALUE)_\d+)\Z", name)}
    if args[0] == "ls-remote":
        more["GIT_ALLOW_PROTOCOL"] = os.environ.get("GIT_ALLOW_PROTOCOL", PROTOCOLS)
        # The push that follows uses these, so the question before it must as well.
        for name in ("GIT_SSH", "GIT_SSH_COMMAND", "GIT_ASKPASS"):
            if name in os.environ:
                more[name] = os.environ[name]
    command, env = gitsafe.command(root, args, more)
    return ask(command, root, env, limit,
               gitsafe.limit_memory if gitsafe.resource else None)


def git(root, *args):
    """Output of one git call, or None. `status` and `grep` read the working tree, where a filter of
    the project's config runs, so they are the user's own command and not gitsafe's."""
    if args[0] in ("status", "grep"):
        code, out, _ = ask(["git", "-C", root] + list(args), root)
    else:
        code, out, _ = ask_git(root, list(args))
    return out if code == 0 else None


def newer(root, remotes, version):
    """(the newest N.N.N tag above `version` on the remote `root` pulls from, or None; that remote;
    why it is not known, or ""; what `first` says about that release). For `owf update --check`."""
    if not remotes:
        return None, "", "there is no git remote to ask", None
    branch = (git(root, "symbolic-ref", "-q", "HEAD") or "").strip()
    follow = {row[0]: row[1:] for row in (line.split("\0") for line in (git(
        root, "for-each-ref", "--format=%(refname)%00%(upstream:remotename)%00%(upstream:remoteref)",
        "refs/heads") or "").splitlines())}
    remote = next((name for name in (follow.get(branch, [""])[0], "origin") if name in remotes), remotes[0])
    if not re.match(NUMBER + r"\Z", version):
        return None, remote, "VERSION there is not N.N.N", None
    code, out, error = ask_git(root, ["ls-remote", "--refs", "--tags", "--", remote], REMOTE_LIMIT)
    if code:
        why = without_login(plain(error))[:200] or "exit %d" % code
        return None, remote, "%s gave no answer (%s)" % (remote, why), None
    # A tag of the remote is a stranger's text: only short numbers are read.
    tags = [tuple(int(part) for part in found) for found in
            re.findall(r"\trefs/tags/([0-9]{1,9})\.([0-9]{1,9})\.([0-9]{1,9})$", out, re.M)]
    last = max(tags or [(0, 0, 0)])
    if last <= tuple(int(part) for part in version.split(".")):
        return None, remote, "", None
    return "%d.%d.%d" % last, remote, "", first(root, remote, branch, follow)


def first(root, remote, branch, follow):
    """What has to come before `owf update`, whose pull brings only the branch that is followed here,
    or None when that is the remote's default branch. `follow`: {local branch: [remote, branch there]}."""
    known = "refs/remotes/%s/" % remote
    name = (git(root, "symbolic-ref", "-q", known + "HEAD") or "").strip().replace(known, "", 1)
    if not name:
        # Only a clone writes that down. The name is a stranger's text and goes into a command.
        out = ask_git(root, ["ls-remote", "--symref", "--", remote, "HEAD"], REMOTE_LIMIT)[1]
        found = re.search(r"^ref: refs/heads/((?!-)[^\x00-\x20\x7f-\x9f]+)\tHEAD$", out, re.M)
        name = found.group(1) if found else ""
    here = follow.get(branch, ["", ""])
    if not name:
        return "which branch of %s has it is not known here, and %s. Switch the source to a branch that follows " \
               "the right one, then run `owf update`" % (remote, "`owf update` pulls only %s"
                                                         % here[1].replace("refs/heads/", "", 1)
                                                         if here[0] == remote else "what is checked out follows none")
    local, right = "refs/heads/" + name, [remote, "refs/heads/" + name]
    if here == right:
        return None
    steps = []
    if branch != local:
        steps.append(["switch", name] if local in follow else ["switch", "-c", name, "--track", remote + "/" + name])
    if local in follow and follow[local] != right:
        steps.append(["branch", "--set-upstream-to=%s/%s" % (remote, name)])
    if follow.get(local) != right and git(root, "rev-parse", "-q", "--verify", known + name) is None:
        return "a pull from what is checked out there does not bring it. Fetch the branch %s of %s, switch to it, " \
               "then `owf update`" % (name, remote)
    return "a pull from what is checked out there does not bring it. Run %s, then `owf update`" % " && ".join(
        " ".join(shlex.quote(word) for word in ["git", "-C", root] + step) for step in steps)


def plain(text):
    return re.sub(r"[\x00-\x1f\x7f-\x9f]+", " ", text).strip()


def token(version):
    """The version as a word of its own: 1.2.3 is not in 11.2.3 and not in 1.2.3.4."""
    return re.compile(r"(?<![\d.])" + re.escape(version) + r"(?!\d|\.\d)")


def shape(text, version):
    """(words before the version, what stands between it and a summary) of a release's name,
    or None when the text is no name but a sentence."""
    found = re.match(r"((?:[^\s\d,:]+:? ){0,5}[^\s\d,:]*)" + re.escape(version) +
                     "(?:(:? ?[-\u2013\u2014]? )\\S.*)?$", text)
    return (found.group(1), found.group(2) or "") if found else None


def place(address):
    """Host and path of a repository's address, without a login: the same for https and for ssh."""
    scheme, _, rest = address.strip().rpartition("://")
    # A password can hold an @, and a token can stand in a query.
    rest = re.sub(r"\A[^/]*@|\?.*", "", rest) if scheme else re.sub(r"\A[^/@]*@", "", rest)
    if not scheme:
        rest = rest.replace(":", "/", 1)
    return re.sub(r"(\.git)?/*\Z", "", re.sub("//+", "/", rest)).lower()


def without_login(address):
    """An address, or a message of git that names one: git leaves a part of a password that holds an @."""
    return re.sub(r"(?<=://)[^/]*@|\?.*", "", address)


def named(form, version, summary):
    before, between = form
    return before + version + (between + summary if between and summary else "")


class Project(object):
    """What git, the remote and gh say about the project at `root`. Reads only."""

    def __init__(self, root):
        self.root = os.path.realpath(root)
        code, out, error = ask_git(self.root, ["rev-parse", "--show-prefix"])
        # The path of this folder inside its repository, or None when it is in none.
        self.prefix = out.strip() if code == 0 else None
        self.error = error
        self.stops, self.warnings = [], []

    def git(self, *args):
        """Output, or None when git fails, with the reason in `error`."""
        if args[0] in ("status", "grep"):
            command = ["git", "-C", self.root] + list(args)
            code, out, self.error = ask(command, self.root)
        else:
            code, out, self.error = ask_git(self.root, list(args))
        return out if code == 0 else None

    def path(self, name):
        return self.prefix + name

    def at(self, *args):
        """A git command for the user to type, which means this folder wherever it is typed."""
        return " ".join(shlex.quote(word) for word in ("git", "-C", self.root) + args)

    def changed(self, name):
        """The two letters of git status for a file of this folder, or "" when it is as committed."""
        found = self.git("status", "--porcelain", "--", name)
        return "??" if found is None else found[:2]

    def before(self, older, newer):
        return self.git("merge-base", "--is-ancestor", older, newer) is not None

    def version(self):
        """The committed version, or None with the reason in `stops`."""
        path = os.path.join(self.root, "VERSION")
        if self.prefix is None:
            self.stops.append("this folder is in no git repository." if "not a git repository" in self.error else
                              "git cannot read the repository here: %s" % plain(self.error))
        elif os.path.islink(path):
            self.stops.append("VERSION is a link. A release writes and commits a plain file: put one with the "
                              "version in its place and commit it.")
        elif not os.path.isfile(path):
            self.stops.append("there is no VERSION file in this folder. A release keeps the version there, "
                              "N.N.N alone on a line. Create it with the version that is out now and commit "
                              "it, or publish this project in its own way.")
        else:
            with open(path, "rb") as handle:
                now = plain(handle.read().decode("utf-8", "replace"))
            head = self.git("show", "HEAD:" + self.path("VERSION"))
            why = self.error
            if not re.match(NUMBER + r"\Z", now):
                self.stops.append("VERSION says %r, and a release needs N.N.N, such as 1.4.0." % now[:40])
            elif head is None and self.git("ls-tree", "HEAD", "--", "VERSION") is None and \
                    self.git("rev-list", "-n", "1", "--all") != "":
                self.stops.append("git cannot read VERSION in the last commit: %s" % plain(why))
            elif head is None:
                self.stops.append("VERSION is not committed yet. Commit it first.")
            elif head.strip() != now:
                note = "changes/%s.md" % now
                back = "Take it back with: " + self.at("restore", "--staged", "--worktree", "VERSION")
                # What is staged and was changed after that is in no other place.
                if re.match(r"[AM] \Z", self.changed(note)):
                    back += " && " + self.at("reset", "-q", "--", note)
                if re.match(STAGED_AND_CHANGED, self.changed("VERSION")):
                    back = "It is staged with another text: commit or stash VERSION first"
                self.stops.append(
                    "VERSION says %s and the last commit says %s: an earlier release was written and not "
                    "committed. %s "
                    "(remove the note %s when the release made it; git status shows other lines it changed)."
                    % (now, plain(head)[:40], back, note))
            else:
                return now
        return None

    def follows(self):
        """Where a push goes, without asking there: self.branch, self.target, self.remote, self.address, and
        all of it as words in self.goes. False with the reason in `stops`."""
        self.branch = (self.git("symbolic-ref", "--short", "HEAD") or "").strip()
        if not self.branch:
            self.stops.append("no branch is checked out here. Switch to the branch of the release."
                              if "not a symbolic ref" in self.error else
                              "git cannot say which branch is checked out here: %s" % plain(self.error))
            return False
        told = self.git("for-each-ref", "--format=%(upstream:remotename)%00%(upstream:remoteref)%00"
                        "%(push:remotename)", "refs/heads/" + self.branch) or "\0\0"
        self.remote, self.target, other = told.rstrip("\n").split("\0")
        self.target = self.target.replace("refs/heads/", "", 1)
        if self.remote in ("", ".") or not self.target:
            self.remote, self.target = "origin", self.branch
        if other not in ("", ".", self.remote):
            self.stops.append("a push from %s is set to go to %s (branch.%s.pushRemote or remote.pushDefault), and "
                              "the release would go to %s. Let the branch follow the one that is meant with git "
                              "branch --set-upstream-to, or take that setting out."
                              % (self.branch, without_login(other), self.branch, without_login(self.remote)))
            return False
        address = self.git("remote", "get-url", "--push", "--all", self.remote)
        if address is None:
            self.stops.append("there is no remote `%s` to push to. Add it with git remote add, or let the "
                              "branch follow one with git branch --set-upstream-to." % without_login(self.remote))
            return False
        self.address = address.splitlines()[0]
        if {place(line) for line in address.splitlines()} != {place(self.git("remote", "get-url", self.remote) or "")}:
            self.stops.append("%s is read from one repository and pushed to another (git remote -v), so what is "
                              "online cannot be checked. Give it one address, or let the branch follow another "
                              "remote." % self.remote)
            return False
        self.goes = plain(" ".join([self.branch, self.target, self.remote, place(self.address)]))
        return True

    def where(self):
        """`follows`, and then the remote is asked: self.online holds the refs there."""
        if not self.follows():
            return False
        self.online, self.default = {}, None
        refs = self.git("ls-remote", "--symref", self.remote, "HEAD", "refs/heads/*", "refs/tags/*")
        if refs is None:
            self.stops.append("%s does not answer: %s" % (self.remote, without_login(plain(self.error))))
            return False
        for line in refs.splitlines():
            value, _, name = line.partition("\t")
            if value.startswith("ref: "):
                self.default = value[5:].replace("refs/heads/", "", 1)
            elif name.endswith("^{}"):
                self.online[name[:-3]] = value
            else:
                self.online[name] = value
        self.head = (self.git("rev-parse", "HEAD") or "").strip()
        there = self.online.get("refs/heads/" + self.target)
        if there and not self.before(there, "HEAD"):
            # A rebase leaves out what was changed in a merge commit itself.
            merged = self.git("rev-list", "-n", "1", "--merges", "HEAD", "--not", "--remotes") != ""
            how = ["--no-rebase", "--no-edit"] if merged else ["--rebase"]
            pull, first = self.at("pull", *(how + [self.remote, self.target])), "Get"
            # No stash and pop in the command: with nothing left to keep, the pop would take an older stash
            # of the user. Asked as git pull asks it, so untracked files alone need nothing first.
            if self.git("status", "--porcelain", "--untracked-files=no", "--ignore-submodules=all") != "":
                first = "First commit or stash your changes, then get"
            self.stops.append("%s on %s has commits that are missing here: someone else pushed. %s them with: "
                              "%s, look at them, then run /wrap again." % (self.target, self.remote, first, pull))
        if self.default and self.target != self.default:
            self.warnings.append("this publishes from the branch %s. The default branch on %s is %s, and it "
                                 "will not have this release." % (self.target, self.remote, self.default))
        elif not self.default and there is None and self.online:
            self.warnings.append("%s does not say which branch is its default one." % self.remote)
        if self.target != self.branch:
            self.warnings.append("the local branch %s is pushed to %s on %s." % (self.branch, self.target, self.remote))
        if there is None and self.online:
            self.warnings.append("the branch %s is new on %s." % (self.target, self.remote))
        self.base = next((ref for ref in (there, self.online.get("refs/heads/%s" % self.default),
                                          "refs/remotes/%s/%s" % (self.remote, self.default))
                          if ref and self.git("rev-parse", "-q", "--verify", ref + "^{commit}")), None)
        return True

    def github(self):
        code, out, error = ask(["gh", "repo", "view", "--json", "nameWithOwner"], self.root)
        if code == 127:
            self.stops.append("the program gh is missing, and it creates the release: https://cli.github.com")
        elif code:
            self.stops.append("gh cannot work with this repository: %s. A missing login: gh auth login"
                              % plain(error).rstrip("."))
        else:
            name = str(self.json(out).get("nameWithOwner"))
            if not re.search("[/:]" + re.escape(name) + r"(\.git)?/?\Z", self.address, re.I):
                self.stops.append("gh would create the release in %s, and that is not where %s goes. Choose "
                                  "with: gh repo set-default" % (name, self.remote))
            else:
                return True
        return False

    @staticmethod
    def json(text):
        try:
            value = json.loads(text)
        except ValueError:
            value = None
        return value if isinstance(value, dict) else {}

    def published(self, tag=None):
        """The GitHub release of the tag, or the latest one; {} when there is none."""
        code, out, error = ask(["gh", "release", "view"] + ([tag] if tag else []) +
                               ["--json", "name,tagName,url,isDraft"], self.root)
        if code == 0:
            return self.json(out)
        if "not found" not in error:
            self.stops.append("gh cannot say whether a release is online: %s" % plain(error))
        return {}

    def forms(self, version):
        """How the last release named its commit, tag and tag message. With none: the bare version."""
        self.form = ("release ", "")
        for line in (self.git("log", "-20", "--format=%H%x00%s", "--", "VERSION") or "").splitlines():
            commit, _, subject = line.partition("\0")
            of = (self.git("show", commit + ":" + self.path("VERSION")) or "").strip()
            found = shape(subject, of) if re.match(NUMBER + r"\Z", of) else None
            if found:
                self.form = found
                break
        self.tags = [line.partition("\0")[::2] for line in (self.git(
            "for-each-ref", "--sort=-creatordate", "--format=%(refname)%00%(contents:subject)",
            "refs/tags") or "").splitlines()]
        self.tags = [(name[10:], said) for name, said in self.tags]
        # A tag of the version itself that is not online may be left over from a try.
        last = [(name, said) for name, said in self.tags
                if re.match("v?" + NUMBER + r"\Z", name)
                and (name.lstrip("v") != version or "refs/tags/" + name in self.online)]
        self.v = "v" if last and last[0][0].startswith("v") else ""
        self.message = (shape(last[0][1], last[0][0].lstrip("v")) if last else None) or ("release ", "")

    def title(self, release):
        """How the GitHub release `release` is called, as a form."""
        return shape(plain(release.get("name") or ""), str(release.get("tagName")).lstrip("v")) or (self.v, "")

    def other_version(self, version, folder):
        """What to say when the last release commit is named after another version than it holds, or "".
        It is no release then, and the next one would be such a commit again."""
        found = re.search(NUMBER, self.subject)
        name = shape(self.subject, found.group()) if found else None
        if not name or found.group() == version:
            return ""
        # Named as the last release was, or "release N.N.N". Any other sentence may name the version of
        # something else, and so may one that goes on after a space alone.
        words = [re.sub(r"\bv\Z", "", before.lower()) for before in (name[0], self.form[0], "release ")]
        if words[0] not in words[1:] or not (name[1].strip() or name[1] in ("", self.form[1])):
            return ""
        return ("the commit %s is called %r and holds %s in VERSION, not %s: a commit hook probably changed it. No "
                "release can be made while a hook changes VERSION, so stop that first. %s"
                % (self.commit[:7], self.subject[:80], version, found.group(), self.way_back(folder)))

    def renamed(self, version, folder):
        """What to say when the commit that `owf release --bump` prepared has lost the version in its name,
        or "". Nothing finds such a release again."""
        seen, _ = self.shown(folder)
        wrote = self.git("show", "%s:%s" % (noted(folder, "tree"), self.path("VERSION"))) or ""
        if not seen or self.git("rev-parse", self.commit + "^") != seen + "\n" or wrote.strip() != version:
            return ""
        return ("the release commit %s is called %r and not %r: a commit hook or an amend changed it. No release "
                "is found without its version in that name, so let the hook leave it there. %s"
                % (self.commit[:7], self.subject[:80], noted(folder, "message")[:80], self.way_back(folder)))

    def way_back(self, folder):
        """How to undo the release commit, in a sentence. A command is given only when it loses nothing now,
        and only one that git refuses as a whole when it would lose something by the time it is typed."""
        parents = (self.git("rev-list", "--parents", "-n", "1", self.commit) or "").split()[1:]
        pushed = self.base and self.before(self.commit, self.base)
        if pushed or len(parents) != 1:
            return ("The commit %sstays: commit VERSION again with the version that is out now, under a title that "
                    "names no version." % ("is online and " if pushed else ""))
        if self.head == self.commit:
            names = self.written(folder)
            tree, why = self.tree_without(names, parents[0])
            if why:
                return "Git cannot say how to take that commit back: %s." % why
            unsaved = [name for name in names if self.changed(name)]
            # The first part is for a file that was only touched, which git takes for a changed one. The second
            # holds only while this is the last commit. The third changes the files that the release wrote, and
            # stops before the first of them when one was changed since.
            command = self.at("update-index", "-q", "--refresh") + "; "
            command += " && ".join([self.at("merge-base", "--is-ancestor", "HEAD", self.commit),
                                    self.at("read-tree", "-m", "-u", self.commit, tree),
                                    self.at("update-ref", "HEAD", parents[0], self.commit)])
            command += " (what else was in it stays, staged)"
        else:
            over = self.written_over()
            if over:
                return ("To take that commit back, first move %s away: the commit took it out of git, and the way back "
                        "would write over it. Then run /wrap again: it gives the command." % ", ".join(over))
            unsaved = self.in_the_way()
            command = self.at("revert", "--no-edit", self.commit) + " (what else was in it goes too, and git keeps it in %s)" \
                % self.commit[:7]
        if unsaved:
            return ("To take that commit back, first commit or stash %s. Then run /wrap again: it gives the command."
                    % ", ".join(plain(name) for name in unsaved))
        return "Take that commit back with: %s." % command

    def written(self, folder):
        """VERSION, and the files of the release commit that are still as the release wrote them. A hook or
        an amend can have put work of the user into the others."""
        names = [line.replace(":(literal)", "", 1) for line in noted(folder, "made").splitlines()]
        blobs = [[self.git("rev-parse", "-q", "--verify", "%s:%s" % (tree, self.path(name)))
                  for tree in (noted(folder, "tree"), self.commit)] for name in names]
        return ["VERSION"] + [name for name, (wrote, holds) in zip(names, blobs)
                              if name != "VERSION" and wrote and wrote == holds]

    def tree_without(self, names, older):
        """(the tree of the release commit with these files as in the commit `older`, "") or ("", why not)."""
        calls = []
        for name in names:
            found = self.git("ls-tree", "-z", older, "--", name)
            if found is None:
                return "", plain(self.error)
            entry = found.partition("\t")[0].split()
            calls.append(["update-index", "--add", "--cacheinfo", "%s,%s,%s" % (entry[0], entry[2], self.path(name))]
                         if entry else ["update-index", "--force-remove", "--", name])
        return tree_from(self.root, self.commit, calls)

    def in_the_way(self):
        """The changed files that stop a revert of the release commit: all that is staged, and its own."""
        own = (self.git("diff-tree", "-r", "-z", "--name-only", self.commit + "^", self.commit) or "").split("\0")
        rows = iter((self.git("status", "--porcelain", "-z", "--untracked-files=no") or "").split("\0"))
        found = []
        for row in rows:
            if row[:1] in ("R", "C"):
                next(rows)      # the old name
            if row and (row[0] != " " or row[3:] in own):
                found.append(row[3:])
        return found

    def written_over(self):
        """The files that the release commit took out of git and that are still there. A revert puts the old
        ones back, also over a file that is ignored by now. A name that is no UTF-8 cannot be looked up here."""
        gone = self.git("diff-tree", "-r", "-z", "--name-only", "--diff-filter=D", self.commit + "^", self.commit) or ""
        found = []
        for name in gone.split("\0"):
            here = os.path.relpath(name, self.prefix or ".") if name else ""
            path = os.path.normpath(os.path.join(self.root, here))
            if name and ("\ufffd" in name or os.path.lexists(path)) and not self.git("ls-files", "--", here):
                found.append(plain(path))
        return found

    def last(self, version):
        """The release commit of the version, and what is missing of it online."""
        self.unfinished, self.release, self.untested = None, {}, ""
        found = self.git("log", "-1", "--format=%H%x00%s", "--", "VERSION")
        if found is None:
            self.stops.append("git cannot say which commit set the version: %s" % plain(self.error))
        self.commit, _, subject = (found or "").strip().partition("\0")
        self.subject = plain(subject)
        self.tag = next((v + version for v in ("v", "") if "refs/tags/" + v + version in self.online),
                        self.v + version)
        there = self.online.get("refs/tags/" + self.tag)
        ours = bool(there) and self.before(self.commit, there) and self.before(there, "HEAD")
        if ours:
            self.commit = there
            self.release = self.published(self.tag)
        folder = os.path.join(self.root, (self.git("rev-parse", "--git-path", "owf-wrap") or "").strip())
        other = "" if ours else self.other_version(version, folder)
        if other:
            self.stops.append(other)
            return
        if not token(version).search(subject) or \
                self.git("cat-file", "-e", "%s:%s" % (self.commit, self.path("changes/%s.md" % version))) is None:
            other = "" if ours or token(version).search(subject) else self.renamed(version, folder)
            self.stops += [other] if other else []
            return  # a version that this command did not release
        if there and not ours:
            text = "the tag %s is online on another commit, so the version %s is taken." % (self.tag, version)
            pushed = self.base and self.before(self.commit, self.base)
            if self.head == self.commit and not pushed:
                self.stops.append("%s %s After that, run /wrap again and choose another version."
                                  % (text, self.way_back(folder)))
            else:
                self.warnings.append(text)
        elif ours and self.release.get("isDraft"):
            self.stops.append("the release %s is a draft on GitHub. Publish it with: gh release edit %s --draft=false"
                              % (self.tag, self.tag))
        elif not self.release:
            self.unfinished = "the GitHub release" if ours else "the tag and the GitHub release"
            if not ours and self.published(self.tag):
                self.stops.append("GitHub has a release %s already, a draft or one whose tag is gone. Look at it "
                                  "with: gh release view %s. When nobody needs it: gh release delete %s"
                                  % (self.tag, self.tag, self.tag))
            local = self.git("rev-parse", "-q", "--verify", "refs/tags/" + self.tag)
            if local and not ours and self.git("rev-parse", "-q", "--verify", "refs/tags/%s^{commit}" % self.tag) \
                    != self.commit + "\n":
                self.stops.append("the local tag %s is not on the release commit %s. %s"
                                  % (self.tag, self.commit[:7], self.tag_away()))
            elif local and not ours and not self.plain_tag(named(self.message, version, self.summary(version))):
                self.stops.append("the local tag %s holds words that nobody was shown. %s"
                                  % (self.tag, self.tag_away()))
            self.push = [] if ours else ["refs/tags/" + self.tag]
            branch, tip = self.online.get("refs/heads/" + self.target), self.commit
            if not (branch and self.before(self.commit, branch)):
                # Only what the release holds, unless commits of others were merged on top of it.
                tip = self.commit if not branch or self.before(branch, self.commit) else self.head
                self.push.insert(0, "%s:refs/heads/%s" % (tip, self.target))
            self.tip = tip
            # The user saw everything up to `seen`, and the suites ran on it: more than the release commit
            # on top of it is news.
            self.seen, goes = self.shown(folder)
            news = self.git("rev-list", self.seen + ".." + tip) if self.seen else None
            alone = news == self.commit + "\n" and self.git("rev-parse", self.commit + "^") == self.seen + "\n"
            more = self.unknown(folder) if alone else ""
            if news != "" and not alone:
                self.untested = "the suites did not run on what would go online."
            elif more:
                self.untested = "the release commit %s holds what the release did not write: %s." % (
                    self.commit[:7], more)
            elif goes != self.goes:
                self.untested = "the last question did not name where this goes (branch, target, remote, " \
                                "repository): %s." % self.goes

    def summary(self, version):
        """The words after the version in the name of the release commit."""
        return self.subject.partition(version + self.form[1])[2] if self.form[1] else ""

    def tag_away(self):
        """A tag can be all that holds a commit, so it gets another name and is not lost."""
        old = self.tag + "-old"
        while old in [name for name, _ in self.tags]:
            old += "-old"
        # Not git tag: with tag.gpgSign it wants a message. The empty word: only when there is no such tag yet.
        return "Give it another name with: %s && %s" % (
            self.at("update-ref", "refs/tags/" + old, "refs/tags/" + self.tag, ""), self.at("tag", "-d", self.tag))

    def plain_tag(self, message):
        """True when the local tag brings nothing but the commit and this message."""
        if self.git("cat-file", "-t", "refs/tags/" + self.tag) == "commit\n":
            return True
        head, _, words = (self.git("cat-file", "tag", "refs/tags/" + self.tag) or "").partition("\n\n")
        return "\ntype commit\n" in head and SIGNATURE.sub("", words).strip() == message.strip()

    def said(self):
        """The whole message of the release commit."""
        return (self.git("log", "-1", "--format=%B", self.commit) or "").strip()

    def plain_message(self, wrote):
        """True when the message is the one that was written, but for the two lines that tools add and that
        say nothing new: a Change-Id, and a sign-off of the committer, whom the commit names anyway."""
        said = self.said()
        if not wrote or said == wrote:
            return bool(wrote)
        own = "Signed-off-by: " + (self.git("log", "-1", "--format=%cn <%ce>", self.commit) or "").strip()
        added = [line for line in said[len(wrote):].split("\n") if line]
        return said.startswith(wrote + "\n") and len({line.partition(":")[0] for line in added}) == len(added) and \
            all(line == own or re.match(r"Change-Id: I[0-9a-f]{40}\Z", line) for line in added)

    def shown(self, folder):
        """(the commit, where the push goes) that the file `head` of a draft names, or (None, "")."""
        name, _, goes = noted(folder, "head").partition(" ")
        known = re.match(r"[0-9a-f]{7,64}\Z", name) and self.git("rev-parse", "-q", "--verify", name + "^{commit}")
        return (known.strip(), goes.strip()) if known else (None, "")

    def unknown(self, folder):
        """What the release commit holds that `owf release --bump` did not write, or "". A hook or an
        amend can put more into it."""
        more = [] if self.plain_message(noted(folder, "message")) else ["its message"]
        wrote, have = noted(folder, "tree"), self.commit + "^{tree}"
        if not wrote or wrote + "\n" != self.git("rev-parse", have):
            for older in ([wrote] if re.match(r"[0-9a-f]{40,64}\Z", wrote) else []) + [self.commit + "^"]:
                names = self.git("diff-tree", "-r", "-z", "--name-only", "--ignore-submodules=none", older, have)
                if names:
                    more += [plain(name) for name in names.split("\0") if name]
                    break
            else:
                more.append("git does not say what")
        return ", ".join(more)

    def commits(self, span):
        """The commits of the span, each with its files, or None with the reason in `stops`."""
        found = self.git("log", "-c", "--name-only", "--ignore-submodules=none", "--format=%x00%h %s", span)
        if found is None:
            self.stops.append("git cannot list the commits %s: %s" % (span, plain(self.error)))
            return None
        return [[plain(line) for line in entry.splitlines() if line.strip()] for entry in found.split("\0")[1:]]


def noted(folder, name):
    """The text of a file of the draft, or "" when there is none."""
    try:
        with open(os.path.join(folder, name), "rb") as handle:
            return handle.read().decode("utf-8", "replace").strip()
    except OSError:
        return ""


def bumped(version, bump):
    major, minor, patch = [int(part) for part in version.split(".")]
    return {"major": "%d.0.0" % (major + 1), "minor": "%d.%d.0" % (major, minor + 1),
            "patch": "%d.%d.%d" % (major, minor, patch + 1)}[bump]


def look(root):
    # Ended from outside, it ends what it started as well.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    project = Project(root)
    version = project.version()
    if project.prefix is not None and project.where() and project.github() and version:
        project.forms(version)
        project.last(version)
    else:
        project.unfinished, project.untested = None, ""
        version = None
    return project, version


def state(root):
    """The report of --state. Exit 1 when a release cannot go on."""
    project, version = look(root)
    if version:
        report(project, version)
    for line in project.warnings:
        print("WARN     " + line)
    if project.unfinished:
        rest = int((project.git("rev-list", "--count", project.tip + ".." + project.head) or "0"))
        print("UNFINISHED  %s is committed (%s), and %s %s missing online.%s" % (
            version, project.commit[:7], project.unfinished, "is" if "tag" not in project.unfinished else "are",
            " %d later commit%s here." % (rest, " stays" if rest == 1 else "s stay") if rest else ""))
    if project.untested:
        there = project.online.get("refs/heads/" + project.target)
        # Not when they are missing here: that is a STOP of its own.
        others = (project.commits(project.seen + ".." + there)
                  if project.seen and there and project.before(there, "HEAD") else None) or []
        print("UNTESTED    %s%s" % (project.untested, " Commits of others in it:" if others else ""))
        listed(others)
        # The user is asked about this commit, so its message stands here as it would go online.
        listed([["message of %s:" % project.commit[:7]] + [plain(line) for line in project.said().splitlines()]])
    for line in project.stops:
        print("STOP     " + line)
    return 1 if project.stops else 0


def listed(commits):
    for lines in commits:
        print("  " + "\n      ".join(lines))


def report(project, version):
    print("version  %s, commit %s %s" % (version, project.commit[:7], project.subject))
    print("push     branch %s to %s on %s" % (project.branch, project.target, project.remote))
    if project.release:
        print("online   the tag %s and the release %s" % (project.tag, project.release.get("url")))
    for bump in BUMPS:
        new = bumped(version, bump)
        tag = project.v + new
        taken = "refs/tags/" + tag in project.online or tag in [name for name, _ in project.tags]
        written = os.path.exists(os.path.join(project.root, "changes", new + ".md"))
        print("%-8s %s%s%s" % (bump, new, " is taken: there is a tag %s" % tag if taken else "",
                               ", changes/%s.md is written already" % new if written else ""))
    rows = says(project, version)
    for path, number, text in rows[:40]:
        print("says %s  %s:%s: %s" % (version, path, number, plain(text)[:160]))
    if len(rows) > 40:
        print("says %s  in %d more lines: git grep -nF %s" % (version, len(rows) - 40, version))
    base, head = project.base, project.head[:12]
    span = "%s..%s" % (base[:12] if re.match("[0-9a-f]{40}", base) else base, head) if base else head
    commits = project.commits(span)
    print("head     %s %s" % (head, project.goes))
    print("unpushed %s, in full: %s %s" % ("not known" if commits is None else len(commits), SHOW, span))
    listed(commits or [])


def says(project, version):
    """(file, line number, text) of the tracked lines that hold the version, without VERSION and changes/."""
    found = project.git("grep", "-n", "-z", "-I", "-F", "--no-color", "--no-column", "--no-full-name",
                        "--no-recurse-submodules", "-e", version) or ""
    rows = [line.split("\0", 2) for line in found.split("\n") if line.count("\0") >= 2]
    return [row for row in rows if token(version).search(row[2]) and
            row[0] != "VERSION" and not row[0].startswith("changes/")]


def ready(root):
    """What the publishing block of wrap.md reads, one value on a line. Exit 1: publish nothing."""
    project, version = look(root)
    if project.untested and not project.stops:
        project.stops.append(project.untested + " Nobody was shown that. Run /wrap again: it shows it and asks.")
    if not project.stops and project.unfinished:
        latest = project.published()
        summary = project.summary(version)
        values = [project.tag, project.commit, project.remote, " ".join(project.push),
                  named(project.message, version, summary), named(project.title(latest), version, summary),
                  "%s:%s" % (project.commit, project.path("changes/%s.md" % version))]
    if project.stops or not project.unfinished:
        sys.stderr.write("Nothing was tagged or pushed.\n" + "".join(
            "STOP     %s\n" % line for line in project.stops or ["no release waits to be published."]))
        return 1
    print("\n".join(values))
    return 0


def draft(root, folder, version):
    """(note, commit message, {file: new lines}, hash of the draft), or a text that says what is wrong."""
    project = Project(root)
    current = project.version()
    if current is None:
        return project.stops[0]
    head = project.git("rev-parse", "HEAD")
    seen, goes = project.shown(folder)
    if head is None or seen != head.strip():
        return "the file head does not name the last commit here: one came in after the look. Run /wrap again"
    if not project.follows():
        return project.stops[0]
    if goes != project.goes:
        return ("a push would go from here to: %s (branch, target, remote, repository). The file head must hold all of "
                "the `head` line that was shown, and it says: %s. Run /wrap again" % (project.goes, plain(goes) or "nothing"))
    project.online = {}
    project.forms(current)
    texts = {"head": noted(folder, "head")}
    for name in ("note.md", "summary", "lines"):
        try:
            with open(os.path.join(folder, name), "rb") as handle:
                texts[name] = handle.read().decode("utf-8")
        except (OSError, UnicodeDecodeError) as error:
            if name == "note.md":
                return "the draft cannot be read: %s" % error
            texts[name] = ""
    note = re.sub(r"\A(# v?)" + NUMBER, lambda found: found.group(1) + version, texts["note.md"])
    if not note.strip() or "Not derivable from commit" in note:
        return "note.md is empty or still holds a placeholder"
    note = note.rstrip() + "\n"    # as a hook that looks after the end of a file leaves it
    path = "changes/%s.md" % version
    kept = os.path.join(project.root, path)
    if os.path.exists(kept):
        with open(kept, "rb") as handle:
            if handle.read().decode("utf-8", "replace").replace("\r\n", "\n").strip() != note.strip():
                return "%s is written already and says something else than the draft" % path
        if re.match(STAGED_AND_CHANGED, project.changed(path)):
            return "%s is staged and was changed after that, and the staged text would be lost. Stage all of it" % path
    for name in ["VERSION"] + ([] if os.path.exists(kept) else [path]):
        if project.changed(name):
            return "%s is a link or has changes that are not committed" % name
    summary = texts["summary"].strip()
    if summary != plain(summary) or (project.form[1] and not summary):
        return "the file summary must hold one line: %s" % named(project.form, version, "<summary>")
    files = {}
    tracked = [found[:2] for found in says(project, current)]
    for row in texts["lines"].split("\n"):
        row = row.strip()
        if not row:
            continue
        # path:number swaps the number; path:number: text gives the whole line, for a line whose
        # words are about the release and would else stay those of the last one.
        parts = re.match(r"(.+?):(\d+)(?:: (.*))?\Z", row)
        if not parts or list(parts.group(1, 2)) not in tracked:
            return "%s is no tracked line that says %s" % (row, current)
        name, number, whole = parts.groups()
        path = os.path.join(project.root, name)
        if os.path.realpath(path) != path or project.git("status", "--porcelain", "--", name) != "":
            return "%s is a link or has changes that are not committed" % name
        if whole is not None and not token(version).search(whole):
            return "the new text of %s:%s does not say %s" % (name, number, version)
        if name not in files:
            with open(path, "rb") as handle:
                files[name] = handle.read().split(b"\n")
        at = int(number) - 1
        old = files[name][at]
        if whole is None:
            files[name][at] = re.sub(token(current).pattern.encode(), version.encode(), old)
        else:
            files[name][at] = whole.encode("utf-8") + (b"\r" if old.endswith(b"\r") else b"")
        print("line     %s:%s: %s" % (name, number, plain(files[name][at].decode("utf-8", "replace"))))
    marks = project.git("ls-files", "-v", "-z", "--", "VERSION", "changes/%s.md" % version, *sorted(files))
    if marks is None:
        return "git cannot list the files of the release: %s" % plain(project.error)
    for mark, name in [(entry[0], entry[2:]) for entry in marks.split("\0") if entry]:
        if mark.islower() or mark == "S":
            return ("%s is marked so that git status hides its changes, and they would be published. Look at them "
                    "after git update-index --no-%s -- %s"
                    % (name, "skip-worktree" if mark in "sS" else "assume-unchanged", shlex.quote(name)))
    shown = hashlib.sha256(json.dumps(texts, sort_keys=True).encode("utf-8")).hexdigest()[:12]
    return note, named(project.form, version, summary), files, shown


def unwritable(root, path, drafted):
    """Why `path` cannot be written, or None. Asked for all files before the first is written, so
    that a release is never half written."""
    name = os.path.relpath(path, root)
    if not ledger.inside_root(root, path):
        return "%s leads outside the project" % name
    # Files of a draft are committed next, and git neither adds nor takes back what is behind a link.
    if drafted and os.path.realpath(path) != os.path.join(os.path.realpath(root), name):
        return "%s is a link or behind one, and git commits no file there" % name
    if os.path.isfile(path) and os.stat(path).st_nlink > 1:
        return "%s has %d hard links" % (name, os.stat(path).st_nlink)
    return None


def tree_with(root, names):
    """`tree_from` for HEAD with these files as they are now. Also ("", why) when `git add` refuses one, as
    it does outside of a sparse checkout."""
    code, _, error = ask(["git", "-C", root, "add", "--dry-run", "--force", "--"] + names, root)
    if code:
        return "", "git add: " + plain(error)
    return tree_from(root, "HEAD", [["update-index", "--add", "--"] + names])


def tree_from(root, commit, calls):
    """(the tree of the commit after these calls, "") or ("", why there is none). Made by git in an index
    of its own, so that line endings and filters count as in the commit that follows."""
    with tempfile.TemporaryDirectory(prefix="owf-index-") as folder:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(folder, "index"))
        for args in [["read-tree", commit]] + calls + [["write-tree"]]:
            code, out, error = ask(["git", "-C", root] + args, root, env)
            if code:
                return "", plain(error) or "git %s failed" % args[0]
    return out.strip(), ""


def write_all(root, files):
    """Write each (path, bytes). ([(path, bytes before or None)], "") or, when one cannot be written,
    ([], why), with those before it put back."""
    done = []
    for path, data in files:
        try:
            before = None
            if os.path.exists(path):
                with open(path, "rb") as handle:
                    before = handle.read()
            ledger.atomic_write(root, path, data, makedirs=True)
        except OSError as error:
            return [], "%s cannot be written (%s). %s" % (
                os.path.relpath(path, root), error.strerror or error, put_back(root, done))
        done.append((path, before))
    return done, ""


def put_back(root, done):
    left = []
    for path, before in done:
        try:
            if before is None:
                os.unlink(path)
            else:
                ledger.atomic_write(root, path, before)
        except OSError:
            left.append(os.path.relpath(path, root))
    return "These files could not be put back: %s" % ", ".join(left) if left else "All files are as before"


USAGE = ("usage: owf release [<version> | --bump patch|minor|major] [--root DIR] [--review] "
         "[--draft DIR [--shown HASH]]\n"
         "       owf release --state | --ready [--root DIR]")


def run(argv, in_repository):
    """Cut a version the way the upstream's wrap does: census, bump, note from the commits.

    The note is derived, not authored twice: the commit subjects since the last commit that
    touched VERSION are the change list. `--review` prints the census and writes nothing."""
    # The folder the command runs in. The folder of the installed `owf` is the config folder, and a
    # release of another project read and wrote the VERSION of that one.
    root = os.getcwd()
    version = None
    bump = None
    dry = False
    folder = None
    shown = None
    report_only = None
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg in ("--dry-run", "--review"):
            dry = True
        elif arg in ("--state", "--ready"):
            report_only = state if arg == "--state" else ready
        elif arg == "--draft":
            if not args:
                sys.stderr.write("owf release: --draft needs a directory\n")
                return 2
            folder = args.pop(0)
        elif arg == "--shown":
            if not args:
                sys.stderr.write("owf release: --shown needs the hash of the draft\n")
                return 2
            shown = args.pop(0)
        elif arg == "--root":
            if not args:
                sys.stderr.write("owf release: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg == "--bump":
            if not args:
                sys.stderr.write("owf release: --bump needs patch, minor or major\n")
                return 2
            bump = args.pop(0)
            if bump not in BUMPS:
                sys.stderr.write("owf release: --bump must be patch, minor or major\n")
                return 2
        elif arg in ("-h", "--help"):
            print(USAGE + "\n\n"
                  "Writes VERSION and a note built from the commit subjects since the last\n"
                  "VERSION change, in the current folder. An existing note is not rewritten.\n"
                  "--review prints the census and the note and writes nothing. --draft takes the\n"
                  "note (note.md), the summary for the commit (summary) and the lines that state\n"
                  "the version (lines, path:number or path:number: new line) from DIR, stops when\n"
                  "HEAD is not the commit in the file head there, and leaves the commit message\n"
                  "and the lists of files there. Its review prints a hash on the `draft` line, and\n"
                  "only the draft of the hash given with --shown is written. --state reports the\n"
                  "last release, what is not pushed yet and what is in the way; --ready prints\n"
                  "what /wrap needs to publish.\n"
                  "Both only read, and ask the remote and gh. Nothing here commits, tags or pushes.")
            return 0
        elif arg.startswith("-"):
            sys.stderr.write("owf release: unknown argument %r\n" % arg)
            return 2
        elif version is None:
            version = arg
        else:
            sys.stderr.write("owf release: one version at a time; got %r and %r\n" % (version, arg))
            return 2

    if report_only:
        if version or bump or dry or folder or shown:
            sys.stderr.write("owf release: --state and --ready stand alone\n")
            return 2
        return report_only(root)
    if not version and not bump:
        sys.stderr.write(USAGE + "\n")
        return 2
    if version and bump:
        sys.stderr.write("owf release: give a version or --bump, not both\n")
        return 2

    version_path = os.path.join(root, "VERSION")
    if not os.path.isfile(version_path):
        sys.stderr.write("owf release: no VERSION under %s\n" % root)
        return 2
    with open(version_path, "rb") as handle:
        current = handle.read().decode("utf-8", "replace")
    # What is written ends its lines as VERSION does: with core.safecrlf git refuses another ending.
    ending = "\r\n" if "\r\n" in current else "\n"
    current = current.strip()
    if not re.match(r"^\d+\.\d+\.\d+$", current):
        sys.stderr.write("owf release: VERSION is not N.N.N: %r\n" % current)
        return 2
    if bump:
        version = bumped(current, bump)
    elif not re.match(r"^\d+\.\d+\.\d+$", version):
        sys.stderr.write("owf release: %r is not a version (want N.N.N)\n" % version)
        return 2

    # The census: what this release would roll up, derived from git rather than remembered.
    base = git(root, "log", "-20", "--format=%H", "--", "VERSION")
    failed = base is None
    # The oldest of them with the version of now. A later one put it back after a release that was none,
    # and what came before that is not released yet.
    changes = (base or "").split()
    base = ([one for one in changes if (git(root, "show", one + ":./VERSION") or "").strip() == current] or
            changes[:1] or [""])[-1]
    if base:
        subjects = git(root, "log", "--format=%s", base + "..HEAD")
    else:
        subjects = git(root, "log", "--format=%s")
    commits = [line.strip() for line in (subjects or "").splitlines() if line.strip()]
    commits = [line for line in commits if not re.match("release v?" + NUMBER + r"(\Z|:| [-\u2013\u2014] )", line)]
    status = git(root, "status", "--porcelain", "--untracked-files=normal")
    if subjects is None and git(root, "rev-list", "-n", "1", "--all") == "":
        failed, subjects = False, ""    # git answered: there is no commit yet
    if (failed or subjects is None or status is None) and in_repository(root):
        sys.stderr.write("owf release: git failed, so what changed and whether the tree is clean is not "
                         "known\n")
        return 1
    dirty = len([line for line in (status or "").splitlines() if line.strip()])

    note_path = os.path.join(root, "changes", version + ".md")
    note = None
    if not os.path.exists(note_path):
        lines = ["# " + version, "", "## What changed", ""]
        if commits:
            for subject in commits:
                # A subject is displayed prose; the house scan treats an em-dash as a tell.
                lines.append("- " + subject.replace("\u2014", "-").replace("\u2013", "-"))
        else:
            lines.append("- _No commit subjects between the last version and this one; "
                         "write the change list by hand._")
        lines += ["", "## What it cost", "",
                  "_State any added model call, wait, or stored file. Not derivable from "
                  "commit subjects._", "", "## What was measured", "",
                  "_Name the probe or test that proves it. Not derivable from commit "
                  "subjects._", ""]
        note = "\n".join(lines)
    drafted = draft(root, folder, version) if folder else None
    if isinstance(drafted, str):
        sys.stderr.write("owf release: %s. Nothing was written.\n" % drafted)
        return 2
    if drafted and not dry and shown != drafted[3]:
        sys.stderr.write("owf release: this is not the draft that was shown. It changed since, for example by another "
                         "/wrap in this folder. Show it again with --review, and give the hash of its `draft` line "
                         "with --shown. Nothing was written.\n")
        return 2
    if drafted:
        print("commit   %s" % drafted[1])
        print("draft    %s" % drafted[3])
        if note is not None:
            note = drafted[0]
    if not dry:
        targets = [os.path.join(root, name) for name in drafted[2]] if drafted else []
        targets += [version_path] + ([note_path] if note is not None else [])
        for target in targets:
            why = unwritable(root, target, drafted)
            if why:
                sys.stderr.write("owf release: %s. Nothing was written.\n" % why)
                return 2
    print("release  %s -> %s%s" % (current, version,
                                   " (review, nothing written)" if dry else ""))
    print("commits  %d since the last VERSION change" % len(commits))
    print("tree     %s" % ("clean" if not dirty else "%d uncommitted" % dirty))
    for subject in commits[:12]:
        print("  - %s" % subject[:100])
    if dry:
        if note is None:
            print("note     changes/%s.md is written already and is kept:" % version)
            with open(note_path, "rb") as handle:
                note = handle.read().decode("utf-8", "replace")
        print("")
        print(note)
        return 0
    written = "changes/%s.md" % version
    files = [(os.path.join(root, name), b"\n".join(drafted[2][name])) for name in drafted[2]] if drafted else []
    files.append((version_path, (version + ending).encode("utf-8")))
    if note is not None:
        files.append((note_path, note.replace("\r\n", "\n").replace("\n", ending).encode("utf-8")))
    done = []
    try:
        if drafted:
            # First the list, so that a stop after any later write can be taken back.
            # A note that was there before is committed and never taken back.
            names = ["VERSION", written] + sorted(drafted[2])
            made = [name for name in names if name != written or note is not None]
            for listing, text in (("files", names), ("made", made)):
                with open(os.path.join(folder, listing), "wb") as handle:
                    handle.write("".join(":(literal)%s\n" % name for name in text).encode("utf-8"))
            with open(os.path.join(folder, "message"), "wb") as handle:
                handle.write((drafted[1] + "\n").encode("utf-8"))
        done, why = write_all(root, files)
        if drafted and not why:
            tree, why = tree_with(root, names)
            why = why and "git cannot add the files of the release (%s). %s" % (why, put_back(root, done))
            # What --ready compares the release commit with.
            with open(os.path.join(folder, "tree"), "wb") as handle:
                handle.write((tree + "\n").encode("utf-8"))
    except OSError as error:
        why = "the folder of the draft cannot be written (%s). %s" % (error.strerror or error, put_back(root, done))
    if why:
        sys.stderr.write("owf release: %s.\n" % why)
        return 2
    print("wrote   VERSION")
    if note is not None:
        print("wrote   changes/%s.md" % version)
    else:
        print("keep    changes/%s.md (already written)" % version)
    return 0
