import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from update_readme import update, atomic_write
from validate_readme import START, END

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/update_readme.py"


class UpdateTests(unittest.TestCase):
    def test_preserves_manual_bytes_and_crlf(self):
        before = f"# 手写  \r\n\r\n{START}\r\nold\r\n{END}\r\nfooter \r\n\r\n"
        after = update(before, "new\ntext")
        self.assertEqual(after, f"# 手写  \r\n\r\n{START}\r\nnew\r\ntext\r\n{END}\r\nfooter \r\n\r\n")

    def test_absent_requires_authorization(self):
        with self.assertRaises(ValueError):
            update("manual", "new")
        self.assertTrue(update("manual  \n", "new", True).startswith("manual  \n"))

    def test_anomalous_markers(self):
        documents = [START, END, END + START, START + END + START + END,
                     "<!-- README-AUTO-UPDATE:START:x -->",
                     "<!-- README-AUTO-UPDATE:START", START + START + END]
        for document in documents:
            with self.subTest(document=document), self.assertRaises(ValueError):
                update(document, "new", True)

    def test_generated_marker_rejected(self):
        with self.assertRaises(ValueError):
            update("", START, True)

    def test_idempotent(self):
        first = update("# Manual\n", "content", True)
        self.assertEqual(update(first, "content"), first)

    def test_backup_and_stale_guard(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "README.md"
            path.write_bytes(b"original")
            backup = atomic_write(path, b"new", b"original")
            self.assertEqual(backup.read_bytes(), b"original")
            self.assertEqual(path.read_bytes(), b"new")
            with self.assertRaises(ValueError):
                atomic_write(path, b"other", b"original")
            self.assertEqual(path.read_bytes(), b"new")

    def test_failed_replace_preserves_original(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "README.md"
            path.write_bytes(b"original")
            with patch("update_readme.os.replace", side_effect=OSError("failure")), self.assertRaises(OSError):
                atomic_write(path, b"new", b"original")
            self.assertEqual(path.read_bytes(), b"original")
            self.assertEqual(len(list(Path(directory).glob("*.bak"))), 1)

    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.write_bytes(b"old")
            link = Path(directory) / "README.md"
            link.symlink_to(target)
            with self.assertRaises(ValueError):
                atomic_write(link, b"new", b"old")

    def test_cli_preview_and_write_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "README.md"
            content = Path(directory) / "generated.md"
            path.write_text("# Manual\n", encoding="utf-8")
            before = path.read_bytes()
            content.write_text("## Updated\n\nUseful content.\n", encoding="utf-8")
            base = [sys.executable, str(SCRIPT), "--file", str(path), "--content-file", str(content), "--allow-create"]
            preview = subprocess.run(base, capture_output=True)
            self.assertEqual(preview.returncode, 0, preview.stderr)
            self.assertEqual(path.read_bytes(), before)
            rejected = subprocess.run(base + ["--mode", "update"], capture_output=True)
            self.assertNotEqual(rejected.returncode, 0)
            accepted = subprocess.run(base + ["--mode", "update", "--confirm-write", "--expected-sha256", hashlib.sha256(before).hexdigest()], capture_output=True)
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            self.assertIn(START, path.read_text())

    def test_rewrite_requires_separate_consent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "README.md"
            content = Path(directory) / "generated.md"
            path.write_text("# Manual")
            content.write_text("# Rewritten")
            result = subprocess.run([sys.executable, str(SCRIPT), "--file", str(path), "--content-file", str(content), "--mode", "rewrite"], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(path.read_text(), "# Manual")

    def test_full_rewrite_dry_run_does_not_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "README.md"
            content = Path(directory) / "generated.md"
            path.write_text("# Manual")
            content.write_text("# Rewritten")
            result = subprocess.run([sys.executable, str(SCRIPT), "--file", str(path), "--content-file", str(content), "--mode", "rewrite", "--confirm-rewrite", "--dry-run"], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(path.read_text(), "# Manual")

    def test_removed_secret_never_enters_diff(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "README.md"
            content = Path(directory) / "generated.md"
            token = "ghp_" + "X" * 30
            path.write_text("# Old\n" + token)
            content.write_text("# Clean")
            result = subprocess.run([sys.executable, str(SCRIPT), "--file", str(path), "--content-file", str(content), "--mode", "rewrite", "--confirm-rewrite"], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn(token, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
