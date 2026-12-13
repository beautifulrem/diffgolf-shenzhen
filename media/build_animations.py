"""Draw four 2x instrument animations, their print stills and caption tracks.

From the repository root, with Pillow and NumPy installed:
    uv run --no-project python media/build_animations.py
    uv run --no-project python media/build_animations.py --proof
Requires macOS PingFang SC, Avenir Next, Menlo, ffmpeg and ffprobe.
All times are measured in frames at 30 Hz. No app or network dependency.
"""

from __future__ import annotations

import argparse
import itertools
import json
import re
import shutil
import struct
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from functools import cache, lru_cache
from math import cos, pi, radians, sin
from pathlib import Path

import track_evidence as ev
from PIL import Image, ImageDraw, ImageFont

HOME = Path(__file__).resolve().parent
OUT = HOME / "animations"
NAMES = ("silo_caliper", "tamper_m3", "demand_pool", "localnet_yuma")
LENGTHS = (12, 14, 13, 13)
W, H, FPS, S = 1920, 1080, 30, 2
P = "#F6F4EF"
WHITE = "#FFFFFF"
PALE = "#ECE9E1"
HAIR = "#DDD9CE"
RULE = "#B8B3A6"
INK = "#121417"
SUB = "#494E57"
QUIET = "#787D86"
G = "#0B6B52"
R = "#C83226"
O = "#A65E0A"
BLACK = "#14171C"
FONTS = Path("/System/Library/Fonts")
PF = next(
    file
    for file in [
        FONTS / "PingFang.ttc",
        *Path("/System/Library/AssetsV2").glob("com_apple_MobileAsset_Font*/*/AssetData/PingFang.ttc"),
    ]
    if file.is_file()
)
AV = FONTS / "Avenir Next.ttc"
MN = FONTS / "Menlo.ttc"
FACES = {"c": (PF, 3), "h": (PF, 11), "a": (AV, 2), "m": (MN, 0), "b": (MN, 1)}


@lru_cache(maxsize=90)
def font(face, sz):
    path, index = FACES[face]
    return ImageFont.truetype(str(path), round(sz * S), index=index, layout_engine=ImageFont.Layout.BASIC)


@cache
def validate(face, ch):
    f = font(face, 30)
    mask = f.getmask(ch)
    if not ch.isspace() and (not mask.getbbox() or bytes(mask) == bytes(f.getmask(chr(0x10FFFF)))):
        raise ValueError(f"Missing {ch!r} in {f.getname()}")


def preflight():
    ev.verify()
    for face, chars in (
        ("c", "逐字节无损压缩"),
        ("h", "开源基线"),
        ("a", "Diffgolf"),
        ("m", "αΣ≤Δ"),
        ("b", "0.00%"),
    ):
        for c in chars:
            validate(face, c)
        print(face, font(face, 30).getname(), FACES[face][0], flush=True)


@lru_cache(maxsize=1400)
def glyphs(s, sz, f):
    for ch in s:
        validate(f, ch)
    ft = font(f, sz)
    l, t, r, b = ft.getbbox(s)
    mask = Image.new("L", (r - l + 4, b - t + 4))
    ImageDraw.Draw(mask).text((2 - l, 2 - t), s, fill=255, font=ft)
    return mask, ft.getlength(s)


def clip(p):
    return max(0.0, min(1.0, p))


def ease(x):
    return 1 - (1 - clip(x)) ** 3


def go(t, a, b):
    return ease((t - a) / (b - a))


def smooth(t, a, b):
    u = clip((t - a) / (b - a))
    return u * u * (3 - 2 * u)


def mix(a, b, k):
    return a + (b - a) * k


def xy(p):
    return tuple(round(v * S) for v in p)


def ticks(n):
    return 26 if n % 10 == 0 else 17 if n % 5 == 0 else 8


BRAND_MARK = Image.open(HOME.parent / "assets/brand/diffgolf-mark.png").convert("RGBA")


@lru_cache(maxsize=64)
def brand_mark_scaled(px: int) -> Image.Image:
    return BRAND_MARK.resize((px, px), Image.Resampling.LANCZOS)


