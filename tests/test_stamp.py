#!/usr/bin/env python3
"""The stamp contract: one producer, a ledger, a release state, a gate, and versions.

Ported from `workforce/bin/wf-stamp`. The source's defect, kept in view: `contract-stamp`
had six readers and no producer, so CONTRACT-DRIFT was unreachable and a drifted contract
was indistinguishable from one nobody had ever stamped. These rules hold the port to the
mechanism instead of the prose:

  * a stamp round-trips: the line written is the line `classify` reads back as OK, the
    digest covers the declared check scripts and the section boundary, and a handbook with
    no machine-owned block refuses to be stamped at all;
  * a downgrade is refused: a handbook ahead of the installed release is left alone,
    because this install is older than the one that wrote it;
  * a release state is one of the source's values: the open `amended` record, or None,
    and every hold class is one of `held:HELD` / `held:UNAVAILABLE` / `held:pending`;
  * the audit gate passes on a supplied PASS and fails on every other supplied record,
    including a DEGRADED mark that names another run;
  * `--versions` moves an older stamp and refuses a hand-edited record (no END line);
  * a malformed record reads as unknown, not a crash: a bad ledger line, a truncated
    ORG-RECORD, a non-digest stamp value.
"""

import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import stamp as stamp_module  # noqa: E402

AGENTS = ".opencode/agents"


def write(root, rel, text):
    path = os.path.join(root, rel)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)
    return path


def read(path):
    with open(path, "r") as handle:
        return handle.read()


def quiet(callable_, *args, **kwargs):
    """(return value, what the run printed): the report is half of what these rules hold."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        result = callable_(*args, **kwargs)
    return result, buf.getvalue()


def fixture(version="1.0.0", handbook="3", stamp_value=None, procedure="- run the check\n",
            verification="- **Check:** `bash scripts/check.sh`\n", record=True, end=True):
    """A source-shaped handbook: the ORG-RECORD block, both sections, one declared check."""
    body = ""
    if record:
        body += "<!-- ORG-RECORD START -->\n"
        body += ("<!-- hired: 2026-01-01 | workforce-version: %s | handbook-version: %s -->\n"
                 % (version, handbook))
        body += "<!-- owns-records: roster.md -->\n"
        if stamp_value is not None:
            body += "<!-- contract-stamp: %s -->\n" % stamp_value
        if end:
            body += "<!-- ORG-RECORD END -->\n"
    body += "\n## Procedure\n\n" + procedure
    body += "\n## Verification\n\n" + verification
    return body


def deployed(root, name="engineer", **kwargs):
    """A tree with the handbook at `.opencode/agents/<name>.md` and its check script."""
    write(root, "scripts/check.sh", "#!/usr/bin/env bash\nexit 0\n")
    path = write(root, "%s/%s.md" % (AGENTS, name), fixture(**kwargs))
    return path


def ledger_lines(root, records):
    path = os.path.join(root, stamp_module.LEDGER_REL)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        for record in records:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    return path


def verdict(value, start, end, where="work/audit-20260101T000000Z/probe-engineer_1/OUTPUT.md",
            opened=False):
    return {"verdict": value, "lo": start, "hi": end, "date": "2026-01-01",
            "where": where, "open": opened}


class StampRoundTrip(unittest.TestCase):
    """The stamp line written is the one the reader reads back, over the same digest."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.path = deployed(self.root)
        self.body = read(self.path)

    def test_a_first_stamp_reads_back_ok_and_is_idempotent(self):
        state, digest, recorded = stamp_module.classify(self.body, self.root)
        self.assertEqual("UNSTAMPED", state)
        self.assertIsNone(recorded)
        self.assertIsNotNone(digest)

        stamped = stamp_module.write_stamp(self.body, digest)
        self.assertEqual("OK", stamp_module.classify(stamped, self.root)[0])
        self.assertIn("<!-- contract-stamp: sha256:%s -->" % digest, stamped)
        # Placed after `owns-records:`, the position the template puts it.
        self.assertLess(stamped.index("owns-records:"), stamped.index("contract-stamp:"))
        self.assertEqual(stamped, stamp_module.write_stamp(stamped, digest))

        write(self.root, "%s/engineer.md" % AGENTS, stamped)
        self.assertEqual("OK", stamp_module.classify(read(self.path), self.root)[0])

    def test_the_digest_covers_the_checks_script_and_the_section_boundary(self):
        digest = stamp_module.contract_digest(self.body, self.root)
        self.assertEqual([("scripts/check.sh", stamp_module.hashlib.sha256(
            b"#!/usr/bin/env bash\nexit 0\n").hexdigest())],
            stamp_module.declared_scripts(self.body, self.root))

        # Trailing whitespace is normalized away; a line crossing the section boundary is
        # not, which is the edit a drift check exists for.
        padded = self.body.replace("- run the check\n", "- run the check   \n")
        self.assertEqual(digest, stamp_module.contract_digest(padded, self.root))
        crossed = self.body.replace("- run the check\n", "- run\n- the check\n")
        self.assertNotEqual(digest, stamp_module.contract_digest(crossed, self.root))

        # The declared script's bytes are folded into the digest too.
        write(self.root, "scripts/check.sh", "#!/usr/bin/env bash\nexit 1\n")
        self.assertNotEqual(digest, stamp_module.contract_digest(self.body, self.root))

    def test_a_handbook_with_no_machine_owned_block_is_never_stamped(self):
        body = "## Procedure\n\n- one\n\n## Verification\n\n- `Check:` `x`\n"
        self.assertEqual(("NO-RECORD", None, None), stamp_module.classify(body, self.root))
        self.assertIsNone(stamp_module.write_stamp(body, "0" * 64))


