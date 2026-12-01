import argparse
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from analyze_project import analyze
import account_evidence as account
from github_snapshot import repository_snapshot


def repository(name, private=False, fork=False):
    return {"id": name, "nameWithOwner": name, "owner": {"login": name.split("/")[0]}, "isPrivate": private, "isFork": fork, "description": "secret description" if private else "public", "url": "https://github.com/" + name}


class EvidenceTests(unittest.TestCase):
    def test_stack_manifest_and_secret_skip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package.json").write_text(json.dumps({"name": "web", "dependencies": {"react": "1"}}))
            (root / ".env").write_text("TOKEN=must_not_read")
            (root / "node_modules").mkdir()
            (root / "node_modules/private.txt").write_text("SENSITIVE_FIXTURE_CONTENT")
            (root / "credentials.json").write_text("SENSITIVE_FIXTURE_CONTENT")
            result = analyze(root)
            self.assertIn("React", result["technology_evidence"])
            self.assertNotIn(".env", result["files"])
            self.assertNotIn("credentials.json", result["files"])
            self.assertEqual(result["test_status"], "not run")
            self.assertNotIn("SENSITIVE_FIXTURE_CONTENT", json.dumps(result))

    def test_multilanguage_evidence(self):
        names = {"pyproject.toml": "Python", "go.mod": "Go", "Cargo.toml": "Rust", "pom.xml": "Java", "Package.swift": "Swift/iOS", "Dockerfile": "Docker", "SKILL.md": "Agent Skill"}
        with tempfile.TemporaryDirectory() as directory:
            for name in names:
                Path(directory, name).write_text("example")
            result = analyze(directory)
            self.assertTrue(set(names.values()).issubset(result["technology_evidence"]))

    def test_manifest_secret_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "package.json").write_text('{"token": "' + "ghp_" + "X" * 30 + '"}')
            result = analyze(directory)
            self.assertNotIn("ghp_", json.dumps(result))
            self.assertIn("skipped", result["manifests"][0]["status"])

    def test_inventory_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            for index in range(3010):
                Path(directory, f"f{index}.txt").touch()
            result = analyze(directory)
            self.assertEqual(len(result["files"]), 3000)
            self.assertTrue(result["inventory_truncated"])

    def test_private_redaction_and_inert_fork_drop(self):
        private = repository("person/confidential", True)
        inert = repository("person/fork", fork=True)
        options = argparse.Namespace(include_owned=True, include_organizations=True, include_open_source=True, include_private=True, show_private_names=False, include_archived=False, max_repositories=30)
        data = {"viewer": {"login": "person", "organizations": {"nodes": []}, "repositories": {"nodes": [private, inert]}, "contributionsCollection": {"commitContributionsByRepository": [{"repository": private, "contributions": {"totalCount": 4}}]}}}
        result = account.parse_account(data, options)
        serialized = json.dumps(result)
        self.assertNotIn("confidential", serialized)
        self.assertNotIn("secret description", serialized)
        self.assertNotIn("person/fork", serialized)
        self.assertEqual(result["repository_evidence"][0]["commits"], 4)

    def test_pagination_repeated_cursor_rejected(self):
        seen = set()
        page = {"pageInfo": {"hasNextPage": True, "endCursor": "again"}}
        account.next_page(page, "repos", seen)
        with self.assertRaises(account.PaginationError):
            account.next_page(page, "repos", seen)

    def test_pagination_missing_cursor_rejected(self):
        with self.assertRaises(account.PaginationError):
            account.next_page({"pageInfo": {"hasNextPage": True, "endCursor": None}}, "repos", set(), required=True)

    def test_repository_pages_are_combined(self):
        container = {"repositories": {"nodes": [{"id": "first"}], "pageInfo": {"hasNextPage": True, "endCursor": "next"}}}
        page = {"viewer": {"repositories": {"nodes": [{"id": "second"}], "pageInfo": {"hasNextPage": False, "endCursor": None}}}}
        with patch("account_evidence.graphql", return_value=page):
            account.paginate("dummy", container, "repositories", "query", lambda cursor: {"cursor": cursor})
        self.assertEqual([x["id"] for x in container["repositories"]["nodes"]], ["first", "second"])

    def test_private_repository_requires_consent(self):
        with patch("github_snapshot.rest", return_value={"private": True}):
            with self.assertRaises(ValueError):
                repository_snapshot("person/private")

    def test_private_repository_no_identity_or_readme(self):
        responses = [{"private": True}, {"Python": 1}, {"encoding": "base64", "content": "c2VjcmV0", "path": "README.md", "sha": "x"}]
        with patch("github_snapshot.rest", side_effect=responses):
            result = repository_snapshot("person/private", True)
        self.assertNotIn("person/private", json.dumps(result))
        self.assertNotIn("secret", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
