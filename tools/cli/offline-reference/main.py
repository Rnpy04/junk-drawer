"""
offline_ref - جعبه‌ابزار آفلاین (جایگزین سایت‌های آنلاین)
========================================================
هر چیزی که برای انجامش مجبوری بروی سراغ سایت‌های آنلاین — کند، محدود و
بعضی‌شان داده‌ات را نگه می‌دارند — اینجا آفلاین و با کد خودت انجام می‌شود.

دستورها:
    qr          ساخت کد QR (بدون هیچ وابستگی — PNG یا ASCII یا SVG)
    password    تولید رمز عبور قوی و عبارت عبور
    uuid        تولید UUID
    hash        هش متن یا فایل (md5/sha1/sha256/sha512/blake2)
    base64      کدگذاری و رمزگشایی Base64
    base        تبدیل مبنا (۲، ۸، ۱۰، ۱۶، ۳۶، ۶۲)
    color       ابزار رنگ: hex/rgb/hsl + پالت + کنتراست
    unit        تبدیل واحد (طول، وزن، دما، سطح، حجم، سرعت، داده، زمان)
    timestamp   تبدیل زمان یونیکس و فرمت‌های رایج
    roman       اعداد رومی
    lorem       متن نمونه (انگلیسی و فارسی)
    barcode     بارکد Code128 (خروجی SVG)
    json2ts     تبدیل JSON به تایپ تایپ‌اسکریپت

نمونه‌ها:
    python main.py qr "https://example.com"
    python main.py qr "سلام" --ascii
    python main.py qr "hello" --out hello.png --scale 12 --level H
    python main.py password --length 24 --count 5
    python main.py hash "text" --algo sha256
    python main.py hash myfile.zip
    python main.py unit 100 km mi
    python main.py unit 25 C F
    python main.py color "#3498db" --palette
    python main.py timestamp 1789000000
    python main.py barcode "1234567890" --out code.svg
    python main.py json2ts data.json --out types.ts
"""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import math
import random
import re
import secrets
import string
import sys
import uuid as uuid_mod
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import qrlib  # noqa: E402

FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa(n) -> str:
    return str(n).translate(FA)


def head(t: str) -> str:
    return f"\033[96m{t}\033[0m" if sys.stdout.isatty() else t


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024:
            return f"{n:,.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024
    return f"{n:,.1f} PB"


# ================================================================ qr
def cmd_qr(args) -> None:
    text = args.text
    if args.stdin:
        text = sys.stdin.read().strip()
    if not text:
        raise SystemExit("متنی بده: python main.py qr \"...\"")

    level = args.level.upper()
    try:
        matrix, version, lvl = qrlib.make_qr(text, level=level, version=args.version)
    except ValueError as e:
        raise SystemExit(str(e))

    size = len(matrix)
    payload = len(text.encode("utf-8"))

    if args.ascii or not args.out:
        print(qrlib.to_ascii(matrix, quiet=args.quiet, invert=args.invert))
        print(head(f"  نسخه {fa(version)}  |  سطح {lvl}  |  {fa(size)}×{fa(size)}  |  {fa(payload)} بایت"))
        if not args.out:
            print("  برای ذخیره: --out file.png  (یا .svg)")
        return

    out = Path(args.out).expanduser()
    suffix = out.suffix.lower()

    if suffix == ".svg":
        qrlib.to_svg(matrix, out, scale=args.scale, quiet=args.quiet)
    else:
        if suffix != ".png":
            out = out.with_suffix(".png")
        qrlib.to_png(matrix, out, scale=args.scale, quiet=args.quiet)

    print(f"کد QR ساخته شد: {out}")
    print(f"  نسخه {fa(version)}  |  سطح {lvl}  |  {fa(size)}×{fa(size)} ماژول")
    print(f"  داده: {fa(payload)} بایت  |  حجم فایل: {human(out.stat().st_size)}")


# ================================================================ password
WORDS_FA = [
    "آسمان", "دریا", "کوه", "جنگل", "ستاره", "خورشید", "ماه", "ابر", "باران", "برف",
    "آتش", "باد", "خاک", "رود", "چشمه", "گل", "درخت", "پرنده", "ماهی", "شیر",
    "پلنگ", "عقاب", "اسب", "شبنم", "سپیده", "غروب", "افق", "کهکشان", "سیاره", "دنباله",
]
WORDS_EN = [
    "tiger", "eagle", "river", "stone", "cloud", "storm", "flame", "ocean", "forest", "rocket",
    "pixel", "cipher", "quartz", "falcon", "cobalt", "ember", "glacier", "nebula", "onyx", "raven",
]


