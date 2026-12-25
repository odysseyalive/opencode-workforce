#!/usr/bin/env python3
"""Resolve the pinned `wf-task-tag` source by its recorded SHA-256.

The sibling `claude-workforce` checkout moves as upstream develops, so hashing its
working tree says nothing about the content `owf/data/task-kinds.json` pinned. The
content is read from the checkout only when its bytes hash to the recorded digest;
otherwise the history of the file is searched for the commit whose bytes do.

Python 3.6 floor (owf/platform.md § Header): no f-strings, no capture_output=, no text=.
"""

import hashlib
import os
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
REL = "workforce/bin/wf-task-tag"
SOURCE = os.path.normpath(os.path.join(ROOT, os.pardir, "claude-workforce", REL))


def pinned_bytes(expected):
    """Return the pinned file's bytes, or None when no sibling checkout carries them."""
    if os.path.exists(SOURCE):
        try:
            with open(SOURCE, "rb") as handle:
                current = handle.read()
            if hashlib.sha256(current).hexdigest() == expected:
                return current
        except OSError:
            pass
    git = shutil.which("git")
    repo = os.path.normpath(os.path.join(ROOT, os.pardir, "claude-workforce"))
    if not git or not os.path.isdir(repo):
        return None
    try:
        proc = subprocess.Popen(
            [git, "-C", repo, "log", "--format=%H", "--all", "--", REL],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        out, _ = proc.communicate()
    except Exception:
        return None
    for commit in (out or "").split():
        try:
            proc = subprocess.Popen(
                [git, "-C", repo, "show", commit + ":" + REL],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            data, _ = proc.communicate()
        except Exception:
            continue
        if proc.returncode == 0 and hashlib.sha256(data).hexdigest() == expected:
            return data
    return None


def materialize(expected, directory):
    """Write the pinned bytes to `directory` and return the path, or None."""
    data = pinned_bytes(expected)
    if data is None:
        return None
    path = os.path.join(directory, "wf-task-tag-pinned")
    with open(path, "wb") as handle:
        handle.write(data)
    return path
