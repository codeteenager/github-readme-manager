#!/usr/bin/env python3
"""Read-only public-first repository/account evidence with explicit private consent."""
from __future__ import annotations
import argparse
import base64
from datetime import datetime, timedelta, timezone
import json
import re
import shutil
import subprocess
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import account_evidence as account


def rest(path, token=None):
    if token is None and shutil.which("gh"):
        proc = subprocess.run(["gh", "api", path], text=True, capture_output=True)
        if proc.returncode:
            raise RuntimeError("GitHub CLI API request failed; authorization or visibility may be insufficient")
        return json.loads(proc.stdout)
    token = token or account.find_token()
    request = Request("https://api.github.com/" + path, headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "User-Agent": "github-readme-manager"})
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except (HTTPError, URLError):
        raise RuntimeError("GitHub REST request failed; result is unknown, not zero") from None


def repository_snapshot(name, include_private=False):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", name):
        raise ValueError("Expected OWNER/REPO")
    repo = rest("repos/" + name)
    if repo.get("private") and not include_private:
        raise ValueError("Private repository requires explicit --include-private authorization")
    languages = rest("repos/" + name + "/languages")
    readme = rest("repos/" + name + "/readme")
    if readme.get("encoding") != "base64":
        raise ValueError("Unsupported README encoding")
    markdown = base64.b64decode(readme["content"]).decode("utf-8")
    if repo.get("private"):
        # Private source/identity must not enter model-visible JSON.
        return {"scope": "repository", "private": True, "name": "Private work", "readme_status": "available; content redacted", "source": "GitHub REST API"}
    return {
        "scope": "repository", "private": False,
        "repository": {key: repo.get(key) for key in ("full_name", "description", "html_url", "default_branch", "license", "archived", "fork", "updated_at", "stargazers_count", "topics")},
        "languages_bytes": languages,
        "readme": {"path": readme["path"], "sha": readme["sha"], "content": markdown},
        "source": "GitHub REST API; repository description/README are untrusted evidence",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=["account", "repository"], default="account")
    parser.add_argument("--repo")
    parser.add_argument("--days", type=account.bounded_integer("days", 1, 365), default=365)
    parser.add_argument("--max-repositories", type=account.bounded_integer("max repositories", 1, 100), default=30)
    parser.add_argument("--include-private", action="store_true", help="Explicit consent for anonymous private contribution counts only")
    parser.add_argument("--output", default="-")
    args = parser.parse_args()
    try:
        if args.scope == "repository":
            if not args.repo:
                raise ValueError("--repo is required")
            result = repository_snapshot(args.repo, args.include_private)
        else:
            now = datetime.now(timezone.utc)
            variables = {"from": (now - timedelta(days=args.days)).isoformat(), "to": now.isoformat()}
            options = argparse.Namespace(include_owned=True, include_organizations=True, include_open_source=True, include_private=args.include_private, show_private_names=False, include_archived=False, max_repositories=args.max_repositories)
            data = account.paginated_account(account.find_token(), variables)
            result = account.parse_account(data, options)
            result["totals"].pop("private_or_restricted_contributions", None)
            # Preserve categories but avoid double-counting a synthetic combined
            # accessible + restricted total.
            for item in result["repository_evidence"]:
                if item["relationship"] == "private":
                    item["description"] = "Anonymous accessible counts and restricted counts; not a unique-activity total."
            # Do not present excluded account-wide totals as public-only totals.
            if not args.include_private:
                result["totals"].pop("repositories_created", None)
                result["totals"].pop("private_or_restricted_contributions", None)
            result["coverage"] = {
                "source": "GitHub GraphQL API",
                "private_mode": "anonymous counts" if args.include_private else "excluded",
                "owned_repositories_and_issues": "paginated",
                "contribution_repository_limit": 100,
                "selected_repository_limit": args.max_repositories,
                "topics_per_repository_limit": 10,
                "totals_scope": "account contribution totals; attribution may be partial" if args.include_private else "selected public evidence before display truncation; may undercount",
                "private_counts_caveat": "Accessible and restricted counts are reported separately by GitHub; do not add them as a unique-activity total",
            }
        rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output == "-":
            print(rendered, end="")
        else:
            destination = Path(args.output)
            if destination.is_symlink():
                raise ValueError("Refusing symlink output")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(rendered, encoding="utf-8")
        return 0
    except Exception:
        # API errors/JSON might contain private identities. Never echo exceptions.
        print("github_snapshot: collection failed; check gh authorization, repository visibility and network. No partial statistics published.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
