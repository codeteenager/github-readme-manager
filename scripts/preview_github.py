#!/usr/bin/env python3
"""Render a README via GitHub's Markdown API and build a local-only preview."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from validate_readme import validate

MAX_BYTES = 4 * 1024 * 1024
PUBLIC_PAGE = "https://github.com/"
NOTICE = (
    "GitHub Markdown API 渲染 + 官方 CSS · 本地预览，未发布。"
    "并非 GitHub 在线页面；容器宽度、主题、图片、Mermaid 和其他增强功能可能不同。"
)


def allowed_url(url: str) -> bool:
    parts = urlsplit(url)
    return (
        parts.scheme == "https"
        and parts.hostname in {"github.com", "github.githubassets.com"}
        and parts.port in {None, 443}
        and not parts.username
        and not parts.password
    )


class OfficialRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed_url(newurl):
            raise ValueError("Non-official redirect blocked")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str) -> bytes:
    if not allowed_url(url):
        raise ValueError("Non-official URL blocked")
    request = Request(url, headers={"User-Agent": "github-readme-manager"})
    with build_opener(OfficialRedirects()).open(request, timeout=20) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Response too large")
    return data


class Stylesheets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        url = attrs.get("href", "")
        if tag != "link" or "stylesheet" not in attrs.get("rel", "").split():
            return
        parts = urlsplit(url)
        # Core styles only. Never mirror script bundles or repository content.
        if (
            allowed_url(url)
            and parts.hostname == "github.githubassets.com"
            and re.fullmatch(
                r"/assets/(?:light|dark|primer-primitives|primer|global|github|repository|code)-[a-zA-Z0-9]+\.css",
                parts.path,
            )
            and url not in self.urls
        ):
            self.urls.append(url)


def render_markdown(document: str, repo: str, gh: str) -> str:
    payload = json.dumps({"text": document, "mode": "gfm", "context": repo})
    response = subprocess.run(
        [gh, "api", "--hostname", "github.com", "--method", "POST",
         "markdown", "--input", "-"],
        input=payload, text=True, capture_output=True, timeout=60,
    )
    if response.returncode:
        # gh's stderr may contain private server details. Do not echo it.
        raise ValueError("GitHub Markdown API failed; check authorization, network or API limits")
    if not response.stdout.strip() or len(response.stdout.encode("utf-8")) > MAX_BYTES:
        raise ValueError("GitHub Markdown API returned empty or oversized HTML")
    return response.stdout


def official_styles():
    warnings = []
    try:
        parser = Stylesheets()
        parser.feed(fetch(PUBLIC_PAGE).decode("utf-8"))
        urls = parser.urls[:12]
    except Exception:
        return [], ["Official stylesheet discovery failed; preview is unstyled"]
    if not urls:
        return [], ["No official core stylesheets found; preview is unstyled"]

    def download(url):
        try:
            return {"url": url, "content": fetch(url)}
        except Exception:
            return {"url": url, "content": None}

    with ThreadPoolExecutor(max_workers=6) as executor:
        results = list(executor.map(download, urls))
    styles = []
    for result in results:
        if result["content"] is None:
            warnings.append("Official stylesheet download failed: " + result["url"])
        else:
            styles.append(result)
    if not styles:
        warnings.append("No styles downloaded; preview is unstyled")
    return styles, warnings


def build_page(rendered: str, repo: str, theme: str, styles, warnings) -> str:
    links = "".join(
        f'<link rel="stylesheet" href="github-style-{i}.css">'
        for i in range(len(styles))
    )
    warning_html = ""
    if warnings:
        warning_html = '<p role="alert">官方样式不完整或未加载，不能据此确认最终视觉效果。</p>'
    # CSP prevents scripts in rendered content and imported CSS network subresources.
    # HTTPS images remain enabled so public README images can be inspected.
    csp = (
        "default-src 'none'; style-src 'self' 'unsafe-inline'; "
        "img-src https: data:; font-src 'none'; script-src 'none'; "
        "connect-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'"
    )
    return (
        '<!doctype html><html lang="zh-CN" '
        f'data-color-mode="{theme}" data-light-theme="light" data-dark-theme="dark">'
        '<head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<meta http-equiv="Content-Security-Policy" content="{escape(csp, quote=True)}">'
        '<meta name="referrer" content="no-referrer">'
        f'<title>{escape(repo)} · GitHub API 本地预览</title>{links}</head>'
        '<body><main class="container-lg px-3 py-5">'
        f'<p class="color-fg-muted mb-3">{NOTICE}</p>{warning_html}'
        '<div class="Box"><div class="Box-header"><strong>'
        f'{escape(repo)} / README</strong></div>'
        '<article class="markdown-body entry-content container-lg p-5">'
        f'{rendered}</article></div></main></body></html>'
    )


def generate(source: Path, output: Path, repo: str, theme: str, gh: str) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Use an explicit OWNER/REPO context")
    if source.is_symlink() or not source.is_file():
        raise ValueError("Input must be a regular, non-symlink Markdown file")
    if source.stat().st_size > MAX_BYTES:
        raise ValueError("Markdown input too large")
    # New, dedicated directory: never overwrite a README or an earlier preview.
    if output.exists() or output.is_symlink():
        raise ValueError("Output directory must not already exist")
    document = source.read_text(encoding="utf-8")
    checked = validate(document)
    if not checked["valid"]:
        raise ValueError("Static validation failed; inspect with validate_readme.py before sending to GitHub")
    rendered = render_markdown(document, repo, gh)
    styles, warnings = official_styles()
    page = build_page(rendered, repo, theme, styles, warnings)
    warnings += [
        "Markdown was sent to github.com for rendering; no commit or push was performed",
        "Relative links/images are not rewritten; use verified absolute public URLs for preview",
        "External HTTPS images may make requests when the preview is opened",
        "GitHub page enhancements (e.g. Mermaid) are not reproduced",
    ]
    output.mkdir(parents=True, exist_ok=False)
    for i, style in enumerate(styles):
        (output / f"github-style-{i}.css").write_bytes(style["content"])
    (output / "github-rendered.html").write_text(rendered, encoding="utf-8")
    (output / "index.html").write_text(page, encoding="utf-8")
    manifest = {
        "renderer": "GitHub REST POST /markdown (gfm)",
        "context": repo, "theme": theme, "published": False,
        "preview": str((output / "index.html").resolve()),
        "stylesheets": [style["url"] for style in styles],
        "warnings": warnings,
    }
    (output / "preview.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--repo", required=True, help="Explicit OWNER/REPO rendering context")
    parser.add_argument("--output-dir", type=Path, required=True, help="New dedicated output directory")
    parser.add_argument("--theme", choices=["light", "dark"], default="light")
    args = parser.parse_args()
    gh = shutil.which("gh")
    if not gh:
        print("preview_github: GitHub CLI missing; install/authenticate gh first", file=sys.stderr)
        return 1
    try:
        result = generate(args.file, args.output_dir, args.repo, args.theme, gh)
    except (OSError, ValueError, subprocess.SubprocessError):
        # Fixed message avoids leaking local file contents or server errors.
        print(
            "preview_github: failed; check input validation, new output directory, "
            "OWNER/REPO, gh authorization and network. No publish was performed.",
            file=sys.stderr,
        )
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
