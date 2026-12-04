"""Count source code, comments, blank lines, and words in a directory."""

from __future__ import annotations

import argparse
from pathlib import Path


DEFAULT_EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".jsx", ".cpp", ".c", ".h", ".java", ".html", ".css"}
DEFAULT_IGNORES = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist"}


def count_file(path: Path) -> dict[str, int]:
    """Return line and word statistics for a UTF-8 source file."""
    stats = {"lines": 0, "code": 0, "comments": 0, "blank": 0, "words": 0}
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return stats

    stats["lines"] = len(lines)
    for line in lines:
        stripped = line.strip()
        if not stripped:
            stats["blank"] += 1
        elif stripped.startswith(("#", "//", "/*", "*", "<!--")):
            stats["comments"] += 1
        else:
            stats["code"] += 1
        stats["words"] += len(stripped.split())
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Count source files in a directory.")
    parser.add_argument("path", nargs="?", default=".", help="Directory to scan (default: current directory)")
    parser.add_argument("--extensions", default=",".join(sorted(DEFAULT_EXTENSIONS)), help="Comma-separated extensions to include")
    args = parser.parse_args()

    root = Path(args.path).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"Directory not found: {root}")

    extensions = {item.strip().lower() if item.strip().startswith(".") else f".{item.strip().lower()}" for item in args.extensions.split(",") if item.strip()}
    totals = {"files": 0, "lines": 0, "code": 0, "comments": 0, "blank": 0, "words": 0}

    for path in root.rglob("*"):
        if any(part in DEFAULT_IGNORES for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in extensions:
            continue
        stats = count_file(path)
        totals["files"] += 1
        for key in ("lines", "code", "comments", "blank", "words"):
            totals[key] += stats[key]

    print(f"Files: {totals['files']}")
    print(f"Lines: {totals['lines']}")
    print(f"Code lines: {totals['code']}")
    print(f"Comment lines: {totals['comments']}")
    print(f"Blank lines: {totals['blank']}")
    print(f"Words: {totals['words']}")


if __name__ == "__main__":
    main()
