"""
qrlib - تولیدکننده کد QR با پایتون خالص
======================================
بدون هیچ وابستگی خارجی. حالت byte، نسخه‌های ۱ تا ۱۰، سطوح تصحیح خطا L/M/Q/H.

خروجی: ماتریس ۰/۱، متن ASCII برای ترمینال، یا فایل PNG (اگر Pillow باشد).
"""

from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------- ثابت‌ها
EC_BITS = {"L": 1, "M": 0, "Q": 3, "H": 2}

# نسخه -> سطح -> (تعداد کدواژه تصحیح خطا در هر بلوک، [(تعداد بلوک، کدواژه داده), ...])
BLOCKS: dict[int, dict[str, tuple[int, list[tuple[int, int]]]]] = {
    1: {"L": (7, [(1, 19)]), "M": (10, [(1, 16)]), "Q": (13, [(1, 13)]), "H": (17, [(1, 9)])},
    2: {"L": (10, [(1, 34)]), "M": (16, [(1, 28)]), "Q": (22, [(1, 22)]), "H": (28, [(1, 16)])},
    3: {"L": (15, [(1, 55)]), "M": (26, [(1, 44)]), "Q": (18, [(2, 17)]), "H": (22, [(2, 13)])},
    4: {"L": (20, [(1, 80)]), "M": (18, [(2, 32)]), "Q": (26, [(2, 24)]), "H": (16, [(4, 9)])},
    5: {"L": (26, [(1, 108)]), "M": (24, [(2, 43)]), "Q": (18, [(2, 15), (2, 16)]),
        "H": (22, [(2, 11), (2, 12)])},
    6: {"L": (18, [(2, 68)]), "M": (16, [(4, 27)]), "Q": (24, [(4, 19)]), "H": (28, [(4, 15)])},
    7: {"L": (20, [(2, 78)]), "M": (18, [(4, 31)]), "Q": (18, [(2, 14), (4, 15)]),
        "H": (26, [(4, 13), (1, 14)])},
    8: {"L": (24, [(2, 97)]), "M": (22, [(2, 38), (2, 39)]), "Q": (22, [(4, 18), (2, 19)]),
        "H": (26, [(4, 14), (2, 15)])},
    9: {"L": (30, [(2, 116)]), "M": (22, [(3, 36), (2, 37)]), "Q": (20, [(4, 16), (4, 17)]),
        "H": (24, [(4, 12), (4, 13)])},
    10: {"L": (18, [(2, 68), (2, 69)]), "M": (26, [(4, 43), (1, 44)]), "Q": (24, [(6, 19), (2, 20)]),
         "H": (28, [(6, 15), (2, 16)])},
}

ALIGNMENT: dict[int, list[int]] = {
    1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30],
    6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50],
}

VERSION_INFO: dict[int, int] = {
    7: 0x07C94, 8: 0x085BC, 9: 0x09A99, 10: 0x0A4D3,
}


# ---------------------------------------------------------------- میدان گالوا GF(256)
EXP = [0] * 512
LOG = [0] * 256
_x = 1
for _i in range(255):
    EXP[_i] = _x
    LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]


def gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return EXP[LOG[a] + LOG[b]]


def rs_generator(n: int) -> list[int]:
    """چندجمله‌ای مولد رید-سالامون برای n کدواژه تصحیح خطا."""
    poly = [1]
    for i in range(n):
        new = [0] * (len(poly) + 1)
        for j, coef in enumerate(poly):
            new[j] ^= coef
            new[j + 1] ^= gf_mul(coef, EXP[i])
        poly = new
    return poly


def rs_encode(data: list[int], ec_len: int) -> list[int]:
    """محاسبه کدواژه‌های تصحیح خطا."""
    gen = rs_generator(ec_len)
    res = list(data) + [0] * ec_len
    for i in range(len(data)):
        coef = res[i]
        if coef == 0:
            continue
        for j, g in enumerate(gen):
            res[i + j] ^= gf_mul(g, coef)
    return res[len(data):]


# ---------------------------------------------------------------- کدگذاری داده
def data_codewords(version: int, level: str) -> int:
    _ec, groups = BLOCKS[version][level]
    return sum(n * d for n, d in groups)


