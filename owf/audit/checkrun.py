#!/usr/bin/env python3
r"""checkrun - resolve the check a handbook names, and report what is declared.

Ported from `workforce/bin/wf-checkrun` (1,255 lines, wave 4). The source's
`## Verification` doctrine is kept word for word: `## Verification` is the
highest-leverage section of any handbook, and until the source was written the only
thing any instrument asserted about it was that it is not empty. So a handbook could
name a check that did not exist, or one that could not fail, and every count printed
clean.

WHAT THIS DOES

  RESOLVED / DEAD   the file a check names is, or is not, on disk. Mechanical.
  DECLARED          a `Check:` / `Negative:` pair is present, paired, backticked,
                    and free of unbound placeholders. Reported, never run.

WHAT THIS DELIBERATELY DOES NOT DO, AND WHY

**It does not execute anything.** The source's `--run` and `--prove` were removed
after SIX rounds of cold reads each found a fresh way to make the tool execute a
command a human had written as an illustration. The last one ran `rm -rf` out of a
`<details>` block marked "illustration only - DO NOT RUN" and reported the handbook
as RUNS *and* DISCRIMINATES at exit 0. Every escape was a one-token variation on a
shape already fixtured:

    an indented example            a tab-indented one
    a fenced one, and a nested one a four-backtick wrapper
    an unclosed fence              an HTML-commented-out check
    ```markdown title="x"         a `<details>` with a blank line
    `</details>` inside a codespan a `<div>` nested in a `<div>`
    a `### ` subsection            a `---` delimited block

The diagnosis three separate readers reached independently: **deciding whether a
line is an instruction or an illustration is markdown block parsing, and a
hand-rolled scanner will keep losing to it.** There is no CommonMark parser in the
stdlib, and vendoring one is not in this change. So the executing half is not
shipped. The doctrine it exists for is unchanged: a check never observed failing is
indistinguishable from one that cannot fail, `owf lint` still reports a missing
check, and this script still reports one declared but unpaired. What is missing is
the mechanical proof, and it is missing ON PURPOSE rather than by oversight.

UNDECIDABLE IS NEVER REPORTED AS DEAD: a bare name found on PATH, an inline `sh -c`
pipeline, a command carrying an env var this process cannot expand. A false dead row
invites someone to delete a working check, which is worse than silence.

A `dead` row from PROSE or a fenced block is HEURISTIC and does not block; the
MECHANICAL verdict is the resolver's, on a DECLARED command's own script.

WHAT THIS PORT CHANGED, ALL OF IT NAMED

- **The tree.** `.claude/agents` becomes `.opencode/agents` (`owf/audit/lint.AGENTS`,
  imported rather than restated). The walk still recurses, because a handbook under
  a department directory was invisible to a non-recursive listing.
- **The governing marker.** This port carries no ORG-RECORD block; the handbook's
  registration is the agent frontmatter `mode: subagent` that `owf hire` writes, and
  its ownership is the key in `.opencode/workforce/audit.json` (`owf/audit/chart.py`).
  A handbook is governed when either says so. The tie is still broken toward
  blocking, as in the source.
- **The resolver.** The source imports its sibling `wf-census` for
  `resolve_hook_command`. This port imports its sibling `owf/audit/census.py` the
  same way, by path, and fails loudly when it is absent rather than degrading to a
  weaker resolver. `owf/audit/checkrun.check(root, resolver=None)` accepts any object
  with that method, so a test needs no census.
- **Messages.** `wf-conform` -> `owf lint`, `wf-census` -> `owf-census`,
  `~/.claude/skills/workforce/bin/` -> `~/.config/opencode/skills/workforce/bin/`.

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.

Nothing here imports `subprocess`, `os.system`, or `popen`; that absence is a test.

Usage
    owf checkrun [--root DIR] [--agent NAME] [--json PATH] [--quiet]

Exit
    0  clean          1  at least one finding, each named
    2  the tree could not be read - NEVER 0 on a target it could not open
"""

import importlib.machinery
import importlib.util
import json
import os
import re
import shlex
import sys

from owf.audit import chart as chart_module
from owf.audit import lint as lint_module
from owf.audit import survey as survey_module

AGENTS = lint_module.AGENTS

# `## Verification` is the section; the REGISTRATION marker is what puts a handbook
# under this contract. This port has no ORG-RECORD block, so the marker is the
# frontmatter line `owf hire` writes. Matching the MARKER rather than the string is
# deliberate: wf-conform's first attempt tested `"ORG-RECORD" in body` and an agent
# whose prose said "No ORG-RECORD" classified as governed.
GOVERNED_RX = re.compile(r"^[ \t]*mode:[ \t]*subagent[ \t]*$", re.I | re.M)
FRONTMATTER_RX = re.compile(r"\A---\n(.*?)\n---\n", re.S)

# Any info string (```bash title="x"), and ~~~ as well as backticks. The first form
# failed the opener, so the CLOSING fence became the next opener and every block after
# it was inverted - swallowing real commands and manufacturing rows out of prose.
# Measured by a cold read against two handbooks differing by one info string: 2 dead
# checks found in one, 0 in the other.
FENCE_RX = re.compile(r"^[ \t]*(?:```|~~~)([^\n]*)\n(.*?)^[ \t]*(?:```|~~~)", re.S | re.M)
# Fences that ILLUSTRATE rather than instruct. A handbook documenting the `Check:`
# format - which verification.md actively invites - otherwise yields a blocking "dead
# check" row for a path that was only ever an example.
ILLUSTRATION = ("markdown", "md", "text", "txt", "yaml", "yml", "json", "toml")
BACKTICK_RX = re.compile(r"`([^`\n]+)`")

# The declared runnable form. Tolerant of list markers and numbering, strict about the
# keyword, because the keyword is the thing that makes it decidable.
CHECK_RX = re.compile(r"^(?:[-*+]|\d+[.)])[ \t]*\**Check:\**[ \t]*`([^`\n]+)`", re.M)
NEGATIVE_RX = re.compile(r"^(?:[-*+]|\d+[.)])[ \t]*\**Negative:\**[ \t]*`([^`\n]+)`", re.M)
# The whole `Negative:` line, for removal before path resolution - see check_handbook.
# Same marker grammar as CHECK_RX/NEGATIVE_RX. `\d+\.` here against `\d+[.)]` there
# meant a `1)` declaration was read but never stripped before token resolution,
# restoring two false-positive classes the source documents as fixed.
NEGATIVE_LINE_RX = re.compile(r"^(?:[-*+]|\d+[.)])[ \t]*\**Negative:.*$", re.M)
CHECK_LINE_RX = re.compile(r"^(?:[-*+]|\d+[.)])[ \t]*\**Check:.*$", re.M)

# An unbound placeholder is why a check cannot be run at all, and it is mechanical.
# content-writer's three commands were `check no-em-dashes <draft>` - the argument the
# handbook never binds. CASE-INSENSITIVE: `<DRAFT>` and `<Draft>` bypassed the
# lowercase-only form in the source and reached `shell=True`, where `<` and `>` are
# REDIRECTIONS. Nothing is executed here any more; the check still reports both cases.
HTML_WRAP_RX = re.compile(r"<(details|summary|pre|div)\b", re.I)

COMMENT_OPEN = "<" + "!--"     # lexer tokens, not marker patterns: a comment may
COMMENT_CLOSE = "--" + ">"     # open or close mid-line, so these are not anchored

PLACEHOLDER_RX = re.compile(r"<([A-Za-z][A-Za-z0-9 _./-]*)>")

# Command-shaped: a leading word followed by at least one argument. Used ONLY on the
# undeclared path, where it is heuristic evidence and never a verdict.
CMDISH_RX = re.compile(r"^[a-z][\w.-]*(?:\s+\S+)+$", re.I)

