# Contributing

Thanks for helping improve My Tools.

## Before opening a pull request

1. Keep the change focused on one tool or one documentation concern.
2. Use English for new public-facing names, UI, help text, and documentation.
3. Do not add credentials, sessions, personal paths, generated output, or
   copyrighted sample media.
4. Give file-changing tools a preview or confirmation path where practical.
5. Run the relevant tool and include the command and result in the pull request.

## Where a new tool belongs

- `web/` — static, local-first tools that can run fully in a browser.
- `tools/cli/` — stable local command-line tools.
- `tools/libraries/` — reusable Python modules.
- `tools/experimental/` — useful prototypes that still need cleanup or tests.

Update `docs/TOOL-CATALOG.md` whenever a tool's status or location changes.

## Style

- Use descriptive English directory names with lowercase kebab-case.
- Keep a tool's entry point named `main.py` when practical.
- Avoid unrelated formatting changes in the same pull request.
- Add safe, small example data rather than real user files.
