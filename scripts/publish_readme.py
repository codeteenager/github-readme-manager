#!/usr/bin/env python3
"""README-only Git publishing, with independent commit/push consent and stale-diff guards."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import sys
from update_readme import digest
from validate_readme import validate


def git(root, *args):
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if result.returncode:
        raise ValueError("Git operation failed; no automatic retry")
    return result.stdout


def inspect(root, readme):
    root = Path(root).resolve()
    if git(root, "rev-parse", "--show-toplevel").decode().strip() != str(root):
        raise ValueError("--repo must be the Git root")
    path = root / readme
    if path.is_symlink() or not path.resolve().is_relative_to(root) or Path(readme).name.lower() not in {"readme.md", "readme.markdown"}:
        raise ValueError("Only an in-repository README may be published")
    if not path.is_file():
        raise ValueError("README does not exist")
    if git(root, "diff", "--cached", "--name-only", "-z"):
        raise ValueError("Index is not empty; refusing to include existing staged changes")
    tracked = git(root, "ls-files", "--", readme).strip()
    if not tracked:
        raise ValueError("README must already be tracked; use a separately authorized initial commit")
    if not validate(path.read_text(encoding="utf-8"), path.parent)["valid"]:
        raise ValueError("README validation failed")
    old_document = git(root, "show", f"HEAD:{readme}").decode("utf-8")
    old_errors = validate(old_document)["errors"]
    if any("credential" in error or "sensitive" in error or "Internal" in error for error in old_errors):
        raise ValueError("Original README contains sensitive content; refuse to display deleted lines")
    branch = git(root, "symbolic-ref", "--short", "HEAD").decode().strip()
    upstream = git(root, "rev-parse", "--abbrev-ref", "@{upstream}").decode().strip()
    ahead = git(root, "rev-list", "--count", "@{upstream}..HEAD").strip()
    behind = git(root, "rev-list", "--count", "HEAD..@{upstream}").strip()
    if ahead != b"0" or behind != b"0":
        raise ValueError("Branch differs from local upstream; refuse to push unrelated commits or diverged history")
    # Push exactly one README commit onto the observed remote SHA; no force push.
    remote = git(root, "config", f"branch.{branch}.remote").decode().strip()
    merge = git(root, "config", f"branch.{branch}.merge").decode().strip()
    if remote == "." or not remote or not merge.startswith("refs/heads/"):
        raise ValueError("A named remote tracking branch is required")
    diff = git(root, "diff", "--", readme)
    return {"path": path, "branch": branch, "upstream": upstream, "remote": remote, "merge": merge, "head": git(root, "rev-parse", "HEAD").decode().strip(), "diff": diff, "sha256": digest(path.read_bytes()), "diff_sha256": digest(diff)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--readme", default="README.md")
    parser.add_argument("--message", default="docs: update README")
    parser.add_argument("--confirm-commit", action="store_true")
    parser.add_argument("--confirm-push", action="store_true")
    parser.add_argument("--expected-sha256")
    parser.add_argument("--expected-diff-sha256")
    args = parser.parse_args()
    try:
        root = Path(args.repo).resolve()
        state = inspect(root, args.readme)
        print(json.dumps({k: v for k, v in state.items() if k not in {"path", "diff"}}))
        print(state["diff"].decode(), end="")
        if not args.confirm_commit:
            if args.confirm_push:
                raise ValueError("Push requires commit consent too")
            return 0
        if args.expected_sha256 != state["sha256"] or args.expected_diff_sha256 != state["diff_sha256"]:
            raise ValueError("Missing or stale README/diff preview hash")
        if not state["diff"]:
            print("No README changes to publish")
            return 0
        if args.confirm_push:
            remote_head = git(root, "ls-remote", "--exit-code", state["remote"], state["merge"]).decode().split()[0]
            if remote_head != state["head"]:
                raise ValueError("Remote changed; fetch and re-preview before publishing")
        # Recheck immediately before mutation.
        fresh = inspect(root, args.readme)
        if any(fresh[k] != state[k] for k in ("head", "sha256", "diff_sha256")):
            raise ValueError("Repository changed after preview")
        git(root, "add", "--", args.readme)
        staged = git(root, "diff", "--cached", "--name-only", "-z").decode().split("\0")
        if [x for x in staged if x] != [args.readme]:
            raise ValueError("Unexpected staged files; stop without committing")
        git(root, "-c", "core.hooksPath=/dev/null", "commit", "-m", args.message, "--", args.readme)
        if args.confirm_push:
            git(root, "push", "--no-verify", state["remote"], f"HEAD:{state['merge']}")
        print(json.dumps({"committed": True, "pushed": args.confirm_push, "commit": git(root, "rev-parse", "HEAD").decode().strip()}))
        return 0
    except (OSError, ValueError, UnicodeError):
        print("publish_readme: preflight or Git operation failed. Inspect Git status; any successful local commit is retained. Never force-push or retry automatically.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