class Paper:
    poster = False

    def __init__(self):
        self.im = Image.new("RGB", (W * S, H * S), P)
        self.d = ImageDraw.Draw(self.im)
        self.labels = []

    def line(self, points, c=INK, w=2):
        self.d.line([xy(p) for p in points], fill=c, width=round(w * S), joint="curve")

    def rule(self, x, y, x1, y1, c=HAIR, w=1.5):
        self.line([(x, y), (x1, y1)], c, w)

    def box(self, x, y, x1, y1, c=WHITE, stroke=None, w=2):
        if x1 - x < 0.5 or y1 - y < 0.5:
            return
        self.d.rectangle(xy((x, y, x1, y1)), fill=c, outline=stroke, width=round(w * S))

    def poly(self, points, c):
        self.d.polygon([xy(p) for p in points], fill=c)

    def circle(self, x, y, r, c, stroke=None, w=2):
        self.d.ellipse(xy((x - r, y - r, x + r, y + r)), fill=c, outline=stroke, width=round(w * S))

    def dot(self, x, y, c=G, r=11):
        self.circle(x, y, r + 6, P, c, 2.5)
        self.circle(x, y, r, c)

    def check(self, x, y, c=G, r=18):
        self.line(
            [(x - r, y), (x - 0.24 * r, y + 0.71 * r), (x + r, y - 0.78 * r)],
            c,
            r * 0.27,
        )

    def cross(self, x, y, c=R, r=12):
        for i in (-1, 1):
            self.rule(x - r, y + i * r, x + r, y - i * r, c, 4)

    def text(self, x, y, s, sz=34, c=INK, f="c", align="l", limit=None):
        # Centre masks on a common optical line. Keep CJK glyphs out of the Latin faces.
        if not s:
            return
        parts = []
        for piece in re.findall(r"[\x00-\x7F]+|[^\x00-\x7F]+", s) if f in ("a", "b", "m") else [s]:
            face = f
            if any(ord(ch) > 0x2E80 for ch in piece):
                face = "h" if f in ("a", "b", "h") else "c"
            parts.append(glyphs(piece, sz, face))
        width = sum(a for _, a in parts)
        if limit and width > limit * S:
            raise ValueError((s, width / S, limit))
        u = x * S - width * {"l": 0, "c": 0.5, "r": 1}[align]
        # Check real ink extents on every frame, including tween positions.
        x0 = u / S
        x1 = x0 + width / S
        dy = max(mask.height for mask, _ in parts) / (2 * S)
        assert x0 >= 0 and y - dy >= 0 and x1 <= W and y + dy <= H, (s, x0, x1, y)
        for a, b, r, d, label in self.labels:
            if min(x1, r) > max(x0, a) and min(y + dy, d) > max(y - dy, b):
                raise ValueError(f"Overlapping labels {label!r} and {s!r} at {x0:.0f},{y:.0f}")
        self.labels.append((x0, y - dy, x1, y + dy, s))
        for mask, size in parts:
            self.im.paste(
                c,
                (
                    round(u - 2),
                    round(y * S - mask.height / 2),
                    round(u - 2) + mask.width,
                    round(y * S - mask.height / 2) + mask.height,
                ),
                mask,
            )
            u += size

    def mark(self, x, y, size, k=1):
        scale = max(0.05, ease(clip(k)))
        px = max(2, round(size * S * scale))
        logo = brand_mark_scaled(px)
        cx = (x + size / 2) * S
        cy = (y + size / 2) * S
        self.im.paste(logo, (round(cx - px / 2), round(cy - px / 2)), logo)

    def ruler(self, x, y, span, n=100, c=RULE, k=1, up=1):
        self.rule(x, y, x + span * k, y, c, 2)
        for j in range(int(n * k) + 1):
            xx = x + j * span / n
            self.rule(xx, y, xx, y + up * ticks(j), c, 2 if j % 5 == 0 else 1)

    def dashed(self, x, y, x1, y1, c=RULE, w=2):
        n = int(max(abs(x - x1), abs(y - y1)) / 18)
        for a in range(n):
            self.rule(
                mix(x, x1, a / n),
                mix(y, y1, a / n),
                mix(x, x1, (a + 0.53) / n),
                mix(y, y1, (a + 0.53) / n),
                c,
                w,
            )

    def arc(self, x, y, r, a, b, c=INK, w=4):
        if b > a:
            self.d.arc(xy((x - r, y - r, x + r, y + r)), a, b, c, round(w * S))

    def rounded(self, x, y, x1, y1, r, c=WHITE, stroke=INK, w=4):
        self.d.rounded_rectangle(xy((x, y, x1, y1)), round(r * S), fill=c, outline=stroke, width=round(w * S))

    def render(self):
        return self.im.resize((W, H), Image.Resampling.LANCZOS)


TRANSITION = 10
VERIFY = Path("/tmp/trackb_verify")


def head(p, i, title, detail, caption):
    if p.poster:
        heading, note, summary = {
            2: ("两轮都打破原纪录", "M3 分红算例", "这是单科建议份额，实际奖励由链上结算"),
            3: ("模型更新题占比", "TAO 质押模拟", "从 10% 开始，下一轮升到 15%，再下一轮升到 20%"),
            4: ("双机制结算", LOCAL, "两项分别评分，按矿工合计奖励，不含验证者分红"),
        }[i]
        p.text(82, 111, heading, 65, INK, "h")
        p.text(1838, 111, note, 43, G, "h", "r")
        p.ruler(82, 200, 1756, 130)
        p.rule(82, 929, 1838, 929, RULE, 2)
        p.text(960, 1002, summary, 46, INK, "h", "c", 1756)
        return
    p.mark(82, 52, 52)
    p.text(156, 78, "Diffgolf", 41, INK, "a")
    p.text(1818, 78, f"0{i} / 04", 30, G, "b", "r")
    p.text(1580, 78, detail, 32, SUB, "c", "r", 1160)
    p.rule(82, 133, 1838, 133, RULE, 2)
    p.text(82, 214, title, 66, INK, "h", limit=1756)
    p.rule(82, 922, 1838, 922, RULE, 2)
    p.ruler(82, 977, 190, 20)
    p.ruler(1648, 977, 190, 20)
    p.text(960, 992, caption, 45, INK, "h", "c", 1320)


def arrow(p, x, y, end, c=G, w=5):
    if end - x > 23:
        p.rule(x, y, end - 8, y, c, w)
        p.poly([(end - 22, y - 13), (end, y), (end - 22, y + 13)], c)


def lock(p, x, y, z=1, c=INK, lift=0):
    p.arc(x, y - (14 + lift) * z, 21 * z, 180, 360, c, 6 * z)
    for sign in [-1, 1]:
        p.rule(x + sign * 18 * z, y - (14 + lift) * z, x + sign * 18 * z, y + 2 * z, c, 6 * z)
    p.rounded(x - 31 * z, y - 9 * z, x + 31 * z, y + 36 * z, 6 * z, c, c, 2)
    p.circle(x, y + 9 * z, 6 * z, P)
    p.rule(x, y + 10 * z, x, y + 24 * z, P, 5 * z)


