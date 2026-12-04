# Tool Catalog

This catalog is a map of the repository, not a guarantee that every utility
has identical dependencies or a command-line interface. Read the entry-point
file before running a tool, especially where it changes, renames, merges, or
deletes files.

## File and document tools

| Tool | Location | Purpose |
| --- | --- | --- |
| Backup Tool | `backup_tool/` | Create local backups. |
| Bulk Rename | `bulk_rename/` | Preview and apply batch file renames. |
| Duplicate Finder | `dup_finder/` | Locate duplicate files. |
| File Converter | `file_convert/` | Convert supported file formats. |
| File Search and Organizer | `files/` | Search for files and organize local folders. |
| Document Editor | `doc_editor/` | PDF, Word, Excel, CSV, image, and archive utilities. |
| PDF Slides to Word | `pdfslidestoword/` | Convert PDF slides into a Word document. |
| Text to Word | `textintoword/` | Create Word documents from text. |

## Text and code tools

| Tool | Location | Purpose |
| --- | --- | --- |
| Code Count | `code_cnt/` | Count source code lines. |
| Code Doctor | `code_doctor/` | Inspect code quality, TODOs, duplication, and common risks. |
| Safe Dictionary | `safe_dict/` | Helpers for reading and transforming nested dictionaries. |
| Text Diff | `text_diff/` | Compare text files. |
| Text Toolkit | `text_toolkit/` | General text-processing helpers. |

## Media tools

| Tool | Location | Purpose |
| --- | --- | --- |
| Multimedia | `multimedia/` | Audio, video, subtitle, image, compression, merge, and transcription utilities. |
| Clipboard Tool | `clip_tool/` | Clipboard-related utilities. |
| Scroll | `scroll/` | Desktop scrolling helper. |

## Data, system, and network tools

| Tool | Location | Purpose |
| --- | --- | --- |
| Data Kit | `data_kit/` | Small data-processing helpers. |
| Disk Analyzer | `disk_analyzer/` | Inspect disk usage. |
| Network Toolkit | `net_toolkit/` | Network-related utilities. |
| Mock Server | `mock_server/` | Local mock-server helper. |
| Weather Provider | `weather_provider/` | Weather lookup utility. |
| Logger | `logger/` | Logging helper. |
| Link Downloader | `link_downloader/` | Download links or related assets. |
| YouTube Downloader | `ytdownloader/` | Video-download utility. Respect platform terms and copyright. |

## Utility and experimental tools

| Tool | Location | Purpose |
| --- | --- | --- |
| Jalali Calendar | `jalali_calendar/` | Jalali-calendar utility. |
| Calendar | `calender/` | Early calendar experiment. |
| Password and Code | `pass_and_code/` | Password, encoding, and related experiments. Do not store real credentials in the repository. |
| Deepbot | `deepbot/` | Experimental bot utility. |
| Offline Reference | `offline_ref/` | Offline helper scripts. |

## Local-only and coursework folders

The following areas are intentionally ignored or excluded from the public tool
catalog because they contain coursework, large local experiments, media, or
machine-specific environments:

- `auto/`, `scrape/`, `make_py_fast/`, `stuff/`, `games/`, `LaTeX/`
- `uni/` and `tel/` are not part of the public tool set until their session
  files, personal data, and documentation have been reviewed.

## Publication checklist for a tool

Before making a tool public, ensure that it has:

1. An English name and short description.
2. Clear dependencies and installation steps.
3. Safe defaults and an explicit preview mode for destructive actions.
4. No keys, session files, personal paths, personal documents, or generated output.
5. A small example that uses non-sensitive sample data.
