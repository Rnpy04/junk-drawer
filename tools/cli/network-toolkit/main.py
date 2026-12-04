"""
net_toolkit - جعبه‌ابزار شبکه و وب
=================================
ابزارهای کاربردی شبکه بدون نیاز به کتابخانه خارجی (فقط کتابخانه استاندارد پایتون).

دستورها:
    ports   اسکن پورت‌های یک هاست
    ping    پینگ TCP (بدون دسترسی ادمین)
    dns     رکوردهای DNS
    whois   اطلاعات ثبت دامنه
    ssl     بررسی گواهی SSL و تاریخ انقضا
    headers هدرهای HTTP و بررسی امنیتی
    ip      اطلاعات آیپی خودت یا یک آیپی دیگر
    speed   تخمین سرعت دانلود
    subnet  محاسبه شبکه و محدوده IP
    serve   راه‌اندازی وب‌سرور محلی برای پوشه
    scan    اسکن شبکه محلی برای پیدا کردن دستگاه‌های روشن

نمونه‌ها:
    python main.py ports example.com --range 1-1024
    python main.py ssl google.com
    python main.py subnet 192.168.1.10/24
    python main.py serve . --port 8000
    python main.py scan 192.168.1.0/24
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import http.server
import ipaddress
import json
import os
import re
import socket
import socketserver
import ssl
import struct
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) net_toolkit/1.0"


def c(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if sys.stdout.isatty() else text


def ok(t: str) -> str:
    return c(t, "92")


def bad(t: str) -> str:
    return c(t, "91")


def warn(t: str) -> str:
    return c(t, "93")


def head(t: str) -> str:
    return c(t, "96")


# ---------------------------------------------------------------- ports
COMMON = {
    20: "FTP-data", 21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS",
    67: "DHCP", 80: "HTTP", 110: "POP3", 111: "RPC", 123: "NTP", 135: "RPC-w",
    137: "NetBIOS", 139: "NetBIOS", 143: "IMAP", 161: "SNMP", 389: "LDAP",
    443: "HTTPS", 445: "SMB", 465: "SMTPS", 500: "IKE", 514: "Syslog", 587: "SMTP-sub",
    631: "IPP", 636: "LDAPS", 873: "rsync", 993: "IMAPS", 995: "POP3S",
    1080: "SOCKS", 1194: "OpenVPN", 1433: "MSSQL", 1521: "Oracle", 1723: "PPTP",
    2049: "NFS", 2082: "cPanel", 2181: "Zookeeper", 3000: "Dev-HTTP", 3306: "MySQL",
    3389: "RDP", 4444: "metasploit", 5000: "Flask/UPnP", 5432: "PostgreSQL",
    5672: "AMQP", 5900: "VNC", 5984: "CouchDB", 6379: "Redis", 7001: "WebLogic",
    8000: "HTTP-alt", 8080: "HTTP-proxy", 8081: "HTTP-alt", 8443: "HTTPS-alt",
    8888: "Jupyter", 9000: "PHP-FPM", 9090: "Prometheus", 9200: "Elasticsearch",
    11211: "Memcached", 27017: "MongoDB", 50000: "SAP",
}

RISKY = {23: "Telnet — بدون رمزنگاری", 21: "FTP — بدون رمزنگاری", 445: "SMB — خطر باج‌گیر",
         3389: "RDP — هدف رایج حمله", 1433: "MSSQL — دیتابیس باز", 3306: "MySQL — دیتابیس باز",
         5432: "PostgreSQL — دیتابیس باز", 6379: "Redis — معمولا بدون رمز",
         27017: "MongoDB — بررسی احراز هویت", 9200: "Elasticsearch — بررسی احراز هویت",
         11211: "Memcached — بدون احراز هویت", 5900: "VNC — هدف رایج"}


def parse_range(spec: str) -> list[int]:
    ports: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            ports.update(range(int(a), int(b) + 1))
        elif part:
            ports.add(int(part))
    return sorted(p for p in ports if 0 < p < 65536)


def tcp_probe(host: str, port: int, timeout: float = 1.0) -> tuple[bool, float]:
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True, (time.perf_counter() - start) * 1000
    except (socket.timeout, OSError):
        return False, 0.0


def cmd_ports(args) -> None:
    host = args.host
    try:
        ip = socket.gethostbyname(host)
    except socket.gaierror:
        raise SystemExit(f"نام هاست حل نشد: {host}")

    port_list = parse_range(args.range) if args.range else sorted(COMMON)
    print(f"اسکن {host} ({ip}) — {len(port_list)} پورت، {args.workers} رشته موازی\n")

    open_ports: list[tuple[int, float]] = []
    start = time.perf_counter()

    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(tcp_probe, ip, p, args.timeout): p for p in port_list}
        done = 0
        for fut in cf.as_completed(futures):
            port = futures[fut]
            is_open, ms = fut.result()
            done += 1
            if is_open:
                open_ports.append((port, ms))
            if args.verbose and done % 200 == 0:
                print(f"  ... {done}/{len(port_list)} بررسی شد", end="\r")

    elapsed = time.perf_counter() - start
    print(f"\n{len(open_ports)} پورت باز در {elapsed:.1f} ثانیه:\n")
    for port, ms in sorted(open_ports):
        service = COMMON.get(port, "?")
        flag = f"  {bad('خطر: ' + RISKY[port])}" if port in RISKY else ""
        print(f"  {ok(f'{port:>5}')}  {service:<16} {ms:>7.1f}ms{flag}")

    if not open_ports:
        print("  هیچ پورت بازی پیدا نشد.")


# ---------------------------------------------------------------- ping
def cmd_ping(args) -> None:
    host = args.host
    port = args.port
    print(f"پینگ TCP به {host}:{port} — {args.count} بار\n")
    times = []
    ok_count = 0
    for i in range(args.count):
        is_open, ms = tcp_probe(host, port, args.timeout)
        if is_open:
            ok_count += 1
            times.append(ms)
            print(f"  [{i + 1}] {ok(ok(m) if False else f'{ms:.1f} ms')}")
        else:
            print(f"  [{i + 1}] {bad('بی‌پاسخ')}")
        if i < args.count - 1:
            time.sleep(args.interval)

    print(f"\n{ok_count}/{args.count} پاسخ")
    if times:
        print(f"  کمینه: {min(times):.1f}ms   بیشینه: {max(times):.1f}ms   میانگین: {sum(times) / len(times):.1f}ms")
        if len(times) > 1:
            jitter = sum(abs(times[i] - times[i - 1]) for i in range(1, len(times))) / (len(times) - 1)
            print(f"  نوسان (jitter): {jitter:.1f}ms")


# ---------------------------------------------------------------- dns
def cmd_dns(args) -> None:
    name = args.name
    print(head(f"DNS: {name}\n"))

    types = args.types or ["A", "AAAA", "MX", "NS", "TXT", "CNAME"]
    for rtype in types:
        try:
            import subprocess

            if sys.platform == "win32":
                cmd = ["nslookup", f"-type={rtype}", name]
            else:
                cmd = ["dig", "+short", f"-t{rtype}", name]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            out = proc.stdout.strip()
            if not out or "can't find" in out.lower() or "NXDOMAIN" in out:
                continue
            print(f"{warn(rtype)}:")
            for line in out.splitlines():
                # فیلتر خطوط پرحجم nslookup
                if any(skip in line for skip in ("Server:", "Address:", "Non-authoritative", "^", "Name:")):
                    continue
                if f"{rtype} = " in line:
                    print(f"    {line.split('=', 1)[1].strip()}")
                elif sys.platform != "win32" and line.strip():
                    print(f"    {line.strip()}")
            print()
        except Exception as e:
            print(f"  خطا در {rtype}: {e}")

    try:
        print(f"{warn('reverse')}: {socket.gethostbyaddr(name)[0]}")
    except Exception:
        pass


# ---------------------------------------------------------------- whois
def cmd_whois(args) -> None:
    domain = args.domain.replace("https://", "").replace("http://", "").split("/")[0]
    tld = domain.rsplit(".", 1)[-1]
    server = args.server or {
        "com": "whois.verisign-grs.com", "net": "whois.verisign-grs.com",
        "org": "whois.pir.org", "ir": "whois.nic.ir", "io": "whois.nic.io",
        "dev": "whois.nic.google", "ai": "whois.nic.ai", "info": "whois.afilias.net",
    }.get(tld, f"whois.nic.{tld}")

    print(f"WHOIS {domain} از {server}\n")
    try:
        with socket.create_connection((server, 43), timeout=10) as s:
            s.sendall((domain + "\r\n").encode())
            chunks = []
            while True:
                data = s.recv(4096)
                if not data:
                    break
                chunks.append(data)
        text = b"".join(chunks).decode("utf-8", errors="replace")
    except Exception as e:
        raise SystemExit(f"اتصال به سرور WHOIS ناموفق: {e}")

    wanted = re.compile(
        r"(registrar|creation date|created|expiry|expiration|updated|name server|"
        r"status|registrant|org|dnssec|expire)", re.IGNORECASE)

    shown = 0
    for line in text.splitlines():
        if ":" in line and wanted.search(line):
            key, _, value = line.partition(":")
            value = value.strip()
            if value and value.lower() not in ("redacted for privacy", "not disclosed"):
                print(f"  {warn(key.strip()[:28]):<32} {value[:90]}")
                shown += 1
    if not shown:
        print(text[:1500])


# ---------------------------------------------------------------- ssl
def cmd_ssl(args) -> None:
    host = args.host
    port = args.port
    print(f"گواهی SSL برای {host}:{port}\n")

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        with socket.create_connection((host, port), timeout=10) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
                version = ssock.version()
                cipher = ssock.cipher()
    except Exception as e:
        raise SystemExit(f"اتصال SSL ناموفق: {e}")

    def parse_date(s: str) -> datetime | None:
        try:
            return datetime.strptime(s, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        except (ValueError, TypeError):
            return None

    not_after = parse_date(cert.get("notAfter", ""))
    not_before = parse_date(cert.get("notBefore", ""))

    print(f"  پروتکل      : {version}")
    print(f"  رمزنگاری    : {cipher[0]} ({cipher[2]} بیت)" if cipher else "")

    if not_before:
        print(f"  صادر شده    : {not_before:%Y-%m-%d %H:%M} UTC")
    if not_after:
        days = (not_after - datetime.now(timezone.utc)).days
        color = ok if days > 30 else (warn if days > 7 else bad)
        print(f"  انقضا       : {not_after:%Y-%m-%d %H:%M} UTC")
        print(f"  روز باقی‌مانده: {color(str(days))}")

    subject = dict(x[0] for x in cert.get("subject", ()))
    issuer = dict(x[0] for x in cert.get("issuer", ()))
    print(f"  دامنه       : {subject.get('commonName', '-')}")
    print(f"  صادرکننده   : {issuer.get('organizationName', issuer.get('commonName', '-'))}")

    sans = cert.get("subjectAltName", ())
    if sans:
        names = [v for k, v in sans if k == "DNS"]
        print(f"  دامنه‌های پوشش: {len(names)} مورد")
        for n in names[:8]:
            print(f"      {n}")
        if len(names) > 8:
            print(f"      ... و {len(names) - 8} مورد دیگر")

    if days <= 14:
        print(f"\n  {bad('!! گواهی به‌زودی منقضی می‌شود')}")


# ---------------------------------------------------------------- headers
SECURITY_HEADERS = {
    "strict-transport-security": "HSTS — اجبار HTTPS",
    "content-security-policy": "CSP — محافظت از XSS",
    "x-content-type-options": "جلوگیری از MIME sniffing",
    "x-frame-options": "محافظت از Clickjacking",
    "referrer-policy": "کنترل اطلاعات Referrer",
    "permissions-policy": "کنترل دسترسی APIهای مرورگر",
}


def cmd_headers(args) -> None:
    url = args.url if "://" in args.url else "https://" + args.url
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        start = time.perf_counter()
        with urllib.request.urlopen(req, timeout=15) as resp:
            elapsed = (time.perf_counter() - start) * 1000
            status = resp.status
            headers = dict(resp.headers.items())
            body = resp.read(4096)
    except urllib.error.HTTPError as e:
        elapsed = 0
        status = e.code
        headers = dict(e.headers.items())
        body = e.read(4096)
    except Exception as e:
        raise SystemExit(f"درخواست ناموفق: {e}")

    print(head(f"{url}\n"))
    print(f"  وضعیت      : {ok(str(status)) if status < 400 else bad(str(status))}")
    print(f"  زمان پاسخ  : {elapsed:.0f} ms")
    print(f"  حجم (تقریبی): {len(body)} بایت\n")

    print(head("--- هدرهای پاسخ ---"))
    for k, v in headers.items():
        print(f"  {k:<28} {v[:90]}")

    print(head("\n--- بررسی امنیتی ---"))
    lower = {k.lower(): v for k, v in headers.items()}
    score = 0
    for h, desc in SECURITY_HEADERS.items():
        if h in lower:
            print(f"  {ok('✓')} {h:<28} {desc}")
            score += 1
        else:
            print(f"  {bad('✗')} {h:<28} {desc}")
    print(f"\n  امتیاز امنیتی: {score}/{len(SECURITY_HEADERS)}")
    if "server" in lower:
        print(f"  سرور: {lower['server']}" + (warn("  (نسخه سرور افشا شده)") if any(ch.isdigit() for ch in lower["server"]) else ""))


# ---------------------------------------------------------------- ip
def cmd_ip(args) -> None:
    target = args.address
    if not target:
        try:
            req = urllib.request.Request("https://ipinfo.io/json", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read())
            print(head("اطلاعات آیپی عمومی تو\n"))
            labels = {
                "ip": "آیپی", "city": "شهر", "region": "استان", "country": "کشور",
                "loc": "مختصات", "org": "سازمان/اپراتور", "timezone": "منطقه زمانی",
                "postal": "کد پستی", "hostname": "هاست",
            }
            for key, label in labels.items():
                if data.get(key):
                    print(f"  {label:<16} {data[key]}")
        except Exception as e:
            print(f"دریافت اطلاعات آیپی ناموفق: {e}")
        print()
        target = None

    if target:
        print(head(f"بررسی {target}\n"))
        try:
            ip = ipaddress.ip_address(target)
            print(f"  نسخه        : IPv{ip.version}")
            print(f"  خصوصی       : {'بله' if ip.is_private else 'خیر'}")
            print(f"  Loopback    : {'بله' if ip.is_loopback else 'خیر'}")
            print(f"  Multicast   : {'بله' if ip.is_multicast else 'خیر'}")
            print(f"  سراسری      : {'بله' if ip.is_global else 'خیر'}")
            if ip.version == 4:
                first = int(str(ip).split(".")[0])
                cls = "A" if first < 128 else ("B" if first < 192 else ("C" if first < 224 else "D/E"))
                print(f"  کلاس        : {cls}")
                print(f"  8 بیت اول   : {first}.0.0.0/8")
            print(f"  بسته‌بندی‌شده : {ip.packed.hex()}")
            rev = ip.reverse_pointer
            print(f"  reverse ptr : {rev}")
            try:
                print(f"  رزولوشن     : {socket.gethostbyaddr(str(ip))[0]}")
            except Exception:
                pass
        except ValueError:
            try:
                print(f"  رزولوشن به  : {socket.gethostbyname(target)}")
            except socket.gaierror:
                print("  آدرس IPv4/IPv6 معتبر نیست و نام دامنه هم حل نشد.")

    if args.interfaces:
        print(head("\n--- کارت‌های شبکه محلی ---"))
        hostname = socket.gethostname()
        print(f"  نام دستگاه: {hostname}")
        try:
            for info in socket.getaddrinfo(hostname, None):
                addr = info[4][0]
                if ":" not in addr and not addr.startswith("127."):
                    print(f"  آیپی محلی : {addr}")
        except Exception:
            pass


# ---------------------------------------------------------------- speed
def cmd_speed(args) -> None:
    url = args.url or "https://speed.cloudflare.com/__down?bytes=10000000"
    size = args.size_mb * 1024 * 1024
    if not args.url and size != 10_000_000:
        url = f"https://speed.cloudflare.com/__down?bytes={size}"

    print(f"تست سرعت دانلود از:\n  {url}\n")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    start = time.perf_counter()
    downloaded = 0
    samples: list[tuple[float, int]] = []
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            while True:
                block = resp.read(65536)
                if not block:
                    break
                downloaded += len(block)
                elapsed = time.perf_counter() - start
                samples.append((elapsed, downloaded))
                if downloaded >= size:
                    break
                if elapsed > 0.3:
                    pct = min(100, downloaded * 100 // size)
                    mbps = downloaded * 8 / elapsed / 1e6
                    print(f"\r  {pct:>3}% | {downloaded / 1e6:>7.1f} MB | {mbps:>7.1f} Mbps", end="")
    except Exception as e:
        raise SystemExit(f"تست ناموفق: {e}")

    elapsed = time.perf_counter() - start
    avg_mbps = downloaded * 8 / elapsed / 1e6

    # سرعت لحظه‌ای در ثانیه آخر
    recent = [s for s in samples if s[0] > elapsed - 1.0]
    instant = 0.0
    if len(recent) > 1:
        instant = (recent[-1][1] - recent[0][1]) * 8 / (recent[-1][0] - recent[0][0]) / 1e6

    print(f"\n\n  حجم دانلود  : {downloaded / 1e6:.1f} MB")
    print(f"  زمان        : {elapsed:.1f} ثانیه")
    print(f"  میانگین     : {ok(f'{avg_mbps:.1f} Mbps')}  ({avg_mbps / 8:.1f} MB/s)")
    if instant:
        print(f"  سرعت لحظه‌ای: {instant:.1f} Mbps")


# ---------------------------------------------------------------- subnet
def cmd_subnet(args) -> None:
    try:
        net = ipaddress.ip_network(args.cidr, strict=False)
    except ValueError as e:
        raise SystemExit(f"ورودی نامعتبر: {e}")

    print(head(f"محاسبه شبکه {args.cidr}\n"))
    print(f"  آدرس شبکه    : {net.network_address}")
    print(f"  ماسک         : {net.netmask}")
    print(f"  وایلدکارد    : {net.hostmask}")
    print(f"  برودکست      : {net.broadcast_address}")
    print(f"  پرفیکس       : /{net.prefixlen}")
    print(f"  تعداد کل آدرس: {net.num_addresses:,}")
    hosts = list(net.hosts())
    print(f"  تعداد هاست    : {max(0, len(hosts)):,}")
    if hosts:
        print(f"  اولین هاست   : {hosts[0]}")
        print(f"  آخرین هاست   : {hosts[-1]}")
        if len(hosts) > 12:
            print(f"  محدوده       : {hosts[0]} - {hosts[-1]}")
            print(f"\n  ۱۰ آدرس اول : {', '.join(str(h) for h in hosts[:10])}")

    ip = net.network_address
    print(f"\n  نوع          : {'خصوصی (RFC1918)' if ip.is_private else 'عمومی'}")
    print(f"  نسخه         : IPv{net.version}")
    if args.split:
        print(head(f"\n--- تقسیم به /{args.split} ---"))
        try:
            for sub in net.subnets(new_prefix=args.split):
                print(f"  {sub}")
        except ValueError as e:
            print(f"  {e}")


# ---------------------------------------------------------------- serve
def cmd_serve(args) -> None:
    root = Path(args.directory).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"پوشه پیدا نشد: {root}")

    handler = http.server.SimpleHTTPRequestHandler
    handler.extensions_map.update({".js": "text/javascript", ".json": "application/json",
                                   ".wasm": "application/wasm", ".md": "text/plain"})

    class Handler(handler):
        def log_message(self, fmt, *a):
            print(f"  [{datetime.now():%H:%M:%S}] {a[0]}")

    os.chdir(root)
    bind = args.host

    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    with Server((bind, args.port), Handler) as httpd:
        print(f"وب‌سرور محلی روی پوشه: {root}")
        print(f"  {ok(f'http://localhost:{args.port}')}")
        print(f"  {ok(f'http://127.0.0.1:{args.port}')}")
        if bind == "0.0.0.0":
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.connect(("8.8.8.8", 80))
                local = s.getsockname()[0]
                s.close()
                print(f"  {warn(f'http://{local}:{args.port}')}  (در شبکه محلی)")
            except Exception:
                pass
        print("\nبرای توقف Ctrl+C را بزن.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nسرور متوقف شد.")


# ---------------------------------------------------------------- scan
def cmd_scan(args) -> None:
    try:
        net = ipaddress.ip_network(args.cidr, strict=False)
    except ValueError as e:
        raise SystemExit(f"ورودی نامعتبر: {e}")

    hosts = list(net.hosts())
    if len(hosts) > 4096:
        raise SystemExit("شبکه بزرگ‌تر از /20 است — محدوده کوچک‌تری بده.")
    port = args.port
    print(f"اسکن {len(hosts)} آدرس روی پورت {port} — {args.workers} رشته موازی\n")

    def probe(ip):
        try:
            with socket.create_connection((str(ip), port), timeout=args.timeout):
                try:
                    name = socket.gethostbyaddr(str(ip))[0]
                except Exception:
                    name = ""
                return str(ip), name
        except (socket.timeout, OSError):
            return None

    alive = []
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(probe, hosts):
            if result:
                ip, name = result
                alive.append(result)
                print(f"  {ok('UP')}  {ip:<16} {name}")

    print(f"\n{len(alive)} دستگاه روشن پیدا شد (از {len(hosts)} آدرس)")


def main() -> None:
    parser = argparse.ArgumentParser(description="جعبه‌ابزار شبکه و وب")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ports", help="اسکن پورت")
    p.add_argument("host")
    p.add_argument("--range", help='محدوده پورت، مثلا "1-1024" یا "22,80,443"')
    p.add_argument("--timeout", type=float, default=1.0)
    p.add_argument("--workers", type=int, default=200)
    p.add_argument("--verbose", action="store_true")
    p.set_defaults(func=cmd_ports)

    p = sub.add_parser("ping", help="پینگ TCP")
    p.add_argument("host")
    p.add_argument("--port", type=int, default=443)
    p.add_argument("--count", type=int, default=4)
    p.add_argument("--interval", type=float, default=0.5)
    p.add_argument("--timeout", type=float, default=2.0)
    p.set_defaults(func=cmd_ping)

    p = sub.add_parser("dns", help="رکوردهای DNS")
    p.add_argument("name")
    p.add_argument("--types", nargs="*", help="مثلا A MX TXT")
    p.set_defaults(func=cmd_dns)

    p = sub.add_parser("whois", help="اطلاعات ثبت دامنه")
    p.add_argument("domain")
    p.add_argument("--server")
    p.set_defaults(func=cmd_whois)

    p = sub.add_parser("ssl", help="بررسی گواهی SSL")
    p.add_argument("host")
    p.add_argument("--port", type=int, default=443)
    p.set_defaults(func=cmd_ssl)

    p = sub.add_parser("headers", help="هدرهای HTTP و بررسی امنیتی")
    p.add_argument("url")
    p.set_defaults(func=cmd_headers)

    p = sub.add_parser("ip", help="اطلاعات آیپی")
    p.add_argument("address", nargs="?")
    p.add_argument("--interfaces", action="store_true", help="نمایش کارت‌های شبکه محلی")
    p.set_defaults(func=cmd_ip)

    p = sub.add_parser("speed", help="تست سرعت دانلود")
    p.add_argument("--url")
    p.add_argument("--size-mb", type=int, default=10)
    p.set_defaults(func=cmd_speed)

    p = sub.add_parser("subnet", help="محاسبه شبکه")
    p.add_argument("cidr", help='مثلا "192.168.1.0/24"')
    p.add_argument("--split", type=int, help="تقسیم به این پرفیکس")
    p.set_defaults(func=cmd_subnet)

    p = sub.add_parser("serve", help="وب‌سرور محلی")
    p.add_argument("directory", nargs="?", default=".")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--host", default="127.0.0.1", help="برای دسترسی از شبکه محلی: 0.0.0.0")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("scan", help="اسکن شبکه محلی")
    p.add_argument("cidr", help='مثلا "192.168.1.0/24"')
    p.add_argument("--port", type=int, default=445)
    p.add_argument("--timeout", type=float, default=0.6)
    p.add_argument("--workers", type=int, default=200)
    p.set_defaults(func=cmd_scan)

    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\nلغو شد.")
        sys.exit(130)


if __name__ == "__main__":
    main()
