"""gitsafe: git in a repository a stranger may have prepared. The Python side of owf/plugin/git.js.

The defects: a `.git` a project comes with can name programs for git to start (a file monitor, the
fetch of a missing object), and a link to /dev/zero at its alternates, commondir or grafts makes git
take all the memory there is.

No switch turns off a content filter, which `git diff` and `git status` run over changed files. A
call that makes git read the working tree asks `programs` first.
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
STARTS = re.compile(r"filter\..*\.(?:clean|smudge|process)\Z|diff\.external\Z"
                    r"|diff\..*\.(?:command|textconv)\Z", re.I | re.S)


def limit_memory():
    """Of this process, and of git when run before it starts. macOS refuses the limit."""
    try:
        hard = resource.getrlimit(resource.RLIMIT_AS)[1]
        most = MEMORY if hard == resource.RLIM_INFINITY else min(MEMORY, hard)
        resource.setrlimit(resource.RLIMIT_AS, (most, most))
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


def programs(root):
    """Why git may start a program of the project's when it reads the working tree, or "". What the
    user's own config names is theirs."""
    listed = run(root, ["config", "--list", "--name-only", "--show-scope", "-z"])
    if listed.returncode != 0:
        return "git cannot list its config here"
    words = listed.stdout.decode("utf-8", "replace").split("\0")
    for scope, name in zip(words[::2], words[1::2]):
        if scope not in ("system", "global", "command") and STARTS.match(name):
            return "the project's own git config names a program for git to start"
    # Git asks each submodule in a process that reads that one's config.
    files = run(root, ["ls-files", "-s", "-z"])
    if files.returncode != 0:
        return "git cannot list the files here"
    if any(row.startswith(b"160000 ") for row in files.stdout.split(b"\0")):
        return "the project has submodules, each with a git config of its own"
    return ""
