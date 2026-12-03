# Release checks

- Run the engine and HTTP test suite with `python -m unittest discover -s tests -v`.
- Rebuild all four synthetic reports with `python examples/wall-insulation/replay.py`.
- Check the desktop and mobile interfaces, switch languages with a task in progress, and inspect JSON and CSV exports.
- Rebuild the archive and SHA-256 manifest with `python scripts/package.py`.
- Use the published article identifiers once assigned. Data licensing is specified in [DATA-LICENSE.md](../DATA-LICENSE.md).