def cmd_password(args) -> None:
    if args.passphrase:
        words = WORDS_FA if args.persian else WORDS_EN
        sep = args.separator
        results = []
        for _ in range(args.count):
            chosen = [secrets.choice(words) for _ in range(args.words)]
            phrase = sep.join(chosen)
            if args.number:
                phrase += sep + str(secrets.randbelow(9000) + 1000)
            results.append(phrase)
        bits = args.words * math.log2(len(words))
    else:
        pool = ""
        if args.digits:
            pool += string.digits
        if args.lower:
            pool += string.ascii_lowercase
        if args.upper:
            pool += string.ascii_uppercase
        if args.symbols:
            pool += "!@#$%^&*()-_=+[]{};:,.<>?/~"
        if args.no_ambiguous:
            pool = "".join(c for c in pool if c not in "Il1O0o")

        if not pool:
            raise SystemExit("حداقل یکی از انواع نویسه را فعال کن")

        results = []
        for _ in range(args.count):
            while True:
                pw = "".join(secrets.choice(pool) for _ in range(args.length))
                if args.require_all and not _has_all(pw, args):
                    continue
                results.append(pw)
                break
        bits = args.length * math.log2(len(pool))

    print(head(f"{fa(len(results))} رمز تولید شد — آنتروپی ≈ {bits:.0f} بیت") + "\n")
    for pw in results:
        print(f"  {pw}")

    print()
    years = 2 ** bits / 1e12 / 3.15e7
    if years > 1e9:
        print(f"  مقاومت در برابر حمله جستجوی فراگیر: عملاً شکست‌ناپذیر")
    else:
        print(f"  زمان تقریبی شکستن با ۱ تریلیون حدس در ثانیه: {years:,.1f} سال")


def _has_all(pw: str, args) -> bool:
    if args.digits and not any(c.isdigit() for c in pw):
        return False
    if args.lower and not any(c.islower() for c in pw):
        return False
    if args.upper and not any(c.isupper() for c in pw):
        return False
    if args.symbols and not any(c in "!@#$%^&*()-_=+[]{};:,.<>?/~" for c in pw):
        return False
    return True


# ================================================================ uuid
def cmd_uuid(args) -> None:
    if args.short:
        for _ in range(args.count):
            print(base64.urlsafe_b64encode(secrets.token_bytes(16)).decode().rstrip("="))
        return

    fn = {
        1: uuid_mod.uuid1,
        4: uuid_mod.uuid4,
        5: uuid_mod.uuid5,
    }[args.version]

    for _ in range(args.count):
        if args.version == 5:
            print(fn(uuid_mod.NAMESPACE_URL, args.name or "default"))
        else:
            print(fn())


# ================================================================ hash
def cmd_hash(args) -> None:
    target = Path(args.input).expanduser()
    algos = ["md5", "sha1", "sha256", "sha512", "blake2b", "blake2s", "sha3_256"]

    if target.is_file():
        size = target.stat().st_size
        print(head(f"هش فایل: {target.name} ({human(size)})") + "\n")
        chosen = [args.algo] if args.algo != "all" else algos
        for algo in chosen:
            h = hashlib.new(algo)
            with target.open("rb") as f:
                for block in iter(lambda: f.read(1 << 20), b""):
                    h.update(block)
            print(f"  {algo:<10} {h.hexdigest()}")
        return

    text = args.input
    data = text.encode("utf-8")
    print(head(f"هش متن ({fa(len(data))} بایت)") + "\n")
    chosen = [args.algo] if args.algo != "all" else algos
    for algo in chosen:
        print(f"  {algo:<10} {hashlib.new(algo, data).hexdigest()}")

    if args.checksum:
        print()
        print(head("فرمت‌های دیگر:") + "\n")
        print(f"  crc32      {binascii.crc32(data) & 0xFFFFFFFF:08x}")
        print(f"  base64     {base64.b64encode(data).decode()}")
        print(f"  base64url  {base64.urlsafe_b64encode(data).decode().rstrip('=')}")


# ================================================================ base64
def cmd_base64(args) -> None:
    if args.decode:
        raw = args.input
        if args.file:
            raw = Path(args.file).read_text(encoding="utf-8").strip()
        padded = raw + "=" * (-len(raw) % 4)
        for decoder in (base64.b64decode, base64.urlsafe_b64decode):
            try:
                result = decoder(padded)
                try:
                    print(result.decode("utf-8"))
                except UnicodeDecodeError:
                    print(f"(داده دودویی — {human(len(result))})")
                    if args.out:
                        Path(args.out).write_bytes(result)
                        print(f"ذخیره شد: {args.out}")
                return
            except (binascii.Error, ValueError):
                continue
        raise SystemExit("Base64 نامعتبر است.")

    data = Path(args.file).read_bytes() if args.file else args.input.encode("utf-8")
    out = base64.urlsafe_b64encode(data).decode().rstrip("=") if args.url else base64.b64encode(data).decode()
    if args.wrap:
        out = "\n".join(out[i : i + args.wrap] for i in range(0, len(out), args.wrap))
    print(out)


