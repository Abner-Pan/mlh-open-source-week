# Changelog

All notable changes to this project will be documented in this file.

## [0.2.0] - 2026-12-10

### Added

- Retry with exponential backoff for transient HTTP failures (429/5xx
  and network errors), honouring the `Retry-After` header. Permanent
  failures such as 404/410 are still reported immediately. Configurable
  with `--retries`. Suggested by a GitHub Copilot code review during
  MLH Global Hack Week: Open Source Week.

## [0.1.0] - 2026-12-10

### Added

- Initial release of `mdlinkcheck`, created during MLH Global Hack Week:
  Open Source Week.
- Link extraction for inline links, images, reference-style links and
  autolinks, ignoring code blocks and inline code.
- HTTP(S) link checking with HEAD requests and GET fallback.
- Local file link checking, with `--no-network` offline mode.
- Unit test suite (`test_mdlinkcheck.py`).
