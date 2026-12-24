#!/usr/bin/env python3
"""wf-heavy: one heavy job at a time, on this host's process shapes.

The defect it exists to prevent: one session's suites and browser runs loaded a 32-thread machine
to 68, because each command was polite and nothing limited them together. The port changed how a
job's processes are found, so these run real processes in the shape F50 measured: a server, its
`opencode-pty` daemon, and a shell per call that leads a group inside the daemon's session.

The lane is a temporary directory (`WF_HEAVY_DIR`): the computer's real queue is never touched.
Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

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
        time.sleep(0.5)
        self.ask(server, release=self.call(heavy))      # the host says the call returned
        time.sleep(1)
        self.assertTrue(self.holding(), "the slot was given up while the job ran")
        self.assertTrue(self.wait_for(lambda: not self.holding(), 6))

    def test_a_call_that_returned_before_it_was_seen_lets_go(self):
        server = self.server()
        self.ask(server, gate=self.call("npm test"))
        self.assertTrue(self.holding())
        self.assertEqual({"note": ""}, self.ask(server, release=self.call("npm test")))
        self.assertTrue(self.wait_for(lambda: not self.holding()))

    def test_light_commands_and_the_off_switch_never_wait(self):
        server = self.server()
        self.assertEqual({}, self.ask(server, gate=self.call("git status")))
        self.assertEqual([], self.holding())
        self.env["WORKFORCE_HEAVY_JOBS"] = "off"
        self.assertEqual({}, self.ask(self.server(), gate=self.call("npm test")))
        self.assertEqual([], self.holding())


if __name__ == "__main__":
    unittest.main()
