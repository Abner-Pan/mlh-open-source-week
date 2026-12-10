# mdlinkcheck

Check links in Markdown files — catch dead links before they ship.

`mdlinkcheck` extracts links from Markdown documents and verifies them:
web links are requested over HTTP, relative links are checked against the
local filesystem, and anchors / `mailto:` / `tel:` links are skipped.
Links inside code blocks are ignored. It uses only the Python standard
library, so there is nothing to install.

## Features

- Recognises inline links, images, reference-style links and autolinks
- Checks `http://` / `https://` links (HEAD first, GET fallback)
- Checks relative links against the local filesystem
- Skips anchors, `mailto:` and `tel:` links
- Ignores links inside fenced code blocks and inline code
- `--no-network` mode for offline / local-only checks
- Exit code `0` when all links are OK, `1` otherwise — CI friendly

## Usage

Requires Python 3.10 or newer. No dependencies.

```bash
python mdlinkcheck.py README.md
python mdlinkcheck.py README.md docs/guide.md --timeout 5
python mdlinkcheck.py README.md --no-network
```

Example output:

```text
OK     https://github.com (HTTP 200)
OK     docs/guide.md (exists)
BROKEN https://example.com/gone (HTTP 404)
SKIP   #installation (skipped)

Checked 3 link(s); 1 broken.
```

## Development

Run the test suite:

```bash
python -m unittest -v
```

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## About this repository

This project started during [MLH Global Hack Week: Open Source Week](https://www.mlh.com/)
(December 4–10, 2026) as a way to learn Git/GitHub workflows and open
source collaboration by building a small, genuinely useful tool. See
[CHANGELOG.md](CHANGELOG.md) for release notes.

## License

[MIT](LICENSE)