# A token worth resolving carries a separator, so it is a path rather than a bare
# subcommand - bare names are PATH lookups and belong to the UNDECIDABLE branch.
# But "contains a slash" alone OVER-CAPTURES, and the first clean run against a real
# tree showed all three ways it does:
#
#   `/text-eval`                      a SLASH COMMAND - one path part, rejected below
#   `agents/interface-claim-auditor/` an unanchored prose fragment naming another
#                                     skill's subdirectory, whose base this cannot know
#   `.claude/`                        a bare prefix, quoted in a sentence about paths
#
# Reporting any of those as a dead check breaks the HEURISTIC tier's rule: a fuzzy
# signal that recommends an action is indistinguishable, in a report, from a certain
# one. `{`/`}` are in the class because
# `${OWF_PROJECT_DIR}/x.sh` - the form this project uses everywhere - did not match
# and was discarded before resolution.
PATHY_RX = re.compile(r"^[~${}./A-Za-z0-9_-]*/[^\s'\"`]*$")
EXT_RX = re.compile(r"\.[A-Za-z0-9]{1,6}$")
ANCHORS = ("./", "../", "~", "$", ".claude/", ".opencode/")

SKIP_SCHEMES = ("http://", "https://", "mailto:", "git@")


def _blank(text):
    """Same length, same newlines, no content - so offsets and line numbers survive."""
    return "".join("\n" if c == "\n" else " " for c in text)


def mask_regions(text, illustration_only=False):
    """Blank fenced blocks, HTML comments and indented code, preserving offsets.

    ONE LEFT-TO-RIGHT PASS over the lines, tracking comment state and fence state
    TOGETHER. Two separate layers - a comment regex run over the raw text, then a
    fence scanner - can each eat the other's delimiters, in both directions, and a
    cold read executed a command through each:

        `-->` landing on a fence-opener line blanked the opener; the fence body
        became top-level and its `Check:` ran.
        `<!--` inside a fence paired with a later real `-->`, blanking the CLOSING
        fence, so a real section reported `no-section`.

    Also handled here and nowhere before: a closing fence MAY NOT carry an info
    string (CommonMark), so ```` ```bash ```` inside ```` ```markdown ```` is
    CONTENT - treating it as a closer unmasked everything after it. And a 4-space
    indented block is the other illustration mechanism; it was not masked at all.

    Returns (masked, ambiguous). AMBIGUOUS means the markup could not be resolved
    unambiguously - an unclosed fence or comment, or a line carrying both a comment
    terminator and a fence marker. It is REPORTED, blocking, and the document is
    still read: nothing executes any more, so withholding the read bought no safety
    and cost a contradiction (two rows disagreeing about one file).
    """
    out, fence, in_comment, ambiguous, in_html = [], None, False, False, None
    prev_blank = True
    hide = True
    lines = text.splitlines(keepends=True)
    for idx, line in enumerate(lines):
        body = line.rstrip("\r\n")
        stripped = body.lstrip()
        # POSITIONS, NOT MEMBERSHIP. A closer only counts if it comes AFTER the
        # opener it closes: a line whose `-->` precedes its `<!--` was read as
        # self-contained, passed through unmasked, and the commented-out body below
        # became live text - measured executing a command a human had disabled.
        _o = body.find(COMMENT_OPEN)
        _c_after = body.find(COMMENT_CLOSE, _o + len(COMMENT_OPEN)) if _o != -1 else -1
        self_contained = _o != -1 and _c_after != -1
        opens_c = _o != -1 and _c_after == -1
        closes_c = COMMENT_CLOSE in body          # only consulted while in_comment
        # OPENER AND CLOSER HAVE DIFFERENT GRAMMARS, and conflating them was the
        # last execution escape. CommonMark: an OPENING info string may contain
        # spaces (```markdown title="x"); a CLOSER may carry none. Requiring a
        # single token for both meant ```markdown title="x" was not an opener, its
        # body stayed at column 0, and the executing path ran a line written as
        # "illustration only - do not run".
        #
        # The earlier strict form was chosen to stop "```json is our format." from
        # opening a phantom fence. That tension is real and it is resolved toward
        # MASKING: a permissive opener can only hide a declaration (reported
        # `undeclared`, visible, safe) or leave a fence unclosed (`ambiguous-markup`,
        # blocking). The strict form left EXECUTION open, which is the one outcome
        # this script exists to prevent.
        fence_open = re.match(r"(`{3,}|~{3,})[ \t]*(\S*)", stripped)
        fence_close = re.match(r"(`{3,}|~{3,})[ \t]*$", stripped)
        fence_m = fence_open

        if in_comment:
            out.append(_blank(line))
            if closes_c:
                in_comment = False
                if fence_m:
                    ambiguous = True     # a fence marker consumed by a comment
            prev_blank = False
            continue

        if in_html:
            # A `## ` HEADING ENDS THE BLOCK, whatever the closer says. Without this
            # a wrapper spanning a section blanked the whole `## Verification` and
            # the run reported `no-section ... wf-conform owns this verdict` - which
            # the other tool then contradicted, because it reads the raw body.
            if stripped.startswith("## "):
                in_html = None
                out.append(line)
                prev_blank = False
                continue
            out.append(_blank(line))
            if re.search(r"</" + re.escape(in_html) + r"\s*>", body, re.I):
                in_html = None
            prev_blank = False
            continue

        if fence is not None:
            out.append(_blank(line) if hide else line)
            # A CLOSER CARRIES NO INFO STRING. Without this, a nested ```bash inside
            # a ```markdown block closed the outer fence.
            if fence_close and fence_close.group(1)[0] == fence[0] \
                    and len(fence_close.group(1)) >= len(fence):
                fence = None
            # No comment handling at all: a fence is opaque, and treating a `<!--`
            # inside one as an opener quarantined valid files.
            prev_blank = False
            continue

        if fence_m:
            fence = fence_m.group(1)
            # An UNTAGGED ``` fence is the common case in a handbook and usually
            # holds a real command; blanking it blinded resolution to genuinely dead
            # scripts, which is the opposite of this mode's purpose.
            hide = (not illustration_only) or \
                   (fence_m.group(2).lower() in ILLUSTRATION)
            out.append(_blank(line) if hide else line)
            prev_blank = False
            continue

        if self_contained:
            out.append(re.sub(re.escape(COMMENT_OPEN) + ".*?" + re.escape(COMMENT_CLOSE),
                              lambda m: _blank(m.group(0)), line))
            prev_blank = False
            continue
        if opens_c:
            in_comment = True
            out.append(_blank(line))
            prev_blank = False
            continue

        # A 4-space indented block after a blank line is CommonMark's other way of
        # showing an example. Masked in both modes: nothing there is an instruction.
        _indented = prev_blank and stripped and (body[:4] == "    " or body[:1] == "\t")

        # WRAPPER DETECTION USES LOOKAHEAD, and runs for indented openers too.
        # Branch ORDER alone cannot separate the two cases, and swapping it merely
        # moved the false positive: with HTML first, an indented `<div>` with no
        # closer quarantined the file; with indent first, an INDENTED `<details>`
        # whose body is DEDENTED went live and its illustration was read as a real
        # declaration. What distinguishes them is whether the closer exists ahead.
        _w = HTML_WRAP_RX.match(stripped)
        if _w and not re.search(r"</" + re.escape(_w.group(1)) + r"\s*>", body, re.I):
            _close = re.compile(r"</" + re.escape(_w.group(1)) + r"\s*>", re.I)
            if any(_close.search(_l) for _l in lines[idx + 1:]):
                in_html = _w.group(1)
                out.append(_blank(line))
                prev_blank = False
                continue
            # No closer anywhere: the wrapper is IGNORED, indented or not. Once
            # nothing executes, masking less risks a reporting miss and never a run,
            # and quarantining a file for a stray `<div>` was a measured false
            # positive on a real handbook.
            if _indented:
                out.append(_blank(line))
                continue

        if _indented:
            out.append(_blank(line))
            continue

        out.append(line)
        prev_blank = not stripped

    if fence is not None or in_comment:
        ambiguous = True
    return "".join(out), ambiguous


