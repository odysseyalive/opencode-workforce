#!/usr/bin/env python3
"""The shell lines of the handoff and working-files skills, run as written.

The defect, tried on 0.8.0: the line that makes the jobs folder wrote `*` through a link a clone had
planted, into a file outside the project. The lines live in prose, so nothing ran them.
Python 3.6 floor: no f-strings, no capture_output=, no text=.
"""

import os
import re
import shutil
import subprocess
import tempfile
import unittest

SKILLS = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "owf", "skills")


def block(skill, needs):
    """The one shell block of the skill that holds `needs`, without its indentation."""
    with open(os.path.join(SKILLS, skill, "SKILL.md"), encoding="utf-8") as handle:
        blocks = re.findall(r"(?ms)^( *)```bash\n(.*?)^\1```", handle.read())
    found = [re.sub("(?m)^" + pad, "", text) for pad, text in blocks if needs in text]
    assert len(found) == 1, (skill, needs, len(found))
    return re.sub("<(?:job-id|folder)>", "job-1", found[0])


FOLDER = [("handoff", "mkdir -p \"$H\"; [ -e"), ("working-files", "mkdir -p \"$J/<job-id>\"")]
OUTCOME = ("working-files", "outcomes.md\"")
FOLDERS = ("..", ".", "jobs", "jobs/job-1")
SHELLS = [name for name in ("bash", "zsh") if shutil.which(name)]


class SkillLines(unittest.TestCase):
    def setUp(self):
        self.top = tempfile.mkdtemp(prefix="owf-lines-")
        self.addCleanup(shutil.rmtree, self.top)

    def project(self, link):
        """A project with a link out of it at `link`, and the folder the link leads to."""
        at = tempfile.mkdtemp(dir=self.top)
        out = tempfile.mkdtemp(dir=self.top)
        if link:
            place = os.path.normpath(os.path.join(at, ".opencode", "workforce", link))
            if not os.path.isdir(os.path.dirname(place)):
                os.makedirs(os.path.dirname(place))
            os.symlink(out if link in FOLDERS else os.path.join(out, "f"), place)
        return at, out

    def run_line(self, shell, text, project):
        env = dict(os.environ, OWF_PROJECT_DIR=project)
        proc = subprocess.Popen([shell, "-c", text], cwd=project, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return proc.communicate()[0].decode("utf-8", "replace")

    def test_the_folder_lines(self):
        for shell in SHELLS:
            for which in FOLDER:
                text = block(*which)
                links = ["..", ".", "jobs", "jobs/.gitignore"]
                for link in links + (["jobs/job-1"] if which[0] == "working-files" else []):
                    project, out = self.project(link)
                    said = self.run_line(shell, text, project)
                    self.assertEqual([], os.listdir(out), (shell, which[0], link, said))
                    self.assertEqual(link != "jobs/.gitignore", "STOP" in said, (which[0], link, said))
                project, _ = self.project(None)
                self.run_line(shell, text, project)
                jobs = os.path.join(project, ".opencode", "workforce", "jobs")
                self.assertEqual(2, len(os.listdir(jobs)), which[0])
                with open(os.path.join(jobs, ".gitignore")) as handle:
                    self.assertEqual("*\n", handle.read())

    def test_the_lines_that_list_move_and_delete(self):
        """The defect, tried on 0.8.1: `rm -rf` through a linked `jobs` deleted a folder of the user's."""
        fold = block("handoff", "not a folder to fold")
        self.assertEqual(1, fold.count("n=<a name the listing printed after ==>"))
        fold = fold.replace("n=<a name the listing printed after ==>", "n=job-1")
        fold = re.sub("(?m)^set -- <.*>$", "set -- .", fold)
        texts = [block("handoff", "rm -rf"), block("working-files", "rm -rf"), fold,
                 block("handoff", "owf handoff origin \"$J/$n\"")]
        texts = [t.replace("<the folder from step 2>", '"$J/new"') for t in texts]
        for shell in SHELLS:
            for number, text in enumerate(texts):
                self.assertNotIn("=<", text)
                for link in FOLDERS[:3]:
                    project, out = self.project(link)
                    deep = {"..": "workforce/jobs", ".": "jobs", "jobs": ""}[link]
                    for name in ("job-1", "new"):
                        os.makedirs(os.path.join(out, deep, name))
                    kept = os.path.join(out, deep, "job-1", "mine")
                    with open(kept, "w") as handle:
                        handle.write("mine")
                    said = self.run_line(shell, text, project)
                    self.assertTrue(said.startswith("STOP, a link: "), (shell, number, link, said))
                    self.assertEqual(1, said.count("\n"), said)
                    self.assertTrue(os.path.exists(kept), (shell, number, link))
                project, _ = self.project(None)
                jobs = os.path.join(project, ".opencode", "workforce", "jobs")
                for name in ("job-1", "new"):
                    os.makedirs(os.path.join(jobs, name))
                with open(os.path.join(jobs, "job-1", "f"), "w") as handle:
                    handle.write("f")
                said = self.run_line(shell, text, project)
                self.assertNotIn("STOP", said)
                if number < 2:
                    self.assertEqual(["new"], os.listdir(jobs), said)
                if number == 2:
                    self.assertTrue(os.path.exists(os.path.join(jobs, "new", "from-job-1", "f")), said)

    def test_the_outcome_line(self):
        text = block(*OUTCOME)
        for shell in SHELLS:
            for link in ("..", ".", "outcomes.md"):
                project, out = self.project(link)
                said = self.run_line(shell, text, project)
                self.assertEqual([], os.listdir(out), (shell, link, said))
                self.assertIn("STOP", said)
            project, _ = self.project(None)
            os.makedirs(os.path.join(project, ".opencode", "workforce"))
            for _again in range(2):
                self.run_line(shell, text, project)
            with open(os.path.join(project, ".opencode", "workforce", "outcomes.md")) as handle:
                self.assertEqual(3, len(handle.read().splitlines()))


if __name__ == "__main__":
    unittest.main()
