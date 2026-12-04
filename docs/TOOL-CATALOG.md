# Tool Catalog

This catalog is a map of the curated public tools. Browser tools live in
`web/`; Python tools that need local filesystem or native access live in
`tools/`. Read the entry-point file before running a local tool, especially
where it changes, renames, merges, or deletes files.

## Browser tools

The GitHub Pages application provides these privacy-first tools without a
backend or account:

| Tool | Features |
| --- | --- |
| Persian Calendar | Gregorian/Jalali conversion and date difference. |
| Text Toolkit | Text statistics, cleanup, case conversion, deduplication, and comparison. |
| Data Lab | Small CSV/JSON conversion and local download. |
| Image Studio | Local image resize and PNG/JPEG/WebP conversion. |
| Developer Tools | Passwords, UUIDs, Base64, and SHA-256. |
| Code Counter | Count source, comment, blank, and total lines in selected files. |
| Clipboard | Browser clipboard read and write where permission is granted. |
| File Helper | Inspect selected files and sanitize file names. |

## File and document tools

| Tool | Location | Purpose |
| --- | --- | --- |
| Backup Tool | `tools/cli/backup-tool/` | Create versioned local backups. |
| Bulk Rename | `tools/cli/bulk-rename/` | Preview and apply batch file renames. |
| Duplicate Finder | `tools/cli/duplicate-finder/` | Locate duplicate files. |
| Disk Analyzer | `tools/cli/disk-analyzer/` | Inspect disk use and large files. |
| File Converter | `tools/cli/file-convert/` | Extended format conversion on a local machine. |

## Text and code tools

| Tool | Location | Purpose |
| --- | --- | --- |
| Code Count | `tools/cli/code-count/` | Count source code lines. |
| Code Doctor | `tools/cli/code-doctor/` | Inspect code quality, TODOs, duplication, and common risks. |
| Safe Dictionary | `tools/libraries/safe-dict/` | Helpers for reading and transforming nested dictionaries. |
| Text Diff | `tools/cli/text-diff/` | Compare text files. |
| Text Toolkit | `tools/cli/text-toolkit/` | General text-processing helpers. |

## Media tools

| Tool | Location | Purpose |
| --- | --- | --- |
| Clipboard Tool | `tools/cli/clipboard-tool/` | Clipboard-related command-line utilities. |

## Data, system, and network tools

| Tool | Location | Purpose |
| --- | --- | --- |
| Data Kit | `tools/cli/data-kit/` | Small CSV/JSON processing helpers. |
| Offline Reference | `tools/cli/offline-reference/` | Local developer and reference utilities. |

## Utility and experimental tools

| Tool | Location | Purpose |
| --- | --- | --- |
| Jalali Calendar | `tools/cli/jalali-calendar/` | Offline Jalali-calendar utility. |

## Local-only and coursework folders

The following areas are intentionally ignored or excluded from the public tool
catalog because they contain coursework, large local experiments, media, or
machine-specific environments:

- `auto/`, `scrape/`, `make_py_fast/`, `stuff/`, `games/`, `LaTeX/`
- `uni/`, `tel/`, `multimedia/`, and `doc_editor/` are not part of the initial
  public release until their inputs, dependencies, and documentation have been
  reviewed.

## Publication checklist for a tool

Before making a tool public, ensure that it has:

1. An English name and short description.
2. Clear dependencies and installation steps.
3. Safe defaults and an explicit preview mode for destructive actions.
4. No keys, session files, personal paths, personal documents, or generated output.
5. A small example that uses non-sensitive sample data.
