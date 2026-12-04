# My Tools

A curated collection of small Python utilities for file management, documents,
media, text, code, and day-to-day automation.

The repository is being prepared as a public, source-first collection. Each
tool is independent, so dependencies and usage can differ between directories.

## Tool catalog

The complete catalog is maintained in [docs/TOOL-CATALOG.md](docs/TOOL-CATALOG.md).
It groups the available utilities by purpose and identifies folders that are
personal coursework or local-only experiments.

## Getting started

1. Clone the repository.
2. Create a virtual environment for the tool you want to run.
3. Install only that tool's dependencies.
4. Read its source file and run its documented command or graphical entry point.

For command-line tools that provide help, use:

```bash
python path/to/main.py --help
```

Many scripts are small standalone utilities and may need additional packages
such as `PyPDF2`, `python-docx`, or media-processing tools. Tool-specific
dependency files and runnable examples will be added incrementally.

## Repository standards

- Do not commit credentials, API keys, account sessions, or personal documents.
- Keep generated media, build output, virtual environments, and IDE settings local.
- Prefer English names, documentation, command output, and user-facing UI for
  new public tools.
- Review file-changing utilities on copies of your files before using them.

## Web interface

This project is planned to include an English GitHub Pages catalog and a small
browser-based interface for tools that can run entirely on the client. Python
tools that need local filesystem access, native packages, or long-running work
will remain downloadable source tools unless a separate backend is deployed.

## Contributing

Issues and focused pull requests are welcome. Please keep changes scoped to a
single tool and include clear setup and usage notes.

## License

This project is licensed under the [MIT License](LICENSE).