# ================================================================ base
BASE_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def to_base(n: int, base: int) -> str:
    if n == 0:
        return "0"
    neg = n < 0
    n = abs(n)
    digits = []
    while n:
        n, rem = divmod(n, base)
        digits.append(BASE_ALPHABET[rem])
    return ("-" if neg else "") + "".join(reversed(digits))


def cmd_base(args) -> None:
    value = args.value.strip()
    src_base = args.from_base
    target = args.to

    try:
        if src_base == 10:
            number = int(value, 10)
        else:
            number = int(value, src_base)
    except ValueError:
        raise SystemExit(f"«{value}» یک عدد معتبر در مبنای {src_base} نیست.")

    result = to_base(number, target)

    print(head(f"تبدیل مبنا: {value} (مبنای {src_base}) -> مبنای {target}") + "\n")
    print(f"  نتیجه: {result}")
    print()
    print(head("  همه مبناها:") + "")
    for b in (2, 8, 10, 16, 32, 36, 62):
        label = {2: "دودویی", 8: "هشت‌هشتی", 10: "ده‌دهی", 16: "شانزده‌شانزدهی"}.get(b, f"مبنای {b}")
        print(f"    {b:>3} ({label:<12}) {to_base(number, b)}")

    if args.bits:
        print()
        binary = to_base(number, 2).zfill(args.bits)
        print(f"  {args.bits} بیت: {binary}")
        groups = [binary[i : i + 8] for i in range(0, len(binary), 8)]
        print(f"  بایت‌ها: {' '.join(groups)}")
        print(f"  مقدار: {number:,}")


