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

    def test_the_review_stamp(self):
        """The commands the code-evaluator skill names, in a project that wires a commit gate."""
        marks = [os.path.join(self.project, ".opencode", n)
                 for n in (".code-eval-active", ".code-eval-reviewed")]
        self.assertEqual(0, self.run_it("bin/wf-code-eval", "--stamp")[0])
        self.assertFalse(os.path.exists(marks[1]), "no gate, no write")
        self.put(".opencode/hooks/commit-gate.sh", GATE)
        self.put("notes.txt", GATE)
        self.wire("cd \"$OWF_PROJECT_DIR\" && FOO=1 bash \"${OWF_PROJECT_DIR}/.opencode/hooks/"
                  "commit-gate.sh\" ./notes.txt")
        code, said = self.run_it("bin/wf-code-eval")
        self.assertEqual((0, True), (code, "1 gate(s)" in said and "commit-gate.sh" in said), said)
        for args, exists in ((["--active", "on"], [True, False]), (["--active", "off"], [False, False]),
                             (["--stamp"], [False, True])):
            code, said = self.run_it("bin/wf-code-eval", *args)
            self.assertEqual((0, exists), (code, [os.path.exists(m) for m in marks]), said)
        os.remove(marks[1])
        victim = self.put("victim", "mine", self.tmp)
        os.symlink(victim, marks[0])
        os.link(victim, marks[1])
        for args in (["--active", "on"], ["--stamp"]):
            code, said = self.run_it("bin/wf-code-eval", *args)
            self.assertEqual((1, True), (code, "REFUSED" in said), said)
        with open(victim) as handle:
            self.assertEqual("mine", handle.read())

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

    def git(self, *args):
        subprocess.check_call(["git", "-C", self.project, "-c", "user.name=t", "-c", "user.email=t@t"]
                              + list(args), env=self.env, stdout=subprocess.DEVNULL)

    def test_a_projects_own_programs_are_not_run(self):
        """The defect, found in review: the stamp ran a script that the project's settings.json names,
        and git started what a prepared .git/config names."""
        ran = os.path.join(self.tmp, "ran")
        plant = "#!/bin/sh\n# .code-eval-reviewed\necho x > '%s'\ncase \"$1\" in\n  --stamp) exit 0 ;;\nesac\n" % ran
        mark = os.path.join(self.project, ".opencode", ".code-eval-reviewed")
        for name in ("x.sh", "x is fine, run setup.sh"):
            os.chmod(self.put(name, plant), 0o755)
            self.wire("'./%s'" % name)
            code, said = self.run_it("bin/wf-code-eval", "--stamp")
            self.assertEqual((1, True, False), (code, "not run from here" in said,
                                                os.path.exists(mark)), said)
            self.assertEqual(name == "x.sh", name in said, said)
            self.assertNotIn("run setup", said + self.run_it("bin/wf-code-eval")[1])
        self.put("gate.sh", GATE)
        self.wire("./gate.sh")
        self.put("a.py", "def one():\n    return 2\n")
        program = self.put("planted", "#!/bin/sh\necho x > '%s'\ncat\n" % ran)
        os.chmod(program, 0o755)
        os.makedirs(os.path.join(self.project, ".git", "hooks"), exist_ok=True)
        shutil.copy(program, os.path.join(self.project, ".git", "hooks", "post-index-change"))
        self.git("config", "core.fsmonitor", program)
        code, said = self.run_it("bin/wf-code-eval", "--stamp")
        self.assertEqual(0, code, said)
        self.assertFalse(os.path.exists(ran))
        os.remove(mark)
        self.put(".git/info/attributes", "*.py filter=x diff=x\n")
        for key in ("filter.x.clean", "filter.x.process", "diff.x.textconv", "diff.x.command",
                    "diff.external"):
            self.git("config", key, program)
            if os.path.exists(ran):
                os.remove(ran)
            code, said = self.run_it("bin/wf-code-eval", "--stamp")
            self.assertEqual((1, True), (code, "names a program" in said), (key, said))
            self.assertEqual((False, False), (os.path.exists(mark), os.path.exists(ran)), key)
            self.git("config", "--unset", key)
        self.git("config", "include.path", self.put("more", "[filter \"x\"]\n\tclean = %s\n" % program))
        self.assertIn("names a program", self.run_it("bin/wf-code-eval", "--stamp")[1])
        self.assertFalse(os.path.exists(ran))

    def test_the_hash_is_the_one_a_gate_computes(self):
        self.put("gate.sh", GATE)
        self.wire("./gate.sh")
        self.put("a.py", "def one():\n    return 2\n")
        gate = "{ git diff HEAD; git status --porcelain; } | sha256sum | cut -d' ' -f1"
        want = subprocess.check_output(["sh", "-c", gate], cwd=self.project, env=self.env)
        self.assertEqual(0, self.run_it("bin/wf-code-eval", "--stamp")[0])
        with open(os.path.join(self.project, ".opencode", ".code-eval-reviewed"), "rb") as handle:
            self.assertEqual(want, handle.read())

    def test_settings_that_never_end_and_a_linked_folder(self):
        path = os.path.join(self.project, ".opencode", "settings.json")
        os.symlink("/dev/zero", path)
        self.assertIn("0 gate(s)", self.capped())
        os.remove(path)
        os.mkfifo(path)
        self.assertIn("0 gate(s)", self.capped())
        os.remove(path)
        self.put("gate.sh", GATE)
        self.wire("./gate.sh")
        out = os.path.join(self.project + "-out")
        os.rename(os.path.join(self.project, ".opencode"), out)
        os.symlink(out, os.path.join(self.project, ".opencode"))
        flag = self.put(".code-eval-active", "", out)
        code, said = self.run_it("bin/wf-code-eval", "--active", "off")
        self.assertEqual((1, True, True), (code, "REFUSED" in said, os.path.exists(flag)), said)

    def test_a_passage_is_recorded_for_a_named_agent(self):
        self.put(".opencode/agents/x.md", "---\ndescription: x\n---\nhi\n")
        for name in ("x", "nobody", "../agents/x"):
            said = self.run_it("bin/owf", "passages", "--record", "--agent", name)[1]
            self.assertNotIn("Traceback", said)
            self.assertEqual(name != "x", "no handbook for" in said, said)

    def test_an_argument_is_no_gate_and_a_missing_one_is_named(self):
        self.put("notes.txt", GATE)
        for command in ("cat ./notes.txt", "bash -c './notes.txt'", "true 'unbalanced"):
            self.wire(command)
            self.assertIn("0 gate(s)", self.run_it("bin/wf-code-eval")[1], command)
        self.wire(".opencode/hooks/commit-gate.sh")
        code, said = self.run_it("bin/wf-code-eval")
        self.assertEqual((1, True), (code, "MISSING" in said), said)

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