class DowngradeRefused(unittest.TestCase):
    """A handbook ahead of the installed release is not moved backwards."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.path = deployed(self.root, version="2.0.0", handbook="7")
        self.before = read(self.path)

    def test_a_newer_handbook_is_left_alone(self):
        row = stamp_module.version_row(self.before, "1.9.0")
        self.assertEqual("newer", row["state"])

        code, out = quiet(stamp_module.stamp_versions, self.root, "1.9.0", execute=True)
        self.assertEqual(0, code)
        self.assertIn("newer", out)
        self.assertIn("is AHEAD of the installed 1.9.0", out)
        self.assertEqual(self.before, read(self.path))
        records, bad = stamp_module.ledger_read(self.root)
        self.assertEqual(0, bad)
        self.assertEqual([], [r for r in records if r.get("event") == "versioned"])

    def test_versions_compare_as_integers_not_strings(self):
        # `1.9.0` is older than `1.10.0`; a string compare says the opposite.
        self.assertEqual("newer", stamp_module.version_row(self.before, "1.9.0")["state"])
        self.assertEqual("owed", stamp_module.version_row(self.before, "2.0.1")["state"])
        self.assertEqual("owed", stamp_module.version_row(
            fixture(version="1.9.0"), "1.10.0")["state"])


class ReleaseState(unittest.TestCase):
    """UNRELEASED is one open `amended` record, and holds name source values."""

    def test_release_state_is_the_open_amendment_or_none(self):
        rel = ".opencode/agents/engineer.md"
        amended = {"event": "amended", "file": rel, "at": "2026-01-02T10:00:00Z",
                   "authority": ".opencode/workforce/personnel/AMD-1.md"}
        released = {"event": "released", "file": rel, "at": "2026-01-03T10:00:00Z",
                    "authority": "work/audit-x/probe-engineer_1/OUTPUT.md"}

        self.assertEqual(amended, stamp_module.release_state([amended], rel))
        self.assertIsNone(stamp_module.release_state([amended, released], rel))
        self.assertEqual(amended, stamp_module.release_state([amended, released, amended], rel))
        self.assertIsNone(stamp_module.release_state([amended], ".opencode/agents/other.md"))
        self.assertIsNone(stamp_module.release_state([released], rel))

    def test_every_hold_class_is_one_of_the_sources_values(self):
        failed = [verdict("FAIL: ## Procedure: no", 10, 10)]
        unavailable = [verdict("UNAVAILABLE: no model", 10, 10)]
        passed = [verdict("PASS", 10, 10)]
        self.assertEqual("held:HELD", stamp_module.held_class(failed))
        self.assertEqual("held:UNAVAILABLE", stamp_module.held_class(unavailable))
        self.assertEqual("held:pending", stamp_module.held_class(passed))
        self.assertEqual("held:pending", stamp_module.held_class(failed, probe_open=True))
        for records in (failed, unavailable, passed):
            self.assertIn(stamp_module.held_class(records), stamp_module.HELD_CLASSES)


class AuditGate(unittest.TestCase):
    """An audit's authority stamps only supplied text a probe passed."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.body = fixture()
        self.run = "audit-20260101T000000Z"

    def gate(self, verdicts=None, outputs=None, open_edges=None, body=None, corpus=None,
             ledger=None):
        return stamp_module.audit_gate(
            self.root, "engineer", body if body is not None else self.body,
            verdicts or {}, outputs or {}, self.run, open_edges, ledger, set(["engineer"]),
            corpus)

    def test_a_supplied_pass_passes_and_every_other_record_holds(self):
        self.assertIsNone(self.gate({"engineer": [verdict("PASS", 10, 10)]}))

        held, why = self.gate({"engineer": [verdict("FAIL: ## Procedure: no", 10, 10)]})
        self.assertEqual("held:HELD", held)
        self.assertIn("FAIL", why)

        held, _why = self.gate(
            {"engineer": [verdict("UNAVAILABLE: no model", 10, 10)]})
        self.assertEqual("held:UNAVAILABLE", held)

        held, why = self.gate()
        self.assertEqual("held:pending", held)
        self.assertIn("no PASS is recorded", why)

        held, why = self.gate(open_edges={"engineer": ["work/audit/probe-engineer_1.spawn"]})
        self.assertEqual("held:pending", held)
        self.assertIn("closed:", why)

    def test_the_latest_verdict_decides_and_a_degraded_mark_names_its_run(self):
        older_pass = verdict("PASS", 10, 10)
        later_fail = verdict("FAIL: ## Procedure: no", 20, 20)
        held, _why = self.gate({"engineer": [older_pass, later_fail]})
        self.assertEqual("held:HELD", held)

        marked = fixture(procedure="- not probed (spawning unavailable) in run %s\n"
                         % self.run)
        self.assertIsNone(self.gate(body=marked))
        stale = fixture(procedure="- not probed (spawning unavailable) in run "
                                  "audit-20250101T000000Z\n")
        held, _why = self.gate(body=stale)
        self.assertEqual("held:pending", held)

    def test_rule_five_holds_two_amendments_that_fail_on_one_section(self):
        rel = ".opencode/agents/engineer.md"
        ledger = [
            {"event": "amended", "file": rel, "at": "2026-01-01T00:00:00Z",
             "authority": ".opencode/workforce/personnel/AMD-1.md"},
            {"event": "amended", "file": rel, "at": "2026-01-02T00:00:00Z",
             "authority": ".opencode/workforce/personnel/AMD-2.md"},
        ]
        corpus = {"engineer": [
            verdict("FAIL: ## Procedure: first", 1767225600, 1767225600),
            verdict("FAIL: ## Procedure: second", 1767312000, 1767312000),
        ]}
        held, why = self.gate({"engineer": [verdict("FAIL: ## Procedure: third", 1767400000,
                                                    1767400000)]},
                              ledger=ledger, corpus=corpus)
        self.assertEqual("held:pending", held)
        self.assertIn("rule 5", why)


