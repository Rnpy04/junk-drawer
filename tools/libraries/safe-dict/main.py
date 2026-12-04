"""
safe_dict - دسترسی ایمن به دیکشنری و داده‌های تودرتو
==================================================
توابع کمکی برای کار با داده‌های JSON/dict بدون خطای KeyError.

نمونه استفاده در کد خودت:

    from safe_dict import dig, dig_all, flat, unflat, merge_deep, pick, omit

    cfg = {"db": {"host": "localhost", "ports": [5432, 5433]}}

    dig(cfg, "db.host")                  # 'localhost'
    dig(cfg, "db.port", default=3306)    # 3306
    dig(cfg, "db.ports.0")               # 5432
    flat(cfg)                            # {'db.host': 'localhost', 'db.ports.0': 5432}
    pick(cfg["db"], "host")              # {'host': 'localhost'}

اجرای مستقیم این فایل تست‌های سریع را اجرا می‌کند:
    python main.py
"""

from __future__ import annotations

from typing import Any, Iterable, Iterator

MISSING = object()


def dig(data: Any, path: str, default: Any = None, sep: str = ".") -> Any:
    """دسترسی به مقدار تودرتو با مسیر رشته‌ای، بدون خطا.

    dig(cfg, "db.host")            -> "localhost"
    dig(cfg, "db.missing", "x")    -> "x"
    dig(cfg, "users.0.name")       -> مقدار آیتم اول لیست
    """
    if not path:
        return data
    current = data
    for key in path.split(sep):
        if isinstance(current, dict):
            if key not in current:
                return default
            current = current[key]
        elif isinstance(current, (list, tuple)):
            if not key.lstrip("-").isdigit():
                return default
            try:
                current = current[int(key)]
            except IndexError:
                return default
        else:
            return default
    return current


def dig_required(data: Any, path: str, sep: str = ".") -> Any:
    """مثل dig ولی اگر پیدا نشد خطا می‌دهد."""
    result = dig(data, path, MISSING, sep)
    if result is MISSING:
        raise KeyError(f"مسیر پیدا نشد: {path}")
    return result


def dig_all(data: Any, *paths: str, **named: str) -> dict[str, Any]:
    """چند مسیر را یکجا بگیر و در دیکشنری برگردان.

    dig_all(cfg, "db.host", port="db.port")
    -> {'db.host': 'localhost', 'port': 3306}
    """
    out: dict[str, Any] = {}
    for p in paths:
        out[p] = dig(data, p)
    for name, p in named.items():
        out[name] = dig(data, p)
    return out


def flat(data: Any, sep: str = ".", prefix: str = "") -> dict[str, Any]:
    """تبدیل ساختار تودرتو به یک سطح تخت با کلیدهای نقطه‌ای."""
    out: dict[str, Any] = {}
    if isinstance(data, dict):
        for key, value in data.items():
            new_key = f"{prefix}{sep}{key}" if prefix else str(key)
            out.update(flat(value, sep, new_key))
    elif isinstance(data, (list, tuple)):
        for i, value in enumerate(data):
            new_key = f"{prefix}{sep}{i}" if prefix else str(i)
            out.update(flat(value, sep, new_key))
    else:
        out[prefix] = data
    return out


def unflat(data: dict[str, Any], sep: str = ".") -> dict[str, Any]:
    """برگرداندن ساختار تخت به تودرتو (تا جای ممکن).

    unflat({'a.b': 1, 'a.c': 2}) -> {'a': {'b': 1, 'c': 2}}
    """
    out: dict[str, Any] = {}
    for key, value in data.items():
        parts = key.split(sep)
        node = out
        for part in parts[:-1]:
            if not isinstance(node.get(part), dict):
                node[part] = {}
            node = node[part]
        node[parts[-1]] = value
    return out


def merge_deep(*mappings: dict) -> dict:
    """ادغام عمیق چند دیکشنری. مقادیر دیکشنری با هم ترکیب می‌شوند، بقیه جایگزین."""
    result: dict = {}
    for m in mappings:
        if not isinstance(m, dict):
            continue
        for key, value in m.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = merge_deep(result[key], value)
            elif key in result and isinstance(result[key], list) and isinstance(value, list):
                result[key] = result[key] + value
            else:
                result[key] = value
    return result


def pick(data: dict, *keys: str) -> dict:
    """فقط کلیدهای خواسته‌شده را نگه دار."""
    return {k: data[k] for k in keys if k in data}


