"""
data_kit - ابزار خط فرمان داده (CSV / JSON)
===========================================
تبدیل، بررسی، فیلتر و پاک‌سازی فایل‌های CSV و JSON.

نمونه‌ها:
    python main.py csv2json data.csv --out data.json
    python main.py json2csv data.json --out data.csv
    python main.py peek data.csv --rows 20
    python main.py peek data.csv --stats
    python main.py filter data.csv --where "age>30" --out old.csv
    python main.py clean data.csv --fill 0 --drop-dupes --out clean.csv
    python main.py merge a.csv b.csv --out all.csv
    python main.py sql data.csv --query "SELECT city, COUNT(*) FROM t GROUP BY city"
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

NUM_RE = re.compile(r"^-?\d+(\.\d+)?$")


def load_csv(path: Path, delimiter: str | None = None) -> tuple[list[str], list[dict[str, str]]]:
    """خواندن CSV با تشخیص خودکار جداکننده."""
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    if delimiter is None:
        sample = raw[:8192]
        try:
            delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
        except csv.Error:
            delimiter = ","
        # اگر همه خطوط یک ستون بودند، شاید جداکننده غلط است
        first_line = sample.splitlines()[0] if sample.splitlines() else ""
        if first_line.count(delimiter) == 0:
            counts = {d: first_line.count(d) for d in [",", ";", "\t", "|"]}
            best = max(counts, key=counts.get)
            if counts[best] > 0:
                delimiter = best

    rows = list(csv.DictReader(raw.splitlines(), delimiter=delimiter))
    header = list(rows[0].keys()) if rows else []
    return header, rows


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def coerce(value: str) -> Any:
    """تبدیل رشته به عدد/بولین در صورت امکان."""
    v = value.strip()
    if v == "":
        return ""
    low = v.lower()
    if low in ("true", "false"):
        return low == "true"
    if low in ("null", "none", "nan"):
        return None
    if NUM_RE.match(v):
        return float(v) if "." in v else int(v)
    return v


def human(n: float) -> str:
    return f"{n:,}"


# ---------------------------------------------------------------- peek
def cmd_peek(args) -> None:
    path = Path(args.file)
    if path.suffix.lower() == ".json":
        data = load_json(path)
        items = data if isinstance(data, list) else [data]
        print(f"نوع: {'لیست' if isinstance(data, list) else 'دیکشنری'}")
        print(f"تعداد رکورد: {len(items)}")
        if isinstance(data, dict):
            print("\nکلیدها:")
            for k, v in list(data.items())[:30]:
                preview = json.dumps(v, ensure_ascii=False)[:70]
                print(f"  {k}: {preview}")
        else:
            print(f"\nنمونه {args.rows} رکورد اول:")
            for i, row in enumerate(items[: args.rows], 1):
                print(f"{i:>4}. {json.dumps(row, ensure_ascii=False)[:120]}")
        return

    header, rows = load_csv(path, args.delimiter)
    if not rows:
        print("فایل خالی است.")
        return

    print("=" * 74)
    print(f"  فایل     : {path.name}")
    print(f"  ستون‌ها   : {len(header)}")
    print(f"  ردیف‌ها   : {human(len(rows))}")
    print("=" * 74)

    widths = {}
    for col in header:
        w = max(len(col), *(len(str(r.get(col, ""))) for r in rows[:200]))
        widths[col] = min(w, 22)

    line = " | ".join(f"{c:<{widths[c]}}" for c in header)
    print(line)
    print("-" * len(line))
    for row in rows[: args.rows]:
        cells = []
        for c in header:
            val = str(row.get(c, ""))
            if len(val) > widths[c]:
                val = val[: widths[c] - 1] + "…"
            cells.append(f"{val:<{widths[c]}}")
        print(" | ".join(cells))

    if len(rows) > args.rows:
        print(f"\n... و {human(len(rows) - args.rows)} ردیف دیگر")

    if args.stats:
        print("\n--- آمار ستون‌ها ---")
        for col in header:
            values = [r.get(col, "").strip() for r in rows]
            non_empty = [v for v in values if v != ""]
            nums = [float(v) for v in non_empty if NUM_RE.match(v)]
            uniq = len(set(non_empty))
            print(f"\n  {col}")
            print(f"    خالی: {len(values) - len(non_empty)}   یکتا: {uniq}")
            if nums:
                nums.sort()
                mid = nums[len(nums) // 2]
                print(f"    عددی: کم={min(nums):g}  زیاد={max(nums):g}  میانگین={sum(nums) / len(nums):.2f}  میانه={mid:g}")


# ---------------------------------------------------------------- convert
def cmd_csv2json(args) -> None:
    path = Path(args.file)
    header, rows = load_csv(path, args.delimiter)
    data = [{k: coerce(v) for k, v in row.items()} for row in rows]
    text = json.dumps(data, ensure_ascii=False, indent=args.indent)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"{len(data)} رکورد در {args.out} ذخیره شد")
    else:
        print(text)


def cmd_json2csv(args) -> None:
    data = load_json(Path(args.file))
    if isinstance(data, dict):
        # اگر دیکشنری از لیست‌هاست، هر کلید یک ستون
        if all(isinstance(v, list) and len(v) == len(next(iter(data.values()))) for v in data.values()):
            keys = list(data.keys())
            rows = [dict(zip(keys, vals)) for vals in zip(*(data[k] for k in keys))]
        else:
            rows = [data]
    elif isinstance(data, list):
        rows = data
    else:
        raise SystemExit("ساختار JSON پشتیبانی نمی‌شود (باید لیست یا دیکشنری باشد).")

    if not rows:
        raise SystemExit("داده‌ای برای تبدیل نیست.")

    # ستون‌ها = اجتماع همه کلیدها
    cols: list[str] = []
    for row in rows:
        if isinstance(row, dict):
            for k in row:
                if k not in cols:
                    cols.append(k)

    out_lines: list[str] = []
    fields = list(dict.fromkeys([f for r in rows if isinstance(r, dict) for f in r]))
    sink = out_lines
    import io

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        if not isinstance(row, dict):
            row = {"value": row}
        flat_row = {}
        for k, v in row.items():
            flat_row[k] = json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
        writer.writerow(flat_row)

    text = buf.getvalue()
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8-sig")
        print(f"{len(rows)} رکورد در {args.out} ذخیره شد")
    else:
        print(text)


# ---------------------------------------------------------------- filter
def cmd_filter(args) -> None:
    path = Path(args.file)
    header, rows = load_csv(path, args.delimiter)

    m = re.match(r"^\s*([\w\-. ]+?)\s*(==|!=|>=|<=|>|<|=|contains|startswith)\s*(.+?)\s*$", args.where)
    if not m:
        raise SystemExit('شرط نامعتبر. نمونه: --where "age>30" یا --where "name contains ali"')
    col, op, raw = m.group(1).strip(), m.group(2), m.group(3).strip().strip("'\"")

    out = []
    for row in rows:
        if col not in row:
            continue
        left = coerce(row[col])
        right = coerce(raw)
        try:
            if op in ("=", "=="):
                hit = left == right or str(row[col]) == raw
            elif op == "!=":
                hit = not (left == right or str(row[col]) == raw)
            elif op in (">", "<", ">=", "<="):
                hit = eval(f"{left!r} {op} {right!r}", {"__builtins__": {}})
            elif op == "contains":
                hit = raw.lower() in str(row[col]).lower()
            elif op == "startswith":
                hit = str(row[col]).lower().startswith(raw.lower())
            else:
                hit = False
        except Exception:
            hit = False
        if hit:
            out.append(row)

    print(f"{len(rows)} ردیف بررسی شد — {len(out)} ردیف مطابق شرط «{args.where}»")
    _write_csv(args.out, header, out, args.delimiter)


def _write_csv(out: str | None, header: list[str], rows: list[dict], delimiter: str | None = None) -> None:
    # اگر جداکننده تعیین نشده باشد باید بر اساس پسوند خروجی حدس بزنیم،
    # چون csv.DictWriter فقط رشته می‌پذیرد.
    delim = delimiter
    if not delim:
        delim = "\t" if (out and Path(out).suffix.lower() == ".tsv") else ","

    if not out:
        if not rows:
            return
        print(" | ".join(header))
        for row in rows[:20]:
            print(" | ".join(str(row.get(c, "")) for c in header))
        return
    with Path(out).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=header, delimiter=delim, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in header})
    print(f"ذخیره شد: {out}")


# ---------------------------------------------------------------- clean
def cmd_clean(args) -> None:
    path = Path(args.file)
    header, rows = load_csv(path, args.delimiter)
    before = len(rows)

    cleaned: list[dict] = []
    seen: set[tuple] = set()

    for row in rows:
        new_row = {}
        for k, v in row.items():
            val = (v or "").strip() if isinstance(v, str) else v
            if val == "" and args.fill is not None:
                val = args.fill
            new_row[k] = val

        # حذف ردیف‌های کاملا خالی
        if all(str(v).strip() == "" for v in new_row.values()):
            continue

        if args.drop_dupes:
            key = tuple(str(new_row.get(c, "")) for c in header)
            if key in seen:
                continue
            seen.add(key)

        cleaned.append(new_row)

    # بعد از پاک‌سازی: ستون‌های کاملا خالی را حذف کن
    if args.drop_empty_cols:
        keep = [c for c in header if any(str(r.get(c, "")).strip() != "" for r in cleaned)]
        dropped = len(header) - len(keep)
        header = keep
        cleaned = [{k: r.get(k, "") for k in keep} for r in cleaned]
        if dropped:
            print(f"  {dropped} ستون خالی حذف شد")

    print(f"{before} ردیف -> {len(cleaned)} ردیف ({before - len(cleaned)} ردیف حذف شد)")
    _write_csv(args.out, header, cleaned, args.delimiter)


# ---------------------------------------------------------------- merge
def cmd_merge(args) -> None:
    all_rows: list[dict] = []
    header: list[str] = []

    for f in args.files:
        p = Path(f)
        h, rows = load_csv(p, args.delimiter)
        for col in h:
            if col not in header:
                header.append(col)
        for r in rows:
            # ردیف‌هایی با ستون‌های ناهمخوان را هم بگیر
            all_rows.append({k: r.get(k, "") for k in header})
        print(f"  + {p.name}: {len(rows)} ردیف")

    print(f"\nمجموع: {len(all_rows)} ردیف، {len(header)} ستون")
    _write_csv(args.out, header, all_rows, args.delimiter)


# ---------------------------------------------------------------- sql
def cmd_sql(args) -> None:
    path = Path(args.file)
    header, rows = load_csv(path, args.delimiter)

    # تمیزکاری نام ستون‌ها برای SQL
    safe_cols = []
    seen = {}
    for c in header:
        name = re.sub(r"\W+", "_", c).strip("_") or "col"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0
        safe_cols.append(name)

    mapping = dict(zip(header, safe_cols))
    conn = sqlite3.connect(":memory:")
    cols_sql = ", ".join(f'"{c}" TEXT' for c in safe_cols)
    conn.execute(f'CREATE TABLE t ({cols_sql})')
    conn.executemany(
        f"INSERT INTO t VALUES ({','.join('?' * len(safe_cols))})",
        [[r.get(h, "") for h in header] for r in rows],
    )
    conn.commit()

    print(f"جدول t ساخته شد: {len(rows)} ردیف، {len(safe_cols)} ستون")
    print(f"ستون‌ها: {', '.join(f'{s}' for s in safe_cols)}\n")

    try:
        cur = conn.execute(args.query)
    except sqlite3.Error as e:
        raise SystemExit(f"خطای SQL: {e}")

    out_header = [d[0] for d in cur.description] if cur.description else []
    result = cur.fetchall()

    if out_header:
        widths = [max(len(str(h)), *(len(str(r[i])) for r in result[:200])) if result else len(str(h))
                  for i, h in enumerate(out_header)]
        widths = [min(w, 26) for w in widths]
        print(" | ".join(f"{h:<{widths[i]}}" for i, h in enumerate(out_header)))
        print("-" * (sum(widths) + 3 * len(widths)))
        for row in result[:100]:
            print(" | ".join(f"{str(v)[:widths[i]]:<{widths[i]}}" for i, v in enumerate(row)))
        print(f"\n{len(result)} ردیف نتیجه")
    else:
        conn.commit()
        print("دستور اجرا شد.")


def main() -> None:
    parser = argparse.ArgumentParser(description="جعبه‌ابزار CSV / JSON")
    parser.add_argument("--delimiter", help="جداکننده CSV (پیش‌فرض: تشخیص خودکار)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("peek", help="نمایش خلاصه و نمونه")
    p.add_argument("file")
    p.add_argument("--rows", type=int, default=10)
    p.add_argument("--stats", action="store_true", help="آمار ستون‌ها")
    p.set_defaults(func=cmd_peek)

    p = sub.add_parser("csv2json", help="تبدیل CSV به JSON")
    p.add_argument("file")
    p.add_argument("--out")
    p.add_argument("--indent", type=int, default=2)
    p.set_defaults(func=cmd_csv2json)

    p = sub.add_parser("json2csv", help="تبدیل JSON به CSV")
    p.add_argument("file")
    p.add_argument("--out")
    p.set_defaults(func=cmd_json2csv)

    p = sub.add_parser("filter", help="فیلتر ردیف‌ها")
    p.add_argument("file")
    p.add_argument("--where", required=True, help='شرط، مثلا "age>30" یا "city contains tehran"')
    p.add_argument("--out")
    p.set_defaults(func=cmd_filter)

    p = sub.add_parser("clean", help="پاک‌سازی داده")
    p.add_argument("file")
    p.add_argument("--fill", help="مقدار جایگزین برای خانه‌های خالی")
    p.add_argument("--drop-dupes", action="store_true", help="حذف ردیف‌های تکراری")
    p.add_argument("--drop-empty-cols", action="store_true", help="حذف ستون‌های کاملا خالی")
    p.add_argument("--out")
    p.set_defaults(func=cmd_clean)

    p = sub.add_parser("merge", help="ادغام چند CSV")
    p.add_argument("files", nargs="+")
    p.add_argument("--out")
    p.set_defaults(func=cmd_merge)

    p = sub.add_parser("sql", help="اجرای کوئری SQL روی CSV")
    p.add_argument("file")
    p.add_argument("--query", required=True, help="جدول با نام t در دسترس است")
    p.set_defaults(func=cmd_sql)

    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\nلغو شد.")
        sys.exit(130)
    except FileNotFoundError as e:
        raise SystemExit(f"فایل پیدا نشد: {e}")


if __name__ == "__main__":
    main()
