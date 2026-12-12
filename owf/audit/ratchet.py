#!/usr/bin/env python3
"""ratchet - monotonic improvement across audit runs, without a count.

Ported from `workforce/bin/wf-ratchet` (wave 4, G5 decided 2026-12-12). The source's defect
and its four verdicts are kept word for word:

    IMPROVED    in the baseline, gone now                      -> always allowed
    CARRIED     in both                                        -> allowed
    INHERITED   present now, and its PASS did not exist when
                the baseline was captured                      -> NOT a regression
    REGRESSION  present now, absent from the baseline, and its
                pass DID exist then                            -> the only failure

Keyed on FINDINGS, never totals: two integers cannot tell "fixed one, introduced one" from
"nothing changed". A baseline captured before a token joined the known set cannot have
contained its findings, which is what makes INHERITED decidable without a version number.

The source's detector is `wf-remainder.dead_scripts`, a wave-4 script this port DROPs as a
whole but whose detector is carried on its own at `owf/audit/dead_scripts.py` (the function,
not the manifest). It is bound here under the source's own token, `PASS-DEAD-SCRIPT`; preflight
findings ride the second token, `PASS-PREFLIGHT`. The detector set is a parameter of the
mechanism, so a later pass joins by adding its token to `KNOWN` and its rows to `findings()`.

Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import os
import re
import sys

BASELINE = os.path.join(".opencode", "workforce", "pass-baseline.md")
ROW_RX = re.compile(r"^\|\s*`(PASS-[A-Z-]+)`\s*\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|", re.M)
HDR_RX = re.compile(r"^captured-passes:\s*(.*)$", re.M)
# A markdown cell ends at the first UNESCAPED pipe; `\|` is the escape. Reader and writer
# are one pair: reading unescapes, writing escapes, so a value round-trips unchanged.
CELL_SPLIT_RX = re.compile(r"(?<!\\)\|")

KNOWN = ["PASS-DEAD-SCRIPT", "PASS-PREFLIGHT"]


def read(path):
    """A diagnostic must not die on the input it exists to diagnose."""
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except (IOError, OSError):
        return ""


def findings(root):
    """The host-side findings, keyed (token, artifact, locus, verdict).

    Two detectors, each under its own pass token. A preflight message names its artifact before
    the colon and its locus after it; a dead-script row is keyed on the skill file and the token,
    because the verdict behind it (UNRESOLVED or MISROUTED) can change without the finding being
    a different one. A message with no path is keyed to `-`, so it still has a stable identity.
    """
    out = []
    try:
        from owf.audit import preflight
    except ImportError:
        preflight = None
    if preflight is not None:
        raw = []
        for check in (preflight.check_config, preflight.check_agents,
                      preflight.check_skills, preflight.check_chart):
            try:
                raw.extend(check(root) or [])
            except Exception:                              # noqa: BLE001 - a diagnostic
                continue
        for message in raw:
            text = str(message)
            artifact, _sep, locus = text.partition(": ")
            if not _sep:
                artifact, locus = "-", text
            out.append(("PASS-PREFLIGHT", artifact.strip(), locus.strip(), "REPORT"))
    try:
        from owf.audit import dead_scripts
    except ImportError:
        dead_scripts = None
    if dead_scripts is not None:
        try:
            rows = dead_scripts.dead_scripts(root)
        except Exception:                                  # noqa: BLE001 - a diagnostic
            rows = []
        for skill, token, verdict in rows:
            out.append(("PASS-DEAD-SCRIPT", skill, token, verdict))
    return sorted(out)


def load_baseline(root):
    text = read(os.path.join(root, BASELINE))
    if not text.strip():
        return None, []
    header = HDR_RX.search(text)
    known = [token.strip() for token in header.group(1).split()] if header else []
    return known, [(m.group(1), m.group(2), m.group(3)) for m in ROW_RX.finditer(text)]


def split_cells(row_remainder):
    return CELL_SPLIT_RX.split(row_remainder)


def unescape_cell(cell):
    return cell.strip().replace(r"\|", "|")


def escape_cell(value):
    return value.replace("|", r"\|")


def annotations(text):
    """The `state` and `why` a human wrote into an existing baseline, keyed like a finding.

    A capture that hardcodes OPEN/empty destroys the two columns the header tells the reader
    to edit; the source measured that as silent data loss. Only those two columns are carried
    forward; the verdict is recomputed.
    """
    out = {}
    for match in ROW_RX.finditer(text):
        eol = text.find("\n", match.end())
        cells = split_cells(text[match.end():len(text) if eol == -1 else eol])
        state = unescape_cell(cells[1]) if len(cells) > 1 else ""
        why = unescape_cell(cells[2]) if len(cells) > 2 else ""
        out[(match.group(1), match.group(2), match.group(3))] = (state or "OPEN", why)
    return out


def capture(root, found):
    path = os.path.join(root, BASELINE)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    prior = annotations(read(path))
    lines = [
        "# Pass baseline",
        "",
        "Keyed on findings, never on totals. `captured-passes` is the token set known when",
        "this was written: a finding whose pass is absent from that list is INHERITED, not a",
        "regression. Written by `owf ratchet --capture`; a row is removed only by fixing the",
        "finding, and moving one to ACCEPTED requires a `why` citing a shipped rule.",
        "",
        "`--capture` PRESERVES the `state` and `why` of any row still found, keyed on",
        "(pass, artifact, locus). Edit those two columns here and nothing else.",
        "",
        "captured-passes: " + " ".join(KNOWN),
        "",
        "| pass | artifact | locus | verdict | state | why |",
        "|---|---|---|---|---|---|",
    ]
    for token, artifact, locus, verdict in found:
        state, why = prior.get((token, artifact, locus), ("OPEN", ""))
        state, why = escape_cell(state), escape_cell(why)
        lines.append("| `%s` | `%s` | `%s` | %s | %s |%s |"
                     % (token, artifact, locus, verdict, state,
                        " " + why if why else ""))
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return path


def verdicts(known_then, rows, found):
    """The four verdicts, as `{improved, carried, inherited, regressed}` key sets."""
    now = set((token, artifact, locus) for token, artifact, locus, _verdict in found)
    then = set(rows)
    improved = then - now
    carried = then & now
    new = now - then
    inherited = set(key for key in new if key[0] not in (known_then or []))
    regressed = new - inherited
    return {"improved": improved, "carried": carried,
            "inherited": inherited, "regressed": regressed}


USAGE = """owf ratchet - monotonic improvement across audit runs, without a count.

    owf ratchet [--root DIR]              compare findings to the baseline
    owf ratchet [--root DIR] --capture    write the baseline from current findings,
                                          preserving any hand-set state / why
    owf ratchet --help                    this text