def cube(p, x, y, z=40, c=INK, fill=WHITE):
    top = (x, y - z)
    a = (x - z, y - z * 0.46)
    b = (x + z, y - z * 0.46)
    mid = (x, y + 0.06 * z)
    left = (x - z, y + 0.56 * z)
    right = (x + z, y + 0.56 * z)
    bottom = (x, y + 1.10 * z)
    p.poly([top, a, left, bottom, right, b], fill)
    p.poly([mid, b, right, bottom], PALE if c == INK else c)
    p.line([top, a, left, bottom, right, b, top, a], c, 5)
    p.line([a, mid, b], c, 5)
    p.line([mid, bottom], c, 5)


def car(p, x, y, t):
    # Roofline, glazing, wheel hubs and radio telemetry.
    body = [
        (x - 126, y + 53),
        (x - 126, y + 8),
        (x - 108, y - 3),
        (x - 83, y - 43),
        (x - 15, y - 43),
        (x + 23, y - 4),
        (x + 68, y + 7),
        (x + 77, y + 27),
        (x + 77, y + 53),
    ]
    p.poly(body, WHITE)
    p.line(body + [body[0], body[1]], INK, 6)
    p.line([(x - 105, y - 2), (x + 23, y - 2)], INK, 5)
    p.rule(x - 56, y - 42, x - 56, y + 45, INK, 4)
    p.rule(x - 42, y + 11, x - 26, y + 11, G, 5)
    p.rule(x + 52, y + 22, x + 71, y + 22, G, 7)
    for u in [-82, 36]:
        p.circle(x + u, y + 53, 24, INK)
        p.circle(x + u, y + 53, 12, P)
    for j in range(3):
        p.arc(x - 45, y - 64, 18 + 19 * j, 213, 327, G if t > 0.19 * j + 0.3 else RULE, 6)
    p.circle(x - 45, y - 64, 6, G)
    x += 92
    y -= 66
    for n in [-20, 0, 20]:
        p.rule(x + n, y - 47, x + n, y + 47, G, 5)
        p.rule(x - 47, y + n, x + 47, y + n, G, 5)
    p.rounded(x - 36, y - 36, x + 36, y + 36, 7, P, G, 6)
    p.box(x - 16, y - 16, x + 16, y + 16, G)


def cloud(p, x, y, t):
    # Overlapping circular lobes are joined before the interior is filled.
    for edge, c in ((6, G), (0, WHITE)):
        for a, b, r in ((-61, -50, 40), (0, -65, 60), (67, -49, 39)):
            p.circle(x + a, y + b, r + edge, c)
        p.box(x - 62, y - 51, x + 67, y - 10 + edge, c)
    for j in range(2):
        cy = y - 8 + j * 54
        p.rounded(x - 91, cy, x + 91, cy + 46, 8, WHITE, INK, 6)
        p.rule(x - 70, cy + 23, x + 9, cy + 23, INK, 5)
        for n in [0, 1]:
            p.circle(x + 42 + n * 22, cy + 23, 6, G if t > 0.48 + 0.2 * (n + j) else RULE)


def branch(p, x, y, t):
    p.line([(x, y - 57), (x, y + 5)], INK, 6)
    p.line([(x - 78, y + 35), (x - 78, y + 4), (x + 78, y + 4), (x + 78, y + 35)], INK, 6)
    p.circle(x, y + 4, 8, G)
    cube(p, x, y - 78, 46)
    for j in [-1, 1]:
        cube(p, x + j * 78, y + 64, 37, G if t > 0.5 + 0.16 * j else INK)


def engine(p, x, y, r, t):
    p.circle(x, y, r, WHITE, INK, 6)
    p.circle(x, y, r * 0.80, PALE, RULE, 2)
    for j in range(60):
        a = 2 * pi * j / 60 + t
        n = 0.83 if j % 5 == 0 else 0.895
        p.rule(
            x + n * r * cos(a),
            y + n * r * sin(a),
            x + 0.964 * r * cos(a),
            y + 0.964 * r * sin(a),
            G if j % 5 == 0 else SUB,
            5 if j % 5 == 0 else 2,
        )
    p.circle(x, y, r * 0.70, WHITE, G, 6)
    p.mark(x - r * 0.50, y - r * 0.50, r * 1.0)


def industries(p, t):
    # Initially separate artboards. A moving node traverses each continuous track.
    for j, (draw, txt) in enumerate(
        zip((car, cloud, branch), ("车载 OTA / 物联网", "模型托管平台", "闭源大模型后训练"), strict=True)
    ):
        x = 244 + j * 369
        y = 514 + 45 * (1 - go(t, 0.12 * j, 0.82 + 0.12 * j))
        draw(p, x, y, t)
        p.text(x, 693, txt, 37, INK, "h", "c", 352)
    for x in (428, 798, 1166):
        for j in range(39):
            y = 331 + 12 * j
            k = 1 - smooth(t, 1.4 + 0.012 * j, 2.22 + 0.012 * j)
            if k:
                p.box(x - 3 * k, y, x + 3 * k, y + 12 * k, RULE)
    k = go(t, 1.62, 3.05)
    for j in range(3):
        x = 244 + j * 369
        j = 2 - j
        y = 807 + j * 23
        points = [(x, 739), (x, y), (1197 + j * 30, y), (1197 + j * 30, 494 + 47 * j), (1413, 494 + 47 * j)]
        lengths = [abs(a - c) + abs(b - d) for (a, b), (c, d) in itertools.pairwise(points)]
        elapsed = sum(lengths) * go(t, 1.89 + j * 0.16, 3.74 + j * 0.23)
        for ((a, b), (c, d)), dist in zip(itertools.pairwise(points), lengths):
            if elapsed <= 0:
                break
            u = min(1, elapsed / dist)
            ex, ey = mix(a, c, u), mix(b, d, u)
            p.rule(a, b, ex, ey, G, 5)
            if u < 1:
                p.dot(ex, ey, G, 9)
            elapsed -= dist
    if k > 0.01:
        engine(p, 1564, 541, 181 * (0.59 + 0.41 * k), smooth(t, 1.62, 4.9) * 1.55)
    if t > 2.2:
        p.text(1564, 805 + 25 * (1 - go(t, 2.2, 2.75)), "通用无损压缩元方法", 48, G, "h", "c", 525)
    elif t < 1.62:
        p.text(1510, 488, "各自优化", 64, SUB, "h", "c")
        p.text(1510, 590, "经验难跨行业复用", 42, SUB, "c", "c")


