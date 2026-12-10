# Changelog

All notable changes to this project will be documented in this file.

## [0.1.0] - 2026-12-10

### Added

- Initial release of `mdlinkcheck`, created during MLH Global Hack Week:
  Open Source Week.
- Link extraction for inline links, images, reference-style links and
  autolinks, ignoring code blocks and inline code.
- HTTP(S) link checking with HEAD requests and GET fallback.
- Local file link checking, with `--no-network` offline mode.
- Unit test suite (`test_mdlinkcheck.py`).
