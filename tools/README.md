# Python Tools

This directory holds curated Python sources that complement the browser tools.

- `cli/` contains command-line utilities that need local files, native
  capabilities, or a more powerful environment than GitHub Pages can provide.
- `libraries/` contains reusable Python helpers.

Every file-changing command-line tool should be run on copies of user data
first. The browser application never invokes these scripts.