def silos(p, t):
    head(
        p,
        1,
        "不同的更新，能用同一种方法压缩吗？",
        "无损增量压缩",
        "车企和模型平台各测各的，经验很难通用" if t < 2.28 else "把更新放在一起测，找出能跨行业复用的压缩方法",
    )
    industries(p, t)


def measure(p, t):
    head(
        p,
        1,
        "SmolLM2 全文件实测",
        "Apache-2.0    /    SmolLM2-135M    /    BF16",
        "接收端已有旧版，只需下载补丁" if t < 8.9 else "用旧版和补丁还原新版，每一个字节都相同",
    )
    start, span = 394, 1275
    lengths = [span * n / ev.SIZES[0] for n in ev.SIZES]
    x = start + mix(lengths[0], lengths[1], smooth(t, 6.27, 7.68)) + (lengths[2] - lengths[1]) * smooth(t, 8, 9.26)
    p.ruler(start, 354, span, 100, SUB)
    for j, (label, n, at) in enumerate(
        zip(("新版原件", "工业基线 BitX", "ULP + ZigZag"), ev.SIZES, (5.4, 6.27, 8.0), strict=True)
    ):
        y = 460 + j * 138
        if t < at:
            continue
        p.text(82, y, label, 39, INK if j < 2 else G, "h", limit=304)
        start + lengths[j]
        k = go(t, at, at + 0.68)
        c = (RULE, SUB, G)[j]
        p.box(start, y - 42, start + lengths[j] * k, y + 42, c)
        if k > 0.72:
            p.text(start + 34, y, f"{n / 1e6:.1f} MB", 49, INK if j == 0 else WHITE, "b")
    # A fixed jaw and a sliding vernier hug the measured file. The green guide
    # crosses the unlabelled bar area only; byte values stay above the guide.
    p.line([(start + 18, 798), (start - 12, 798), (start - 12, 350), (start + 18, 350)], G, 7)
    p.box(x - 48, 300, x + 48, 372, G)
    for n in range(-4, 5):
        p.rule(x + n * 9, 312, x + n * 9, 355 if not n else 343, WHITE, 3)
    p.poly([(x - 12, 374), (x + 12, 374), (x, 388)], G)
    p.line([(x + 6, 390), (x + 6, 798), (x - 20, 798)], G, 6)
    if t >= 8.93:
        q = go(t, 8.93, 9.76)
        p.text(1482, 674, "比 BitX 再省", 37, SUB, "h", "c")
        p.text(1482, 764 + (1 - q) * 25, f"+{ev.GAIN:.2%}", 92, G, "b", "c")
    if t > 9.46:
        p.check(416, 863, G, 21)
        p.text(470, 862, "SHA-256 校验通过，100% 逐字节一致", 37, G, "h")


def document(p, x, y, mode="code", c=INK, scale=1):
    def point(a, b):
        return x + a * scale, y + b * scale

    def line(points, col=c, w=7):
        p.line([point(*v) for v in points], col, w * scale)

    verts = [(-80, -106), (28, -106), (80, -54), (80, 106), (-80, 106), (-80, -106), (28, -106)]
    p.poly([point(*v) for v in verts], WHITE)
    line(verts)
    line([(28, -106), (28, -54), (80, -54)])
    if mode == "code":
        line([(-25, -20), (-55, 10), (-25, 40)], G, 9)
        line([(25, -20), (55, 10), (25, 40)], G, 9)
        line([(12, -30), (-12, 50)], G, 8)
    elif mode == "draw":
        p.text(x, y + 15 * scale, "?", round(108 * scale), G, "b", "c")
    else:
        for j, n in enumerate([44, 16, 32]):
            line([(-48, -16 + j * 34), (n, -16 + j * 34)], G, 10)


def draw_test(p, t):
    head(p, 2, "先封代码，再从未来发布的版本里抽题", "盲测规则", "提交算法的开发者叫矿工，代码提交后就锁定")
    document(p, 359, 539)
    lock(p, 453, 606, 1.92, G, 18 * (1 - go(t, 0.35, 0.83)))
    p.text(388, 777, "先封代码", 51, INK, "h", "c")
    k = smooth(t, 0.53, 1.65)
    p.ruler(605, 560, 665, 55, RULE)
    arrow(p, 605, 517, 605 + 665 * k, G, 7)
    p.text(929, 427, "新版本发布", 38, SUB, "h", "c")
    for j in [2, 1, 0]:
        document(
            p,
            1500 + j * 26,
            547 - j * 23 - 46 * (1 - go(t, 0.85, 1.68)),
            "draw" if not j else "list",
            G if not j else RULE,
        )
    p.text(1520, 777, "未来抽题", 51, G, "h", "c")


