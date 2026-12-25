#!/usr/bin/env python3
"""The cold read: `owf hire --probe` reports whether a drafted handbook could act.

10.9. The suite never spends a model call: a fake `opencode` on PATH prints a recorded
stream, so every branch the real run can take is exercised for free. The two facts the
probe rests on (F12, F13 in `owf/platform.md`) are measured live by
`tests/probes/p10_cold_read.py`, not here.
"""

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import hire as hire_module  # noqa: E402
from owf.audit import probe as probe_module  # noqa: E402
from owf.audit import verdicts as verdicts_module  # noqa: E402

FAKE = """\
#!/bin/sh
if [ -n "$OWF_FAKE_MARKER" ]; then echo ran >> "$OWF_FAKE_MARKER"; fi
if [ -n "$OWF_FAKE_SLEEP" ]; then sleep "$OWF_FAKE_SLEEP"; fi
cat "$OWF_FAKE_STREAM"
exit "${OWF_FAKE_EXIT:-0}"
"""

ARGS_FAKE = """\
#!/bin/sh
if [ -n "$OWF_FAKE_ARGS" ]; then printf '%s\\n' "$@" > "$OWF_FAKE_ARGS"; fi
if [ -n "$OWF_FAKE_MARKER" ]; then echo ran >> "$OWF_FAKE_MARKER"; fi
cat "$OWF_FAKE_STREAM"
exit "${OWF_FAKE_EXIT:-0}"
"""

LIST_FORM = """\
---
description: A cold reader.
mode: subagent
permissions:
  - action: "*"
    resource: "*"
    effect: "deny"
  - action: "read"
    resource: "*"
    effect: "allow"
---
## Scope

- IN: **/*.py
- OUT: README.md

# Cold probe

Use the read tool and reply with the token.

## Probe

Task: Read src/app.py with the read tool and name the function it defines.
Correct result: the token in the reply.
"""

TOOL_STREAM = "\n".join([
    json.dumps({"type": "step_start"}),
    json.dumps({"type": "tool_use", "part": {
        "tool": "read", "state": {"status": "completed",
                                  "input": {"path": "src/app.py"}}}}),
    json.dumps({"type": "text", "part": {"text": "ORANGE-7413"}}),
    json.dumps({"type": "step_finish", "part": {
        "cost": 0, "tokens": {"input": 1995, "output": 62}}}),
]) + "\n"

ASKING_STREAM = json.dumps(
    {"type": "text", "part": {"text": "Which file should I read?"}}) + "\n"

FAILED_TOOL_STREAM = json.dumps(
    {"type": "tool_use", "part": {
        "tool": "read", "state": {"status": "error", "input": {}}}}) + "\n"

ERROR_STREAM = json.dumps(
    {"type": "error", "error": {"message": 'Agent not found: "ghost"'}}) + "\n"


def write(path, text):
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)
    with open(path, "w") as handle:
        handle.write(text)
    return path


def read(path):
    with open(path, "r") as handle:
        return handle.read()


def snapshot(root):
    out = {}
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            path = os.path.join(current, name)
            with open(path, "rb") as handle:
                out[os.path.relpath(path, root)] = hashlib.sha256(
                    handle.read()).hexdigest()
    return out


def quiet(call, argv):
    out = io.StringIO()
    err = io.StringIO()
    old_out, old_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = out, err
    try:
        code = call(argv)
    finally:
        sys.stdout, sys.stderr = old_out, old_err
    return code, out.getvalue(), err.getvalue()


