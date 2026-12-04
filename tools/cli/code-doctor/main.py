"""
code_doctor - تحلیلگر کیفیت کد
==============================
پروژه را بررسی می‌کند و مشکلات واقعی کد را پیدا می‌کند: کد مرده، کارهای فراموش‌شده،
مسائل امنیتی، توابع بی‌استفاده، پیچیدگی بالا و شناسایی کد تکراری.

فقط از کتابخانه استاندارد استفاده می‌کند (ماژول ast).

نمونه‌ها:
    python main.py report  .
    python main.py report  . --ext py,js --ignore node_modules .venv
    python main.py todos   .
    python main.py unused  .
    python main.py dupes   . --min-lines 8
    python main.py security .
    python main.py metrics .
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_EXT = {"py"}
JS_EXT = {"js", "jsx", "ts", "tsx"}
DEFAULT_IGNORE = {
    "node_modules", ".venv", "venv", "__pycache__", ".git", "dist", "build",
    ".next", ".nuxt", "target", ".idea", ".vscode", "site-packages", ".mypy_cache",
    ".pytest_cache", "coverage", "vendor", "bower_components", "egg-info",
}


def c(t: str, code: str) -> str:
    return f"\033[{code}m{t}\033[0m" if sys.stdout.isatty() else t


SEV_COLOR = {"HIGH": "91", "MED": "93", "LOW": "96", "INFO": "90"}


@dataclass
class Finding:
    severity: str
    category: str
    file: str
    line: int
    message: str


@dataclass
class Stats:
    files: int = 0
    lines: int = 0
    code_lines: int = 0
    comment_lines: int = 0
    blank_lines: int = 0
    functions: int = 0
    classes: int = 0
    findings: list[Finding] = field(default_factory=list)
    complexity: list[tuple[str, str, int]] = field(default_factory=list)

    def add(self, sev: str, cat: str, file: str, line: int, msg: str) -> None:
        self.findings.append(Finding(sev, cat, file, line, msg))


# ---------------------------------------------------------------- scanning
def iter_files(root: Path, exts: set[str], ignore: set[str]):
    for path in root.rglob("*"):
        if any(part in ignore for part in path.parts):
            continue
        if path.is_file() and path.suffix.lstrip(".").lower() in exts:
            yield path


def read_text(path: Path) -> str:
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return path.read_text(encoding=enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return ""


# ---------------------------------------------------------------- patterns
SECRET_PATTERNS = [
    (r"""(?i)\b(api[_-]?key|apikey|secret[_-]?key|access[_-]?token|auth[_-]?token|private[_-]?key|password|passwd|pwd)\s*[:=]\s*["']([^"'\s]{6,})["']""",
     "کلید یا رمز به‌صورت متن ساده در کد"),
    (r"""(?i)(sk-[a-zA-Z0-9]{16,})""", "کلید OpenAI/Stripe احتمالی"),
    (r"""(?i)(gh[pousr]_[A-Za-z0-9]{16,})""", "توکن GitHub"),
    (r"""(?i)(AKIA[0-9A-Z]{16})""", "کلید AWS"),
    (r"""(?i)-----BEGIN (RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----""", "کلید خصوصی داخل کد"),
    (r"""(?i)\b(mongodb|postgres|postgresql|mysql|redis)://[^\s"']*:[^\s"'@]+@""", "رشته اتصال دیتابیس با رمز"),
    (r"""(?i)\b(bot|app)[0-9]{8,10}:[A-Za-z0-9_-]{30,}""", "توکن بات تلگرام"),
]

