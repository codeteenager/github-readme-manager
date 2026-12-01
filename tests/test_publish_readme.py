import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from publish_readme import inspect

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/publish_readme.py"


def run(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


class PublishTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.remote = base / "remote.git"
        self.root = base / "work"
        subprocess.run(["git", "init", "--bare", str(self.remote)], check=True, capture_output=True)
        subprocess.run(["git", "init", "-b", "main", str(self.root)], check=True, capture_output=True)
        run(self.root, "config", "user.name", "Test")
        run(self.root, "config", "user.email", "test@example.com")
        (self.root / "README.md").write_text("# Test\n")
        (self.root / "code.txt").write_text("code")
        run(self.root, "add", ".")
        run(self.root, "commit", "-m", "initial")
        run(self.root, "remote", "add", "origin", str(self.remote))
        run(self.root, "push", "-u", "origin", "main")
        (self.root / "README.md").write_text("# Test\n\nNew docs.\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_preview_is_non_mutating(self):
        head = run(self.root, "rev-parse", "HEAD").stdout
        result = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(self.root)], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(run(self.root, "rev-parse", "HEAD").stdout, head)
        self.assertFalse(run(self.root, "diff", "--cached").stdout)

    def test_existing_staged_content_refused(self):
        (self.root / "code.txt").write_text("changed")
        run(self.root, "add", "code.txt")
        with self.assertRaises(ValueError):
            inspect(self.root, "README.md")

    def test_existing_unpushed_commit_refused(self):
        (self.root / "code.txt").write_text("changed")
        run(self.root, "add", "code.txt")
        run(self.root, "commit", "-m", "unrelated")
        with self.assertRaises(ValueError):
            inspect(self.root, "README.md")

    def test_commit_push_only_readme(self):
        (self.root / "code.txt").write_text("keep dirty")
        state = inspect(self.root, "README.md")
        args = [sys.executable, str(SCRIPT), "--repo", str(self.root), "--confirm-commit", "--confirm-push", "--expected-sha256", state["sha256"], "--expected-diff-sha256", state["diff_sha256"]]
        result = subprocess.run(args, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(run(self.root, "show", "--format=", "--name-only", "HEAD").stdout.strip(), b"README.md")
        self.assertIn(b"code.txt", run(self.root, "status", "--porcelain").stdout)
        self.assertEqual(run(self.root, "rev-parse", "HEAD").stdout.strip(), run(self.remote, "rev-parse", "main").stdout.strip())

    def test_stale_hash_refused(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(self.root), "--confirm-commit", "--expected-sha256", "wrong"], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(run(self.root, "log", "-1", "--format=%s").stdout.strip(), b"initial")

    def test_remote_change_refused_without_local_commit(self):
        state = inspect(self.root, "README.md")
        other = Path(self.tmp.name) / "other"
        subprocess.run(["git", "clone", "-b", "main", str(self.remote), str(other)], check=True, capture_output=True)
        run(other, "config", "user.name", "Other")
        run(other, "config", "user.email", "other@example.com")
        (other / "code.txt").write_text("remote change")
        run(other, "add", "code.txt")
        run(other, "commit", "-m", "remote")
        run(other, "push", "origin", "main")
        result = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(self.root), "--confirm-commit", "--confirm-push", "--expected-sha256", state["sha256"], "--expected-diff-sha256", state["diff_sha256"]], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(run(self.root, "log", "-1", "--format=%s").stdout.strip(), b"initial")


if __name__ == "__main__":
    unittest.main()