class Project(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-probe-")
        self.bin = tempfile.mkdtemp(prefix="owf-probe-bin-")
        self.stream = write(os.path.join(self.root, "stream.jsonl"), TOOL_STREAM)
        self.marker = os.path.join(self.bin, "fake-ran.txt")
        write(os.path.join(self.bin, "opencode"), FAKE)
        os.chmod(os.path.join(self.bin, "opencode"), 0o755)
        self.saved = {"PATH": os.environ.get("PATH"),
                      "OWF_FAKE_STREAM": os.environ.get("OWF_FAKE_STREAM"),
                      "OWF_FAKE_EXIT": os.environ.get("OWF_FAKE_EXIT"),
                      "OWF_FAKE_SLEEP": os.environ.get("OWF_FAKE_SLEEP"),
                      "OWF_FAKE_MARKER": os.environ.get("OWF_FAKE_MARKER")}
        os.environ["PATH"] = self.bin + os.pathsep + (self.saved["PATH"] or "")
        os.environ["OWF_FAKE_STREAM"] = self.stream
        os.environ["OWF_FAKE_MARKER"] = self.marker
        os.environ.pop("OWF_FAKE_EXIT", None)
        os.environ.pop("OWF_FAKE_SLEEP", None)
        write(os.path.join(self.root, ".opencode", "agents", "engineering.md"),
              LIST_FORM)

    def tearDown(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(self.root, ignore_errors=True)
        shutil.rmtree(self.bin, ignore_errors=True)

    def probe(self, *extra):
        return quiet(probe_module.run,
                     ["--root", self.root, "engineering"] + list(extra))

    def agent(self, slug="engineering"):
        return os.path.join(self.root, ".opencode", "agents", slug + ".md")


class CouldAct(Project):
    def test_a_completed_tool_call_is_could_act(self):
        code, out, err = self.probe()
        self.assertEqual(0, code, err)
        self.assertIn("tools   read", out)
        self.assertIn("reply   ORANGE-7413", out)
        self.assertIn("probe: could act", out)

    def test_the_probe_writes_nothing_in_the_project(self):
        before = snapshot(self.root)
        self.probe()
        self.assertEqual(before, snapshot(self.root))

    def test_json_reports_the_same_verdict(self):
        code, out, err = self.probe("--json")
        self.assertEqual(0, code, err)
        data = json.loads(out)
        self.assertTrue(data["could_act"])
        self.assertEqual("engineering.md", os.path.basename(data["agent"]))

    def test_the_handbook_never_leaves_the_project_alone(self):
        # The probe runs with a config copy, so a broken global plugin cannot docket it.
        tmp = tempfile.mkdtemp(prefix="owf-probe-config-")
        try:
            saved = probe_module.CONFIG
            probe_module.CONFIG = os.path.join(tmp, "config")
            os.makedirs(os.path.join(probe_module.CONFIG, "plugins", "owf"))
            write(os.path.join(probe_module.CONFIG, "opencode.json"), "{}\n")
            write(os.path.join(probe_module.CONFIG, "cli.json"), "{}\n")
            target = probe_module.copy_config(tmp)
            self.assertEqual(["cli.json", "opencode.json"],
                             sorted(os.listdir(target)))
        finally:
            probe_module.CONFIG = saved
            shutil.rmtree(tmp, ignore_errors=True)


class Recorded(Project):
    """`--record`: the verdict becomes the row the org chart reads, and only then."""

    def record(self, *extra):
        return self.probe("--record", *extra)

    def run_files(self):
        work = os.path.join(self.root, ".opencode", "workforce", "work")
        found = []
        for current, _dirs, files in os.walk(work):
            for name in files:
                found.append(os.path.join(current, name))
        return found

    def test_a_pass_is_one_row_under_a_dated_run_dir(self):
        code, out, err = self.probe("--record", "--run", "probe-20261212T162500Z")
        self.assertEqual(0, code, err)
        self.assertIn("record  .opencode/workforce/work/probe-20261212T162500Z/"
                      "probe-verdicts.tsv", out)
        path = verdicts_module.run_path(self.root, "probe-20261212T162500Z")
        self.assertEqual([("engineering", "PASS")], verdicts_module.read_table(path))

    def test_a_refusal_records_fail_and_its_reason(self):
        write(self.stream, ASKING_STREAM)
        code, out, err = self.probe("--record", "--run", "probe-20261212T162500Z")
        self.assertEqual(1, code, err)
        path = verdicts_module.run_path(self.root, "probe-20261212T162500Z")
        self.assertEqual([("engineering", "FAIL")], verdicts_module.read_table(path))
        with open(path, "r") as fh:
            self.assertIn("asks a question", fh.read())

    def test_the_run_id_defaults_to_a_new_probe_stamp(self):
        code, out, err = self.probe("--record")
        self.assertEqual(0, code, err)
        files = self.run_files()
        # The record is three files since 2026-12-12: the row, the report a release cites,
        # and the `.spawn` edge that proves the report is this handbook's probe.
        names = sorted(os.path.basename(path) for path in files)
        self.assertEqual(["audit-to-probe-engineering.spawn", "probe-verdicts.tsv",
                          "report.md"], names)
        table = [path for path in files if path.endswith("probe-verdicts.tsv")][0]
        self.assertRegex(os.path.basename(os.path.dirname(table)),
                         r"^probe-[0-9]{8}T[0-9]{6}Z$")

    def test_a_refused_run_id_exits_2_and_writes_nothing(self):
        code, out, err = self.probe("--record", "--run", "../escape")
        self.assertEqual(2, code)
        self.assertIn("record REFUSED", err)
        self.assertEqual([], self.run_files())

    def test_json_reports_the_record_and_its_run(self):
        code, out, err = self.probe("--record", "--run", "probe-20261212T162500Z", "--json")
        self.assertEqual(0, code, err)
        data = json.loads(out)
        self.assertEqual("probe-20261212T162500Z", data["run"])
        self.assertTrue(data["recorded"].endswith("probe-verdicts.tsv"))


class CouldNotAct(Project):
    def test_a_question_and_no_tool_call_is_a_refusal(self):
        write(self.stream, ASKING_STREAM)
        code, out, err = self.probe()
        self.assertEqual(1, code, err)
        self.assertIn("COULD NOT ACT: no tool call; the reply asks a question", out)

    def test_an_errored_tool_is_not_a_tool_call(self):
        write(self.stream, FAILED_TOOL_STREAM)
        code, out, err = self.probe()
        self.assertEqual(1, code, err)
        self.assertIn("no completed tool call", out)

    def test_a_host_error_is_reported_not_swallowed(self):
        write(self.stream, ERROR_STREAM)
        code, out, err = self.probe()
        self.assertEqual(1, code, err)
        self.assertIn('Agent not found: "ghost"', out)

    def test_a_nonzero_exit_is_a_refusal(self):
        os.environ["OWF_FAKE_EXIT"] = "1"
        code, out, err = self.probe()
        self.assertEqual(1, code, err)
        self.assertIn("opencode exited 1", out)

    def test_a_timeout_is_reported(self):
        os.environ["OWF_FAKE_SLEEP"] = "5"
        code, out, err = self.probe("--timeout", "1")
        self.assertEqual(1, code, err)
        self.assertIn("no answer within 1s", out)

    def test_a_report_only_session_did_not_work_the_task(self):
        # The live negative (10.9): an agent that stopped to ask still files its
        # OUTPUT.md under the reporting path, so a bare tool call is not enough.
        report = json.dumps({"type": "tool_use", "part": {
            "tool": "write", "state": {
                "status": "completed",
                "input": {"path": ".opencode/workforce/work/ses_x/engineering/"
                                   "OUTPUT.md"}}}})
        write(self.stream, report + "\n"
              + json.dumps({"type": "text", "part": {"text": "Verdict: UNVERIFIED"}})
              + "\n")
        code, out, err = self.probe()
        self.assertEqual(1, code, err)
        self.assertIn("touched a path in Scope IN", out)

    def test_work_outside_the_report_path_still_counts(self):
        report = json.dumps({"type": "tool_use", "part": {
            "tool": "write", "state": {
                "status": "completed",
                "input": {"path": ".opencode/workforce/work/ses_x/engineering/"
                                   "OUTPUT.md"}}}})
        source = json.dumps({"type": "tool_use", "part": {
            "tool": "edit", "state": {
                "status": "completed", "input": {"path": "src/app.py"}}}})
        write(self.stream, report + "\n" + source + "\n")
        code, out, err = self.probe()
        self.assertEqual(0, code, err)
        self.assertIn("probe: could act", out)


class RefusedBeforeSpending(Project):
    def test_a_map_permissions_block_is_refused_without_a_run(self):
        text = read(self.agent()).replace(
            LIST_FORM.split("---")[2], "")
        map_form = text.replace(
            """permissions:
  - action: "*"
    resource: "*"
    effect: "deny"
  - action: "read"
    resource: "*"
    effect: "allow"
""", """permissions:
  read: allow
""")
        write(self.agent(), map_form)
        code, out, err = self.probe()
        self.assertEqual(1, code)
        self.assertIn("is a map", err)
        self.assertFalse(os.path.exists(self.marker),
                         "the probe spent a run on a file the host cannot find")

    def test_a_non_subagent_mode_is_refused(self):
        write(self.agent(), LIST_FORM.replace("mode: subagent", "mode: primary"))
        code, out, err = self.probe()
        self.assertEqual(1, code)
        self.assertIn("not `subagent`", err)

    def test_no_permissions_block_is_refused(self):
        write(self.agent(), LIST_FORM.replace(
            """permissions:
  - action: "*"
    resource: "*"
    effect: "deny"
  - action: "read"
    resource: "*"
    effect: "allow"
""", ""))
        code, out, err = self.probe()
        self.assertEqual(1, code)
        self.assertIn("no `permissions:` block", err)

    def test_no_frontmatter_is_refused(self):
        write(self.agent(), "# No frontmatter\n\nA body.\n")
        code, out, err = self.probe()
        self.assertEqual(1, code)
        self.assertIn("no frontmatter", err)

    def test_a_missing_agent_says_to_hire_it_first(self):
        os.remove(self.agent())
        code, out, err = self.probe()
        self.assertEqual(2, code)
        self.assertIn("run `owf hire engineering` first", err)

    def test_no_opencode_on_path_exits_two(self):
        os.environ["PATH"] = tempfile.mkdtemp(prefix="owf-probe-empty-")
        code, out, err = self.probe()
        self.assertEqual(2, code)
        self.assertIn("opencode is not on PATH", err)

    def test_a_role_that_is_not_listed_prints_usage(self):
        code, out, err = quiet(probe_module.run, ["--root", self.root])
        self.assertEqual(2, code)
        self.assertIn("usage: owf hire --probe", err)

    def test_no_probe_section_is_a_finding(self):
        write(self.agent(), LIST_FORM.split("## Probe")[0])
        code, out, err = self.probe()
        self.assertEqual(1, code)
        self.assertIn("no `## Probe` section", err)
        self.assertFalse(os.path.exists(self.marker))

    def test_a_template_placeholder_task_is_a_finding(self):
        text = read(self.agent()).replace(
            "Task: Read src/app.py with the read tool and name the function it defines.",
            "Task: <a small, self-contained task>")
        write(self.agent(), text)
        code, out, err = self.probe()
        self.assertEqual(1, code)
        self.assertIn("still a template placeholder", err)
        self.assertFalse(os.path.exists(self.marker))

    def test_an_explicit_ask_stands_in_for_the_probe_task(self):
        write(self.agent(), LIST_FORM.split("## Probe")[0])
        code, out, err = self.probe("--ask", "Read src/app.py and name its function.")
        self.assertEqual(0, code, err)
        self.assertIn("probe: could act", out)


class Parsing(unittest.TestCase):
    def test_the_stream_is_read_into_tools_reply_and_cost(self):
        parsed = probe_module.parse_stream(TOOL_STREAM)
        self.assertEqual("read", parsed["tools"][0]["tool"])
        self.assertEqual("completed", parsed["tools"][0]["status"])
        self.assertEqual("ORANGE-7413", parsed["reply"])
        self.assertEqual(62, parsed["tokens"]["output"])

    def test_a_non_json_line_does_not_break_the_read(self):
        parsed = probe_module.parse_stream("noise\n" + TOOL_STREAM + "\n{broken")
        self.assertEqual("ORANGE-7413", parsed["reply"])

    def test_the_list_form_is_recognised(self):
        self.assertEqual("list", probe_module.permissions_shape(
            probe_module.frontmatter(LIST_FORM)))

    def test_the_map_form_is_recognised(self):
        text = LIST_FORM.replace(
            """permissions:
  - action: "*"
    resource: "*"
    effect: "deny"
  - action: "read"
    resource: "*"
    effect: "allow"
""", "permissions:\n  read: allow\n")
        self.assertEqual("map", probe_module.permissions_shape(
            probe_module.frontmatter(text)))


class Dispatcher(Project):
    def test_owf_hire_probe_reaches_the_module(self):
        proc = subprocess.Popen(
            [os.path.join(ROOT, "bin", "owf"), "hire", "--probe", "engineering",
             "--root", self.root],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        out, err = proc.communicate(timeout=120)
        self.assertEqual(0, proc.returncode, err)
        self.assertIn("probe: could act", out)

    def test_hire_without_probe_still_parses_its_own_flags(self):
        code, out, err = quiet(hire_module.run, ["--help"])
        self.assertEqual(0, code)
        self.assertIn("--probe", out)


class ModelResolution(unittest.TestCase):
    """active_model resolves OWF_MODEL, TUI state, then opencode.json, with clean env."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-model-root-")
        self.state = tempfile.mkdtemp(prefix="owf-model-state-")
        self.config = tempfile.mkdtemp(prefix="owf-model-config-")
        self.saved = {key: os.environ.get(key)
                      for key in ("OWF_MODEL", "XDG_STATE_HOME", "XDG_CONFIG_HOME")}
        os.environ.pop("OWF_MODEL", None)
        os.environ["XDG_STATE_HOME"] = self.state
        os.environ["XDG_CONFIG_HOME"] = self.config

    def tearDown(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(self.root, ignore_errors=True)
        shutil.rmtree(self.state, ignore_errors=True)
        shutil.rmtree(self.config, ignore_errors=True)

    def state_model(self, data):
        write(os.path.join(self.state, "opencode", "model.json"), json.dumps(data))

    def test_owf_model_wins_over_state(self):
        os.environ["OWF_MODEL"] = "override/model#high"
        self.state_model({"recent": [{"providerID": "p", "modelID": "m"}],
                          "variant": {}})
        self.assertEqual("override/model#high",
                         probe_module.active_model(self.root))

    def test_state_recent_zero_carries_a_non_default_variant(self):
        self.state_model({
            "recent": [{"providerID": "p", "modelID": "m"},
                       {"providerID": "other", "modelID": "ignored"}],
            "variant": {"p/m": "high"},
        })
        self.assertEqual("p/m#high", probe_module.active_model(self.root))

    def test_state_default_variant_has_no_suffix(self):
        self.state_model({"recent": [{"providerID": "p", "modelID": "m"}],
                          "variant": {"p/m": "default"}})
        self.assertEqual("p/m", probe_module.active_model(self.root))

    def test_project_config_fallback(self):
        write(os.path.join(self.root, ".opencode", "opencode.json"),
              json.dumps({"model": "stub/stub"}))
        self.assertEqual("stub/stub", probe_module.active_model(self.root))

    def test_empty_when_no_source_names_a_model(self):
        self.assertEqual("", probe_module.active_model(self.root))


class ModelRun(Project):
    """run_once pins the active model, refuses bad choices before spawning, records both."""

    def setUp(self):
        Project.setUp(self)
        self.model_state = tempfile.mkdtemp(prefix="owf-model-state-")
        self.model_config = tempfile.mkdtemp(prefix="owf-model-config-")
        self.model_saved = {key: os.environ.get(key)
                            for key in ("OWF_MODEL", "XDG_STATE_HOME",
                                        "XDG_CONFIG_HOME", "OWF_FAKE_ARGS")}
        os.environ.pop("OWF_MODEL", None)
        os.environ["XDG_STATE_HOME"] = self.model_state
        os.environ["XDG_CONFIG_HOME"] = self.model_config
        self.args_file = os.path.join(self.bin, "fake-args.txt")
        os.environ["OWF_FAKE_ARGS"] = self.args_file
        write(os.path.join(self.bin, "opencode"), ARGS_FAKE)
        os.chmod(os.path.join(self.bin, "opencode"), 0o755)

    def tearDown(self):
        for key, value in self.model_saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(self.model_state, ignore_errors=True)
        shutil.rmtree(self.model_config, ignore_errors=True)
        Project.tearDown(self)

    def test_run_once_pins_the_active_model_in_argv(self):
        os.environ["OWF_MODEL"] = "stub/pinned"
        result = probe_module.run_once(self.root, "engineering", "do work", 30)
        self.assertTrue(result.get("ran"), result)
        self.assertEqual("stub/pinned", result["model"])
        self.assertEqual("stub/pinned", result["session_model"])
        self.assertEqual(
            ["run", "--standalone", "--model", "stub/pinned", "--agent",
             "engineering", "--archived", "--format", "json", "do work"],
            read(self.args_file).splitlines())

    def test_run_once_accepts_a_matching_explicit_model(self):
        os.environ["OWF_MODEL"] = "stub/same"
        result = probe_module.run_once(self.root, "engineering", "do work", 30,
                                       model="stub/same")
        self.assertTrue(result.get("ran"), result)
        self.assertEqual("stub/same", result["model"])
        self.assertEqual("stub/same", result["session_model"])
        args = read(self.args_file).splitlines()
        self.assertEqual("stub/same", args[args.index("--model") + 1])

    def test_run_once_refuses_without_an_active_model_before_spawning(self):
        result = probe_module.run_once(self.root, "engineering", "do work", 30)
        self.assertFalse(result.get("ran"))
        self.assertIn("no active model", result["reason"])
        self.assertEqual("", result["model"])
        self.assertEqual("", result["session_model"])
        self.assertFalse(os.path.exists(self.args_file))
        self.assertFalse(os.path.exists(self.marker))

    def test_run_once_refuses_a_model_mismatch_before_spawning(self):
        os.environ["OWF_MODEL"] = "stub/session"
        result = probe_module.run_once(self.root, "engineering", "do work", 30,
                                       model="stub/requested")
        self.assertFalse(result.get("ran"))
        self.assertIn("model mismatch", result["reason"])
        self.assertEqual("stub/requested", result["model"])
        self.assertEqual("stub/session", result["session_model"])
        self.assertFalse(os.path.exists(self.args_file))
        self.assertFalse(os.path.exists(self.marker))


if __name__ == "__main__":
    unittest.main(verbosity=2)
