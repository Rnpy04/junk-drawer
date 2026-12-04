"""
mock_server - وب‌سرور آزمایشی برای توسعه فرانت‌اند
=================================================
یک REST API ساختگی از روی یک فایل JSON می‌سازد. برای وقتی که فرانت‌اند یا اپ
داری و بک‌اندش آماده نیست.

امکانات:
  - CRUD کامل (GET / POST / PUT / PATCH / DELETE) روی هر resource
  - ذخیره تصادفی تاخیر شبکه تا حالت واقعی‌تر داشته باشد
  - فیلتر، مرتب‌سازی، صفحه‌بندی و جستجو
  - تولید خودکار resource جدید
  - COOP/CORS باز برای توسعه محلی
  - لاگ درخواست‌ها

نمونه‌ها:
    python main.py --file db.json --port 5000
    python main.py --file db.json --delay 300          # ۳۰۰ms تاخیر
    python main.py --empty --resources users,orders    # دیتابیس خالی جدید
    python main.py --file db.json --readonly           # فقط خواندنی

نمونه درخواست‌ها:
    GET    /users                    لیست
    GET    /users?limit=10&page=2    صفحه‌بندی
    GET    /users?sort=-name         مرتب‌سازی نزولی
    GET    /users?name=ali           فیلتر
    GET    /users?q=ali              جستجو در همه فیلدها
    GET    /users/3                  یک آیتم
    POST   /users                    ساخت
    PUT    /users/3                  جایگزینی
    PATCH  /users/3                  ویرایش جزئی
    DELETE /users/3                  حذف
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

LOCK = threading.Lock()
DB: dict[str, list] = {}
CONFIG: dict = {}


# ---------------------------------------------------------------- store
def load_db(path: Path | None, resources: list[str] | None) -> dict:
    if path and path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("ریشه فایل JSON باید یک آبجکت باشد: {resource: [...]}")
            print(f"دیتابیس بارگذاری شد: {path} ({len(data)} resource)")
            return data
        except (json.JSONDecodeError, ValueError) as e:
            raise SystemExit(f"خطا در خواندن {path}: {e}")

    if resources:
        db = {r: [] for r in resources}
        print(f"دیتابیس خالی ساخته شد با resource: {', '.join(resources)}")
        return db

    print("دیتابیس نمونه ساخته شد (برای شروع سریع)")
    return {
        "users": [
            {"id": 1, "name": "Ali Rezaei", "email": "ali@example.com", "age": 28, "active": True},
            {"id": 2, "name": "Sara Ahmadi", "email": "sara@example.com", "age": 34, "active": True},
            {"id": 3, "name": "Reza Karimi", "email": "reza@example.com", "age": 22, "active": False},
        ],
        "products": [
            {"id": 1, "title": "Laptop", "price": 25000000, "stock": 5},
            {"id": 2, "title": "Mouse", "price": 400000, "stock": 100},
        ],
    }


def save_db() -> None:
    path = CONFIG.get("db_path")
    if not path:
        return
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(DB, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def next_id(collection: list) -> int:
    ids = [int(i.get("id", 0)) for i in collection if isinstance(i, dict) and str(i.get("id", "")).isdigit()]
    return max(ids, default=0) + 1


# ---------------------------------------------------------------- helpers
def apply_query(items: list, query: dict) -> tuple[list, dict]:
    meta: dict = {"total": len(items)}
    result = list(items)

    reserved = {"_limit", "_page", "_sort", "_order", "limit", "page", "sort", "order", "q", "_q"}

    for key, values in query.items():
        if key in reserved:
            continue
        raw = values[0]
        negate = False
        if raw.startswith("!"):
            negate = True
            raw = raw[1:]

        def matches(item, k=key, r=raw):
            if not isinstance(item, dict) or k not in item:
                return False
            val = item[k]
            # عملگرهای مقایسه‌ای
            m = re.match(r"^(>=|<=|>|<)(.+)$", r)
            if m:
                op, num = m.group(1), m.group(2)
                try:
                    left = float(val)
                    right = float(num)
                except (TypeError, ValueError):
                    return False
                return {">": left > right, "<": left < right,
                        ">=": left >= right, "<=": left <= right}[op]
            if r == "true":
                return val is True
            if r == "false":
                return val is False
            if isinstance(val, str):
                return val.lower() == r.lower()
            return str(val) == r

        result = [i for i in result if matches(i) != negate]

    # جستجوی متنی در همه فیلدها
    text = (query.get("q") or query.get("_q") or [None])[0]
    if text:
        t = text.lower()

        def contains(item):
            if isinstance(item, dict):
                return any(t in str(v).lower() for v in item.values())
            return t in str(item).lower()

        result = [i for i in result if contains(i)]

    # مرتب‌سازی
    sort_key = (query.get("_sort") or query.get("sort") or [None])[0]
    order = (query.get("_order") or query.get("order") or ["asc"])[0].lower()
    if sort_key:
        reverse = sort_key.startswith("-") or order in ("desc", "-1", "descending")
        key = sort_key.lstrip("-+-")
        result.sort(key=lambda i: (i.get(key) is None, i.get(key)), reverse=reverse)

    meta["filtered"] = len(result)

    # صفحه‌بندی
    if "_page" in query or "page" in query:
        page = int((query.get("_page") or query.get("page"))[0])
        limit = int((query.get("_limit") or query.get("limit") or [10])[0])
        start = max(0, (page - 1) * limit)
        result = result[start : start + limit]
        meta.update({"page": page, "limit": limit, "pages": max(1, -(-meta["filtered"] // limit))})
    elif "_limit" in query or "limit" in query:
        limit = int((query.get("_limit") or query.get("limit"))[0])
        result = result[:limit]
        meta["limit"] = limit

    return result, meta


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "MockServer/1.0"

    # -------------------------------------------------- utilities
    def log_message(self, fmt, *args):
        if CONFIG.get("quiet"):
            return
        code = args[1] if len(args) > 1 else "-"
        color = "92" if str(code).startswith("2") else ("93" if str(code).startswith("4") else "91")
        print(f"  [{datetime.now():%H:%M:%S}] {self.command:<7} {self.path[:70]:<72} \033[{color}m{code}\033[0m")

    def send_json(self, data, status: int = 200, extra: dict | None = None) -> None:
        if CONFIG.get("delay"):
            time.sleep(random.uniform(0, CONFIG["delay"] / 1000))

        body = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Expose-Headers", "X-Total-Count")
        for k, v in (extra or {}).items():
            self.send_header(k, str(v))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def read_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return None
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as e:
            self.send_json({"error": "JSON نامعتبر", "detail": str(e)}, 400)
            return "__error__"

    def parse_path(self) -> tuple[str, str | None]:
        path = unquote(urlparse(self.path).path).strip("/")
        parts = path.split("/") if path else []
        resource = parts[0] if parts else ""
        item_id = parts[1] if len(parts) > 1 else None
        return resource, item_id

    # -------------------------------------------------- verbs
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if urlparse(self.path).path == "/":
            self.send_json({
                "service": "mock_server",
                "resources": {r: len(v) for r, v in DB.items()},
                "endpoints": [f"/{r}" for r in DB] + [f"/{r}/:id" for r in DB],
                "hint": "پارامترها: _page _limit _sort q   فیلتر: ?field=value",
            })
            return

        resource, item_id = self.parse_path()

        if resource not in DB:
            self.send_json({"error": f"resource «{resource}» وجود ندارد",
                            "available": list(DB)}, 404)
            return

        with LOCK:
            collection = DB[resource]

            if item_id is None:
                query = parse_qs(urlparse(self.path).query)
                items, meta = apply_query(collection, query)
                self.send_json(items, 200, {"X-Total-Count": meta.get("total", len(items))})
                return

            found = self._find(collection, item_id)
            if found is None:
                self.send_json({"error": f"آیتم {item_id} پیدا نشد"}, 404)
                return
            self.send_json(found)

    def _find(self, collection: list, item_id: str):
        for item in collection:
            if isinstance(item, dict) and str(item.get("id")) == str(item_id):
                return item
        return None

    def _validate(self, data) -> str | None:
        if not isinstance(data, (dict, list)):
            return "بدنه درخواست باید یک آبجکت یا لیست JSON باشد"
        if isinstance(data, dict):
            for k in data:
                if k.startswith("_"):
                    return f"کلیدهای شروع‌شده با _ رزرو هستند: {k}"
        return None

    def do_POST(self):
        if CONFIG.get("readonly"):
            self.send_json({"error": "سرور در حالت فقط‌خواندنی است"}, 403)
            return

        resource, item_id = self.parse_path()
        if item_id is not None:
            self.send_json({"error": "برای ساخت آیتم جدید مسیر باید بدون id باشد: POST /" + resource}, 405)
            return
        if not resource:
            self.send_json({"error": "resource مشخص نشده"}, 400)
            return

        data = self.read_body()
        if data == "__error__":
            return
        if data is None:
            self.send_json({"error": "بدنه خالی است"}, 400)
            return
        err = self._validate(data)
        if err:
            self.send_json({"error": err}, 400)
            return

        items = data if isinstance(data, list) else [data]
        with LOCK:
            collection = DB.setdefault(resource, [])
            created = []
            for item in items:
                item = dict(item)
                if "id" not in item or item["id"] in (None, ""):
                    item["id"] = next_id(collection)
                collection.append(item)
                created.append(item)
            save_db()

        self.send_json(created if isinstance(data, list) else created[0], 201)

    def do_PUT(self):
        self._replace(full=True)

    def do_PATCH(self):
        self._replace(full=False)

    def _replace(self, full: bool):
        if CONFIG.get("readonly"):
            self.send_json({"error": "سرور در حالت فقط‌خواندنی است"}, 403)
            return

        resource, item_id = self.parse_path()
        if not resource or item_id is None:
            self.send_json({"error": "مسیر باید به شکل /resource/:id باشد"}, 400)
            return

        data = self.read_body()
        if data == "__error__":
            return
        if not isinstance(data, dict):
            self.send_json({"error": "بدنه باید یک آبجکت JSON باشد"}, 400)
            return

        with LOCK:
            if resource not in DB:
                self.send_json({"error": f"resource «{resource}» وجود ندارد"}, 404)
                return
            collection = DB[resource]
            for i, item in enumerate(collection):
                if str(item.get("id")) == str(item_id):
                    merged = dict(data) if full else {**item, **data}
                    merged["id"] = item.get("id", item_id)
                    merged["id"] = int(merged["id"]) if str(merged["id"]).isdigit() else merged["id"]
                    collection[i] = merged
                    save_db()
                    self.send_json(merged)
                    return
        self.send_json({"error": f"آیتم {item_id} پیدا نشد"}, 404)

    def do_DELETE(self):
        if CONFIG.get("readonly"):
            self.send_json({"error": "سرور در حالت فقط‌خواندنی است"}, 403)
            return

        resource, item_id = self.parse_path()
        if not resource:
            self.send_json({"error": "resource مشخص نشده"}, 400)
            return

        with LOCK:
            if resource not in DB:
                self.send_json({"error": f"resource «{resource}» وجود ندارد"}, 404)
                return
            collection = DB[resource]
            if item_id is None:
                count = len(collection)
                DB[resource] = []
                save_db()
                self.send_json({"deleted": count, "resource": resource})
                return
            for i, item in enumerate(collection):
                if str(item.get("id")) == str(item_id):
                    removed = collection.pop(i)
                    save_db()
                    self.send_json({"deleted": removed})
                    return
        self.send_json({"error": f"آیتم {item_id} پیدا نشد"}, 404)


def main() -> None:
    parser = argparse.ArgumentParser(description="وب‌سرور REST آزمایشی از روی JSON")
    parser.add_argument("--file", help="فایل JSON دیتابیس (اگر نباشد، نمونه ساخته می‌شود)")
    parser.add_argument("--empty", action="store_true", help="با دیتابیس خالی شروع کن")
    parser.add_argument("--resources", help="لیست resourceهای خالی، با کاما جدا شده")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--delay", type=int, default=0, help="حداکثر تاخیر تصادفی به میلی‌ثانیه")
    parser.add_argument("--readonly", action="store_true", help="غیرفعال کردن POST/PUT/PATCH/DELETE")
    parser.add_argument("--quiet", action="store_true", help="بدون لاگ درخواست")
    parser.add_argument("--no-save", action="store_true", help="تغییرات روی فایل ذخیره نشود")
    args = parser.parse_args()

    global DB, CONFIG
    db_path = Path(args.file).expanduser().resolve() if args.file else None
    resources = [r.strip() for r in args.resources.split(",")] if args.resources else None
    if args.empty and not resources:
        resources = ["items"]

    DB = load_db(None if args.empty else db_path, resources)
    CONFIG = {
        "db_path": None if (args.no_save or args.empty) else db_path,
        "delay": args.delay,
        "readonly": args.readonly,
        "quiet": args.quiet,
    }

    try:
        server = ThreadingHTTPServer((args.host, args.port), Handler)
    except OSError as e:
        raise SystemExit(f"پورت {args.port} در دسترس نیست: {e}")

    print()
    print("=" * 62)
    print(f"  mock_server روی http://{args.host}:{args.port}")
    print(f"  resource ها: {', '.join(DB) if DB else '(خالی)'}")
    if args.delay:
        print(f"  تاخیر شبکه : تا {args.delay}ms")
    if args.readonly:
        print("  حالت       : فقط‌خواندنی")
    if db_path and not args.empty and not args.no_save:
        print(f"  ذخیره در  : {db_path}")
    print("=" * 62)
    print(f"\n  نمونه: curl http://{args.host}:{args.port}/{next(iter(DB), 'users')}")
    print("  برای توقف Ctrl+C\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nسرور متوقف شد.")
        save_db()


if __name__ == "__main__":
    main()
