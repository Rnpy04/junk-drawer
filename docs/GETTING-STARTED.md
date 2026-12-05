# Getting Started

## Browser tools

The web application in `web/` is static HTML, CSS, and JavaScript. It has no
build step and no backend.

1. Open `web/index.html` in a modern browser, or serve `web/` locally.
2. Choose a workspace from the tool selector.
3. Process files and text locally in your browser.

Clipboard read/write needs a secure context. It works on GitHub Pages and on
`localhost`, but a browser may still ask for permission.

## Local Python tools

Run a tool's help command before using it:

```bash
python tools/cli/<tool-name>/main.py --help
```

The repository does not force one large dependency set on every user. Install
the packages required by the tool you choose. For example, document utilities
may use `pypdf`, `PyMuPDF`, `python-docx`, or Pillow, while media utilities
also require FFmpeg on your system.

## Safe use

- Make a copy before using a tool that modifies files.
- Never commit `.env` files, sessions, API keys, personal documents, or output.
- Use network utilities only on systems you own or are authorized to test.
- Check the tool's source and help text before running a new command.
