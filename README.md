# My Tools

> Privacy-first browser and Python utilities for text, data, files, calendars,
> images, and developer workflows.

[![GitHub Pages](https://img.shields.io/badge/Web%20app-GitHub%20Pages-1455d9?logo=githubpages&logoColor=white)](https://rnpy04.github.io/junk-drawer/)
[![License](https://img.shields.io/badge/License-MIT-0b7a5f)](LICENSE)
[![Privacy](https://img.shields.io/badge/Privacy-local--first-047857)](web/README.md)

**[Open the web app](https://rnpy04.github.io/junk-drawer/)** ·
**[Browse the catalog](docs/TOOL-CATALOG.md)** ·
**[Read the setup guide](docs/GETTING-STARTED.md)**

My Tools is a curated collection of focused utilities. The web app works in a
modern browser without an account or backend; browser-based tools process your
text and files locally. Local Python tools are included for tasks that need
filesystem access, native packages, or more control than a browser can safely
provide.

The web interface supports English and Persian (RTL); use the language button
in the header to switch at any time. Your preference stays in your browser.

## What you can use today

| In the web app | In the Python collection |
| --- | --- |
| Persian calendar and date difference | Backup, rename, duplicate, and disk tools |
| Text cleanup, analysis, and comparison | Document, PDF, image, and archive utilities |
| CSV/JSON conversion and local download | Code, data, network, and mock-server tools |
| Image resize and format conversion | FFmpeg-based media compression and merge |
| Passwords, UUIDs, Base64, SHA-256, JSON, and units | Offline developer and Jalali-calendar utilities |
| Code counter, clipboard, and file helper | Reusable Python helper libraries |

## Quick start

### Web app

Open the [GitHub Pages app](https://rnpy04.github.io/junk-drawer/) once it is
deployed, or open [`web/index.html`](web/index.html) locally in a modern
browser. The clipboard tool needs a secure browser context such as GitHub Pages
or `localhost`.

### Python tools

```bash
git clone https://github.com/Rnpy04/junk-drawer.git
cd junk-drawer
python tools/cli/code-count/main.py --help
```

Each tool is intentionally independent. Install only the dependencies required
by the tool you want to use and review the source before running operations
that rename, merge, overwrite, or delete local files.

## Repository map

```text
web/                  Browser-based tools and GitHub Pages source
tools/cli/            Curated local command-line tools
tools/libraries/      Reusable Python helpers
tools/experimental/   Promising prototypes still being polished
uni/                  Coursework archive, separate from the product
docs/                 Catalog, setup, release, and contribution documentation
```

The complete categorization and publication status is in
[the tool catalog](docs/TOOL-CATALOG.md).

## Safety and privacy

- Browser tools do not upload your text or files to a backend.
- `private/` is ignored and is never part of the public repository.
- Account sessions, local documents, build artifacts, and virtual environments
  are excluded by `.gitignore`.
- Test file-changing tools on copies of important data first.

If you find a security issue, follow the private-reporting guidance in
[SECURITY.md](SECURITY.md) rather than publishing sensitive details in an issue.

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), keep
each pull request focused, and include safe sample data or clear reproduction
steps where appropriate.

## License

Released under the [MIT License](LICENSE).