def tamper(p, t):
    t -= 2.6
    head(
        p,
        2,
        "文件一样长，内容也一样吗？",
        "SmolLM2 切片    /    BF16",
        "先查长度，再比对文件的数字指纹" if t < 1.7 else "哪怕只改 1 bit，指纹也不同，得分归零",
    )
    p.text(86, 392, "解压长度", 42, SUB, "h")
    p.text(86, 500, "524,687 B", 74, INK, "b")
    p.check(559, 500, G, 26)
    p.text(86, 603, "与原件相同", 36, G, "h")
    p.rule(656, 333, 656, 674, RULE)
    # Real byte 188 -> 189. Show neighbouring bits outside the lens.
    bits = f"{188:08b}"
    for j, val in enumerate(bits[:-1]):
        p.text(749 + 69 * j, 492, val, 59, SUB, "m", "c")
    x, y = 1350, 492
    p.rule(x + 110, y + 110, x + 188, y + 188, INK, 23)
    p.circle(x, y, 157, WHITE, INK, 7)
    for j in range(72):
        a = 2 * pi * j / 72
        r = 130 if j % 6 == 0 else 140
        p.rule(x + r * cos(a), y + r * sin(a), x + 149 * cos(a), y + 149 * sin(a), RULE, 3)
    flip = smooth(t, 1.23, 1.73)
    changed = flip >= 0.5
    p.text(x, y, "1" if changed else "0", max(4, round(158 * abs(2 * flip - 1))), R if changed else INK, "b", "c")
    if changed:
        p.circle(x, y, 158 + 15 * (1 - go(t, 1.48, 2.1)), None, R, 6)
        p.text(1677, 442, "0 → 1", 60, R, "b", "c")
        p.text(1677, 547, "篡改 1 bit", 41, R, "h", "c")
    p.box(82, 717, 1838, 873, BLACK)
    p.text(124, 770, "SHA-256", 34, WHITE, "b")
    p.text(124, 829, "指纹前缀", 29, P)
    p.rule(329, 744, 329, 847, QUIET)
    for j, key in enumerate(("expected_sha256", "restored_sha256")):
        y = 765 + 63 * j
        p.text(387, y, ("原件", "还原")[j], 32, P)
        n = int(16 * smooth(t, 0.31 + j * 1.51, 0.82 + j * 1.51))
        p.text(515, y, ev.TAMPER[key][:n] + ("…" if n == 16 else ""), 44, WHITE, "b")
    if t > 2.48:
        k = go(t, 2.48, 2.96)
        p.box(1221, 717, 1838, 717 + 156 * k, R)
        if k > 0.82:
            p.text(1266, 795, "拒收", 54, WHITE, "h")
            p.text(1796, 795, "0.00%", 91, WHITE, "b", "r")


def payouts(p, t):
    k = smooth(t, 9.45, 11.91)
    size = round(mix(ev.RECORD, ev.NEW, k))
    delta = 1 - size / ev.RECORD
    share = 1 - (1 - delta) ** 64
    head(
        p,
        2,
        "连续两轮破纪录，才能分到奖励",
        "M3    /    单科建议份额算例",
        "照搬旧方案，新增份额为零" if t < 9.45 else "两轮都少传 850 字节，新人可分到 45.52%",
    )
    p.text(90, 356, "原纪录", 39, SUB, "h")
    p.text(720, 356, "90,000 B", 48, INK, "b", "r")
    p.rule(90, 423, 720, 423, RULE)
    p.text(90, 501, "挑战者" if k else "照抄", 41, G if k else R, "h")
    p.text(720, 501, f"{size:,} B", 51, G if k else R, "b", "r")
    p.text(90, 643, "建议分给挑战者", 40, INK, "h")
    p.text(90, 772, f"{share:.2%}" if k else "0%", 127, G if k else R, "b")
    p.box(90, 866, 720, 880, HAIR)
    p.box(90, 866, 90 + 630 * share, 880, G)
    p.rule(804, 319, 804, 866, HAIR)
    p.text(887, 337, "挑战者的单科份额", 35, SUB, "h")

    def point(u):
        return 1032 + 755 * u, 790 - 410 * (1 - (1 - 0.03 * u) ** 64)

    for j in range(5):
        y = 790 - j * 82
        p.rule(1032, y, 1787, y, HAIR, 2)
        p.text(1003, y, f"{j * 20}%", 31, SUB, "m", "r")
    for j in range(4):
        p.text(1032 + 755 * j / 3, 835, f"{j}%", 31, SUB, "m", "c")
    p.text(1410, 890, "比原纪录多省的比例", 32, SUB, "h", "c")
    p.line([(1032, 378), (1032, 790), (1787, 790)], SUB, 3)
    pts = [point(j / 240) for j in range(1 + round(240 * go(t, 7.12, 8.63)))]
    if len(pts) > 1:
        p.line(pts, RULE, 6)
    x, y = point(delta / 0.03)
    if k:
        p.dashed(x, y, x, 790, G, 3)
        p.dashed(1032, y, x, y, G, 3)
        p.line([point(delta / 0.03 * j / 90) for j in range(91)], G, 9)
        if t > 11.14:
            p.text(1370, 653, f"再省 {delta:.2%}", 47, G, "b")
    else:
        p.text(1193, 738, "没有进步", 43, R, "h")
    p.dot(x, y, G if k else R, 15)


def coin(p, x, y, r=52):
    p.circle(x, y, r, WHITE, O, 6)
    p.circle(x, y, r - 10, None, O, 2)
    # The TAO glyph.
    p.line([(x - 20, y - 14), (x + 22, y - 14)], O, 8)
    p.line([(x - 1, y - 14), (x - 1, y + 11), (x + 4, y + 17), (x + 15, y + 17)], O, 8)


