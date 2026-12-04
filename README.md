# My Tools

A privacy-first collection of browser and Python utilities for calendars, text,
data, files, images, code, and day-to-day automation.

The repository is being prepared as a public, source-first collection. Each
tool is independent, so dependencies and usage can differ between directories.

## Use it in your browser

The dependency-free web application is in [`web/`](web/). After GitHub Pages
is enabled, it will be available at:

```text
https://rnpy04.github.io/my_tools/
```

The browser tools process text and files locally. They do not upload user
content to a backend.

## Tool catalog

The complete catalog is maintained in [docs/TOOL-CATALOG.md](docs/TOOL-CATALOG.md).
It groups the browser tools, local command-line tools, and reusable libraries.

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
such as `PyPDF2`, `python-docx`, or media-processing tools. Browser tools need
only a current web browser.

## Repository standards

- Do not commit credentials, API keys, account sessions, or personal documents.
- Keep generated media, build output, virtual environments, and IDE settings local.
- Prefer English names, documentation, command output, and user-facing UI for
  new public tools.
- Review file-changing utilities on copies of your files before using them.

## Web interface

The GitHub Pages web application has an English UI for tools that can run
entirely on the client. Python tools that need local filesystem access, native
packages, or long-running work remain downloadable source tools.

## Contributing

Issues and focused pull requests are welcome. Please keep changes scoped to a
single tool and include clear setup and usage notes.

## License

This project is licensed under the [MIT License](LICENSE).
