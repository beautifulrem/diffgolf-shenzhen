"""Draw four 2x instrument animations, their print stills and caption tracks.

From the repository root, with Pillow and NumPy installed:
    uv run --no-project python media/build_animations.py
    uv run --no-project python media/build_animations.py --proof
Requires macOS PingFang SC, Avenir Next, Menlo, ffmpeg and ffprobe.
All times are measured in frames at 30 Hz. No app or network dependency.
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import subprocess
from concurrent.futures import ProcessPoolExecutor
from functools import cache, lru_cache
from math import cos, log10, pi, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HOME = Path(__file__).resolve().parent
OUT = HOME / "animations"
BUILD = HOME / ".build"
EVIDENCE = json.loads((HOME.parent / "docs/localnet_e2e_evidence.json").read_text())
CHAIN = EVIDENCE["chain"]
LOG = EVIDENCE["verification_log"]
META = {row["uid"]: row for row in EVIDENCE["post_yuma_metagraph"]}
BLOCKS = [
    EVIDENCE["onchain_commitments_verified"][m["actor"]]["btcli_show"]["block"]
    for m in LOG
]
BLOCKS += [
    CHAIN[k]
    for k in ("anchor_finalized_block", "weights_submit_block", "post_yuma_block")
]
assert BLOCKS == [186, 204, 219, 228, 240, 249]
assert (
    all(e["success"] for e in EVIDENCE["extrinsics"])
    and len(EVIDENCE["extrinsics"]) == 30
)
assert all(EVIDENCE["assertions"].values())
assert [CHAIN["netuid"], CHAIN["spec_version"]] == [2, 502]
assert EVIDENCE["dual_mechanism_onchain"]["chain_split_raw"] == [58981, 6554]
assert [e["block"] for e in EVIDENCE["extrinsics"][-2:]] == [235, 240]
assert EVIDENCE["submitted_weights_u16"] == {"2": 2436, "3": 65535}
# docs/FACTS.md §二.2. Decimal MB throughout the full-file comparison.
SIZES = (269060689, 210438407, 192228748, 153096713, 140702329)
GAIN = 1 - SIZES[-1] / SIZES[-2]
DELTA = 1 - 89150 / 90000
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
MINT = "#E8F3EF"
EDGE = "#A5D5C6"
STONE = ("#DFDCD3", "#B8B4AA", "#8C887E", "#3A3E46")
R = "#C83226"
O = "#A65E0A"
BLACK = "#14171C"
BONE = "#F2F0EA"
LIVE = "#38C19A"
ERR = "#F06459"
FONTS = Path("/System/Library/Fonts")
PF = next(
    file
    for file in [
        FONTS / "PingFang.ttc",
        *Path("/System/Library/AssetsV2").glob(
            "com_apple_MobileAsset_Font*/*/AssetData/PingFang.ttc"
        ),
    ]
    if file.is_file()
)
AV = FONTS / "Avenir Next.ttc"
MN = FONTS / "Menlo.ttc"
FACES = {"c": (PF, 3), "h": (PF, 11), "a": (AV, 2), "m": (MN, 0), "b": (MN, 1)}


@lru_cache(maxsize=90)
def font(face, sz):
    path, index = FACES[face]
    return ImageFont.truetype(
        str(path), round(sz * S), index=index, layout_engine=ImageFont.Layout.BASIC
    )


@cache
def validate(face, ch):
    f = font(face, 30)
    mask = f.getmask(ch)
    if not ch.isspace() and (
        not mask.getbbox() or bytes(mask) == bytes(f.getmask(chr(0x10FFFF)))
    ):
        raise ValueError(f"Missing {ch!r} in {f.getname()}")


def preflight():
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


class Paper:
    def __init__(self):
        self.im = Image.new("RGB", (W * S, H * S), P)
        self.d = ImageDraw.Draw(self.im)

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
        self.d.ellipse(
            xy((x - r, y - r, x + r, y + r)), fill=c, outline=stroke, width=round(w * S)
        )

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
        for piece in (
            re.findall(r"[\x00-\x7F]+|[^\x00-\x7F]+", s)
            if f in ("a", "b", "m")
            else [s]
        ):
            face = f
            if any(ord(ch) > 0x2E80 for ch in piece):
                face = "h" if f in ("a", "b", "h") else "c"
            parts.append(glyphs(piece, sz, face))
        width = sum(a for _, a in parts)
        if limit and width > limit * S:
            raise ValueError((s, width / S, limit))
        u = x * S - width * {"l": 0, "c": 0.5, "r": 1}[align]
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
        z = size / 24
        for i, n in enumerate((16, 12, 8)):
            self.box(
                x,
                y + z * (3 + 7 * i),
                x + z * n * ease(k * 1.5 - i * 0.22),
                y + z * (6 + 7 * i),
                INK,
            )
        xx = x + z * mix(28, 19, k)
        self.box(xx, y, xx + z * 2.5, y + z * 23, G)
        for yy in (0, 21):
            self.box(xx - z * 4, y + z * yy, xx + z, y + z * (yy + 2), G)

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

    def render(self):
        return self.im.resize((W, H), Image.Resampling.LANCZOS)


CHAPTERS = (
    "模型更新，能少传多少？",
    "谁能分走上一届的奖励？",
    "谁来决定下一轮研究方向？",
    "奖励在链上怎么分？",
)
CAPTIONS = (
    (
        (0, "各行各业都在为更新文件省流量"),
        (1.95, "这次测试里，整块相同的一个都没有"),
        (4, "拆到字节，压缩方法就能跨行业复用"),
        (6, "同一个微调模型，换五种方式传输"),
        (9.65, "开源方案比 BitX 再省 8.10%"),
    ),
    (
        (0, "先交开源代码，再拿新发布的数据盲测"),
        (2.15, "长度完全相同，改一个比特也拿零分"),
        (5.5, "两轮都要破纪录，奖励按较低成绩算"),
        (8, "照抄或只赢一轮，都分不到奖励"),
        (10.5, "两轮都多省 0.94%，就能分走近一半"),
    ),
    (
        (0, "资金能引导方向，基础研究始终有保底"),
        (2.65, "单看模型压缩，连同保底最多占三成"),
        (5, "先把同一方向的资金加起来，再算份额"),
        (7.45, "拆成一百个钱包，预算一分也没多"),
        (9.5, "新题不足，专项就回到基础研究"),
        (11.25, "让预算回到赛场，避开空缺罚没"),
    ),
    (
        (0, "三位矿工只交摘要，不用常开服务器"),
        (4, "用确认后的区块抽题，两个节点各验一次"),
        (6.28, "第四号矿工改了一个比特，验收失败"),
        (8, "两套权重都写上链，等待共识结算"),
        (10, "新算法拿到九成六，篡改者拿零"),
    ),
)
assert all(len(line) <= 26 for seq in CAPTIONS for _, line in seq)


def framehead(p, i, t, title, detail=""):
    p.mark(86, 43, 44)
    p.text(149, 65, "Diffgolf", 35, INK, "a")
    p.text(960, 65, CHAPTERS[i], 31, SUB, "h", "c")
    p.text(1834, 65, f"0{i + 1} / 04", 28, G, "b", "r")
    p.rule(86, 118, 1834, 118, RULE)
    p.text(86, 192, title, 64, INK, "h", limit=1450)
    if detail:
        p.text(1834, 195, detail, 30, SUB, "m", "r")
    p.rule(86, 946, 1834, 946, RULE)
    p.text(
        960,
        1005,
        next(l for a, l in reversed(CAPTIONS[i]) if t >= a),
        38,
        INK,
        "h",
        "c",
    )
    p.ruler(86, 989, 240, 30, RULE)
    p.ruler(1594, 989, 240, 30, RULE)


def loop_icon(p, x, y, i, t):
    # Product-specific outlines, each traced by a closed transport loop.
    phase = 360 * smooth(t, i * 0.12, 1.6 + i * 0.12)
    if phase:
        p.d.arc(
            xy((x - 105, y - 105, x + 105, y + 105)),
            -112,
            -112 + phase * 0.93,
            fill=RULE,
            width=5,
        )
        a = radians(-112 + phase * 0.93)
        X, Y = x + 105 * cos(a), y + 105 * sin(a)
        p.poly(
            [
                (X - 13 * sin(a), Y + 13 * cos(a)),
                (X + 9 * cos(a) + 9 * sin(a), Y + 9 * sin(a) - 9 * cos(a)),
                (X - 9 * cos(a) + 9 * sin(a), Y - 9 * sin(a) - 9 * cos(a)),
            ],
            SUB,
        )
    if i == 0:
        p.box(x - 63, y - 48, x + 63, y + 48, WHITE, INK, 5)
        p.rule(x - 61, y - 19, x + 61, y - 19, INK, 4)
        for a in range(3):
            p.circle(x - 47 + 15 * a, y - 33, 4, G if not a else INK)
        p.line([(x - 18, y + 4), (x - 33, y + 15), (x - 18, y + 26)], INK, 4)
        p.rule(x - 4, y + 31, x + 6, y, G, 4)
        p.line([(x + 19, y + 4), (x + 33, y + 15), (x + 19, y + 26)], INK, 4)
    if i == 1:
        p.poly([(x, y), (x + 59, y - 30), (x + 59, y + 30), (x, y + 61)], STONE[0])
        p.line(
            [
                (x, y - 60),
                (x + 59, y - 30),
                (x + 59, y + 30),
                (x, y + 61),
                (x - 59, y + 30),
                (x - 59, y - 30),
                (x, y - 60),
            ],
            INK,
            5,
        )
        p.line([(x - 59, y - 30), (x, y), (x + 59, y - 30)], INK, 4)
        p.rule(x, y, x, y + 60, INK, 4)
        p.line([(x + 27, y - 45), (x - 29, y - 15), (x - 29, y + 9)], G, 8)
    if i == 2:
        for a in [32, 0, -32]:
            z = y + a
            shape = [(x - 68, z), (x, z - 31), (x + 68, z), (x, z + 31), (x - 68, z)]
            p.poly(shape, WHITE if a != -32 else MINT)
            p.line(shape, G if a == -32 else INK, 5)
        for a in (-20, 0, 20):
            p.rule(x + a - 8, y - 36, x + a + 8, y - 28, G, 4)


def silos(p, t):
    merge = t >= 4
    framehead(
        p,
        0,
        t,
        "把各行各业的压缩方法放在一起试"
        if merge
        else "模型一更新，还能复用多少旧数据？",
    )
    k = go(t, 4, 4.88)
    for j in (1, 2):
        p.dashed(86 + 583 * j, 270, 86 + 583 * j, 270 + 315 * (1 - k), SUB)
    for i, (name, ex) in enumerate(
        zip(
            ("浏览器软件", "Python 安装包", "AI 模型平台"),
            ("Firefox / .deb", "Python / .whl", "SmolLM2 / Pythia"),
        )
    ):
        x = 377 + 583 * i
        loop_icon(p, x, 382 - 12 * k, i, t)
        p.text(x, 536 - 12 * k, name, 39, INK, "h", "c")
        p.text(x, 594 - 12 * k, ex, 27, SUB, "m", "c")
    if not merge:
        p.rule(86, 648, 1834, 648, RULE)
        p.text(86, 708, "Pythia 检查点", 34, INK, "h")
        p.text(86, 773, "64 KiB 固定分块", 32, SUB, "m")
        p.text(86, 834, "类 Xet 去重测试", 28, SUB)
        for j in range(24):
            x, y = 469 + 67 * (j % 12), 700 + 77 * (j // 12)
            scan = go(t, 1.58 + j * 0.055, 1.91 + j * 0.055)
            enter = go(t, 0.5 + j * 0.035, 0.94 + j * 0.035)
            p.box(
                x, y + 60 - 60 * enter, x + 58, y + 60, WHITE, R if scan else RULE, 2.5
            )
            if enter == 1:
                for a in range(4):
                    p.rule(
                        x + 11, y + 11 + a * 12, x + 47, y + 11 + a * 12, STONE[0], 3
                    )
            if scan:
                a, b = x + 14 + (17 * j) % 31, y + 11 + 12 * (j % 4)
                p.circle(a, b, 6 * scan, R)
        if t > 1.4:
            pos = 463 + 809 * smooth(t, 1.4, 3.1)
            p.rule(pos, 686, pos, 852, R, 3)
        p.text(1834, 702, "复用命中", 32, SUB, "h", "r")
        p.text(
            1834,
            777,
            "0 / 1,791" if t >= 2.9 else "… / 1,791",
            61,
            R if t >= 2.9 else QUIET,
            "b",
            "r",
        )
        if t >= 2.9:
            p.text(1834, 872, "(0.00%)", 67, R, "b", "r")
    else:
        for j, x in enumerate((377, 960, 1543)):
            p.rule(x, 622, x, 735, EDGE, 3)
            for a in range(3):
                v = ((t - 4) * 1.9 + a / 3) % 1
                p.text(
                    x,
                    630 + v * 83,
                    ("3F", "A8", "00", "1C")[(a + j) % 4],
                    22,
                    G,
                    "b",
                    "c",
                )
        k = go(t, 4, 4.6)
        p.rule(960 - 873 * k, 748, 960 + 873 * k, 748, G, 5)
        for j, s in enumerate(("容器对齐", "字节平面", "有序映射", "熵编码")):
            x = 95 + 445 * j
            a = go(t, 4 + j * 0.11, 4.6 + j * 0.11)
            if not a:
                continue
            y = 830 + 55 * (1 - a)
            for u in range(4):
                p.box(
                    x + 45 + 13 * u,
                    y - 24 + (u * (j + 1) % 4) * 7,
                    x + 53 + 13 * u,
                    y + 24,
                    G if u == j else STONE[3],
                )
            p.text(x + 135, y, s, 40, INK, "h")


def caliper(p, t):
    framehead(p, 0, t, "同一份模型，传输量一步步压到多小？", "SmolLM2-135M BF16")
    p.text(86, 291, "Base → SFT    /    Apache-2.0", 28, SUB, "m")
    p.text(1834, 291, "全文件无损实测", 31, SUB, "h", "r")
    labels = ("原件", "通用压缩", "单文件优化", "工业差分", "最新开源基线")
    subs = ("Raw", "zstd -3", "bp_full", "BitX", "ULP-ZigZag")
    stage = [1] + [go(t, a, a + 0.72) for a in (6.58, 7.53, 8.48, 9.43)]
    idx = sum(v > 0 for v in stage) - 1
    x0 = 604

    def length(b):
        return b / 1e6 * 3.53

    b = mix(SIZES[max(0, idx - 1)], SIZES[idx], stage[idx])
    jaw = x0 + length(b)
    p.ruler(x0, 358, length(300e6), 120, INK)
    for j in range(7):
        p.text(x0 + length(j * 50e6), 329, str(j * 50), 22, SUB, "m", "c")
    p.text(1834, 360, "MB", 25, SUB, "b", "r")
    for i in range(5):
        y = 432 + 85 * i
        active = i <= idx
        c = G if i == 4 else STONE[i]
        p.text(86, y, labels[i], 35, (G if i == 4 else INK) if active else QUIET, "h")
        p.text(570, y, subs[i], 29, SUB if active else QUIET, "m", "r")
        p.rule(x0, y, 1663, y, HAIR)
        if active:
            value = b if i == idx else SIZES[i]
            p.box(x0, y - 24, x0 + length(value), y + 24, c)
            p.text(1834, y, f"{value / 1e6:.1f}", 44, G if i == 4 else INK, "b", "r")
    p.rule(x0 - 7, 353, x0 - 7, 808, INK, 5)
    p.poly(
        [
            (jaw - 35, 350),
            (jaw + 36, 350),
            (jaw + 36, 396),
            (jaw + 16, 415),
            (jaw, 415),
            (jaw, 394),
            (jaw - 35, 394),
        ],
        G,
    )
    for j in range(9):
        x = jaw - 24 + j * 6
        p.rule(x, 356, x, 382 if j == 4 else 369, WHITE, 1.6)
    p.rule(jaw + 3, 394, jaw + 3, 432 + 85 * idx + 30, G, 5)
    if idx >= 4 and stage[4] > 0.96:
        z = x0 + length(SIZES[3])
        p.line([(jaw + 4, 803), (jaw + 4, 816), (z, 816), (z, 721)], G, 3)
        p.text(z + 42, 775, f"{GAIN:+.2%}", 72, G, "b")
        p.text(z + 339, 774, "−12.39 MB", 29, G, "m")
    p.rule(86, 842, 1834, 842, HAIR)
    if t >= 10:
        for j, (x, s) in enumerate(
            [
                (86, "编码 320.3 MB/s"),
                (562, "解码 289.5 MB/s"),
                (1050, "冷端解码器估算 0.15%"),
                (1834, "沿用 ULPack 思路"),
            ]
        ):
            if t >= 10 + 0.1 * j:
                p.text(
                    x,
                    894 + 12 * (1 - go(t, 10 + 0.1 * j, 10.4 + 0.1 * j)),
                    s,
                    29,
                    SUB,
                    "m",
                    "r" if j == 3 else "l",
                )
    else:
        p.text(86, 895, "以旧版为参照，只传还原新版所需的数据", 33, SUB)


def tamper(p, t):
    framehead(p, 1, t, "解压长度一样，内容就一定一样吗？", "SmolLM2  /  BF16")
    p.text(86, 330, "解压长度", 36, SUB, "h")
    p.text(86, 425, "524,687 B" if t >= 1.12 else "···", 76, INK, "b")
    if t >= 1.12:
        p.check(566, 431, G, 27)
    p.text(86, 527, "预期长度   524,687 B", 32, SUB, "m")
    p.rule(668, 277, 668, 614, HAIR)
    pos = go(t, 0, 1.48)
    for i in range(15):
        x = 727 + i * 75
        if i / 15 > pos:
            break
        p.box(x - 30, 410, x + 30, 493, WHITE, RULE, 2)
        p.text(x, 451, "010010101001100"[i], 42, SUB, "m", "c")
    flipped = t >= 2.62
    k = go(t, 1.68, 2.48)
    if k:
        x, y, r = 1252, 451, 155 * k
        p.rule(x + 0.67 * r, y + 0.67 * r, x + 1.2 * r, y + 1.2 * r, INK, 16)
        p.circle(x, y, r, WHITE, INK, 6)
        for i in range(80):
            a = 2 * pi * i / 80
            d = r - (16 if i % 5 == 0 else 8)
            p.rule(
                x + d * cos(a),
                y + d * sin(a),
                x + (r - 5) * cos(a),
                y + (r - 5) * sin(a),
                RULE,
                2,
            )
        if k > 0.55:
            # A two-sided flip with a zero-height middle frame, never a dissolve.
            q = abs(2 * smooth(t, 2.43, 2.81) - 1)
            if q > 0.02:
                p.text(
                    x,
                    y,
                    "1" if flipped else "0",
                    round(129 * k * q) + 1,
                    R if flipped else INK,
                    "b",
                    "c",
                )
        if flipped:
            p.text(1520, 320, "0 → 1", 52, R, "b")
            p.text(1520, 377, "仅改 1 bit", 32, R, "h")
            p.circle(x, y, r + 16 * (1 - go(t, 2.62, 3.27)), None, R, 5)
    p.box(86, 693, 1834, 870, BLACK)
    p.text(122, 749, "SHA-256", 32, BONE, "b")
    p.text(122, 813, "指纹前缀", 27, BONE)
    p.rule(325, 722, 325, 840, SUB)
    for i, (s, key) in enumerate(
        [("e149ceda85399d95", "预期"), ("a8184195e0d94972", "实测")]
    ):
        y = 749 + i * 65
        p.text(377, y, key, 30, BONE)
        v = clip((t - 3.13 - i * 0.35) / 0.77)
        if v:
            p.text(
                507,
                y,
                s[: int(16 * v)] + ("…" if v == 1 else ""),
                44,
                ERR if i else BONE,
                "b",
            )
    if t > 4.17:
        q = go(t, 4.17, 4.63)
        p.box(1169, 693, 1834, 693 + 177 * q, R)
        if q > 0.86:
            p.text(1210, 781, "拒收", 54, WHITE, "h")
            p.text(1778, 781, "0.00%", 100, WHITE, "b", "r")
    else:
        p.text(
            1771, 782, "正在逐字节核对" if t >= 3 else "等待复核", 35, BONE, "c", "r"
        )


def payouts(p, t):
    framehead(p, 1, t, "两轮都破纪录，才能分走奖励", "单科建议份额算例")
    p.text(86, 292, "上届冠军", 36, INK, "h")
    p.text(750, 292, "90,000 B", 36, SUB, "b", "r")
    v = go(t, 10.65, 13.02)
    d = DELTA * v
    share = 1 - (1 - d) ** 64
    top, base = 354, 843
    y = top + share * (base - top)
    p.box(86, top, 258, base, PALE)
    p.box(86, mix(base, y, go(t, 5.5, 6.43)), 258, base, STONE[3])
    p.box(86, top, 258, y, G)
    for j in range(21):
        h = top + (base - top) * j / 20
        p.rule(
            260, h, 260 + (28 if j % 5 == 0 else 14), h, INK if j % 5 == 0 else RULE, 2
        )
    if t >= 10.5:
        p.text(324, 380, "新人连续两轮", 36, G, "h")
        p.text(324, 451, "89,150 B", 43, G, "b")
        p.text(324, 552, f"{share:.2%}", 96, G, "b")
    elif t >= 8:
        failed = t >= 9.19
        off = (1 - go(t, 9.19 if failed else 8, 9.46 if failed else 8.26)) * 48
        p.text(324, 382 + off, "只赢第一轮" if failed else "抄袭旧算法", 40, R, "h")
        p.text(324, 454 + off, "12% → 8% < 10%" if failed else "90,000 B", 39, SUB, "m")
        p.text(324, 550 + off, "0%", 88, R, "b")
    else:
        p.text(324, 410, "外部基准", 35, SUB, "h")
        p.text(324, 485, "100,000 B", 46, SUB, "m")
    p.text(324, 705, "老冠军保留", 35, SUB, "h")
    p.text(324, 796, f"{1 - share:.2%}", 83, STONE[3], "b")
    p.rule(797, 263, 797, 882, HAIR)
    p.text(874, 292, "破纪录分红曲线", 36, INK, "h")
    p.text(1834, 292, "1 − (1 − d)⁶⁴", 34, SUB, "m", "r")
    left, bottom = 985, 786

    def point(u):
        return left + 808 * u, bottom - 420 * (1 - (1 - 0.03 * u) ** 64)

    for n in range(5):
        z = bottom - n * 84
        p.rule(left, z, 1793, z, HAIR)
        p.text(left - 22, z, f"{n * 20}%", 27, SUB, "m", "r")
    p.rule(left, 366, left, bottom, INK, 2)
    p.rule(left, bottom, 1793, bottom, INK, 2)
    for j in range(4):
        x = left + 808 * j / 3
        p.text(x, 832, f"{j}%", 27, SUB, "m", "c")
    p.text(1392, 894, "比上届多省的比例 d", 31, SUB, "c", "c")
    pts = [point(i / 300) for i in range(int(300 * go(t, 5.79, 7.69)) + 1)]
    if len(pts) > 1:
        p.line(pts, STONE[2], 4)
    x, y = point(d / 0.03)
    if t >= 10.5:
        p.dashed(x, y, x, bottom, G)
        p.dashed(left, y, x, y, G)
        p.line([point(d / 0.03 * j / 90) for j in range(91)], G, 8)
        p.dot(x, y, G, 13)
        p.box(x + 34, y + 20, x + 415, y + 146, P)
        p.text(x + 42, y + 47, f"再省 {d:.2%}", 39, G, "b")
        p.text(x + 42, y + 110, f"分走 {share:.2%}", 39, G, "b")
    elif t >= 8:
        p.dot(
            left,
            bottom,
            R,
            12 + 7 * (1 - go(t, 8 if t < 9.19 else 9.19, 8.75 if t < 9.19 else 9.98)),
        )
        p.text(1052, 725, "未破纪录", 39, R, "h")


def lock(p, x, y):
    p.d.arc(xy((x - 24, y - 53, x + 24, y + 7)), 180, 360, fill=INK, width=12)
    for u in (-24, 24):
        p.rule(x + u, y - 23, x + u, y, INK, 6)
    p.box(x - 38, y - 12, x + 38, y + 47, INK)
    p.circle(x, y + 11, 8, P)
    p.rule(x, y + 11, x, y + 27, P, 6)


def reservoir(p, t):
    framehead(p, 2, t, "给模型压缩再多支持，也有上限", "单一方向模拟")
    s = sum(
        a * go(t, b, c)
        for a, b, c in [(10000, 0.1, 1.2), (90000, 1.7, 2.72), (400000, 3.08, 4.26)]
    )
    gain = 20 * s / (10000 + s)
    p.text(86, 305, "AI 方向支持量", 35, SUB, "h")
    p.text(992, 305, f"{s:,.0f} TAO", 58, INK, "b", "r")
    x0, x1, y0, y1 = 205, 992, 782, 440
    p.text(86, 398, "AI 总预算", 29, SUB, "h")
    p.text(992, 398, "含 10% 基础份额", 28, SUB, "c", "r")
    for j in range(3):
        y = mix(y0, y1, j / 2)
        p.rule(x0, y, x1, y, R if j == 2 else RULE, 5 if j == 2 else 1.5)
        p.text(x0 - 22, y, f"{10 + j * 10}%", 31, R if j == 2 else INK, "b", "r")

    def xycurve(a):
        return x0 + (x1 - x0) * log10(1 + a / 10000) / log10(51), mix(
            y0, y1, a / (a + 10000)
        )

    for a, b in [(0, "0"), (10000, "10k"), (100000, "100k"), (500000, "500k")]:
        x, y = xycurve(a)
        if a:
            p.dashed(x, y, x, y0)
        p.text(x, y0 + 41, b, 28, SUB, "m", "c")
    p.text(590, 893, "支持量（TAO，对数刻度）", 27, SUB, "c", "c")
    p.line([xycurve((51 ** (i / 200) - 1) * 10000) for i in range(201)], STONE[1], 4)
    p.line(
        [xycurve((max(1, 1 + s / 10000) ** (i / 200) - 1) * 10000) for i in range(201)],
        G,
        8,
    )
    x, y = xycurve(s)
    p.dot(x, y)
    p.box(619, 652, 1011, 760, P)
    p.text(992, 707, f"{10 + gain:.2f}%", 86, G, "b", "r")
    p.rule(1098, 260, 1098, 896, HAIR)
    x1, x2, top, base = 1198, 1458, 313, 883
    p.box(x1, top, x2, base, PALE)
    p.text(1827, 280, "专项池最多 30%", 32, R, "h", "r")
    p.rule(x1 - 15, top, 1834, top, R, 6)
    stop = top + 0.30 * (base - top)
    p.box(x1, stop - gain * 0.01 * (base - top), x2, stop, G)
    p.text(1510, 374, "AI 专项增量", 32, G, "h")
    p.text(1510, 434, f"+{gain:.2f}%", 49, G, "b")
    pos = base
    for j, (val, label) in enumerate(
        ((25, "deb"), (25, "wheel"), (10, "AI"), (10, "通用"))
    ):
        ny = pos - (base - top) * val * 0.01
        p.box(x1, ny, x2, pos, STONE[3 - j])
        c = WHITE if j == 0 else INK
        p.text(x1 + 19, (ny + pos) / 2, label, 29, c, "b")
        p.text(x2 - 19, (ny + pos) / 2, f"{val}%", 29, c, "b", "r")
        pos = ny
    p.box(x1 - 5, stop - 3, x2 + 5, base + 5, None, INK, 5)
    p.rule(x1 - 12, stop, 1834, stop, INK, 4)
    lock(p, 1664, 601)
    p.text(1664, 739, "70%", 95, INK, "b", "c")
    p.text(1664, 835, "基础探索保底", 36, INK, "h", "c")


def wallets(p, t):
    framehead(p, 2, t, "把同一笔钱拆成一百份，会多拿吗？", "总额 10,000 TAO")
    p.text(86, 319, "1 个钱包" if t < 5.85 else "100 个钱包", 38, INK, "h")
    p.text(996, 319, "10,000 TAO" if t < 5.85 else "100 × 100 TAO", 38, SUB, "b", "r")
    p.rule(1098, 260, 1098, 896, HAIR)
    p.text(1463, 332, "AI 赛道总预算", 42, SUB, "h", "c")
    p.text(1463, 455, "20.0000%", 98, INK, "b", "c")
    p.ruler(1196, 563, 536, 50)
    p.box(1196, 528, 1732, 555, STONE[0])
    p.box(1196, 528, 1196 + 536 * 0.2, 555, G)
    p.rule(1196 + 536 * 0.2, 514, 1196 + 536 * 0.2, 566, G, 4)
    # Each of the 100 parcels follows a separate path to the common inlet.
    p.line([(269, 624), (513, 758), (513, 796)], INK, 4)
    p.line([(816, 624), (571, 758), (571, 796)], INK, 4)
    p.ruler(277, 621, 531, 50, RULE, up=-1)
    for i in range(100):
        a, b = i % 10, i // 10
        open_ = smooth(t, 5.64, 6.3)
        sink = smooth(
            t, 6.34 + (9 - b) * 0.076 + a * 0.018, 7.21 + (9 - b) * 0.076 + a * 0.018
        )
        x = 542 + (a - 4.5) * (19 + 28 * open_) * (1 - clip(sink * 1.25))
        y = mix(466 + (b - 4.5) * (19 + 3 * open_), 807, sink)
        r = mix(9.55, 7, open_) * (1 - sink * 0.46)
        if sink < 1:
            p.box(x - r, y - r, x + r, y + r, STONE[3] if sink < 0.6 else G)
    if t >= 7.14:
        v = go(t, 7.14, 8.16)
        p.box(542 - 195 * v, 813, 542 + 195 * v, 889, G)
        if v > 0.86:
            p.text(542, 853, "10,000 TAO", 40, WHITE, "b", "c")
    if t > 7.78:
        q = go(t, 7.78, 8.27)
        p.check(1322, 700 + 32 * (1 - q), G, 23)
        p.text(1387, 700 + 32 * (1 - q), "预算偏差", 39, G, "h")
        p.text(1464, 815 + 32 * (1 - q), "0.000000%", 88, G, "b", "c")
    else:
        p.text(1464, 733, "先合计，再计算上限", 39, G, "h", "c")


def recall(p, t):
    framehead(p, 2, t, "凑不齐 24 组新题，专项退回基础盘", "双机制回拨")
    p.text(86, 319, "本轮预算流向", 38, INK, "h")
    p.text(1082, 319, "调整间隔 7,200 块", 30, SUB, "m", "r")
    p.rule(86, 379, 1082, 379, RULE)
    for i, (name, mech) in enumerate((("基础盘", "Mech 0"), ("专项盘", "Mech 1"))):
        x = 86 + i * 653
        p.text(x, 455, mech, 33, G if i else SUB, "b")
        p.text(x, 537, name, 59, G if i else INK, "h")
    recycle = smooth(t, 10, 12)
    p.box(86, 630, 422, 840, PALE)
    p.box(86, 840 - 210 * (0.9 + 0.1 * recycle), 422, 840, STONE[3])
    p.box(86, 840 - 210 * (0.9 + 0.1 * recycle), 422, 651, G)
    p.text(254, 738, f"{90 + 10 * recycle:.1f}%", 64, BONE, "b", "c")
    p.box(739, 630, 1082, 840, PALE)
    p.box(739, 840 - 21 * (1 - recycle), 1082, 840, G)
    p.text(910, 738, f"{10 - 10 * recycle:.1f}%", 64, G, "b", "c")
    p.line([(845, 630), (845, 583), (357, 583), (357, 630)], EDGE, 15)
    for i in range(5):
        a = clip((t - 10.01 - i * 0.19) / 1.13)
        if 0 < a < 1:
            x = 845 - a * 488
            p.poly([(x, 570), (x - 19, 583), (x, 596)], G)
    p.line([(338, 609), (357, 628), (376, 609)], G, 6)
    p.rule(1134, 269, 1134, 897, HAIR)
    p.text(1198, 318, "MinerBurned", 39, O, "b")
    p.text(1834, 318, "主网只读对照", 29, SUB, "h", "r")
    p.rule(1198, 379, 1834, 379, R)
    p.text(1198, 440, "子网", 27, SUB)
    p.text(1527, 440, "扣留比例", 27, SUB, "c", "r")
    p.text(1834, 440, "TAO / 日", 27, SUB, "m", "r")
    for i, (id_, burn, day) in enumerate(
        (("SN1", "52.2%", "0.72"), ("SN56", "0%", "12.52"), ("SN114", "0%", "32.85"))
    ):
        y = 533 + 105 * i
        p.text(1198, y, id_, 36, INK, "b")
        p.text(1527, y, burn, 40, O if not i else SUB, "b", "r")
        p.text(1834, y, day, 50, O if not i else INK, "b", "r")
    p.rule(1198, 806, 1834, 806, RULE)
    p.text(1198, 864, "主网区块 #9,711,091", 30, SUB, "m")


def belt(p, t):
    # All six blocks have a fixed physical position, the carriage moves between them.
    p.box(0, 763, 1920, 918, BLACK)
    p.text(86, 804, "Subtensor Localnet", 34, BONE, "a")
    p.text(
        1834,
        804,
        "TrimSubnet(128) · 2 Mechanisms · split=[58981, 6554]",
        29,
        BONE,
        "m",
        "r",
    )
    p.rule(86, 845, 1834, 845, SUB)
    times = (1.21, 2.3, 3.45, 4.38, 8.75, 9.95)
    pos = sum(smooth(t, a - 0.48, a) for a in times)
    for j, block in enumerate(BLOCKS):
        x = 250 + 284 * j
        p.text(x, 877, f"#{block}", 36, LIVE if t >= times[j] else BONE, "b", "c")
        if j != 5:
            for u in range(12):
                z = x + 83 + 10 * u
                p.rule(z, 876, z, 876 + (11 if u % 4 == 0 else 6), SUB, 2)
    x = 250 + 284 * (pos - 1)
    p.box(max(0, x - 61), 908, x + 61, 917, LIVE)


def commits(p, t):
    framehead(p, 3, t, "不用常开服务器，提交补丁摘要就能参赛", "NetUID 2 · v502")
    p.text(86, 304, "SetChannelCommitment", 38, INK, "b")
    p.text(1834, 304, "SmolLM2  /  BF16", 32, SUB, "m", "r")
    for i, row in enumerate(LOG):
        xx = 349 + 609 * i
        k = go(t, 0.05 + 0.31 * i, 0.69 + 0.31 * i)
        if k:
            y = 416 + (1 - k) * 40
            p.rule(xx - 259, 365, xx + 260, 365, RULE)
            p.text(xx - 246, y, f"UID {row['uid']}", 34, SUB, "b")
            p.text(
                xx + 242, y, ("BitX", "ULP-ZigZag", "1-bit 篡改")[i], 38, INK, "h", "r"
            )
            p.text(xx, y + 103, f"{row['payload_bytes']:,} B", 58, INK, "b", "c")
        start = (0.55, 1.64, 2.79)[i]
        progress = smooth(t, start, start + 0.66)
        ex = 250 + i * 284
        yy = 724 - 37 * i
        p.line([(xx, 585), (xx, yy), (ex, yy), (ex, 762)], RULE, 2)
        if progress:
            x = mix(xx, ex, smooth(progress, 0.22, 0.75))
            y = (
                585
                + (yy - 585) * smooth(progress, 0, 0.22)
                + (761 - yy) * smooth(progress, 0.75, 1)
            )
            if progress < 1:
                p.box(x - 53, y - 20, x + 53, y + 20, INK)
                p.text(x, y, "SHA", 25, WHITE, "b", "c")
            else:
                p.line([(xx, 585), (xx, yy), (ex, yy), (ex, 762)], G, 4)
                p.circle(xx, 622, 25, P, G, 3)
                p.check(xx, 622, G, 13)
                p.dot(ex, 747, G, 8)
    belt(p, t)


def decode(p, t):
    framehead(p, 3, t, "用已确认的区块抽题，两个节点独立复算", "NetUID 2 · v502")
    p.text(86, 302, "#228", 45, G, "b")
    p.text(271, 302, CHAIN["anchor_finalized_hash"][:10] + "…", 39, SUB, "m")
    p.rule(634, 303, 881, 303, G, 3)
    p.poly([(883, 303), (860, 292), (860, 314)], G)
    if t >= 4.43:
        p.text(942, 302, "盲抽种子", 36, SUB, "h")
        p.text(1134, 302, CHAIN["blind_draw_seed"][:8] + "…", 41, G, "b")
    p.rule(86, 370, 1834, 370, INK, 2)
    for x, title in (
        (86, "矿工"),
        (828, "验证者 A"),
        (1238, "验证者 B"),
        (1834, "净省比例"),
    ):
        p.text(x, 415, title, 31, SUB, "h", "l" if x == 86 else "r")
    p.rule(86, 461, 1834, 461, RULE)
    for j, row in enumerate(LOG):
        y = 510 + 92 * j
        passed = row["exact_sha256"]
        c = G if j == 1 else INK if passed else R
        p.text(
            86,
            y,
            ("UID 2   BitX", "UID 3   ULP-ZigZag", "UID 4   1-bit 篡改")[j],
            35,
            c,
            "b",
        )
        for i, x in enumerate((828, 1238)):
            k = go(t, 4.63 + 0.75 * j + i * 0.27, 5.29 + 0.75 * j + i * 0.27)
            if k < 1:
                p.box(x - 228, y - 5, x, y + 5, HAIR)
                p.box(x - 228, y - 5, x - 228 + 228 * k, y + 5, STONE[3])
            else:
                p.text(x - 54, y, "SHA-256", 30, c, "m", "r")
                if passed:
                    p.check(x - 19, y, G, 15)
                else:
                    p.cross(x - 19, y, R)
        if k == 1:
            p.text(
                1834,
                y,
                f"{row['net_saving_pct']:.2f}%" if passed else "拒收",
                41,
                c,
                "b",
                "r",
            )
            if not passed:
                p.rule(86, y, 512, y, R, 3)
    belt(p, t)
    if t < 4.83:
        p.rule(1102, 763, 1102, 763 - 412 * go(t, 4, 4.48), G, 4)


def yuma(p, t):
    framehead(
        p,
        3,
        t,
        "官方本地链跑通 30 笔交易，Yuma 完成结算"
        if t >= 9.85
        else "链上验证者把权重写入两个机制",
        "NetUID 2 · v502",
    )
    if t < 9.85:
        p.text(86, 327, "UID 1    /    Validator", 38, INK, "b")
        p.text(1834, 327, "UID 2     UID 3", 32, SUB, "m", "r")
        for i, (m, b) in enumerate((("基础盘  90%", "#235"), ("专项盘  10%", "#240"))):
            y = 459 + i * 161
            k = go(t, 8 + i * 0.48, 8.71 + i * 0.48)
            p.rule(86, y - 85, 1834, y - 85, RULE)
            p.text(86, y, b, 52, G, "b")
            p.text(373, y, m, 46, INK, "h")
            p.rule(752, y, 752 + 401 * k, y, G, 4)
            if k > 0.8:
                p.text(1834, y, "u16  [2436, 65535]", 52, INK, "b", "r")
    else:
        p.text(86, 288, "#249   /   Post-Yuma", 32, SUB, "b")
        p.text(1484, 288, "激励占比", 30, SUB, "h", "r")
        p.text(1834, 288, "链上发放", 30, SUB, "h", "r")
        p.rule(86, 331, 1834, 331, INK, 2)
        for j, (uid, name) in enumerate(
            ((3, "ULP-ZigZag"), (2, "BitX"), (4, "1-bit 篡改"), (0, "Owner"))
        ):
            row = META[uid]
            k = go(t, 9.85 + 0.17 * j, 11.52 + 0.17 * j)
            c = [G, STONE[3], R, INK][j]
            y = 390 + j * 99
            p.text(86, y, f"UID {uid}", 38, c, "b")
            p.text(292, y, name, 41, c, "h")
            p.rule(583, y, 1218, y, HAIR)
            p.box(583, y - 22, 583 + 635 * row["incentive_pct"] * 0.01 * k, y + 22, c)
            if uid == 4 and k:
                p.cross(594, y, R)
            if uid == 0 and k:
                p.box(1051, y - 23, 1219, y + 24, P)
            if uid == 0 and k:
                p.text(1188, y, "零罚没", 33, G, "h", "r")
            if k:
                p.text(
                    1484,
                    y,
                    f"{row['incentive_pct'] * k:.1f}%",
                    56 if not j else 46,
                    c,
                    "b",
                    "r",
                )
                p.text(
                    1834,
                    y,
                    f"{row['emission_alpha'] * k:.2f} α",
                    55 if not j else 45,
                    c,
                    "b",
                    "r",
                )
    belt(p, t)


SCENES = (
    ((0, silos), (6, caliper)),
    ((0, tamper), (5.5, payouts)),
    ((0, reservoir), (5, wallets), (9.5, recall)),
    ((0, commits), (4, decode), (8, yuma)),
)


def wipe(previous, current, idx):
    """Six disjoint horizontal crops. The moving plumb edge is opaque paper."""
    x = round(mix(-54, W + 54, smooth(idx + 1, 0, 7)))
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
    if j and offset < 6:
        old = Paper()
        cuts[j - 1][1](old, start - 1 / FPS)
        return wipe(old.render(), image, offset)
    return image


def path(i, poster=False):
    return OUT / (
        ("poster" if poster else "anim")
        + str(i + 1)
        + "_"
        + NAMES[i]
        + (".png" if poster else ".mp4")
    )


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
        "21",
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
    assert len(vs) == 1 and sum(
        s["codec_type"] == "audio" for s in data["streams"]
    ) == int(sound)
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


def print_still(i):
    """Poster plates reuse the animated instruments with their final values.

    Replace the time-dependent narration and counters with earlier evidence
    that a reader of the print edition would otherwise miss.
    """
    p = Paper()
    if i == 0:
        caliper(p, 11.9)
        p.box(0, 0, W, 307, P)
        p.text(86, 91, "SmolLM2-135M BF16", 59, INK, "a")
        p.text(1834, 91, "Base → SFT", 42, SUB, "m", "r")
        p.rule(86, 163, 1834, 163, INK, 2)
        p.text(86, 235, "全文件无损实测", 42, INK, "h")
        p.text(1834, 235, "Apache-2.0", 35, SUB, "m", "r")
        p.box(0, 846, W, H, P)
        for k, (x, lab, v) in enumerate(
            (
                (86, "单核编码", "320.3 MB/s"),
                (678, "单核解码", "289.5 MB/s"),
                (1272, "冷端解码器估算", "0.15%"),
            )
        ):
            p.text(x, 909, lab, 35, SUB, "h")
            p.text(x, 994, v, 48, INK, "b")
    elif i == 1:
        payouts(p, 13.9)
        p.box(0, 0, W, 252, P)
        p.box(86, 41, 1834, 200, BLACK)
        p.text(126, 120, "SHA-256", 44, BONE, "b")
        p.text(459, 120, "e149ceda…", 43, BONE, "m")
        p.text(844, 120, "→", 48, BONE, "m")
        p.text(977, 120, "a8184195…", 43, ERR, "b")
        p.text(1792, 120, "拒收", 47, ERR, "h", "r")
        p.box(0, 927, W, H, P)
        p.rule(86, 944, 1834, 944, RULE)
        p.text(86, 1009, "单轮过拟合", 36, SUB, "h")
        p.text(1834, 1009, "min(12%, 8%) = 8% < 10%", 40, INK, "m", "r")
    elif i == 2:
        reservoir(p, 4.88)
        p.box(0, 0, W, 252, P)
        p.text(86, 91, "拆钱包测试", 56, INK, "h")
        p.text(1834, 91, "10,000 TAO", 44, SUB, "b", "r")
        p.rule(86, 163, 1834, 163, INK, 2)
        p.box(65, 251, 1070, 927, P)
        p.box(0, 927, W, H, P)
        p.text(86, 281, "1 × 10,000 TAO", 40, SUB, "m")
        p.text(1001, 281, "100 × 100 TAO", 40, SUB, "m", "r")
        p.box(87, 370, 241, 524, STONE[3])
        for j in range(100):
            x, y = 820 + 18 * (j % 10), 358 + 18 * (j // 10)
            p.box(x, y, x + 14, y + 14, G)
        p.rule(277, 449, 787, 449, RULE, 2)
        p.box(360, 377, 710, 534, P)
        p.text(532, 403, "AI 总预算", 35, SUB, "h", "c")
        p.text(532, 483, "20.00%", 62, G, "b", "c")
        p.rule(86, 619, 1004, 619, RULE)
        p.text(86, 715, "预算偏差", 43, SUB, "h")
        p.text(86, 845, "0.000000%", 104, G, "b")
        p.box(1180, 338, 1850, 480, P)
        p.box(1198, 370, 1458, 480, G)
        p.box(1198, 317, 1458, 370, PALE)
        p.text(1510, 374, "单域专项", 35, G, "h")
        p.text(1510, 434, "≤20%", 49, G, "b")
        p.rule(86, 944, 1834, 944, RULE)
        p.text(86, 1009, "先按方向合计，再算预算", 39, INK, "h")
        p.text(1834, 1009, "每届最多调整 5 个百分点", 35, SUB, "c", "r")
    else:
        yuma(p, 12.95)
        p.box(0, 0, W, 252, P)
        p.text(86, 91, "Yuma 结算", 56, INK, "h")
        p.text(1834, 91, "NetUID 2  /  v502", 41, SUB, "b", "r")
        p.rule(86, 163, 1834, 163, INK, 2)
        p.box(0, 919, W, H, P)
        p.text(86, 1002, "权重提交   #235  /  #240", 37, SUB, "m")
        p.text(1834, 1002, "u16  [2436, 65535]", 37, SUB, "m", "r")
    return p.render()


def render_animation(i):
    target = path(i)
    staging = BUILD / target.name
    with encoder(staging) as ff:
        for n in range(FPS * LENGTHS[i]):
            picture = get_frame(i, n)
            ff.stdin.write(picture.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError(target)
    result = probe(staging, LENGTHS[i])
    staging.replace(target)
    print_still(i).save(path(i, True))
    print(result, flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--proof", action="store_true")
    ap.add_argument("--posters", action="store_true")
    ap.add_argument(
        "--only", type=int, nargs="+", choices=range(1, 5), default=[1, 2, 3, 4]
    )
    args = ap.parse_args()
    preflight()
    BUILD.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    ids = [j - 1 for j in args.only]
    if args.posters:
        for i in ids:
            print_still(i).save(path(i, True))
    elif args.proof:
        for i in ids:
            for n in range(0, LENGTHS[i] * 30, 15):
                get_frame(i, n).resize((768, 432)).save(
                    BUILD / f"proof{i + 1}-{n:03d}.png"
                )
    else:
        with ProcessPoolExecutor(max_workers=3) as pool:
            list(pool.map(render_animation, ids))


if __name__ == "__main__":
    main()
