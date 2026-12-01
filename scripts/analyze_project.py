#!/usr/bin/env python3
"""Bounded local manifest evidence; no source-function or test-result inference."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from validate_readme import SECRETS

IGNORE = {".git", "node_modules", ".venv", "venv", "dist", "build", "target", "vendor", "__pycache__", ".gradle", "Pods"}
MANIFESTS = {"package.json", "pyproject.toml", "requirements.txt", "go.mod", "Cargo.toml", "pom.xml", "build.gradle", "build.gradle.kts", "Dockerfile", "docker-compose.yml", "compose.yaml", "Package.swift", "SKILL.md", "app.json", "project.config.json"}


def safe_text(path, root):
    if path.is_symlink() or not path.resolve().is_relative_to(root) or path.stat().st_size > 100_000:
        return None
    text = path.read_text(encoding="utf-8")
    # Command strings and manifest fields can contain secrets; do not serialize them.
    if SECRETS.search(text) or re.search(r"(?i)(?:password|secret|token|api_key)\s*[:=]\s*[\"']?[^\s<${][^\n]{7,}", text):
        return None
    return text


def analyze(root):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError("Project directory required")
    files, manifests, stacks, truncated = [], [], set(), False
    # Walk without following symlinks and cap total file inventory.
    import os
    for current, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in IGNORE and not d.startswith(".") and not Path(current, d).is_symlink())
        for name in sorted(names):
            path = Path(current, name)
            if path.is_symlink() or name.startswith(".") or any(word in name.lower() for word in ("credential", "private_key", "secret", "token")) or path.suffix in {".pem", ".key", ".p12", ".pfx"}:
                continue
            if len(files) >= 3000:
                truncated = True
                break
            relative = str(path.relative_to(root))
            files.append(relative)
            if name not in MANIFESTS:
                continue
            try:
                text = safe_text(path, root)
                if text is None:
                    manifests.append({"path": relative, "status": "skipped: size or sensitive content"})
                    continue
                evidence = {"path": relative}
                if name == "package.json":
                    data = json.loads(text)
                    dependencies = sorted(set(data.get("dependencies", {})) | set(data.get("devDependencies", {})))
                    evidence.update({"name": data.get("name"), "description": data.get("description"), "engines": data.get("engines", {}), "scripts": data.get("scripts", {}), "dependencies": dependencies})
                    stacks.add("Node.js")
                    for dependency, label in {"react": "React", "vue": "Vue", "next": "Next.js", "@tarojs/taro": "Taro"}.items():
                        if dependency in dependencies:
                            stacks.add(label)
                else:
                    stack = {"pyproject.toml": "Python", "requirements.txt": "Python", "go.mod": "Go", "Cargo.toml": "Rust", "pom.xml": "Java", "build.gradle": "Gradle", "build.gradle.kts": "Gradle", "Package.swift": "Swift/iOS", "SKILL.md": "Agent Skill", "Dockerfile": "Docker", "docker-compose.yml": "Docker", "compose.yaml": "Docker", "project.config.json": "Mini Program"}.get(name)
                    if stack:
                        stacks.add(stack)
                    if "com.android." in text and name.startswith("build.gradle"):
                        stacks.add("Android")
                    evidence["excerpt"] = text[:6000]
                manifests.append(evidence)
            except (OSError, UnicodeError, ValueError):
                manifests.append({"path": relative, "status": "unreadable or malformed; no inference"})
        if truncated:
            break
    git = {}
    for key, command in {
        "status": ["status", "--short"],
        "recent_commits": ["log", "-5", "--format=%h %cs"],
    }.items():
        result = subprocess.run(["git", "-C", str(root), *command], capture_output=True, text=True)
        git[key] = result.stdout.strip() if result.returncode == 0 else None
    style = "technical-documentation" if "Agent Skill" in stacks or "Docker" in stacks else ("product-showcase" if stacks & {"React", "Vue", "Next.js", "Taro"} else "minimal-professional")
    return {
        "scope": "local", "root": str(root), "technology_evidence": sorted(stacks),
        "style_recommendation": style, "style_is_inference": True,
        "manifests": manifests, "files": files, "inventory_truncated": truncated,
        "license_files": [f for f in files if Path(f).name.upper().startswith(("LICENSE", "COPYING"))],
        "git": git, "test_status": "not run",
        "limitations": "Manifest evidence only. Agent must read relevant source/docs to substantiate functionality. No hidden files, credentials, dependency trees or .env.example contents collected.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", required=True)
    parser.add_argument("--output", default="-")
    args = parser.parse_args()
    try:
        rendered = json.dumps(analyze(args.path), ensure_ascii=False, indent=2) + "\n"
        # Prevent names or git paths containing credential patterns entering output.
        if SECRETS.search(rendered):
            raise ValueError("Sensitive evidence detected")
        if args.output == "-":
            print(rendered, end="")
        else:
            output = Path(args.output)
            if output.is_symlink():
                raise ValueError("Symlink output refused")
            output.write_text(rendered, encoding="utf-8")
        return 0
    except (OSError, ValueError):
        print("analyze_project: unable to safely collect evidence", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
