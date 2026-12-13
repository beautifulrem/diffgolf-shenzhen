"""Build the Shenzhen pitch in place, with videos and native speaker notes.

Run from the repository root after media/build_animations.py:
    uv run --no-project python presentation/build_deck.py --pdf
Needs python-pptx, Pillow, macOS fonts, LibreOffice and Poppler. Use --previews
to redirect the nine 1920 x 1080 renders. No network access required.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / ".build"
ANIM = ROOT.parent / "media/animations"
FILE = ROOT / "Diffgolf_Shenzhen_Deck.pptx"
FONTDIR = Path("/System/Library/Fonts")
PING = next(
    f
    for f in [
        FONTDIR / "PingFang.ttc",
        *Path("/System/Library/AssetsV2").glob(
            "com_apple_MobileAsset_Font*/*/AssetData/PingFang.ttc"
        ),
    ]
    if f.is_file()
)
NAMES = ("silo_caliper", "tamper_m3", "demand_pool", "localnet_yuma")
PF, AV, MN = "PingFang SC", "Avenir Next", "Menlo"
P = "F6F4EF"
WHITE = "FFFFFF"
PALE = "ECE9E1"
HAIR = "DDD9CE"
RULE = "B8B3A6"
INK = "121417"
SUB = "494E57"
QUIET = "787D86"
G = "0B6B52"
R = "C83226"
O = "A65E0A"
BLACK = "14171C"
BONE = "F2F0EA"
LIVE = "38C19A"
STONES = ("DFDCD3", "B8B4AA", "8C887E", "3A3E46")
CUE = "让全球开发者与 AI，竞速打造更省流量的无损压缩算法"
DURATIONS = (12, 25, 25, 23, 70, 25)
assert sum(DURATIONS) == 180
LOCAL = json.loads((ROOT.parent / "docs/localnet_e2e_evidence.json").read_text())
assert LOCAL["extrinsics_count"] == 30 and all(LOCAL["assertions"].values())
SOURCES = "docs/FACTS.md"
LOG = "docs/localnet_e2e_evidence.json"
NOTES = [
    (
        [
            "各位评委好，我是 Beautifulremi。Diffgolf 让全球开发者和 AI 一起比赛。谁能让模型和软件更新少传字节，还能原样还原，谁就拿奖。"
        ],
        [SOURCES + " §一、§二.2"],
    ),
    (
        [
            "点左侧动画。ZipLLM 统计了 3,048 个全参微调模型。每次更新，哪怕一块里只改了一个字节，整块也没法直接复用。我们测了三对 Pythia 检查点，一千七百九十一块里，一块都没命中。",
            "再看 SmolLM2 全文件。用有序浮点差分，比 BitX 又省了 8.1%。我们把这套办法公开，下一轮大家接着往下压。",
        ],
        [
            SOURCES
            + " §二.2。Pythia 使用固定 64 KiB 分块代理。SmolLM2 的 269,060,689 B 为完整 BF16 文件，200 KiB 冷端解码器为估算。",
            "ULPack，arXiv:2610.14184。ZipLLM，NSDI 2026。",
        ],
    ),
    (
        [
            "点动画。参赛者先把代码交上来，我们等新版本发布了再抽题。文件长度一样就能过关吗？看这里，只改一个比特，指纹就变了，得分归零。",
            "照搬老冠军也拿不到新增奖励。两轮取低分，只赢一轮不够。新人两轮都把九万字节压到八万九千一百五十，就能分到这一科的 45.52%。",
        ],
        [
            SOURCES
            + " §二.4。科内建议份额按 1 − (89,150 / 90,000)⁶⁴ 计算。最终发放由链上共识与市场结算决定。"
        ],
    ),
    (
        [
            "点动画。大厂愿意支持模型压缩，能把钱都引到这一科吗？基础研究至少留七成，专项最多三成。先按方向把钱加起来，拆一百个钱包也没用。",
            "如果新题凑不齐二十四组，下一次调配时就把专项退回基础盘。这样能避开把空缺权重打给所有者引起的罚没。",
        ],
        [
            SOURCES
            + " §二.3–4。主网块 9,711,091 的对照是同一时点的读数。每届最多变动 5 个百分点，链上调整间隔 7,200 块。"
        ],
    ),
    (
        [
            "前 13 秒播放动画。官方 Subtensor 本地链上，三十笔交易全部成功。Yuma 结算后，最强方案拿到 96.4% 的激励，篡改者和所有者都拿零。",
            "接下来 3 秒按 ⌘ Tab 切到浏览器。下面三步都在本机离线复算。",
            "接下来 20 秒，打开真机压缩，选 SmolLM2，点立即压缩并双节点验收。看两个节点的结果。这个补丁解压长度完全正确，指纹却对不上，所以它得零分。",
            "再用 17 秒，切到破纪录分红。先选破纪录示范，新人拿到 45.52%。再点抄袭旧代码，看新增份额回到零。",
            "最后 17 秒，切到方向与防绑架，拉高资金，再拆成一百个钱包。看这里，预算偏差是零。按 ⌘ Tab 回到演示稿。",
        ],
        [
            LOG
            + "。NetUID 2，v502。链上 UID 1 在 #235 和 #240 写入两套权重，#249 读回结算结果。双节点独立解码为离线复算演示。",
            "30 笔包括建网、注册、提交和权重写入。终局份额取自 post_yuma_metagraph。",
        ],
    ),
    (
        [
            "Apex 压静态文本，Gradients 做有损量化。我们做版本更新，要求每一个字节都还原。下一步先开源公测，再按节省的带宽费用分成试点，最后把双机制带上主网。",
            "今天我们公开最强基线。明天任何人或 AI 只要在未来数据上多省下字节，奖励就归你。谢谢大家！",
        ],
        [
            SOURCES + " §二.3。Apex 221795da1c91，Gradients aa1d06259af6。",
            LOG + "。路线为后续计划。",
        ],
    ),
    (
        [
            "1,641 对是累计样本，80.39% 只看后两季的 1,146 对。接收端已有旧文件和预装解码器，使用 Google Archive Patcher 配合 zstd 以及 debdelta。七路全试仅多省 913 B。",
            "673 对 deb 都能双次还原，其中 367 对补丁因耗时字段导致摘要不同。小包省下的带宽费有限，下一步重点测大模型分发。",
        ],
        [SOURCES + " §一、§二.1。按十进制 MB 与 GB 计费。"],
    ),
    (
        [
            "S7 要求每份还原完全一致，24 组至少 21 组达标。M12 取两批较低的节省率。M3 的 d 是相对老冠军的净降幅，只有 d 为正才分走份额。",
            "红队模拟里，256 份共因试探拿走 40.62%，四份互补变体拿走 63.93%。另一个实验让在位者逐题波动 3%，改为同题配对后，噪声收益从 50.74% 至 65.74% 降至零。前两种攻击还要靠代码去重、消融审计和注册成本处理。",
        ],
        [SOURCES + " §二.4。半饱和 K 为 10,000 TAO。配对打分以同题在位者为参照。"],
    ),
    (
        [
            "我们在十二组公开变换与压缩后端中筛选，解压至少每秒八十兆字节。锁定第九步的有序浮点差分加 zlib-6，测未见层与另一机构的检查点。",
            "软件包是独立对照。裸 zstd 差分与容器对齐方案都加上 137 字节协议头，交付量分别为 8,028 和 1,801 字节。负迁移说明文件结构会改变赢家。",
        ],
        [SOURCES + " §二.2。SmolLM2 层 15、Pythia-14m F16 和原创 MIT wheel 样例。"],
    ),
]


def color(s):
    return RGBColor.from_string(s)


def element(name, **attrs):
    e = OxmlElement(name)
    for k, v in attrs.items():
        e.set(k, str(v))
    return e


def rect(sl, x, y, w, h, c, name="Rule"):
    sh = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Pt(x), Pt(y), Pt(w), Pt(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color(c)
    sh.line.fill.background()
    sh.shadow.inherit = False
    for ref in sh._element.xpath("./p:style/a:effectRef"):
        ref.set("idx", "0")
    sh.name = name
    return sh


def mark(sl, x, y, size):
    # The six editable, solid vector elements are the 24-unit brand mark.
    a = size / 24
    for i, w in enumerate((16, 12, 8)):
        rect(sl, x, y + (3 + 7 * i) * a, w * a, 3 * a, INK, "Caliper • bytes")
    rect(sl, x + 19 * a, y, 2.5 * a, 23 * a, G, "Caliper • jaw")
    for j in (0, 21):
        rect(sl, x + 15 * a, y + j * a, 4 * a, 2 * a, G, "Caliper • tip")


def write_run(par, s, size, ink, family, bold=False, baseline=0):
    r = par.add_run()
    r.text = s
    r.font.name = family
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color(ink)
    props = r._r.get_or_add_rPr()
    props.set("lang", "zh-CN" if family == PF else "en-US")
    props.set("altLang", "zh-CN")
    if baseline:
        props.set("baseline", str(baseline))
    if family == PF and size >= 25:
        props.set("spc", str(round(-size * 1.7)))
    props.append(element("a:ea", typeface=PF))
    props.append(element("a:cs", typeface=family))
    return r


def fmt(frame, txt, size, ink=INK, family=PF, bold=False, align="l"):
    frame.clear()
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.word_wrap = False
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = frame.paragraphs[0]
    p.alignment = {"l": PP_ALIGN.LEFT, "r": PP_ALIGN.RIGHT, "c": PP_ALIGN.CENTER}[align]
    p.space_before = p.space_after = Pt(0)
    p.line_spacing = 1.0
    if isinstance(txt, str):
        write_run(p, txt, size, ink, family, bold)
    else:
        for run in txt:
            write_run(p, *run)
    return p


def txt(sl, x, cy, w, s, sz=15, c=INK, f=PF, b=False, a="l", role="Label"):
    h = sz * 1.42
    shape = sl.shapes.add_textbox(Pt(x), Pt(cy - h / 2), Pt(w), Pt(h))
    shape.name = role
    return fmt(shape.text_frame, s, sz, c, f, b, a)


def notes(sl, i):
    frame = sl.notes_slide.notes_text_frame
    frame.clear()
    cues, sources = NOTES[i]

    def timestamp(t):
        return f"{t // 60}:{t % 60:02d}"

    if i < 6:
        t = sum(DURATIONS[:i])
        timing = f"{timestamp(t)}–{timestamp(t + DURATIONS[i])}   /   {DURATIONS[i]} 秒"
    else:
        timing = "评委问答   /   " + "ABC"[i - 6]
    for j, (name, lines) in enumerate(((timing, cues), ("资料来源", sources))):
        if j:
            frame.add_paragraph()
            frame.add_paragraph()
        p = frame.add_paragraph() if j else frame.paragraphs[0]
        write_run(p, name, 13, INK, PF, True)
        for s in lines:
            p = frame.add_paragraph()
            p._p.get_or_add_pPr().append(element("a:buChar", char="•"))
            write_run(p, s, 12, SUB, PF)


def header(sl, i, title, meta):
    mark(sl, 35, 19, 20)
    txt(sl, 66, 29, 196, "Diffgolf", 16, INK, AV, True)
    txt(sl, 230, 29, 490, meta, 11.5, SUB, PF, False, "c")
    txt(
        sl,
        764,
        29,
        161,
        f"0{i + 1} / 06" if i < 6 else "BACKUP  " + "ABC"[i - 6],
        11.5,
        G,
        MN,
        True,
        "r",
    )
    rect(sl, 35, 49, 890, 0.65, RULE)
    txt(sl, 35, 85, 890, title, 28, INK, PF, True, role="Title")


def footer(sl, copy):
    rect(sl, 35, 484, 890, 0.55, RULE)
    txt(sl, 35, 508, 890, copy, 11, SUB, PF, role="Source")


def cover(sl):
    mark(sl, 35, 25, 23)
    txt(sl, 73, 37, 410, "Track 1 · Build a Subnet", 14, INK, AV, True)
    txt(sl, 658, 37, 267, "2026-12-13   深圳", 13, SUB, MN, False, "r")
    rect(sl, 35, 64, 890, 0.6, RULE)
    txt(sl, 32, 194, 445, "Diffgolf", 85, INK, AV, True, role="Title")
    txt(sl, 36, 285, 502, CUE, 18, INK, PF, True)
    txt(sl, 36, 329, 462, "开源提交 · 未来盲测 · 逐字节无损验收", 14, SUB)
    # Calibrated, editable cover figure. SmolLM2, zstd -3, bp_full, BitX, ULP.
    left, right = 552, 924
    rect(sl, left, 140, right - left, 1, INK)
    for j in range(76):
        rect(
            sl,
            left + j * (right - left) / 75,
            141,
            0.8 if j % 5 == 0 else 0.45,
            13 if j % 5 == 0 else 6,
            RULE,
        )
    rect(sl, left - 2, 139, 2, 262, INK, "Fixed jaw")
    values = (269.1, 210.4, 192.2, 153.1, 140.7)
    for j, val in enumerate(values):
        length = (right - left) * val / 269.1
        y = 186 + j * 48
        rect(sl, left, y - 16, length, 32, (*STONES, G)[j], "Measured bytes")
        txt(
            sl,
            left + 12,
            y,
            length - 18,
            f"{val:.1f} MB",
            15.5,
            INK if j < 3 else WHITE,
            MN,
            True,
        )
    x = left + (right - left) * values[-1] / 269.1
    rect(sl, x, 134, 2, 269, G, "Sliding jaw")
    rect(sl, x - 18, 130, 38, 30, G, "Vernier")
    for k in range(7):
        rect(sl, x - 13 + 4.5 * k, 135, 0.7, 15 if k == 3 else 9, WHITE)
    rect(sl, x - 11, 402, 13, 2, G)
    txt(sl, 551, 432, 373, "SmolLM2-135M BF16", 12, SUB, MN)
    rect(sl, 35, 464, 890, 0.6, RULE)
    txt(sl, 35, 501, 504, "团队：Diffgolf（Beautifulremi）", 14, INK, PF, True)
    txt(sl, 553, 501, 372, "SHA-256  逐字节一致", 13, G, MN, True, "r")


def movie(sl, i, print_mode):
    poster = ANIM / f"poster{i}_{NAMES[i - 1]}.png"
    video = ANIM / f"anim{i}_{NAMES[i - 1]}.mp4"
    bounds = (Pt(22), Pt(118), Pt(624), Pt(351))
    if print_mode:
        obj = sl.shapes.add_picture(str(poster), *bounds)
    else:
        obj = sl.shapes.add_movie(
            str(video), *bounds, poster_frame_image=str(poster), mime_type="video/mp4"
        )
        # Only the command belongs on the click. The embedded media and legacy
        # video relationships live on p14:media and a:videoFile respectively.
        click = obj._element.xpath(".//a:hlinkClick")[0]
        rid = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        if click.get("action") == "ppaction://media" and click.get(rid) == "":
            del click.attrib[rid]
    obj.name = video.stem
    obj._element.xpath(".//p:cNvPr")[0].set(
        "descr",
        (
            "全文件压缩对照",
            "两批盲测与破纪录分红",
            "有上限的方向预算",
            "本地链 Yuma 发放记录",
        )[i - 1],
    )
    rect(sl, 656, 141, 0.65, 306, HAIR)


def films(sl, i, print_mode):
    titles = (
        "大模型越微调越费流量，传统去重直接失效",
        "先交开源代码，再用未来新数据盲考发奖",
        "大厂能指方向却绑架不了，子网防空缺饿死",
        "30 笔真实链上结算 + 现场浏览器 3 步实操",
    )
    meta = ("模型更新", "未来盲测", "方向预算", "官方 Subtensor 本地链")
    header(sl, i, titles[i - 1], meta[i - 1])
    movie(sl, i, print_mode)
    if i == 1:
        for j, (s, n, c) in enumerate(
            (("Pythia 分块命中率", "0%", R), ("比 BitX 再省", "8.10%", G))
        ):
            y = 167 + 165 * j
            txt(sl, 684, y, 240, s, 16, INK, PF, True)
            txt(sl, 681, y + 65, 242, n, 48, c, MN, True)
        rect(sl, 684, 292, 241, 0.55, RULE)
        footer(
            sl,
            "Pythia 固定 64 KiB 分块命中 0 / 1,791。SmolLM2 开源基线沿用 ULPack 思路。",
        )
    if i == 2:
        for j, (label, number, c) in enumerate(
            (
                ("篡改 1 bit", "0%", R),
                ("抄袭旧算法", "0%", R),
                ("再省 0.94%", "45.5%", G),
            )
        ):
            y = 159 + j * 109
            txt(sl, 684, y, 238, label + " →", 15.5, INK, PF, True)
            txt(
                sl,
                683,
                y + 51,
                241,
                ("拿走 " if j == 2 else "") + number,
                33 if j == 2 else 35,
                c,
                MN,
                True,
            )
            if j < 2:
                rect(sl, 684, y + 86, 241, 0.55, HAIR)
        footer(
            sl,
            "两轮取低分。单科建议份额由实际节省量决定，链上另行结算。",
        )
    if i == 3:
        txt(sl, 683, 179, 242, "70 / 30", 39, INK, MN, True)
        txt(sl, 684, 235, 241, "基础保底，专项封顶", 16, INK, PF, True)
        rect(sl, 684, 279, 241, 0.65, RULE)
        txt(sl, 684, 332, 240, "新题不足 24 组", 16, INK, PF, True)
        txt(sl, 684, 384, 242, "专项回拨基础盘", 21, G, PF, True)
        footer(
            sl,
            "主网块 9,711,091    SN1 扣留 52.2%，0.72 TAO/日    SN114 扣留 0%，32.85 TAO/日",
        )
    if i == 4:
        for j, s in enumerate(
            ("运行压缩，查篡改", "切到分红，试抄袭", "拉高资金，拆百钱包")
        ):
            y = 175 + j * 112
            txt(sl, 684, y, 240, f"0{j + 1}", 19, G, MN, True)
            txt(sl, 684, y + 37, 240, s, 17, INK, PF, True)
            if j < 2:
                rect(sl, 684, y + 73, 241, 0.55, HAIR)
        footer(
            sl,
            "30 笔交易含建网、提交和写入权重。浏览器在本机离线复算。",
        )


def table(
    sl, x, y, widths, heights, rows, *, numeric=(), strong=(), marks=None, size=14
):
    """A native table. Only the top, heading and bottom rules are visible."""
    marks = marks or {}
    sh = sl.shapes.add_table(
        len(rows), len(widths), Pt(x), Pt(y), Pt(sum(widths)), Pt(sum(heights))
    )
    sh.name = " · ".join(rows[0])
    grid = sh.table
    grid.first_row = grid.horz_banding = grid.vert_banding = False
    for j, w in enumerate(widths):
        grid.columns[j].width = Pt(w)
    for i, row in enumerate(rows):
        grid.rows[i].height = Pt(heights[i])
        for j, val in enumerate(row):
            cell = grid.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = color(P)
            ink = marks.get((i, j), SUB if not i else INK)
            fmt(
                cell.text_frame,
                val,
                12 if i == 0 else size,
                ink,
                MN if i and j in numeric and all(ord(c) < 0x2E80 for c in val) else PF,
                bool(i and (j in strong or ink == G)),
                "r" if j in numeric else "l",
            )
            cell.margin_left = Pt(
                26 if j and j - 1 in numeric and j not in numeric else 6
            )
            cell.margin_right = Pt(7)
            cell.margin_top = cell.margin_bottom = Pt(0)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            props = cell._tc.get_or_add_tcPr()
            for side in "BTRL":
                line_color = None
                if not i and side == "T":
                    line_color = INK
                if (not i and side == "B") or (i == 1 and side == "T"):
                    line_color = RULE
                if i == len(rows) - 1 and side == "B":
                    line_color = INK
                ln = element(
                    "a:ln" + side, w=int(Pt(0.85 if line_color == INK else 0.5))
                )
                if line_color:
                    fill = element("a:solidFill")
                    fill.append(element("a:srgbClr", val=line_color))
                    ln.append(fill)
                else:
                    ln.append(element("a:noFill"))
                props.insert(0, ln)
    return grid


def finish(sl):
    header(
        sl,
        5,
        "已跑通 30 笔实链交易，三步走向开源压缩市场",
        "官方 Subtensor 本地链    /    NetUID 2",
    )
    table(
        sl,
        35,
        143,
        [190, 235],
        [36, 67, 67, 67],
        [
            ["赛场", "参赛任务"],
            ["SN1   Apex", "静态维基文本预测"],
            ["SN56   Gradients", "有损模型量化"],
            ["Diffgolf", "逐字节无损增量"],
        ],
        strong=(0,),
        marks={(3, 0): G, (3, 1): G},
        size=16,
    )
    rect(sl, 517, 143, 408, 0.85, INK)
    txt(sl, 522, 160, 360, "落地路线", 12, SUB)
    rect(sl, 517, 179, 408, 0.5, RULE)
    for j, s in enumerate(("开源基线公测", "按净省分成试点", "双机制主网上线")):
        y = 212 + j * 67
        txt(sl, 521, y, 55, f"0{j + 1}", 16, G, MN, True)
        txt(sl, 592, y, 320, s, 17, INK, PF, True)
    rect(sl, 517, 380, 408, 0.85, INK)
    rect(sl, 0, 460, 960, 80, BLACK, "Closing quotation")
    txt(sl, 20, 483, 920, "今天我们公开最强基线；", 16, BONE, PF, True, "c")
    txt(
        sl,
        20,
        516,
        920,
        [
            ("明天任何人或 AI 只要在未来数据上", 20, BONE, PF, True),
            ("多省下字节", 20, LIVE, PF, True),
            ("，奖励就归你。", 20, BONE, PF, True),
        ],
        20,
        a="c",
    )


def history(sl):
    header(sl, 6, "小软件包已近极限，AI 权重才是无损增量的蓝海", "软件更新实测与经济账")
    txt(
        sl,
        35,
        135,
        890,
        "累计 1,641 对更新，含 968 对 wheel 与 673 对 deb",
        15,
        INK,
        PF,
        True,
    )
    table(
        sl,
        35,
        166,
        [258, 230, 212, 190],
        [33, 48, 48, 48],
        [
            ["历史回放与计费场景", "样本或设备", "基准", "结果"],
            ["公开工具压缩", "后两季 1,146 对", "190,167,996 B", "37,300,528 B"],
            ["蜂窝计费，再省 3%", "1,000 台", "$0.03/MB", "$33.57"],
            ["云端 CDN，再省 3%", "1,000 台", "$0.03/GB", "$0.0336"],
        ],
        numeric=(1, 2, 3),
        strong=(3,),
        size=14,
    )
    for j, (lab, info) in enumerate(
        (
            ("赛前冻结", "软件实测与分红规则"),
            ("赛前调研", "模型全文件与主网审计"),
            ("深圳现场", "双机制、网页与本地链"),
        )
    ):
        x = 35 + 309 * j
        txt(sl, x, 388, 265, lab, 14, G, PF, True)
        txt(sl, x, 430, 265, info, 15)
    footer(
        sl,
        "80.39% 降幅来自公开工具 Google Archive Patcher + zstd 与 debdelta。每台下载全部 1,146 包，旧件与解码器已就绪。",
    )


def mathpage(sl):
    header(sl, 7, "公式严密可复算，已知博弈边界已有缓解路线", "计分规则与红队模拟")

    def math(s, up=0):
        return (s, 11.5 if up else 15, INK, MN, False, up)

    equations = [
        ["规则", "计算方法", "判定依据"],
        ["S7   无损验收", "SHA-256  24/24", "至少 21 组达标"],
        [
            "M12   两轮取小",
            [
                math("min(S"),
                math("1", -23000),
                math(", S"),
                math("2", -23000),
                math(")"),
            ],
            "按较低节省率评判",
        ],
        [
            "M3   新人份额",
            [math("Δw = 1 − (1 − d)"), math("64", 36000)],
            "d 为比冠军多省的比例，须大于零",
        ],
        [
            "AI 单域预算",
            [math("10% + 20% × S / (K + S)")],
            "K = 10,000 TAO，S 为支持总额",
        ],
    ]
    table(
        sl,
        35,
        131,
        [187, 380, 323],
        [31, 36, 36, 36, 36],
        equations,
        strong=(0,),
        size=13.5,
    )
    table(
        sl,
        35,
        330,
        [252, 256, 382],
        [29, 34, 34, 34],
        [
            ["红队模拟", "获得份额", "对应措施"],
            ["256 份共因试探", "40.6%", "开源去重与代码消融审计"],
            ["4 份互补变体", "63.9%", "引入注册烧毁成本"],
            ["在位者逐题波动 3%", "50.74%–65.74%", "同题配对评分后降至 0.00%"],
        ],
        numeric=(1,),
        marks={(1, 1): O, (2, 1): O, (3, 2): G},
        size=13,
    )
    footer(sl, "配对结果对应逐题波动实验。共因试探和互补变体仍需独立验证。")


def search(sl):
    header(
        sl,
        8,
        "权重上有效的方法换到软件包会失效，所以必须分科评测",
        "策略搜索与跨领域验证",
    )
    txt(sl, 35, 152, 197, "12 步策略搜索", 17, INK, PF, True)
    txt(sl, 244, 152, 399, "第 9 步锁定 ULP-ZigZag + zlib-6", 14, SUB)
    txt(sl, 635, 152, 290, "解压门槛 ≥ 80 MB/s", 15, R, PF, True, "r")
    table(
        sl,
        35,
        193,
        [268, 176, 242, 204],
        [37, 64, 64, 64],
        [
            ["未见数据与独立对照", "原件体积", "比较基准", "再省比例"],
            ["SmolLM2 第 15 层", "524,684 B", "BitX · BF16", "+8.09%"],
            ["Pythia-14m 跨机构", "229,779 B", "BitX · F16", "+7.93%"],
            ["Python .whl 软件包", "121,181 B", "容器对齐差分", "−345.75%"],
        ],
        numeric=(1, 3),
        strong=(3,),
        marks={(1, 3): G, (2, 3): G, (3, 3): R},
        size=15,
    )
    txt(
        sl,
        35,
        455,
        890,
        "软件包另测裸 zstd 差分，需传 8,028 B。按容器结构对齐，只需 1,801 B。",
        14,
        INK,
        PF,
        True,
    )
    footer(
        sl,
        "两种软件包方案都含 137 B 协议头，交付量相差 6,227 B。两组权重盲测使用同一配方。",
    )


def construct(print_mode=False):
    doc = Presentation()
    doc.slide_width, doc.slide_height = Pt(960), Pt(540)
    doc.core_properties.title = "Diffgolf · 深圳 Track 1"
    doc.core_properties.author = "Diffgolf（Beautifulremi）"
    doc.core_properties.subject = "开源无损压缩算法赛场"
    for i in range(9):
        sl = doc.slides.add_slide(doc.slide_layouts[6])
        bg = sl.background.fill
        bg.solid()
        bg.fore_color.rgb = color(P)
        if i == 0:
            cover(sl)
        elif i <= 4:
            films(sl, i, print_mode)
        else:
            (finish, history, mathpage, search)[i - 5](sl)
        notes(sl, i)
        for sh in sl.shapes:
            if (
                min(sh.left, sh.top) < 0
                or sh.left + sh.width > doc.slide_width + 1
                or sh.top + sh.height > doc.slide_height + 1
            ):
                raise ValueError((i + 1, sh.name))
    return doc


def check(file):
    doc = Presentation(str(file))
    assert len(doc.slides) == 9
    with zipfile.ZipFile(file) as z:
        assert z.testzip() is None
        videos = [f for f in z.namelist() if f.endswith(".mp4")]
        assert len(videos) == 4
        for i, sl in enumerate(doc.slides):
            if i >= 5:
                assert any(s.has_table for s in sl.shapes)
            assert all(
                line in sl.notes_slide.notes_text_frame.text
                for group in NOTES[i]
                for line in group
            )
            if i in (1, 2, 3, 4):
                movie = [s for s in sl.shapes if s.name.startswith("anim")]
                assert len(movie) == 1
                blob = movie[0]._element
                assert blob.xpath(".//a:hlinkClick[@action='ppaction://media']")
                assert sl._element.xpath(
                    f".//p:video//p:spTgt[@spid='{movie[0].shape_id}']"
                )
                media = blob.xpath(".//*[local-name()='media']")[0]
                embed = media.get(
                    "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
                )
                assert (
                    sl.part.related_part(embed).blob
                    == (ANIM / f"anim{i}_{NAMES[i - 1]}.mp4").read_bytes()
                )
                for key, tag, attr, suffix in [
                    ("anim", "a:videoFile", "link", "mp4"),
                    ("poster", "a:blip", "embed", "png"),
                ]:
                    el = blob.xpath(".//" + tag)[0]
                    rid = el.get(
                        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
                        + attr
                    )
                    assert (
                        sl.part.related_part(rid).blob
                        == (ANIM / f"{key}{i}_{NAMES[i - 1]}.{suffix}").read_bytes()
                    )
            xml = ET.fromstring(z.read(f"ppt/slides/slide{i + 1}.xml"))
            for el in xml.iter():
                if el.tag.endswith("}rPr") and el.get("sz"):
                    assert int(el.get("sz")) >= 1100
    print(
        "9 slides, 9 notes, 4 native movies and matching original PNG covers, 180 s main talk."
    )


def export_pdf(work, previews):
    # Use the same PowerPoint layout with only video objects replaced by their posters.
    # Some Linux/LibreOffice builds substitute a video player icon otherwise.
    static = work / "Print.pptx"
    construct(True).save(static)
    office = shutil.which("soffice") or next(
        str(f)
        for f in (
            Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"),
            Path.home()
            / ".cache/codex-runtimes/codex-primary-runtime/dependencies/bin/override/soffice",
        )
        if f.is_file()
    )
    config = work / "fonts.conf"
    config.write_text(f"""<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig><dir>{PING.parent}</dir><dir>{FONTDIR}</dir><dir>/Library/Fonts</dir>
