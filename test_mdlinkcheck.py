"""Tests for mdlinkcheck. Run with: python -m unittest -v"""

import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