def encode_data(text: str, version: int, level: str) -> list[int]:
    """رشته را به کدواژه‌های داده تبدیل می‌کند (حالت byte)."""
    payload = text.encode("utf-8")
    capacity = data_codewords(version, level) * 8

    count_bits = 8 if version <= 9 else 16
    if 4 + count_bits + len(payload) * 8 > capacity:
        raise ValueError(
            f"داده برای نسخه {version} سطح {level} بزرگ است "
            f"({len(payload)} بایت، ظرفیت {capacity // 8} بایت)"
        )

    bits: list[int] = []

    def push(value: int, length: int) -> None:
        for i in range(length - 1, -1, -1):
            bits.append((value >> i) & 1)

    push(0b0100, 4)               # نشانگر حالت byte
    push(len(payload), count_bits)  # تعداد کاراکتر
    for byte in payload:
        push(byte, 8)

    # ترمینیتور
    push(0, min(4, capacity - len(bits)))
    # پر کردن تا مرز بایت
    while len(bits) % 8:
        bits.append(0)

    # بایت‌های پرکننده
    codewords: list[int] = []
    for i in range(0, len(bits), 8):
        value = 0
        for bit in bits[i : i + 8]:
            value = (value << 1) | bit
        codewords.append(value)

    pad = [0xEC, 0x11]
    idx = 0
    while len(codewords) < data_codewords(version, level):
        codewords.append(pad[idx % 2])
        idx += 1

    return codewords


def interleave(version: int, level: str, codewords: list[int]) -> list[int]:
    """تقسیم به بلوک، افزودن تصحیح خطا و درهم‌بافی."""
    ec_len, groups = BLOCKS[version][level]

    blocks: list[list[int]] = []
    ec_blocks: list[list[int]] = []
    pos = 0
    for num_blocks, data_len in groups:
        for _ in range(num_blocks):
            block = codewords[pos : pos + data_len]
            pos += data_len
            blocks.append(block)
            ec_blocks.append(rs_encode(block, ec_len))

    result: list[int] = []
    max_data = max(len(b) for b in blocks)
    for i in range(max_data):
        for block in blocks:
            if i < len(block):
                result.append(block[i])

    for i in range(ec_len):
        for block in ec_blocks:
            result.append(block[i])

    return result


# ---------------------------------------------------------------- ساخت ماتریس
def _place_finder(matrix: list[list[int]], reserved: list[list[bool]], row: int, col: int) -> None:
    size = len(matrix)
    for r in range(-1, 8):
        for c in range(-1, 8):
            rr, cc = row + r, col + c
            if not (0 <= rr < size and 0 <= cc < size):
                continue
            reserved[rr][cc] = True
            if 0 <= r <= 6 and 0 <= c <= 6:
                # نوار بیرونی و مربع مرکزی ۳×۳ سیاه، حلقه میانی سفید
                edge = r in (0, 6) or c in (0, 6)
                center = 2 <= r <= 4 and 2 <= c <= 4
                matrix[rr][cc] = 1 if (edge or center) else 0


def _place_alignment(matrix: list[list[int]], reserved: list[list[bool]], version: int) -> None:
    positions = ALIGNMENT[version]
    size = len(matrix)
    for r in positions:
        for c in positions:
            # نباید روی الگوهای finder بیفتد
            if (r <= 8 and c <= 8) or (r <= 8 and c >= size - 9) or (r >= size - 9 and c <= 8):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    rr, cc = r + dr, c + dc
                    reserved[rr][cc] = True
                    edge = max(abs(dr), abs(dc))
                    matrix[rr][cc] = 0 if edge == 1 else 1


def _place_timing(matrix: list[list[int]], reserved: list[list[bool]]) -> None:
    size = len(matrix)
    for i in range(8, size - 8):
        if not reserved[6][i]:
            matrix[6][i] = 1 if i % 2 == 0 else 0
            reserved[6][i] = True
        if not reserved[i][6]:
            matrix[i][6] = 1 if i % 2 == 0 else 0
            reserved[i][6] = True


def _reserve_format(reserved: list[list[bool]]) -> None:
    size = len(reserved)
    for i in range(9):
        if i != 6:
            reserved[8][i] = True
            reserved[i][8] = True
    for i in range(8):
        reserved[size - 1 - i][8] = True
        reserved[8][size - 1 - i] = True


