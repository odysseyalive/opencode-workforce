"""gitsafe: git in a repository a stranger may have prepared. The Python side of owf/plugin/git.js.

The defects: a `.git` a project comes with can name programs for git to start, and can make git take
all the memory there is.

The switches turn off what a switch can. The rest cannot be listed: a content filter, a hook named in
the config and an extension of the user's own filter were each found after the list seemed complete.
So `programs` accepts the settings known to be harmless and refuses every other one, and a call that
makes git read the working tree asks it first.
Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import os
import re
import subprocess

try:
    import resource
except ImportError:     # Windows
    resource = None

MEMORY = 1024 * 1024 * 1024
# These only say where the user's own config files are. Every other GIT_* variable is dropped before
# git is asked: GIT_DIR, GIT_INDEX_FILE and the rest point it at another repository.
ENV_KEPT = ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM")
SWITCHES = ["-c", "core.fsmonitor=false", "-c", "core.hooksPath=" + os.devnull,
            "-c", "safe.bareRepository=explicit", "-c", "log.showSignature=false",
            # An empty graft file makes git print a hint, which would be shown as an error's reason.
            "-c", "advice.graftFileDeprecated=false", "-c", "mailmap.file=",
            "-c", "core.packedGitWindowSize=32m", "-c", "core.packedGitLimit=256m"]
# Settings of a project that start nothing in a `diff` or a `status`, or that SWITCHES override.
HARMLESS = re.compile(
    r"(?:(?:remote|branch|user|author|committer|pull|push|fetch|merge|rebase|color|commit|tag|gc|gpg|init"
    r"|advice|url|http|credential|alias|include|includeif|submodule|rerere|maintenance|log|extensions)"
    r"\..*"
    r"|core\.(?:repositoryformatversion|filemode|bare|logallrefupdates|ignorecase|precomposeunicode"
    r"|symlinks|autocrlf|eol|safecrlf|fsync|fsyncmethod|hookspath|fsmonitor|untrackedcache|longpaths"
    r"|sharedrepository|abbrev|quotepath|compression|sparsecheckout|sparsecheckoutcone|editor|pager"
    r"|excludesfile|attributesfile|preloadindex|commitgraph|fscache|splitindex|checkstat|trustctime"
    r"|sshcommand|whitespace)"
    r"|diff\.(?:algorithm|renames|renamelimit|mnemonicprefix|noprefix|colormoved|colormovedws|context"
    r"|interhunkcontext|indentheuristic|wserrorhighlight|submodule|ignoresubmodules|tool|guitool)"
    r"|hook\..*\.event"    # alone it starts nothing; its `command` is refused
    r"|status\.(?:showuntrackedfiles|short|branch|renames|relativepaths|showstash|aheadbehind)"
    r"|lfs\.(?:.*\.)?(?:repositoryformatversion|url|access|locksverify))\Z", re.I | re.S)


def limit_memory():
    """Of this process and what it starts, or of git when run before it starts. macOS ignores it.

    The data, not the addresses: a filter of the user's own runs under it too, and git-lfs and node
    reserve far more addresses than they use."""
    try:
        hard = resource.getrlimit(resource.RLIMIT_DATA)[1]
        most = MEMORY if hard == resource.RLIM_INFINITY else min(MEMORY, hard)
        resource.setrlimit(resource.RLIMIT_DATA, (most, most))
    except (AttributeError, ValueError, OSError):
        pass


def run(root, args, more=None, timeout=30):
    """The finished process, with bytes in stdout and stderr. Raises what subprocess.run raises."""
    env = dict((k, v) for k, v in os.environ.items() if not k.startswith("GIT_") or k in ENV_KEPT)
    # A git too old for the first is allowed no protocol to fetch by. The last keeps `status` from
    # writing the index.
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="none", GIT_GRAFT_FILE=os.devnull,
               GIT_OPTIONAL_LOCKS="0", LC_ALL="C")
    env.update(more or {})
    return subprocess.run(["git", "-C", root] + SWITCHES + args, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=timeout,
                          preexec_fn=limit_memory if resource else None)


def plain(text):
    """A project chooses these words, and they could be a sentence that reads as an order."""
    return bool(re.match(r"[\w./@+=:%*-]{1,160}\Z", text))


def programs(root):
    """Why git may start a program of the project's when it reads the working tree, or "". What the
    user's own config names is theirs."""
    listed = run(root, ["config", "--list", "--show-scope", "-z"])
    if listed.returncode != 0:
        return "git cannot list its config here"
    words = listed.stdout.decode("utf-8", "replace").split("\0")
    for scope, entry in zip(words[::2], words[1::2]):
        name, _, value = entry.partition("\n")
        if scope in ("system", "global", "command") or HARMLESS.match(name):
            continue
        return "the project's own git config sets %s%s, which may start a program" % (
            name if plain(name) else "something with an unusual name",
            " to " + value if plain(value) else "")
    # Git asks each submodule in a process that reads that one's config.
    files = run(root, ["ls-files", "-s", "-z"])
    if files.returncode != 0:
        return "git cannot list the files here"
    if any(row.startswith(b"160000 ") for row in files.stdout.split(b"\0")):
        return "the project has submodules, and git starts what the config of each one names"
    return ""