def omit(data: dict, *keys: str) -> dict:
    """کلیدهای خواسته‌شده را حذف کن."""
    drop = set(keys)
    return {k: v for k, v in data.items() if k not in drop}


def walk(data: Any, path: str = "") -> Iterator[tuple[str, Any]]:
    """پیمایش کل ساختار و تولید (مسیر، مقدار) برای برگ‌ها."""
    if isinstance(data, dict):
        for key, value in data.items():
            new = f"{path}.{key}" if path else str(key)
            yield from walk(value, new)
    elif isinstance(data, (list, tuple)):
        for i, value in enumerate(data):
            new = f"{path}.{i}" if path else str(i)
            yield from walk(value, new)
    else:
        yield path, data


def find_values(data: Any, key: str) -> list[Any]:
    """همه مقادیری که کلیدشان با این نام مطابق است را برگردان."""
    out: list[Any] = []
    if isinstance(data, dict):
        for k, v in data.items():
            if k == key:
                out.append(v)
            out.extend(find_values(v, key))
    elif isinstance(data, (list, tuple)):
        for item in data:
            out.extend(find_values(item, key))
    return out


def setdefault_deep(data: dict, path: str, value: Any, sep: str = ".") -> dict:
    """مقدار را در مسیر تعیین‌شده بگذار و پوشه‌های میانی را بساز."""
    parts = path.split(sep)
    node = data
    for part in parts[:-1]:
        if not isinstance(node.get(part), dict):
            node[part] = {}
        node = node[part]
    node.setdefault(parts[-1], value)
    return data


def chunked(iterable: Iterable, size: int) -> Iterator[list]:
    """تقسیم یک دنباله به تکه‌های با اندازه مشخص."""
    bucket: list = []
    for item in iterable:
        bucket.append(item)
        if len(bucket) >= size:
            yield bucket
            bucket = []
    if bucket:
        yield bucket


# ---------------------------------------------------------------- self test
def _run_tests() -> None:
    checks: list[tuple[str, bool]] = []

    cfg = {"db": {"host": "localhost", "ports": [5432, 5433]}, "debug": True}

    checks.append(("dig basic", dig(cfg, "db.host") == "localhost"))
    checks.append(("dig list index", dig(cfg, "db.ports.1") == 5433))
    checks.append(("dig default", dig(cfg, "db.user", "root") == "root"))
    checks.append(("dig missing -> None", dig(cfg, "nope.deep.path") is None))
    checks.append(("dig_required raises", _raises(lambda: dig_required(cfg, "nope"))))

    f = flat(cfg)
    checks.append(("flat", f["db.host"] == "localhost" and f["db.ports.0"] == 5432))
    checks.append(("unflat roundtrip", unflat({"a.b.c": 1}) == {"a": {"b": {"c": 1}}}))

    m = merge_deep({"a": {"x": 1, "y": 2}, "list": [1]}, {"a": {"y": 9, "z": 3}, "list": [2]})
    checks.append(("merge_deep", m["a"] == {"x": 1, "y": 9, "z": 3} and m["list"] == [1, 2]))

    checks.append(("pick", pick({"a": 1, "b": 2, "c": 3}, "a", "c") == {"a": 1, "c": 3}))
    checks.append(("omit", omit({"a": 1, "b": 2}, "b") == {"a": 1}))
    checks.append(("walk count", len(list(walk(cfg))) == 4))
    checks.append(("find_values", find_values({"host": "a", "db": {"host": "b"}}, "host") == ["a", "b"]))

    d: dict = {}
    setdefault_deep(d, "x.y.z", 5)
    checks.append(("setdefault_deep", d == {"x": {"y": {"z": 5}}}))

    checks.append(("chunked", list(chunked(range(5), 2)) == [[0, 1], [2, 3], [4]]))

    checks.append(("dig_all", dig_all(cfg, "db.host", flag="debug") == {"db.host": "localhost", "flag": True}))

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(f"  [{'OK ' if ok else 'FAIL'}] {name}")
    print(f"\n{passed}/{len(checks)} تست موفق")
    if passed != len(checks):
        raise SystemExit(1)


def _raises(fn) -> bool:
    try:
        fn()
    except Exception:
        return True
    return False


if __name__ == "__main__":
    print("اجرای تست‌های safe_dict:\n")
    _run_tests()