def _place_version_info(matrix: list[list[int]], reserved: list[list[bool]], version: int) -> None:
    if version < 7:
        return
    size = len(matrix)
    bits = VERSION_INFO[version]
    for i in range(18):
        bit = (bits >> i) & 1
        row, col = i // 3, i % 3
        matrix[size - 11 + col][row] = bit
        reserved[size - 11 + col][row] = True
        matrix[row][size - 11 + col] = bit
        reserved[row][size - 11 + col] = True


def _place_data(matrix: list[list[int]], reserved: list[list[bool]], codewords: list[int]) -> None:
    size = len(matrix)
    bits: list[int] = []
    for cw in codewords:
        for i in range(7, -1, -1):
            bits.append((cw >> i) & 1)

    idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:  # ستون زمان‌بندی
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for row in rows:
            for c in (col, col - 1):
                if reserved[row][c]:
                    continue
                matrix[row][c] = bits[idx] if idx < len(bits) else 0
                idx += 1
        upward = not upward
        col -= 2


MASKS = [
    lambda r, c: (r + c) % 2 == 0,
    lambda r, c: r % 2 == 0,
    lambda r, c: c % 3 == 0,
    lambda r, c: (r + c) % 3 == 0,
    lambda r, c: (r // 2 + c // 3) % 2 == 0,
    lambda r, c: (r * c) % 2 + (r * c) % 3 == 0,
    lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0,
    lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0,
]


def _apply_mask(matrix: list[list[int]], reserved: list[list[bool]], mask: int) -> None:
    fn = MASKS[mask]
    for r in range(len(matrix)):
        for c in range(len(matrix)):
            if not reserved[r][c] and fn(r, c):
                matrix[r][c] ^= 1


def _format_bits(level: str, mask: int) -> int:
    data = (EC_BITS[level] << 3) | mask
    rem = data << 10
    gen = 0x537
    while rem.bit_length() >= gen.bit_length():
        rem ^= gen << (rem.bit_length() - gen.bit_length())
    return ((data << 10) | rem) ^ 0x5412


def _place_format(matrix: list[list[int]], level: str, mask: int) -> None:
    size = len(matrix)
    fmt = _format_bits(level, mask)

    for i in range(15):
        # ترتیب قرارگیری مطابق استاندارد از بیت پرارزش (۱۴) به کم‌ارزش (۰) است:
        # بیت ۱۴ در (8,0) و بیت ۰ در (0,8) قرار می‌گیرد.
        bit = (fmt >> (14 - i)) & 1
        # نسخه اول: گوشه بالا-چپ
        if i < 8:
            col = i if i < 6 else i + 1
            matrix[8][col] = bit
        else:
            row = 7 if i == 8 else 14 - i
            matrix[row][8] = bit

        # نسخه دوم: پایین-چپ و بالا-راست
        if i < 7:
            matrix[size - 1 - i][8] = bit
        else:
            matrix[8][size - 15 + i] = bit

    matrix[size - 8][8] = 1  # ماژول تیره ثابت


def _penalty(matrix: list[list[int]]) -> int:
    size = len(matrix)
    score = 0

    # قاعده ۱: پنج ماژول همرنگ پشت سر هم
    for line in list(matrix) + [list(col) for col in zip(*matrix)]:
        run = 1
        for i in range(1, size):
            if line[i] == line[i - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)

    # قاعده ۲: بلوک ۲×۲ همرنگ
    for r in range(size - 1):
        for c in range(size - 1):
            v = matrix[r][c]
            if v == matrix[r][c + 1] == matrix[r + 1][c] == matrix[r + 1][c + 1]:
                score += 3

    # قاعده ۳: الگوی شبیه finder
    pat1 = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0]
    pat2 = [0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1]
    for line in list(matrix) + [list(col) for col in zip(*matrix)]:
        for i in range(size - 10):
            window = line[i : i + 11]
            if window == pat1 or window == pat2:
                score += 40

    # قاعده ۴: نسبت ماژول‌های تیره
    dark = sum(sum(row) for row in matrix)
    total = size * size
    percent = dark * 100 / total
    score += int(abs(percent - 50) / 5) * 10

    return score


