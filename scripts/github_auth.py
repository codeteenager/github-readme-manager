#!/usr/bin/env python3
"""Check GitHub CLI authorization; start browser login only on request."""
import argparse
import json
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--login", action="store_true", help="User-requested interactive browser authorization")
    args = parser.parse_args()
    if not shutil.which("gh"):
        print(json.dumps({"authorized": False, "reason": "GitHub CLI not installed", "next_step": "Install gh, then run gh auth login --hostname github.com --git-protocol https --web"}))
        return 1
    if args.login:
        code = subprocess.call(["gh", "auth", "login", "--hostname", "github.com", "--git-protocol", "https", "--web"])
        if code:
            print("github_auth: login not completed", file=sys.stderr)
            return 1
    # Never display gh auth status output (older versions may expose token fragments).
    status = subprocess.run(["gh", "auth", "status", "--hostname", "github.com"], capture_output=True)
    if status.returncode:
        print(json.dumps({"authorized": False, "next_step": "gh auth login --hostname github.com --git-protocol https --web"}))
        return 1
    user = subprocess.run(["gh", "api", "user", "--jq", ".login"], capture_output=True, text=True)
    if user.returncode:
        print(json.dumps({"authorized": False, "reason": "Account verification failed"}))
        return 1
    print(json.dumps({"authorized": True, "login": user.stdout.strip()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
