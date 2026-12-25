#!/usr/bin/env python3
"""wf-heavy: one heavy job at a time, on this host's process shapes.

The defect it exists to prevent: one session's suites and browser runs loaded a 32-thread machine
to 68, because each command was polite and nothing limited them together. The port changed how a
job's processes are found, so these run real processes in the shape F50 measured: a server, its
`opencode-pty` daemon, and a shell per call that leads a group inside the daemon's session.

The lane is a temporary directory (`WF_HEAVY_DIR`): the computer's real queue is never touched.
Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
HEAVY = os.path.join(ROOT, "owf", "bin", "wf-heavy")

# A stand-in server: it starts a daemon named `opencode-pty`, then runs one line of JSON at a time.
# {"gate": call} answers what the gate says; {"run": command} has the daemon start the shell.
SERVER = r'''
import json, os, subprocess, sys
heavy, daemon_file = sys.argv[1:3]
daemon = subprocess.Popen([sys.executable, daemon_file], stdin=subprocess.PIPE,
                          start_new_session=True)
for line in sys.stdin:
    ask = json.loads(line)
    if "run" in ask:
        daemon.stdin.write((json.dumps([ask["run"], ask.get("mark", "")]) + "\n").encode()); daemon.stdin.flush()
        out = {}
    else:
        mode = "--gate" if "gate" in ask else "--release"
        p = subprocess.Popen([sys.executable, heavy, mode], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE)
        out = json.loads(p.communicate(json.dumps(list(ask.values())[0]).encode())[0].decode())
    print(json.dumps(out)); sys.stdout.flush()
daemon.stdin.close(); daemon.wait()
'''
DAEMON = r'''
import json, os, subprocess, sys
open("/proc/self/comm", "w").write("opencode-pty")
for line in sys.stdin:
    command, mark = json.loads(line)
    subprocess.Popen(["/bin/sh", "-c", command], preexec_fn=lambda: os.setpgid(0, 0),
                     stdin=subprocess.DEVNULL, env=dict(os.environ, OWF_HEAVY_CALL=mark))
'''


@unittest.skipUnless(os.path.isdir("/proc/self"), "the queue is Linux only")
class Queue(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="owf-heavy-")
        self.lane = os.path.join(self.tmp, "lane")
        for name, body in (("server.py", SERVER), ("daemon.py", DAEMON)):
            with open(os.path.join(self.tmp, name), "w") as handle:
                handle.write(body)
        self.env = dict(os.environ, WF_HEAVY_DIR=self.lane, WF_HEAVY_MAIN_HOLD="1",
                        WF_HEAVY_AGENT_HOLD="8")
        self.env.pop("WORKFORCE_HEAVY_JOBS", None)
        self.servers = []

    def tearDown(self):
        for server in self.servers:
            server.stdin.close()
            server.wait()
            server.stdout.close()
        end = time.time() + 5
        while self.holding() and time.time() < end:
            time.sleep(0.1)
        shutil.rmtree(self.tmp)

    def server(self):
        proc = subprocess.Popen(
            [sys.executable, os.path.join(self.tmp, "server.py"), HEAVY,
             os.path.join(self.tmp, "daemon.py")], env=self.env, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, start_new_session=True)
        self.servers.append(proc)
        return proc

    def ask(self, server, **what):
        server.stdin.write((json.dumps(what) + "\n").encode())
        server.stdin.flush()
        return json.loads(server.stdout.readline().decode())

    def call(self, command, agent="", session="ses_a", call="c1"):
        return {"session_id": session, "agent_id": agent, "agent_type": "coder" if agent else "",
                "tool_use_id": call, "cwd": self.tmp, "tool_input": {"command": command}}

    def holding(self):
        names = os.listdir(self.lane) if os.path.isdir(self.lane) else []
        return [n for n in names if n.startswith("slot-") and n.endswith(".json")]

    def marked(self, mark):
        """True while a live process carries the plugin's OWF_HEAVY_CALL mark."""
        needle = ("OWF_HEAVY_CALL=" + mark).encode()
        for name in os.listdir("/proc"):
            if not name.isdigit():
                continue
            try:
                with open("/proc/%s/environ" % name, "rb") as handle:
                    if needle in handle.read():
                        return True
            except OSError:
                pass
        return False

    def slot(self):
        with open(os.path.join(self.lane, "slot-0.json")) as handle:
            return json.load(handle)

    def wait_for(self, check, seconds=5):
        end = time.time() + seconds
        while time.time() < end:
            if check():
                return True
            time.sleep(0.05)
        return False

    def test_a_second_heavy_job_waits_and_starts_when_the_first_ends(self):
        one, two = self.server(), self.server()
        job = ": npm test; python3 -c 'import time; time.sleep(3)'"
        first = "false && npm test; " + job
        self.assertEqual({}, self.ask(one, gate=self.call(first)))
        self.ask(one, run=first, mark="c1")
        self.assertTrue(self.wait_for(lambda: self.slot().get("shell_pid")), "no shell found")
        denied = self.ask(two, gate=self.call("npm test", session="ses_b"))
        self.assertIn("one heavy shell job at a time", denied["deny"])
        self.assertIn("another session", denied["deny"])
        self.assertNotIn("time.sleep", denied["deny"], "another session's command was quoted")
        started = time.time()
        self.assertEqual({}, self.ask(two, gate=self.call("npm test", agent="kid",
                                                          session="ses_b")))
        self.assertGreater(time.time() - started, 0.5, "it did not wait")

    def test_a_job_is_its_group_not_the_daemons_session(self):
        # The defect of a straight port: every shell shares the daemon's session id, so a light
        # command left running would have held the slot of a job that had ended.
        server = self.server()
        self.ask(server, run="python3 -c 'import time; time.sleep(6)'")
        heavy = "false && npm test; python3 -c 'import time; time.sleep(1)'"
        self.ask(server, gate=self.call(heavy))
        self.ask(server, run=heavy, mark="c1")
        self.assertTrue(self.wait_for(lambda: self.slot().get("shell_pid")))
        self.assertTrue(self.wait_for(lambda: not self.holding(), 4), "the slot was kept")

    def test_a_shell_that_became_its_command_is_found(self):
        # `sh -c "<one command>"` replaces itself with the command, so its arguments name no shell.
        server = self.server()
        heavy = "python3 -m unittest does.not.exist.%s" % ("x" * 9)
        self.ask(server, gate=self.call(heavy))
        self.ask(server, run="exec python3 -c 'import time; time.sleep(2)'", mark="c1")
        self.assertTrue(self.wait_for(lambda: self.slot().get("shell_pid")), "no shell found")
        self.assertTrue(self.wait_for(lambda: not self.holding(), 5))

    def test_a_detached_job_keeps_its_turn(self):
        server = self.server()
        heavy = "false && npm test; (python3 -c 'import time; time.sleep(3)' &)"
        self.ask(server, gate=self.call(heavy))
        self.ask(server, run=heavy, mark="c1")
        # Deterministic: wait for the detached python carrying the call mark to exist
        # before the host reports the call returned. A fixed sleep loses this race under load.
        self.assertTrue(self.wait_for(lambda: self.marked("c1"), 5), "background job not started")
        self.ask(server, release=self.call(heavy))      # the host says the call returned
        time.sleep(1)
        self.assertTrue(self.holding(), "the slot was given up while the job ran")
        self.assertTrue(self.wait_for(lambda: not self.holding(), 10))

    def test_a_call_that_returned_before_it_was_seen_lets_go(self):
        server = self.server()
        self.ask(server, gate=self.call("npm test"))
        self.assertTrue(self.holding())
        self.assertEqual({"note": ""}, self.ask(server, release=self.call("npm test")))
        self.assertTrue(self.wait_for(lambda: not self.holding()))

    def neighbour(self, slot="b"):
        """Hold a place in the shared lane as Claude Code does: an flock on its slot file."""
        for name in ("lane", "lane/q"):
            if not os.path.isdir(os.path.join(self.tmp, name)):
                os.mkdir(os.path.join(self.tmp, name), 0o700)
        held = open(os.path.join(self.lane, "slot-" + slot), "w")
        fcntl.flock(held, fcntl.LOCK_EX)
        self.addCleanup(held.close)

    def heat(self, degrees):
        chip = os.path.join(self.tmp, "hwmon", "hwmon0")
        os.makedirs(chip)
        for name, text in (("name", "k10temp\n"), ("temp1_input", "%d\n" % (degrees * 1000))):
            with open(os.path.join(chip, name), "w") as handle:
                handle.write(text)

    def beside(self, agent="kid"):
        self.env.update(WF_HWMON_ROOT=os.path.join(self.tmp, "hwmon"), WF_HEAVY_HEAT_SECONDS="1",
                        WF_HEAVY_AGENT_HOLD="3")
        return self.ask(self.server(), gate=self.call("npm test", agent=agent))

    # The defect: Claude Code can keep a second place for one session's browser runs, with a heat
    # stop for whichever job starts second. An OpenCode job did not know the place, so it started
    # second on a hot computer (claude-workforce 1.122.0).
    def test_beside_the_browser_place_a_job_starts_only_when_cool(self):
        self.neighbour()
        self.heat(60)
        started = time.time()
        self.assertEqual({}, self.beside())
        self.assertGreater(time.time() - started, 0.8, "it did not take a full mean")

    def test_beside_the_browser_place_a_hot_computer_waits_and_says_so(self):
        self.neighbour()
        self.heat(91)
        self.assertIn("below 80 C, and it reads 91 C", self.beside()["deny"])

    def test_with_no_sensor_no_second_job_starts(self):
        self.neighbour()
        self.assertIn("temperature cannot be read", self.beside()["deny"])

    def test_never_more_than_two_jobs_beside_it_however_cool(self):
        self.neighbour()
        self.neighbour("0")
        self.heat(40)
        self.env["WORKFORCE_HEAVY_JOBS"] = "2"
        self.assertIn("Two heavy jobs already run", self.beside()["deny"])

    def test_heat_changes_nothing_while_the_browser_place_is_free(self):
        self.heat(95)
        started = time.time()
        self.assertEqual({}, self.beside())
        self.assertLess(time.time() - started, 0.9)

    def test_light_commands_and_the_off_switch_never_wait(self):
        server = self.server()
        self.assertEqual({}, self.ask(server, gate=self.call("git status")))
        self.assertEqual([], self.holding())
        self.env["WORKFORCE_HEAVY_JOBS"] = "off"
        self.assertEqual({}, self.ask(self.server(), gate=self.call("npm test")))
        self.assertEqual([], self.holding())