SECURITY_PATTERNS = [
    (r"\beval\s*\(", "eval — اجرای کد ورودی، خطرناک", "HIGH"),
    (r"\bexec\s*\(", "exec — اجرای کد ورودی، خطرناک", "HIGH"),
    (r"pickle\.loads?\s*\(", "pickle — ناامن روی داده غیرقابل اعتماد", "HIGH"),
    (r"yaml\.load\s*\((?![^)]*SafeLoader)", "yaml.load بدون SafeLoader", "HIGH"),
    (r"subprocess\.\w+\([^)]*shell\s*=\s*True", "subprocess با shell=True — خطر تزریق فرمان", "HIGH"),
    (r"\bos\.system\s*\(", "os.system — خطر تزریق فرمان", "MED"),
    (r"hashlib\.(md5|sha1)\s*\(", "الگوریتم هش ضعیف (md5/sha1)", "MED"),
    (r"\brandom\.(random|randint|choice|randrange)\s*\(", "random برای اهداف امنیتی مناسب نیست", "LOW"),
    (r"verify\s*=\s*False", "غیرفعال کردن بررسی گواهی SSL", "HIGH"),
    (r"(?i)debug\s*=\s*True", "حالت debug فعال — در تولید خاموش کن", "MED"),
    (r"(?i)\bALLOWED_HOSTS\s*=\s*\[\s*[\"']\*", "ALLOWED_HOSTS باز است", "MED"),
    (r"(?i)Access-Control-Allow-Origin[\"']?\s*[:=]\s*[\"']\*", "CORS برای همه باز است", "MED"),
    (r"\.\./\.\./", "مسیر نسبی — مراقب path traversal باش", "LOW"),
    (r"(?i)input\s*\([^)]*\)\s*\)", "input() — در پایتون ۲ خطرناک بوده (در ۳ بی‌خطر)", "INFO"),
]

TODO_RE = re.compile(r"(?i)#\s*(TODO|FIXME|XXX|HACK|BUG|NOTE|OPTIMIZE|REVIEW)\b[:\s]*(.*)")
JS_TODO_RE = re.compile(r"//\s*(TODO|FIXME|XXX|HACK|BUG|NOTE|OPTIMIZE)\b[:\s]*(.*)")

MAX_FUNC_LINES = 60
MAX_ARGS = 6
MAX_COMPLEXITY = 12


def complexity_of(node: ast.AST) -> int:
    """پیچیدگی سایکلوماتیک تقریبی."""
    score = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler,
                              ast.With, ast.AsyncWith, ast.Assert, ast.IfExp)):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += len(child.values) - 1
        elif isinstance(child, ast.comprehension):
            score += 1
    return score


def analyze_python(path: Path, rel: str, stats: Stats, source: str) -> None:
    lines = source.splitlines()
    indent = 0
    for line in lines:
        stripped = line.strip()
        if not stripped:
            stats.blank_lines += 1
        elif stripped.startswith("#"):
            stats.comment_lines += 1
        else:
            stats.code_lines += 1

    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        stats.add("HIGH", "syntax", rel, e.lineno or 0, f"خطای سینتکس: {e.msg}")
        return

    # توابع و کلاس‌ها
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            stats.functions += 1
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            if length > MAX_FUNC_LINES:
                stats.add("LOW", "quality", rel, node.lineno,
                          f"تابع «{node.name}» {length} خط است (حد توصیه‌شده {MAX_FUNC_LINES})")
            args = [a for a in node.args.args if a.arg not in ("self", "cls")]
            if len(args) > MAX_ARGS:
                stats.add("LOW", "quality", rel, node.lineno,
                          f"تابع «{node.name}» {len(args)} پارامتر دارد")
            comp = complexity_of(node)
            stats.complexity.append((rel, node.name, comp))
            if comp > MAX_COMPLEXITY:
                stats.add("MED", "complexity", rel, node.lineno,
                          f"پیچیدگی تابع «{node.name}» = {comp} (حد {MAX_COMPLEXITY})")

            # کد مرده: بعد از return
            body = node.body
            for i, stmt in enumerate(body[:-1]):
                if isinstance(stmt, (ast.Return, ast.Raise, ast.Continue, ast.Break)):
                    nxt = body[i + 1]
                    if not isinstance(nxt, ast.Pass):
                        stats.add("MED", "deadcode", rel, nxt.lineno,
                                  f"کد غیرقابل‌دسترس بعد از «{type(stmt).__name__}» در تابع «{node.name}»")

            # except بدون نوع خاص
            for sub in ast.walk(node):
                if isinstance(sub, ast.ExceptHandler):
                    if sub.type is None:
                        stats.add("LOW", "quality", rel, sub.lineno,
                                  "except بدون نوع خطا — خطاهای واقعی را پنهان می‌کند")
                    elif isinstance(sub.type, ast.Name) and sub.type.id == "Exception":
                        body_src = ast.get_source_segment(source, sub)
                        if body_src and "raise" not in body_src and "logging" not in body_src:
                            stats.add("LOW", "quality", rel, sub.lineno,
                                      "except Exception که خطا را بی‌صدا می‌بلعد")

        elif isinstance(node, ast.ClassDef):
            stats.classes += 1
            if len(node.bases) > 2:
                stats.add("LOW", "quality", rel, node.lineno,
                          f"کلاس «{node.name}» از {len(node.bases)} کلاس ارث‌بری می‌کند")

        elif isinstance(node, ast.Compare):
            # فرق گذاشتن با is
            for op, comp in zip(node.ops, node.comparators):
                if isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(comp, (ast.Constant,)):
                    if comp.value is True or comp.value is False or comp.value is None:
                        stats.add("INFO", "quality", rel, node.lineno,
                                  f"به‌جای == با {comp.value!r} بهتر است از is استفاده شود")

        elif isinstance(node, ast.Call):
            # مقایسه با None در شرط
            pass

    # mutables به‌عنوان مقدار پیش‌فرض
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for default in node.args.defaults + [d for d in node.args.kw_defaults if d]:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    stats.add("MED", "bug", rel, node.lineno,
                              f"مقدار پیش‌فرض تغییرپذیر در «{node.name}» — باگ کلاسیک پایتون")


