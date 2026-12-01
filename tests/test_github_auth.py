from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import github_auth


class AuthTests(unittest.TestCase):
    def test_missing_cli_returns_actionable_state(self):
        output = io.StringIO()
        with patch.object(sys, "argv", ["github_auth"]), patch("github_auth.shutil.which", return_value=None), redirect_stdout(output):
            self.assertEqual(github_auth.main(), 1)
        self.assertFalse(json.loads(output.getvalue())["authorized"])

    def test_no_login_side_effect_in_check_mode(self):
        output = io.StringIO()
        responses = [subprocess.CompletedProcess([], 0, b"token-sensitive-output", b""), subprocess.CompletedProcess([], 0, "person\n", "")]
        with patch.object(sys, "argv", ["github_auth"]), patch("github_auth.shutil.which", return_value="/bin/gh"), patch("github_auth.subprocess.run", side_effect=responses), patch("github_auth.subprocess.call") as login, redirect_stdout(output):
            self.assertEqual(github_auth.main(), 0)
            login.assert_not_called()
        self.assertNotIn("token-sensitive-output", output.getvalue())
        self.assertEqual(json.loads(output.getvalue())["login"], "person")

    def test_failed_auth_not_presented_as_success(self):
        output = io.StringIO()
        with patch.object(sys, "argv", ["github_auth"]), patch("github_auth.shutil.which", return_value="/bin/gh"), patch("github_auth.subprocess.run", return_value=subprocess.CompletedProcess([], 1, b"", b"upstream private error")), redirect_stdout(output):
            self.assertEqual(github_auth.main(), 1)
        self.assertNotIn("private error", output.getvalue())
        self.assertFalse(json.loads(output.getvalue())["authorized"])


if __name__ == "__main__":
    unittest.main()
