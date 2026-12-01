from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_readme import validate


class ValidateTests(unittest.TestCase):
    def test_valid_markdown(self):
        self.assertTrue(validate("# 项目\n\n## Usage\n\n[Usage](#usage)\n\n```sh\nhello\n```\n")["valid"])

    def test_unclosed_fence(self):
        self.assertFalse(validate("# A\n~~~python\nprint(1)")["valid"])

    def test_secret_redacted(self):
        secret = "github_pat_" + "x" * 30
        result = validate(secret)
        self.assertFalse(result["valid"])
        self.assertNotIn(secret, str(result))

    def test_private_key(self):
        self.assertFalse(validate("-----BEGIN OPENSSH PRIVATE KEY-----")["valid"])

    def test_internal_url(self):
        for url in ["http://localhost/a", "http://127.0.0.1/a", "https://10.1.1.1/a", "https://service.internal/a", "https://user:pass@example.com/a"]:
            self.assertFalse(validate(f"[link]({url})")["valid"])

    def test_unsafe_html_and_unclosed_tags(self):
        for document in ["<script>alert(1)</script>", "<details><summary>Hi</summary>", '<img src=\"https://example.com/a.png\" onerror=\"alert(1)\">']:
            self.assertFalse(validate(document)["valid"])

    def test_normal_html(self):
        self.assertTrue(validate("<details><summary>More</summary><p>Text</p></details>")["valid"])

    def test_local_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "image.png").write_bytes(b"png")
            self.assertTrue(validate("![image](image.png)", root)["valid"])
            self.assertFalse(validate("![image](missing.png)", root)["valid"])
            self.assertFalse(validate("[outside](../README.md)", root)["valid"])

    def test_heading_anchor_and_table(self):
        for text in ["# Hi\n### Jump", "[wrong](#no-heading)", "| A | B |\n| --- | --- |\n| a | b | c |"]:
            self.assertFalse(validate(text)["valid"])

    def test_fenced_html_is_not_parsed(self):
        self.assertTrue(validate("```html\n<div>\n```")["valid"])

    def test_undefined_reference(self):
        self.assertFalse(validate("[A][missing]")["valid"])

    def test_remote_checks_are_offline(self):
        result = validate("[A](https://example.com)", check_links=True)
        self.assertTrue(result["valid"])
        self.assertIn("Remote link requires browser verification", result["warnings"])

    def test_inline_code_not_html(self):
        self.assertTrue(validate("Pass `<path>` as the argument.")["valid"])

    def test_inline_sensitive_assignment_redacted(self):
        result = validate("Use password=FAKE_PASSWORD_VALUE for this test.")
        self.assertFalse(result["valid"])
        self.assertNotIn("FAKE_PASSWORD_VALUE", str(result))

    def test_malformed_url_structured_failure(self):
        result = validate("[bad](https://[broken/)")
        self.assertFalse(result["valid"])


if __name__ == "__main__":
    unittest.main()