def analyze_generic(path: Path, rel: str, stats: Stats, source: str) -> None:
    lines = source.splitlines()
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped:
            stats.blank_lines += 1
        elif stripped.startswith(("//", "/*", "*", "#")):
            stats.comment_lines += 1
        else:
            stats.code_lines += 1


def check_patterns(rel: str, source: str, stats: Stats, is_python: bool) -> None:
    lines = source.splitlines()

    for i, line in enumerate(lines, 1):
        if len(line) > 140:
            stats.add("LOW", "style", rel, i, f"خط بسیار بلند ({len(line)} کاراکتر)")
        if "\t" in line and "    " in line:
            stats.add("INFO", "style", rel, i, "ترکیب tab و space در یک خط")
        if line.rstrip() != line:
            stats.add("INFO", "style", rel, i, "فاصله انتهای خط")

    for pattern, message, *rest in SECURITY_PATTERNS:
        severity = rest[0] if rest else "MED"
        for m in re.finditer(pattern, source):
            line_no = source[: m.start()].count("\n") + 1
            if pattern in ("\\.\\./\\.\\./",) and source.count("\n") > 5000:
                continue
            stats.add(severity, "security", rel, line_no, message)

    for pattern, message in SECRET_PATTERNS:
        for m in re.finditer(pattern, source):
            line_no = source[: m.start()].count("\n") + 1
            value = m.group(m.lastindex) if m.lastindex else ""
            if value and (value.lower() in ("none", "null", "changeme", "your_key_here",
                                            "your-api-key", "xxxx", "***", "")):
                continue
            if "$" in value or "{" in value or "getenv" in source[max(0, m.start() - 80):m.start()]:
                continue
            stats.add("HIGH", "secret", rel, line_no, message)

    todo_re = TODO_RE if is_python else JS_TODO_RE
    for i, line in enumerate(lines, 1):
        m = todo_re.search(line)
        if m:
            tag = m.group(1).upper()
            sev = "MED" if tag in ("FIXME", "BUG", "HACK", "XXX") else "INFO"
            text = m.group(2).strip()[:70]
            stats.add(sev, "todo", rel, i, f"{tag}: {text}" if text else tag)