def build_matrix(version: int, level: str, codewords: list[int]) -> list[list[int]]:
    size = version * 4 + 17
    base = [[0] * size for _ in range(size)]
    reserved = [[False] * size for _ in range(size)]

    _place_finder(base, reserved, 0, 0)
    _place_finder(base, reserved, 0, size - 7)
    _place_finder(base, reserved, size - 7, 0)
    _place_alignment(base, reserved, version)
    _place_timing(base, reserved)
    _reserve_format(reserved)
    _place_version_info(base, reserved, version)

    _place_data(base, reserved, codewords)

    best: list[list[int]] | None = None
    best_score = None
    for mask in range(8):
        candidate = [row[:] for row in base]
        _apply_mask(candidate, reserved, mask)
        _place_format(candidate, level, mask)
        score = _penalty(candidate)
        if best_score is None or score < best_score:
            best_score = score
            best = candidate

    assert best is not None
    return best


# ---------------------------------------------------------------- API
def make_qr(text: str, level: str = "M", version: int | None = None) -> tuple[list[list[int]], int, str]:
    """ساخت کد QR. اگر نسخه مشخص نشود، کوچک‌ترین نسخه مناسب انتخاب می‌شود."""
    if level not in BLOCKS[1]:
        raise ValueError(f"سطح تصحیح خطا نامعتبر: {level}")

    if version is None:
        for v in range(1, 11):
            try:
                encode_data(text, v, level)
                version = v
                break
            except ValueError:
                continue
        else:
            raise ValueError("داده برای نسخه‌های ۱ تا ۱۰ بزرگ است")
    else:
        if version not in BLOCKS:
            raise ValueError(f"نسخه پشتیبانی نمی‌شود: {version} (فقط ۱ تا ۱۰)")

    codewords = encode_data(text, version, level)
    codewords = interleave(version, level, codewords)
    return build_matrix(version, level, codewords), version, level


def to_ascii(matrix: list[list[int]], quiet: int = 2, invert: bool = False) -> str:
    """خروجی متنی برای ترمینال با نویسه‌های نیم‌بلوک (نسبت ابعاد مربع)."""
    size = len(matrix)
    pad = "  " * quiet

    def cell(r: int, c: int) -> bool:
        if r < 0 or c < 0 or r >= size or c >= size:
            return False
        bit = bool(matrix[r][c])
        return (not bit) if invert else bit

    lines = []
    for _ in range(quiet):
        lines.append(pad + "  " * size + pad)

    for r in range(0, size, 2):
        row = []
        for c in range(size):
            top = cell(r, c)
            bottom = cell(r + 1, c) if r + 1 < size else False
            if top and bottom:
                row.append("█")
            elif top:
                row.append("▀")
            elif bottom:
                row.append("▄")
            else:
                row.append(" ")
        lines.append(pad + "".join(row) + pad)

    for _ in range(quiet):
        lines.append(pad + "  " * size + pad)

    return "\n".join(lines)


def to_png(matrix: list[list[int]], path: str | Path, scale: int = 10, quiet: int = 4) -> Path:
    """ذخیره به‌صورت PNG (نیاز به Pillow)."""
    try:
        from PIL import Image
    except ImportError:
        raise SystemExit("برای خروجی PNG کتابخانه Pillow لازم است: pip install Pillow")

    size = len(matrix)
    total = (size + quiet * 2) * scale
    img = Image.new("L", (total, total), 255)
    pixels = img.load()
    for r in range(size):
        for c in range(size):
            if matrix[r][c]:
                x0 = (c + quiet) * scale
                y0 = (r + quiet) * scale
                for dy in range(scale):
                    for dx in range(scale):
                        pixels[x0 + dx, y0 + dy] = 0

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


def to_svg(matrix: list[list[int]], path: str | Path, scale: int = 10, quiet: int = 4) -> Path:
    """ذخیره به‌صورت SVG برداری (بدون هیچ وابستگی)."""
    size = len(matrix)
    total = (size + quiet * 2) * scale
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="{total}" '
        f'viewBox="0 0 {total} {total}" shape-rendering="crispEdges">',
        f'<rect width="{total}" height="{total}" fill="#ffffff"/>',
        '<path fill="#000000" d="',
    ]
    for r in range(size):
        c = 0
        while c < size:
            if matrix[r][c]:
                start = c
                while c < size and matrix[r][c]:
                    c += 1
                x = (start + quiet) * scale
                y = (r + quiet) * scale
                parts.append(f"M{x} {y}h{(c - start) * scale}v{scale}h-{(c - start) * scale}z")
            else:
                c += 1
    parts.append('"/></svg>')

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(parts), encoding="utf-8")
    return path