class Detect(unittest.TestCase):
    """A script that starts a browser through other files took no turn in the queue, and one held
    a graphics chip near 100% (relayed by a peer session, 2026-12-24). `script_launches_browser`."""

    TREE = os.path.join(ROOT, "tests", "fixtures", "heavy-imports")

    def detect(self, command, cwd=None):
        return subprocess.check_output([sys.executable, HEAVY, "--detect", command, "--cwd",
                                        cwd or self.TREE]).decode().split()[0]

    def test_a_launch_three_imports_down_is_heavy(self):
        self.assertEqual("HEAVY", self.detect("node deep.mjs"))

    def test_an_import_path_built_from_a_constant_is_followed(self):
        self.assertEqual("HEAVY", self.detect("node plus.mjs"))
        self.assertEqual("HEAVY", self.detect("node tick.mjs"))

    def test_a_path_the_script_computes_is_followed(self):
        for script in ("jobs/deep/root.mjs", "joined.cjs", "named.mjs"):
            self.assertEqual("HEAVY", self.detect("node " + script), script)

    def test_a_shell_script_is_read_and_a_comment_hides_nothing(self):
        # The apostrophe in the script's first line once opened a quote over the rest of it.
        self.assertEqual("HEAVY", self.detect("bash run.sh"))
        self.assertEqual("HEAVY", self.detect("nohup sh ./run.sh > log 2>&1 &"))
        self.assertEqual("HEAVY", self.detect("# it's next\nnode deep.mjs"))
        self.assertEqual("LIGHT", self.detect("echo ok # node deep.mjs"))

    def test_a_shell_script_that_is_light_parsed_or_only_written_is_light(self):
        self.assertEqual("LIGHT", self.detect("bash -n run.sh"))
        self.assertEqual("LIGHT", self.detect("bash loop.sh"))
        self.assertEqual("LIGHT", self.detect("cat > new.sh <<'E'\nnode deep.mjs\nE"))
        self.assertEqual("HEAVY", self.detect("cat > new.sh <<'E'\nnode deep.mjs\nE\nbash new.sh"))

    def test_only_parsing_a_script_is_light(self):
        self.assertEqual("LIGHT", self.detect("node --check lib/launch.mjs"))
        self.assertEqual("HEAVY", self.detect("node lib/launch.mjs --check"))

    def test_an_import_into_node_modules_is_not_followed(self):
        tmp = tempfile.mkdtemp(prefix="owf-heavy-")
        self.addCleanup(shutil.rmtree, tmp)
        os.makedirs(os.path.join(tmp, "node_modules", "x"))
        shutil.copy(os.path.join(self.TREE, "lib", "launch.mjs"),
                    os.path.join(tmp, "node_modules", "x", "i.mjs"))
        with open(os.path.join(tmp, "dep.mjs"), "w") as handle:
            handle.write("import './node_modules/x/i.mjs';\n")
        self.assertEqual("LIGHT", self.detect("node dep.mjs", tmp))


