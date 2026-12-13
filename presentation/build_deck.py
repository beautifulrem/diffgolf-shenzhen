"""Build the nine-slide Diffgolf Shenzhen talk, offline, from frozen evidence.

uv run --no-project --with python-pptx --with matplotlib --with pillow python -I build_deck.py

Requires assets/mvp_screenshot.png. Add --pdf to export PDF and 110 dpi previews.
No imports from the app, network access, or special PowerPoint extensions needed.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import tempfile
import warnings
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUTPUT = ROOT / "Diffgolf_Shenzhen_Deck.pptx"
CACHE = ROOT / ".build" / "mpl"
CACHE.mkdir(parents=True, exist_ok=True)
ASSETS.mkdir(exist_ok=True)
os.environ["MPLCONFIGDIR"] = str(CACHE)
os.environ["MPLBACKEND"] = "Agg"

import matplotlib as mpl
from fontTools.ttLib import TTFont
from matplotlib import font_manager as fm
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch, Rectangle
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

W, H, M = 13.333, 7.5, 0.48
WIDTH = W - 2 * M
FONT = "PingFang SC"
BG, CARD, TEXT = "#0B1220", "#131D31", "#F1F5F9"
CYAN, GREEN, YELLOW, RED = "#22D3EE", "#34D399", "#FBBF24", "#F87171"
MUTED, LINE, DEEP = "#B5C7DB", "#334761", "#0D303D"
LEFT, CENTER, RIGHT = PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.RIGHT
DPI = 300
mpl.rcParams["font.family"] = "sans-serif"
mpl.rcParams["font.sans-serif"] = ["PingFang SC", "Heiti TC", "STHeiti", "Arial Unicode MS"]
mpl.rcParams["axes.unicode_minus"] = False
mpl.rcParams["text.color"] = TEXT
warnings.filterwarnings("error", message="Glyph .* missing from font.*")

# FACTS.md §二.2, §二.3. Round only when formatting a displayed number.
FULL = (210_438_407, 192_228_748, 153_096_713, 140_702_329)
DAILY = (0.7183, 12.522, 32.850)
GAIN = f"{(1 - FULL[-1] / FULL[-2]):+.2%}"
QUOTE = (
    "「今天我们公开自己的最强基线，明天任何人或 AI Agent 都可以击败它；",
    "只有经未来复验多省下的字节，才值得获得奖励。」",
)
TIMES = [15, 25, 25, 25, 75, 20]
SHOT = ASSETS / "mvp_screenshot.png"
BAR = ASSETS / "chart_bf16_bars.png"
LOOP = ASSETS / "diagram_loop.png"
BURN = ASSETS / "chart_minerburned.png"
PROPOSAL = "docs/PROPOSAL.md"
FACTS = "docs/FACTS.md"


def get_faces():
    """Use the SC faces of the macOS collection, even when the first face is TC."""
    faces = [f for f in fm.fontManager.ttflist if f.name == FONT]
    if not faces:
        for p in Path("/System/Library/AssetsV2").glob("com_apple_MobileAsset_Font*/*/AssetData/PingFang.ttc"):
            fm.fontManager.addfont(str(p))
        faces = [f for f in fm.fontManager.ttflist if f.name == FONT]
    if not faces:
        raise RuntimeError("请先在 macOS 启用 PingFang SC，再生成演示稿。")
    return [min(faces, key=lambda f: abs(int(f.weight) - w)) for w in (400, 600)]


FACES = get_faces()


@lru_cache(None)
def metrics(bold):
    face = FACES[int(bold)]
    idx = getattr(face, "index", 0)
    ff = TTFont(face.fname, fontNumber=idx, lazy=True)
    chars = set(ff.getBestCmap() or {})
    ff.close()
    return ImageFont.truetype(face.fname, 100, index=idx), chars


def rgb(s):
    return RGBColor.from_string(s.lstrip("#"))


def tag(parent, name, **attrib):
    node = OxmlElement(name)
    node.attrib.update(attrib)
    parent.append(node)
    return node


def fig_area(w, h):
    fig = Figure(figsize=(w, h), dpi=DPI, facecolor="none")
    FigureCanvasAgg(fig)
    ax = fig.add_axes((0, 0, 1, 1), xlim=(0, w), ylim=(h, 0))
    ax.set_axis_off()
    return fig, ax


def label(ax, x, y, text, size=15, color=TEXT, bold=False, align="center"):
    return ax.text(
        x,
        y,
        text,
        ha=align,
        va="center",
        fontsize=size,
        color=color,
        weight="semibold" if bold else "normal",
        linespacing=1.38,
    )


def save_plot(fig, path, transparent=True):
    fig.canvas.draw()
    bounds = fig.bbox
    renderer = fig.canvas.get_renderer()
    boxes = []
    for ax in fig.axes:
        for artist in ax.texts:
            box = artist.get_window_extent(renderer)
            if box.x0 < -1 or box.x1 > bounds.width + 1 or box.y0 < -1 or box.y1 > bounds.height + 1:
                raise ValueError(f"{path.name} 超界 {artist.get_text()}")
            for b, name in boxes:
                if box.overlaps(b):
                    raise ValueError(f"{path.name} 标签相交 {name} / {artist.get_text()}")
            boxes.append((box, artist.get_text()))
    fig.savefig(path, dpi=DPI, transparent=transparent, facecolor="none" if transparent else CARD)
    fig.clear()


def draw_bars():
    # No truncated axes. In both exhibits each bar begins at the same zero.
    fig, ax = fig_area(7.80, 3.60)
    for y in (0, 100, 200):
        y0 = 3.05 - y * 0.012
        ax.plot([0.55, 7.77], [y0, y0], color=LINE, lw=1 if y == 0 else 0.7, zorder=0)
        label(ax, 0.42, y0, str(y), 13, MUTED, align="right")
    methods = ("zstd -3", "bp_full", "BitX", "ULP-ZigZag")
    colors = ("#527096", "#7691B1", CYAN, GREEN)
    for i, (method, amount, col) in enumerate(zip(methods, FULL, colors, strict=True)):
        x, val = 1.45 + i * 1.79, amount / 1e6
        h = val * 0.012
        ax.add_patch(Rectangle((x - 0.52, 3.05 - h), 1.04, h, fc=col))
        label(ax, x, 2.82 - h, f"{val:.1f}", 19.5, col if i >= 2 else TEXT, True)
        label(ax, x, 3.34, method, 14.5, TEXT, i >= 2)
    label(ax, 6.82, 2.17, GAIN, 14.5, BG, True)
    save_plot(fig, BAR)

    fig, ax = fig_area(5.5, 1.67)
    for i, (sn, val, col) in enumerate(zip(("SN1", "SN56", "SN114"), DAILY, (RED, CYAN, GREEN), strict=True)):
        x, ht = 0.98 + 1.77 * i, 0.96 * val / max(DAILY)
        ax.add_patch(Rectangle((x - 0.50, 1.32 - ht), 1.0, ht, fc=col))
        label(ax, x, 1.14 - ht, f"{val:.2f}", 15.5, col, True)
        label(ax, x, 1.52, sn, 13.5, TEXT, True)
    ax.plot([0.06, 5.44], [1.32, 1.32], color=MUTED, lw=0.6)
    save_plot(fig, BURN)


def draw_loop():
    """Five off-chain decisions, one settlement stage and a next-round return."""
    fig, ax = fig_area(12.36, 4.33)
    ax.add_patch(Rectangle((0, 0), 12.36, 2.51, fc=CARD))
    ax.add_patch(Rectangle((0, 2.51), 12.36, 1.82, fc="#0B2731"))
    ax.plot([0.01, 12.35], [2.51, 2.51], lw=1.3, color=MUTED, dashes=(5, 5))
    label(ax, 0.25, 0.30, "链下统一规则与复算", 18.5, CYAN, True, "left")
    label(ax, 12.10, 0.30, "70% 基础探索地板  /  ≤30% 需求专项", 17, CYAN, True, "right")

    def arrow(a, b, color):
        ax.add_patch(
            FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=15, lw=1.6, color=color, shrinkA=0, shrinkB=0)
        )

    steps = [
        ("需求分配", "读已确认的快照\n冻结下届预算"),
        ("盲测规则", "先锁定抽样规则\n再等新版本发布"),
        ("矿工提交", "Miner / AI Agent\n封存开源代码"),
        ("验证者复算", "盲抽 24 个家族\n逐字节验 SHA-256"),
        ("建议权重", "S7+M12+M3\n按跨届增量计分"),
    ]
    xs = [1.32 + 2.43 * i for i in range(5)]
    for i, (x, (title, sub)) in enumerate(zip(xs, steps, strict=True)):
        label(ax, x, 0.91, f"0{i + 1}", 19, CYAN, True)
        if i:
            arrow((xs[i - 1] + 0.36, 0.91), (x - 0.36, 0.91), "#6998B6")
        label(ax, x, 1.36, title, 17, TEXT, True)
        label(ax, x, 1.96, sub, 14, MUTED)
    label(ax, 0.25, 2.87, "Bittensor Subtensor v502 链上结算", 18, GREEN, True, "left")
    label(ax, 12.10, 2.87, "06    双机制防 MinerBurned 死锁", 17, GREEN, True, "right")
    for x, t, sub in [
        (2.25, "专项空缺时回拨基础盘", "下一届据新快照重新分配"),
        (6.18, "Yuma3 裁剪权重", "基础与专项由两套机制结算"),
        (10.08, "验证者提交权重", "CRv4 先承诺，再揭示"),
    ]:
        label(ax, x, 3.48, t, 16.5, TEXT, True)
        label(ax, x, 3.94, sub, 14, MUTED)
    arrow((8.42, 3.54), (7.84, 3.54), GREEN)
    arrow((4.52, 3.54), (3.94, 3.54), GREEN)
    # Return and entry run on the outside rails, clear of headings and labels.
    ax.plot([11.41, 12.23, 12.23], [0.91, 0.91, 2.33], color=GREEN, lw=1.6)
    arrow((12.23, 2.33), (12.23, 2.71), GREEN)
    ax.plot([0.94, 0.11, 0.11], [3.48, 3.48, 0.91], color=CYAN, lw=1.6)
    arrow((0.11, 0.91), (0.96, 0.91), CYAN)
    save_plot(fig, LOOP)


# Native PowerPoint typography. In a line, each span is (text, pt, color, bold, baseline).
# Subscripts in the formula remain individually editable PowerPoint runs.
def s(t, pt=16, c=TEXT, bold=False, base=0):
    return (t, pt, c, bold, base)


def typeset(par, spans, align=LEFT, before=0, max_w=None):
    par.alignment = align
    par.space_before = Pt(before)
    par.space_after = Pt(0)
    par.line_spacing = 1.0
    props = par._p.get_or_add_pPr()
    props.set("marL", "0")
    props.set("indent", "0")
    tag(props, "a:buNone")
    length = 0
    for txt, pt, c, bold, baseline in spans:
        pf, chars = metrics(bold)
        missing = {ch for ch in txt if ord(ch) not in chars}
        if missing:
            raise ValueError(f"PingFang SC 缺字 {missing} in {txt}")
        length += pf.getlength(txt) * pt / 100
        run = par.add_run()
        run.text = txt
        run.font.name = FONT
        run.font.size = Pt(pt)
        run.font.bold = bold
        run.font.color.rgb = rgb(c)
        pr = run._r.get_or_add_rPr()
        pr.set("lang", "zh-CN")
        pr.set("altLang", "en-US")
        if baseline:
            pr.set("baseline", str(baseline))
        for name in ["a:ea", "a:cs"]:
            tag(pr, name, typeface=FONT)
    if max_w and length > max_w * 72:
        raise ValueError(f"行宽需 {length / 72:.3f} 英寸，仅有 {max_w:.3f} 英寸。{par.text}")


def frame(tf, paragraphs, width, align=LEFT, gap=0, pad=0):
    tf.clear()
    tf.word_wrap = False
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_top = tf.margin_bottom = 0
    tf.margin_left = tf.margin_right = Inches(pad)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, spans in enumerate(paragraphs):
        p = tf.add_paragraph() if i else tf.paragraphs[0]
        typeset(p, spans, align, gap if i else 0, width - pad * 2)


def box(sl, name, x, y, w, h, content, *, align=LEFT, gap=0, pad=0, bg=None, border=None, shape=None):
    if shape is None:
        shape = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    else:
        shape.left, shape.top, shape.width, shape.height = map(Inches, (x, y, w, h))
    shape.name = name
    if bg:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(bg)
    else:
        shape.fill.background()
    if border:
        shape.line.color.rgb = rgb(border)
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    if content:
        frame(shape.text_frame, content, w, align, gap, pad)
        if name in ("Title", "Subtitle", "Panel heading"):
            assert not shape.text.rstrip().endswith(("。", "."))
    return shape


def line(sl, name, x, y, w, h, t, pt=16, color=TEXT, bold=False, **opts):
    return box(sl, name, x, y, w, h, [[s(t, pt, color, bold)]], **opts)


def pic(sl, path, x, y, w, h, alt):
    # Fit instead of cropping a non-16:9 screenshot supplied later.
    with Image.open(path) as im:
        scale = min(w / im.width, h / im.height)
        pw, ph = im.width * scale, im.height * scale
    sh = sl.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))
    sh.name = path.name
    sh._element.nvPicPr.cNvPr.set("descr", alt)
    return sh


def table(sl, name, x, y, cols, heights, rows, *, head=True, right=(), size=15, marks=None):
    """All cells are native, with explicit borders independent of Office themes."""
    shape = sl.shapes.add_table(len(rows), len(cols), Inches(x), Inches(y), Inches(sum(cols)), Inches(sum(heights)))
    shape.name = name
    tb = shape.table
    tb.first_row, tb.horz_banding, tb.vert_banding = head, False, False
    for j, w in enumerate(cols):
        tb.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        tb.rows[i].height = Inches(heights[i])
        ishead = head and i == 0
        for j, title in enumerate(row):
            cell = tb.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(DEEP if ishead else CARD)
            cell.margin_top = cell.margin_bottom = 0
            cell.margin_left = cell.margin_right = Inches(0.13)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.text_frame.word_wrap = False
            cell.text_frame.clear()
            color = MUTED if ishead else (marks or {}).get((i, j), TEXT)
            pt = max(13, size - 1) if ishead else size
            for k, txt in enumerate(title.split("\n")):
                p = cell.text_frame.add_paragraph() if k else cell.text_frame.paragraphs[0]
                typeset(
                    p,
                    [s(txt, pt, color, ishead or j == 0 or color != TEXT)],
                    RIGHT if j in right else LEFT,
                    0,
                    cols[j] - 0.26,
                )
            props = cell._tc.get_or_add_tcPr()
            for side in ("B", "T", "R", "L"):
                b = OxmlElement(f"a:ln{side}")
                b.set("w", "9000")
                if side == "B" and i < len(rows) - 1 or side == "T" and i > 0:
                    tag(tag(b, "a:solidFill"), "a:srgbClr", val=LINE[1:])
                else:
                    tag(b, "a:noFill")
                props.insert(0, b)
    return shape


def notes(sl, n, cues, sources):
    tf = sl.notes_slide.notes_text_frame
    tf.clear()
    if n <= 6:
        start = sum(TIMES[: n - 1])
        t = start + TIMES[n - 1]
        cues = [f"第 {n} 页用时 {TIMES[n - 1]} 秒（{start // 60}:{start % 60:02d}–{t // 60}:{t % 60:02d}）。", *cues]
    else:
        cues = ["仅在问答时使用，不计入主讲时间。", *cues]
    for idx, (kind, lines) in enumerate([("讲解", cues), ("来源", sources)]):
        if idx:
            tf.add_paragraph()
            tf.add_paragraph()
        heading = tf.add_paragraph() if idx else tf.paragraphs[0]
        typeset(heading, [s(kind, 14, "#14213A", True)])
        for txt in lines:
            p = tf.add_paragraph()
            props = p._p.get_or_add_pPr()
            props.set("marL", str(Pt(17)))
            props.set("indent", str(Pt(-14)))
            tag(props, "a:buChar", char="•")
            r = p.add_run()
            r.text = txt
            r.font.size = Pt(12)
            r.font.name = FONT
            tag(r._r.get_or_add_rPr(), "a:ea", typeface=FONT)


def new_slide(prs, title="", sub="", appendix=""):
    sl = prs.slides.add_slide(prs.slide_layouts[5 if title else 0])
    sl.background.fill.solid()
    sl.background.fill.fore_color.rgb = rgb(BG)
    if title:
        w = WIDTH - (1.22 if appendix else 0)
        line(sl, "Title", M, 0.46, w, 0.59, title, 30, TEXT, True, shape=sl.shapes.title)
        if sub:
            line(sl, "Subtitle", M, 1.12, WIDTH, 0.39, sub, 16.5, MUTED)
        if appendix:
            line(sl, "备用页标识", W - M - 1.2, 0.56, 1.2, 0.36, f"备用 {appendix}", 16, CYAN, True, align=RIGHT)
    return sl


def cover(prs):
    sl = new_slide(prs)
    line(sl, "离线声明", M, 0.55, 3.42, 0.53, "完整离线 MVP + 开源可复算", 15.5, CYAN, True, bg=DEEP, align=CENTER)
    line(
        sl,
        "赛事",
        4.2,
        0.57,
        W - M - 4.2,
        0.46,
        "Track 1 Build a Subnet · 2026-12-13 深圳",
        16,
        MUTED,
        True,
        align=RIGHT,
    )
    box(
        sl,
        "Title",
        M,
        1.34,
        WIDTH,
        2.45,
        [[s("Diff", 136, CYAN, True), s("golf", 136, TEXT, True)]],
        shape=sl.shapes.title,
    )
    line(sl, "定位", M, 3.96, WIDTH, 0.71, "面向软件与 AI 模型的无损压缩算法发现子网", 34, TEXT, True)
    line(
        sl,
        "Subtitle",
        M,
        4.87,
        WIDTH,
        0.49,
        "开放协作 · 逐字节复验 · 有上限需求引导",
        21,
        MUTED,
        shape=sl.placeholders[1],
    )
    line(
        sl,
        "团队信息",
        M,
        6.22,
        4.73,
        0.73,
        "团队：Diffgolf  ·  成员：Beautifulremi",
        17,
        TEXT,
        True,
        bg=CARD,
        border=CYAN,
        align=CENTER,
    )
    line(
        sl,
        "赛事名称",
        5.42,
        6.34,
        W - M - 5.42,
        0.48,
        "Bittensor   /   Proof of Intelligence AI Ideathon",
        15.5,
        MUTED,
        True,
        align=RIGHT,
    )
    notes(
        sl,
        1,
        [
            "模型平台每次发布微调版本，都要让接收端一字节不差地恢复文件。我们让开发者和 AI Agent 公开竞争，找出下个版本还能省字节的算法。",
            "分镜全长 185 秒。若严格限时 180 秒，封面用 10 秒，其余页按原时长，保留完整 75 秒演示。",
        ],
        [f"{PROPOSAL}，引言和一句话定位。", f"{FACTS}，第一、三节。STORYBOARD.md，第 1 页及总时长。"],
    )


def problem(prs):
    sl = new_slide(
        prs,
        "密集微调让分块去重失效，无损增量仍能节省传输量",
        "假设模型平台要分发微调权重，接收端已有旧版，且必须逐字节还原新版",
    )
    kpis = [
        ("0 / 1,791", YELLOW, "Xet 代理命中，Pythia 固定分块 64 KiB"),
        (GAIN, GREEN, "SmolLM2 全文件较 BitX 再省 12.39 MB"),
        ("0.15%", CYAN, "冷端附带 200 KiB 解码器的体积占比"),
    ]
    for i, (val, col, desc) in enumerate(kpis):
        box(
            sl,
            f"实测指标 {i + 1}",
            M,
            1.82 + 1.52 * i,
            4.26,
            1.36,
            [[s(val, 30, col, True)], [s(desc, 14.5, TEXT)]],
            pad=0.19,
            gap=1.5,
            bg=CARD,
        )
    x = 5.03
    line(sl, "Panel heading", x, 1.80, 7.82, 0.4, "SmolLM2-135M BF16 Base→SFT，原件 269.1 MB", 17.5, TEXT, True)
    line(sl, "量纲", x, 2.26, 7.82, 0.33, "压缩后体积（MB）", 14, MUTED)
    pic(
        sl,
        BAR,
        x,
        2.59,
        7.80,
        3.60,
        "zstd -3 210.4 MB，bp_full 192.2 MB，BitX 153.1 MB，ULP-ZigZag 140.7 MB，较 BitX 再省 8.10%。",
    )
    line(
        sl, "技术归属", M, 6.58, 7.24, 0.40, "假设模型平台案例 · 公开披露 ULPack 先例并将最强基线开源", 14.5, CYAN, True
    )
    line(
        sl, "实测吞吐", 7.78, 6.58, W - M - 7.78, 0.40, "单核编码 320.3 MB/s，解码 289.5 MB/s", 14.5, TEXT, align=RIGHT
    )
    notes(
        sl,
        2,
        [
            "ZipLLM 覆盖 3,048 个完整微调模型。以分发这类模型的平台为假设客户，目前没有签约或回款。",
            "左上是 3 对 Pythia F16 检查点的固定分块代理测试，共 117.29 MB。Xet 实际采用内容定义分块，不能把代理结果当作线上命中率。",
            "右图是另一组实测。SmolLM2 全文件 269,060,689 B，四个结果分别为 210,438,407、192,228,748、153,096,713、140,702,329 B。均逐字节复原。",
            "有序整数差分与 ZigZag 已有 ULPack 先例。将本次最好实现纳入下一届公共强基线 A，鼓励所有人继续改进。",
        ],
        [
            f"{FACTS}，第二节第 2 项，4 对 safetensors 全文件实测。",
            f"{PROPOSAL}，§1.1。ULPack，arXiv:2610.14184。ZipLLM，NSDI 2026。",
        ],
    )


def mechanism(prs):
    sl = new_slide(
        prs,
        "需求决定研究方向，未来盲测决定奖励份额",
        "企业只能表达领域偏好。验证者在代码封存后抽取新版本，按连续两批都能复现的节省量计分",
    )
    pic(
        sl,
        LOOP,
        M,
        1.80,
        WIDTH,
        4.33,
        "链下统一规则与复算。70% 基础探索地板，≤30% 需求专项。先封存算法再抽题，S7+M12+M3 生成建议权重。Bittensor Subtensor v502 链上结算方案，双机制防 MinerBurned 死锁。",
    )
    box(
        sl,
        "N2 份额算例",
        M,
        6.35,
        WIDTH,
        0.63,
        [
            [
                s("N2 算例    ", 16, CYAN, True),
                s("两批都从 90,000 B 降至 89,150 B，新人获得科内建议份额 ", 16),
                s("45.52%", 22.5, GREEN, True),
                s("，实际 Alpha 另经链上结算。", 15, MUTED),
            ]
        ],
    )
    notes(
        sl,
        3,
        [
            "图中链上结算为拟议的生产架构。现场为离线模拟，未部署 NetUID，也未连接钱包。先定规则，封存代码后再抽未来新题。",
            "S7 判断能否入库，要求逐字节还原，并在 24 题中至少 21 题比外部基线 A 净省 0.5%，另有分窗和首见家族门槛。M12 取相邻两批的低分，M3 对新纪录做跨届边际归因。",
            "A 每题 100,000 B，原作每题 90,000 B，后来者两批均为 89,150 B。1 − (89,150 / 90,000) 的 64 次幂给出 45.5189%。若只改进两科中的一科，全域建议份额为 22.7595%。",
            "权重先承诺后揭示，Yuma3 裁剪后结算。基础与专项分离，专项空缺时事前调回基础盘。机制调整限频 7,200 块。",
        ],
        [
            f"{PROPOSAL}，§2.1–2.3、§4.1、§6。",
            f"{FACTS}，第二节第 3、4 项。RaoFoundation/subtensor@91ecc5cc1ee9，mechanism.rs、emission_weights.rs。",
        ],
    )


def risks(prs):
    sl = new_slide(
        prs,
        "如何拦住虚假得分，防止专项预算被操纵？",
        "验证者逐字节验收，按新纪录分配增量。需求方只能影响下一届的领域预算",
    )
    cw = (WIDTH - 0.24) / 2
    x0, x1 = M + 0.24, M + cw + 0.48
    # These two native panels deliberately contain their respective text and chart.
    for x, name in [(M, "得分攻击"), (M + cw + 0.24, "需求操纵与结算风险")]:
        box(sl, name, x, 1.76, cw, 4.54, None, bg=CARD)
    available = cw - 0.48
    line(sl, "Panel heading", x0, 1.94, available, 0.44, "1-bit 静默篡改、抄袭与跨期过拟合", 18.5, TEXT, True)
    for i, (value, desc, why, c) in enumerate(
        [
            ("0.00%", "篡改后的整科得分", "只改 1 bit，长度仍相同。SHA-256 不符即清零。", RED),
            ("0%", "复制旧纪录的新增收益", "M3 只奖励更低的交付字节数，平手不增收。", YELLOW),
            ("8%", "M12 采用两批中较低的净省率", "第一批省 12%，第二批降至 8%，未超越 10% 旧纪录。", CYAN),
        ]
    ):
        y = 2.66 + 1.18 * i
        box(
            sl,
            f"得分防线 {i + 1}",
            x0,
            y,
            available,
            0.49,
            [[s(value, 22.5, c, True), s("    " + desc, 16, TEXT, True)]],
        )
        line(sl, f"裁决理由 {i + 1}", x0, y + 0.55, available, 0.35, why, 14, MUTED)
    line(sl, "Panel heading", x1, 1.94, available, 0.44, "拆钱包操纵方向与 MinerBurned 死锁", 18.5, TEXT, True)
    box(
        sl,
        "拆分误差",
        x1,
        2.59,
        available,
        0.47,
        [[s("0.0000", 22.5, GREEN, True), s("    1 个钱包拆成 100 个的预算差值", 15, TEXT, True)]],
    )
    line(sl, "需求限制", x1, 3.11, available, 0.35, "先聚合再计算饱和度，每届最多调整 5 个百分点。", 14, MUTED)
    line(
        sl,
        "Panel heading",
        x1,
        3.62,
        available,
        0.35,
        "主网块 9,711,091 只读实测，TAO 日入池量（TAO/日）",
        14,
        TEXT,
        True,
    )
    pic(sl, BURN, x1, 4.00, available, 1.67, "每日日入池量。SN1 0.72、SN56 12.52、SN114 32.85 TAO/日。")
    line(
        sl, "双机制防护", x1, 5.77, available, 0.35, "双机制将空缺专项拨回基础盘，避免长期投给 Owner。", 14, GREEN, True
    )
    box(
        sl,
        "反例与补救",
        M,
        6.52,
        WIDTH,
        0.44,
        [
            [
                s("已知反例    ", 16, YELLOW, True),
                s("持续共因试探可获 40.6%，互补变体可获 63.9%。仍需注册成本与代码消融审计。", 15.5, TEXT),
            ]
        ],
    )
    notes(
        sl,
        4,
        [
            "演示中篡改后的流能解码，长度也相同。仅检查解码是否成功会漏掉这一位差异。S7 对完整结果做长度、逐字节和哈希复核。",
            "钱包拆分前后的支持总量相同。这条规则仍无法防止大户把单域专项推至上限。",
            "图示为同一块的日化入池量，不能据此单独推断因果。SN1 的 MinerBurned 为 52.20%，SN56 和 SN114 均为 0.00%。SN114 另有 19% 固定 burn 槽。",
            "主网机制中，将空缺份额长期指向 Owner 关联热钥可能触发高 MinerBurned。拟用双机制回拨与 burn + recycle ≤ 33% 的固定槽规避。",
            "反例分别为 256 份持续共因试探模拟获 40.62%，4 份负相关互补变体解析获 63.93%。这里的百分比是可攫取份额，不能解读为攻击概率。",
        ],
        [
            f"{FACTS}，第二节第 3、4 项。主网块 9,711,091，SubnetTaoInEmission。",
            f"{PROPOSAL}，§2.1–2.4。subtensor@91ecc5cc1ee9，subnet_emissions.rs 第 354–508 行。",
        ],
    )


def demo(prs):
    sl = new_slide(prs, "3 名矿工提交补丁，2 名验证者逐字节复算")
    col = (WIDTH - 0.36) / 3
    for i, (name, detail, clr) in enumerate(
        [
            ("Miner 开源交付", "提交锁定版本的编解码器和补丁", CYAN),
            ("Validator 逐字节复算", "还原文件，核验哈希，测解码吞吐", GREEN),
            ("3 项硬指标", "完整字节 / SHA-256 100% / 解码 MB/s", YELLOW),
        ]
    ):
        box(
            sl,
            f"分工与指标 {i + 1}",
            M + i * (col + 0.18),
            1.27,
            col,
            1.03,
            [[s(name, 17.5, clr, True)], [s(detail, 14, TEXT)]],
            pad=0.15,
            gap=4,
            bg=CARD,
        )
    pic(
        sl,
        SHOT,
        M,
        2.51,
        8.0,
        4.50,
        "离线 MVP 实图。7 路 EXACT，最优交付 308,502 B。验证者 A、B 摘要一致。1-bit 静默篡改遭拒，得分 0.00%。",
    )
    x = 8.87
    w = W - M - x
    line(sl, "Panel heading", x, 2.59, w, 0.49, "75 秒真机演示", 22, TEXT, True)
    for i, (t, desc) in enumerate(
        [
            ("压缩 BF16，翻转 1 bit", "查看哈希不一致时的拒收结果"),
            ("切换 M3 经典算例", "新人建议份额 45.52%，抄袭增收 0%"),
            ("拖动需求滑块，拆分钱包", "专项不超过 30%，拆分不改变预算"),
        ]
    ):
        y = 3.33 + 0.95 * i
        box(sl, f"演示步骤 {i + 1}", x, y, w, 0.38, [[s(f"0{i + 1}   ", 15.5, CYAN, True), s(t, 16.5, TEXT, True)]])
        line(sl, f"步骤 {i + 1} 结果", x, y + 0.42, w, 0.33, desc, 14.5, MUTED)
    box(
        sl,
        "演示边界",
        x,
        6.29,
        w,
        0.66,
        [[s("100% 离线，真实字节编解码", 15, GREEN, True)], [s("本地模拟裁决与权重，未连接钱包", 14.5, MUTED)]],
        gap=2,
    )
    notes(
        sl,
        5,
        [
            "切换到本地浏览器。前 30 秒运行 BF16 第 0 层，展示两位验证者的判定，再翻转 1 bit。预装解码器时完整交付量为载荷加 137 B 头。",
            "接着 20 秒切到独立的 N2 手算场景，比较新人 45.52% 与平手 0%。两者是科内建议份额，与上一步单个样本的即时压缩率口径不同。",
            "最后 25 秒用需求滑块展示基础探索保底和拆分钱包差值。全部为本地演示，无真实钱包、网络部署或实际支付。",
            "两次本地重跑均得到 BitX 324,836 B、ULP-ZigZag 308,365 B 载荷。篡改第 524,670 号字节的最低位后，载荷 308,369 B。原件与篡改件的 SHA-256 分别以 e149ceda、a8184195 开头。",
        ],
        [
            f"{FACTS}，第二节第 2、4 项及第三节。{PROPOSAL}，§3–4。",
            "离线实测画面来自 assets/mvp_screenshot.png。",
            "data/ai_bf16_train_{old,new}.safetensors。core/codecs.py，run_challenge_suite 与 demonstrate_corrupted_patch_rejection。demo/server.py，api_challenge。",
        ],
    )


def business(prs):
    sl = new_slide(
        prs,
        "从开源基线起步，按客户核验的净节省分成",
        "计划与模型平台、云存储团队试点。只有持续改进和客户复购能覆盖成本，才启动生产子网",
    )
    line(sl, "Panel heading", M, 1.80, 5.99, 0.41, "源码核验与任务差异", 18.5, CYAN, True)
    table(
        sl,
        "源码对照表",
        M,
        2.37,
        [2.01, 3.96],
        [0.73] * 3,
        [
            ["Apex  SN1", "ONNX 预测静态维基文本的下一字节"],
            ["Gradients  SN56", "有损模型量化，按损失评估"],
            ["Diffgolf", "版本增量压缩，逐字节无损还原"],
        ],
        head=False,
        size=15,
        marks={(2, 0): GREEN, (2, 1): GREEN},
    )
    x, w = 6.93, W - M - 6.93
    line(sl, "Panel heading", x, 1.80, w, 0.41, "三阶段计划", 18.5, CYAN, True)
    for i, (time, task) in enumerate(
        [
            ("0–3 个月", "开源强基线，验证能否再省 3%"),
            ("3–9 个月", "与客户试点，按核验净节省分成"),
            ("9–18 个月", "条件满足后上线生产双机制子网"),
        ]
    ):
        y = 2.37 + 0.73 * i
        line(sl, f"阶段 {i + 1}", x, y, 0.55, 0.73, f"P{i + 1}", 18, CYAN, True)
        line(sl, f"计划周期 {i + 1}", x + 0.63, y, 1.27, 0.73, time, 14, MUTED, True)
        line(sl, f"目标 {i + 1}", x + 2.00, y, w - 2, 0.73, task, 15.5, TEXT, True)
    items = [
        ("赛前冻结", "N2 与 1,641 对软件实测"),
        ("赛前调研", "模型全文件与主网审计"),
        ("深圳现场", "离线 MVP 与本地链 30 笔闭环"),
    ]
    for i, (phase, work) in enumerate(items):
        width = WIDTH / 3
        box(
            sl,
            f"溯源 {i + 1}",
            M + i * width,
            4.94,
            width,
            0.67,
            [[s(phase + "   ", 14.5, CYAN if i < 2 else GREEN, True), s(work, 14.5, TEXT, True)]],
            bg=CARD,
            align=CENTER,
        )
    box(sl, "收尾承诺", M, 5.92, WIDTH, 1.07, [[s(QUOTE[0], 20, TEXT, True)], [s(QUOTE[1], 21.5, GREEN, True)]], gap=4)
    notes(
        sl,
        6,
        [
            "Apex 做静态文本的下一字节预测，Gradients 做有损量化。Diffgolf 面向保有旧版本、又必须完整还原新版本的分发方。",
            "分成是商业假设。目前没有签约客户或回款。先证实新算法能持续击败开源强基线，再谈试点。",
            "赛前冻结的是 N2 和历史软件样本，赛前强化研究包括模型全文件和主网审计。深圳现场新增需求调节、离线双验证者 MVP，以及在官方 Subtensor Localnet 上 30 笔真实链上交易的端到端 Yuma 闭环（NetUID 2：ULP 96.4% / BitX 3.6% / 1-bit 篡改 0.0%）。",
            "".join(QUOTE),
        ],
        [
            f"{FACTS}，第一节和第二节第 3 项。{PROPOSAL}，§5.1–5.2。",
            "macrocosm-os/apex-competition-wiki-compression-public@221795da1c91，spec.yaml 第 23–33 行。",
            "gradients-ai/G.O.D@aa1d06259af6，docs/miner_compression.md。",
        ],
    )


def history(prs):
    sl = new_slide(
        prs,
        "N2 历史回放中，公开工具让交付量减少 80.39%",
        "共实测 1,641 对软件更新（968 对 wheel、673 对 deb）。下表仅统计后两季，接收端已有旧件和解码器",
        "A",
    )
    before, after = 190_167_996, 37_300_528
    saving = after / 1e6 * 0.03 * 1000 * 0.03
    table(
        sl,
        "后两季按格式比较交付量",
        M,
        1.86,
        [1.96, 4.51, 2.15, 2.10, WIDTH - 10.72],
        [0.53, 0.66, 0.66, 0.70],
        [
            ["后两季样本", "新增的公开工具", "原组合", "新组合", "降幅"],
            ["wheel  700 对", "Google Archive Patcher + zstd", "87.39 MB", "27.80 MB", "68.20%"],
            ["deb  446 对", "debdelta", "102.77 MB", "9.50 MB", "90.75%"],
            [
                "合计  1,146 对",
                "每科固定两路，可回退到原件",
                f"{before / 1e6:.2f} MB",
                f"{after / 1e6:.2f} MB",
                f"{1 - after / before:.2%}",
            ],
        ],
        right=(2, 3, 4),
        size=15.5,
        marks={(3, j): GREEN for j in range(5)},
    )
    box(
        sl,
        "技术归属",
        M,
        4.62,
        WIDTH,
        0.48,
        [
            [
                s("技术归属    ", 16, CYAN, True),
                s("降幅来自现成公开工具，Diffgolf 未发明这些算法。改为每科七路全试，也只再省 913 B。", 15.5),
            ]
        ],
    )
    cw = (WIDTH - 0.24) / 2
    box(
        sl,
        "小包经济边界",
        M,
        5.37,
        cw,
        1.62,
        [
            [s(f"${saving:.2f}", 25, YELLOW, True), s("    千台设备再省 3% 的总价值", 16, TEXT, True)],
            [s("假设每台下载全部 1,146 包，按 $0.03/MB 估算。", 14.5, MUTED)],
            [s("这笔潜在节省尚未扣除维护成本。", 14.5, MUTED)],
        ],
        bg=CARD,
        pad=0.22,
        gap=3,
    )
    box(
        sl,
        "补丁确定性边界",
        M + cw + 0.24,
        5.37,
        cw,
        1.62,
        [
            [s("367 / 673", 25, YELLOW, True), s("    对 debdelta 补丁摘要不同", 16, TEXT, True)],
            [s("全部样本两次都准确还原，但补丁耗时字段不同。", 14.5, MUTED)],
            [s("原始补丁尚未通过确定性认证。", 14.5, MUTED)],
        ],
        bg=CARD,
        pad=0.22,
        gap=3,
    )
    notes(
        sl,
        7,
        [
            "先区分累计样本与回放样本。第一季选定每科两种工具，后两季保留原件回退。工具集合是事后扩充的，不能当作未来盲测。",
            "wheel 使用 zstd 差分与 Google Archive Patcher 加 zstd，deb 使用 HDiffPatch 与 debdelta。降幅归功于这些公开工具，不能计作子网新贡献。",
            "总量按原始字节加总后取整。37.300528 MB × 3% × 1,000 × 每 MB 0.03 美元，约为 33.57 美元。这只是情景估算，没有客户回款。",
            "在兼容临时文件系统上，673 对均可准确恢复两次。仅屏蔽 DeltaTime 耗时字段后摘要才全部一致。还原正确和补丁生成确定性需要分开核验。",
        ],
        [
            f"{FACTS}，第二节第 1 项。",
            "Diffgolf/studies/wheel/specialists.md，分格式对照表和 D6 复验。Diffgolf/decision.md，第 4 个经济算例。",
        ],
    )


def demand(prs):
    sl = new_slide(
        prs,
        "基础探索保留 70%，需求专项最多占 30%",
        "基础份额为 deb 25%、wheel 25%、AI 权重 10%、通用探索 10%。专项按领域分配，余额回流通用探索",
        "B",
    )
    x = 6.77
    w = W - M - x
    line(sl, "Panel heading", M, 1.81, 6.10, 0.41, "先汇总各钱包的支持量，再计算饱和度", 18, CYAN, True)
    line(sl, "Panel heading", x, 1.81, w, 0.41, "企业影响研究方向的五条路径", 18, CYAN, True)

    def formula(label, text):
        # PowerPoint reduces the size of runs with a negative baseline.
        spans = [s(label + "    ", 15, MUTED, True)]
        for i, token in enumerate(re.split(r"_([a-zτ,]+)", text)):
            if token:
                spans.append(s(token, 18, TEXT, True, -23000 if i % 2 else 0))
        return spans

    box(
        sl,
        "专项计算公式",
        M,
        2.41,
        6.03,
        1.83,
        [
            formula("领域支持量", "S_d = (1/L) Σ_τ Σ_u E_u(τ) α_u,d(τ)"),
            formula("单域申请额", "r_d = 0.20 × S_d / (K + S_d)"),
            formula("专项目标值", "a_d = 0.30 × r_d / max(0.30, Σ_j r_j)"),
        ],
        pad=0.20,
        gap=8,
        bg=CARD,
    )
    for i, txt in enumerate(
        [
            "L 个快照内，按签名偏好 α 汇总有效质押 E。",
            "半饱和点 K = 10,000 TAO，单域专项上限 20%。",
            "专项调整限幅为 ±5 pp/届，下届生效，届内冻结。",
            "新题家族数 < 24 时延后评测，不复制凑数。",
        ]
    ):
        line(sl, f"分配规则 {i + 1}", M, 4.39 + 0.43 * i, 6.06, 0.39, txt, 15, TEXT)
    table(
        sl,
        "五条需求路径",
        x,
        2.41,
        [2.58, w - 2.58],
        [0.51] + [0.63] * 5,
        [
            ["路径", "取舍与用途"],
            ["委托专职验证者", "与共识权重耦合，易受操纵"],
            ["Owner 调配多机制", "仅执行配比，避免单方定向"],
            ["质押快照与签名偏好", "首选，链下按统一公式复算"],
            ["专项悬赏或采购分成", "补充试点收入，需另做复验"],
            ["治理多签与双机制", "长期方案，多签执行公开配比"],
        ],
        size=14.5,
        marks={(3, 0): GREEN, (3, 1): GREEN},
    )
    box(
        sl,
        "拆分测试与质押边界",
        M,
        6.30,
        WIDTH,
        0.73,
        [
            [
                s("拆分检验    ", 15, GREEN, True),
                s("同一笔支持量由 1 个钱包拆成 100 个，预算差为 ", 15),
                s("0.000000", 16, GREEN, True),
                s("。大户仍可把单域专项推至上限。", 15),
            ],
            [
                s("质押耦合    ", 15, YELLOW, True),
                s("拟核验最终确认块的 AlphaV2 状态根证明与冷钥签名。质押仍影响共识，链上不自动授予研发投票权。", 14.5),
            ],
        ],
        gap=4,
    )
    notes(
        sl,
        8,
        [
            "在 L 个最终确认快照上，对每个钱包 u 的有效质押 E 与领域 d 的偏好 α 相乘，再跨钱包求和、按时间平均。每个钱包的偏好之和不超过 1。",
            "r 是各领域的原始申请份额。总申请超过 30% 时，按比例缩至 30%，得到目标 a。相对上届限幅后若仍超额，只等比缩减正增量。通用探索承接未用额度。",
            "仅 AI 获支持时，零支持、达到 K、趋于无穷大，对应的稳态总份额为 10%、20%、30%。专项最多占 20%，另有 10% 基础份额。",
            "生产方案需按最终确认块 H 的状态根核验 AlphaV2、TotalHotkeySharesV2 和 TotalHotkeyAlpha，再验证冷钥签名。质押与验证者共识权重仍有耦合。MVP 仅离线模拟。",
            "可退回 N2 的 deb 与 wheel 各 50%。题源不足 24 个家族就延后，额外探索名额用 Hamilton 最大余数法分配。",
        ],
        [
            f"{PROPOSAL}，§2.2。{FACTS}，第二节第 3、4 项。",
            "core/demand.py，aggregate_time_averaged_support 与 allocate_demand_budgets。",
            "tests/test_core.py 与 tests/test_api.py（拆分钱包与步长限频回归验证）。",
        ],
    )


def search(prs):
    sl = new_slide(
        prs,
        "权重切片上能省字节，换到软件包就要分科评测",
        "仅在 SmolLM2 第 0 层做 12 步网格搜索，组合公开原子变换与压缩后端。此次实验没有用 LLM 从零发明算法",
        "C",
    )
    box(
        sl,
        "训练筛选",
        M,
        1.84,
        WIDTH,
        1.10,
        [
            [
                s("筛选条件    ", 16, CYAN, True),
                s("逐字节还原且 decode ≥ 80 MB/s，在达标组合中选交付量最小的一组。", 16),
            ],
            [
                s("第 9 步胜出    ", 16, GREEN, True),
                s("有序整数差分、ZigZag 与字节平面变换搭配 zlib-6，训练切片交付量为 307,460 B。", 15.5),
            ],
        ],
        pad=0.22,
        gap=6,
        bg=CARD,
    )
    rows = [["验证样本", "比较基线", "基线交付量", "测试交付量", "相对净省率"]]
    for name, base, b, a in [
        ("SmolLM2 未见第 15 层 BF16", "BitX + zstd-3", 298_237, 274_110),
        ("跨机构 Pythia-14m F16", "BitX + zstd-3", 162_797, 149_880),
        ("跨域反例  .whl 软件包", "ZIP 容器感知差分", 1_801, 8_028),
    ]:
        rows.append([name, base, f"{b:,} B", f"{a:,} B", f"{1 - a / b:+.2%}"])
    table(
        sl,
        "留出和跨域对照",
        M,
        3.25,
        [3.87, 2.75, 2.02, 2.02, WIDTH - 10.66],
        [0.51] + [0.69] * 3,
        rows,
        right=(2, 3, 4),
        size=15.5,
        marks={(1, 4): GREEN, (2, 4): GREEN, (3, 4): RED},
    )
    line(
        sl,
        "计量口径",
        M,
        5.97,
        WIDTH,
        0.35,
        "交付量均含 137 B 协议头。前两行复用训练选出的组合，最后一行单独比较裸字节差分与 ZIP 容器感知差分。",
        14.5,
        MUTED,
    )
    box(
        sl,
        "负迁移解释",
        M,
        6.49,
        WIDTH,
        0.50,
        [
            [
                s("负迁移    ", 16, RED, True),
                s("忽略 ZIP 结构后多传了 6,227 B。每个领域都应以本领域的强基线检验收益。", 16, TEXT, True),
            ]
        ],
    )
    notes(
        sl,
        9,
        [
            "只用第 0 层选择策略，随后锁定组合。第 2 步 zstd-3 交付 414,783 B，第 5 步 BitX 搭配 zlib-6 为 321,355 B，第 9 步降到 307,460 B。解码耗时随机器负载变化。",
            "第 5 页展示固定后端的七路对照，308,502 B 对应 zstd-3。这里另做 12 步搜索，允许改用 zlib-6，且速度门槛仅用于训练筛选。",
            "未见层和跨机构测试分别用 SmolLM2 第 15 层及 EleutherAI Pythia-14m step130000→140000（间隔 10k 步）切片。这是切片结果，不能外推到全部模型。",
            "软件包用独立反例检验跨域风险。裸字节差分载荷 7,891 B，容器感知载荷 1,664 B。各加 137 B 后，净省率为 1 减去 8,028 除以 1,801，得到负 345.75%。",
        ],
        [
            f"{FACTS}，第二节第 2 项，深圳离线 MVP 样例。",
            "core/strategy_search.py，SEARCH_GRID 与 run_controlled_strategy_search。data/ 下四组离线样本。",
        ],
    )


def export_pdf():
    build = ROOT / ".build"
    soffice = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/bin/override/soffice"
    env = dict(os.environ, FONTCONFIG_FILE=str(build / "fonts.conf"))
    renders = build / "final_renders"
    renders.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=build) as temp:
        work = Path(temp)
        pdf_filter = 'pdf:impress_pdf_Export:{"UseLosslessCompression":{"type":"boolean","value":"true"}}'
        subprocess.run(
            [
                str(soffice),
                f"-env:UserInstallation={(work / 'lo').as_uri()}",
                "--headless",
                "--convert-to",
                pdf_filter,
                "--outdir",
                temp,
                str(OUTPUT),
            ],
            check=True,
            env=env,
        )
        pdf = work / OUTPUT.with_suffix(".pdf").name
        subprocess.run(["pdftoppm", "-r", "110", "-png", str(pdf), str(work / "slide")], check=True, env=env)
        images = sorted(work.glob("slide-*.png"))
        if len(images) != 9:
            raise ValueError("PDF 页数不等于 9")
        for img in images:
            img.replace(renders / img.name)
        pdf.replace(OUTPUT.with_suffix(".pdf"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="同时生成 PDF 与 110 dpi 逐页预览")
    args = parser.parse_args()
    if not SHOT.is_file():
        raise FileNotFoundError(SHOT)
    draw_bars()
    draw_loop()
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    prs.core_properties.title = "Diffgolf 深圳路演"
    prs.core_properties.author = "Diffgolf"
    for render in (cover, problem, mechanism, risks, demo, business, history, demand, search):
        render(prs)
    with tempfile.TemporaryDirectory(dir=CACHE.parent) as temp:
        candidate = Path(temp) / OUTPUT.name
        prs.save(str(candidate))
        saved = Presentation(str(candidate))
        assert len(saved.slides) == 9
        for sl in saved.slides:
            assert "来源" in sl.notes_slide.notes_text_frame.text
            for sh in sl.shapes:
                assert (
                    0 <= sh.left <= prs.slide_width - sh.width + 2 and 0 <= sh.top <= prs.slide_height - sh.height + 2
                ), sh.name
        (shot,) = [sh for sh in saved.slides[4].shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE]
        assert shot.image.blob == SHOT.read_bytes()
        iw, ih = shot.image.size
        assert abs(shot.width / shot.height - iw / ih) < 1e-6
        assert not any((shot.crop_left, shot.crop_top, shot.crop_right, shot.crop_bottom))
        candidate.replace(OUTPUT)
    print(f"{OUTPUT.name}  {len(saved.slides)} 页  {OUTPUT.stat().st_size:,} B")
    if args.pdf:
        export_pdf()


if __name__ == "__main__":
    main()
