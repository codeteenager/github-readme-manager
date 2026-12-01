#!/usr/bin/env python3
"""Preview-first, byte-preserving managed updates with atomic writes and backups."""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from validate_readme import START, END, marker_span, validate


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def update(document: str, generated: str, allow_create=False, rewrite=False) -> str:
    if "README-AUTO-UPDATE:" in generated:
        raise ValueError("Generated content must not contain managed markers")
    span = marker_span(document)  # Even a rewrite cannot silently repair malformed markers.
    newline = "\r\n" if "\r\n" in document else "\n"
    body = generated.replace("\r\n", "\n").strip().replace("\n", newline)
    if rewrite:
        return body + newline
    block = START + newline + body + newline + END
    if span:
        left, right = span
        return document[:left] + block + document[right:]
    if not allow_create:
        raise ValueError("Managed region absent; explicit --allow-create authorization required")
    separator = "" if not document else (newline if document.endswith(newline) else newline * 2)
    return document + separator + block + newline


def git_state(path: Path) -> dict:
    result = subprocess.run(["git", "-C", str(path.parent), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if result.returncode:
        return {"repository": False}
    root = Path(result.stdout.strip())
    status = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "-z"], capture_output=True)
    if status.returncode:
        raise ValueError("Cannot inspect Git worktree")
    return {"repository": True, "root": str(root), "dirty": bool(status.stdout)}


def atomic_write(path: Path, payload: bytes, expected: bytes):
    if path.is_symlink():
        raise ValueError("Refusing symlink target")
    exists = path.exists()
    if exists and not path.is_file():
        raise ValueError("Target is not a regular file")
    if (path.read_bytes() if exists else b"") != expected:
        raise ValueError("README changed after preview; regenerate the diff")
    path.parent.mkdir(parents=True, exist_ok=True)
    backup = None
    if exists:
        backup = path.with_name(path.name + "." + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".bak")
        with backup.open("xb") as stream:
            stream.write(expected)
    fd, temporary = tempfile.mkstemp(prefix=".readme-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if exists:
            os.chmod(temporary, path.stat().st_mode & 0o777)
        if path.is_symlink() or (path.read_bytes() if path.exists() else b"") != expected:
            raise ValueError("README changed before write")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return backup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", default="README.md")
    parser.add_argument("--content-file", required=True)
    parser.add_argument("--mode", choices=["preview", "update", "optimize", "rewrite", "sync"], default="preview")
    parser.add_argument("--allow-create", action="store_true")
    parser.add_argument("--confirm-write", action="store_true")
    parser.add_argument("--confirm-rewrite", action="store_true")
    parser.add_argument("--expected-sha256", help="Hash printed by preview; mandatory for writes")
    parser.add_argument("--preview-file")
    parser.add_argument("--dry-run", action="store_true", help="Preview any mode without writing")
    args = parser.parse_args()
    try:
        path = Path(args.file).absolute()
        if path.is_symlink():
            raise ValueError("Refusing symlink target")
        before = path.read_bytes() if path.exists() else b""
        document = before.decode("utf-8")
        # Even a rewrite must not print sensitive content from removed lines.
        original_check = validate(document, path.parent)
        if any("credential" in item or "sensitive" in item or "Internal" in item for item in original_check["errors"]):
            raise ValueError("Original README contains potentially sensitive content; refusing Diff")
        generated = Path(args.content_file).read_text(encoding="utf-8")
        if args.mode == "rewrite" and not args.confirm_rewrite:
            raise ValueError("Full rewrite requires separate --confirm-rewrite authorization")
        after = update(document, generated, args.allow_create, args.mode == "rewrite")
        result = validate(after, path.parent)
        if not result["valid"]:
            raise ValueError("README validation failed: " + "; ".join(result["errors"]))
        # No secrets or invalid content can enter the printed diff.
        print(json.dumps({"original_sha256": digest(before), "git": git_state(path), "validation": result}, ensure_ascii=False))
        print("".join(difflib.unified_diff(document.splitlines(True), after.splitlines(True), fromfile=str(path), tofile=str(path) + " (proposed)")), end="")
        if args.preview_file:
            preview = Path(args.preview_file).absolute()
            if preview == path or preview.is_symlink() or preview.exists():
                raise ValueError("Preview must be a new non-target file")
            preview.write_bytes(after.encode("utf-8"))
        if args.mode == "preview" or args.dry_run:
            return 0
        if not args.confirm_write:
            raise ValueError("Explicit --confirm-write authorization required")
        if args.expected_sha256 != digest(before):
            raise ValueError("Missing or stale preview hash")
        if after.encode("utf-8") != before:
            backup = atomic_write(path, after.encode("utf-8"), before)
            print(json.dumps({"written": str(path), "backup": str(backup) if backup else None}))
        return 0
    except (ValueError, OSError, UnicodeError):
        # Only our own controlled ValueErrors are safe to describe.
        exc = sys.exc_info()[1]
        print(f"update_readme: {exc}" if isinstance(exc, ValueError) and not isinstance(exc, UnicodeError) else "update_readme: file or encoding error", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
