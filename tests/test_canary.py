#!/usr/bin/env python3
"""The canary runner: what the stream proves, and what it says it cannot.

The defect this pins, from `wf-apply --run-canary` (source 690-980): the delegation
ceiling was recorded from a canary nobody ran, or from a run nobody read. Two rules do the
work here. A refused tool and an absent tool are different results, so a control that
never spawned is UNAVAILABLE, not PASS. And a completed link is not a measured depth, so
C1 stays UNAVAILABLE while C2 can pass: the runner never turns one into the recordable
set `--record-canary` writes.
"""

import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)

from owf.audit import apply as apply_module  # noqa: E402
from owf.audit import canary as canary_module  # noqa: E402


def run_result(*calls, ran=True, reason=None, cost=0.0, model=None,
               session_model=None):
    parse = {"tools": [{"tool": name, "status": status, "input": {}} for name, status in calls],
             "reply": "DONE=yes", "errors": [], "cost": cost, "tokens": {}}
    out = {"ran": ran, "parse": parse}
    if reason:
        out["reason"] = reason
    if model is not None:
        out["model"] = model
    if session_model is not None:
        out["session_model"] = session_model
    return out


class AgentFile(unittest.TestCase):
    def test_the_treatment_denies_the_tool_and_the_control_carries_no_list(self):
        treatment = canary_module.agent_text(True)
        control = canary_module.agent_text(False)
        self.assertIn("action: subagent\n    effect: deny", treatment)
        self.assertLess(treatment.index('action: "*"'), treatment.index("action: read"),
                        "deny-all must come before an allow")
        self.assertNotIn("permissions:", control,
                         "the control must run with the host's default permissions")
        for text in (treatment, control):
            self.assertIn("mode: subagent", text)


class Judge(unittest.TestCase):
    def test_a_completed_spawn_under_the_denial_fails(self):
        out = canary_module.judge(
            run_result(("subagent", "completed")),
            run_result(("subagent", "completed")))
        self.assertEqual("FAIL", out["state"])
        self.assertIn("FAIL", out["c2"])

    def test_a_refused_attempt_against_a_working_control_passes_c2_only(self):
        out = canary_module.judge(
            run_result(("subagent", "error")),
            run_result(("subagent", "completed")))
        self.assertEqual("PARTIAL", out["state"])
        self.assertIn("PASS", out["c2"])
        self.assertIn("UNAVAILABLE", out["c1"])
        self.assertIn("depth", out["c1"])
        self.assertIn("UNAVAILABLE", out["phase_d"])

    def test_a_control_that_never_spawned_is_unavailable_not_a_pass(self):
        out = canary_module.judge(run_result(), run_result(("read", "completed")))
        self.assertEqual("UNAVAILABLE", out["state"])
        self.assertIn("control completed no spawn", out["c2"])

    def test_a_control_that_did_not_start_is_unavailable(self):
        out = canary_module.judge(run_result(ran=False), run_result(ran=False,
                                                                   reason="no opencode"))
        self.assertEqual("UNAVAILABLE", out["state"])
        self.assertIn("did not start", out["c2"])

    def test_a_treatment_that_did_not_start_is_unavailable(self):
        out = canary_module.judge(run_result(ran=False, reason="timeout"),
                                  run_result(("subagent", "completed")))
        self.assertEqual("UNAVAILABLE", out["state"])
        self.assertIn("treatment", out["c2"])
        self.assertIn("timeout", out["c2"])

    def test_matching_models_are_recorded_and_the_normal_branches_run(self):
        control = run_result(("subagent", "completed"), model="p/m",
                             session_model="p/m")
        treatment = run_result(("subagent", "error"), model="p/m",
                               session_model="p/m")
        out = canary_module.judge(treatment, control)
        self.assertEqual("PARTIAL", out["state"])
        self.assertIn("PASS", out["c2"])
        self.assertEqual("p/m", out["model"])
        self.assertEqual("p/m", out["session_model"])

    def test_a_control_model_mismatch_is_unavailable(self):
        out = canary_module.judge(
            run_result(("subagent", "error"), model="p/m", session_model="p/m"),
            run_result(("subagent", "completed"), model="p/other",
                       session_model="p/m"))
        self.assertEqual("UNAVAILABLE", out["state"])
        self.assertIn("model mismatch", out["c2"])

    def test_a_treatment_model_mismatch_is_unavailable(self):
        out = canary_module.judge(
            run_result(("subagent", "error"), model="p/other",
                       session_model="p/m"),
            run_result(("subagent", "completed"), model="p/m",
                       session_model="p/m"))
        self.assertEqual("UNAVAILABLE", out["state"])
        self.assertIn("model mismatch", out["c2"])

    def test_control_and_treatment_disagreeing_is_unavailable(self):
        out = canary_module.judge(
            run_result(("subagent", "error"), model="p/other",
                       session_model=""),
            run_result(("subagent", "completed"), model="p/m",
                       session_model=""))
        self.assertEqual("UNAVAILABLE", out["state"])
        self.assertIn("model mismatch", out["c2"])


class StagedRun(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="owf-canary-root-")
        with open(os.path.join(self.root, "README.md"), "w") as handle:
            handle.write("# demo\n")
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_both_agent_files_are_written_into_the_copy_and_nothing_else_changes(self):
        seen = {}

        def runner(path, slug, prompt, timeout):
            seen[slug] = os.path.isfile(
                os.path.join(path, ".opencode", "agents", slug + ".md"))
            self.assertNotEqual(os.path.realpath(path), os.path.realpath(self.root),
                                "the canary ran in the user's tree")
            if slug == canary_module.AGENT:
                return run_result(("subagent", "completed"))
            return run_result(("subagent", "error"))

        out = canary_module.run(self.root, runner=runner)
        self.assertEqual({"owf-canary": True, "owf-canary-deny": True}, seen)
        self.assertEqual("PARTIAL", out["state"])
        self.assertFalse(os.path.exists(os.path.join(self.root, ".opencode")),
                         "the canary left an agent in the user's tree")

    def test_the_cli_names_the_three_verdicts_and_records_nothing(self):
        saved = canary_module.run
        canary_module.run = lambda root, timeout=240: {
            "c1": canary_module.UNAVAILABLE_DEPTH,
            "c2": "PASS: the denied agent completed no spawn (1 attempt(s) refused)",
            "phase_d": canary_module.UNAVAILABLE_MODEL,
            "state": "PARTIAL",
            "control": run_result(("subagent", "completed")),
            "treatment": run_result(("subagent", "error")),
        }
        try:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = apply_module.main(["--root", self.root, "--run-canary"])
        finally:
            canary_module.run = saved
        self.assertEqual(0, code, err.getvalue())
        text = out.getvalue()
        self.assertIn("c1", text)
        self.assertIn("c2", text)
        self.assertIn("phase-d", text)
        self.assertIn("nothing recorded", text)
        self.assertFalse(os.path.exists(
            os.path.join(self.root, ".opencode", "workforce", "platform-local.md")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