def find_duplicates(root: Path, files: list[Path], min_lines: int, ignore: set[str]) -> list[tuple[str, int, str, int]]:
    """پیدا کردن بلوک‌های کد تکراری با هش پنجره لغزان."""
    blocks: dict[str, list[tuple[str, int]]] = defaultdict(list)

    for path in files:
        rel = str(path.relative_to(root))
        source = read_text(path)
        raw_lines = [re.sub(r"\s+", " ", ln).strip() for ln in source.splitlines()]
        # حذف خطوط خالی و کامنت که پنجره را می‌شکنند
        lines = [ln for ln in raw_lines if ln and not ln.startswith(("#", "//", "*", "/*"))]
        if len(lines) < min_lines:
            continue
        for i in range(len(lines) - min_lines + 1):
            window = "\n".join(lines[i : i + min_lines])
            digest = hashlib.md5(window.encode()).hexdigest()
            blocks[digest].append((rel, i + 1, "\n".join(lines[i : i + min_lines])))

    results = []
    seen_pairs: set[tuple] = set()
    for digest, occurrences in blocks.items():
        if len(occurrences) < 2:
            continue
        # فقط وقتی حداقل دو محل با فاصله معنادار داشته باشیم
        first = occurrences[0]
        for other in occurrences[1:]:
            key = (first[0], other[0], first[1] // min_lines)
            if key in seen_pairs:
                continue
            seen_pairs.add(key)
            results.append((first[0], first[1], other[0], other[1], first[2]))
            break
    return results


# ---------------------------------------------------------------- commands
def gather(args, stats: Stats) -> tuple[Path, list[Path]]:
    root = Path(args.path).expanduser().resolve()
    if not root.exists():
        raise SystemExit(f"مسیر پیدا نشد: {root}")

    exts = set(args.ext.split(",")) if args.ext else set(DEFAULT_EXT)
    ignore = DEFAULT_IGNORE | set(args.ignore or [])

    if root.is_file():
        files = [root]
        root = root.parent
    else:
        files = list(iter_files(root, exts, ignore))

    stats.files = len(files)
    return root, files


def cmd_report(args) -> None:
    stats = Stats()
    root, files = gather(args, stats)
    if not files:
        raise SystemExit("هیچ فایلی با این پسوندها پیدا نشد.")

    print(f"در حال بررسی {len(files)} فایل در {root} ...\n")

    for path in files:
        rel = str(path.relative_to(root))
        source = read_text(path)
        if not source:
            continue
        stats.lines += len(source.splitlines())
        is_py = path.suffix.lower() == ".py"
        if is_py:
            analyze_python(path, rel, stats, source)
        else:
            analyze_generic(path, rel, stats, source)
        check_patterns(rel, source, stats, is_py)

    # خروجی
    by_cat = Counter(f.category for f in stats.findings)
    by_sev = Counter(f.severity for f in stats.findings)

    print("=" * 68)
    print("  خلاصه پروژه")
    print("=" * 68)
    print(f"  فایل‌ها        : {stats.files:,}")
    print(f"  خطوط کل       : {stats.lines:,}")
    print(f"  خطوط کد       : {stats.code_lines:,}")
    print(f"  خطوط کامنت    : {stats.comment_lines:,}")
    print(f"  خطوط خالی     : {stats.blank_lines:,}")
    if stats.lines:
        ratio = stats.comment_lines / max(1, stats.code_lines) * 100
        print(f"  نسبت کامنت    : {ratio:.1f}%  ({'خوب' if ratio > 10 else 'کم — کامنت بیشتری اضافه کن'})")
    print(f"  توابع         : {stats.functions:,}")
    print(f"  کلاس‌ها        : {stats.classes:,}")

    if stats.complexity:
        avg = sum(c for _, _, c in stats.complexity) / len(stats.complexity)
        worst = sorted(stats.complexity, key=lambda x: -x[2])[:5]
        print(f"  میانگین پیچیدگی: {avg:.1f}")
        print("\n  پیچیده‌ترین توابع:")
        for rel, name, comp in worst:
            color = "91" if comp > MAX_COMPLEXITY else ("93" if comp > 7 else "92")
            print(f"    {c(str(comp).rjust(3), color)}  {name:<30} {rel}")

    print("\n" + "=" * 68)
    print("  یافته‌ها")
    print("=" * 68)
    for sev in ("HIGH", "MED", "LOW", "INFO"):
        if by_sev.get(sev):
            print(f"  {c(sev.rjust(4), SEV_COLOR[sev])} : {by_sev[sev]}")

    if not stats.findings:
        print("\n  هیچ مشکلی پیدا نشد.")
        return

    print()
    for sev in ("HIGH", "MED", "LOW", "INFO"):
        items = [f for f in stats.findings if f.severity == sev]
        if not items:
            continue
        print(c(f"--- {sev} ({len(items)}) ---", SEV_COLOR[sev]))
        for f in items[: args.limit]:
            print(f"  {f.file}:{f.line}  [{f.category}] {f.message}")
        if len(items) > args.limit:
            print(f"  ... و {len(items) - args.limit} مورد دیگر")
        print()

    if args.json:
        out = Path(args.json)
        out.write_text(json.dumps(
            [{"severity": f.severity, "category": f.category, "file": f.file,
              "line": f.line, "message": f.message} for f in stats.findings],
            ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"گزارش JSON ذخیره شد: {out}")


def cmd_todos(args) -> None:
    stats = Stats()
    root, files = gather(args, stats)
    found = []
    for path in files:
        rel = str(path.relative_to(root))
        source = read_text(path)
        is_py = path.suffix.lower() == ".py"
        todo_re = TODO_RE if is_py else JS_TODO_RE
        for i, line in enumerate(source.splitlines(), 1):
            m = todo_re.search(line)
            if m:
                found.append((m.group(1).upper(), rel, i, m.group(2).strip()[:60]))

    if not found:
        print("هیچ TODO/FIXME پیدا نشد. تمیز کار می‌کنی.")
        return

    by_tag = Counter(t for t, *_ in found)
    print(f"{len(found)} مورد در {len({f[1] for f in found})} فایل\n")
    print("بر اساس نوع: " + "  ".join(f"{t}={n}" for t, n in by_tag.most_common()) + "\n")

    for tag, rel, line, text in sorted(found, key=lambda x: (x[1], x[2])):
        color = "93" if tag in ("FIXME", "BUG", "HACK") else "90"
        print(f"  {c(tag.ljust(8), color)} {rel}:{line}  {text}")


def cmd_unused(args) -> None:
    root = Path(args.path).expanduser().resolve()
    ignore = DEFAULT_IGNORE | set(args.ignore or [])
    files = list(iter_files(root, {"py"}, ignore))
    if not files:
        raise SystemExit("فایل پایتونی پیدا نشد.")

    defined: dict[str, tuple[str, int]] = {}
    all_source = ""

    for path in files:
        rel = str(path.relative_to(root))
        source = read_text(path)
        all_source += "\n" + source
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("_") or node.name in ("main",):
                    continue
                if any(isinstance(d, ast.Name) and d.id == "abstractmethod" for d in node.decorator_list):
                    continue
                defined[node.name] = (rel, node.lineno)

    # شمارش استفاده‌ها
    usages = Counter()
    for name in defined:
        usages[name] = len(re.findall(rf"\b{re.escape(name)}\b", all_source))

    unused = [(n, *info) for n, info in defined.items() if usages[n] <= 1]
    possibly = [(n, *info) for n, info in defined.items() if usages[n] == 2]

    print(f"{len(defined)} تابع سراسری در {len(files)} فایل بررسی شد\n")
    if unused:
        print(c(f"--- بدون استفاده ({len(unused)}) ---", "93"))
        for name, rel, line in sorted(unused, key=lambda x: x[1]):
            print(f"  {rel}:{line}  {name}")
    if possibly:
        print(c(f"\n--- فقط یک بار استفاده شده ({len(possibly)}) ---", "90"))
        for name, rel, line in sorted(possibly, key=lambda x: x[1])[: args.limit]:
            print(f"  {rel}:{line}  {name}")
    if not unused and not possibly:
        print("همه توابع استفاده شده‌اند.")

    print("\nتوجه: توابعی که فقط در فایل‌های دیگر import می‌شوند یا با getattr صدا زده می‌شوند")
    print("ممکن است اشتباها در این لیست بیایند. قبل از حذف مطمئن شو.")


def cmd_dupes(args) -> None:
    root = Path(args.path).expanduser().resolve()
    ignore = DEFAULT_IGNORE | set(args.ignore or [])
    exts = set(args.ext.split(",")) if args.ext else (DEFAULT_EXT | JS_EXT)
    files = list(iter_files(root, exts, ignore))

    print(f"جستجوی کد تکراری در {len(files)} فایل (پنجره {args.min_lines} خط)...\n")
    dupes = find_duplicates(root, files, args.min_lines, ignore)

    if not dupes:
        print("کد تکراری قابل توجهی پیدا نشد.")
        return

    print(c(f"{len(dupes)} بلوک تکراری پیدا شد:\n", "93"))
    for a_file, a_line, b_file, b_line, snippet in sorted(dupes, key=lambda x: x[0])[: args.limit]:
        print(f"  {a_file}:{a_line}  <==>  {b_file}:{b_line}")
        for ln in snippet.splitlines()[:4]:
            print(f"      {c('|', '90')} {ln[:76]}")
        print()

    total_lines = sum(args.min_lines for _ in dupes)
    print(f"حدود {total_lines} خط کد تکراری. با استخراج به تابع/ماژول مشترک قابل حذف است.")


def cmd_security(args) -> None:
    stats = Stats()
    root, files = gather(args, stats)
    for path in files:
        rel = str(path.relative_to(root))
        source = read_text(path)
        check_patterns(rel, source, stats, path.suffix.lower() == ".py")

    sec = [f for f in stats.findings if f.category in ("security", "secret")]
    sec.sort(key=lambda f: {"HIGH": 0, "MED": 1, "LOW": 2, "INFO": 3}[f.severity])

    if not sec:
        print(f"{len(files)} فایل بررسی شد — مشکل امنیتی پیدا نشد.")
        return

    print(c(f"{len(sec)} مورد امنیتی در {len({f.file for f in sec})} فایل:\n", "91"))
    for f in sec[: args.limit]:
        print(f"  {c(f.severity.rjust(4), SEV_COLOR[f.severity])}  {f.file}:{f.line}")
        print(f"        {f.message}")
    if len(sec) > args.limit:
        print(f"\n  ... و {len(sec) - args.limit} مورد دیگر")

    print("\nهشدار: این بررسی سطحی است. برای امنیت جدی از bandit و pip-audit استفاده کن.")
    print("  pip install bandit && bandit -r .")


def cmd_metrics(args) -> None:
    stats = Stats()
    root, files = gather(args, stats)

    per_file = []
    for path in files:
        rel = str(path.relative_to(root))
        source = read_text(path)
        lines = source.splitlines()
        code = [ln for ln in lines if ln.strip() and not ln.strip().startswith(("#", "//", "*"))]
        funcs = 0
        try:
            tree = ast.parse(source)
            funcs = sum(1 for n in ast.walk(tree)
                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
        except (SyntaxError, ValueError):
            pass
        per_file.append((rel, len(code), funcs))

    per_file.sort(key=lambda x: -x[1])
    print(f"{'فایل':<52} {'خط کد':>8} {'تابع':>6}")
    print("-" * 70)
    for rel, lines, funcs in per_file[: args.limit]:
        print(f"{rel[:50]:<52} {lines:>8,} {funcs:>6}")
    print("-" * 70)
    print(f"{'مجموع':<52} {sum(p[1] for p in per_file):>8,} {sum(p[2] for p in per_file):>6}")

    if len(per_file) > args.limit:
        print(f"\n... و {len(per_file) - args.limit} فایل دیگر")


def main() -> None:
    parser = argparse.ArgumentParser(description="تحلیلگر کیفیت کد (بدون وابستگی خارجی)")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p):
        p.add_argument("path", nargs="?", default=".")
        p.add_argument("--ext", help="پسوندها با کاما، مثلا py,js,ts")
        p.add_argument("--ignore", nargs="*", help="پوشه‌هایی که نادیده گرفته شوند")
        p.add_argument("--limit", type=int, default=40, help="حداکثر موارد نمایشی هر بخش")
        return p

    p = common(sub.add_parser("report", help="گزارش کامل"))
    p.add_argument("--json", help="ذخیره یافته‌ها در فایل JSON")
    p.set_defaults(func=cmd_report)

    p = common(sub.add_parser("todos", help="لیست TODO/FIXME"))
    p.set_defaults(func=cmd_todos)

    p = common(sub.add_parser("unused", help="توابع استفاده‌نشده"))
    p.set_defaults(func=cmd_unused)

    p = common(sub.add_parser("dupes", help="کد تکراری"))
    p.add_argument("--min-lines", type=int, default=6, help="حداقل خطوط هر بلوک تکراری")
    p.set_defaults(func=cmd_dupes)

    p = common(sub.add_parser("security", help="بررسی امنیتی"))
    p.set_defaults(func=cmd_security)

    p = common(sub.add_parser("metrics", help="آمار خطوط هر فایل"))
    p.set_defaults(func=cmd_metrics)

    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\nلغو شد.")
        sys.exit(130)


if __name__ == "__main__":
    main()