def support(p, t):
    for j in range(4):
        k = go(t, 0.32 + j * 0.34, 1.02 + j * 0.34)
        if k:
            x = 300
            y = 585 - j * 24 - 165 * (1 - k)
            p.d.ellipse(xy((x - 103, y - 30, x + 103, y + 30)), fill=P, outline=O, width=6 * S)
    coin(p, 371, 578, 64)
    for j in range(3):
        a = clip((t - 1.36 - j * 0.41) / 0.98)
        if 0 < a < 1:
            coin(p, 445 + 215 * a, 527 - 79 * sin(pi * a), 40)
    p.text(314, 343, "行业支持者质押", 41, INK, "h", "c")
    p.text(314, 714, f"{ev.STAKE:,} TAO", 53, O, "b", "c")


def dial(p, x, y, k):
    # AI test share includes its 10% base. At K the extra 10 pp takes two rounds.
    p.arc(x, y, 232, 180, 360, HAIR, 17)
    p.arc(x, y, 232, 180, 180 + 60 * k, G, 17)
    for j in range(31):
        a = radians(180 + j * 6)
        r = 186 if j % 5 == 0 else 199
        p.rule(
            x + r * cos(a),
            y + r * sin(a),
            x + 210 * cos(a),
            y + 210 * sin(a),
            INK if j % 5 == 0 else RULE,
            5 if j % 5 == 0 else 3,
        )
    for j in range(4):
        a = radians(180 + j * 60)
        p.text(x + 278 * cos(a), y + 273 * sin(a), f"{j * 10}%", 34, SUB, "m", "c")
    a = radians(180 + 60 * k)
    u, v = cos(a), sin(a)
    p.poly([(x + 12 * v, y - 12 * u), (x + 183 * u, y + 183 * v), (x - 12 * v, y + 12 * u)], G)
    p.circle(x, y, 22, WHITE, G, 7)
    p.circle(x, y, 7, G)
    p.text(x, y + 95, f"{round(k * 10)}%", 78, G, "b", "c")


