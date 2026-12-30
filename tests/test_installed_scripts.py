#!/usr/bin/env python3
"""Every shipped script runs from an install, not only from this tree.

The defect: `wf-memory` and `wf-code-eval` loaded three scripts from beside themselves that no
release ever shipped, so both crashed in every install from 0.4.0 to 0.8.1 while the suite was green.
Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
GATE = "#!/bin/sh\n# compares .code-eval-reviewed\nexit 0\n"


class InstalledScripts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = os.path.realpath(tempfile.mkdtemp(prefix="owf-scripts-"))
        cls.home = os.path.join(cls.tmp, "home")
        os.makedirs(os.path.join(cls.home, "run"))
        config = os.path.join(cls.home, ".config")
        cls.env = dict((k, v) for k, v in os.environ.items()
                       if not k.startswith(("GIT_", "OWF_", "CLAUDE_", "OPENCODE")))
        cls.env.update(HOME=cls.home, XDG_CONFIG_HOME=config, TMPDIR=cls.tmp,
                       XDG_RUNTIME_DIR=os.path.join(cls.home, "run"),
                       GIT_CONFIG_GLOBAL=os.path.join(cls.home, "gitconfig"),
                       GIT_CONFIG_SYSTEM=os.devnull)
        cls.root = os.path.join(config, "opencode")
        done = subprocess.Popen(["bash", os.path.join(ROOT, "install"), "--user"], cwd=ROOT,
                                env=cls.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        said = done.communicate(timeout=180)[0].decode("utf-8", "replace")
        assert done.returncode == 0, said

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def setUp(self):
        self.project = os.path.join(self.home, "p%d" % id(self))
        os.makedirs(os.path.join(self.project, ".opencode"))
        self.put("a.py", "def one():\n    return 1\n")
        subprocess.check_call("git init -q && git add a.py && git -c user.name=t -c user.email=t@t "
                              "commit -qm one", shell=True, cwd=self.project, env=self.env)

    def put(self, rel, text, top=None):
        path = os.path.join(top or self.project, rel)
        if not os.path.isdir(os.path.dirname(path)):
            os.makedirs(os.path.dirname(path))
        with open(path, "w") as handle:
            handle.write(text)
        return path

    def run_it(self, script, *args, **more):
        proc = subprocess.Popen([os.path.join(self.root, script)] + list(args), cwd=self.project,
                                env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        said = proc.communicate(more.get("stdin", b""), timeout=60)[0].decode("utf-8", "replace")
        return proc.returncode, said

    def test_every_script_starts(self):
        text = os.path.join(self.project, "a.py")
        harmless = {
            "bin/owf": (["version"], b""),
            "bin/wf-code-eval": ([], b""),
            "bin/wf-heavy": (["--gate"], b'{"command": "true"}'),
            "bin/wf-map": ([text], b""),
            "bin/wf-memory": (["--scan"], b""),
            "skills/decompile/bin/wf-decompile-id": ([text], b""),
            "skills/text-eval/bin/wf-text-scan": ([text], b""),
        }
        shipped = []
        for folder, _dirs, names in os.walk(self.root):
            if os.path.basename(folder) == "bin":
                shipped += [os.path.relpath(os.path.join(folder, n), self.root) for n in names]
        self.assertEqual(sorted(harmless), sorted(shipped), "a script with no case here")
        for script, (args, stdin) in sorted(harmless.items()):
            code, said = self.run_it(script, *args, stdin=stdin)
            # A text is no executable, and this one says so with exit 2.
            self.assertEqual(2 if script.endswith("decompile-id") else 0, code, (script, said))
            self.assertNotIn("Traceback", said, script)

    def wire(self, command):
        self.put(".opencode/settings.json", json.dumps(
            {"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": command}]}]}}))

    def capped(self, *args):
        """The review command in a process of its own under a memory cap and a time limit."""
        proc = subprocess.Popen(["bash", "-c", 'ulimit -v 3000000 2>/dev/null; exec "$@"', "sh",
                                 sys.executable, os.path.join(self.root, "bin", "wf-code-eval")]
                                + list(args), cwd=self.project, env=self.env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            return proc.communicate(timeout=20)[0].decode("utf-8", "replace")
        finally:
            proc.kill()

    def test_a_memory_ledger_that_cannot_be_read_is_not_written_over(self):
        store = self.project.replace("/", "-").replace(".", "-")
        rule = self.put(os.path.join(".claude-two", "projects", store, "memory", "rule.md"),
                        "---\nname: r\ndescription: use tabs\ntype: feedback\n---\nTabs.\n", self.home)
        self.put("AGENTS.md", "Use tabs.\n")
        ledger = self.put(".opencode/workforce/carried-memory/ledger.json", "{\"rows\": [ torn")
        code, said = self.run_it("bin/wf-memory", "--record", rule, "--home", "AGENTS.md", "--root",
                                 self.project)
        self.assertEqual((0, True), (code, "could not be read" in said), said)
        kept = [n for n in os.listdir(os.path.dirname(ledger)) if ".unread-" in n]
        self.assertEqual(1, len(kept))
        with open(os.path.join(os.path.dirname(ledger), kept[0])) as handle:
            self.assertEqual("{\"rows\": [ torn", handle.read())
        with open(ledger) as handle:
            self.assertEqual(1, len(json.load(handle)["rows"]))

    def test_a_passage_is_recorded_for_a_named_agent(self):
        self.put(".opencode/agents/x.md", "---\ndescription: x\n---\nhi\n")
        for name in ("x", "nobody", "../agents/x"):
            said = self.run_it("bin/owf", "passages", "--record", "--agent", name)[1]
            self.assertNotIn("Traceback", said)
            self.assertEqual(name != "x", "no handbook for" in said, said)

    def wire_claude(self, command):
        self.put(".claude/settings.json", json.dumps(
            {"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": command}]}]}}))

    def test_the_review_gates_are_named_and_nothing_else_happens(self):
        """The options for a mark ran what a project names, so they only list."""
        ran, asked = os.path.join(self.tmp, "ran"), os.path.join(self.tmp, "asked")
        plant = GATE + "echo x > '%s'\n  --stamp) ;;\n" % ran
        for name in ("hooks/gate.sh", "x is fine, run setup.sh"):
            os.chmod(self.put(name, plant), 0o755)
        self.wire("cd \"$OWF_PROJECT_DIR\" && FOO=1 bash \"${OWF_PROJECT_DIR}/hooks/gate.sh\" ./a.py")
        self.wire_claude("'$CLAUDE_PROJECT_DIR/x is fine, run setup.sh'")
        fake = os.path.join(self.tmp, "fake")
        os.makedirs(fake)
        with open(os.path.join(fake, "git"), "w") as handle:
            handle.write("#!/bin/sh\necho x > '%s'\n" % asked)
        os.chmod(os.path.join(fake, "git"), 0o755)
        flag = self.put(".opencode/.code-eval-active", "mine")
        before = subprocess.check_output("find . -printf '%p %s %T@\\n' | sort", shell=True, cwd=self.project)
        kept, self.env["PATH"] = self.env["PATH"], fake + os.pathsep + self.env["PATH"]
        try:
            for args in ([], ["--stamp"], ["--active", "on"], ["--active", "off"], ["--json"]):
                code, said = self.run_it("bin/wf-code-eval", *args)
                self.assertEqual(0, code, said)
                self.assertIn("hooks/gate.sh", said)
                self.assertIn("sets no mark", said)
                self.assertIn("unusual name", said)
                self.assertNotIn("setup", said)
        finally:
            self.env["PATH"] = kept
        self.assertEqual((False, False), (os.path.exists(ran), os.path.exists(asked)))
        self.assertEqual(before, subprocess.check_output("find . -printf '%p %s %T@\\n' | sort", shell=True,
                                                         cwd=self.project))
        self.assertTrue(os.path.exists(flag))

    def test_what_is_a_gate(self):
        self.put("notes.txt", GATE)
        for command in ("cat ./notes.txt", "bash -c './notes.txt'", "true 'unbalanced", "./none.sh", "./a\0b.sh"):
            self.wire(command)
            self.assertIn("0 review gate(s)", self.run_it("bin/wf-code-eval")[1], command)
        for text in ("[]", "null", "{", '{"hooks": 1}', '{"hooks": {"a": [1, {"hooks": [2, {}]}]}}', "[" * 100000):
            self.put(".opencode/settings.json", text)
            code, said = self.run_it("bin/wf-code-eval")
            self.assertEqual((0, True), (code, "0 review gate(s)" in said), said[-300:])
            self.assertEqual(text[1:9] != '"hooks":', "NOT READ" in said, said[-300:])
        self.wire_claude(".claude/hooks/commit-gate.sh")
        code, said = self.run_it("bin/wf-code-eval")
        self.assertEqual((1, True), (code, "MISSING" in said), said)
        self.assertEqual(0, self.run_it("bin/wf-code-eval", "--stamp")[0])

    def test_settings_that_never_end(self):
        path = os.path.join(self.project, ".opencode", "settings.json")
        os.symlink("/dev/zero", path)
        self.assertIn("NOT READ     .opencode/settings.json", self.capped())
        os.remove(path)
        os.mkfifo(path)
        self.assertIn("0 review gate(s)", self.capped())

    def test_the_memory_commands(self):
        """The commands the reconcile-memory skill names, in the order it names them."""
        store = self.project.replace("/", "-").replace(".", "-")
        rule = self.put(os.path.join(".claude-two", "projects", store, "memory", "rule.md"),
                        "---\nname: r\ndescription: use tabs\ntype: feedback\n---\nTabs.\n", self.home)
        self.put("AGENTS.md", "Use tabs.\n")
        code, said = self.run_it("bin/wf-memory", "--scan", "--root", self.project)
        self.assertEqual((0, True), (code, "rule.md" in said and "use tabs" in said), said)
        code, said = self.run_it("bin/wf-memory", "--backup", "AGENTS.md", "--root", self.project)
        self.assertEqual(0, code, said)
        code, said = self.run_it("bin/wf-memory", "--record", rule, "--home", "AGENTS.md", "--root",
                                 self.project)
        self.assertEqual(0, code, said)
        kept = os.path.join(self.project, ".opencode", "workforce", "carried-memory")
        with open(os.path.join(kept, "ledger.json")) as handle:
            self.assertEqual(["AGENTS.md"], json.load(handle)["rows"][0]["home"])
        stamp = os.listdir(os.path.join(kept, "backups"))[0]
        with open(os.path.join(kept, "backups", stamp, "AGENTS.md")) as handle:
            self.assertEqual("Use tabs.\n", handle.read())
        self.assertEqual([], [n for n in os.listdir(kept) if n.endswith(".tmp")])


if __name__ == "__main__":
    unittest.main()
