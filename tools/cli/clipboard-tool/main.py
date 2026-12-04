"""
clip_tool - کار با کلیپ‌بورد از خط فرمان
=======================================
دیگر لازم نیست متن را دستی کپی/پیست کنی. خروجی هر دستوری را مستقیم بفرست
روی کلیپ‌بورد، یا محتوای کلیپ‌بورد را بگیر و پردازش کن.

دستورها:
    get         خواندن محتوای کلیپ‌بورد
    set         نوشتن متن روی کلیپ‌بورد
    copy        اجرای یک دستور و ریختن خروجی‌اش روی کلیپ‌بورد
    paste       گرفتن کلیپ‌بورد و ذخیره در فایل
    transform   خواندن کلیپ‌بورد، تغییر دادن، نوشتن روی کلیپ‌بورد
    json        خواندن JSON از کلیپ‌بورد و مرتب کردنش
    lines       عملیات روی خطوط کلیپ‌بورد (مرتب‌سازی، یکتا، شماره‌گذاری)
    count       آمار متن کلیپ‌بورد

نمونه‌ها:
    python main.py get
    python main.py set --text "سلام دنیا"
    python main.py copy -- git log --oneline -10
    python main.py paste --out notes.txt
    python main.py transform --upper
    python main.py transform --trim --dedupe
    python main.py lines --sort --unique --number
    python main.py json --minify
    python main.py count
"""

from __future__ import annotations

import argparse
import json as json_mod
import re
import subprocess
import sys
from pathlib import Path

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa(n) -> str:
    return str(n).translate(FA_DIGITS)


# ---------------------------------------------------------------- clipboard backends
def _run(cmd: list[str], text: str | None = None) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            cmd,
            input=text.encode("utf-8") if text is not None else None,
            capture_output=True,
            timeout=15,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False, ""
    if proc.returncode != 0:
        return False, ""
    try:
        return True, proc.stdout.decode("utf-8")
    except UnicodeDecodeError:
        return True, proc.stdout.decode("utf-8", errors="replace")


