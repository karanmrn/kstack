import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/delivery-verification/SKILL.md"


class EvidenceCapture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        (self.root / "CATALOG.md").write_text("original\n")
        self.git("add", "CATALOG.md")
        self.initial_commit = self.commit("initial")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True,
                              text=True, capture_output=True).stdout.strip()

    def capture(self):
        text = SKILL.read_text()
        command = text.split("```sh\n", 1)[1].split("```", 1)[0]
        return subprocess.run(["sh", "-c", command], cwd=self.root, check=True,
                              text=True, capture_output=True).stdout

    def commit(self, message, parent=None):
        tree = self.git("write-tree")
        args = ["commit-tree", tree, "-m", message]
        if parent:
            args.extend(["-p", parent])
        commit = self.git(*args)
        self.git("update-ref", "HEAD", commit)
        return commit

    def test_clean_capture_identifies_exact_commit(self):
        self.assertEqual(self.initial_commit, self.capture().splitlines()[0])
        self.assertNotIn("CATALOG.md", self.capture())

    def test_generated_change_and_untracked_file_are_visible(self):
        (self.root / "CATALOG.md").write_text("changed\n")
        (self.root / "proof.txt").write_text("untracked\n")
        result = self.capture()
        self.assertIn("CATALOG.md", result)
        self.assertIn("proof.txt", result)

    def test_new_commit_changes_the_recorded_revision(self):
        before = self.capture()
        (self.root / "CATALOG.md").write_text("changed\n")
        self.git("add", "CATALOG.md")
        updated_commit = self.commit("update", self.initial_commit)
        after = self.capture()
        self.assertNotEqual(before, after)
        self.assertEqual(updated_commit, after.splitlines()[0])

    def test_capture_reports_submodule_changes_despite_ignore_config(self):
        sub = self.root / "module"
        sub.mkdir()
        subprocess.run(["git", "init", "-q", str(sub)], check=True)
        subprocess.run(["git", "-C", str(sub), "config", "user.email", "test@example.invalid"], check=True)
        subprocess.run(["git", "-C", str(sub), "config", "user.name", "Test"], check=True)
        (sub / "input.txt").write_text("original\n")
        subprocess.run(["git", "-C", str(sub), "add", "input.txt"], check=True)
        subprocess.run(["git", "-C", str(sub), "commit", "-qm", "initial"], check=True)
        self.git("submodule", "add", "-q", "./module", "module")
        self.git("config", "submodule.module.ignore", "all")
        (sub / "input.txt").write_text("changed\n")
        (sub / "new.txt").write_text("new\n")
        result = self.capture()
        self.assertIn("module", result)
        self.assertIn("input.txt", result)
        self.assertIn("new.txt", result)

    def test_capture_marks_uninitialised_submodule_as_missing(self):
        sub = self.root / 'module'
        sub.mkdir()
        subprocess.run(['git', 'init', '-q', str(sub)], check=True)
        subprocess.run(['git', '-C', str(sub), 'config', 'user.email', 'test@example.invalid'], check=True)
        subprocess.run(['git', '-C', str(sub), 'config', 'user.name', 'Test'], check=True)
        (sub / 'input.txt').write_text('original\n')
        subprocess.run(['git', '-C', str(sub), 'add', 'input.txt'], check=True)
        subprocess.run(['git', '-C', str(sub), 'commit', '-qm', 'initial'], check=True)
        self.git('submodule', 'add', '-q', './module', 'module')
        self.git('add', '.gitmodules', 'module')
        self.commit('add submodule', self.initial_commit)
        self.assertTrue(any(line.startswith(' ') and ' module' in line
                            for line in self.capture().splitlines()))
        self.git('submodule', 'deinit', '-f', '--', 'module')
        self.assertTrue(any(line.startswith('-') and ' module' in line
                            for line in self.capture().splitlines()))