class HeldChip(unittest.TestCase):
    """When a loaded chip is reported while the job runs, from simulated readings every 10 s."""

    def setUp(self):
        import importlib.machinery
        import importlib.util
        self.lane = tempfile.mkdtemp(prefix="owf-heavy-")
        self.addCleanup(shutil.rmtree, self.lane)
        sys.dont_write_bytecode = True
        loader = importlib.machinery.SourceFileLoader("wf_heavy", HEAVY)
        self.heavy = importlib.util.module_from_spec(
            importlib.util.spec_from_loader("wf_heavy", loader))
        loader.exec_module(self.heavy)

    def told(self, loads):
        """The seconds at which a job with these readings is escalated."""
        state, out = {}, []
        for step, load in enumerate(loads):
            now, reading = 1000 + step * 10, {"pct": load, "how": "job"}
            self.heavy.gpu_hot(state, reading, now)
            if self.heavy.gpu_escalate(state, reading, now):
                out.append(step * 10)
        return out

    def info(self, **more):
        me = self.heavy._stat(os.getpid())
        return dict({"session": "ses_a", "agent_id": "ses_kid", "command": "node x.mjs --token=T",
                     "tool_use_id": "c1", "owner": me["pid"], "owner_start": me["start"],
                     "shell_pid": me["pid"], "shell_start": me["start"],
                     "shell_group": me["pgrp"]}, **more)

    def hot(self):
        return self.heavy.take_notes({"session_id": "ses_a"}, [self.lane], ("hot",))

    def test_two_unbroken_minutes_are_told_once(self):
        self.assertEqual([], self.told([95] * 12))
        self.assertEqual([120], self.told([95] * 60))
        self.assertEqual([], self.told(([95] * 11 + [10]) * 6))

    def test_after_a_break_it_is_told_again_but_not_within_ten_minutes(self):
        self.assertEqual([120, 720], self.told([95] * 13 + [10] + [95] * 80))

    def test_only_the_jobs_own_reading_reaches_the_desktop(self):
        sent = []
        self.heavy.desktop_notice = lambda info, esc: sent.append(info) or True
        run = {"secs": 120, "pct": 95, "peak": 99, "card": "card1"}
        self.heavy.escalate(self.lane, self.info(), dict(run, how="chip"))
        self.assertEqual([], sent)
        self.assertIn("does not prove", self.hot())
        self.heavy.escalate(self.lane, self.info(), dict(run, how="job"))
        self.assertEqual(1, len(sent))
        self.assertIn("ses_kid", self.hot())
        self.assertEqual("", self.hot(), "a notice was said twice")

    def test_a_notice_whose_job_has_ended_is_not_said(self):
        gone = 2 ** 22 + 1
        self.heavy.leave_note(self.lane, self.info(agent_id="", shell_pid=gone, shell_start=1,
                                                   shell_group=gone), "hot", "TEXT")
        self.assertEqual("", self.hot())
        self.assertEqual([], os.listdir(self.lane))


if __name__ == "__main__":
    unittest.main()
