#!/usr/bin/env python3
"""dead_scripts — path-shaped script tokens a skill names that resolve to no file.

Ported from `wf-remainder.dead_scripts` (`workforce/bin/wf-remainder:413-455`). The whole script
is DROP in `plan/conversion-inventory.md` § Claude-migration machinery, because a reduction of
Claude skills is machinery the bridge does not need. Its detector is not: `wf-ratchet` keys on
findings and `wf-apply`'s `PASS-DEAD-SCRIPT` binds a detector by name, so the function crosses
without the manifest that surrounded it.

The defect: a `SKILL.md` tells its reader to run `scripts/forge.sh`, the file is renamed or
swept, and the instruction still reads as a live command. Nothing counted the survivors, so
every audit read clean over a skill whose first instruction does nothing.

The filters are the source's, kept in its order, because each one is a false positive it
already paid for:

  1. a token with no `/` is a mention, not a path (`ping.sh` names a file in prose)
  2. a token that resolves beside the skill, at the project root, or under the skills root is live
  3. a token whose basename exists elsewhere is MISROUTED, and the verdict names where it is
  4. a token under `bin/` is a maintainer row, never dead; it is skipped unless asked for

Where this port differs: the source scanned `<root>/.claude/skills`. This host reads project
`.opencode/skills` and, only while Claude compatibility discovery is on, `.claude/skills`
(F21, F39), so both roots are scanned by default and the caller may pass others. The source's
census ignore file (`.claude/workforce/census.ignore`) declares a corpus this port does not
have; the roots are explicit instead, and a root that is absent is simply not scanned.

Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import glob
import os
import re

ROOTS = (os.path.join(".opencode", "skills"), os.path.join(".claude", "skills"))
MAINTAINER_ROOTS = ("bin",)

# The source's `SCRIPT_RX`, unchanged: a backticked script-ish path. A bare word with an
# extension matches too, and filter 1 then drops it, so the extractor and the filter are one
# decision made in two places on purpose.
SCRIPT_RX = re.compile(
    r"`((?:\./)?(?:[\w.-]+/)*[\w.-]+\.(?:sh|py|js|ts|rb|ps1|pl)|(?:\./)?(?:scripts|bin|hooks)/[\w.-]+)`"
)


def read(path):
    """A diagnostic must not die on the input it exists to diagnose."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()
    except (IOError, OSError):
        return ""


def skill_files(root, roots=None):
    """Every `SKILL.md` under the given roots, as (skills root, skill directory, path)."""
    found = []
    for base in (roots if roots is not None else ROOTS):
        for path in sorted(glob.glob(os.path.join(root, base, "*", "SKILL.md"))):
            found.append((os.path.join(root, base), os.path.dirname(path), path))
    return found


def basename_index(root):
    """`{basename: relpath}` for every file in the tree, for the MISROUTED verdict.

    `.git` is skipped: a blob there is not a place a live instruction can point at.
    """
    index = {}
    for current, dirs, files in os.walk(root):
        if os.sep + ".git" in current + os.sep:
            continue
        dirs[:] = sorted(name for name in dirs if name != ".git")
        for name in sorted(files):
            index.setdefault(name, os.path.relpath(os.path.join(current, name), root))
    return index


def dead_scripts(root, roots=None, include_maintainer=False):
    """[(skill path, token, verdict)] for path-shaped tokens that do not resolve."""
    skills = skill_files(root, roots)
    if not skills:
        return []
    bases = basename_index(root)
    out = []
    for skills_root, skill_dir, skill_md in skills:
        seen = set()
        for match in SCRIPT_RX.finditer(read(skill_md)):
            token = match.group(1)
            token = token[2:] if token.startswith("./") else token
            if "/" not in token or token in seen:
                continue
            seen.add(token)
            if any(os.path.exists(path) for path in
                   (os.path.join(skill_dir, token), os.path.join(root, token),
                    os.path.join(skills_root, token))):
                continue
            elsewhere = bases.get(os.path.basename(token))
            if elsewhere:
                verdict = "MISROUTED  -> " + elsewhere
            elif token.split("/")[0] in MAINTAINER_ROOTS:
                if not include_maintainer:
                    continue
                verdict = "MAINTAINER"
            else:
                verdict = "UNRESOLVED"
            out.append((os.path.relpath(skill_md, root), token, verdict))
    return sorted(out)