def _powershell(script: str, text: str | None = None) -> tuple[bool, str]:
    base = ["powershell", "-NoProfile", "-NonInteractive", "-Command"]
    try:
        proc = subprocess.run(
            base + [script],
            input=text.encode("utf-8") if text is not None else None,
            capture_output=True,
            timeout=20,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False, ""
    out = proc.stdout.decode("utf-8", errors="replace")
    return proc.returncode == 0, out


def clipboard_read() -> str:
    """خواندن کلیپ‌بورد. روی ویندوز/مک/لینوکس کار می‌کند، بدون وابستگی pip."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            CF_UNICODETEXT = 13
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32

            if not user32.OpenClipboard(None):
                raise OSError("کلیپ‌بورد در دسترس نیست")
            try:
                if not user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
                    return ""
                handle = user32.GetClipboardData(CF_UNICODETEXT)
                if not handle:
                    return ""
                kernel32.GlobalLock.restype = ctypes.c_void_p
                ptr = kernel32.GlobalLock(handle)
                if not ptr:
                    return ""
                try:
                    return ctypes.wstring_at(ptr)
                finally:
                    kernel32.GlobalUnlock(handle)
            finally:
                user32.CloseClipboard()
        except Exception:
            pass

        ok, out = _powershell("Get-Clipboard -Raw")
        if ok:
            return out.replace("\r\n", "\n").rstrip("\n")

    elif sys.platform == "darwin":
        for cmd in (["pbpaste"], ["osascript", "-e", "the clipboard as text"]):
            ok, out = _run(cmd)
            if ok:
                return out

    else:
        for cmd in (["xclip", "-selection", "clipboard", "-o"], ["xsel", "-b", "-o"],
                    ["wl-paste"], ["termux-clipboard-get"]):
            ok, out = _run(cmd)
            if ok:
                return out

    raise SystemExit(
        "کلیپ‌بورد در دسترس نیست.\n"
        "روی لینوکس یکی از این‌ها را نصب کن: xclip یا xsel یا wl-clipboard"
    )


def clipboard_write(text: str) -> None:
    """نوشتن روی کلیپ‌بورد."""
    if sys.platform == "win32":
        try:
            import ctypes

            CF_UNICODETEXT = 13
            GMEM_MOVEABLE = 0x0002
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32

            data = text.encode("utf-16-le") + b"\x00\x00"
            kernel32.GlobalAlloc.restype = ctypes.c_void_p
            kernel32.GlobalLock.restype = ctypes.c_void_p

            handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
            if not handle:
                raise OSError("حافظه کافی نیست")
            ptr = kernel32.GlobalLock(handle)
            ctypes.memmove(ptr, data, len(data))
            kernel32.GlobalUnlock(handle)

            if not user32.OpenClipboard(None):
                raise OSError("کلیپ‌بورد در دسترس نیست")
            try:
                user32.EmptyClipboard()
                if not user32.SetClipboardData(CF_UNICODETEXT, handle):
                    raise OSError("نوشتن ناموفق")
            finally:
                user32.CloseClipboard()
            return
        except Exception:
            pass

        # روش پشتیبان: PowerShell
        import base64
        payload = base64.b64encode(text.encode("utf-8")).decode("ascii")
        script = (
            "$b=[Convert]::FromBase64String('" + payload + "');"
            "$t=[Text.Encoding]::UTF8.GetString($b);"
            "Set-Clipboard -Value $t"
        )
        ok, _ = _powershell(script)
        if ok:
            return
        raise SystemExit("نوشتن روی کلیپ‌بورد ناموفق بود.")

    if sys.platform == "darwin":
        ok, _ = _run(["pbcopy"], text)
        if ok:
            return

    for cmd in (["xclip", "-selection", "clipboard"], ["xsel", "-b", "-i"],
                ["wl-copy"], ["termux-clipboard-set"]):
        ok, _ = _run(cmd, text)
        if ok:
            return

    raise SystemExit("ابزار کلیپ‌بورد پیدا نشد. روی لینوکس xclip یا xsel نصب کن.")


def head(t: str) -> str:
    return f"\033[96m{t}\033[0m" if sys.stdout.isatty() else t


# ---------------------------------------------------------------- commands
def cmd_get(args) -> None:
    text = clipboard_read()
    if not text:
        print("(کلیپ‌بورد خالی است)")
        return
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"ذخیره شد: {args.out}  ({len(text):,} کاراکتر)")
    elif args.raw:
        sys.stdout.write(text)
    else:
        print(f"{head('محتوای کلیپ‌بورد')} ({fa(len(text))} کاراکتر، {fa(len(text.splitlines()))} خط)\n")
        print(text)


def cmd_set(args) -> None:
    if args.text is not None:
        text = args.text
    elif args.stdin:
        text = sys.stdin.read()
    else:
        raise SystemExit('متنی بده: --text "..." یا --stdin')
    # پشتیبانی از \n در آرگومان
    text = text.replace("\\n", "\n").replace("\\t", "\t")
    clipboard_write(text)
    print(f"روی کلیپ‌بورد نوشته شد ({fa(len(text))} کاراکتر)")


def cmd_copy(args) -> None:
    # argparse.REMAINDER همه چیز را بعد از نام دستور می‌گیرد، پس پرچم‌های
    # اختیاری را باید از انتهای لیست جدا کنیم تا با آرگومان‌های خود دستور
    # اشتباه گرفته نشوند.
    raw = list(args.command or [])
    if raw and raw[0] == "--":
        raw = raw[1:]

    timeout = args.timeout
    include_stderr = args.include_stderr
    quiet = args.quiet
    preview = args.preview

    # پرچم‌های ما را از هر جای لیست بیرون بکش
    cmd: list[str] = []
    i = 0
    while i < len(raw):
        token = raw[i]
        if token == "--timeout" and i + 1 < len(raw):
            timeout = int(raw[i + 1])
            i += 2
            continue
        if token.startswith("--timeout="):
            timeout = int(token.split("=", 1)[1])
            i += 1
            continue
        if token == "--include-stderr":
            include_stderr = True
            i += 1
            continue
        if token == "--quiet":
            quiet = True
            i += 1
            continue
        if token == "--preview" and i + 1 < len(raw):
            preview = int(raw[i + 1])
            i += 2
            continue
        cmd.append(token)
        i += 1

    if not cmd:
        raise SystemExit("دستوری بده، مثلا: python main.py copy -- git log --oneline -10")

    print(f"اجرا: {' '.join(cmd)}")
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout)
    except FileNotFoundError:
        raise SystemExit(f"دستور پیدا نشد: {cmd[0]}")
    except subprocess.TimeoutExpired:
        raise SystemExit(f"دستور بعد از {timeout} ثانیه تمام نشد.")

    out = proc.stdout.decode("utf-8", errors="replace")
    err = proc.stderr.decode("utf-8", errors="replace")

    if proc.returncode != 0 and not out:
        print(f"دستور با کد {proc.returncode} تمام شد.")
        if err:
            print(err[:800])
        raise SystemExit(1)

    if include_stderr and err:
        out = out + err

    if not out.strip():
        print("دستور خروجی‌ای نداشت.")
        return

    clipboard_write(out)
    n_lines = len(out.splitlines())
    print(f"خروجی روی کلیپ‌بورد کپی شد ({fa(n_lines)} خط، {fa(len(out))} کاراکتر)")
    if not quiet:
        print()
        for line in out.splitlines()[:preview]:
            print(f"  {line}")
        if n_lines > preview:
            print(f"  ... و {fa(n_lines - preview)} خط دیگر")


def cmd_paste(args) -> None:
    text = clipboard_read()
    if not text:
        print("(کلیپ‌بورد خالی است)")
        return
    if args.append and Path(args.out).exists():
        with Path(args.out).open("a", encoding="utf-8") as f:
            f.write("\n" + text)
        print(f"به {args.out} اضافه شد")
    else:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"ذخیره شد: {args.out}  ({fa(len(text))} کاراکتر)")


def cmd_transform(args) -> None:
    text = clipboard_read()
    if not text:
        print("(کلیپ‌بورد خالی است)")
        return

    original = text
    changes: list[str] = []

    if args.strip:
        text = text.strip()
        changes.append("حذف فاصله ابتدا/انتها")
    if args.trim_lines:
        text = "\n".join(ln.rstrip() for ln in text.splitlines())
        changes.append("حذف فاصله انتهای خطوط")
    if args.collapse:
        text = re.sub(r"[ \t]+", " ", text)
        changes.append("ادغام فاصله‌های تکراری")
    if args.blank:
        text = re.sub(r"\n{3,}", "\n\n", text)
        changes.append("حذف خطوط خالی تکراری")
    if args.upper:
        text = text.upper()
        changes.append("حروف بزرگ")
    if args.lower:
        text = text.lower()
        changes.append("حروف کوچک")
    if args.title:
        text = text.title()
        changes.append("Title Case")
    if args.fa_digits:
        text = text.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
        changes.append("ارقام فارسی")
    if args.en_digits:
        text = text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
        changes.append("ارقام لاتین")
    if args.strip_html:
        text = re.sub(r"<[^>]+>", "", text)
        changes.append("حذف تگ‌های HTML")
    if args.dequote:
        text = re.sub(r'^[\s"\'>\-\*]+', "", text, flags=re.MULTILINE)
        changes.append("حذف نقل‌قول و بولت ابتدای خطوط")
    if args.join:
        text = " ".join(ln.strip() for ln in text.splitlines() if ln.strip())
        changes.append("ادغام همه خطوط")
    if args.dedupe:
        seen = set()
        out = []
        for ln in text.splitlines():
            if ln in seen:
                continue
            seen.add(ln)
            out.append(ln)
        text = "\n".join(out)
        changes.append("حذف خطوط تکراری")

    if args.find is not None:
        if args.regex:
            text = re.sub(args.find, args.replace or "", text)
        else:
            text = text.replace(args.find, args.replace or "")
        changes.append(f"جایگزینی «{args.find}»")

    if text == original:
        print("هیچ تغییری اعمال نشد (هیچ گزینه‌ای ندادی).")
        print("گزینه‌ها: --upper --lower --trim --collapse --dedupe --join --strip-html ...")
        return

    clipboard_write(text)
    print(f"{head('اعمال شد:')} {'، '.join(changes)}")
    print(f"{fa(len(original))} -> {fa(len(text))} کاراکتر")


def cmd_json(args) -> None:
    text = clipboard_read()
    if not text.strip():
        print("(کلیپ‌بورد خالی است)")
        return
    try:
        data = json_mod.loads(text)
    except json_mod.JSONDecodeError as e:
        print(f"JSON نامعتبر: {e}")
        print(f"  خط {fa(e.lineno)}، ستون {fa(e.colno)}")
        lines = text.splitlines()
        if 0 < e.lineno <= len(lines):
            print(f"  {lines[e.lineno - 1][:120]}")
        raise SystemExit(1)

    if args.minify:
        result = json_mod.dumps(data, ensure_ascii=False, separators=(",", ":"))
    elif args.sort_keys:
        result = json_mod.dumps(data, ensure_ascii=False, indent=args.indent, sort_keys=True)
    else:
        result = json_mod.dumps(data, ensure_ascii=False, indent=args.indent)

    clipboard_write(result)
    kind = "لیست" if isinstance(data, list) else "آبجکت" if isinstance(data, dict) else type(data).__name__
    size = len(data) if isinstance(data, (list, dict)) else 1
    print(f"JSON معتبر است — نوع: {kind}، تعداد: {fa(size)}")
    print(f"مرتب‌شده روی کلیپ‌بورد نوشته شد ({fa(len(result))} کاراکتر)")
    if args.show:
        print()
        for line in result.splitlines()[:args.preview]:
            print(f"  {line}")


def cmd_lines(args) -> None:
    text = clipboard_read()
    if not text:
        print("(کلیپ‌بورد خالی است)")
        return

    lines = text.splitlines()

    if args.grep:
        pat = re.compile(args.grep, 0 if args.case_sensitive else re.IGNORECASE)
        lines = [ln for ln in lines if bool(pat.search(ln)) != args.invert]

    if args.strip:
        lines = [ln.strip() for ln in lines]

    if args.nonempty:
        lines = [ln for ln in lines if ln.strip()]

    if args.unique:
        seen = set()
        out = []
        for ln in lines:
            key = ln if args.case_sensitive else ln.lower()
            if key in seen:
                continue
            seen.add(key)
            out.append(ln)
        lines = out

    if args.sort:
        lines.sort(reverse=args.reverse)
    elif args.numeric_sort:
        def key(ln):
            m = re.search(r"-?\d+(\.\d+)?", ln)
            return float(m.group()) if m else 0.0
        lines.sort(key=key, reverse=args.reverse)
    elif args.length_sort:
        lines.sort(key=len, reverse=not args.reverse)

    if args.number:
        width = len(str(len(lines)))
        lines = [f"{i:>{width}}. {ln}" for i, ln in enumerate(lines, 1)]

    if args.reverse_order:
        lines.reverse()

    result = "\n".join(lines)
    clipboard_write(result)

    ops = []
    if args.grep:
        ops.append("فیلتر")
    if args.unique:
        ops.append("یکتاسازی")
    if args.sort or args.numeric_sort or args.length_sort:
        ops.append("مرتب‌سازی")
    if args.number:
        ops.append("شماره‌گذاری")
    if args.reverse_order:
        ops.append("برعکس")

    print(f"{head('عملیات:')} {'، '.join(ops) if ops else 'بدون تغییر'}")
    print(f"{fa(len(text.splitlines()))} -> {fa(len(lines))} خط")
    print()
    for ln in lines[:args.preview]:
        print(f"  {ln}")
    if len(lines) > args.preview:
        print(f"  ... و {fa(len(lines) - args.preview)} خط دیگر")
    print("\nخروجی روی کلیپ‌بورد نوشته شد.")


def cmd_count(args) -> None:
    text = clipboard_read()
    if not text:
        print("(کلیپ‌بورد خالی است)")
        return
    words = re.findall(r"[\w\u0600-\u06FF']+", text)
    lines = text.splitlines()
    chars_no_space = len(re.sub(r"\s", "", text))

    print(head("آمار کلیپ‌بورد"))
    print("=" * 44)
    print(f"  کاراکتر        : {fa(len(text))}")
    print(f"  کاراکتر بدون فاصله: {fa(chars_no_space)}")
    print(f"  کلمه           : {fa(len(words))}")
    print(f"  کلمه یکتا      : {fa(len({w.lower() for w in words}))}")
    print(f"  خط             : {fa(len(lines))}")
    print(f"  خط غیرخالی     : {fa(len([l for l in lines if l.strip()]))}")
    print(f"  پاراگراف       : {fa(len([p for p in text.split(chr(10) * 2) if p.strip()]))}")
    print(f"  طولانی‌ترین خط  : {fa(max((len(l) for l in lines), default=0))}")
    if words:
        print(f"  میانگین طول کلمه: {sum(len(w) for w in words) / len(words):.1f}")

    if args.preview:
        print()
        for line in lines[:10]:
            print(f"  {line[:100]}")
        if len(lines) > 10:
            print(f"  ... و {fa(len(lines) - 10)} خط دیگر")


def main() -> None:
    parser = argparse.ArgumentParser(description="کار با کلیپ‌بورد از خط فرمان")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("get", help="خواندن کلیپ‌بورد")
    p.add_argument("--out", help="ذخیره در فایل")
    p.add_argument("--raw", action="store_true", help="بدون هیچ متن اضافه")
    p.set_defaults(func=cmd_get)

    p = sub.add_parser("set", help="نوشتن روی کلیپ‌بورد")
    p.add_argument("--text", help="متن مورد نظر")
    p.add_argument("--stdin", action="store_true", help="خواندن متن از stdin")
    p.set_defaults(func=cmd_set)

    p = sub.add_parser("copy", help="اجرای دستور و کپی خروجی")
    p.add_argument("command", nargs=argparse.REMAINDER, help="دستور (بعد از --)")
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--include-stderr", action="store_true")
    p.add_argument("--quiet", action="store_true", help="بدون پیش‌نمایش")
    p.add_argument("--preview", type=int, default=10)
    p.set_defaults(func=cmd_copy)

    p = sub.add_parser("paste", help="ذخیره کلیپ‌بورد در فایل")
    p.add_argument("--out", required=True)
    p.add_argument("--append", action="store_true")
    p.set_defaults(func=cmd_paste)

    p = sub.add_parser("transform", help="تغییر متن کلیپ‌بورد")
    p.add_argument("--upper", action="store_true")
    p.add_argument("--lower", action="store_true")
    p.add_argument("--title", action="store_true")
    p.add_argument("--strip", action="store_true", help="حذف فاصله ابتدا/انتهای کل متن")
    p.add_argument("--trim-lines", "--trim", dest="trim_lines", action="store_true")
    p.add_argument("--collapse", action="store_true", help="ادغام فاصله‌های تکراری")
    p.add_argument("--blank", action="store_true", help="حذف خطوط خالی اضافه")
    p.add_argument("--join", action="store_true", help="ادغام همه خطوط در یکی")
    p.add_argument("--dedupe", action="store_true", help="حذف خطوط تکراری")
    p.add_argument("--strip-html", action="store_true")
    p.add_argument("--dequote", action="store_true", help="حذف > و - و \" ابتدای خطوط")
    p.add_argument("--fa-digits", action="store_true")
    p.add_argument("--en-digits", action="store_true")
    p.add_argument("--find", help="متن مورد جستجو")
    p.add_argument("--replace", default="", help="متن جایگزین")
    p.add_argument("--regex", action="store_true", help="find به عنوان regex")
    p.set_defaults(func=cmd_transform)

    p = sub.add_parser("json", help="مرتب‌سازی JSON کلیپ‌بورد")
    p.add_argument("--indent", type=int, default=2)
    p.add_argument("--minify", action="store_true")
    p.add_argument("--sort-keys", action="store_true")
    p.add_argument("--show", action="store_true")
    p.add_argument("--preview", type=int, default=20)
    p.set_defaults(func=cmd_json)

    p = sub.add_parser("lines", help="عملیات روی خطوط")
    p.add_argument("--sort", action="store_true")
    p.add_argument("--numeric-sort", action="store_true", help="مرتب‌سازی عددی")
    p.add_argument("--length-sort", action="store_true", help="مرتب‌سازی بر اساس طول")
    p.add_argument("--reverse", action="store_true", help="نزولی")
    p.add_argument("--reverse-order", action="store_true", help="برعکس کردن ترتیب")
    p.add_argument("--unique", action="store_true")
    p.add_argument("--number", action="store_true", help="شماره‌گذاری")
    p.add_argument("--strip", action="store_true")
    p.add_argument("--nonempty", action="store_true")
    p.add_argument("--grep", help="فیلتر با الگو")
    p.add_argument("--invert", action="store_true", help="خطوط نامطابق")
    p.add_argument("--case-sensitive", action="store_true")
    p.add_argument("--preview", type=int, default=15)
    p.set_defaults(func=cmd_lines)

    p = sub.add_parser("count", help="آمار متن")
    p.add_argument("--preview", action="store_true")
    p.set_defaults(func=cmd_count)

    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\nلغو شد.")
        sys.exit(130)


if __name__ == "__main__":
    main()
