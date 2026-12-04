# Python Tools

This directory holds curated Python sources that complement the browser tools.

- `cli/` contains command-line utilities that need local files, native
  capabilities, or a more powerful environment than GitHub Pages can provide.
- `libraries/` contains reusable Python helpers.
- `experimental/` holds usable prototypes that need further cleanup, tests, or
  platform-specific review before becoming part of the main tool collection.

Every file-changing tool should be run on copies of important data first. The
browser application never invokes these scripts.