def is_file_reference(token):
    """Whether this token unambiguously names a file, and may therefore be resolved."""
    # A GLOB IS NOT A FILE. `npx stylelint "src/**/*.css"` - this project's own
    # canonical example - resolved to `src/**/*.css`, reported `dead`, and made every
    # handbook copied from the shipped template exit 1 on a blocking false positive.
    if any(ch in token for ch in "*?[]"):
        return False
    parts = [p for p in token.split("/") if p]
    if len(parts) < 2:
        return False
    if EXT_RX.search(parts[-1]):
        return True
    return token.startswith(ANCHORS) or os.path.isabs(token)


def load_census():
    """Import the sibling resolver module - one owner, never a second copy.

    The source imports `wf-census` for `resolve_hook_command`, which encodes rules
    that cost a real defect each to learn: an interpreter runs its script argument
    and not itself; `${OWF_PROJECT_DIR}`/`${CLAUDE_PROJECT_DIR}` expands; an env var
    this process cannot know makes the whole command UNDECIDABLE rather than dead.
    Restating those lines here would be the `scopes.md` failure - eleven sites
    carrying the same lookup, fixed at one. The sibling is `owf/audit/census.py`
    (`Census.resolve_hook_command`); if it is absent, this fails loudly rather than
    degrading to a weaker resolver nobody asked for.
    """
    # NEVER leave bytecode behind. Importing a sibling writes `__pycache__/` into the
    # shipped tree - a read-only instrument that litters the tree it inspects.
    _prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "census.py")
    if not os.path.isfile(path):
        sys.dont_write_bytecode = _prev
        raise RuntimeError(
            "owf-census is not installed (%s); a DECLARED command's own script "
            "cannot be resolved" % path)
    loader = importlib.machinery.SourceFileLoader("owf_census", path)
    spec = importlib.util.spec_from_loader("owf_census", loader)
    mod = importlib.util.module_from_spec(spec)
    try:
        loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _prev
    return mod


def section_span(masked, heading="## Verification"):
    """(start, end) of the section, located on the MASKED text.

    Located on masked text so a `## Verification` shown INSIDE a fence cannot win:
    measured, a handbook illustrating the contract above its real section had the
    illustration read as the contract while the real `Check:` and `Negative:` were
    never read. Offsets are preserved by the masker, so the caller can slice either
    view.
    """
    # AN EXACT HEADING WINS. Prefix matching is deliberate (`## Verification
    # (mechanical)` must match), but with `re.search` the FIRST candidate won - so
    # `## Verification examples (do not run)` above the real section captured it.
    exact = re.search(r"^" + re.escape(heading) + r"[ \t]*$(.*?)(?=^## |\Z)",
                      masked, re.S | re.M)
    if exact:
        return (exact.start(1), exact.end(1))
    # NO EXACT HEADING: a prefix match is trusted only when there is exactly ONE.
    # Two candidates is an ambiguity, and ambiguity here quarantines rather than
    # guesses.
    ms = list(re.finditer(r"^" + re.escape(heading) + r"[ \t]*[^\n]*$(.*?)(?=^## |\Z)",
                          masked, re.S | re.M))
    if len(ms) == 1:
        return (ms[0].start(1), ms[0].end(1))
    if len(ms) > 1:
        return "AMBIGUOUS"
    return None


def candidate_tokens(seg):
    """Every path-like token the section names, from fences AND inline backticks.

    BOTH sources, because under-capture is the failure mode. wf-remainder scored a
    skill made entirely of live diagnostics at zero surface by reading only headings
    it recognised. The rule it landed on - every non-blank, non-comment fenced line
    counts - is the rule here.
    """
    tokens = []
    for _info, block in FENCE_RX.findall(seg):
        for line in block.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            tokens.extend(_line_tokens(line))
    for span in BACKTICK_RX.findall(FENCE_RX.sub("", seg)):
        tokens.extend(_line_tokens(span))

    return _filter_tokens(tokens)


# WHICH ARGUMENTS OF A COMMAND ARE NOT PATHS. A grep pattern, a sed or awk program, a
# jq filter, a `find -name` pattern and an inline `-c`/`-e` script are the arguments of
# a shell line that are guaranteed not to name a file, and they are routinely written
# in the shape of one. Each table is that command's option grammar, as far as it
# decides which argument is which. The letters are the values an option takes, in
# order:
#
#   c  the program or pattern: dropped, and it fills the program slot
#   P  a real file that SUPPLIES the program (`grep -f`): kept, and fills the slot
#   p  a real file: kept
#   v  anything else (`-m 1`, `--arg name x`): dropped
#   S  no value; the first operand is a SHELL script, read as a line of its own
#
# A `SLOT` command takes its program as its first operand unless an option supplied it.
# A `FIRST` command stops reading options at its first operand, because everything
# after it belongs to the script it runs (`python3 x.py -c y` hands `-c` to x.py).
_GREP = {"-e": "c", "--regexp": "c", "-f": "P", "--file": "P", "-m": "v",
         "--max-count": "v", "-A": "v", "-B": "v", "-C": "v", "--after-context": "v",
         "--before-context": "v", "--context": "v", "--label": "v", "--include": "v",
         "--exclude": "v", "--exclude-dir": "v", "-d": "v", "-D": "v"}
_RG = {"-e": "c", "--regexp": "c", "-f": "P", "--file": "P", "-m": "v", "-A": "v",
       "-B": "v", "-C": "v", "-g": "v", "--glob": "v", "--iglob": "v", "-t": "v",
       "--type": "v", "-T": "v", "--type-not": "v", "--type-add": "v", "-E": "v",
       "--encoding": "v", "-j": "v", "--threads": "v", "-M": "v", "--max-columns": "v",
       "-r": "v", "--replace": "v", "-d": "v", "--max-depth": "v"}
_AWK = {"-f": "P", "--file": "P", "-v": "v", "--assign": "v", "-F": "v",
        "--field-separator": "v", "-e": "c", "--source": "c"}
_FIND_PATTERN = ("-name", "-iname", "-path", "-ipath", "-wholename", "-iwholename",
                 "-regex", "-iregex", "-lname", "-ilname")
_GREPS = ("grep", "egrep", "fgrep", "zgrep", "pcregrep", "ag", "ack")
_AWKS = ("awk", "gawk", "mawk", "nawk")
_SHELLS = ("sh", "bash", "zsh", "dash", "ksh")
ARG_GRAMMAR = {
    **{c: _GREP for c in _GREPS},
    "rg": _RG,
    "sed": {"-e": "c", "--expression": "c", "-f": "P", "--file": "P", "-l": "v",
            "--line-length": "v"},
    **{c: _AWK for c in _AWKS},
    "jq": {"-f": "P", "--from-file": "P", "--arg": "vv", "--argjson": "vv",
           "--slurpfile": "vp", "--rawfile": "vp", "--indent": "v"},
    "find": {**{o: "c" for o in _FIND_PATTERN}, "-newer": "p"},
    **{c: {"-c": "c", "-m": "v", "-W": "v", "-X": "v"} for c in ("python", "python3")},
    **{c: {"-e": "c", "-E": "c", "-I": "v", "-M": "v", "-m": "v"} for c in ("perl", "ruby")},
    "node": {"-e": "c", "--eval": "c", "-p": "c", "--print": "c", "-r": "v",
             "--require": "v"},
    "php": {"-r": "c", "-d": "v"},
    **{c: {"-c": "S", "-o": "v", "-O": "v"} for c in _SHELLS},
}
SLOT = {*_GREPS, "rg", "sed", *_AWKS, "jq"}
FIRST = {"python", "python3", "perl", "ruby", "node", "php", *_SHELLS}
# `find -exec CMD ... ;` runs a command of its own, read with that command's grammar.
FIND_EXEC = ("-exec", "-execdir", "-ok", "-okdir")
# Words that run the command after them, with their own options read by the same table.
# `timeout` also takes one operand, its duration, before the command. `!` negates the
# command after it, and is a wrapper rather than a separator because inside `find . !
# -path x` it is an argument: splitting there made `-path`'s pattern a command word.
WRAPPERS = {"sudo": {"-u": "v", "-g": "v"}, "env": {"-u": "v"}, "command": {},
            "time": {}, "nohup": {}, "exec": {}, "builtin": {}, "nice": {"-n": "v"},
            "timeout": {"-s": "v", "--signal": "v", "-k": "v", "--kill-after": "v"},
            "xargs": {"-I": "v", "-n": "v", "-P": "v", "-d": "v", "-L": "v", "-s": "v",
                      "-E": "v", "-a": "p", "--arg-file": "p"},
            "!": {}}
