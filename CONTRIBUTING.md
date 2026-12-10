# Contributing

Thanks for your interest in improving mdlinkcheck!

## Getting started

1. Fork this repository and clone your fork.
2. Make your change. The tool uses only the Python standard library —
   please keep it that way so it stays dependency-free.
3. Add or update tests in `test_mdlinkcheck.py` for any behaviour change.
4. Run the tests:

   ```bash
   python -m unittest -v
   ```

5. Open a pull request describing what you changed and why.

## Reporting bugs

Please open an issue with:

- the Markdown snippet that contains the link,
- the command you ran,
- what you expected and what actually happened.

## Ideas

- Parallel checking for large documents
- JSON output mode
- Checking links in HTML files
