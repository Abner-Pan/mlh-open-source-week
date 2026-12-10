"""Tests for mdlinkcheck. Run with: python -m unittest -v"""

import email.message
import tempfile
import unittest
import urllib.error
from pathlib import Path

import mdlinkcheck


class ExtractLinksTest(unittest.TestCase):
    def test_inline_link(self):
        self.assertEqual(
            mdlinkcheck.extract_links("See [GitHub](https://github.com) now."),
            ["https://github.com"],
        )

    def test_image_link(self):
        self.assertEqual(
            mdlinkcheck.extract_links("![logo](images/logo.png)"),
            ["images/logo.png"],
        )

    def test_link_with_title(self):
        self.assertEqual(
            mdlinkcheck.extract_links('[site](https://example.com "Example")'),
            ["https://example.com"],
        )

    def test_reference_definition(self):
        text = "Read the [docs][d].\n\n[d]: https://example.com/docs\n"
        self.assertEqual(
            mdlinkcheck.extract_links(text), ["https://example.com/docs"]
        )

    def test_autolink(self):
        self.assertEqual(
            mdlinkcheck.extract_links("Visit <https://example.com> today."),
            ["https://example.com"],
        )

    def test_code_block_ignored(self):
        text = "```\n[not a link](https://example.com)\n```\n[real](https://example.org)\n"
        self.assertEqual(mdlinkcheck.extract_links(text), ["https://example.org"])

    def test_inline_code_ignored(self):
        text = "Type `[x](https://example.com)` literally."
        self.assertEqual(mdlinkcheck.extract_links(text), [])

    def test_duplicates_removed_in_order(self):
        text = "[a](https://example.com) [b](https://example.org) [c](https://example.com)"
        self.assertEqual(
            mdlinkcheck.extract_links(text),
            ["https://example.com", "https://example.org"],
        )


class CheckLinkTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "README.md"
        self.source.write_text("# Title\n", encoding="utf-8")

    def test_local_file_exists(self):
        (self.root / "guide.md").write_text("hi", encoding="utf-8")
        result = mdlinkcheck.check_link("guide.md", self.source, 1.0, network=False)
        self.assertTrue(result.ok)

    def test_local_file_missing(self):
        result = mdlinkcheck.check_link("missing.md", self.source, 1.0, network=False)
        self.assertFalse(result.ok)
        self.assertEqual(result.detail, "file not found")

    def test_local_file_with_anchor(self):
        (self.root / "guide.md").write_text("hi", encoding="utf-8")
        result = mdlinkcheck.check_link(
            "guide.md#install", self.source, 1.0, network=False
        )
        self.assertTrue(result.ok)

    def test_local_file_with_query_and_anchor(self):
        (self.root / "guide.md").write_text("hi", encoding="utf-8")
        result = mdlinkcheck.check_link(
            "guide.md?source=nav#install", self.source, 1.0, network=False
        )
        self.assertTrue(result.ok)

    def test_local_file_percent_encoded(self):
        (self.root / "my file.md").write_text("hi", encoding="utf-8")
        result = mdlinkcheck.check_link(
            "my%20file.md", self.source, 1.0, network=False
        )
        self.assertTrue(result.ok)

    def test_anchor_skipped(self):
        result = mdlinkcheck.check_link("#section", self.source, 1.0, network=True)
        self.assertTrue(result.skipped)

    def test_mailto_skipped(self):
        result = mdlinkcheck.check_link(
            "mailto:someone@example.com", self.source, 1.0, network=True
        )
        self.assertTrue(result.skipped)

    def test_http_skipped_without_network(self):
        result = mdlinkcheck.check_link(
            "https://example.com", self.source, 1.0, network=False
        )
        self.assertTrue(result.skipped)


class MainTest(unittest.TestCase):
    def test_exit_code_zero_when_all_local_links_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "other.md").write_text("hi", encoding="utf-8")
            readme = root / "README.md"
            readme.write_text("[other](other.md)\n", encoding="utf-8")
            self.assertEqual(mdlinkcheck.main(["--no-network", str(readme)]), 0)

    def test_exit_code_one_when_a_link_is_broken(self):
        with tempfile.TemporaryDirectory() as tmp:
            readme = Path(tmp) / "README.md"
            readme.write_text("[gone](gone.md)\n", encoding="utf-8")
            self.assertEqual(mdlinkcheck.main(["--no-network", str(readme)]), 1)


class FakeResponse:
    def __init__(self, status=200):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def http_error(code, retry_after=None):
    headers = email.message.Message()
    if retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    return urllib.error.HTTPError(
        "https://example.com", code, "error", headers, None
    )


class CheckHttpRetryTest(unittest.TestCase):
    def test_retries_transient_failure_then_succeeds(self):
        calls = []

        def opener(request, timeout):
            calls.append(request.get_method())
            if len(calls) == 1:
                raise http_error(503)
            return FakeResponse(200)

        ok, detail = mdlinkcheck.check_http(
            "https://example.com", 1.0, retries=2,
            sleep=lambda s: None, opener=opener,
        )
        self.assertTrue(ok)
        self.assertEqual(detail, "HTTP 200")
        self.assertEqual(len(calls), 2)

    def test_gives_up_after_retries(self):
        def opener(request, timeout):
            raise http_error(503)

        ok, detail = mdlinkcheck.check_http(
            "https://example.com", 1.0, retries=2,
            sleep=lambda s: None, opener=opener,
        )
        self.assertFalse(ok)
        self.assertEqual(detail, "HTTP 503")

    def test_permanent_failure_not_retried(self):
        calls = []

        def opener(request, timeout):
            calls.append(1)
            raise http_error(404)

        ok, detail = mdlinkcheck.check_http(
            "https://example.com", 1.0, retries=2,
            sleep=lambda s: None, opener=opener,
        )
        self.assertFalse(ok)
        self.assertEqual(detail, "HTTP 404")
        self.assertEqual(len(calls), 1)

    def test_retry_after_header_respected_and_capped(self):
        delays = []
        calls = []

        def opener(request, timeout):
            calls.append(1)
            if len(calls) == 1:
                raise http_error(429, retry_after=60)
            return FakeResponse(200)

        ok, _ = mdlinkcheck.check_http(
            "https://example.com", 1.0, retries=1,
            sleep=delays.append, opener=opener,
        )
        self.assertTrue(ok)
        self.assertEqual(delays, [mdlinkcheck.MAX_RETRY_AFTER])


if __name__ == "__main__":
    unittest.main()