<cachedir>{BUILD}/cache/fontconfig</cachedir></fontconfig>""")
    env = dict(os.environ, FONTCONFIG_FILE=str(config), TMPDIR=str(work))
    subprocess.run(
        [
            office,
            f"-env:UserInstallation={(work / 'lo').as_uri()}",
            "--headless",
            "--convert-to",
            'pdf:impress_pdf_Export:{"UseLosslessCompression":{"type":"boolean","value":"true"},"ReduceImageResolution":{"type":"boolean","value":"false"}}',
            "--outdir",
            str(work),
            str(static),
        ],
        check=True,
        env=env,
    )
    pdf = work / "Print.pdf"
    subprocess.run(
        [
            "pdftoppm",
            "-png",
            "-scale-to-x",
            "1920",
            "-scale-to-y",
            "1080",
            str(pdf),
            str(work / "slide"),
        ],
        check=True,
        env=env,
    )
    images = sorted(work.glob("slide-*.png"))
    assert len(images) == 9
    previews.mkdir(exist_ok=True, parents=True)
    for i, img in enumerate(images):
        with Image.open(img) as im:
            assert im.size == (1920, 1080) and im.getpixel((3, 3))[:3] == (
                246,
                244,
                239,
            )
        img.replace(previews / f"slide-{i + 1}.png")
    pdf.replace(FILE.with_suffix(".pdf"))
    print("PDF and 9 full-HD renders:", previews)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--previews", type=Path, default=ROOT / "deck_previews")
    opts = ap.parse_args()
    BUILD.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp)
        stage = work / FILE.name
        construct().save(stage)
        check(stage)
        if opts.pdf:
            export_pdf(work, opts.previews)
        stage.replace(FILE)


if __name__ == "__main__":
    main()
