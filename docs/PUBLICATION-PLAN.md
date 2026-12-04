# Public Repository Layout

```text
web/                 GitHub Pages application
tools/
  cli/               Command-line tools that need local filesystem or native access
  libraries/         Reusable Python helpers
docs/                Public documentation and catalog
.github/workflows/   Pages deployment automation
```

## Browser tools

The web application provides eight browser-only tools. It does not send user
content to a backend and does not require an account.

## Command-line tools

The Python command-line tools are retained where the browser cannot safely or
reliably provide equivalent access: backup and restore, bulk file renaming,
duplicate finding, disk analysis, extended conversions, and local code audits.

## Repository description

Use this GitHub repository description:

> Privacy-first browser and Python utilities for text, data, files, calendars, images, and developer workflows.

Suggested GitHub topics:

`python`, `utilities`, `github-pages`, `privacy`, `developer-tools`, `file-tools`, `jalali-calendar`