def grid(p, x, y, k):
    # Twenty equal areas illustrate budget shares, not a literal task count.
    for j in range(20):
        a = x + (j % 5) * 80
        b = y + (j // 5) * 72
        active = clip(k * 2 - j)
        if 0 < active < 1:
            r = abs(1 - 2 * active)
        else:
            r = 1
        if r < 0.035:
            continue
        w = 33 * r
        c = G if active >= 0.5 else RULE
        p.rounded(a - w, b - 28, a + w, b + 28, 4, c if c == G else WHITE, c, 3)
        if r > 0.56:
            for line in range(2):
                p.rule(
                    a - 17 * r,
                    b - 6 + 12 * line,
                    a + (16 - 10 * line) * r,
                    b - 6 + 12 * line,
                    WHITE if c == G else RULE,
                    4,
                )


def limits(p):
    lock(p, 403, 840, 0.95, INK)
    p.text(467, 841, "通用基础 ≥ 70%", 43, INK, "h")
    p.rule(938, 803, 938, 875, RULE, 2)
    p.text(1058, 841, "行业专项合计 ≤ 30%", 43, O, "h")


def steering(p, t):
    head(
        p,
        3,
        "质押 TAO 支持模型压缩，模型题就会增加",
        "自适应出题    /    模拟",
        (
            "支持者锁定网络代币 TAO，选定研究方向"
            if t < 2.55
            else "绿色代表模型题，每轮最多增加 5 个百分点"
            if t < 5.26
            else "模型题越多，矿工越有动力改进模型压缩"
        ),
    )
    k = 1 + 0.5 * smooth(t, 2.42, 3.82) + 0.5 * smooth(t, 5.04, 6.47)
    support(p, t)
    dial(p, 912, 607, k)
    p.text(1561, 334, ("当前题目", "下一轮", "再下一轮")[int(t >= 2.42) + int(t >= 5.04)], 41, INK, "h", "c")
    grid(p, 1402, 413, k)
    p.box(1400, 698, 1431, 729, G)
    p.text(1455, 714, "模型更新题", 38, G, "h")
    limits(p)


def wallet(p, x, y, z):
    p.rounded(x - 112 * z, y - 73 * z, x + 112 * z, y + 73 * z, 16 * z, WHITE, INK, 7 * z)
    p.rounded(x + 22 * z, y - 27 * z, x + 121 * z, y + 28 * z, 8 * z, P, O, 6 * z)
    p.circle(x + 47 * z, y, 8 * z, O)


def wallets(p, t):
    head(
        p,
        3,
        "拆成 100 个钱包，能多拿出题份额吗？",
        "同一方向    /    模拟",
        "系统先按方向合计质押，拆分钱包不会增加份额",
    )
    p.text(334, 356, "1 个钱包", 46, INK, "h", "c")
    p.text(915, 356, "100 个钱包", 46, INK, "h", "c")
    wallet(p, 334, 571, 1.1)
    p.text(334, 793, "10,000 TAO", 46, O, "b", "c")
    arrow(p, 537, 565, 710)
    for j in range(100):
        a = go(t, 8.51 + 0.012 * j, 9.15 + 0.012 * j)
        if a:
            x = 777 + j % 10 * 31
            y = 438 + j // 10 * 30
            p.rounded(x - 12, y - 9, x + 12, y + 9 + 4 * (1 - a), 3, O, O, 1)
            p.rule(x + 2, y, x + 10, y, P, 3)
    p.text(915, 793, "100 × 100 TAO", 46, O, "b", "c")
    p.rule(1220, 327, 1220, 845, RULE, 2)
    p.text(1540, 425, "模型题占比偏差", 42, INK, "h", "c")
    if t > 10.06:
        p.text(1540, 569 + 30 * (1 - go(t, 10.06, 10.75)), f"{ev.DRIFT:.4%}", 91, G, "b", "c")
        p.text(1540, 719, "两者均为 20%", 45, G, "h", "c")


LOCAL = f"Subtensor Localnet v{ev.SINGLE['chain']['spec_version']}    /    NetUID {ev.SINGLE['chain']['netuid']}"


def tx(p, run, t):
    p.text(82, 342, f"{run['extrinsics_count']} 笔交易全部成功", 39, G, "h")
    for i, row in enumerate(run["extrinsics"]):
        x = 550 + i * 32
        p.box(x, 326, x + 21, 359, G if row["success"] and i < 30 * go(t, 0, 1.7) else HAIR)
    p.text(1836, 342, f"区块 #{run['chain']['post_yuma_block']}", 34, SUB, "m", "r")


def yuma(p, t):
    head(
        p,
        4,
        "第一次实测，只比模型更新",
        LOCAL,
        "UID 是链上编号，Yuma 按验证结果分配奖励" if t < 3.12 else "ULP 获得 96.4% 的激励，篡改者和所有者都为零",
    )
    tx(p, ev.SINGLE, t)
    p.text(82, 465, "BF16 单项", 38, SUB, "h")
    p.text(1834, 465, "Yuma 激励份额", 38, SUB, "h", "r")
    for j, (uid, name, c) in enumerate([(3, "ULP", G), (2, "BitX", SUB), (4, "篡改 1 bit", R), (0, "Owner", SUB)]):
        y = 552 + j * 95
        p.text(82, y, f"UID {uid}", 38, SUB, "m")
        p.text(294, y, name, 41, c, "h")
        k = go(t, 0.68 + 0.32 * j, 2.7 + 0.32 * j)
        val = ev.INCENTIVES[uid]
        p.box(550, y - 19, 1512, y + 19, PALE)
        if val:
            p.box(550, y - 19, 550 + k * 962 * val / 100, y + 19, c)
        elif k > 0.3:
            if uid == 4:
                p.cross(568, y, R, 14)
            else:
                p.rule(550, y - 20, 550, y + 20, SUB, 4)
        if k > 0.1:
            p.text(1834, y, f"{val:.1f}%" if val else "0%", 64, c, "b", "r")


def dual(p, t):
    head(
        p,
        4,
        "第二次实测，软件和模型分开比",
        LOCAL,
        "两项各自评分，再把同一矿工的奖励加起来" if t < 9.4 else "矿工收到的奖励代币 Alpha 与预期相符",
    )
    tx(p, ev.DUAL, t - 5.7)
    for x, label in [(82, "比赛项目"), (774, "预算占比"), (1150, "单项第一"), (1836, "矿工实收 Alpha 占比")]:
        p.text(x, 457, label, 35, SUB, "h", "r" if x == 1836 else "l")
    for j, (label, uid, c) in enumerate([("软件包 .whl", 2, INK), ("模型 BF16", 3, G)]):
        y = 566 + j * 141
        p.text(82, y, f"Mech {j}", 36, SUB, "m")
        p.text(304, y, label, 47, c, "h")
        pct = ev.SPLIT[("mech0_base_pct", "mech1_steered_pct")[j]]
        p.text(792, y, f"{pct:.0f}%", 56, c, "b")
        k = go(t, 6.52 + 0.68 * j, 7.52 + 0.68 * j)
        arrow(p, 949, y, 949 + 157 * k, c)
        if k > 0.49:
            p.text(1150, y, f"UID {uid}", 51, c, "b")
        if t > 8.3 + j * 0.25:
            p.text(
                1836,
                y + 28 * (1 - go(t, 8.30 + j * 0.25, 8.92 + j * 0.25)),
                f"{ev.RECON[str(uid)]['observed_pct']:.2f}%",
                76,
                c,
                "b",
                "r",
            )
    p.rule(82, 785, 1838, 785, RULE)
    p.text(82, 853, "UID 2 在模型项也有得分", 37, SUB, "h")
    if t > 9.52:
        p.check(1120, 851, G, 23)
        p.text(1836, 851, f"对账误差 {ev.ERROR:.4f}%（四舍五入）", 41, G, "h", "r")


SCENES = (
    ((0, silos), (5.4, measure)),
    ((0, draw_test), (2.6, tamper), (7, payouts)),
    ((0, steering), (8.1, wallets)),
    ((0, yuma), (5.7, dual)),
)


def print_still(i):
    # Purpose-built 16:9 freeze frames for both the embedded player and PDF.
    p = Paper()
    p.poster = True
    if i == 0:
        p.text(82, 111, "跨行业压缩测试", 65, INK, "h")
        p.text(1838, 111, "接收端已有旧版", 45, G, "h", "r")
        p.ruler(82, 200, 1756, 130)
        industries(p, 5)
        p.rule(82, 929, 1838, 929, RULE, 2)
        p.text(960, 1002, "通用方法要能根据文件结构选择压缩策略", 48, INK, "h", "c")
    elif i == 1:
        payouts(p, 13.8)
    elif i == 2:
        steering(p, 7.8)
    else:
        dual(p, 12.9)
    return p.render()


def deck_artwork(folder):
    """Recompose the film's geometric art at print resolution, without any slide text."""
    p = Paper()
    for i, draw in enumerate((car, cloud, branch)):
        y = 222 + 330 * i
        draw(p, 191, y, 4)
        p.line(
            [
                (370, y),
                (444 + 55 * abs(i - 1), y),
                (444 + 55 * abs(i - 1), 552 + (i - 1) * 79),
                (723, 552 + (i - 1) * 79),
            ],
            G,
            6,
        )
        p.dot(370, y, G, 8)
    engine(p, 920, 552, 266, 1.55)
    p.im.crop(xy((0, 0, 1280, 1080))).save(folder / "cover.png")
    p = Paper()
    p.mark(0, 0, 100)
    p.im.crop(xy((0, 0, 100, 100))).save(folder / "mark.png")
    p = Paper()
    document(p, 194, 270, "list", INK, 1.48)
    document(p, 564, 270, "list", G, 0.84)
    p.rule(361, 270, 426, 270, INK, 10)
    p.rule(394, 237, 394, 303, INK, 10)
    arrow(p, 684, 270, 844, G, 8)
    document(p, 1040, 270, "list", G, 1.48)
    p.circle(1142, 388, 62, G)
    p.check(1142, 388, WHITE, 30)
    p.ruler(74, 520, 1133, 90)
    p.im.crop(xy((0, 0, 1280, 600))).save(folder / "update.png")


def wipe(previous, current, idx):
    """Ten disjoint horizontal crops. The moving plumb edge is opaque paper."""
    x = round(mix(-54, W + 54, smooth(idx + 1, 0, TRANSITION + 1)))
    result = previous.copy()
    if x > 0:
        result.paste(current.crop((0, 0, x, H)), (0, 0))
    drawing = ImageDraw.Draw(result)
    drawing.rectangle((x - 36, 0, x + 36, H), fill=P)
    drawing.line((x, 0, x, H), fill=G, width=4)
    for j in range(91):
        drawing.line((x, j * 12, x + ticks(j), j * 12), fill=G, width=2)
    return result


def get_frame(i, n):
    t = n / FPS
    cuts = SCENES[i]
    j = max(ix for ix, (a, _) in enumerate(cuts) if a <= t)
    start, draw = cuts[j]
    p = Paper()
    draw(p, t)
    image = p.render()
    offset = n - round(start * FPS)
    if j and offset < TRANSITION:
        old = Paper()
        cuts[j - 1][1](old, start - 1 / FPS)
        return wipe(old.render(), image, offset)
    return image


def path(i, poster=False):
    return OUT / (f"poster{i + 1}.png" if poster else f"anim{i + 1}_{NAMES[i]}.mp4")


def encoder(target, audio=None):
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1920x1080",
        "-framerate",
        "30",
        "-i",
        "pipe:0",
    ]
    cmd += ["-i", str(audio), "-c:a", "aac", "-b:a", "160k"] if audio else ["-an"]
    cmd += [
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setsar=1,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-crf",
        "17",
        "-preset",
        "medium",
        "-profile:v",
        "high",
        "-level",
        "4.1",
        "-g",
        "32",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-movflags",
        "+faststart",
        str(target),
    ]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def probe(target, seconds, sound=False):
    data = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(target),
            ]
        )
    )
    vs = [s for s in data["streams"] if s["codec_type"] == "video"]
    assert len(vs) == 1 and sum(s["codec_type"] == "audio" for s in data["streams"]) == int(sound)
    v = vs[0]
    expect = {
        "codec_name": "h264",
        "pix_fmt": "yuv420p",
        "color_space": "bt709",
        "color_transfer": "bt709",
        "color_primaries": "bt709",
        "width": W,
        "height": H,
        "r_frame_rate": "30/1",
        "avg_frame_rate": "30/1",
        "nb_frames": str(seconds * FPS),
    }
    assert all(v[k] == a for k, a in expect.items()), v
    assert float(v["duration"]) == seconds
    if sound:
        audio = next(s for s in data["streams"] if s["codec_type"] == "audio")
        assert audio["codec_name"] == "aac" and int(audio["sample_rate"]) == 48000 and audio["channels"] == 2
        assert abs(float(audio["duration"]) - seconds) < 0.001
    atoms = []
    with target.open("rb") as f:
        while hdr := f.read(8):
            size, key = struct.unpack(">I4s", hdr)
            assert size >= 8
            atoms.append(key.decode())
            f.seek(size - 8, 1)
    assert atoms.index("moov") < atoms.index("mdat")
    return dict(
        file=target.name,
        bytes=target.stat().st_size,
        duration=v["duration"],
        audio="AAC" if sound else None,
        **expect,
        atoms=atoms,
    )


