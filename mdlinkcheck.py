#!/usr/bin/env python3
"""mdlinkcheck - check links in Markdown files.

Extracts links from Markdown documents and verifies them:

- ``http://`` / ``https://`` links are requested (HEAD, falling back to GET)
- relative links are checked against the local filesystem
- anchors, ``mailto:`` and ``tel:`` links are skipped
- links inside code blocks and inline code are ignored

Usage:
    python mdlinkcheck.py README.md [FILE ...] [--timeout SECONDS]
                          [--no-network]

The exit code is 0 when every checked link is OK, 1 otherwise, so the
tool can be used in CI to catch dead links before they ship.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

INLINE_LINK_RE = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
REFERENCE_DEF_RE = re.compile(
    r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?\s*(?:\"[^\"]*\")?\s*$", re.MULTILINE
)
AUTOLINK_RE = re.compile(r"<(https?://[^>\s]+)>")
CODE_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`]*`")

SKIP_PREFIXES = ("#", "mailto:", "tel:", "data:", "javascript:")
USER_AGENT = "mdlinkcheck/0.2.1 (+https://github.com/Abner-Pan/mlh-open-source-week)"
RETRYABLE_STATUSES = {429, 500, 502, 503, 504}
MAX_RETRY_AFTER = 10.0  # seconds; cap server-provided Retry-After values


@dataclass
class LinkResult:
    """The outcome of checking a single link."""

    source: Path
    url: str
    ok: bool
    detail: str
    skipped: bool = False


def extract_links(text: str) -> list[str]:
    """Return links found in Markdown *text*, in document order.

    Inline links, images, reference-style link definitions and autolinks
    are recognised. Links inside fenced code blocks or inline code are
    ignored, and duplicates are removed.
    """
    text = CODE_BLOCK_RE.sub("", text)
    text = INLINE_CODE_RE.sub("", text)

    found: list[tuple[int, str]] = []
    for pattern in (INLINE_LINK_RE, REFERENCE_DEF_RE, AUTOLINK_RE):
        for match in pattern.finditer(text):
            url = match.group(1).strip()
            if url:
                found.append((match.start(), url))

    links: list[str] = []
    for _, url in sorted(found):
        if url not in links:
            links.append(url)
    return links


def _retry_delay(exc: urllib.error.HTTPError | None, attempt: int, backoff: float) -> float:
    """Seconds to wait before the next retry.

    Honours a numeric ``Retry-After`` response header when present
    (capped at ``MAX_RETRY_AFTER``), otherwise exponential backoff.
    """
    if exc is not None and exc.headers is not None:
        retry_after = exc.headers.get("Retry-After")
        if retry_after:
            try:
                return min(float(retry_after), MAX_RETRY_AFTER)
            except ValueError:
                pass  # HTTP-date form; fall through to backoff
    return backoff * (2**attempt)


def check_http(
    url: str,
    timeout: float,
    retries: int = 2,
    backoff: float = 0.5,
    sleep=time.sleep,
    opener=urllib.request.urlopen,
) -> tuple[bool, str]:
    """Check an HTTP(S) URL, returning ``(ok, detail)``.

    A HEAD request is tried first; servers that reject HEAD (403/405/501)
    or fail to answer it are retried with GET. Transient failures
    (429/5xx responses and network errors) are retried up to *retries*
    times with exponential backoff, honouring ``Retry-After``. Permanent
    failures such as 404/410 are reported immediately.
    """
    last_error = "unreachable"
    for attempt in range(retries + 1):
        for method in ("HEAD", "GET"):
            request = urllib.request.Request(
                url, method=method, headers={"User-Agent": USER_AGENT}
            )
            try:
                with opener(request, timeout=timeout) as response:
                    status = response.status
                return 200 <= status < 400, f"HTTP {status}"
            except urllib.error.HTTPError as exc:
                if method == "HEAD" and exc.code in (403, 405, 501):
                    last_error = f"HTTP {exc.code}"
                    continue
                last_error = f"HTTP {exc.code}"
                if exc.code in RETRYABLE_STATUSES and attempt < retries:
                    sleep(_retry_delay(exc, attempt, backoff))
                    break  # next attempt
                return False, last_error
            except (urllib.error.URLError, TimeoutError, ValueError) as exc:
                last_error = str(getattr(exc, "reason", exc))
                if method == "HEAD":
                    continue
                if attempt < retries:
                    sleep(_retry_delay(None, attempt, backoff))
                    break  # next attempt
                return False, last_error
    return False, last_error


def check_link(
    url: str, source: Path, timeout: float, network: bool, retries: int = 2
) -> LinkResult:
    """Check a single *url* found in the Markdown file *source*."""
    if url.startswith(SKIP_PREFIXES):
        return LinkResult(source, url, True, "skipped", skipped=True)

    if url.startswith(("http://", "https://")):
        if not network:
            return LinkResult(source, url, True, "skipped (--no-network)", skipped=True)
        ok, detail = check_http(url, timeout, retries=retries)
        return LinkResult(source, url, ok, detail)

    # Local path: parse as a URL so query strings and fragments are not
    # mistaken for part of the filename, and percent-encoding is decoded
    # (e.g. "my%20file.md" -> "my file.md").
    target = urllib.parse.unquote(urllib.parse.urlsplit(url).path)
    if not target:
        return LinkResult(source, url, True, "skipped", skipped=True)
    path = (source.parent / target).resolve()
    exists = path.exists()
    return LinkResult(source, url, exists, "exists" if exists else "file not found")


def check_file(
    path: Path, timeout: float, network: bool, retries: int = 2
) -> list[LinkResult]:
    """Check every link in the Markdown file at *path*."""
    text = path.read_text(encoding="utf-8", errors="replace")
    return [
        check_link(url, path, timeout, network, retries=retries)
        for url in extract_links(text)
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mdlinkcheck", description="Check links in Markdown files."
    )
    parser.add_argument("files", nargs="+", type=Path, help="Markdown files to check")
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="per-request timeout in seconds (default: 10)",
    )
    parser.add_argument(
        "--no-network",
        action="store_true",
        help="only check local file links; skip http/https links",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=2,
        help="retries for transient HTTP failures (default: 2)",
    )
    args = parser.parse_args(argv)

    broken = 0
    checked = 0
    for path in args.files:
        if not path.is_file():
            print(f"{path}: not a file", file=sys.stderr)
            broken += 1
            continue
        for result in check_file(
            path, args.timeout, network=not args.no_network, retries=args.retries
        ):
            if result.skipped:
                print(f"SKIP   {result.url} ({result.detail})")
                continue
            checked += 1
            status = "OK    " if result.ok else "BROKEN"
            print(f"{status} {result.url} ({result.detail})")
            if not result.ok:
                broken += 1

    print(f"\nChecked {checked} link(s); {broken} broken.")
    return 1 if broken else 0


if __name__ == "__main__":
    raise SystemExit(main())
