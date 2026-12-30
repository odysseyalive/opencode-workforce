"""gitsafe: git in a repository a stranger may have prepared. The Python side of owf/plugin/git.js.

The defects: a `.git` a project comes with can name programs for git to start, and can make git take
all the memory there is.

The switches turn off what a switch can. That does not cover a call that makes git read the working
tree, `diff` or `status`: content filters and hooks named in the config run there, and no list of such
settings held in review. So no such call is made through here.
Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import os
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
            # The user's own settings that leave files or words out of what a caller here reads.
            "-c", "diff.relative=false", "-c", "log.showRoot=true", "-c", "i18n.logOutputEncoding=UTF-8",
            "-c", "core.packedGitWindowSize=32m", "-c", "core.packedGitLimit=256m"]


def limit_memory():
    """Of this process and what it starts, or of git when run before it starts. macOS ignores it. The
    data, not the addresses: a big pack is mapped, and costs none of the first."""
    try:
        hard = resource.getrlimit(resource.RLIMIT_DATA)[1]
        most = MEMORY if hard == resource.RLIM_INFINITY else min(MEMORY, hard)
        resource.setrlimit(resource.RLIMIT_DATA, (most, most))
    except (AttributeError, ValueError, OSError):
        pass


def command(root, args, more=None):
    """(argv, environment) of one git call, for a caller that sets its own time limit."""
    env = dict((k, v) for k, v in os.environ.items() if not k.startswith("GIT_") or k in ENV_KEPT)
    # A git too old for the first is allowed no protocol to fetch by.
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="none", GIT_GRAFT_FILE=os.devnull,
               LC_ALL="C")
    env.update(more or {})
    return ["git", "-C", root] + SWITCHES + args, env


def run(root, args, more=None, timeout=30):
    """The finished process, with bytes in stdout and stderr. Raises what subprocess.run raises."""
    argv, env = command(root, args, more)
    return subprocess.run(argv, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=timeout,
                          preexec_fn=limit_memory if resource else None)
