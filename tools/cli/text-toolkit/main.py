"""
text_toolkit - جعبه‌ابزار متن
============================
یک ابزار خط فرمان برای کارهای رایج روی متن: آمار، تمیزکاری، تبدیل.

نمونه‌ها:
    python main.py stats  notes.txt
    python main.py stats  notes.txt --words
    python main.py clean  notes.txt --out clean.txt
    python main.py clean  notes.txt --mode flat
    python main.py case   notes.txt --to title
    python main.py split  big.txt --lines 1000 --outdir parts
    python main.py merge  a.txt b.txt c.txt --out all.txt
    python main.py find   notes.txt --pattern "TODO|FIXME" --regex --invert
    python main.py diff   old.txt new.txt
    python main.py dedupe notes.txt --out unique.txt
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

WORD_RE = re.compile(r"[\w\u0600-\u06FF']+", re.UNICODE)
SENT_RE = re.compile(r"[.!?؟…]+|\n{2,}", re.UNICODE)
FARSI_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def read(path: Path) -> str:
    for enc in ("utf-8", "utf-8-sig", "cp1256", "latin-1"):
        try:
            return path.read_text(encoding=enc)
        except (UnicodeDecodeError, LookupError):
            continue
    raise SystemExit(f"رمزگذاری فایل خوانده نشد: {path}")


def write(path: Path | None, text: str) -> None:
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"ذخیره شد: {path}")
    else:
        print(text)


def human(n: int) -> str:
    return f"{n:,}"


# ---------------------------------------------------------------- stats
def cmd_stats(args) -> None:
    text = read(Path(args.file))
    words = WORD_RE.findall(text)
    sentences = [s for s in SENT_RE.split(text) if s.strip()]
    paragraphs = [p for p in text.split("\n\n") if p.strip()]
    lines = text.splitlines()
    non_empty = [ln for ln in lines if ln.strip()]

    print("=" * 46)
    print(f"  فایل          : {args.file}")
    print("=" * 46)
    print(f"  کاراکتر       : {human(len(text))}")
    print(f"  کاراکتر (بدون فاصله): {human(len(re.sub(r'\\s', '', text)))}")
    print(f"  کلمه          : {human(len(words))}")
    print(f"  کلمه یکتا     : {human(len(set(w.lower() for w in words)))}")
    print(f"  خط            : {human(len(lines))}")
    print(f"  خط غیرخالی    : {human(len(non_empty))}")
    print(f"  پاراگراف      : {human(len(paragraphs))}")
    print(f"  جمله          : {human(len(sentences))}")
    print(f"  زمان تخمینی خواندن: {len(words) / 200:.1f} دقیقه")

    if words:
        avg = sum(len(w) for w in words) / len(words)
        print(f"  میانگین طول کلمه: {avg:.1f} کاراکتر")

    if args.words or args.top:
        freq = Counter(w.lower() for w in words if len(w) > 1)
        print(f"\n--- {args.top} کلمه پرتکرار ---")
        for word, count in freq.most_common(args.top):
            bar = "#" * min(40, max(1, int(count / freq.most_common(1)[0][1] * 40)))
            print(f"{count:>6}  {bar:<40}  {word}")

    if args.words:
        # طولانی‌ترین کلمات
        uniq = sorted(set(w.lower() for w in words), key=len, reverse=True)[: args.top]
        print(f"\n--- {args.top} کلمه بلند ---")
        for w in uniq:
            print(f"  {w} ({len(w)})")


# ---------------------------------------------------------------- clean
def cmd_clean(args) -> None:
    text = read(Path(args.file))
    original_len = len(text)

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r" +$", "", text, flags=re.MULTILINE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.translate(FARSI_DIGITS)

    if args.mode == "flat":
        text = re.sub(r"\s+", " ", text).strip()
    else:
        text = text.strip() + "\n"

    if args.strip_urls:
        text = re.sub(r"https?://\S+", "", text)

    removed = original_len - len(text)
    print(f"تمیزکاری انجام شد — {human(removed)} کاراکتر حذف شد")
    write(Path(args.out) if args.out else None, text)


# ---------------------------------------------------------------- case
def cmd_case(args) -> None:
    text = read(Path(args.file))
    mapping = {
        "upper": str.upper,
        "lower": str.lower,
        "title": str.title,
        "capitalize": str.capitalize,
        "swap": str.swapcase,
    }
    result = mapping[args.to](text)
    write(Path(args.out) if args.out else None, result)


# ---------------------------------------------------------------- split
def cmd_split(args) -> None:
    text = read(Path(args.file))
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    stem = Path(args.file).stem

    if args.lines:
        lines = text.splitlines(keepends=True)
        parts = [lines[i : i + args.lines] for i in range(0, len(lines), args.lines)]
        for i, chunk in enumerate(parts, 1):
            f = outdir / f"{stem}_part{i:03d}.txt"
            f.write_text("".join(chunk), encoding="utf-8")
        print(f"{len(parts)} فایل در {outdir} ساخته شد ({args.lines} خط در هر فایل)")
    elif args.parts:
        size = max(1, len(text) // args.parts)
        for i in range(args.parts):
            chunk = text[i * size : (i + 1) * size] if i < args.parts - 1 else text[i * size :]
            f = outdir / f"{stem}_part{i + 1:03d}.txt"
            f.write_text(chunk, encoding="utf-8")
        print(f"{args.parts} فایل در {outdir} ساخته شد")
    else:
        raise SystemExit("یکی از --lines یا --parts لازم است")


# ---------------------------------------------------------------- merge
def cmd_merge(args) -> None:
    chunks = []
    for f in args.files:
        p = Path(f)
        if not p.exists():
            print(f"  پرش (پیدا نشد): {f}")
            continue
        chunks.append(read(p))
        print(f"  + {f} ({human(len(chunks[-1]))} کاراکتر)")
    sep = "\n\n" if not args.tight else "\n"
    write(Path(args.out) if args.out else None, sep.join(chunks))
    print(f"\n{len(chunks)} فایل ادغام شد")


# ---------------------------------------------------------------- find
def cmd_find(args) -> None:
    text = read(Path(args.file))
    flags = 0 if args.case_sensitive else re.IGNORECASE
    pattern = args.pattern if args.regex else re.escape(args.pattern)

    matches = []
    for i, line in enumerate(text.splitlines(), 1):
        hit = bool(re.search(pattern, line, flags))
        if hit != args.invert:
            matches.append((i, line))

    if not matches:
        print("هیچ تطابقی پیدا نشد.")
        return

    print(f"{len(matches)} خط مطابق:\n")
    for num, line in matches[: args.limit]:
        print(f"{num:>6}: {line}")
    if len(matches) > args.limit:
        print(f"\n... و {len(matches) - args.limit} خط دیگر")
    print(f"\nمجموع: {len(matches)} خط")


# ---------------------------------------------------------------- diff
def cmd_diff(args) -> None:
    a = read(Path(args.file1)).splitlines()
    b = read(Path(args.file2)).splitlines()

    sm = SequenceMatcher(None, a, b)
    ratio = sm.ratio()
    added = removed = changed = 0

    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "insert":
            added += j2 - j1
        elif tag == "delete":
            removed += i2 - i1
        elif tag == "replace":
            changed += max(i2 - i1, j2 - j1)

    print("=" * 50)
    print(f"  شباهت: {ratio * 100:.1f}%")
    print(f"  خطوط اضافه‌شده : {added}")
    print(f"  خطوط حذف‌شده   : {removed}")
    print(f"  خطوط تغییریافته: {changed}")
    print("=" * 50)

    if args.show:
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                continue
            print(f"\n@@ {tag} (خط {i1 + 1}-{i2} -> {j1 + 1}-{j2})")
            for line in a[i1:i2]:
                print(f"  - \033[91m{line}\033[0m")
            for line in b[j1:j2]:
                print(f"  + \033[92m{line}\033[0m")


# ---------------------------------------------------------------- dedupe
def cmd_dedupe(args) -> None:
    lines = read(Path(args.file)).splitlines()
    seen: set[str] = set()
    out: list[str] = []
    removed = 0
    for line in lines:
        key = line.strip() if not args.case_sensitive else line
        if not key and args.drop_empty:
            removed += 1
            continue
        if key in seen:
            removed += 1
            continue
        seen.add(key)
        out.append(line)

    print(f"{len(lines)} خط -> {len(out)} خط ({removed} تکراری حذف شد)")
    write(Path(args.out) if args.out else None, "\n".join(out) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="جعبه‌ابزار متن")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("stats", help="آمار متن")
    p.add_argument("file")
    p.add_argument("--words", action="store_true", help="فراوانی کلمات")
    p.add_argument("--top", type=int, default=20, help="تعداد موارد نمایشی")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("clean", help="تمیزکاری متن")
    p.add_argument("file")
    p.add_argument("--out", help="فایل خروجی (اگر ندهی روی صفحه چاپ می‌شود)")
    p.add_argument("--mode", choices=["keep", "flat"], default="keep", help="keep: ساختار خطوط حفظ شود، flat: همه در یک خط")
    p.add_argument("--strip-urls", action="store_true", help="حذف آدرس‌های وب")
    p.set_defaults(func=cmd_clean)

    p = sub.add_parser("case", help="تغییر بزرگی/کوچکی حروف")
    p.add_argument("file")
    p.add_argument("--to", required=True, choices=["upper", "lower", "title", "capitalize", "swap"])
    p.add_argument("--out")
    p.set_defaults(func=cmd_case)

    p = sub.add_parser("split", help="تقسیم فایل به چند تکه")
    p.add_argument("file")
    p.add_argument("--lines", type=int, help="تعداد خط در هر تکه")
    p.add_argument("--parts", type=int, help="تعداد تکه‌های مساوی")
    p.add_argument("--outdir", required=True)
    p.set_defaults(func=cmd_split)

    p = sub.add_parser("merge", help="ادغام چند فایل")
    p.add_argument("files", nargs="+")
    p.add_argument("--out")
    p.add_argument("--tight", action="store_true", help="بدون خط خالی بین فایل‌ها")
    p.set_defaults(func=cmd_merge)

    p = sub.add_parser("find", help="جستجو در فایل")
    p.add_argument("file")
    p.add_argument("--pattern", required=True)
    p.add_argument("--regex", action="store_true")
    p.add_argument("--invert", action="store_true", help="خطوطی که مطابق نیستند")
    p.add_argument("--case-sensitive", action="store_true")
    p.add_argument("--limit", type=int, default=50)
    p.set_defaults(func=cmd_find)

    p = sub.add_parser("diff", help="مقایسه دو فایل")
    p.add_argument("file1")
    p.add_argument("file2")
    p.add_argument("--show", action="store_true", help="نمایش تغییرات")
    p.set_defaults(func=cmd_diff)

    p = sub.add_parser("dedupe", help="حذف خطوط تکراری")
    p.add_argument("file")
    p.add_argument("--out")
    p.add_argument("--case-sensitive", action="store_true")
    p.add_argument("--drop-empty", action="store_true", help="حذف خطوط خالی")
    p.set_defaults(func=cmd_dedupe)

    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\nلغو شد.")
        sys.exit(130)


if __name__ == "__main__":
    main()