ASSIGN_RX = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
SEPARATORS = (";", "&", "&&", "|", "||", "(", ")", "{", "}")
OUT_REDIRECT = (">", ">>", ">|", "&>", "&>>", ">&")
IN_REDIRECT = ("<", "<<", "<<<", "<&")
NEST_LIMIT = 4


def _shell_words(line):
    """The words of one shell line, as its commands, or None when the line does not lex.

    QUOTING DECIDES WHERE A WORD ENDS. Splitting on whitespace cut
    `grep -c "old guide/intro.md" f` into a pattern `"old` and a FILE `guide/intro.md"`,
    and splitting on `|` anywhere cut `grep -E "legacy|refs/gone.md" f` into two
    commands, the second one named `refs/gone.md"`. Both fragments were reported as
    dead files. `shlex` with `punctuation_chars` splits words the way the shell does
    and sees an operator only outside quotes. No comment character: shlex would cut
    `sed 's#a#b#'` at its first `#`.

    An OUTPUT redirection's target is dropped with its operator: it is something the
    line writes, never something it needs, and `2>/dev/null` would otherwise be the
    path most often resolved out of a check.
    """
    lex = shlex.shlex(line, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        tokens = list(lex)
    except ValueError:
        return None
    segments, cur, skip = [], [], False
    for t in tokens:
        if skip:
            skip = False
        elif t in SEPARATORS:
            segments.append(cur)
            cur = []
        elif t in OUT_REDIRECT:
            skip = True
        elif t not in IN_REDIRECT:
            cur.append(t)
    segments.append(cur)
    return [s for s in segments if s]


def _option(tok, grammar):
    """(spec, joined value) for one option word, getopt-style.

    A short cluster is read letter by letter and the first letter that takes a value
    takes the rest of the word: `sed -ne 'p'` is `-n -e 'p'`, `grep -A3` is `-A 3`,
    and `bash -ec 'x'` carries the shell `-c`.
    """
    if tok.startswith("--"):
        opt, eq, val = tok.partition("=")
        return grammar.get(opt), (val if eq else None)
    if tok in grammar:
        return grammar[tok], None
    shell = None
    for k, ch in enumerate(tok[1:], 1):
        spec = grammar.get("-" + ch)
        if spec == "S":
            shell = spec
        elif spec:
            return spec, (tok[k + 1:] or None)
    return shell, None


def _parse_args(toks, grammar, first_only=False):
    """Walk one command's arguments by its option table.

    Returns (kept, operands, filled, shell): the option values that are real files,
    every operand in order, whether an option supplied the program, and whether a
    shell `-c` was seen. A `first_only` command stops at its first operand, or after
    an inline program, and hands the remainder back as operands unread.
    """
    kept, operands, filled, shell = [], [], False, False
    i = 0
    while i < len(toks):
        t = toks[i]
        i += 1
        if t == "--":
            operands.extend(toks[i:])
            break
        if not t.startswith("-") or t == "-":
            operands.append(t)
            if first_only:
                operands.extend(toks[i:])
                break
            continue
        spec, joined = _option(t, grammar)
        if spec == "S":
            shell = True
        if spec in (None, "S"):
            continue
        n = len(spec) - (joined is not None)
        vals = ([joined] if joined is not None else []) + toks[i:i + n]
        i += n
        kept.extend(v for kind, v in zip(spec, vals) if kind in "pP")
        if spec[0] in "cP":
            filled = True
            if first_only and spec[0] == "c":
                operands.extend(toks[i:])     # the inline program's own argv
                break
    return kept, operands, filled, shell


def _command_args(toks, depth):
    """The words of one command that may name a file, in order: the command word
    itself, the files its options name, and its operands, with every program slot
    dropped."""
    out = []
    while toks and (ASSIGN_RX.match(toks[0]) or toks[0] in WRAPPERS):
        if toks[0] not in WRAPPERS:
            toks = toks[1:]
            continue
        kept, operands, _filled, _shell = _parse_args(toks[1:], WRAPPERS[toks[0]], True)
        out.extend(kept)
        toks = operands[1:] if toks[0] == "timeout" else operands
    if not toks:
        return out
    cmd = os.path.basename(toks[0])
    out.append(toks[0])
    grammar = ARG_GRAMMAR.get(cmd)
    if grammar is None:
        out.extend(toks[1:])
        return out
    rest = toks[1:]
    if cmd == "find":
        for k, t in enumerate(rest):
            if t in FIND_EXEC:
                if depth < NEST_LIMIT:
                    out.extend(_command_args([x for x in rest[k + 1:] if x not in ("{}", "+")],
                                             depth + 1))
                rest = rest[:k]
                break
    kept, operands, filled, shell = _parse_args(rest, grammar, cmd in FIRST)
    out.extend(kept)
    if cmd in SLOT and not filled:
        operands = operands[1:]          # the pattern, program or filter
    if shell and operands:
        # `bash -c 'script' [$0 ...]`: the script is itself a shell line, so a real
        # path inside it is still read rather than lost with its quotes.
        if depth < NEST_LIMIT:
            out.extend(_line_tokens(operands[0], depth + 1))
        operands = operands[1:]
    out.extend(operands)
    return out


def _line_tokens(line, depth=0):
    """The words of one shell line that may name a file, with every program dropped.

    A QUOTED GREP PATTERN IS NOT A PATH, and neither is a sed script, an awk program,
    a jq filter, a `find -name` pattern or a `python3 -c` body. Each is found by its
    POSITION in its command's grammar (`ARG_GRAMMAR`), because that slot cannot hold
    a path whether or not the author quoted it. Quoting decides only where each word
    begins and ends.

    A line that does not lex (an apostrophe in prose quoted in backticks) falls back
    to the whitespace split, with the same grammar applied to the words it yields.
    """
    segments = _shell_words(line)
    if segments is None:
        segments = [[t.strip("'\"`") for t in re.split(r"\s+", seg.strip()) if t]
                    for seg in re.split(r"[|;()&]+", line)]
    out = []
    for toks in segments:
        # A QUOTED `"$(grep -c x docs/b.md)"` is one word to the shell's quoting, so
        # its command is read here as a line of its own, or the real file inside it
        # is lost.
        for word in toks:
            if "$(" in word and depth < NEST_LIMIT:
                for inner in _substitutions(word):
                    out.extend(_line_tokens(inner, depth + 1))
        if toks:
            out.extend(_command_args(toks, depth))
    return out


def _substitutions(word):
    """The command line inside each outermost `$( ... )` of one word."""
    found, level, start, i = [], 0, 0, 0
    while i < len(word):
        if level == 0 and word.startswith("$(", i):
            level, start, i = 1, i + 2, i + 2
            continue
        if level and word[i] == "(":
            level += 1
        elif level and word[i] == ")":
            level -= 1
            if not level:
                found.append(word[start:i])
        i += 1
    return found


def _filter_tokens(tokens):
    out, seen = [], set()
    for t in tokens:
        # STRIP FROM THE RIGHT END ONLY. A single `strip("'\",.:")` also eats the
        # LEADING dot of `.opencode/...`, turning every project-relative path into a
        # relative one that cannot exist - the first run of this script against a
        # real tree reported `0 resolved - 19 dead` and every one of those 19 was
        # this line. Both files it named were on disk, checked by hand.
        t = t.strip().strip("'\"`")
        t = t.lstrip("([")
        t = t.rstrip(")],;:.")
        if not t or t in seen:
            continue
        if t.startswith(SKIP_SCHEMES) or not PATHY_RX.match(t):
            continue
        if not is_file_reference(t):
            continue
        seen.add(t)
        out.append(t)
    return out


# The workforce skill this module ships in. A handbook cites workforce's own
# references by the path the doctrine uses for them - `references/verification.md`
# section The rule - and that file is in the install, never in the project.
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The install's own bin/, named once: a bare `wf-*` in a Guardrail exits 127, and this
# is the path a reader must prepend. The source wrote `~/.claude/skills/...`; this port
# installs under the OpenCode config root (manifest.txt).
SKILL_BIN_HINT = "~/.config/opencode/skills/workforce/bin/"
# A `<placeholder with spaces>` the whitespace split cut in half: `<the --model file>`
# arrives as `.../<the`, which PLACEHOLDER_RX cannot see without its `>`.
OPEN_PLACEHOLDER_RX = re.compile(r"<[A-Za-z][^>]*$")


def stand_ins(body):
    """Names a handbook writes alone in backticks, in capitals: `S`, `OUT`, `ROOT`.

    A handbook that says "Write `S` below for your scratch directory" then writes
    `"S/kroma.json"` in an example command, a variable spelled without its `$`.
    MEASURED 2026-10-18 on mutze-studio: `S/kroma.json` read as a dead reference.
    """
    return set(re.findall(r"`([A-Z][A-Z0-9_]*)`", body))


def resolve_token(token, root, names=()):
    """(abspath, exists) for a path-like token, or (None, None) when undecidable.

    Mirrors the resolver's expansion rules for the same reason it has them, and keeps
    its third state: a token this cannot decide is counted apart and left alone.
    `names` are the handbook's own `stand_ins`.
    """
    path = token
    for var in ("${OWF_PROJECT_DIR}", "$OWF_PROJECT_DIR",
                "${CLAUDE_PROJECT_DIR}", "$CLAUDE_PROJECT_DIR"):
        path = path.replace(var, root)
    path = os.path.expandvars(os.path.expanduser(path))
    if ("$" in path or PLACEHOLDER_RX.search(path) or OPEN_PLACEHOLDER_RX.search(path)
            or path.split("/")[0] in names):
        return None, None
    if not os.path.isabs(path):
        # The project first, then the install: a relative path the project lacks and
        # workforce ships is a citation of workforce's own file, not a dead one.
        rel = path
        path = os.path.normpath(os.path.join(root, rel))
        if not os.path.exists(path) and os.path.exists(os.path.join(SKILL_DIR, rel)):
            return os.path.normpath(os.path.join(SKILL_DIR, rel)), True
    path = os.path.normpath(path)
    return path, os.path.exists(path)


class Report(object):
    def __init__(self):
        self.rows = []
        self.findings = 0
        self.unreadable = []

    def add(self, agent, kind, subject, detail="", blocking=False):
        self.rows.append({"agent": agent, "kind": kind, "subject": subject,
                          "detail": detail, "blocking": blocking})
        if blocking:
            self.findings += 1

    def count(self, kind):
        return sum(1 for r in self.rows if r["kind"] == kind)


def rep_add_unbackticked(rep_obj, name, raw, blocking):
    """A `Check:` whose command carries no backticks - reported, never guessed at.

    Blocking only for a GOVERNED handbook. Unconditional blocking failed a
    third-party agent whose section read `- Check: none - this agent has no
    automated check.`, printing a blocking row immediately followed by a
    non-blocking `undeclared` row about the same section - two verdicts disagreeing
    on whether the file is under the contract.
    """
    rep_obj.add(name, "malformed-check", raw[:80],
                "a `Check:` command must be in backticks or nothing can extract it; "
                "nothing can extract it and the section reads as undeclared",
                blocking=blocking)


def show(p, root):
    """Tree-relative when it is inside the tree, absolute when it is not.

    `os.path.relpath` on an absolute path outside the root emitted
    `../../../../../x` - unusable in the detail line that most needs to be read.
    """
    p = os.path.normpath(p)
    return os.path.relpath(p, root) if p.startswith(os.path.normpath(root) + os.sep) else p


# A shipped `wf-*` script named with NO path. Every other wf-* invocation in a
# handbook carries one, so a bare name is a wiring slip rather than a style: nothing
# puts the skill's bin/ on PATH, and the reader gets exit 127.
BARE_WF_RX = re.compile(r"^wf-[a-z][a-z0-9-]*$")

# Command-shaped, for the `## Guardrails` pass only. `CMDISH_RX` anchors on `[a-z]`,
# so it skips every absolute or `~`-relative invocation - which is exactly the form
# the handbooks use, and would have left the pass resolving nothing at all. A leading
# `-` still fails to match, so a quoted flag fragment (`--brief <agent-id>`, shown as
# the SHAPE of a printed line rather than as a command) is not mistaken for an
# invocation. NOT `re.I`: with it, the prose fragment `I/we wrote about` parsed as a
# command named `I/we`. A QUOTED PATH is a command word too: `"./bin/run check.sh"
# --all` started with a quote, matched nothing, and a dead script written that way was
# never examined.
GUARD_CMD_RX = re.compile(r"^(?:([\"'])[~./][^\"']*\1|(?:[~./]|[a-z])[\w./~-]*)(?:\s+\S+)+$")


def check_guardrails(path, body, masked, root, rep, governed):
    """Resolve the command tokens a `## Guardrails` bullet tells the reader to RUN.

    `## Verification` is not the only section that wires a command. The handoff
    boundary clause is written into `## Guardrails` by a script, `owf lint` confirmed
    it present, and the first thing to read it as an instruction was a cold reader who
    could not run it: the clause named `wf-handoff` bare and exited 127 in five
    handbooks at once. Presence and runnability are different properties and only one
    of them was ever measured.

    Deliberately NARROWER than the `## Verification` pass. There is no `Check:`
    contract here, so `undeclared` and the unbound-placeholder heuristic would fire
    on ordinary prose in every handbook in the population. Only two shapes are
    reported: a path-like command that is not on disk, and a bare `wf-*` name.
    Anything undecidable is skipped.
    """
    span = section_span(masked, "## Guardrails")
    if not span or span == "AMBIGUOUS":
        # Presence of the section is owf lint's verdict, and ambiguity already
        # printed its own row against the whole file. Neither is repeated here.
        return
    seg = body[span[0]:span[1]]
    seen = set()
    for raw in BACKTICK_RX.findall(FENCE_RX.sub("", seg)):
        raw = raw.strip()
        if not GUARD_CMD_RX.match(raw):
            continue
        # The first WORD, by the shell's quoting: `"./my tool.sh" --x` is one word,
        # and the whitespace split read it as `./my`, a file that is never on disk.
        words = _shell_words(raw)
        token = words[0][0] if words else raw.split()[0].strip("'\"")
        if token in seen:
            continue
        seen.add(token)
        if BARE_WF_RX.match(token):
            rep.add(show(path, root), "not-runnable", raw[:80],
                    "`%s` is named with no path. The skill's bin/ is not on PATH, "
                    "so this exits 127. Write it as `%s%s`"
                    % (token, SKILL_BIN_HINT, token), blocking=governed)
            continue
        # ONLY AN EXPLICIT FILE INVOCATION IS RESOLVED. `git`, `npm` and friends live
        # on PATH, which is not ours to police. And a leading slash is far more often
        # a SLASH COMMAND than an absolute path: `/timesheet pull` is dispatched by
        # the harness and has no file behind it, but a first draft of this pass
        # resolved those and reported six dead commands that were all fine. So an
        # absolute path must have at least two segments, and everything else has to
        # say it is a file by starting `~/` or `./`.
        if not (token.startswith(("~/", "./"))
                or (token.startswith("/") and token.count("/") > 1)):
            continue
        abspath, exists = resolve_token(token, root)
        if abspath is None:
            continue          # undecidable: an unexpanded var or a placeholder
        if not exists:
            # NEVER BLOCKING, unlike the bare-name row above. A Guardrail that NAMES
            # a command is not always INSTRUCTING you to run it, and this pass cannot
            # tell the difference: the token is not necessarily the sentence's
            # imperative. Two live cases, both correct prose: `./jstack.sh deploy`
            # sitting after a `NEVER` in a prohibition whose whole job is to name the
            # command a reader must not run, and a synthetic path inside a quoted
            # `printf` payload. Both are truly "not on disk" and both are irrelevant.
            #
            # So this is "look here" evidence and stays that: a HEURISTIC finding
            # may never recommend an action.
            rep.add(show(path, root), "dead", raw[:80],
                    "named here and not on disk: %s. HEURISTIC: a Guardrail may name "
                    "a command in order to FORBID it, and this pass cannot tell that "
                    "from an instruction. This row blocks nothing"
                    % show(abspath, root), blocking=False)


def owned_handbooks(root):
    """The agent files this port's ownership record names, as absolute paths.

    `.opencode/workforce/audit.json` maps a generated file's tree-relative path to
    its hash (`owf/audit/chart.py`). The key survives a later hand edit, which is
    what makes it the same claim the source's ORG-RECORD marker made: this file is
    the project's employee, whatever its bytes say now.
    """
    try:
        record = chart_module.load_record(root)
    except Exception:                                    # noqa: BLE001 - a diagnostic
        return set()
    out = set()
    for rel in (record.get("generated") or {}):
        out.add(os.path.normpath(os.path.join(root, rel)))
    return out


def governed_handbook(path, body, root, owned=None):
    """Whether this handbook is one the org contract governs.

    Two signals, either sufficient: the ownership record names it, or the agent
    frontmatter carries `mode: subagent` - the registration `owf hire` writes. A
    handbook that merely SHOWS the marker is treated as governed, which only blocks
    more; the tie is broken toward blocking, as in the source.
    """
    if owned is None:
        owned = owned_handbooks(root)
    if os.path.normpath(path) in owned:
        return True
    front = FRONTMATTER_RX.search(body)
    return bool(GOVERNED_RX.search(front.group(1) if front else body))


def check_handbook(path, body, root, rep, resolver, owned=None):
    """Check one handbook; return {file, checks, negatives, declared}.

    `declared` is the module's DECLARED state: at least one `Check:`, at least as
    many `Negative:`s, and no unbound placeholder in either. It is a report, never a
    run.
    """
    name = show(path, root)
    seen_dead = set()
    heuristic_dead = []
    masked, ambiguous = mask_regions(body)
    # THE MARKER IS READ ON THE RAW BODY, DELIBERATELY. Reading it on masked text
    # lets an UNCLOSED fence swallow the marker and DECLASSIFY a governed handbook -
    # measured printing `! dead` and exiting 0, the worst outcome this tool has. The
    # opposite error (a handbook that only ILLUSTRATES the marker is treated as
    # governed) merely blocks more, so the tie is broken toward blocking.
    governed = governed_handbook(path, body, root, owned)
    # AMBIGUITY IS REPORTED, AND IT NO LONGER ZEROES THE DOCUMENT. Nothing is
    # executed any more, so refusing to READ the declarations bought no safety and
    # cost a contradiction: `ambiguous-markup` beside `undeclared: names no Check:`
    # about a handbook that declares one at column 0.
    if ambiguous:
        # ALWAYS BLOCKING, never `governed`. The whole point is that the document
        # could not be parsed, so `declares` is unknowable and `governed` may itself
        # have been read off mis-masked bytes.
        rep.add(name, "ambiguous-markup", "## (file)",
                "an unclosed fence or comment, or a line carrying both a "
                "comment terminator and a fence marker - so what this file declares "
                "cannot be read reliably. Close it",
                blocking=True)

    # BEFORE the `## Verification` early returns. A handbook with no Verification
    # section still carries Guardrails, and its wired commands still have to be
    # runnable.
    check_guardrails(path, body, masked, root, rep, governed)

    span = section_span(masked)
    if span == "AMBIGUOUS":
        rep.add(name, "ambiguous-markup", "## Verification",
                "more than one heading begins `## Verification` and none is exact, "
                "so which section is the contract cannot be decided. Name the real "
                "one `## Verification`", blocking=True)
        span, ambiguous = None, True
    seg = body[span[0]:span[1]] if span else None
    # DECLARING OPTS IN, and that has to reach the `dead` rows too. They were still
    # `blocking=governed`, so an unmarked handbook with a declared check and a
    # missing script printed `! dead` and exited 0 - while a bin/check assertion
    # titled "blocks regardless of the marker" guarded only the vacuous row.
    declares = bool(seg and CHECK_RX.search(masked[span[0]:span[1]]))
    enforced = governed or declares

    if ambiguous and (seg is None or not seg.strip()):
        # The ambiguity row already explains why nothing was read. Adding "absent or
        # empty - owf lint owns this verdict" on top of it asserts something false
        # about a file whose section is present, and sends the operator to a tool
        # that will disagree.
        return {"file": name, "checks": 0, "negatives": 0, "declared": False}

    if seg is None or not seg.strip():
        # owf lint already owns "the section exists and is non-empty". Repeating its
        # verdict here would make one defect print twice and the counts disagree;
        # naming the owner is the whole row.
        rep.add(name, "no-section", "## Verification",
                "absent or empty - owf lint owns this verdict", blocking=False)
        return {"file": name, "checks": 0, "negatives": 0, "declared": False}

    # -- resolve ---------------------------------------------------------------
    # Applies to EVERY governed handbook whatever shape its section takes. A check
    # naming a file that is not there is dead in the way a dead hook is dead: it
    # reads as protection and enforces nothing.
    #
    # EXCEPT on a `Negative:` line, whose whole job is to construct a condition the
    # check must reject - very often by naming a path that is deliberately absent.
    # Resolving those reports the fixture's own design as a dead check, which is a
    # false positive that would train an author to weaken the negative case to keep
    # the report clean.
    illus_masked, _ = mask_regions(body, illustration_only=True)
    resolvable = illus_masked[span[0]:span[1]]
    # BOTH declaration forms are removed before the token pass. A declared command's
    # arguments are its inputs and OUTPUTS - `npm run build && test -s dist/bundle.js`
    # reported the build artifact as a dead check, which is the most ordinary shape a
    # real check takes. The command's own script is resolved below, which is the
    # mechanical half; this pass is for prose and fenced blocks.
    resolvable = NEGATIVE_LINE_RX.sub("", CHECK_LINE_RX.sub("", resolvable))
    names = stand_ins(body)
    for token in candidate_tokens(resolvable):
        resolved, exists = resolve_token(token, root, names)
        if resolved is None:
            rep.add(name, "undecidable", token,
                    "unexpanded variable or unbound placeholder - never reported as dead")
        elif exists:
            rep.add(name, "resolved", token, show(resolved, root))
        else:
            # DEFERRED, NOT EMITTED HERE. This pass ran first and wrote the path into
            # `seen_dead`, so a script named BOTH in prose and in a declared
            # `Check:` produced only the non-blocking heuristic row - the mechanical
            # verdict was skipped and the tool exited 0. Naming your own gate in a
            # sentence turned the gate off, and no fixture reached it because every
            # dead-check fixture was written with a `## Verification` containing
            # nothing but the `Check:` line.
            heuristic_dead.append((token, resolved))

    # -- the declared runnable form ------------------------------------------
    # DECLARATIONS ARE READ OUTSIDE FENCES. On `seg` this read `Check:` lines
    # sitting inside an EXAMPLE block - measured creating a file in the target tree
    # from a handbook that merely documented the format, which verification.md
    # actively invites a handbook to do. The heuristic pass already stripped
    # fences; the declaration pass reads the masked text.
    decl = masked[span[0]:span[1]]
    checks = CHECK_RX.findall(decl)
    negatives = NEGATIVE_RX.findall(decl)

    # A `Check:` line whose command is not backticked matches nothing, and the report
    # then says the handbook "names no `Check:` line" - false, and it tells the
    # author nothing about the real error.
    for _raw in re.findall(r"^(?:[-*+]|\d+[.)])[ \t]*\**Check:\**[ \t]*(.*)$", decl, re.M):
        if not _raw.strip().startswith("`"):   # includes the empty case
            rep_add_unbackticked(rep_obj=rep, name=name, raw=_raw.strip(),
                                 blocking=enforced)

    def flush_heuristic():
        """Emit the deferred prose/fence rows for paths the mechanical pass did not
        claim. Called on BOTH exits: hoisting it to one earlier point put it ahead of
        the mechanical pass and reinstated the downgrade blocker; leaving it only
        after that pass dropped every heuristic row for an UNDECLARED handbook,
        which is the one population where this tier is all that is looking."""
        for _tok, _res in heuristic_dead:
            if _res in seen_dead:
                continue             # the mechanical row already reported this file
            seen_dead.add(_res)
            # NON-BLOCKING: a path in prose or a fence may be an output, an example,
            # or a file that does not exist yet.
            rep.add(name, "dead", _tok,
                    "names %s - not on disk (prose/fence reference; heuristic)"
                    % show(_res, root))

    if not checks and negatives:
        # Its path was stripped before resolution and no other pass examines it, so
        # without this row the handbook is invisible to BOTH passes.
        rep.add(name, "orphan-negative", "; ".join(negatives)[:110],
                "a `Negative:` with no `Check:` - there is nothing for it to falsify, "
                "and neither pass examines it", blocking=enforced)

    if not checks:
        # UNDECLARED is not a failure. Every handbook authored before this contract
        # existed is in this state, and failing them all would reproduce the
        # 9-false-failures run this script exists to not repeat.
        rep.add(name, "undeclared", "## Verification",
                "names no `Check:` line, so nothing here can run it. Add "
                "`- Check: \\`<command>\\` - expect exit 0` (see references/verification.md)",
                blocking=False)

        # HEURISTIC, AND NEVER BLOCKING. Without a `Check:` line nothing can tell a
        # command from prose, so this reads only the one shape that is unambiguous
        # and was the founding defect: a command-shaped span carrying an argument the
        # handbook never binds. content-writer's three were
        # `check no-em-dashes <draft>`, and the first draft of the source skipped
        # them entirely - it short-circuited here, so the tool would have missed the
        # exact case it was written for on the population that has it today.
        for span in BACKTICK_RX.findall(FENCE_RX.sub("", seg)):
            span = span.strip()
            if not CMDISH_RX.match(span):
                continue
            ph = PLACEHOLDER_RX.findall(span)
            if not ph:
                continue
            rep.add(name, "suspect", span,
                    "command-shaped, with an unbound placeholder <%s> the handbook "
                    "never binds - HEURISTIC, look here (undeclared, so nothing can "
                    "confirm this is a check)" % ph[0])
        flush_heuristic()
        return {"file": name, "checks": 0, "negatives": len(negatives),
                "declared": False}

    for cmd in checks:
        # THE SHARED RESOLVER, on the one input it is right for: a whole command. The
        # token pass above reads path-shaped spans and deliberately skips anything it
        # cannot prove is a file, so `bash bin/verify` - no extension, no anchor -
        # falls through it. The resolver unwraps the interpreter and answers exactly
        # this, with the interpreter, env-var and UNDECIDABLE rules that each cost a
        # real defect to learn. Deduped against the token pass by resolved path so
        # one dead script is one row.
        script, script_exists = resolver.resolve_hook_command(cmd)
        if script is not None and script_exists and script not in seen_dead:
            seen_dead.add(script)
            rep.add(name, "resolved", cmd, show(script, root))
        if script is not None and not script_exists and script not in seen_dead:
            seen_dead.add(script)
            rep.add(name, "dead", cmd,
                    "runs %s - not on disk" % show(script, root),
                    blocking=enforced)

        # Quoted spans are stripped first: `grep -rq "<script>" dist/` carries an
        # HTML tag, not an unbound metavariable, and flagging it both blocked a
        # legitimate check and suppressed its execution.
        placeholders = PLACEHOLDER_RX.findall(
            re.sub(r"'[^']*'|\"[^\"]*\"", "", cmd))
        if placeholders:
            # The content-writer shape. Mechanical, binary, and it names WHY the
            # check was never runnable rather than guessing at an argument.
            rep.add(name, "not-runnable", cmd,
                    "unbound placeholder <%s> - the handbook never binds it, so this "
                    "command cannot be executed as written" % placeholders[0],
                    blocking=True)
            continue

    flush_heuristic()

    # PAIRED POSITIONALLY. A bare `if not negatives` let ONE negative certify every
    # check in the section - and the founding defect was THREE commands, so declaring
    # a negative for the first would have closed the row on all three and printed
    # clean. Every check needs its own falsification.
    for _i, _chk in enumerate(checks):
        if _i >= len(negatives):
            rep.add(name, "unproven", _chk[:110],
                    "no `Negative:` paired with this check (%d checks, %d negatives) "
                    "- it has never been observed failing and may be testing nothing"
                    % (len(checks), len(negatives)), blocking=False)

    checked_negative = []
    for neg in negatives:
        if PLACEHOLDER_RX.search(re.sub(r"'[^']*'|\"[^\"]*\"", "", neg)):
            rep.add(name, "not-runnable", neg,
                    "unbound placeholder in the negative case", blocking=True)
            continue
        checked_negative.append(neg)
        rep.add(name, "declared-negative", neg,
                "declared; NOT executed - see the module docstring")

    # DECLARED, in the sense the docstring states: a pair is present, paired,
    # backticked (the regexes only match backticked commands) and placeholder-free.
    placeholders = [c for c in checks
                    if PLACEHOLDER_RX.search(re.sub(r"'[^']*'|\"[^\"]*\"", "", c))]
    declared = bool(checks) and len(checked_negative) >= len(checks) and not placeholders
    return {"file": name, "checks": len(checks), "negatives": len(negatives),
            "declared": declared}


def agent_paths(root):
    """Every `.md` under `.opencode/agents`, recursively, sorted.

    os.walk, not listdir: a handbook under `.opencode/agents/<dept>/` was invisible to
    a flat listing, while the resolver this imports walks the tree. PERSONAL scope is
    deliberately NOT read - these are the PROJECT's employees.
    """
    base = os.path.join(root, AGENTS)
    shipped = survey_module.shipped_files(root)
    return sorted(
        os.path.join(dp, f)
        for dp, _dn, fns in os.walk(base) for f in fns
        if f.endswith(".md")
        and os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/") not in shipped
    )


def select_agent(all_paths, wanted, root):
    """The one handbook `--agent` names, or an error naming why none/several did."""
    paths = []
    for _p in all_paths:
        try:
            with open(_p, encoding="utf-8") as _fh:
                _b = _fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        _fm = FRONTMATTER_RX.search(_b)
        # Quotes stripped and the whole value taken, matching the resolver's NAME_RX.
        # `name: "code-evaluator"` captured the quotes and made the agent unreachable
        # by its own name; `name: content writer` captured "content".
        _nm = re.search(r"^name:[ \t]*(.+?)[ \t]*$", _fm.group(1), re.M) if _fm else None
        _val = _nm.group(1).strip("\"'") if _nm else None
        if os.path.basename(_p)[:-3] == wanted or _val == wanted:
            paths.append(_p)
    if len(paths) > 1:
        # `--agent` promises ONE employee. Selecting two reported on a file the
        # caller did not name. Ambiguity is refused, never resolved by read order.
        raise LookupError(
            "%r matches %d handbooks - %s. Refusing: --agent names ONE employee."
            % (wanted, len(paths), ", ".join(show(_x, root) for _x in paths)))
    if not paths:
        raise LookupError(
            "no handbook named %r under %s (%d present) - the tree was read; the "
            "name did not match" % (wanted, os.path.join(root, AGENTS),
                                    len(all_paths)))
    return paths


def check(root, agent=None, resolver=None):
    """Read every handbook and return the report as a dict.

    Raises IOError when the tree cannot be read at all, and LookupError when
    `--agent` names none or several. A FILE that cannot be read is reported in
    `unreadable` and is never a crash (exit 2, never 0).
    """
    root = os.path.abspath(root)
    agents_dir = os.path.join(root, AGENTS)
    if not os.path.isdir(agents_dir):
        raise IOError("no %s under %s" % (AGENTS, root))
    all_paths = agent_paths(root)
    paths = select_agent(all_paths, agent, root) if agent else all_paths
    if not paths:
        raise IOError("no handbooks under %s" % agents_dir)

    if resolver is None:
        resolver = load_census().Census(root)
    owned = owned_handbooks(root)
    rep = Report()
    verdicts = []
    for p in paths:
        try:
            with open(p, encoding="utf-8") as fh:
                body = fh.read()
        except (OSError, UnicodeDecodeError) as exc:
            # Quarantine is counted, never silent: an unreadable file is reported,
            # and the exit is 2, never 0 on a target that could not be opened.
            rep.unreadable.append((p, str(exc)))
            continue
        verdicts.append(check_handbook(p, body, root, rep, resolver, owned))

    return {
        "root": root,
        "rows": rep.rows,
        "unreadable": rep.unreadable,
        "findings": rep.findings,
        "handbooks": verdicts,
        "exit": 2 if rep.unreadable else (1 if rep.findings else 0),
    }


GLYPHS = {"resolved": "+", "dead": "!", "undecidable": "?",
          "not-runnable": "!", "unproven": "~", "declared-negative": ".",
          "undeclared": "~", "ambiguous-markup": "!", "no-section": "~",
          "suspect": "?", "malformed-check": "!", "orphan-negative": "!"}


def print_usage(stream):
    stream.write(
        "usage: owf checkrun [--root DIR] [--agent NAME] [--json PATH] [--quiet]\n\n"
        "Resolves the file every handbook's ## Verification names (RESOLVED/DEAD by\n"
        "file existence) and reports whether a `Check:`/`Negative:` pair is DECLARED.\n"
        "Executes nothing, by design. Exit 1 means at least one finding; 2 means a\n"
        "tree or file could not be read.\n")
    stream.flush()


def print_report(data, quiet=False):
    """Every count, including the zeroes. A zero is a measurement; silence is not."""
    if quiet:
        return
    current = None
    for r in data["rows"]:
        if r["agent"] != current:
            current = r["agent"]
            print("\nCHECKS  %s" % current)
        print("  %s %-18s %s" % (GLYPHS.get(r["kind"], "."), r["kind"],
                                 r["subject"][:64]))
        if r["detail"]:
            print("      %s" % r["detail"])
    for p, exc in data["unreadable"]:
        print("  ! unreadable        %s\n      %s" % (p, exc))

    counts = {}
    for row in data["rows"]:
        counts[row["kind"]] = counts.get(row["kind"], 0) + 1
    print("\n  %d resolved - %d dead - %d undecidable - %d not-runnable"
          % (counts.get("resolved", 0), counts.get("dead", 0),
             counts.get("undecidable", 0), counts.get("not-runnable", 0)))
    print("  %d unproven - %d undeclared - %d declared-negative - %d suspect - "
          "%d no-section - %d malformed - %d orphan-negative"
          % (counts.get("unproven", 0), counts.get("undeclared", 0),
             counts.get("declared-negative", 0), counts.get("suspect", 0),
             counts.get("no-section", 0), counts.get("malformed-check", 0),
             counts.get("orphan-negative", 0)))
    print("  (resolution and declaration reporting only - nothing is executed)")
    print("  %d quarantined - %d blocking finding(s)"
          % (len(data["unreadable"]), data["findings"]))


def run(argv):
    """`owf checkrun` - the source's argparse surface, hand-rolled to house style."""
    root = "."
    agent = None
    json_path = None
    quiet = False
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--root":
            if not args:
                sys.stderr.write("owf checkrun: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg == "--agent":
            if not args:
                sys.stderr.write("owf checkrun: --agent needs a name\n")
                return 2
            agent = args.pop(0)
        elif arg == "--json":
            if not args:
                sys.stderr.write("owf checkrun: --json needs a path\n")
                return 2
            json_path = args.pop(0)
        elif arg == "--quiet":
            quiet = True
        elif arg in ("-h", "--help"):
            print_usage(sys.stdout)
            return 0
        else:
            sys.stderr.write("owf checkrun: unknown argument %r\n" % arg)
            return 2

    # AN EMPTY --root IS A CALLER ERROR, NEVER A SILENT RETARGET TO CWD.
    # `${OWF_PROJECT_DIR}` is UNSET outside a hook, so every shipped
    # `--root "${OWF_PROJECT_DIR}"` block expands to `--root ""`. `os.path.abspath("")`
    # is the CWD, which is a real directory, so an is-it-a-directory guard passes and
    # the tool examines a tree nobody named.
    if not (root or "").strip():
        sys.stderr.write(
            "owf checkrun: --root is empty. ${OWF_PROJECT_DIR} is unset outside a "
            "hook; pass an explicit path.\n")
        return 2

    try:
        data = check(root, agent=agent)
    except LookupError as exc:
        sys.stderr.write("owf checkrun: %s\n" % exc)
        return 2
    except (IOError, OSError) as exc:
        sys.stderr.write("owf checkrun: %s\n" % exc)
        return 2
    except RuntimeError as exc:
        sys.stderr.write("owf checkrun: cannot load the owf-census resolver: %s\n" % exc)
        return 2

    print_report(data, quiet=quiet)

    if json_path:
        try:
            with open(json_path, "w", encoding="utf-8") as fh:
                json.dump({"root": data["root"], "rows": data["rows"],
                           "unreadable": data["unreadable"],
                           "findings": data["findings"],
                           "handbooks": data["handbooks"],
                           "exit": data["exit"]}, fh, indent=2, sort_keys=True)
        except OSError as exc:
            # Exit 1 means "findings, each named". A tool that could not write its
            # report has not found anything; it failed to run.
            sys.stderr.write("owf checkrun: cannot write %s: %s\n" % (json_path, exc))
            return 2

    # --quiet is the CI shape, and it must not silence the verdict. Blocking findings
    # ALWAYS reach stderr; --quiet suppresses the report, never the verdict.
    if quiet:
        for _p, _exc in data["unreadable"]:
            sys.stderr.write("owf checkrun: unreadable: %s: %s\n" % (_p, _exc))
        for r in data["rows"]:
            if r["blocking"]:
                sys.stderr.write("owf checkrun: %s: %s: %s\n"
                                 % (r["agent"], r["kind"], r["subject"][:80]))

    return data["exit"]


def main(argv=None):
    return run(sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