def render_animation(i):
    target = path(i)
    with tempfile.TemporaryDirectory(prefix="diffgolf-") as tmp:
        staging = Path(tmp) / target.name
        with encoder(staging) as ff:
            assert ff.stdin is not None
            for n in range(FPS * LENGTHS[i]):
                ff.stdin.write(get_frame(i, n).tobytes())
            ff.stdin.close()
            if ff.wait():
                raise RuntimeError(target)
        result = probe(staging, LENGTHS[i])
        shutil.move(staging, target)
        print_still(i).save(path(i, True))
        print(result, flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--proof", action="store_true")
    ap.add_argument("--posters", action="store_true")
    ap.add_argument("--only", type=int, nargs="+", choices=range(1, 5), default=[1, 2, 3, 4])
    args = ap.parse_args()
    preflight()
    OUT.mkdir(exist_ok=True)
    ids = [j - 1 for j in args.only]
    if args.posters:
        for i in ids:
            print_still(i).save(path(i, True))
    elif args.proof:
        folder = VERIFY / "proof"
        folder.mkdir(parents=True, exist_ok=True)
        for i in ids:
            print_still(i).resize((960, 540)).save(folder / f"poster{i + 1}.png")
            for n in range(0, LENGTHS[i] * FPS, 15):
                get_frame(i, n).resize((768, 432)).save(folder / f"proof{i + 1}-{n:03d}.png")
    else:
        with ProcessPoolExecutor(max_workers=3) as pool:
            list(pool.map(render_animation, ids))


if __name__ == "__main__":
    main()
