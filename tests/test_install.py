#!/usr/bin/env python3
"""9.7 and 9.8: the install ships the dispatcher, and the installed host verifies itself.

Every case installs into a temporary config root and a temporary HOME, so this tree and the
real `~/.config/opencode` are never touched. The checks the item names: `bin/owf` lands as an
executable, `owf/bridge/**` and `owf/audit/**` land where `import owf.…` resolves, the PATH
entry is a symlink when a writable `~/.local/bin` exists and a printed instruction when it does
not, and `owf verify` on the installed copy reads the install record rather than a manifest it
does not have.
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
INSTALL = os.path.join(ROOT, "install")


def run(argv, env=None, cwd=None):
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            universal_newlines=True, env=env, cwd=cwd)
    out, err = proc.communicate(timeout=180)
    return proc.returncode, out, err


class Installed(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="owf-install-")
        self.config = os.path.join(self.tmp, "config")
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(os.path.join(self.home, ".local", "bin"))
        self.env = dict(os.environ, XDG_CONFIG_HOME=self.config, HOME=self.home)
        self.env.pop("OPENCODE_DISABLE_CLAUDE_CODE", None)
        self.env.pop("OPENCODE_DISABLE_CLAUDE_CODE_PROMPT", None)
        self.root = os.path.join(self.config, "opencode")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def install(self, *args):
        return run(["bash", INSTALL, "--user"] + list(args), env=self.env, cwd=ROOT)

    def verify(self, *args):
        owf = os.path.join(self.root, "bin", "owf")
        return run([sys.executable, owf, "verify"] + list(args), env=self.env,
                   cwd=self.tmp)

    def test_a_dry_run_writes_nothing_and_names_the_dispatcher(self):
        code, out, err = self.install("--dry-run")
        self.assertEqual(0, code, err)
        self.assertFalse(os.path.exists(self.root),
                         "a dry run created the config root")
        self.assertIn("bin/owf", out)
        self.assertIn("owf/audit/probe.py", out)
        self.assertIn("would link", out)

    def test_the_install_ships_the_dispatcher_and_its_packages(self):
        code, out, err = self.install()
        self.assertEqual(0, code, err)
        dispatcher = os.path.join(self.root, "bin", "owf")
        self.assertTrue(os.path.isfile(dispatcher))
        self.assertTrue(os.access(dispatcher, os.X_OK))
        for rel in ("owf/bridge/cli.py", "owf/audit/probe.py",
                    "owf/audit/roster.py", "owf/data/task-kinds.json",
                    "plugins/owf/index.js", "skills/workforce/data/task-kinds.json"):
            self.assertTrue(os.path.isfile(os.path.join(self.root, rel)), rel)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".claude")))

    def test_the_path_entry_is_a_symlink_when_a_bin_dir_is_writable(self):
        code, out, err = self.install()
        self.assertEqual(0, code, err)
        link = os.path.join(self.home, ".local", "bin", "owf")
        self.assertTrue(os.path.islink(link))
        self.assertTrue(os.path.realpath(link).startswith(os.path.realpath(self.root)))

    def test_the_path_entry_is_a_message_when_no_bin_dir_is_writable(self):
        shutil.rmtree(os.path.join(self.home, ".local"))
        code, out, err = self.install()
        self.assertEqual(0, code, err)
        self.assertIn("put", out)
        self.assertIn("on PATH", out)

    def test_the_installed_dispatcher_verifies_from_the_install_record(self):
        code, out, err = self.install()
        self.assertEqual(0, code, err)
        code, out, err = self.verify()
        self.assertEqual(0, code, err)
        self.assertIn("install rows", out)
        self.assertNotIn("manifest rows", out)

    def test_a_missing_installed_file_is_reported(self):
        self.install()
        os.remove(os.path.join(self.root, "owf", "audit", "probe.py"))
        code, out, err = self.verify()
        self.assertEqual(1, code)
        self.assertIn("MISSING", out)
        self.assertIn("audit/probe.py", out)

    def test_the_installed_dispatcher_runs_a_command(self):
        self.install()
        code, out, err = run([sys.executable, os.path.join(self.root, "bin", "owf"),
                              "version"], env=self.env, cwd=self.tmp)
        self.assertEqual(0, code, err)
        self.assertIn("owf ", out)

    def agent(self, name):
        return os.path.join(self.root, "agents", name)

    def write_agent(self, name, text):
        if not os.path.isdir(os.path.join(self.root, "agents")):
            os.makedirs(os.path.join(self.root, "agents"))
        with open(self.agent(name), "w") as handle:
            handle.write(text)

    def read_agent(self, name):
        with open(self.agent(name)) as handle:
            return handle.read()

    def record(self):
        with open(os.path.join(self.root, "workforce", "installed.tsv")) as handle:
            return handle.read()

    def test_a_users_own_agent_of_a_shipped_name_is_kept(self):
        self.write_agent("workforce-coder.md", "mine\n")
        # Twice: the first run must not record the file, or the second would take it over.
        for _ in range(2):
            code, out, err = self.install("--quiet")
            self.assertEqual(0, code, err)
            self.assertEqual("mine\n", self.read_agent("workforce-coder.md"))
            self.assertIn("kept", out)
            self.assertIn("workforce-coder.md", out)
        self.assertNotIn("workforce-coder", self.record())
        self.assertIn("workforce-writer", self.record())
        code, out, err = self.verify()
        self.assertEqual(0, code, out + err)
        code, out, err = self.install("--dry-run")
        self.assertNotIn("would write", out)

    def test_an_agent_this_install_wrote_is_updated(self):
        self.install()
        # What an older release leaves: other bytes, and a record that says so.
        shipped = self.read_agent("workforce-coder.md")
        old = "an older release\n"
        self.write_agent("workforce-coder.md", old)
        record = self.record().replace(hashlib.sha256(shipped.encode("utf-8")).hexdigest(),
                                       hashlib.sha256(old.encode("utf-8")).hexdigest())
        with open(os.path.join(self.root, "workforce", "installed.tsv"), "w") as handle:
            handle.write(record)
        code, out, err = self.install()
        self.assertEqual(0, code, err)
        self.assertEqual(shipped, self.read_agent("workforce-coder.md"))
        self.assertNotIn("kept ", out)

    def test_a_shipped_agent_the_user_edited_is_kept(self):
        self.install()
        self.write_agent("workforce-coder.md", "my edits\n")
        code, out, err = self.install("--quiet")
        self.assertEqual(0, code, err)
        self.assertEqual("my edits\n", self.read_agent("workforce-coder.md"))
        self.assertIn("kept", out)

    def test_a_generic_agent_the_user_deleted_stays_deleted(self):
        self.install()
        os.remove(self.agent("workforce-coder.md"))
        code, out, err = self.verify()
        self.assertEqual(0, code, out + err)
        self.assertIn("LEFT OUT agents/workforce-coder.md", out)
        # Three times: the choice has to outlive the record it was first read from.
        for _ in range(3):
            code, out, err = self.install()
            self.assertEqual(0, code, err)
            self.assertIn("left out", out)
            self.assertFalse(os.path.exists(self.agent("workforce-coder.md")))
        self.assertTrue(os.path.exists(self.agent("workforce-writer.md")))
        code, out, err = self.verify()
        self.assertEqual(0, code, out + err)
        self.assertIn("LEFT OUT agents/workforce-coder.md", out)
        # Uninstalling by the record must not reach a file the user puts there later.
        for row in self.record().splitlines():
            self.assertFalse("workforce-coder" in row and "\t/" in row, row)
        self.install("--restore-agents")
        self.assertTrue(os.path.exists(self.agent("workforce-coder.md")))
        self.assertNotIn("declined", self.record())

    def test_an_agent_the_jury_needs_and_a_cleared_folder_come_back(self):
        self.install()
        os.remove(self.agent("owf-juror.md"))
        self.install()
        self.assertTrue(os.path.exists(self.agent("owf-juror.md")))
        shutil.rmtree(os.path.join(self.root, "agents"))
        self.install()
        self.assertTrue(os.path.exists(self.agent("workforce-coder.md")))

    def test_a_project_install_is_not_read_as_the_projects_employees(self):
        project = os.path.join(self.tmp, "project")
        agents = os.path.join(project, ".opencode", "agents")
        os.makedirs(agents)
        with open(os.path.join(project, "pyproject.toml"), "w") as handle:
            handle.write("[project]\nname = 'x'\n")
        with open(os.path.join(agents, "workforce-writer.md"), "w") as handle:
            handle.write("---\ndescription: mine\nmode: subagent\n---\n")
        code, out, err = run(["bash", INSTALL, "--project", "--quiet"], env=self.env,
                             cwd=project)
        self.assertEqual(0, code, err)

        def owf(*args):
            return run([sys.executable, os.path.join(ROOT, "bin", "owf")] + list(args),
                       env=self.env, cwd=project)

        code, out, err = owf("audit", "--root", project, "--execute")
        self.assertEqual(0, code, out + err)
        for command in ("org", "org --sync", "roster", "lint", "conform", "checkrun"):
            _code, out, err = owf(*(command.split() + ["--root", project]))
            for name in ("workforce-coder", "workforce-lead", "owf-juror",
                         "code-design-advisor"):
                self.assertNotIn(name, out + err, command)
        # Nor by the files the audit wrote: a shipped agent or skill is not project payload.
        workforce = os.path.join(project, ".opencode", "workforce")
        for name in ("org-chart.md", "org-config.md"):
            with open(os.path.join(workforce, name)) as handle:
                text = handle.read()
            for shipped in ("owf-juror", "workforce-coder", "text-eval/SKILL.md"):
                self.assertNotIn(shipped, text, name)
        # The one the user wrote is still theirs to chart.
        self.assertIn("workforce-writer", owf("org", "--root", project)[1])

    def claude_workforce(self):
        path = os.path.join(self.home, ".claude", "skills", "workforce")
        os.makedirs(path, exist_ok=True)
        with open(os.path.join(path, "SKILL.md"), "w") as handle:
            handle.write("---\nname: workforce\n---\n")

    def codex_workforce(self):
        path = os.path.join(self.home, ".agents", "skills", "cwf-workforce")
        os.makedirs(path, exist_ok=True)
        with open(os.path.join(path, "SKILL.md"), "w") as handle:
            handle.write("---\nname: cwf-workforce\n---\n")

    def test_the_install_warns_when_claude_workforce_is_visible(self):
        self.claude_workforce()
        code, out, err = self.install("--dry-run")
        self.assertEqual(0, code, err)
        self.assertIn("Claude's workforce is installed", out)
        self.assertIn("OPENCODE_DISABLE_CLAUDE_CODE=1", out)
        self.assertIn("F2", out)

    def test_the_install_warns_differently_when_discovery_is_off(self):
        self.claude_workforce()
        self.env["OPENCODE_DISABLE_CLAUDE_CODE"] = "1"
        code, out, err = self.install("--dry-run")
        self.assertEqual(0, code, err)
        self.assertIn("told not to read .claude skills", out)
        self.assertIn("owf bridge", out)

    def test_the_service_env_counts_as_discovery_off(self):
        self.claude_workforce()
        os.makedirs(self.root, exist_ok=True)
        with open(os.path.join(self.root, "service.json"), "w") as handle:
            handle.write('{"env": {"OPENCODE_DISABLE_CLAUDE_CODE": "1"}}\n')
        code, out, err = self.install("--dry-run")
        self.assertEqual(0, code, err)
        self.assertIn("told not to read .claude skills", out)

    def test_the_prompt_only_service_key_does_not_count_as_discovery_off(self):
        self.claude_workforce()
        os.makedirs(self.root, exist_ok=True)
        with open(os.path.join(self.root, "service.json"), "w") as handle:
            handle.write('{"env": {"OPENCODE_DISABLE_CLAUDE_CODE_PROMPT": "1"}}\n')
        code, out, err = self.install("--dry-run")
        self.assertEqual(0, code, err)
        self.assertIn("will read it", out)
        self.assertNotIn("told not to read", out)

    def test_the_install_warns_about_the_codex_tree(self):
        self.codex_workforce()
        code, out, err = self.install("--dry-run")
        self.assertEqual(0, code, err)
        self.assertIn("codex-workforce is installed", out)
        self.assertIn("no setting to exclude", out)

    # The halt (user direction, 2026-12-12). The warning above told the user; this refuses.
    def test_a_claude_workforce_halts_the_install_before_the_first_write(self):
        self.claude_workforce()
        code, out, err = self.install()
        self.assertEqual(3, code, out)
        self.assertIn("REFUSED", err)
        self.assertIn("opencode service set env OPENCODE_DISABLE_CLAUDE_CODE 1", err)
        self.assertFalse(os.path.exists(self.root), "the halt wrote the config root")

    def test_the_environment_exclusion_lets_the_install_run(self):
        self.claude_workforce()
        self.env["OPENCODE_DISABLE_CLAUDE_CODE"] = "1"
        code, out, err = self.install()
        self.assertEqual(0, code, err)
        self.assertTrue(os.path.isfile(os.path.join(self.root, "bin", "owf")))

    def test_the_persisted_exclusion_lets_the_install_run(self):
        self.claude_workforce()
        os.makedirs(self.root, exist_ok=True)
        with open(os.path.join(self.root, "service.json"), "w") as handle:
            handle.write('{"env": {"OPENCODE_DISABLE_CLAUDE_CODE": "1"}}\n')
        code, out, err = self.install()
        self.assertEqual(0, code, err)
        self.assertTrue(os.path.isfile(os.path.join(self.root, "bin", "owf")))

    def test_a_dry_run_reports_the_halt_and_writes_nothing(self):
        self.claude_workforce()
        code, out, err = self.install("--dry-run")
        self.assertEqual(0, code, err)
        self.assertIn("a real run would stop here", out)
        self.assertIn("opencode service set env", err)
        self.assertFalse(os.path.exists(self.root))


if __name__ == "__main__":
    unittest.main(verbosity=2)
