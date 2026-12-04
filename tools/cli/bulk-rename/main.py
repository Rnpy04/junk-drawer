"""
bulk_rename - تغییر نام گروهی فایل‌ها
=====================================
تغییر نام گروهی با پیش‌نمایش کامل. به صورت پیش‌فرض فقط نشان می‌دهد چه اتفاقی می‌افتد.

نمونه‌ها:
    python main.py "C:/pics" --pattern "*.jpg" --prefix "trip_"
    python main.py . --pattern "*.png" --suffix "_final"
    python main.py . --pattern "*.txt" --find " " --replace "-"
    python main.py . --pattern "*.jpg" --lower
    python main.py . --pattern "*.jpg" --numbered --start 1 --digits 3
    python main.py . --pattern "*.jpeg" --ext jpg
    python main.py . --pattern "*.jpg" --apply --dry-run

برای اجرای واقعی: --apply
"""

from __future__ import annotations

import argparse
import fnmatch
import os
import re
import sys
from pathlib import Path

INVALID = set('<>:"/\\|?*')


def sanitize(name: str) -> str:
    """حذف کاراکترهای غیرمجاز نام فایل در ویندوز."""
    return "".join(c for c in name if c not in INVALID and ord(c) >= 32).strip(" .")


def build_new_name(path: Path, args, index: int) -> str:
    stem, ext = path.stem, path.suffix

    if args.ext:
        ext = "." + args.ext.lstrip(".")

    if args.find:
        flags = 0 if args.case_sensitive else re.IGNORECASE
        stem = re.sub(re.escape(args.find) if not args.regex else args.find,
                      args.replace if args.replace is not None else "",
                      stem, flags=flags)

    if args.regex:
        stem = re.sub(args.regex, args.replace or "", stem)

    if args.prefix:
        stem = f"{args.prefix}{stem}"
    if args.suffix:
        stem = f"{stem}{args.suffix}"

    if args.lower:
        stem = stem.lower()
    elif args.upper:
        stem = stem.upper()

    if args.title:
        stem = stem.replace("_", " ").replace("-", " ").title().replace(" ", "_")

    if args.numbered:
        stem = f"{args.numbered}{index:0{args.digits}d}"

    return sanitize(stem) + ext


def main() -> None:
    parser = argparse.ArgumentParser(description="تغییر نام گروهی فایل‌ها با پیش‌نمایش")
    parser.add_argument("path", nargs="?", default=".", help="پوشه مورد بررسی")
    parser.add_argument("--pattern", default="*", help='الگوی فایل، مثلا "*.jpg" (پیش‌فرض: *)')
    parser.add_argument("--prefix", default="", help="متن اضافه‌شونده به ابتدای نام")
    parser.add_argument("--suffix", default="", help="متن اضافه‌شونده به انتهای نام")
    parser.add_argument("--find", help="متن مورد جستجو در نام")
    parser.add_argument("--replace", default="", help="متن جایگزین")
    parser.add_argument("--regex", help="الگوی regex برای جایگزینی (جایگزین --find)")
    parser.add_argument("--ext", help='تغییر پسوند، مثلا "jpg"')
    parser.add_argument("--lower", action="store_true", help="تبدیل نام به حروف کوچک")
    parser.add_argument("--upper", action="store_true", help="تبدیل نام به حروف بزرگ")
    parser.add_argument("--title", action="store_true", help="تبدیل به Title Case با _")
    parser.add_argument("--numbered", metavar="BASE", help='شماره‌گذاری با این پیشوند، مثلا "img_"')
    parser.add_argument("--start", type=int, default=1, help="شماره شروع (پیش‌فرض: 1)")
    parser.add_argument("--digits", type=int, default=3, help="تعداد ارقام شماره (پیش‌فرض: 3)")
    parser.add_argument("--case-sensitive", action="store_true", help="حساس به بزرگی/کوچکی در --find")
    parser.add_argument("--recursive", action="store_true", help="شامل زیرپوشه‌ها")
    parser.add_argument("--apply", action="store_true", help="اجرای واقعی (بدون این فقط پیش‌نمایش)")
    parser.add_argument("--dry-run", action="store_true", help="فقط نمایش، حتی اگر --apply داده شده باشد")
    args = parser.parse_args()

    root = Path(args.path).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"پوشه پیدا نشد: {root}")

    if args.recursive:
        candidates = (p for p in root.rglob("*") if p.is_file())
    else:
        # توجه: glob("*") پوشه‌های مخفی (مثل .venv) را رد می‌کند، پس فقط از آن استفاده نمی‌کنیم
        candidates = (p for p in root.iterdir() if p.is_file())

    files = sorted(p for p in candidates if fnmatch.fnmatch(p.name, args.pattern))

    if not files:
        print(f"هیچ فایلی با الگوی «{args.pattern}» پیدا نشد.")
        return

    plan: list[tuple[Path, Path]] = []
    for i, fp in enumerate(files):
        new_name = build_new_name(fp, args, args.start + i)
        target = fp.with_name(new_name)
        if target != fp:
            plan.append((fp, target))

    if not plan:
        print(f"{len(files)} فایل بررسی شد؛ هیچ تغییری لازم نبود.")
        return

    print(f"{len(files)} فایل بررسی شد، {len(plan)} مورد تغییر می‌کند:\n")
    for old, new in plan[:200]:
        rel_old = old.relative_to(root)
        rel_new = new.relative_to(root)
        print(f"  {rel_old}")
        print(f"    -> {rel_new}")
    if len(plan) > 200:
        print(f"  ... و {len(plan) - 200} مورد دیگر")

    # بررسی تداخل: نام جدید نباید روی فایل موجود بنشیند
    existing = {p.resolve() for p in root.rglob("*") if p.is_file()}
    sources = {o.resolve() for o, _ in plan}
    clashes = [n for _, n in plan if n.resolve() in existing and n.resolve() not in sources]
    if clashes:
        print(f"\n!! {len(clashes)} نام جدید از قبل وجود دارد. با --apply ممکن است بازنویسی شود:")
        for c in clashes[:10]:
            print(f"   {c}")

    if not args.apply or args.dry_run:
        print("\nحالت پیش‌نمایش — هیچ فایلی تغییر نکرد.")
        print("برای اجرا: --apply  (و اگر ترتیب مهم است اول امتحان کن)")
        return

    print(f"\nدر حال اجرا روی {len(plan)} فایل...")
    # دو مرحله‌ای: اول به نام موقت، تا تداخل نام‌ها مشکلی ایجاد نکند
    temp_pairs: list[tuple[Path, Path]] = []
    ok_temp = 0
    for old, new in plan:
        tmp = old.with_name(f"__bulk_tmp_{os.getpid()}_{ok_temp}__{old.suffix}")
        try:
            old.rename(tmp)
            temp_pairs.append((tmp, new))
            ok_temp += 1
        except OSError as e:
            print(f"  خطا: {old} -> {e}")

    done = 0
    for tmp, new in temp_pairs:
        try:
            if new.exists() and new.resolve() not in sources:
                print(f"  ! پرش (نام تکراری): {new.name}")
                tmp.rename(new.with_name(f"__conflict_{tmp.name}"))
                continue
            tmp.rename(new)
            done += 1
        except OSError as e:
            print(f"  خطا: {new} -> {e}")
            try:
                tmp.rename(tmp.with_name(f"__failed_{tmp.name}"))
            except OSError:
                pass

    print(f"\n{done} فایل با موفقیت تغییر نام یافت.")


if __name__ == "__main__":
    main()
