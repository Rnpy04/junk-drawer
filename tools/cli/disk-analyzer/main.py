"""
disk_analyzer - تحلیلگر فضای دیسک
==================================
پوشه‌ها و فایل‌های بزرگ رو پیدا می‌کنه تا بفهمی فضا کجا داره هدر می‌ره.

نمونه استفاده:
    python main.py "C:/Users/asus/Downloads"
    python main.py . --top 20
    python main.py . --min-mb 50
    python main.py . --files          # فقط فایل‌های بزرگ، بدون خلاصه پوشه‌ها
    python main.py . --ext .py .mp4   # آمار بر اساس پسوند
"""

from __future__ import annotations

import argparse
import os
from collections import defaultdict
from pathlib import Path


def human(size: float) -> str:
    """تبدیل بایت به رشته خوانا."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size) < 1024.0:
            return f"{size:,.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024.0
    return f"{size:,.1f} PB"


def scan(root: Path, skip_hidden: bool = True) -> tuple[list[tuple[Path, int]], dict[Path, int], dict[str, int]]:
    """پیمایش درخت پوشه‌ها و جمع‌آوری حجم‌ها."""
    files: list[tuple[Path, int]] = []
    dir_sizes: dict[Path, int] = defaultdict(int)
    ext_sizes: dict[str, int] = defaultdict(int)

    for dirpath, dirnames, filenames in os.walk(root, onerror=lambda e: None):
        current = Path(dirpath)
        if skip_hidden:
            dirnames[:] = [d for d in dirnames if not d.startswith((".", "$"))]

        for name in filenames:
            fp = current / name
            if skip_hidden and name.startswith("."):
                continue
            try:
                size = fp.stat().st_size
            except (OSError, PermissionError):
                continue

            files.append((fp, size))
            ext_sizes[fp.suffix.lower() or "(بدون پسوند)"] += size

            # حجم فایل رو به همه پوشه‌های والد اضافه کن
            parent = current
            while True:
                dir_sizes[parent] += size
                if parent == root or parent.parent == parent:
                    break
                parent = parent.parent

    return files, dir_sizes, ext_sizes


def main() -> None:
    parser = argparse.ArgumentParser(
        description="تحلیلگر فضای دیسک — پیدا کردن فایل‌ها و پوشه‌های بزرگ",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("path", nargs="?", default=".", help="مسیر پوشه مورد بررسی (پیش‌فرض: پوشه جاری)")
    parser.add_argument("--top", type=int, default=15, help="چند مورد برتر نمایش داده شود (پیش‌فرض: 15)")
    parser.add_argument("--min-mb", type=float, default=0.0, help="فقط موارد بزرگ‌تر از این حجم به مگابایت")
    parser.add_argument("--files", action="store_true", help="فقط فایل‌های بزرگ را نشان بده")
    parser.add_argument("--include-hidden", action="store_true", help="فایل و پوشه‌های مخفی را هم بشمار")
    parser.add_argument("--ext", nargs="*", help="فقط همین پسوندها را در آمار پسوند لحاظ کن")
    args = parser.parse_args()

    root = Path(args.path).expanduser().resolve()
    if not root.exists():
        raise SystemExit(f"مسیر پیدا نشد: {root}")
    if not root.is_dir():
        raise SystemExit(f"مسیر یک پوشه نیست: {root}")

    print(f"در حال بررسی: {root}")
    if not args.include_hidden:
        print("(فایل‌ها و پوشه‌های مخفی نادیده گرفته می‌شوند)\n")

    files, dir_sizes, ext_sizes = scan(root, skip_hidden=not args.include_hidden)

    if not files:
        print("هیچ فایلی پیدا نشد.")
        return

    total = sum(s for _, s in files)
    threshold = args.min_mb * 1024 * 1024

    print("=" * 62)
    print(f"  تعداد فایل‌ها : {len(files):,}")
    print(f"  حجم کل       : {human(total)}")
    print("=" * 62)

    big_files = sorted(files, key=lambda x: x[1], reverse=True)
    if threshold:
        big_files = [f for f in big_files if f[1] >= threshold]

    print(f"\n--- {args.top} فایل بزرگ‌تر ---")
    for fp, size in big_files[: args.top]:
        try:
            rel = fp.relative_to(root)
        except ValueError:
            rel = fp
        bar = "#" * min(30, max(1, int(size / total * 60)))
        print(f"{human(size):>12}  {bar:<30}  {rel}")

    if not args.files:
        print(f"\n--- {args.top} پوشه بزرگ‌تر ---")
        sorted_dirs = sorted(dir_sizes.items(), key=lambda x: x[1], reverse=True)
        for dp, size in sorted_dirs[: args.top]:
            if dp == root:
                continue
            try:
                rel = dp.relative_to(root) or Path(".")
            except ValueError:
                rel = dp
            count = sum(1 for f, _ in files if dp in f.parents)
            print(f"{human(size):>12}  ({count:>5} فایل)  {rel}/")

    print(f"\n--- آمار بر اساس پسوند ---")
    ext_items = ext_sizes.items()
    if args.ext:
        wanted = {e if e.startswith(".") else f".{e}" for e in (x.lower() for x in args.ext)}
        ext_items = [(k, v) for k, v in ext_items if k in wanted]

    for ext, size in sorted(ext_items, key=lambda x: x[1], reverse=True)[: args.top]:
        pct = size / total * 100
        print(f"{human(size):>12}  {pct:>5.1f}%  {ext}")


if __name__ == "__main__":
    main()
