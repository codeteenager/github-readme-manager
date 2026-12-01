from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import preview_github as preview


class PreviewTests(unittest.TestCase):
    def test_api_request_is_render_only_and_uses_stdin(self):
        with patch.object(preview.subprocess, "run", return_value=
                          subprocess.CompletedProcess([], 0, "<h1>Hi</h1>", "")) as run:
            self.assertEqual(preview.render_markdown("# Hi", "owner/repo", "/bin/gh"),
                             "<h1>Hi</h1>")
        args, kwargs = run.call_args
        self.assertEqual(args[0], [
            "/bin/gh", "api", "--hostname", "github.com", "--method",
            "POST", "markdown", "--input", "-",
        ])
        self.assertEqual(json.loads(kwargs["input"]),
                         {"text": "# Hi", "mode": "gfm", "context": "owner/repo"})

    def test_api_errors_are_redacted(self):
        with patch.object(preview.subprocess, "run", return_value=
                          subprocess.CompletedProcess([], 1, "", "PRIVATE DETAILS")):
            with self.assertRaises(ValueError) as error:
                preview.render_markdown("# Hi", "owner/repo", "gh")
        self.assertNotIn("PRIVATE", str(error.exception))

    def test_new_preview_preserves_source_and_records_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "README.md"
            source.write_bytes(b"# Hello\r\n")
            output = Path(temp) / "preview"
            styles = [{"url": "https://github.githubassets.com/assets/light-abcd.css",
                       "content": b".markdown-body{}"}]
            with patch.object(preview, "render_markdown", return_value="<h1>Hello</h1>"), \
                 patch.object(preview, "official_styles", return_value=(styles, [])):
                result = preview.generate(source, output, "owner/repo", "dark", "gh")
            self.assertEqual(source.read_bytes(), b"# Hello\r\n")
            self.assertFalse(result["published"])
            page = (output / "index.html").read_text()
            self.assertIn("<h1>Hello</h1>", page)
            self.assertIn('data-color-mode="dark"', page)
            self.assertIn("script-src &#x27;none&#x27;", page)
            self.assertIn("并非 GitHub 在线页面", page)
            self.assertTrue((output / "preview.json").is_file())
            self.assertTrue((output / "github-style-0.css").is_file())
            self.assertFalse((output / "render-request.json").exists())

    def test_existing_output_secrets_and_invalid_repo_stop_before_network(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "README.md"
            source.write_text("# Hi\n")
            with patch.object(preview, "render_markdown") as render:
                with self.assertRaises(ValueError):
                    preview.generate(source, Path(temp), "owner/repo", "light", "gh")
                with self.assertRaises(ValueError):
                    preview.generate(source, Path(temp) / "new", "../bad", "light", "gh")
                source.write_text("ghp_" + "a" * 30)
                with self.assertRaises(ValueError):
                    preview.generate(source, Path(temp) / "new", "owner/repo", "light", "gh")
                render.assert_not_called()

    def test_symlink_input_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "README.md"
            source.write_text("# Hi\n")
            link = Path(temp) / "link.md"
            link.symlink_to(source)
            with patch.object(preview, "render_markdown") as render:
                with self.assertRaises(ValueError):
                    preview.generate(link, Path(temp) / "new", "owner/repo", "light", "gh")
                render.assert_not_called()

    def test_only_official_core_stylesheets_selected(self):
        parser = preview.Stylesheets()
        parser.feed("""
            <link rel="stylesheet" href="https://github.githubassets.com/assets/light-abcd.css">
            <link rel="stylesheet" href="https://github.githubassets.com/assets/dark-abcd.css">
            <link rel="stylesheet" href="https://github.githubassets.com/assets/foo.module.css">
            <link rel="stylesheet" href="https://evil.example/assets/light-abcd.css">
            <link rel="stylesheet" href="http://github.githubassets.com/assets/light-abcd.css">
            <script src="https://github.githubassets.com/assets/runtime.js"></script>
        """)
        self.assertEqual(len(parser.urls), 2)

    def test_discovery_failure_is_explicit(self):
        with patch.object(preview, "fetch", side_effect=OSError("private details")):
            styles, warnings = preview.official_styles()
        self.assertEqual(styles, [])
        self.assertIn("unstyled", warnings[0])
        page = preview.build_page("<p>Hi</p>", "owner/repo", "light", styles, warnings)
        self.assertIn('role="alert"', page)
        self.assertNotIn("private details", page)

    def test_untrusted_fetch_rejected_before_network(self):
        with patch.object(preview, "build_opener") as opener:
            for url in ["http://github.com", "https://127.0.0.1/",
                        "https://github.com.evil.example/", "https://user@github.com/"]:
                with self.assertRaises(ValueError):
                    preview.fetch(url)
            opener.assert_not_called()

    def test_redirect_to_untrusted_host_rejected(self):
        with self.assertRaises(ValueError):
            preview.OfficialRedirects().redirect_request(
                None, None, 302, "", {}, "https://127.0.0.1/secret")


if __name__ == "__main__":
    unittest.main()
