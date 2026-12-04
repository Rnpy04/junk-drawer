"""
file_convert - تبدیل فرمت فایل‌ها
================================
تبدیل بین فرمت‌های رایج، همه در یک ابزار.

پشتیبانی:
    تصویر  : png jpg jpeg webp bmp gif tiff ico  (نیاز به Pillow)
    متن    : txt md csv json tsv html xml yaml
    داده   : csv <-> json <-> tsv <-> xlsx (xlsx نیاز به openpyxl)
    سند    : pdf به متن/تصویر، تصویر به pdf (نیاز به pillow/pdf2image)

نمونه‌ها:
    python main.py convert photo.png --to webp
    python main.py convert photo.png --to jpg --quality 90 --width 800
    python main.py convert data.csv --to json
    python main.py convert data.json --to xlsx --out report.xlsx
    python main.py batch ./pics --to webp --quality 85
    python main.py images ./pics --to pdf --out album.pdf
    python main.py info photo.png
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

IMAGE_EXT = {"png", "jpg", "jpeg", "webp", "bmp", "gif", "tiff", "tif", "ico", "heic"}
DATA_EXT = {"csv", "json", "tsv", "xlsx", "xlsm"}
TEXT_EXT = {"txt", "md", "html", "htm", "xml", "yaml", "yml", "log", "ini", "cfg", "rst"}


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if abs(n) < 1024:
            return f"{n:,.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024
    return f"{n:,.1f} TB"


def need(module: str, package: str | None = None):
    """import پویا با پیام راهنمای نصب. مسیر تودرتو (مثل PIL.Image) هم پشتیبانی می‌شود."""
    import importlib

    try:
        if "." in module:
            return importlib.import_module(module)
        return importlib.import_module(module)
    except ImportError:
        raise SystemExit(
            f"این قابلیت به کتابخانه «{package or module}» نیاز دارد.\n"
            f"نصب: pip install {package or module}"
        )


# ---------------------------------------------------------------- images
def convert_image(src: Path, out: Path, args) -> None:
    Image = need("PIL.Image", "Pillow")

    with Image.open(src) as im:
        if args.width or args.height:
            w = args.width or round(im.width * (args.height / im.height))
            h = args.height or round(im.height * (args.width / im.width))
            im = im.resize((w, h), Image.LANCZOS)

        fmt = out.suffix.lstrip(".").upper().replace("JPG", "JPEG").replace("TIF", "TIFF")

        save_kwargs: dict = {}
        if fmt == "JPEG":
            if im.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", im.size, (255, 255, 255))
                if im.mode == "P":
                    im = im.convert("RGBA")
                background.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
                im = background
            save_kwargs.update(quality=args.quality, optimize=True, progressive=True)
        elif fmt == "WEBP":
            save_kwargs.update(quality=args.quality, method=6)
        elif fmt == "PNG":
            save_kwargs.update(optimize=True, compress_level=9)

        if fmt in ("GIF", "JPEG", "PNG") and not args.strip_meta:
            pass
        im.save(out, fmt, **save_kwargs)

    before, after = src.stat().st_size, out.stat().st_size
    saved = (1 - after / before) * 100 if before else 0
    note = f"  ({saved:+.0f}% حجم)" if abs(saved) > 1 else ""
    print(f"  {src.name}  ->  {out.name}   {human(before)} -> {human(after)}{note}")


def convert_images_to_pdf(files: list[Path], out: Path) -> None:
    Image = need("PIL.Image", "Pillow")
    pages = []
    for f in files:
        with Image.open(f) as im:
            pages.append(im.convert("RGB"))
    if not pages:
        raise SystemExit("تصویری پیدا نشد.")
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:], resolution=100)
    print(f"  {len(pages)} تصویر در {out.name} ذخیره شد ({human(out.stat().st_size)})")


def image_info(src: Path) -> None:
    Image = need("PIL.Image", "Pillow")
    with Image.open(src) as im:
        print(f"  فایل      : {src.name}")
        print(f"  ابعاد     : {im.width} x {im.height}")
        print(f"  حالت رنگ  : {im.mode}")
        print(f"  فرمت      : {im.format}")
        frames = getattr(im, "n_frames", 1)
        if frames > 1:
            print(f"  فریم‌ها    : {frames}")
        print(f"  حجم       : {human(src.stat().st_size)}")
        dpi = im.info.get("dpi")
        if dpi:
            print(f"  DPI       : {dpi[0]:.0f} x {dpi[1]:.0f}")
        exif = im.getexif()
        if exif:
            print(f"  فراداده   : {len(exif)} کلید EXIF" + (" (شامل GPS)" if any(k in exif for k in (34853,)) else ""))


# ---------------------------------------------------------------- data
def read_data(path: Path) -> tuple[list[str], list[dict]]:
    ext = path.suffix.lstrip(".").lower()
    if ext == "json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            if all(isinstance(v, list) for v in data.values()) and data:
                keys = list(data)
                length = len(data[keys[0]])
                return keys, [dict(zip(keys, vals)) for vals in zip(*(data[k] for k in keys))]
            return list(data.keys()), [data]
        if isinstance(data, list):
            fields: list[str] = []
            for row in data:
                if isinstance(row, dict):
                    for k in row:
                        if k not in fields:
                            fields.append(k)
            return fields, [r if isinstance(r, dict) else {"value": r} for r in data]
        raise SystemExit("ساختار JSON پشتیبانی نمی‌شود.")

    if ext in ("xlsx", "xlsm"):
        openpyxl = need("openpyxl")
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        wb.close()
        if not rows:
            return [], []
        header = [str(h) if h is not None else f"col{i}" for i, h in enumerate(rows[0])]
        return header, [dict(zip(header, r)) for r in rows[1:]]

    # CSV / TSV
    delim = "\t" if ext == "tsv" else None
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    if delim is None:
        try:
            delim = csv.Sniffer().sniff(raw[:8192], delimiters=",;\t|").delimiter
        except csv.Error:
            delim = ","
    rows = list(csv.DictReader(io.StringIO(raw), delimiter=delim))
    return (list(rows[0].keys()) if rows else []), rows


def write_data(header: list[str], rows: list[dict], out: Path, indent: int = 2) -> None:
    ext = out.suffix.lstrip(".").lower()
    out.parent.mkdir(parents=True, exist_ok=True)

    if ext == "json":
        out.write_text(json.dumps(rows, ensure_ascii=False, indent=indent), encoding="utf-8")

    elif ext in ("xlsx", "xlsm"):
        openpyxl = need("openpyxl")
        from openpyxl.styles import Alignment, Font, PatternFill
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "data"
        ws.append(header)
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="4472C4")
            cell.alignment = Alignment(horizontal="center")
        for row in rows:
            ws.append([row.get(c, "") for c in header])
        for i, col in enumerate(header, 1):
            width = max(len(str(col)), *(len(str(r.get(col, ""))) for r in rows[:200])) if rows else len(str(col))
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = min(45, width + 3)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        wb.save(out)

    else:
        delim = "\t" if ext == "tsv" else ","
        with out.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=header, delimiter=delim, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    print(f"  {len(rows)} رکورد در {out.name} ذخیره شد ({human(out.stat().st_size)})")


# ---------------------------------------------------------------- text
def convert_text(src: Path, out: Path) -> None:
    text = src.read_text(encoding="utf-8", errors="replace")
    ext = out.suffix.lstrip(".").lower()

    if ext in ("html", "htm"):
        import html as html_mod
        body = html_mod.escape(text)
        out.write_text(
            "<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\">"
            f"<title>{src.name}</title></head>\n<body><pre>{body}</pre></body></html>\n",
            encoding="utf-8")
    elif ext == "json":
        try:
            out.write_text(json.dumps(json.loads(text), ensure_ascii=False, indent=2), encoding="utf-8")
        except json.JSONDecodeError:
            out.write_text(json.dumps(text, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        out.write_text(text, encoding="utf-8")

    print(f"  {src.name} -> {out.name}  ({human(out.stat().st_size)})")


def pdf_to_text(src: Path, out: Path | None) -> None:
    text = ""
    try:
        pypdf = need("pypdf", "pypdf")
        reader = pypdf.PdfReader(src)
        for i, page in enumerate(reader.pages, 1):
            text += f"\n--- صفحه {i} ---\n" + (page.extract_text() or "")
    except SystemExit:
        try:
            fitz = need("fitz", "PyMuPDF")
            doc = fitz.open(src)
            for i, page in enumerate(doc, 1):
                text += f"\n--- صفحه {i} ---\n" + page.get_text()
            doc.close()
        except SystemExit:
            raise SystemExit("برای خواندن PDF یکی از این‌ها را نصب کن:\n  pip install pypdf\n  pip install PyMuPDF")

    if out:
        out.write_text(text, encoding="utf-8")
        print(f"  متن استخراج شد در {out.name} ({len(text):,} کاراکتر)")
    else:
        print(text)


# ---------------------------------------------------------------- commands
def dest_path(src: Path, args) -> Path:
    if args.out:
        return Path(args.out).expanduser().resolve()
    name = args.name or src.stem
    return src.with_name(f"{name}.{args.to.lstrip('.').lower()}")


def cmd_convert(args) -> None:
    src = Path(args.file).expanduser().resolve()
    if not src.exists():
        raise SystemExit(f"فایل پیدا نشد: {src}")

    from_ext = src.suffix.lstrip(".").lower()
    to = args.to.lstrip(".").lower()
    out = dest_path(src, args)

    if src.resolve() == out.resolve():
        raise SystemExit("مسیر خروجی با ورودی یکی است — نام دیگری بده.")
    out.parent.mkdir(parents=True, exist_ok=True)

    print(f"تبدیل {src.name} -> {out.name}\n")

    if from_ext in IMAGE_EXT and to in IMAGE_EXT:
        convert_image(src, out, args)

    elif from_ext in IMAGE_EXT and to == "pdf":
        convert_images_to_pdf([src], out)

    elif from_ext == "pdf" and to in ("txt", "md"):
        pdf_to_text(src, out)

    elif from_ext in DATA_EXT and to in DATA_EXT:
        if from_ext in ("xlsx", "xlsm") or to in ("xlsx", "xlsm"):
            need("openpyxl")
        header, rows = read_data(src)
        write_data(header, rows, out, args.indent)

    elif from_ext in TEXT_EXT and to in TEXT_EXT | DATA_EXT:
        if to in DATA_EXT:
            header, rows = read_data(src)
            write_data(header, rows, out, args.indent)
        else:
            convert_text(src, out)

    else:
        raise SystemExit(
            f"تبدیل «{from_ext}» به «{to}» پشتیبانی نمی‌شود.\n"
            f"فرمت‌های پشتیبانی‌شده: تصویر {sorted(IMAGE_EXT)}, داده {sorted(DATA_EXT)}, "
            f"متن {sorted(TEXT_EXT)}"
        )


def cmd_batch(args) -> None:
    root = Path(args.directory).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"پوشه پیدا نشد: {root}")

    to = args.to.lstrip(".").lower()
    exts = set(args.from_ext.split(",")) if args.from_ext else (IMAGE_EXT if to in IMAGE_EXT | {"pdf"} else DATA_EXT)
    files = [p for p in root.rglob(f"*.{args.from_ext}") if p.is_file()] if args.from_ext else \
            [p for p in root.rglob("*") if p.is_file() and p.suffix.lstrip(".").lower() in exts]

    files = [f for f in files if f.suffix.lstrip(".").lower() != to]
    if not files:
        raise SystemExit("فایل مناسبی پیدا نشد.")

    outdir = Path(args.outdir).expanduser().resolve() if args.outdir else root / f"converted_{to}"
    outdir.mkdir(parents=True, exist_ok=True)

    print(f"تبدیل {len(files)} فایل به {to} در {outdir}\n")
    done = failed = 0
    for f in files:
        target = outdir / f"{f.stem}.{to}"
        try:
            sub = argparse.Namespace(**vars(args))
            sub.file = str(f)
            sub.out = str(target)
            sub.name = None
            if to in IMAGE_EXT:
                convert_image(f, target, sub)
            elif to in DATA_EXT:
                header, rows = read_data(f)
                write_data(header, rows, target, 2)
            else:
                convert_text(f, target)
            done += 1
        except SystemExit as e:
            print(f"  رد شد {f.name}: {e}")
            failed += 1
        except Exception as e:
            print(f"  خطا در {f.name}: {type(e).__name__}: {e}")
            failed += 1

    print(f"\n{done} فایل تبدیل شد" + (f" — {failed} ناموفق" if failed else ""))


def cmd_images_pdf(args) -> None:
    root = Path(args.directory).expanduser().resolve()
    files = sorted(
        (p for p in root.iterdir() if p.is_file() and p.suffix.lstrip(".").lower() in IMAGE_EXT),
        key=lambda p: p.name,
    )
    if not files:
        raise SystemExit("تصویری در این پوشه نیست.")

    out = Path(args.out).expanduser().resolve() if args.out else root / "album.pdf"
    print(f"{len(files)} تصویر به ترتیب نام:\n")
    for f in files:
        print(f"  {f.name}")
    print()
    convert_images_to_pdf(files, out)


def cmd_info(args) -> None:
    src = Path(args.file).expanduser().resolve()
    if not src.exists():
        raise SystemExit(f"فایل پیدا نشد: {src}")

    ext = src.suffix.lstrip(".").lower()
    print(f"اطلاعات {src.name}\n{'=' * 48}")
    print(f"  مسیر   : {src}")
    print(f"  حجم    : {human(src.stat().st_size)}")
    import datetime
    print(f"  تغییر  : {datetime.datetime.fromtimestamp(src.stat().st_mtime):%Y-%m-%d %H:%M}")

    if ext in IMAGE_EXT:
        try:
            image_info(src)
        except SystemExit as e:
            print(f"  {e}")
    elif ext in DATA_EXT:
        header, rows = read_data(src)
        print(f"  ستون‌ها : {len(header)}")
        print(f"  ردیف‌ها : {len(rows):,}")
        print(f"  نام ستون‌ها: {', '.join(header[:12])}" + (" ..." if len(header) > 12 else ""))
    else:
        text = src.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        print(f"  خطوط   : {len(lines):,}")
        print(f"  کاراکتر: {len(text):,}")
        print(f"  کدگذاری: utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="تبدیل فرمت فایل‌ها")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("convert", help="تبدیل یک فایل")
    p.add_argument("file")
    p.add_argument("--to", required=True, help='فرمت مقصد، مثلا webp یا json')
    p.add_argument("--out", help="مسیر کامل خروجی")
    p.add_argument("--name", help="نام خروجی (بدون پسوند)")
    p.add_argument("--quality", type=int, default=85, help="کیفیت برای jpg/webp (1-100)")
    p.add_argument("--width", type=int, help="عرض خروجی تصویر")
    p.add_argument("--height", type=int, help="ارتفاع خروجی تصویر")
    p.add_argument("--strip-meta", action="store_true", help="حذف فراداده تصویر")
    p.add_argument("--indent", type=int, default=2, help="تورفتگی JSON")
    p.set_defaults(func=cmd_convert)

    p = sub.add_parser("batch", help="تبدیل گروهی یک پوشه")
    p.add_argument("directory")
    p.add_argument("--to", required=True)
    p.add_argument("--from", dest="from_ext", help="پسوند مبدأ؛ اگر ندهی همه فرمت‌های شناخته‌شده")
    p.add_argument("--outdir", help="پوشه خروجی (پیش‌فرض: converted_<فرمت> کنار پوشه)")
    p.add_argument("--quality", type=int, default=85)
    p.add_argument("--width", type=int)
    p.add_argument("--height", type=int)
    p.add_argument("--strip-meta", action="store_true")
    p.add_argument("--indent", type=int, default=2)
    p.set_defaults(func=cmd_batch)

    p = sub.add_parser("images", help="ساخت PDF از تصاویر یک پوشه")
    p.add_argument("directory")
    p.add_argument("--out", help="فایل PDF خروجی")
    p.set_defaults(func=cmd_images_pdf)

    p = sub.add_parser("info", help="اطلاعات فایل")
    p.add_argument("file")
    p.set_defaults(func=cmd_info)

    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\nلغو شد.")
        sys.exit(130)


if __name__ == "__main__":
    main()
