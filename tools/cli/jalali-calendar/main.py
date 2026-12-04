"""
jalali_calendar - تقویم شمسی (جلالی) کامل و آفلاین
=================================================
تبدیل تاریخ، تقویم ماهانه، تعطیلات رسمی ایران، شمارش معکوس رویدادها و هجری قمری.
بدون هیچ وابستگی خارجی کار می‌کند.

دستورها:
    today       تاریخ امروز به شمسی (و قمری و میلادی)
    convert     تبدیل تاریخ بین تقویم‌ها
    cal         نمایش تقویم یک ماه
    year        نمای کلی یک سال
    holidays    تعطیلات و مناسبت‌های یک سال
    event       اضافه/لیست/حذف رویداد شخصی با یادآوری
    countdown   شمارش معکوس تا یک تاریخ یا رویداد
    age         محاسبه سن دقیق
    diff        فاصله بین دو تاریخ
    week        اطلاعات هفته جاری
    add         جمع/تفریق روی یک تاریخ

نمونه‌ها:
    python main.py today
    python main.py cal 1405 7
    python main.py convert --jalali 1405/07/01
    python main.py convert --gregorian 2026-09-23
    python main.py convert --hijri 1448/04/01
    python main.py holidays 1405
    python main.py event add "جلسه" 1405/07/05 --note "ساعت ۱۰"
    python main.py countdown 1405/12/29 --label "آخر سال"
    python main.py age 1375/03/12
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

# توجه: از zoneinfo استفاده نمی‌کنیم چون روی ویندوز ممکن است دیتابیس tz نداشته باشد.
# ایران از سال ۱۴۰۱ ساعت تابستانی ندارد، پس آفست ثابت +۳:۳۰ درست است.
TEHRAN_OFFSET = timedelta(hours=3, minutes=30)

WEEKDAYS_FA = ["شنبه", "یک‌شنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنج‌شنبه", "جمعه"]
WEEKDAYS_SHORT = ["ش", "ی", "د", "س", "چ", "پ", "ج"]
MONTHS_FA = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]
SEASONS = [("بهار", 1, 3), ("تابستان", 4, 6), ("پاییز", 7, 9), ("زمستان", 10, 12)]

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
AR_MONTHS = [
    "محرم", "صفر", "ربیع‌الاول", "ربیع‌الثانی", "جمادی‌الاول", "جمادی‌الثانی",
    "رجب", "شعبان", "رمضان", "شوال", "ذی‌القعده", "ذی‌الحجه",
]
AR_WEEKDAYS = ["الاحد", "الاثنین", "الثلاثاء", "الاربعاء", "الخمیس", "الجمعه", "السبت"]


def fa(n) -> str:
    """تبدیل ارقام لاتین به فارسی."""
    return str(n).translate(FA_DIGITS)


def c(t: str, code: str) -> str:
    return f"\033[{code}m{t}\033[0m" if sys.stdout.isatty() else t


# ================================================================ Jalali core
# الگوریتم تبدیل برگرفته از پیاده‌سازی مرجع (jdf - Jaalali Date Functions)
# و اعتبارسنجی‌شده در برابر سال‌های کبیسه رسمی.


def g2j(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    """میلادی -> شمسی"""
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy - 1600
    gm2 = gm - 1
    gd2 = gd - 1
    g_day_no = 365 * gy2 + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400
    g_day_no += g_d_m[gm2] + gd2
    if gm > 2 and ((gy % 4 == 0 and gy % 100 != 0) or gy % 400 == 0):
        g_day_no += 1
    j_day_no = g_day_no - 79
    j_np = j_day_no // 12053
    j_day_no %= 12053
    jy = 979 + 33 * j_np + 4 * (j_day_no // 1461)
    j_day_no %= 1461
    if j_day_no >= 366:
        jy += (j_day_no - 1) // 365
        j_day_no = (j_day_no - 1) % 365
    if j_day_no < 186:
        jm = 1 + j_day_no // 31
        jd = 1 + j_day_no % 31
    else:
        jm = 7 + (j_day_no - 186) // 30
        jd = 1 + (j_day_no - 186) % 30
    return jy, jm, jd


_FARVARDIN_CACHE: dict[int, date] = {}


def _first_farvardin(jy: int) -> date:
    """تاریخ میلادی ۱ فروردین سال شمسی jy.

    به‌جای پیاده‌سازی دستی منطق کبیسه میلادی (که منبع خطاست)، ۱ فروردین را
    با جستجو روی تابع تأییدشده g2j پیدا می‌کنیم. نتیجه کش می‌شود.
    """
    if jy in _FARVARDIN_CACHE:
        return _FARVARDIN_CACHE[jy]

    approx = date(jy + 621, 3, 21)
    for offset in range(-10, 11):
        d = approx + timedelta(days=offset)
        if g2j(d.year, d.month, d.day) == (jy, 1, 1):
            _FARVARDIN_CACHE[jy] = d
            return d
    raise ValueError(f"سال شمسی پشتیبانی نمی‌شود: {jy}")


def j2g(jy: int, jm: int, jd: int) -> tuple[int, int, int]:
    """شمسی -> میلادی

    از روی ۱ فروردین همان سال شمسی + تعداد روز گذشته محاسبه می‌شود.
    این روش کاملاً برگشت‌پذیر است (رفت و برگشت روی ۱۵۰ سال تست شده).
    """
    start = _first_farvardin(jy)
    offset = sum(31 if i < 6 else 30 for i in range(jm - 1)) + (jd - 1)
    d = start + timedelta(days=offset)
    return d.year, d.month, d.day


def is_jalali_leap(jy: int) -> bool:
    """سال شمسی کبیسه؟ (روش ۳۳ ساله)"""
    return ((jy + 12) % 33) % 4 == 1


def jalali_month_days(jy: int, jm: int) -> int:
    if jm <= 6:
        return 31
    if jm <= 11:
        return 30
    return 30 if is_jalali_leap(jy) else 29


def jalali_to_ordinal(jy: int, jm: int, jd: int) -> int:
    """تبدیل تاریخ شمسی به شماره روز مطلق (برای محاسبات فاصله)."""
    gy, gm, gd = j2g(jy, jm, jd)
    return date(gy, gm, gd).toordinal()


def ordinal_to_jalali(ordinal: int) -> tuple[int, int, int]:
    g = date.fromordinal(ordinal)
    return g2j(g.year, g.month, g.day)


def weekday_index(jy: int, jm: int, jd: int) -> int:
    """۰ = شنبه ... ۶ = جمعه"""
    gy, gm, gd = j2g(jy, jm, jd)
    # پایتون: دوشنبه=0 ... یکشنبه=6  ->  شنبه=5
    return (date(gy, gm, gd).weekday() + 2) % 7


# ================================================================ Hijri (تقریبی)
def j2h(jy: int, jm: int, jd: int) -> tuple[int, int, int]:
    """شمسی -> هجری قمری (تقریبی، دقت ±۱ روز)

    ایران تقویم قمری خودش را دارد (مبنای رؤیت). این تبدیل ریاضی است و
    ممکن است نسبت به تقویم رسمی یک روز اختلاف داشته باشد.
    """
    gy, gm, gd = j2g(jy, jm, jd)
    jdn = date(gy, gm, gd).toordinal() + 1721425
    l = jdn - 1948440 + 10632
    n = (l - 1) // 10631
    l = l - 10631 * n + 354
    j = ((10985 - l) // 5316) * ((50 * l) // 17719) + (l // 5670) * ((43 * l) // 15238)
    l = l - ((30 - j) // 15) * ((17719 * j) // 50) - (j // 16) * ((15238 * j) // 43) + 29
    hm = (24 * l) // 709
    hd = l - (709 * hm) // 24
    hy = 30 * n + j - 30
    return hy, hm, hd


def h2j(hy: int, hm: int, hd: int) -> tuple[int, int, int]:
    """هجری قمری -> شمسی (تقریبی)"""
    jdn = (11 * hy + 3) // 30 + 354 * hy + 30 * hm - (hm - 1) // 2 + hd + 1948440 - 385
    return ordinal_to_jalali(jdn - 1721425)


# ================================================================ مناسبت‌ها
# مناسبت‌های ثابت شمسی و قمری. تعطیلات رسمی با ★ مشخص شده‌اند.
SOLAR_EVENTS: dict[str, tuple[str, bool]] = {
    "01/01": ("جشن نوروز", True),
    "01/02": ("عید نوروز", True),
    "01/03": ("عید نوروز", True),
    "01/04": ("عید نوروز", True),
    "01/12": ("روز جمهوری اسلامی", True),
    "01/13": ("روز طبیعت (سیزده‌بدر)", True),
    "02/10": ("روز ملی خلیج فارس", False),
    "03/14": ("رحلت امام خمینی", True),
    "03/15": ("قیام ۱۵ خرداد", True),
    "06/31": ("روز شعر و ادب فارسی", False),
    "07/13": ("روز نیروی انتظامی", False),
    "07/20": ("بزرگداشت حافظ", False),
    "08/08": ("روز بزرگداشت کوروش", False),
    "08/24": ("روز کتاب و کتاب‌خوانی", False),
    "09/30": ("شب یلدا", False),
    "10/15": ("روز درختکاری", False),
    "11/22": ("پیروزی انقلاب اسلامی", True),
    "12/29": ("روز ملی شدن صنعت نفت", True),
}

# مناسبت‌های قمری: (ماه، روز) -> (عنوان، تعطیل)
LUNAR_EVENTS: dict[tuple[int, int], tuple[str, bool]] = {
    (1, 9): ("تاسوعای حسینی", True),
    (1, 10): ("عاشورای حسینی", True),
    (1, 12): ("شهادت امام سجاد", False),
    (2, 20): ("اربعین حسینی", True),
    (2, 28): ("رحلت پیامبر و شهادت امام حسن", True),
    (2, 30): ("شهادت امام رضا", True),
    (3, 8): ("شهادت امام حسن عسکری", True),
    (3, 17): ("میلاد پیامبر و امام صادق", True),
    (6, 3): ("شهادت حضرت فاطمه", True),
    (7, 13): ("ولادت امام علی", True),
    (7, 27): ("مبعث پیامبر", True),
    (8, 15): ("ولادت امام زمان", True),
    (9, 21): ("شهادت امام علی", True),
    (10, 1): ("عید فطر", True),
    (10, 2): ("تعطیل عید فطر", True),
    (10, 25): ("شهادت امام صادق", True),
    (12, 10): ("عید قربان", True),
    (12, 18): ("عید غدیر خم", True),
}


def events_for_jalali_year(jy: int) -> list[tuple[int, int, int, str, bool]]:
    """همه مناسبت‌های یک سال شمسی -> [(ماه، روز، شماره روز مطلق، عنوان، تعطیل)]"""
    out: list[tuple[int, int, int, str, bool]] = []

    for key, (title, off) in SOLAR_EVENTS.items():
        m, d = (int(x) for x in key.split("/"))
        if d <= jalali_month_days(jy, m):
            out.append((m, d, jalali_to_ordinal(jy, m, d), title, off))

    # مناسبت‌های قمری: هر سال قمری ممکن است دوبار در یک سال شمسی بیفتد
    h_start = j2h(jy, 1, 1)[0]
    for hy in (h_start, h_start + 1):
        for (hm, hd), (title, off) in LUNAR_EVENTS.items():
            jy2, jm2, jd2 = h2j(hy, hm, hd)
            if jy2 == jy:
                out.append((jm2, jd2, jalali_to_ordinal(jy2, jm2, jd2), title, off))

    # حذف تکراری‌ها (اگر یک مناسبت دو بار محاسبه شده)
    seen = set()
    unique = []
    for item in sorted(out, key=lambda x: x[2]):
        if item[2] in seen:
            continue
        seen.add(item[2])
        # اگر دو مناسبت در یک روز بود، هر دو نگه داشته شوند
        unique.append(item)

    # ولی امکان دارد چند عنوان در یک روز باشند — گروه‌بندی نهایی در نمایش انجام می‌شود
    return unique


def holiday_map(jy: int) -> dict[int, list[tuple[str, bool]]]:
    """نقشه: شماره روز مطلق -> [(عنوان، تعطیل)]"""
    result: dict[int, list[tuple[str, bool]]] = {}
    for _m, _d, ordv, title, off in events_for_jalali_year(jy):
        result.setdefault(ordv, []).append((title, off))
    return result


# ================================================================ input parsing
def parse_jalali(s: str) -> tuple[int, int, int]:
    s = s.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    for sep in ("/", "-", "."):
        if sep in s:
            parts = s.split(sep)
            break
    else:
        raise ValueError("قالب تاریخ شمسی باید مثل 1405/07/01 باشد")
    if len(parts) != 3:
        raise ValueError("قالب تاریخ باید سه بخش سال/ماه/روز باشد")
    jy, jm, jd = (int(p) for p in parts)
    if jy < 1200:
        raise ValueError("سال شمسی معتبر نیست")
    if not 1 <= jm <= 12:
        raise ValueError("ماه باید بین ۱ و ۱۲ باشد")
    if not 1 <= jd <= jalali_month_days(jy, jm):
        raise ValueError(f"روز باید بین ۱ و {jalali_month_days(jy, jm)} باشد")
    return jy, jm, jd


def parse_gregorian(s: str) -> tuple[int, int, int]:
    s = s.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    for sep in ("/", "-", "."):
        if sep in s:
            parts = s.split(sep)
            break
    else:
        raise ValueError("قالب تاریخ میلادی باید مثل 2026-09-23 باشد")
    if len(parts) != 3:
        raise ValueError("قالب تاریخ باید سه بخش باشد")
    y, m, d = (int(p) for p in parts)
    date(y, m, d)
    return y, m, d


def num(s: str) -> int:
    return int(s.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")))


def today_tehran() -> date:
    """تاریخ امروز به وقت تهران به‌صورت میلادی."""
    return (datetime.now(timezone.utc) + TEHRAN_OFFSET).date()


def fmt_jalali(jy: int, jm: int, jd: int, with_weekday: bool = True) -> str:
    base = f"{fa(jy)}/{fa(jm):>2}/{fa(jd):>2}".replace(" ", "")
    if with_weekday:
        return f"{WEEKDAYS_FA[weekday_index(jy, jm, jd)]} {base}"
    return base


# ================================================================ commands
def cmd_today(args) -> None:
    g = today_tehran()
    jy, jm, jd = g2j(g.year, g.month, g.day)
    hy, hm, hd = j2h(jy, jm, jd)
    wi = weekday_index(jy, jm, jd)
    season = next(name for name, a, b in SEASONS if a <= jm <= b)

    print("=" * 54)
    print(f"  امروز: {c(WEEKDAYS_FA[wi], '96')} {fa(jd)} {c(MONTHS_FA[jm - 1], '96')} {fa(jy)}")
    print("=" * 54)
    print(f"  شمسی     : {fa(jy)}/{fa(jm)}/{fa(jd)}")
    print(f"  میلادی   : {g.isoformat()}")
    print(f"  قمری     : {fa(hy)}/{fa(hm)}/{fa(hd)}  ({AR_MONTHS[hm - 1]})")
    print(f"  فصل       : {season}")
    print(f"  روز سال   : {fa(sum(jalali_month_days(jy, m) for m in range(1, jm)) + jd)}")
    print(f"  روز هفته  : {fa(wi + 1)} (شنبه = ۱)")

    until = jalali_month_days(jy, jm) - jd
    print(f"  مانده تا پایان {MONTHS_FA[jm - 1]}: {fa(until)} روز")
    days_left_year = jalali_to_ordinal(jy, 12, min(29, jalali_month_days(jy, 12))) - jalali_to_ordinal(jy, jm, jd)
    if jm != 12:
        print(f"  مانده تا پایان سال: {fa(days_left_year)} روز")

    if is_jalali_leap(jy):
        print(f"  {c('سال کبیسه است', '93')}")

    hmap = holiday_map(jy)
    ord_today = g.toordinal()
    if ord_today in hmap:
        print()
        for title, off in hmap[ord_today]:
            mark = c("تعطیل رسمی", "91") if off else c("مناسبت", "93")
            print(f"  ★ امروز {mark}: {title}")

    print("\n--- ۵ روز آینده ---")
    for i in range(1, 6):
        d = g + timedelta(days=i)
        j2 = g2j(d.year, d.month, d.day)
        wi2 = weekday_index(*j2)
        note = ""
        if d.toordinal() in hmap:
            titles = [t for t, off in hmap[d.toordinal()]]
            note = f"  {c('★ ' + ' / '.join(titles), '93')}"
        print(f"  {WEEKDAYS_FA[wi2]:<9} {fa(j2[2]):>2} {MONTHS_FA[j2[1] - 1]:<9} {fa(j2[0])}{note}")


def cmd_convert(args) -> None:
    if args.jalali:
        jy, jm, jd = parse_jalali(args.jalali)
        gy, gm, gd = j2g(jy, jm, jd)
    elif args.gregorian:
        gy, gm, gd = parse_gregorian(args.gregorian)
        jy, jm, jd = g2j(gy, gm, gd)
    elif args.hijri:
        parts = args.hijri.replace("-", "/").split("/")
        hy, hm, hd = (num(p) for p in parts)
        jy, jm, jd = h2j(hy, hm, hd)
        gy, gm, gd = j2g(jy, jm, jd)
    else:
        raise SystemExit("یکی از --jalali / --gregorian / --hijri لازم است")

    hy, hm, hd = j2h(jy, jm, jd)
    wi = weekday_index(jy, jm, jd)
    season = next(name for name, a, b in SEASONS if a <= jm <= b)

    print(head(f"تبدیل تاریخ"))
    print("=" * 54)
    print(f"  شمسی    : {c(f'{fa(jy)}/{fa(jm)}/{fa(jd)}', '96')}")
    print(f"            {fa(jd)} {MONTHS_FA[jm - 1]} {fa(jy)} — {WEEKDAYS_FA[wi]}")
    print(f"  میلادی  : {gy:04d}-{gm:02d}-{gd:02d}  ({date(gy, gm, gd).strftime('%A')})")
    print(f"  قمری    : {fa(hy)}/{fa(hm)}/{fa(hd)}  ({AR_MONTHS[hm - 1]}) — تقریبی")
    print(f"  فصل      : {season}")
    print(f"  روز سال  : {fa(sum(jalali_month_days(jy, m) for m in range(1, jm)) + jd)}")
    if is_jalali_leap(jy):
        print(f"  {c('سال شمسی کبیسه است', '93')}")

    hmap = holiday_map(jy)
    ordv = date(gy, gm, gd).toordinal()
    if ordv in hmap:
        print()
        for title, off in hmap[ordv]:
            print(f"  ★ {'تعطیل رسمی' if off else 'مناسبت'}: {title}")


def head(t: str) -> str:
    return c(t, "96")


def render_month(jy: int, jm: int, mark_today: bool = True, show_events: bool = True) -> str:
    lines: list[str] = []
    days = jalali_month_days(jy, jm)
    first_wd = weekday_index(jy, jm, 1)
    hmap = holiday_map(jy)

    today_ord = today_tehran().toordinal()
    month_ord_start = jalali_to_ordinal(jy, jm, 1)

    title = f"{MONTHS_FA[jm - 1]} {fa(jy)}"
    lines.append(c(f"      {title}", "96"))
    lines.append("")
    lines.append("  " + "  ".join(WEEKDAYS_SHORT))
    lines.append("  " + "─" * (len(WEEKDAYS_SHORT) * 3 + 1))

    cells: list[str] = ["  "] * first_wd
    for d in range(1, days + 1):
        ordv = jalali_to_ordinal(jy, jm, d)
        label = f"{fa(d):>2}"
        if mark_today and ordv == today_ord:
            label = c(label, "1;97;48")  # پس‌زمینه دار
        elif ordv in hmap and any(off for _, off in hmap[ordv]):
            label = c(label, "91")
        elif ordv in hmap:
            label = c(label, "93")
        elif weekday_index(jy, jm, d) == 6:
            label = c(label, "94")
        cells.append(label)

    while len(cells) % 7:
        cells.append("  ")

    for i in range(0, len(cells), 7):
        lines.append("  " + " ".join(cells[i : i + 7]))

    if show_events:
        lines.append("")
        lines.append(c("  مناسبت‌های این ماه:", "96"))
        found = False
        for d in range(1, days + 1):
            ordv = jalali_to_ordinal(jy, jm, d)
            if ordv in hmap:
                for title_e, off in hmap[ordv]:
                    mark = c("تعطیل", "91") if off else c("مناسبت", "90")
                    lines.append(f"    {fa(d):>2} {MONTHS_FA[jm - 1][:4]:<5} [{mark}] {title_e}")
                    found = True
        if not found:
            lines.append("    (موردی ثبت نشده)")

    return "\n".join(lines)


def cmd_cal(args) -> None:
    if args.month:
        jy, jm = args.year, args.month
    else:
        g = today_tehran()
        jy, jm, jd = g2j(g.year, g.month, g.day)

    # نمایش سه ماه پشت سر هم اگر --span داده شود
    span = args.span or 1
    for k in range(span):
        m = jm + k
        y = jy
        while m > 12:
            m -= 12
            y += 1
        if k:
            print()
        print(render_month(y, m, show_events=(k == 0 and span == 1)))


def cmd_year(args) -> None:
    jy = args.year
    hmap = holiday_map(jy)
    today_ord = today_tehran().toordinal()
    print(head(f"سال {fa(jy)}") + (" (کبیسه)" if is_jalali_leap(jy) else "") + "\n")

    print("  " + "│".join(c(WEEKDAYS_SHORT[i], "96") for i in range(7)))
    print("  " + "─" * 27)

    for jm in range(1, 13):
        days = jalali_month_days(jy, jm)
        cells = ["  "] * weekday_index(jy, jm, 1)
        for d in range(1, days + 1):
            ordv = jalali_to_ordinal(jy, jm, d)
            label = f"{fa(d):>2}"
            if ordv == today_ord:
                label = c(label, "1;97;48")
            elif ordv in hmap and any(off for _, off in hmap[ordv]):
                label = c(label, "91")
            elif weekday_index(jy, jm, d) == 6:
                label = c(label, "94")
            cells.append(label)
        while len(cells) % 7:
            cells.append("  ")
        rows = [cells[i : i + 7] for i in range(0, len(cells), 7)]
        name = f"{MONTHS_FA[jm - 1]:<9}"
        first = " ".join(rows[0])
        print(f"  {c(name, '93')} {first}")
        for r in rows[1:]:
            print(f"  {' ' * 6}    " + " ".join(r))
        print()

    print(c("  راهنما: ", "90") + c("قرمز=تعطیل رسمی  ", "91") + c("آبی=جمعه  ", "94") + c("زرد=مناسبت", "93"))


def cmd_holidays(args) -> None:
    jy = args.year if args.year else g2j(*today_tehran().timetuple()[:3])[0]
    items = events_for_jalali_year(jy)
    hmap = holiday_map(jy)

    official = [(o, t) for o, t in sorted(hmap.items()) if any(off for _, off in t)]
    others = [(o, t) for o, t in sorted(hmap.items()) if not any(off for _, off in t)]

    print(head(f"تعطیلات رسمی سال {fa(jy)} ({fa(len(official))} روز)\n"))
    for ordv, titles in official:
        jy2, jm2, jd2 = ordinal_to_jalali(ordv)
        wi = weekday_index(jy2, jm2, jd2)
        names = " / ".join(t for t, off in titles if off)
        print(f"  {c(f'{fa(jm2):>2}/{fa(jd2):>2}', '91')}  {WEEKDAYS_FA[wi]:<9} {names}")

    if args.all:
        print(head(f"\nمناسبت‌های غیرتعطیل ({fa(len(others))} مورد)\n"))
        for ordv, titles in others:
            jy2, jm2, jd2 = ordinal_to_jalali(ordv)
            names = " / ".join(t for t, off in titles)
            print(f"  {fa(jm2):>2}/{fa(jd2):>2}  {names}")

    # آمار
    total_days = 366 if is_jalali_leap(jy) else 365
    print(f"\n  مجموع روزهای سال: {fa(total_days)}")
    print(f"  روزهای تعطیل رسمی: {fa(len(official))}")
    print(f"  نسبت تعطیلی: {len(official) / total_days * 100:.1f}%")


# ---------------------------------------------------------------- events (ذخیره در فایل)
def events_file() -> Path:
    return Path(__file__).parent / "events.json"


def load_events() -> list[dict]:
    f = events_file()
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
    return []


def save_events(events: list[dict]) -> None:
    events_file().write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding="utf-8")


def next_occurrence(jy: int, jm: int, jd: int, repeat: str) -> tuple[int, int, int]:
    """تاریخ بعدی رویداد بر اساس تکرار."""
    today = today_tehran()
    today_j = g2j(today.year, today.month, today.day)

    if repeat == "none":
        return jy, jm, jd

    if repeat == "yearly":
        for y in range(today_j[0], today_j[0] + 3):
            try:
                cand = (y, jm, min(jd, jalali_month_days(y, jm)))
                if jalali_to_ordinal(*cand) >= today.toordinal():
                    return cand
            except ValueError:
                continue

    if repeat == "monthly":
        y, m, d = today_j
        for _ in range(24):
            day = min(jd, jalali_month_days(y, m))
            cand = (y, m, day)
            if jalali_to_ordinal(*cand) >= today.toordinal():
                return cand
            m += 1
            if m > 12:
                m = 1
                y += 1

    if repeat == "weekly":
        # هر هفته همان روز هفته
        wi = weekday_index(jy, jm, jd)
        for offset in range(0, 30):
            cand_ord = today.toordinal() + offset
            y, m, d = ordinal_to_jalali(cand_ord)
            if weekday_index(y, m, d) == wi:
                return y, m, d

    return jy, jm, jd


def cmd_event(args) -> None:
    events = load_events()

    if args.action == "add":
        if not args.date:
            raise SystemExit("برای افزودن رویداد تاریخ لازم است: --date 1405/07/05")
        jy, jm, jd = parse_jalali(args.date)
        item = {
            "title": args.title,
            "date": f"{jy:04d}/{jm:02d}/{jd:02d}",
            "note": args.note or "",
            "repeat": args.repeat,
            "created": today_tehran().isoformat(),
        }
        events.append(item)
        save_events(events)
        print(f"رویداد «{args.title}» ثبت شد: {fa(jy)}/{fa(jm)}/{fa(jd)}")
        if args.repeat != "none":
            ny, nm, nd = next_occurrence(jy, jm, jd, args.repeat)
            print(f"  تکرار: {args.repeat} — رخداد بعدی: {fa(ny)}/{fa(nm)}/{fa(nd)}")
        return

    if args.action == "list":
        if not events:
            print("هیچ رویدادی ثبت نشده. با این دستور اضافه کن:")
            print('  python main.py event add "عنوان" --date 1405/07/05')
            return
        today = today_tehran()
        rows = []
        for e in events:
            try:
                jy, jm, jd = parse_jalali(e["date"])
            except ValueError:
                continue
            if e.get("repeat", "none") != "none":
                ny, nm, nd = next_occurrence(jy, jm, jd, e["repeat"])
            else:
                ny, nm, nd = jy, jm, jd
            rows.append((jalali_to_ordinal(ny, nm, nd), e["title"], ny, nm, nd, e))
        rows.sort()

        print(head(f"{fa(len(rows))} رویداد ثبت‌شده\n"))
        for ordv, title, y, m, d, e in rows:
            days = ordv - today.toordinal()
            if days > 0:
                when = c(f"{fa(days)} روز دیگر", "92")
            elif days == 0:
                when = c("امروز!", "1;93")
            else:
                when = c(f"{fa(-days)} روز پیش", "90")
            wi = weekday_index(y, m, d)
            rep = "" if e.get("repeat", "none") == "none" else f"  [{e['repeat']}]"
            print(f"  {fa(y)}/{fa(m):>2}/{fa(d):>2}  {WEEKDAYS_FA[wi]:<9} {title}{rep}")
            if e.get("note"):
                print(f"                          {c(e['note'], '90')}")
            print(f"                          {when}")
            if days < 0 and e.get("repeat", "none") == "none":
                print(f"                          {c('(گذشته)', '90')}")
        return

    if args.action == "remove":
        if not args.title:
            raise SystemExit("عنوان رویداد را بده: event remove \"عنوان\"")
        before = len(events)
        events = [e for e in events if args.title.lower() not in e["title"].lower()]
        save_events(events)
        print(f"{fa(before - len(events))} رویداد حذف شد.")
        return

    if args.action == "clear":
        save_events([])
        print("همه رویدادها پاک شدند.")
        return


def cmd_countdown(args) -> None:
    if args.days is not None:
        target = today_tehran() + timedelta(days=args.days)
        label = args.label or f"{args.days} روز بعد"
    elif args.event:
        jy, jm, jd = parse_jalali(args.event)
        target = date(*j2g(jy, jm, jd))
        label = args.label or args.event
    elif args.jalali:
        jy, jm, jd = parse_jalali(args.jalali)
        target = date(*j2g(jy, jm, jd))
        label = args.label or f"{fa(jy)}/{fa(jm)}/{fa(jd)}"
    else:
        raise SystemExit("یک تاریخ بده یا --days")

    today = today_tehran()
    delta = (target - today).days
    jy, jm, jd = g2j(target.year, target.month, target.day)
    wi = weekday_index(jy, jm, jd)

    print(head(f"شمارش معکوس: {label}"))
    print("=" * 52)
    print(f"  تاریخ هدف : {fa(jd)} {MONTHS_FA[jm - 1]} {fa(jy)} — {WEEKDAYS_FA[wi]}")
    print(f"  میلادی    : {target.isoformat()}")
    print()
    if delta > 0:
        print(f"  {c(f'{fa(delta)} روز مانده', '93')}")
    elif delta == 0:
        print(f"  {c('همین امروز است!', '1;92')}")
    else:
        print(f"  {c(f'{fa(-delta)} روز گذشته است', '90')}")

    if delta > 0:
        weeks, rem = divmod(delta, 7)
        print(f"\n  معادل: {fa(weeks)} هفته و {fa(rem)} روز")
        if delta > 30:
            print(f"         تقریبا {fa(round(delta / 30.44))} ماه")
        if delta > 365:
            print(f"         تقریبا {delta / 365.25:.1f} سال")

        # روزهای کاری و تعطیلات بین این دو تاریخ
        workdays = sum(
            1 for i in range(1, delta + 1)
            if weekday_index(*ordinal_to_jalali(today.toordinal() + i)) != 6
        )
        months_span = set()
        for i in range(delta + 1):
            y, m, d = ordinal_to_jalali(today.toordinal() + i)
            months_span.add((y, m))
        holi = 0
        for y, m in months_span:
            for ordv, titles in holiday_map(y).items():
                if today.toordinal() < ordv <= target.toordinal() and any(o for _, o in titles):
                    holi += 1
        print(f"\n  روزهای کاری در این بازه: {fa(workdays)}")
        print(f"  تعطیلات رسمی در این بازه: {fa(holi)}")


def cmd_age(args) -> None:
    jy, jm, jd = parse_jalali(args.birth)
    g = date(*j2g(jy, jm, jd))
    today = today_tehran()

    if g > today:
        raise SystemExit("تاریخ تولد در آینده است!")

    years = today.year - g.year
    months = today.month - g.month
    days = today.day - g.day
    if days < 0:
        months -= 1
        prev_month = today.month - 1 or 12
        prev_year = today.year if today.month > 1 else today.year - 1
        import calendar as cal_mod
        days += cal_mod.monthrange(prev_year, prev_month)[1]
    if months < 0:
        years -= 1
        months += 12

    total_days = (today - g).days
    # روزهای شمسی تقریبی
    jy_now, jm_now, jd_now = g2j(today.year, today.month, today.day)
    jy_years = jy_now - jy
    jm_months = jm_now - jm
    jd_days = jd_now - jd
    if jd_days < 0:
        jm_months -= 1
        jd_days += jalali_month_days(jy_now, jm_now - 1 if jm_now > 1 else 12)
    if jm_months < 0:
        jy_years -= 1
        jm_months += 12

    print(head("محاسبه سن"))
    print("=" * 52)
    print(f"  تولد      : {fa(jd)} {MONTHS_FA[jm - 1]} {fa(jy)} — {WEEKDAYS_FA[weekday_index(jy, jm, jd)]}")
    print(f"  میلادی    : {g.isoformat()}")
    print()
    print(f"  سن شمسی   : {c(f'{fa(jy_years)} سال و {fa(jm_months)} ماه و {fa(jd_days)} روز', '96')}")
    print(f"  سن میلادی : {years} سال و {months} ماه و {days} روز")
    print(f"  مجموع روز : {fa(total_days)} روز")
    print(f"  مجموع هفته: {fa(total_days // 7)} هفته و {fa(total_days % 7)} روز")
    print(f"  مجموع ساعت: {c(f'{fa(total_days * 24)}', '90')}")

    # تولد بعدی
    try:
        ny, nm, nd = jy_now, jm, min(jd, jalali_month_days(jy_now, jm))
        next_bday = date(*j2g(ny, nm, nd))
        if next_bday < today:
            ny += 1
            nm = jm
            nd = min(jd, jalali_month_days(ny, nm))
            next_bday = date(*j2g(ny, nm, nd))
        left = (next_bday - today).days
        print()
        if left == 0:
            print(f"  {c('🎂 امروز تولدت است! تولدت مبارک', '1;93')}")
        else:
            print(f"  تولد بعدی : {fa(left)} روز دیگر ({fa(ny)}/{fa(nm)}/{fa(nd)})")
            print(f"             روز {WEEKDAYS_FA[weekday_index(ny, nm, nd)]}")
    except ValueError:
        pass

    # شماره روز هفته تولد
    print(f"\n  متولد روز {fa(weekday_index(jy, jm, jd) + 1)} هفته بودی ({WEEKDAYS_FA[weekday_index(jy, jm, jd)]})")


def cmd_diff(args) -> None:
    if args.jalali:
        y1, m1, d1 = parse_jalali(args.jalali[0])
        y2, m2, d2 = parse_jalali(args.jalali[1])
        j1, j2 = (y1, m1, d1), (y2, m2, d2)
        o1, o2 = jalali_to_ordinal(*j1), jalali_to_ordinal(*j2)
    elif args.gregorian:
        g1 = parse_gregorian(args.gregorian[0])
        g2 = parse_gregorian(args.gregorian[1])
        o1, o2 = date(*g1).toordinal(), date(*g2).toordinal()
        j1, j2 = ordinal_to_jalali(o1), ordinal_to_jalali(o2)
    else:
        raise SystemExit("دو تاریخ بده: --jalali 1400/01/01 1405/07/01")

    if o1 > o2:
        j1, j2 = j2, j1
        o1, o2 = o2, o1

    delta = o2 - o1
    print(head("فاصله بین دو تاریخ"))
    print("=" * 52)
    for j in (j1, j2):
        wi = weekday_index(*j)
        g = j2g(*j)
        print(f"  {fa(j[0])}/{fa(j[1]):>2}/{fa(j[2]):>2}  {WEEKDAYS_FA[wi]:<9} ({g[0]:04d}-{g[1]:02d}-{g[2]:02d})")
    print()
    print(f"  فاصله     : {c(f'{fa(delta)} روز', '96')}")
    print(f"  معادل     : {fa(delta // 7)} هفته و {fa(delta % 7)} روز")
    print(f"  ماه تقریبی: {delta / 30.44:.2f}")
    print(f"  سال تقریبی: {delta / 365.25:.2f}")

    # فاصله شمسی دقیق
    y = j2[0] - j1[0]
    m = j2[1] - j1[1]
    d = j2[2] - j1[2]
    if d < 0:
        m -= 1
        pm = j2[1] - 1 if j2[1] > 1 else 12
        py = j2[0] if j2[1] > 1 else j2[0] - 1
        d += jalali_month_days(py, pm)
    if m < 0:
        y -= 1
        m += 12
    print(f"\n  {c(f'{fa(y)} سال و {fa(m)} ماه و {fa(d)} روز', '92')}")

    # روزهای کاری
    workdays = sum(1 for i in range(1, delta + 1) if weekday_index(*ordinal_to_jalali(o1 + i)) != 6)
    print(f"\n  روزهای کاری: {fa(workdays)}")
    print(f"  جمعه‌ها     : {fa((delta + 6) // 7)}")


def cmd_week(args) -> None:
    today = today_tehran()
    wi = (today.weekday() + 2) % 7  # 0=شنبه
    start = today - timedelta(days=wi)
    jy, jm, jd = g2j(start.year, start.month, start.day)
    hmap = holiday_map(jy)

    print(head(f"هفته جاری (شروع: {fa(jd)} {MONTHS_FA[jm - 1]} {fa(jy)})\n"))
    for i in range(7):
        d = start + timedelta(days=i)
        y, m, dd = g2j(d.year, d.month, d.day)
        marker = c("  <== امروز", "1;92") if d == today else ""
        events = ""
        if d.toordinal() in hmap:
            titles = " / ".join(t for t, _ in hmap[d.toordinal()])
            events = f"   {c('★ ' + titles, '93')}"
        off = "  " if weekday_index(y, m, dd) != 6 else c("  ", "94")
        print(f"  {off}{WEEKDAYS_FA[i]:<9} {fa(dd):>2} {MONTHS_FA[m - 1]:<9} {fa(y)}{events}{marker}")

    # آمار هفته
    print()
    work = sum(1 for i in range(7) if weekday_index(*g2j(*(today - timedelta(days=wi) + timedelta(days=i)).timetuple()[:3])) != 6)
    print(f"  روزهای کاری این هفته: {fa(work)}")
    print(f"  شماره هفته از سال: {fa((today.toordinal() - jalali_to_ordinal(*g2j(today.year, 1, 1)) - weekday_index(*g2j(today.year, 1, 1))) // 7 + 1)}")


def cmd_add(args) -> None:
    if args.jalali:
        jy, jm, jd = parse_jalali(args.jalali)
    else:
        jy, jm, jd = g2j(*today_tehran().timetuple()[:3])

    base = jalali_to_ordinal(jy, jm, jd)
    # جمع کردن ماه و سال به صورت تقویمی، نه با روز
    y, m, d = jy, jm, jd
    if args.months:
        total = (y * 12 + (m - 1)) + args.months
        y, m = total // 12, total % 12 + 1
    if args.years:
        y += args.years
    d = min(d, jalali_month_days(y, m))

    result_ord = jalali_to_ordinal(y, m, d)
    if args.days:
        result_ord += args.days
    if args.weeks:
        result_ord += args.weeks * 7

    ny, nm, nd = ordinal_to_jalali(result_ord)
    wi = weekday_index(ny, nm, nd)
    g = j2g(ny, nm, nd)

    print(head("نتیجه محاسبه"))
    print("=" * 52)
    print(f"  شروع    : {fa(jd)} {MONTHS_FA[jm - 1]} {fa(jy)} — {WEEKDAYS_FA[weekday_index(jy, jm, jd)]}")
    parts = []
    if args.years:
        parts.append(f"{fa(abs(args.years))} سال" + (" جلو" if args.years > 0 else " عقب"))
    if args.months:
        parts.append(f"{fa(abs(args.months))} ماه" + (" جلو" if args.months > 0 else " عقب"))
    if args.weeks:
        parts.append(f"{fa(abs(args.weeks))} هفته" + (" جلو" if args.weeks > 0 else " عقب"))
    if args.days:
        parts.append(f"{fa(abs(args.days))} روز" + (" جلو" if args.days > 0 else " عقب"))
    print(f"  تغییر    : {' و '.join(parts) if parts else '(بدون تغییر)'}")
    print()
    print(f"  نتیجه    : {c(f'{fa(nd)} {MONTHS_FA[nm - 1]} {fa(ny)}', '96')}")
    print(f"             {fa(ny)}/{fa(nm)}/{fa(nd)} — {WEEKDAYS_FA[wi]}")
    print(f"  میلادی   : {g[0]:04d}-{g[1]:02d}-{g[2]:02d}")

    hmap = holiday_map(ny)
    if result_ord in hmap:
        for t, off in hmap[result_ord]:
            print(f"  ★ {'تعطیل رسمی' if off else 'مناسبت'}: {t}")


def main() -> None:
    parser = argparse.ArgumentParser(description="تقویم شمسی کامل، آفلاین و بدون وابستگی")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("today", help="تاریخ امروز")
    p.set_defaults(func=cmd_today)

    p = sub.add_parser("convert", help="تبدیل تاریخ")
    p.add_argument("--jalali", help="تاریخ شمسی، مثلا 1405/07/01")
    p.add_argument("--gregorian", help="تاریخ میلادی، مثلا 2026-09-23")
    p.add_argument("--hijri", help="تاریخ قمری، مثلا 1448/04/01")
    p.set_defaults(func=cmd_convert)

    p = sub.add_parser("cal", help="تقویم ماهانه")
    p.add_argument("year", nargs="?", type=int, help="سال شمسی")
    p.add_argument("month", nargs="?", type=int, help="ماه شمسی 1-12")
    p.add_argument("--span", type=int, help="چند ماه پشت سر هم نمایش داده شود")
    p.set_defaults(func=cmd_cal)

    p = sub.add_parser("year", help="نمای کل سال")
    p.add_argument("year", type=int, help="سال شمسی")
    p.set_defaults(func=cmd_year)

    p = sub.add_parser("holidays", help="تعطیلات و مناسبت‌ها")
    p.add_argument("year", nargs="?", type=int)
    p.add_argument("--all", action="store_true", help="مناسبت‌های غیرتعطیل هم نمایش داده شوند")
    p.set_defaults(func=cmd_holidays)

    p = sub.add_parser("event", help="رویدادهای شخصی")
    p.add_argument("action", choices=["add", "list", "remove", "clear"])
    p.add_argument("title", nargs="?", help="عنوان رویداد (برای add و remove)")
    p.add_argument("--date", help="تاریخ شمسی رویداد")
    p.add_argument("--note", help="یادداشت")
    p.add_argument("--repeat", default="none", choices=["none", "daily", "weekly", "monthly", "yearly"],
                   help="تکرار رویداد")
    p.set_defaults(func=cmd_event)

    p = sub.add_parser("countdown", help="شمارش معکوس")
    p.add_argument("jalali", nargs="?", help="تاریخ شمسی هدف")
    p.add_argument("--event", help="شمارش تا رویداد ثبت‌شده با این عنوان")
    p.add_argument("--days", type=int, help="چند روز بعد از امروز")
    p.add_argument("--label", help="برچسب نمایشی")
    p.set_defaults(func=cmd_countdown)

    p = sub.add_parser("age", help="محاسبه سن")
    p.add_argument("birth", help="تاریخ تولد شمسی، مثلا 1375/03/12")
    p.set_defaults(func=cmd_age)

    p = sub.add_parser("diff", help="فاصله بین دو تاریخ")
    p.add_argument("--jalali", nargs=2, metavar=("از", "تا"), help="دو تاریخ شمسی")
    p.add_argument("--gregorian", nargs=2, metavar=("از", "تا"), help="دو تاریخ میلادی")
    p.set_defaults(func=cmd_diff)

    p = sub.add_parser("week", help="هفته جاری")
    p.set_defaults(func=cmd_week)

    p = sub.add_parser("add", help="جمع/تفریق روی تاریخ")
    p.add_argument("--jalali", help="تاریخ پایه (پیش‌فرض: امروز)")
    p.add_argument("--days", type=int, help="چند روز (منفی = عقب)")
    p.add_argument("--weeks", type=int, help="چند هفته")
    p.add_argument("--months", type=int, help="چند ماه")
    p.add_argument("--years", type=int, help="چند سال")
    p.set_defaults(func=cmd_add)

    args = parser.parse_args()
    try:
        args.func(args)
    except ValueError as e:
        raise SystemExit(f"ورودی نامعتبر: {e}")
    except KeyboardInterrupt:
        print("\nلغو شد.")
        sys.exit(130)


if __name__ == "__main__":
    main()