class VersionsMigration(unittest.TestCase):
    """`--versions` moves an older stamp and refuses a record a hand edit truncated."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_an_older_handbook_moves_and_the_ledger_records_it(self):
        path = deployed(self.root, version="0.1.0", handbook="2")
        code, out = quiet(stamp_module.stamp_versions, self.root, "0.3.0", execute=False)
        self.assertEqual(0, code)
        self.assertIn("would version", out)
        self.assertIn("handbook-version: 2", read(path))

        code, out = quiet(stamp_module.stamp_versions, self.root, "0.3.0", execute=True)
        self.assertEqual(0, code)
        self.assertIn("+ versioned", out)
        body = read(path)
        self.assertEqual(("0.3.0", 3), stamp_module.read_versions(body))
        records, _bad = stamp_module.ledger_read(self.root)
        versioned = [r for r in records if r.get("event") == "versioned"]
        self.assertEqual(1, len(versioned))
        self.assertEqual(".opencode/agents/engineer.md", versioned[0]["file"])

        # Already current on the second run: nothing is bumped twice.
        code, out = quiet(stamp_module.stamp_versions, self.root, "0.3.0", execute=True)
        self.assertEqual(0, code)
        self.assertIn("= current", out)
        self.assertEqual(("0.3.0", 3), stamp_module.read_versions(read(path)))

    def test_a_hand_edited_or_adopted_record_is_refused_whole(self):
        truncated = deployed(self.root, end=False)
        before = read(truncated)
        code, out = quiet(stamp_module.stamp_versions, self.root, "0.3.0", execute=True)
        self.assertEqual(1, code)
        self.assertIn("no END marker", out)
        self.assertEqual(before, read(truncated))
        self.assertEqual((None, None), stamp_module.read_versions(before))

        write(self.root, "%s/adopted.md" % AGENTS,
              "---\nmode: subagent\n---\n\n## Procedure\n\n- x\n\n## Verification\n\n- y\n")
        adopted = read(os.path.join(self.root, AGENTS, "adopted.md"))
        self.assertEqual("adopted", stamp_module.version_row(adopted, "0.3.0")["state"])
        code, out = quiet(stamp_module.stamp_versions, self.root, "0.3.0",
                          names=["adopted"], execute=True)
        self.assertEqual(0, code)
        self.assertIn("adopted", out)
        self.assertEqual(adopted, read(os.path.join(self.root, AGENTS, "adopted.md")))


class MalformedRecord(unittest.TestCase):
    """A record nobody can read is reported as unknown, never raised."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_a_bad_ledger_line_is_counted_not_raised(self):
        ledger_lines(self.root, [{"event": "stamped", "file": ".opencode/agents/a.md"}])
        path = os.path.join(self.root, stamp_module.LEDGER_REL)
        with open(path, "a") as handle:
            handle.write("{not json\n")
            handle.write('{"event": ""}\n')
        records, bad = stamp_module.ledger_read(self.root)
        self.assertEqual(1, len(records))
        self.assertEqual(2, bad)

    def test_a_truncated_record_and_a_non_digest_stamp_read_as_unknown(self):
        self.assertEqual((None, None),
                         stamp_module.read_versions(fixture(end=False)))
        self.assertEqual(None, stamp_module.org_record_span(fixture(end=False)))
        self.assertEqual((None, None), stamp_module.read_versions("## Procedure\n\n- x\n"))

        placeholder = fixture(stamp_value="(set at registration)")
        state, digest, recorded = stamp_module.classify(placeholder, self.root)
        self.assertEqual("UNSTAMPED", state)
        self.assertEqual("(set at registration)", recorded)
        self.assertIsNotNone(digest)

        truthful = fixture(stamp_value="sha256:" + "0" * 64)
        self.assertEqual("MISMATCH", stamp_module.classify(truthful, self.root)[0])
        for body in (placeholder, truthful, fixture(record=False), fixture()):
            self.assertIn(stamp_module.classify(body, self.root)[0], stamp_module.STATES)

    def test_a_delegating_tier_has_no_contract_to_stamp(self):
        body = "<!-- ORG-RECORD START -->\ntier: 2\n<!-- ORG-RECORD END -->\n"
        self.assertEqual(("N/A", None, None), stamp_module.classify(body, self.root))

    def test_a_bare_degraded_mark_counts_for_no_run(self):
        body = fixture(procedure="- not probed (spawning unavailable)\n")
        self.assertFalse(stamp_module.is_degraded(self.root, "engineer", body,
                                                  "audit-20260101T000000Z"))
        self.assertTrue(stamp_module.is_degraded(
            self.root, "engineer",
            body + "\nnot probed (spawning unavailable) in run audit-20260101T000000Z\n",
            "audit-20260101T000000Z"))


class PythonFloor(unittest.TestCase):
    """The module runs on python3.6: no f-strings, no 3.7-only subprocess keywords."""

    def test_the_stamp_module_holds_the_floor(self):
        source = read(os.path.join(ROOT, "owf", "audit", "stamp.py"))
        parts = source.split('"""')
        code = parts[0] + "".join(parts[2:])   # drop the module docstring
        self.assertIsNone(re.search(r"\bf['\"]", code))
        self.assertNotIn("capture_output=", code)
        self.assertIsNone(re.search(r"\btext\s*=", code))


class PublicSymbols(unittest.TestCase):
    """The four the mechanism ledger binds."""

    def test_the_stamp_symbols_are_callable(self):
        from owf.audit import stamp
        self.assertTrue(callable(stamp.write_stamp))
        self.assertTrue(callable(stamp.classify))
        self.assertTrue(callable(stamp.select_targets))
        self.assertTrue(callable(stamp.main))


if __name__ == "__main__":
    unittest.main()