--root defaults to `.`. The baseline lives at <root>/%s.
Exit 0 on improved, carried or inherited findings; exit 1 on a REGRESSION.
""" % BASELINE


def run(argv):
    if any(arg in ("--help", "-h") for arg in argv):
        print(USAGE, end="")
        return 0
    root = "."
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--root":
            if not args:
                sys.stderr.write("owf ratchet: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg == "--capture":
            continue
        else:
            sys.stderr.write("owf ratchet: unknown argument %r\n" % arg)
            return 2
    if not os.path.isdir(root):
        sys.stderr.write("owf ratchet: no such directory: %s\n" % root)
        return 2

    found = findings(root)
    if "--capture" in argv:
        path = capture(root, found)
        print("pass baseline   %d finding(s) captured · %d pass(es) known · %s"
              % (len(found), len(KNOWN), path))
        return 0

    known_then, rows = load_baseline(root)
    if known_then is None:
        print("pass ratchet    NO BASELINE - %d finding(s) present. "
              "Capture with `owf ratchet --root <dir> --capture`" % len(found))
        return 0
    result = verdicts(known_then, rows, found)
    print("pass ratchet    %d improved · %d carried · %d inherited · %d REGRESSION(S)"
          % (len(result["improved"]), len(result["carried"]),
             len(result["inherited"]), len(result["regressed"])))
    for token, artifact, locus in sorted(result["improved"]):
        print("  IMPROVED    %s  %s  %s" % (token, artifact, locus))
    for token, artifact, locus in sorted(result["inherited"]):
        print("  INHERITED   %s  %s  %s   (pass added since capture - not a regression)"
              % (token, artifact, locus))
    for token, artifact, locus in sorted(result["regressed"]):
        print("  REGRESSION  %s  %s  %s" % (token, artifact, locus))
    return 1 if result["regressed"] else 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
