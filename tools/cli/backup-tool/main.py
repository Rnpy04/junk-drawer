"""
backup_tool - بکاپ نسخه‌دار با زیپ
==================================
از یک پوشه بکاپ زیپ‌شده می‌سازه، نسخه‌های قدیمی رو نگه می‌داره و می‌تونه لیست کنه یا بازیابی کنه.

نمونه‌ها:
    python main.py backup "D:/projects/myapp" --dest "D:/backups"
    python main.py backup "D:/projects/myapp" --dest "D:/backups" --keep 5 --exclude .venv __pycache__
    python main.py list   --dest "D:/backups"
    python main.py restore --dest "D:/backups" --file myapp_20260923_120000.zip --to "D:/restore_here"
    python main.py verify --dest "D:/backups" --file myapp_20260923_120000.zip
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import zipfile
from datetime import datetime
from pathlib import Path

CHUNK = 1 << 20


def human(size: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size) < 1024.0:
            return f"{size:,.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024.0
    return f"{size:,.1f} PB"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def load_manifest(dest: Path) -> dict:
    mf = dest / "manifest.json"
    if mf.exists():
        try:
            return json.loads(mf.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def save_manifest(dest: Path, data: dict) -> None:
    (dest / "manifest.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def is_excluded(rel: Path, patterns: tuple[str, ...]) -> bool:
    parts = set(rel.parts) | {rel.name}
    return any(p in parts for p in patterns)


def cmd_backup(args) -> None:
    src = Path(args.source).expanduser().resolve()
    dest = Path(args.dest).expanduser().resolve()

    if not src.is_dir():
        raise SystemExit(f"پوشه مبدأ پیدا نشد: {src}")
    dest.mkdir(parents=True, exist_ok=True)

    name = args.name or src.name
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = dest / f"{name}_{stamp}.zip"

    exclude = tuple(args.exclude or ())
    print(f"مبدأ  : {src}")
    print(f"مقصد  : {out}")
    if exclude:
        print(f"حذف‌شده: {', '.join(exclude)}")
    print()

    count = 0
    total = 0
    skipped = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=args.compress) as zf:
        for dirpath, dirnames, filenames in os.walk(src, onerror=lambda e: None):
            current = Path(dirpath)
            if exclude:
                dirnames[:] = [d for d in dirnames if not is_excluded(current / d, exclude)]
            for fname in filenames:
                fp = current / fname
                rel = fp.relative_to(src)
                if exclude and is_excluded(rel, exclude):
                    skipped += 1
                    continue
                try:
                    if fp.is_symlink() or not fp.is_file():
                        continue
                    zf.write(fp, rel.as_posix())
                    size = fp.stat().st_size
                    count += 1
                    total += size
                    if count % 200 == 0:
                        print(f"  {count} فایل...", end="\r")
                except (OSError, PermissionError) as e:
                    print(f"  رد شد {rel}: {e}")

    print(f"  {count} فایل ({human(total)}) فشرده شد" + (f" — {skipped} فایل مستثنا" if skipped else ""))

    digest = sha256_file(out)
    size = out.stat().st_size
    print(f"  حجم زیپ: {human(size)}")
    print(f"  SHA-256: {digest}")

    manifest = load_manifest(dest)
    manifest[out.name] = {
        "created": datetime.now().isoformat(timespec="seconds"),
        "source": str(src),
        "files": count,
        "raw_bytes": total,
        "zip_bytes": size,
        "sha256": digest,
    }
    save_manifest(dest, manifest)
    print("\nبکاپ ساخته شد.")

    if args.keep > 0:
        versions = sorted(dest.glob(f"{name}_*.zip"))
        if len(versions) > args.keep:
            old = versions[: len(versions) - args.keep]
            print(f"\nحذف {len(old)} نسخه قدیمی (نگه‌داشتن {args.keep} نسخه آخر):")
            for f in old:
                print(f"  {f.name}")
                f.unlink(missing_ok=True)
                manifest.pop(f.name, None)
            save_manifest(dest, manifest)


def cmd_list(args) -> None:
    dest = Path(args.dest).expanduser().resolve()
    if not dest.is_dir():
        raise SystemExit(f"پوشه بکاپ پیدا نشد: {dest}")
    zips = sorted(dest.glob("*.zip"))
    if not zips:
        print("هیچ بکاپی پیدا نشد.")
        return
    manifest = load_manifest(dest)
    print(f"{'نام':<40} {'تاریخ':<20} {'حجم':>10} {'فایل':>7}")
    print("-" * 82)
    for z in zips:
        meta = manifest.get(z.name, {})
        created = meta.get("created", datetime.fromtimestamp(z.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"))
        files = meta.get("files", "-")
        print(f"{z.name:<40} {created[:19]:<20} {human(z.stat().st_size):>10} {str(files):>7}")
    print(f"\nمجموع: {len(zips)} بکاپ — {human(sum(z.stat().st_size for z in zips))}")


def cmd_verify(args) -> None:
    dest = Path(args.dest).expanduser().resolve()
    target = dest / args.file
    if not target.exists():
        raise SystemExit(f"فایل پیدا نشد: {target}")

    print(f"بررسی: {target.name}")
    if not zipfile.is_zipfile(target):
        raise SystemExit("فایل یک زیپ سالم نیست!")

    bad = []
    with zipfile.ZipFile(target) as zf:
        broken = zf.testzip()
        if broken:
            bad.append(broken)
        count = len(zf.namelist())
        unpacked = sum(i.file_size for i in zf.infolist())

    meta = load_manifest(dest).get(target.name, {})
    digest = sha256_file(target)
    print(f"  تعداد ورودی : {count:,}")
    print(f"  حجم باز‌شده : {human(unpacked)}")
    print(f"  SHA-256     : {digest}")
    if meta.get("sha256"):
        match = "مطابق" if meta["sha256"] == digest else "!! نامطابق — فایل تغییر کرده"
        print(f"  مقایسه هش   : {match}")

    if broken:
        print(f"  !! {len(bad)} ورودی خراب پیدا شد")
    else:
        print("  وضعیت: سالم")


def cmd_restore(args) -> None:
    dest = Path(args.dest).expanduser().resolve()
    target = dest / args.file
    if not target.exists():
        raise SystemExit(f"فایل پیدا نشد: {target}")
    out = Path(args.to).expanduser().resolve()

    print(f"زیپ    : {target.name}")
    print(f"مقصد   : {out}")

    if out.exists() and any(out.iterdir()) and not args.force:
        print("\n!! پوشه مقصد خالی نیست.")
        if input("ادامه می‌دهی؟ (بله/خیر): ").strip().lower() not in ("بله", "yes", "y", "ب"):
            print("لغو شد.")
            return

    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target) as zf:
        if args.only:
            members = [n for n in zf.namelist() if args.only.lower() in n.lower()]
            zf.extractall(out, members=members)
            print(f"  {len(members)} فایل استخراج شد")
        else:
            zf.extractall(out)
            print(f"  {len(zf.namelist())} فایل استخراج شد")
    print("\nبازیابی کامل شد.")


def main() -> None:
    parser = argparse.ArgumentParser(description="بکاپ نسخه‌دار با زیپ و بازیابی")
    sub = parser.add_subparsers(dest="command", required=True)

    p_backup = sub.add_parser("backup", help="ساخت بکاپ جدید")
    p_backup.add_argument("source", help="پوشه مبدأ")
    p_backup.add_argument("--dest", required=True, help="پوشه مقصد بکاپ")
    p_backup.add_argument("--name", help="نام پایه بکاپ (پیش‌فرض: نام پوشه مبدأ)")
    p_backup.add_argument("--keep", type=int, default=0, help="چند نسخه آخر نگه داشته شود (0 = همه)")
    p_backup.add_argument("--exclude", nargs="*", help="نام پوشه/فایل‌هایی که نادیده گرفته شوند")
    p_backup.add_argument("--compress", type=int, default=6, choices=range(1, 10), help="سطح فشرده‌سازی 1-9")
    p_backup.set_defaults(func=cmd_backup)

    p_list = sub.add_parser("list", help="لیست بکاپ‌ها")
    p_list.add_argument("--dest", required=True, help="پوشه بکاپ")
    p_list.set_defaults(func=cmd_list)

    p_verify = sub.add_parser("verify", help="بررسی سلامت بکاپ")
    p_verify.add_argument("--dest", required=True)
    p_verify.add_argument("--file", required=True, help="نام فایل زیپ")
    p_verify.set_defaults(func=cmd_verify)

    p_restore = sub.add_parser("restore", help="بازیابی بکاپ")
    p_restore.add_argument("--dest", required=True)
    p_restore.add_argument("--file", required=True)
    p_restore.add_argument("--to", required=True, help="پوشه مقصد بازیابی")
    p_restore.add_argument("--only", help="فقط فایل‌هایی که این متن در مسیرشان هست")
    p_restore.add_argument("--force", action="store_true", help="بدون پرسیدن، روی مقصد غیرخالی بنویس")
    p_restore.set_defaults(func=cmd_restore)

    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\nلغو شد.")
        sys.exit(130)


if __name__ == "__main__":
    main()
