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
    return found[0].replace("<job-id>", "job-1")


FOLDER = [("handoff", "mkdir -p \"$H\"; [ -e"), ("working-files", "mkdir -p \"$J/<job-id>\"")]
OUTCOME = ("working-files", "outcomes.md\"")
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
            place = os.path.join(at, ".opencode", "workforce", link) if link != "." else \
                os.path.join(at, ".opencode", "workforce")
            os.makedirs(os.path.dirname(place))
            os.symlink(out if link in (".", "jobs", "jobs/job-1") else os.path.join(out, "f"), place)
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
                links = [".", "jobs", "jobs/.gitignore"]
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

    def test_the_outcome_line(self):
        text = block(*OUTCOME)
        for shell in SHELLS:
            for link in (".", "outcomes.md"):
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
