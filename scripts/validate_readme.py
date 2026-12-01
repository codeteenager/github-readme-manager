#!/usr/bin/env python3
"""Conservative Markdown, managed-marker and secret checks (stdlib only)."""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
import ipaddress
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

START = "<!-- README-AUTO-UPDATE:START -->"
END = "<!-- README-AUTO-UPDATE:END -->"
MARKER = re.compile(r"<!--\s*README-AUTO-UPDATE:[\s\S]*?-->")
SECRETS = re.compile(
    r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"sk-[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)"
)


def marker_span(document: str) -> tuple[int, int] | None:
    tokens = MARKER.findall(document)
    if "README-AUTO-UPDATE:" in MARKER.sub("", document):
        raise ValueError("Incomplete managed marker")
    if not tokens:
        return None
    if tokens != [START, END]:
        raise ValueError("Managed markers must be exactly one START followed by one END")
    return document.index(START), document.index(END) + len(END)


class HTMLCheck(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    def __init__(self):
        super().__init__()
        self.stack = []
        self.errors = []
        self.urls = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "iframe", "object", "embed", "form"}:
            self.errors.append("Unsafe HTML element")
        for key, value in attrs:
            if key.startswith("on"):
                self.errors.append("Unsafe HTML event handler")
            if key in {"src", "href"} and value:
                self.urls.append(value)
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1] != tag:
            self.errors.append("Unbalanced HTML tags")
        else:
            self.stack.pop()


def public_url(url: str) -> bool:
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False
    if parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username or parsed.password:
        return False
    host = parsed.hostname.lower()
    if host == "localhost" or "." not in host or host.endswith((".local", ".internal", ".localhost")):
        return False
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        return True


def validate(document: str, base_dir: Path | None = None, check_links=False) -> dict:
    errors, warnings = [], []
    try:
        marker_span(document)
    except ValueError as exc:
        errors.append(str(exc))
    if SECRETS.search(document):
        errors.append("Possible credential or private key detected; value redacted")
    if re.search(r"(?i)\b[\w]*(?:TOKEN|SECRET|PASSWORD|API_KEY)[\w]*\s*[:=]\s*[\"']?(?![\"']?[<${])[A-Za-z0-9_+/=-]{8,}", document):
        errors.append("Possible sensitive configuration assignment; value redacted")
    if re.search(r"\{\{[^}]+\}\}|<YOUR[_ -]|(?im:^\s*(?:TODO|TBD)\b)", document):
        errors.append("Unresolved template placeholder")
    fence, previous_heading, outside = None, 0, []
    for line in document.splitlines():
        match = re.match(r"^\s{0,3}(`{3,}|~{3,})(.*)$", line)
        if match:
            run = match[1]
            if fence is None:
                fence = (run[0], len(run))
            elif run[0] == fence[0] and len(run) >= fence[1] and not match[2].strip():
                fence = None
            continue
        if fence:
            continue
        outside.append(line)
        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading:
            level = len(heading[1])
            if previous_heading and level > previous_heading + 1:
                errors.append("Skipped Markdown heading level")
            previous_heading = level
        if re.match(r"^\s*!\[", line) and not re.search(r"!\[[^\]]*\]\([^)]+\)", line):
            errors.append("Malformed Markdown image")
    if fence:
        errors.append("Unclosed fenced code block")
    plain = "\n".join(outside)
    anchors, duplicates = set(), {}
    for title in re.findall(r"^#{1,6}\s+(.+)$", plain, re.M):
        slug = re.sub(r"[^\w\- ]", "", re.sub(r"[`*_]", "", title).lower()).replace(" ", "-")
        number = duplicates.get(slug, 0)
        duplicates[slug] = number + 1
        anchors.add(slug if number == 0 else f"{slug}-{number}")
    # Inline code is Markdown literal text, not active HTML.
    html_plain = re.sub(r"(`+)(.+?)\1", "", plain)
    parser = HTMLCheck()
    parser.feed(html_plain)
    errors.extend(parser.errors)
    if parser.stack:
        errors.append("Unclosed HTML tags")
    anchors.update(re.findall(r'(?:id|name)=["\']([^"\']+)["\']', plain))
    urls = re.findall(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+[\"'][^)]*)?\)", plain)
    urls += re.findall(r"^\s*\[[^\]]+\]:\s*(\S+)", plain, re.M)
    urls += parser.urls
    references = set(re.findall(r"^\s*\[([^\]]+)\]:", plain, re.M))
    for label in re.findall(r"!?\[[^\]]*\]\[([^\]]+)\]", plain):
        if label not in references:
            errors.append("Undefined Markdown link reference")
    for url in urls:
        decoded = unquote(url)
        try:
            parsed = urlsplit(decoded)
        except ValueError:
            errors.append("Malformed URL")
            continue
        if decoded.startswith("#"):
            if decoded[1:] not in anchors:
                errors.append("Missing local heading anchor")
        elif parsed.scheme in {"http", "https"}:
            if not public_url(decoded):
                errors.append("Internal or credential-bearing URL detected")
            elif check_links:
                # No implicit network checks: DNS/redirect destinations are not
                # sandboxed by this utility. Live checks belong to the agent/browser.
                warnings.append("Remote link requires browser verification")
        elif parsed.scheme == "mailto":
            pass
        elif parsed.scheme or decoded.startswith("//"):
            errors.append("Unsupported link scheme")
        elif base_dir:
            target = (base_dir / decoded.split("#")[0]).resolve()
            if not target.is_relative_to(base_dir.resolve()):
                errors.append("Local link escapes README directory")
            elif not target.exists():
                errors.append("Missing local link or image")
    # Detect raw internal URLs, including those in examples.
    for url in re.findall(r"https?://[^\s<>\"')]+", document):
        if not public_url(url):
            errors.append("Internal or credential-bearing URL detected")
    table = []
    for line in outside + [""]:
        if line.strip().startswith("|") and line.strip().endswith("|"):
            table.append(line)
        else:
            if len(table) >= 2:
                widths = [len(re.split(r"(?<!\\)\|", row.strip())) for row in table]
                if len(set(widths)) > 1:
                    errors.append("Inconsistent Markdown table columns")
            table = []
    if len(document.splitlines()) > 500:
        warnings.append("README is long; review navigation and visual density")
    warnings.append("Semantic accuracy and remote link availability require evidence review")
    return {"valid": not errors, "errors": sorted(set(errors)), "warnings": sorted(set(warnings))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", required=True)
    parser.add_argument("--base-dir")
    parser.add_argument("--check-links", action="store_true", help="List remote links needing browser verification; does not make network calls")
    args = parser.parse_args()
    try:
        path = Path(args.file)
        result = validate(path.read_text(encoding="utf-8"), Path(args.base_dir) if args.base_dir else path.parent, args.check_links)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["valid"] else 1
    except (OSError, UnicodeError):
        print("validate_readme: unable to read UTF-8 README", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
