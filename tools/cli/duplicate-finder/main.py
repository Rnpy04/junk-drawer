"""
dup_finder - پیدا کردن فایل‌های تکراری
=====================================
فایل‌های تکراری رو بر اساس محتوا (هش) پیدا می‌کنه، نه فقط اسم.

به صورت پیش‌فرض فقط گزارش می‌ده و هیچی رو حذف نمی‌کنه.
برای حذف باید --delete بزنی و تایپ کنی «حذف».

نمونه استفاده:
    python main.py "C:/Users/asus/Downloads"
    python main.py . --min-kb 10
    python main.py . --by-name          # گروه‌بندی بر اساس نام (سریع‌تر)
    python main.py . --trash --delete   # انتقال نسخه‌های اضافه به سبد بازیافت
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
from collections import defaultdict
from pathlib import Path


def human(size: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size) < 1024.0:
            return f"{size:,.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024.0
    return f"{size:,.1f} PB"


def file_hash(path: Path, chunk: int = 1 << 20) -> str:
    """هش SHA-1 محتوای فایل (خواندن تکه‌تکه برای فایل‌های بزرگ)."""
    h = hashlib.sha1()
    with path.open("rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def partial_hash(path: Path, size: int) -> str:
    """هش سریع از ابتدا و انتهای فایل — برای مرحله پیش‌فیلتر."""
    h = hashlib.sha1()
    with path.open("rb") as f:
        h.update(f.read(65536))
        if size > 131072:
            f.seek(-65536, os.SEEK_END)
            h.update(f.read(65536))
    return h.hexdigest()


def send_to_trash(path: Path) -> bool:
    """انتقال فایل به سبد بازیافت سیستم (در غیر این صورت حذف معمولی)."""
    try:
        if sys.platform == "win32":
            import ctypes

            # SHFileOperationW با پرچم FOF_ALLOWUNDO => سبد بازیافت
            class SHFILEOPSTRUCTW(ctypes.Structure):
                _fields_ = [
                    ("hwnd", ctypes.c_void_p),
                    ("wFunc", ctypes.c_uint),
                    ("pFrom", ctypes.c_wchar_p),
                    ("pTo", ctypes.c_wchar_p),
                    ("fFlags", ctypes.c_ushort),
                    ("fAnyOperationsAborted", ctypes.c_bool),
                    ("hNameMappings", ctypes.c_void_p),
                    ("lpszProgressTitle", ctypes.c_wchar_p),
                ]

            FO_DELETE = 3
            FOF_ALLOWUNDO = 0x40
            FOF_NOCONFIRMATION = 0x10
            FOF_SILENT = 0x4

            op = SHFILEOPSTRUCTW()
            op.wFunc = FO_DELETE
            op.pFrom = str(path) + "\0\0"
            op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT
            result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
            return result == 0
        if sys.platform == "darwin":
            os.system(f'osascript -e \'tell app "Finder" to delete POSIX file "{path}"\' >/dev/null 2>&1')
            return not path.exists()
        trash = shutil.which("gio") or shutil.which("trash-put")
        if trash:
            os.system(f'"{trash}" "{path}" >/dev/null 2>&1')
            return not path.exists()
    except Exception:
        pass
    return False


def collect(root: Path, min_bytes: int, skip_hidden: bool) -> list[Path]:
    out: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, onerror=lambda e: None):
        if skip_hidden:
            dirnames[:] = [d for d in dirnames if not d.startswith((".", "$"))]
        for name in filenames:
            if skip_hidden and name.startswith("."):
                continue
            fp = Path(dirpath) / name
            try:
                if fp.is_symlink() or fp.stat().st_size < max(min_bytes, 1):
                    continue
            except (OSError, PermissionError):
                continue
            out.append(fp)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="پیدا کردن فایل‌های تکراری بر اساس محتوا")
    parser.add_argument("path", nargs="?", default=".", help="پوشه مورد بررسی")
    parser.add_argument("--min-kb", type=float, default=1.0, help="کوچک‌ترین حجم قابل بررسی به کیلوبایت (پیش‌فرض: 1)")
    parser.add_argument("--by-name", action="store_true", help="گروه‌بندی بر اساس نام فایل به‌جای محتوا")
    parser.add_argument("--include-hidden", action="store_true", help="شامل فایل‌های مخفی")
    parser.add_argument("--keep", choices=["first", "oldest", "newest", "shortest-path"], default="first",
                        help="کدام نسخه نگه داشته شود (پیش‌فرض: first)")
    parser.add_argument("--delete", action="store_true", help="حذف واقعی نسخه‌های اضافه (با تاییدیه)")
    parser.add_argument("--trash", action="store_true", help="به‌جای حذف، به سبد بازیافت منتقل کن")
    args = parser.parse_args()

    root = Path(args.path).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"پوشه پیدا نشد: {root}")

    min_bytes = int(args.min_kb * 1024)
    print(f"در حال بررسی: {root}")
    candidates = collect(root, min_bytes, not args.include_hidden)
    print(f"{len(candidates):,} فایل برای بررسی پیدا شد...\n")

    groups: dict[str, list[Path]] = defaultdict(list)

    if args.by_name:
        for fp in candidates:
            groups[fp.name.lower()].append(fp)
    else:
        # مرحله ۱: گروه‌بندی بر اساس حجم (فایل‌های با حجم متفاوت نمی‌توانند تکراری باشند)
        by_size: dict[int, list[Path]] = defaultdict(list)
        for fp in candidates:
            try:
                by_size[fp.stat().st_size].append(fp)
            except OSError:
                continue

        # مرحله ۲: هش سریع، سپس هش کامل
        for size, same_size in by_size.items():
            if len(same_size) < 2:
                continue
            quick: dict[str, list[Path]] = defaultdict(list)
            for fp in same_size:
                try:
                    quick[partial_hash(fp, size)].append(fp)
                except OSError:
                    continue
            for bucket in quick.values():
                if len(bucket) < 2:
                    continue
                for fp in bucket:
                    try:
                        groups[file_hash(fp)].append(fp)
                    except OSError:
                        continue

    dups = {k: v for k, v in groups.items() if len(v) > 1}
    if not dups:
        print("هیچ فایل تکراری‌ای پیدا نشد.")
        return

    def sort_key(p: Path):
        try:
            return p.stat().st_mtime
        except OSError:
            return 0.0

    kept: list[Path] = []
    removed: list[Path] = []
    wasted = 0

    print("=" * 70)
    for idx, (key, members) in enumerate(sorted(dups.items(), key=lambda x: -len(x[1])), 1):
        if args.keep == "oldest":
            members.sort(key=sort_key)
        elif args.keep == "newest":
            members.sort(key=sort_key, reverse=True)
        elif args.keep == "shortest-path":
            members.sort(key=lambda p: len(str(p)))

        try:
            size = members[0].stat().st_size
        except OSError:
            size = 0

        wasted += size * (len(members) - 1)
        print(f"\n[{idx}] {len(members)} نسخه — هر کدام {human(size)} — قابل آزادسازی {human(size * (len(members) - 1))}")
        print(f"    نگه‌داشته می‌شود: {members[0]}")
        for extra in members[1:]:
            print(f"    اضافه:          {extra}")

        kept.append(members[0])
        removed.extend(members[1:])

    print("\n" + "=" * 70)
    print(f"  {len(dups)} گروه تکراری")
    print(f"  {len(removed)} فایل اضافه")
    print(f"  فضای قابل آزادسازی: {human(wasted)}")
    print("=" * 70)

    if not args.delete:
        print("\nحالت گزارش (هیچ فایلی تغییر نکرد).")
        print("برای حذف: --delete و برای انتقال به سبد بازیافت: --delete --trash")
        return

    print(f"\n!! قرار است {len(removed)} فایل حذف شود.")
    answer = input("برای تایید عبارت «حذف» را تایپ کن: ").strip()
    if answer != "حذف":
        print("لغو شد. هیچ فایلی حذف نشد.")
        return

    ok = 0
    for fp in removed:
        try:
            if args.trash:
                if send_to_trash(fp):
                    ok += 1
                    continue
            fp.unlink()
            ok += 1
        except OSError as e:
            print(f"  خطا در حذف {fp}: {e}")

    verb = "منتقل به سبد بازیافت" if args.trash else "حذف"
    print(f"\n{ok} فایل {verb} شد. حدود {human(wasted)} فضا آزاد شد.")


if __name__ == "__main__":
    main()