# ================================================================ color
def hex_to_rgb(value: str) -> tuple[int, int, int]:
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if len(v) != 6 or not re.fullmatch(r"[0-9a-fA-F]{6}", v):
        raise SystemExit(f"کد رنگ نامعتبر: {value}")
    return tuple(int(v[i : i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def rgb_to_hsl(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    r, g, b = (c / 255 for c in rgb)
    mx, mn = max(r, g, b), min(r, g, b)
    delta = mx - mn
    lightness = (mx + mn) / 2

    if delta == 0:
        return 0.0, 0.0, lightness * 100

    sat = delta / (1 - abs(2 * lightness - 1))
    if mx == r:
        hue = 60 * (((g - b) / delta) % 6)
    elif mx == g:
        hue = 60 * ((b - r) / delta + 2)
    else:
        hue = 60 * ((r - g) / delta + 4)
    return hue, sat * 100, lightness * 100


def hsl_to_rgb(h: float, s: float, l: float) -> tuple[int, int, int]:
    h, s, l = h % 360, s / 100, l / 100
    c = (1 - abs(2 * l - 1)) * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = l - c / 2
    r, g, b = {
        0: (c, x, 0), 1: (x, c, 0), 2: (0, c, x),
        3: (0, x, c), 4: (x, 0, c), 5: (c, 0, x),
    }[int(h // 60) % 6]
    return (round((r + m) * 255), round((g + m) * 255), round((b + m) * 255))


def luminance(rgb: tuple[int, int, int]) -> float:
    def channel(c: float) -> float:
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    la, lb = luminance(a), luminance(b)
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)


def cmd_color(args) -> None:
    rgb = hex_to_rgb(args.color)
    h, s, l = rgb_to_hsl(rgb)
    r, g, b = rgb

    print(head(f"رنگ {rgb_to_hex(rgb)}") + "\n")
    print(f"  HEX      : {rgb_to_hex(rgb)}")
    print(f"  HEX کوتاه: " + (f"#{r >> 4:x}{g >> 4:x}{b >> 4:x}" if all(c % 17 == 0 for c in rgb) else "—"))
    print(f"  RGB      : rgb({r}, {g}, {b})")
    print(f"  RGBA     : rgba({r}, {g}, {b}, 1)")
    print(f"  HSL      : hsl({h:.0f}, {s:.0f}%, {l:.0f}%)")
    print(f"  HSV      : hsv({h:.0f}, {(max(rgb) - min(rgb)) / max(rgb) * 100 if max(rgb) else 0:.0f}%, {max(rgb) / 255 * 100:.0f}%)")
    print(f"  روشنایی  : {luminance(rgb):.4f}")

    # پیشنهاد متن خوانا
    white_ratio = contrast_ratio(rgb, (255, 255, 255))
    black_ratio = contrast_ratio(rgb, (0, 0, 0))
    best = "سفید" if white_ratio > black_ratio else "مشکی"
    ratio = max(white_ratio, black_ratio)
    grade = "AAA" if ratio >= 7 else ("AA" if ratio >= 4.5 else ("AA (فقط متن بزرگ)" if ratio >= 3 else "نامناسب"))
    print(f"\n  متن روی این پس‌زمینه: {best}  (کنتراست {ratio:.2f}:1 — سطح {grade})")

    if args.palette:
        print()
        print(head("  پالت مشتق‌شده:") + "")
        variants = [
            ("روشن‌تر ۲۰٪", hsl_to_rgb(h, s, min(100, l + 20))),
            ("روشن‌تر ۱۰٪", hsl_to_rgb(h, s, min(100, l + 10))),
            ("اصلی", rgb),
            ("تیره‌تر ۱۰٪", hsl_to_rgb(h, s, max(0, l - 10))),
            ("تیره‌تر ۲۰٪", hsl_to_rgb(h, s, max(0, l - 20))),
            ("مکمل", hsl_to_rgb((h + 180) % 360, s, l)),
            ("آنالوگ ۱", hsl_to_rgb((h - 30) % 360, s, l)),
            ("آنالوگ ۲", hsl_to_rgb((h + 30) % 360, s, l)),
            ("سه‌گانه ۱", hsl_to_rgb((h + 120) % 360, s, l)),
            ("سه‌گانه ۲", hsl_to_rgb((h + 240) % 360, s, l)),
        ]
        for label, c in variants:
            bar = "\033[48;2;{};{};{}m      \033[0m".format(*c) if sys.stdout.isatty() else ""
            print(f"    {bar} {rgb_to_hex(c)}  rgb({c[0]:>3},{c[1]:>3},{c[2]:>3})  {label}")

    if args.mix:
        other = hex_to_rgb(args.mix)
        mixed = tuple(round((a + b) / 2) for a, b in zip(rgb, other))
        print(f"\n  ترکیب با {rgb_to_hex(other)}: {rgb_to_hex(mixed)}")


# ================================================================ unit
UNITS = {
    "length": {
        "m": 1, "km": 1000, "cm": 0.01, "mm": 0.001, "um": 1e-6, "nm": 1e-9,
        "mi": 1609.344, "yd": 0.9144, "ft": 0.3048, "in": 0.0254,
        "nmi": 1852, "ly": 9.4607e15, "au": 1.495978707e11, "pc": 3.0857e16,
        "ذرع": 1.04, "فرسنگ": 6000, "اینچ": 0.0254,
    },
    "mass": {
        "kg": 1, "g": 0.001, "mg": 1e-6, "t": 1000, "lb": 0.45359237, "oz": 0.028349523,
        "st": 6.35029318, "قیراط": 0.0002, "سیر": 0.075, "من": 3,
    },
    "area": {
        "m2": 1, "km2": 1e6, "cm2": 1e-4, "ha": 10000, "acre": 4046.8564224,
        "ft2": 0.09290304, "in2": 0.00064516, "mi2": 2589988.110336, "جریب": 1000,
    },
    "volume": {
        "l": 1, "ml": 0.001, "m3": 1000, "cm3": 0.001, "gal": 3.785411784,
        "gal_uk": 4.54609, "qt": 0.946352946, "pt": 0.473176473, "cup": 0.2365882365,
        "floz": 0.0295735296, "ft3": 28.316846592,
    },
    "speed": {
        "m/s": 1, "km/h": 1 / 3.6, "mph": 0.44704, "knot": 0.514444444, "ft/s": 0.3048,
        "mach": 340.29,
    },
    "data": {
        "B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4, "PB": 1024**5,
        "bit": 0.125, "Kbit": 128, "Mbit": 131072, "Gbit": 134217728,
        "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3,
    },
    "time": {
        "s": 1, "ms": 0.001, "us": 1e-6, "min": 60, "h": 3600, "day": 86400,
        "week": 604800, "month": 2629800, "year": 31557600,
    },
}

TEMP_UNITS = {"C", "F", "K", "c", "f", "k", "سلسیوس", "فارنهایت", "کلوین"}


def cmd_unit(args) -> None:
    raw_value = args.value
    try:
        value = float(raw_value)
    except ValueError:
        raise SystemExit(f"مقدار عددی نامعتبر: {raw_value}")

    src = args.source
    dst = args.target

    # دما جداگانه محاسبه می‌شود چون تبدیلش خطی نیست
    if src in TEMP_UNITS or dst in TEMP_UNITS:
        s = src[0].upper() if src not in ("سلسیوس", "فارنهایت", "کلوین") else {"سلسیوس": "C", "فارنهایت": "F", "کلوین": "K"}[src]
        d = dst[0].upper() if dst not in ("سلسیوس", "فارنهایت", "کلوین") else {"سلسیوس": "C", "فارنهایت": "F", "کلوین": "K"}[dst]

        celsius = {"C": value, "F": (value - 32) * 5 / 9, "K": value - 273.15}[s]
        result = {"C": celsius, "F": celsius * 9 / 5 + 32, "K": celsius + 273.15}[d]

        names = {"C": "سلسیوس", "F": "فارنهایت", "K": "کلوین"}
        print(head(f"تبدیل دما: {value:g}°{s} -> {result:.2f}°{d}") + "\n")
        print(f"  {value:g} {names[s]}")
        print(f"  {result:.2f} {names[d]}")
        if d == "C":
            feel = "یخبندان" if result <= 0 else ("سرد" if result < 15 else ("معتدل" if result < 25 else ("گرم" if result < 35 else "بسیار گرم")))
            print(f"\n  توصیف: {feel}")
        return

    # پیدا کردن دسته مناسب
    category = None
    for name, table in UNITS.items():
        if src in table and dst in table:
            category = name
            break

    if not category:
        all_units = sorted({u for table in UNITS.values() for u in table})
        raise SystemExit(
            f"واحد «{src}» یا «{dst}» پشتیبانی نمی‌شود یا هم‌دسته نیستند.\n"
            f"واحدهای موجود: {', '.join(all_units)}"
        )

    table = UNITS[category]
    result = value * table[src] / table[dst]

    print(head(f"تبدیل واحد ({category}): {value:g} {src} -> {result:,.6g} {dst}") + "\n")
    print(f"  {value:g} {src} = {result:,.6g} {dst}")
    print()
    print(head("  همین مقدار در واحدهای دیگر:") + "")
    for unit, factor in sorted(table.items(), key=lambda x: x[1]):
        converted = value * table[src] / factor
        if unit == src:
            continue
        if abs(converted) > 1e12 or (abs(converted) < 1e-6 and converted != 0):
            continue
        print(f"    {converted:>16,.6g}  {unit}")


# ================================================================ timestamp
def cmd_timestamp(args) -> None:
    raw = args.value

    if raw is None:
        dt = datetime.now(timezone.utc)
    elif re.fullmatch(r"\d{9,11}", raw.strip()):
        dt = datetime.fromtimestamp(int(raw), tz=timezone.utc)
    elif re.fullmatch(r"\d{13}", raw.strip()):
        dt = datetime.fromtimestamp(int(raw) / 1000, tz=timezone.utc)
    else:
        parsed = None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%Y/%m/%d %H:%M", "%Y/%m/%d"):
            try:
                parsed = datetime.strptime(raw.strip(), fmt)
                break
            except ValueError:
                continue
        if parsed is None:
            raise SystemExit(f"قالب زمان نامعتبر: {raw}")
        dt = parsed.replace(tzinfo=timezone.utc)

    local = dt.astimezone(timezone(timedelta(hours=3, minutes=30)))

    print(head("تبدیل زمان") + "\n")
    print(f"  یونیکس (ثانیه) : {int(dt.timestamp())}")
    print(f"  یونیکس (میلثانیه): {int(dt.timestamp() * 1000)}")
    print()
    print(f"  UTC            : {dt:%Y-%m-%d %H:%M:%S}")
    print(f"  ISO 8601       : {dt.isoformat()}")
    print(f"  RFC 2822       : {dt.strftime('%a, %d %b %Y %H:%M:%S +0000')}")
    print(f"  ایران          : {local:%Y-%m-%d %H:%M:%S}")
    print()
    print(f"  روز هفته        : {dt.strftime('%A')}")
    print(f"  روز سال         : {dt.timetuple().tm_yday}")

    # شمسی
    try:
        sys.path.insert(0, str(Path(__file__).parent.parent / "jalali_calendar"))
        from main import g2j  # type: ignore

        jy, jm, jd = g2j(local.year, local.month, local.day)
        print(f"  شمسی           : {jy}/{jm:02d}/{jd:02d}")
    except Exception:
        pass

    now = datetime.now(timezone.utc)
    delta = dt - now
    print()
    if abs(delta.total_seconds()) < 60:
        print("  نسبت به الان: همین حالا")
    elif delta.total_seconds() > 0:
        print(f"  نسبت به الان: {delta.days} روز آینده")
    else:
        print(f"  نسبت به الان: {abs(delta.days)} روز پیش")


# ================================================================ roman
ROMAN_MAP = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
    (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]


def cmd_roman(args) -> None:
    raw = args.value.strip()

    if raw.isdigit():
        n = int(raw)
        if not 0 < n < 4000:
            raise SystemExit("عدد باید بین ۱ و ۳۹۹۹ باشد.")
        result = ""
        for value, symbol in ROMAN_MAP:
            count, n = divmod(n, value)
            result += symbol * count
        print(head(f"{raw} -> {result}") + "")
        print(f"\n  {raw} به عدد رومی: {result}")
        return

    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    upper = raw.upper()
    if not all(c in values for c in upper):
        raise SystemExit("عدد رومی نامعتبر است (فقط I V X L C D M).")

    total = 0
    prev = 0
    for char in reversed(upper):
        cur = values[char]
        total += -cur if cur < prev else cur
        prev = max(prev, cur)

    print(f"\n  {upper} به عدد: {total}")


# ================================================================ lorem
LOREM = (
    "lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor "
    "incididunt ut labore et dolore magna aliqua ut enim ad minim veniam quis nostrud "
    "exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat duis aute "
    "irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla "
    "pariatur excepteur sint occaecat cupidatat non proident sunt in culpa qui officia "
    "deserunt mollit anim id est laborum"
).split()

PERSIAN_TEXT = (
    "در این روزگار که شتاب زندگی هر روز بیشتر می‌شود، کمتر کسی فرصت می‌کند بایستد و "
    "به آنچه دارد نگاه کند. ما عادت کرده‌ایم به‌جای لذت بردن از لحظه، به فکر لحظه بعد "
    "باشیم و همین است که خستگی هرگز از تنمان بیرون نمی‌رود. شاید راه حل ساده‌تر از "
    "آن باشد که فکر می‌کنیم؛ فقط کافی است گاهی سرعت را کم کنیم و بگذاریم زندگی "
    "به‌اندازه خودش جریان پیدا کند. آن‌وقت است که چیزهایی را می‌بینیم که همیشه "
    "کنارمان بودند و هرگز ندیدیم."
).split()


def cmd_lorem(args) -> None:
    words = PERSIAN_TEXT if args.persian else LOREM
    rng = random.Random(args.seed)

    if args.mode == "paragraphs":
        out = []
        for _ in range(args.count):
            n = rng.randint(args.sentences // 2 or 3, args.sentences or 6)
            sentences = []
            for _ in range(n):
                length = rng.randint(8, 18)
                chunk = [rng.choice(words) for _ in range(length)]
                sentence = " ".join(chunk)
                if args.persian:
                    sentences.append(sentence + ".")
                else:
                    sentences.append(sentence.capitalize() + ".")
            out.append(" ".join(sentences))
        result = "\n\n".join(out)

    elif args.mode == "sentences":
        sentences = []
        for _ in range(args.count):
            length = rng.randint(8, 18)
            chunk = [rng.choice(words) for _ in range(length)]
            sentence = " ".join(chunk)
            sentences.append(sentence + "." if args.persian else sentence.capitalize() + ".")
        result = " ".join(sentences)

    else:
        result = " ".join(rng.choice(words) for _ in range(args.count))

    if args.out:
        Path(args.out).write_text(result, encoding="utf-8")
        print(f"ذخیره شد: {args.out} ({fa(len(result.split()))} کلمه)")
    else:
        print(result)
        print()
        print(head(f"  {fa(len(result.split()))} کلمه  |  {fa(len(result))} کاراکتر"))


# ================================================================ barcode (Code128)
CODE128_PATTERNS = [
    "11011001100", "11001101100", "11001100110", "10010011000", "10010001100",
    "10001001100", "10011001000", "10011000100", "10001100100", "11001001000",
    "11001000100", "11000100100", "10110011100", "10011011100", "10011001110",
    "10111001100", "10011101100", "10011100110", "11001110010", "11001011100",
    "11001001110", "11011100100", "11001110100", "11101101110", "11101001100",
    "11100101100", "11100100110", "11101100100", "11100110100", "11100110010",
    "11011011000", "11011000110", "11000110110", "10100011000", "10001011000",
    "10001000110", "10110001000", "10001101000", "10001100010", "11010001000",
    "11000101000", "11000100010", "10110111000", "10110001110", "10001101110",
    "10111011000", "10111000110", "10001110110", "11101110110", "11010001110",
    "11000101110", "11011101000", "11011100010", "11011101110", "11101011000",
    "11101000110", "11100010110", "11101101000", "11101100010", "11100011010",
    "11101111010", "11001000010", "11110001010", "10100110000", "10100001100",
    "10010110000", "10010000110", "10000101100", "10000100110", "10110010000",
    "10110000100", "10011010000", "10011000010", "10000110100", "10000110010",
    "11000010010", "11001010000", "11110111010", "11000010100", "10001111010",
    "10100111100", "10010111100", "10010011110", "10111100100", "10011110100",
    "10011110010", "11110100100", "11110010100", "11110010010", "11011011110",
    "11011110110", "11110110110", "10101111000", "10100011110", "10001011110",
    "10111101000", "10111100010", "11110101000", "11110100010", "10111011110",
    "10111101110", "11101011110", "11110101110", "11010000100", "11010010000",
    "11010011100", "1100011101011",
]


def cmd_barcode(args) -> None:
    data = args.text
    if not data:
        raise SystemExit("متنی بده برای بارکد.")

    # Code128B
    codes = [104]
    for ch in data:
        idx = ord(ch) - 32
        if not 0 <= idx <= 95:
            raise SystemExit(f"نویسه «{ch}» در Code128B پشتیبانی نمی‌شود (فقط ASCII).")
        codes.append(idx)

    checksum = codes[0]
    for i, code in enumerate(codes[1:], start=1):
        checksum += code * i
    codes.append(checksum % 103)
    codes.append(106)  # stop

    bits = "".join(CODE128_PATTERNS[c] for c in codes)

    module = args.module
    quiet = 10 * module
    height = args.height
    width = len(bits) * module + quiet * 2

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height + 24}" '
        f'viewBox="0 0 {width} {height + 24}">',
        f'<rect width="{width}" height="{height + 24}" fill="#ffffff"/>',
        '<path fill="#000000" d="',
    ]
    for i, bit in enumerate(bits):
        if bit == "1":
            x = quiet + i * module
            parts.append(f"M{x} 0h{module}v{height}h-{module}z")
    parts.append('"/>')
    parts.append(
        f'<text x="{width // 2}" y="{height + 18}" text-anchor="middle" '
        f'font-family="monospace" font-size="14">{data}</text>'
    )
    parts.append("</svg>")

    out = Path(args.out).expanduser() if args.out else Path(f"barcode_{abs(hash(data)) % 100000}.svg")
    out.write_text("".join(parts), encoding="utf-8")

    print(f"بارکد Code128 ساخته شد: {out}")
    print(f"  داده: {data}")
    print(f"  چک‌سام: {checksum % 103}")
    print(f"  عرض: {width}px  |  ارتفاع: {height + 24}px")
    if args.ascii:
        print()
        row = "".join("█" if b == "1" else " " for b in bits)
        for _ in range(6):
            print(row)


# ================================================================ json2ts
def json_to_ts_type(data, name: str = "Root", indent: int = 0) -> str:
    pad = "  " * indent
    if isinstance(data, dict):
        if not data:
            return "Record<string, never>"
        lines = ["{"]
        for key, value in data.items():
            safe_key = key if re.fullmatch(r"[A-Za-z_$][\w$]*", key) else f'"{key}"'
            optional = "?" if value is None else ""
            lines.append(f"{pad}  {safe_key}{optional}: {json_to_ts_type(value, key, indent + 1)};")
        lines.append(pad + "}")
        return "\n".join(lines)

    if isinstance(data, list):
        if not data:
            return "unknown[]"
        types = {json_to_ts_type(item, name, indent) for item in data}
        if len(types) == 1:
            return f"{types.pop()}[]"
        return "(" + " | ".join(sorted(types)) + ")[]"

    if isinstance(data, bool):
        return "boolean"
    if isinstance(data, int):
        return "number"
    if isinstance(data, float):
        return "number"
    if isinstance(data, str):
        return "string"
    if data is None:
        return "null"
    return "unknown"


def cmd_json2ts(args) -> None:
    if args.file:
        raw = Path(args.file).read_text(encoding="utf-8")
    elif args.input:
        raw = args.input
    else:
        raw = sys.stdin.read()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise SystemExit(f"JSON نامعتبر: {e}")

    name = args.name
    body = json_to_ts_type(data, name)
    result = f"export interface {name} {body}\n"

    if args.out:
        Path(args.out).write_text(result, encoding="utf-8")
        print(f"ذخیره شد: {args.out}")
    print(result)


def main() -> None:
    parser = argparse.ArgumentParser(description="جعبه‌ابزار آفلاین — جایگزین سایت‌های آنلاین")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("qr", help="ساخت کد QR")
    p.add_argument("text", nargs="?")
    p.add_argument("--stdin", action="store_true")
    p.add_argument("--out", help="فایل خروجی (.png یا .svg)")
    p.add_argument("--ascii", action="store_true", help="نمایش در ترمینال")
    p.add_argument("--level", default="M", choices=list("LMQHlmqh"), help="سطح تصحیح خطا")
    p.add_argument("--version", type=int, help="نسخه ۱ تا ۱۰")
    p.add_argument("--scale", type=int, default=10, help="اندازه هر ماژول به پیکسل")
    p.add_argument("--quiet", type=int, default=4, help="حاشیه سفید (ماژول)")
    p.add_argument("--invert", action="store_true", help="معکوس کردن رنگ در خروجی متنی")
    p.set_defaults(func=cmd_qr)

    p = sub.add_parser("password", help="تولید رمز عبور")
    p.add_argument("--length", type=int, default=16)
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--digits", action="store_true", default=True)
    p.add_argument("--no-digits", dest="digits", action="store_false")
    p.add_argument("--lower", action="store_true", default=True)
    p.add_argument("--no-lower", dest="lower", action="store_false")
    p.add_argument("--upper", action="store_true", default=True)
    p.add_argument("--no-upper", dest="upper", action="store_false")
    p.add_argument("--symbols", action="store_true", default=True)
    p.add_argument("--no-symbols", dest="symbols", action="store_false")
    p.add_argument("--no-ambiguous", action="store_true", help="حذف نویسه‌های گیج‌کننده مثل l و 1 و O")
    p.add_argument("--require-all", action="store_true", default=True, help="از هر نوع حداقل یکی باشد")
    p.add_argument("--passphrase", action="store_true", help="عبارت عبور از کلمات")
    p.add_argument("--words", type=int, default=4)
    p.add_argument("--separator", default="-")
    p.add_argument("--number", action="store_true", help="افزودن عدد به عبارت عبور")
    p.add_argument("--persian", action="store_true", help="کلمات فارسی")
    p.set_defaults(func=cmd_password)

    p = sub.add_parser("uuid", help="تولید UUID")
    p.add_argument("--version", type=int, default=4, choices=[1, 4, 5])
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--name", help="نام برای UUID نسخه ۵")
    p.add_argument("--short", action="store_true", help="فرمت کوتاه base64")
    p.set_defaults(func=cmd_uuid)

    p = sub.add_parser("hash", help="هش متن یا فایل")
    p.add_argument("input")
    p.add_argument("--algo", default="sha256",
                   choices=["md5", "sha1", "sha256", "sha512", "blake2b", "blake2s", "sha3_256", "all"])
    p.add_argument("--checksum", action="store_true", help="نمایش crc32 و base64")
    p.set_defaults(func=cmd_hash)

    p = sub.add_parser("base64", help="کدگذاری/رمزگشایی Base64")
    p.add_argument("input", nargs="?", default="")
    p.add_argument("--file")
    p.add_argument("--decode", action="store_true")
    p.add_argument("--url", action="store_true", help="فرمت URL-safe")
    p.add_argument("--out", help="ذخیره خروجی دودویی")
    p.add_argument("--wrap", type=int, help="شکستن خطوط هر N کاراکتر")
    p.set_defaults(func=cmd_base64)

    p = sub.add_parser("base", help="تبدیل مبنا")
    p.add_argument("value")
    p.add_argument("--from", dest="from_base", type=int, default=10, help="مبنای مبدأ")
    p.add_argument("--to", type=int, default=16, help="مبنای مقصد")
    p.add_argument("--bits", type=int, help="نمایش دودویی با این تعداد بیت")
    p.set_defaults(func=cmd_base)

    p = sub.add_parser("color", help="ابزار رنگ")
    p.add_argument("color", help="کد رنگ مثل #3498db یا 3498db")
    p.add_argument("--palette", action="store_true", help="نمایش پالت مشتق‌شده")
    p.add_argument("--mix", help="ترکیب با رنگ دیگر")
    p.set_defaults(func=cmd_color)

    p = sub.add_parser("unit", help="تبدیل واحد")
    p.add_argument("value", help="مقدار عددی")
    p.add_argument("source", help="واحد مبدأ")
    p.add_argument("target", help="واحد مقصد")
    p.set_defaults(func=cmd_unit)

    p = sub.add_parser("timestamp", help="تبدیل زمان یونیکس")
    p.add_argument("value", nargs="?", help="یونیکس یا تاریخ؛ خالی = الان")
    p.set_defaults(func=cmd_timestamp)

    p = sub.add_parser("roman", help="اعداد رومی")
    p.add_argument("value")
    p.set_defaults(func=cmd_roman)

    p = sub.add_parser("lorem", help="متن نمونه")
    p.add_argument("--mode", default="paragraphs", choices=["words", "sentences", "paragraphs"])
    p.add_argument("--count", type=int, default=3)
    p.add_argument("--sentences", type=int, default=5)
    p.add_argument("--persian", action="store_true", help="متن نمونه فارسی")
    p.add_argument("--seed", type=int, help="بذر تصادفی برای تکرارپذیری")
    p.add_argument("--out")
    p.set_defaults(func=cmd_lorem)

    p = sub.add_parser("barcode", help="بارکد Code128 به SVG")
    p.add_argument("text")
    p.add_argument("--out")
    p.add_argument("--module", type=int, default=2, help="عرض هر ماژول")
    p.add_argument("--height", type=int, default=80)
    p.add_argument("--ascii", action="store_true", help="نمایش در ترمینال")
    p.set_defaults(func=cmd_barcode)

    p = sub.add_parser("json2ts", help="تبدیل JSON به تایپ تایپ‌اسکریپت")
    p.add_argument("file", nargs="?")
    p.add_argument("--input", help="JSON به‌صورت رشته")
    p.add_argument("--name", default="Root", help="نام اینترفیس")
    p.add_argument("--out")
    p.set_defaults(func=cmd_json2ts)

    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\nلغو شد.")
        sys.exit(130)


if __name__ == "__main__":
    main()
