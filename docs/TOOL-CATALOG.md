# Tool Catalog

This catalog separates browser utilities, curated local command-line tools,
experimental prototypes, coursework, and private account-bound code.

## Browser tools

The GitHub Pages app in `web/` runs locally in the browser: Persian Calendar,
Text Toolkit, Data Lab, Image Studio, Developer Tools, Code Counter,
Clipboard, File Helper, JSON Studio, and Unit Converter. The interface can be
switched between English and Persian, with RTL layout for Persian.

## Curated command-line tools

| Area | Location | Examples |
| --- | --- | --- |
| File operations | `tools/cli/` | Backup, Bulk Rename, Duplicate Finder, Disk Analyzer, File Converter. |
| Files and network | `tools/cli/files/`, `tools/cli/network*/` | Folder organizer, file search, link downloader, network diagnostics. |
| Code and data | `tools/cli/` | Code Count, Code Doctor, Data Kit, Text Diff, Text Toolkit. |
| Documents | `tools/cli/documents/` | PDF editing, page-range extraction, PDF-to-Word/PPT/text, image-to-PDF, merge, and ZIP tools. |
| Media | `tools/cli/media/` | FFmpeg-based compression and merge utilities. |
| Developer | `tools/cli/developer/` | Local JSON-backed mock server. |
| Reference | `tools/cli/offline-reference/`, `tools/cli/jalali-calendar/` | Offline developer helpers and Jalali calendar. |

## Reusable libraries

| Library | Location | Purpose |
| --- | --- | --- |
| Safe Dictionary | `tools/libraries/safe-dict/` | Nested dictionary and JSON helpers. |
| System Monitor | `tools/libraries/system-monitor/` | System and network-monitoring helper. |

## Experimental tools

`tools/experimental/` preserves useful prototypes that need dependency, test,
or cross-platform cleanup before moving to the curated collection. It includes
calendar, document, media, security, scrolling, weather, and YouTube-related
experiments.

## Coursework and private files

- `uni/` is a coursework archive organized by course: AI, CI, CN, DB, and OS.
- `private/` is ignored by Git and is reserved for account-bound code. Do not
  force-add anything there; replace credentials with environment variables
  before moving a script to `tools/`.
- `doc_editor/cut_pdf/` remains in place as local work in progress.

## Publication checklist

Before publishing a tool, confirm that it has an English description, clear
dependencies, safe defaults, no personal documents or credentials, and a
non-sensitive usage example.
