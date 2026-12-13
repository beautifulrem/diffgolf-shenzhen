"""Generate publication-grade vector SVG (and PNG) figures for docs/whitepaper.typ.

Unified Design System: Precision Paper & Caliper
- Canvas: #FFFFFF (embeds cleanly on white A4 page)
- Paper tint / Plaster: #F6F4EF / #ECE9E1
- Ink scale: #121417 / #494E57 / #787D86
- Rule scale: #DDD9CE / #B8B3A6
- Single hero brand color: Precision Veridian #0B6B52 (tint #E8F3EF)
- Strict semantic danger: Signal Vermilion #C83226
"""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch

OUT_DIR = Path(__file__).resolve().parent / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

mpl.rcParams["font.family"] = "sans-serif"
mpl.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB", "Arial Unicode MS"]
mpl.rcParams["axes.unicode_minus"] = False
mpl.rcParams["mathtext.fontset"] = "stixsans"
mpl.rcParams["svg.fonttype"] = "path"

# Unified Brand Design Tokens
BG = "#FFFFFF"
PAPER = "#F6F4EF"
TINT = "#ECE9E1"
GRID = "#E6E3DA"
RULE_SUBTLE = "#DDD9CE"
RULE_STRONG = "#B8B3A6"
INK = "#121417"
INK_SEC = "#494E57"
INK_MUTED = "#787D86"
BRAND = "#0B6B52"
BRAND_BG = "#E8F3EF"
OCHER = "#A65E0A"
OCHER_BG = "#FDF5E6"
DANGER = "#C83226"

MONO_FONT = "JetBrainsMono Nerd Font Mono"
W_BOLD = 600  # PingFang SC Semibold (avoids matplotlib weight-700 fallback warning)


def _save_both(fig: plt.Figure, stem: str) -> None:
    fig.savefig(OUT_DIR / f"{stem}.svg", format="svg", facecolor=BG, bbox_inches="tight", pad_inches=0.04)
    fig.savefig(OUT_DIR / f"{stem}.png", format="png", dpi=300, facecolor=BG, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def make_fig0_meta_method_pipeline() -> None:
    """Universal Meta-Method 4-stage pipeline + cross-industry primitive transfer matrix."""
    fig, ax = plt.subplots(figsize=(7.6, 3.55), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 50)
    ax.axis("off")

    # Top banner
    ax.text(
        1.5,
        47.6,
        "为什么不同行业可以共享一套「通用压缩元方法」？—— 四级通用流水线与跨行业原语复用",
        fontsize=8.7,
        fontweight=W_BOLD,
        color=INK,
        va="center",
    )
    ax.plot([1.5, 98.5], [45.2, 45.2], color=RULE_SUBTLE, lw=0.8)

    # ---- Left panel: 4-Stage Universal Meta-Method Pipeline (x: 1.5 .. 57.5) ----
    ax.text(1.5, 42.6, "A. 四级通用增量压缩流水线（把任意旧版 → 新版变成极小补丁）", fontsize=7.6, fontweight=W_BOLD, color=BRAND, va="center")

    stages = [
        (1.5, 25.0, 12.2, 15.0, "01 结构对齐", "按文件内部块/张量\n对齐旧版与新版\n消除位移错位", PAPER, RULE_STRONG),
        (15.7, 25.0, 12.2, 15.0, "02 表示变换", "字节平面转置 /\n有序浮点整数化\n让微小改变量对齐", PAPER, RULE_STRONG),
        (29.9, 25.0, 12.2, 15.0, "03 残差折叠", "XOR 或 ZigZag 模差\n把小步微调折叠成\n大片零与小整数", BRAND_BG, BRAND),
        (44.1, 25.0, 12.6, 15.0, "04 熵编码+验身", "高速无损压成补丁\n硬门：SHA-256 逐位\n100% 原样还原", BRAND_BG, BRAND),
    ]
    for x, y, w, h, title, desc, fc, ec in stages:
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0.25,rounding_size=0.7",
                facecolor=fc,
                edgecolor=ec,
                lw=0.95,
                zorder=2,
            )
        )
        ax.text(x + w / 2, y + h - 2.7, title, ha="center", va="center", fontsize=7.3, fontweight=W_BOLD, color=INK, zorder=3)
        ax.text(x + w / 2, y + 5.7, desc, ha="center", va="center", fontsize=6.15, color=INK_SEC, linespacing=1.42, zorder=3)

    for x0, x1 in ((13.95, 15.45), (28.15, 29.65), (42.35, 43.85)):
        ax.add_patch(
            FancyArrowPatch((x0, 32.5), (x1, 32.5), arrowstyle="-|>", mutation_scale=8.0, color=BRAND, lw=1.1, zorder=4)
        )

    # Bottom takeaway strip under pipeline (x: 1.5 .. 56.7)
    ax.add_patch(
        FancyBboxPatch(
            (1.5, 2.2),
            55.2,
            19.6,
            boxstyle="round,pad=0.3,rounding_size=0.8",
            facecolor=PAPER,
            edgecolor=RULE_SUBTLE,
            lw=0.85,
            zorder=2,
        )
    )
    ax.text(3.2, 19.6, "核心洞察：行业文件形态各异，底层“找差异 + 消熵”高度相通", fontsize=7.3, fontweight=W_BOLD, color=INK, va="center", zorder=3)
    bullets = [
        ("● 传统孤岛困境：", "车企只修固件、模型厂只看权重，谁都不投入跨领域通用元方法。", INK_SEC),
        ("● 开放通用元方法：", "把 4 步原语与搜索策略放进同一赛场，未来真数据自动选优。", BRAND),
        ("● TAO 自适应偏向：", "行业质押提高本域出题比例（≤30%），引导通用算法长出专长。", OCHER),
    ]
    y_b = 15.6
    for lead, txt, col in bullets:
        ax.text(3.2, y_b, lead, fontsize=6.4, fontweight=W_BOLD, color=col, va="center", zorder=3)
        ax.text(17.5, y_b, txt, fontsize=6.15, color=INK_SEC, va="center", zorder=3)
        y_b -= 5.2

    # ---- Right panel: Cross-Industry Shared Primitive Matrix (x: 59.5 .. 98.5) ----
    ax.text(59.5, 42.6, "B. 四大高价值行业共享原语复用热力", fontsize=7.6, fontweight=W_BOLD, color=BRAND, va="center")
    ax.add_patch(
        FancyBboxPatch(
            (59.5, 2.2),
            39.0,
            37.8,
            boxstyle="round,pad=0.25,rounding_size=0.75",
            facecolor=BG,
            edgecolor=RULE_STRONG,
            lw=0.9,
            zorder=2,
        )
    )

    cols = ["结构\n对齐", "字节\n转置", "残差\n折叠", "高速\n熵码"]
    col_x = [76.2, 81.8, 87.4, 93.0]
    for cx, cname in zip(col_x, cols, strict=True):
        ax.text(cx, 36.6, cname, ha="center", va="center", fontsize=6.4, fontweight=W_BOLD, color=INK, linespacing=1.18, zorder=3)
    ax.plot([60.8, 97.2], [33.0, 33.0], color=RULE_SUBTLE, lw=0.75, zorder=3)

    # Rows: (Industry label, Sub-label, 4 transfer strengths: 2=core green, 1=partial ochre)
    rows = [
        ("车载 OTA / 物联网", "蜂窝流量贵 · 需断点续传", [2, 1, 2, 2]),
        ("系统 / Python 软件", ".deb / .whl 嵌套容器", [2, 1, 1, 2]),
        ("开源模型托管平台", "PB 存储 + 全球节点分发", [2, 2, 2, 2]),
        ("闭源大模型后训练", "基模 → SFT/RL 检查点", [2, 2, 2, 2]),
    ]
    row_y = [29.4, 23.0, 16.6, 10.2]
    for ry, (title, sub, scores) in zip(row_y, rows, strict=True):
        ax.text(61.2, ry + 1.15, title, ha="left", va="center", fontsize=6.7, fontweight=W_BOLD, color=INK, zorder=3)
        ax.text(61.2, ry - 1.45, sub, ha="left", va="center", fontsize=5.6, color=INK_MUTED, zorder=3)
        if ry > 11:
            ax.plot([60.8, 97.2], [ry - 3.25, ry - 3.25], color="#F0EDE6", lw=0.6, zorder=2)
        for cx, sc in zip(col_x, scores, strict=True):
            if sc == 2:
                ax.add_patch(Circle((cx, ry), radius=1.45, facecolor=BRAND, edgecolor=BRAND, lw=0.6, zorder=4))
                ax.text(cx, ry, "●", ha="center", va="center", fontsize=5.0, color=BG, zorder=5)
            else:
                ax.add_patch(Circle((cx, ry), radius=1.35, facecolor=OCHER_BG, edgecolor=OCHER, lw=1.0, zorder=4))

    # Compact legend cleanly separated below row 4
    ax.plot([60.8, 97.2], [6.6, 6.6], color=RULE_SUBTLE, lw=0.65, zorder=2)
    ax.add_patch(Circle((62.2, 4.3), radius=0.82, facecolor=BRAND, edgecolor=BRAND, zorder=4))
    ax.text(63.8, 4.3, "核心强复用", va="center", fontsize=5.8, color=INK_SEC, zorder=4)
    ax.add_patch(Circle((74.2, 4.3), radius=0.82, facecolor=OCHER_BG, edgecolor=OCHER, lw=0.95, zorder=4))
    ax.text(75.8, 4.3, "条件复用（随模态自适应组合）", va="center", fontsize=5.8, color=INK_SEC, zorder=4)

    fig.tight_layout(pad=0.1)
    _save_both(fig, "fig0_meta_method_pipeline")


def make_fig1_smollm2_bars() -> None:
    """Publication bar chart with graphite greyscale + Precision Veridian hero + caliper delta ruler."""
    fig, ax = plt.subplots(figsize=(6.9, 2.95), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)

    labels = [
        "原始权重\nRaw (BF16)",
        "通用压缩\nzstd -3",
        "单文件优化\nbp_full (ZipNN 类)",
        "工业差分基线\nbitx_xor_bp",
        "新公开基线\nulp_zigzag_bp",
    ]
    vals = [269.06, 210.44, 192.23, 153.10, 140.70]
    colors = ["#DFDCD3", "#C2BEB4", "#969288", "#3A3E46", BRAND]

    x = np.arange(len(labels))
    bar_w = 0.54
    bars = ax.bar(x, vals, width=bar_w, color=colors, edgecolor="none", linewidth=0.0, zorder=3)

    ax.set_ylim(0, 318)
    ax.set_xlim(-0.52, 4.58)
    ax.set_title(
        "SmolLM2-135M → Instruct 全文件逐字节无损实测（Apache-2.0 · 269.06 MB）",
        fontsize=8.6,
        color=INK_SEC,
        pad=10,
        loc="left",
        fontweight=500,
    )
    ax.set_ylabel("交付体积 (MB)", fontsize=8.8, color=INK, fontweight=W_BOLD)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.0, color=INK, linespacing=1.28)
    ax.yaxis.grid(True, linestyle="--", linewidth=0.45, color=GRID, zorder=0)
    ax.set_axisbelow(True)

    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(RULE_STRONG)
        ax.spines[sp].set_linewidth(0.8)
    ax.tick_params(axis="y", colors=INK_SEC, labelsize=8.0)
    ax.tick_params(axis="x", length=0, pad=5)

    for idx, (b, v) in enumerate(zip(bars, vals, strict=True)):
        is_hero = idx == len(bars) - 1
        ax.text(
            b.get_x() + b.get_width() / 2,
            v + 5.0,
            f"{v:.1f} MB",
            ha="center",
            va="bottom",
            fontsize=8.3,
            fontweight=W_BOLD,
            fontfamily=MONO_FONT,
            color=BRAND if is_hero else INK,
        )

    # Caliper-style dual-end height difference ruler in the clean gap between bar 3 (x=3) and bar 4 (x=4)
    y_hi = vals[3]  # 153.10
    y_lo = vals[4]  # 140.70
    x_cal = 3.52

    # Thin horizontal reference guides from each bar edge to the caliper axis
    ax.plot([3 + bar_w / 2 + 0.02, x_cal + 0.08], [y_hi, y_hi], color=BRAND, lw=0.85, zorder=4)
    ax.plot([x_cal - 0.08, 4 - bar_w / 2 - 0.02], [y_lo, y_lo], color=BRAND, lw=0.85, zorder=4)
    # Caliper vertical stem between the two heights + jaw ticks
    ax.plot([x_cal, x_cal], [y_lo, y_hi], color=BRAND, lw=1.45, zorder=5)
    ax.plot([x_cal - 0.06, x_cal + 0.06], [y_hi, y_hi], color=BRAND, lw=1.15, zorder=5)
    ax.plot([x_cal - 0.06, x_cal + 0.06], [y_lo, y_lo], color=BRAND, lw=1.15, zorder=5)

    # Clean L-bracket leader from upper caliper jaw to editorial callout (100% clear of all text)
    y_elbow = 216.0
    x_accent = 2.86
    ax.plot([x_cal, x_cal], [y_hi + 2.0, y_elbow], color=BRAND, lw=0.85, linestyle=":", zorder=4)
    ax.plot([x_accent, x_cal], [y_elbow, y_elbow], color=BRAND, lw=0.8, zorder=4)
    ax.scatter([x_cal], [y_elbow], color=BRAND, s=11, zorder=5)

    # Editorial Swiss direct labeling (vertical Veridian rule + 3 clean lines, zero rounded bubble)
    ax.plot([x_accent, x_accent], [225.0, 290.0], color=BRAND, lw=2.0, zorder=5)
    ax.text(
        x_accent + 0.10,
        290.0,
        "较工业基线再省 +8.10%",
        ha="left",
        va="top",
        fontsize=9.0,
        fontweight=W_BOLD,
        color=BRAND,
    )
    ax.text(
        x_accent + 0.10,
        265.0,
        "−12.39 MB · 单核解码 289.5 MB/s",
        ha="left",
        va="top",
        fontsize=7.8,
        color=INK_SEC,
    )
    ax.text(
        x_accent + 0.10,
        243.0,
        "冷端独立解码器仅占 0.15%",
        ha="left",
        va="top",
        fontsize=7.5,
        color=INK_MUTED,
    )

    fig.tight_layout()
    _save_both(fig, "fig1_smollm2_bars")


def make_fig2_two_panel_curves() -> None:
    """Two-panel academic figure: (a) Capped Demand Saturation; (b) M3 Marginal Attribution."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.1, 2.85), dpi=300)
    fig.patch.set_facecolor(BG)

    # ---- Panel (a): Capped Demand Saturation Curve ----
    s_k = np.linspace(0, 6.0, 400)
    p_ai = 10.0 + 20.0 * s_k / (1.0 + s_k)

    ax1.set_facecolor(BG)
    ax1.axhspan(0, 10.0, color=TINT, alpha=1.0, zorder=1)
    ax1.plot(s_k, p_ai, color=BRAND, linewidth=2.0, zorder=3)
    ax1.axhline(30.0, color=DANGER, linestyle="--", linewidth=1.0, zorder=2)
    ax1.axhline(10.0, color=INK_MUTED, linestyle=":", linewidth=0.85, zorder=2)

    pts_x = [0.0, 1.0, 5.0]
    pts_y = [10.0, 20.0, 26.67]
    pts_c = [INK_SEC, BRAND, INK_SEC]
    ax1.scatter(pts_x, pts_y, color=pts_c, edgecolors=BG, linewidths=0.9, s=34, zorder=5)

    # Direct labeling (no rounded box)
    ax1.annotate(
        "S = K (10k TAO) → 20.0%\n拆 100 钱包偏差 = 0.0000%",
        xy=(1.0, 20.0),
        xytext=(1.75, 13.8),
        fontsize=7.3,
        fontweight=W_BOLD,
        color=BRAND,
        linespacing=1.35,
        arrowprops={"arrowstyle": "-", "color": BRAND, "lw": 0.9, "shrinkA": 2, "shrinkB": 4},
    )
    ax1.text(3.05, 31.1, "单域硬封顶 30%（10% 地板 + 20% 专项）", fontsize=7.1, color=DANGER, ha="center", fontweight=W_BOLD)
    ax1.text(3.0, 4.3, "基础探索地板保底 10%（全网 ≥ 70%）", fontsize=7.1, color=INK_SEC, ha="center")

    ax1.set_title("(a) 质押越多出题越倾斜，但单域最高 30%", fontsize=8.6, fontweight=W_BOLD, color=INK, pad=7, loc="left")
    ax1.set_xlabel(r"该行业累计有效质押量 $S_{\mathrm{AI}} / K$  ($K = 10{,}000$ TAO)", fontsize=7.8, color=INK_SEC)
    ax1.set_ylabel("下届 AI 题占比 (%)", fontsize=7.9, color=INK_SEC)
    ax1.set_ylim(0, 35.5)
    ax1.set_xlim(-0.18, 6.1)
    ax1.grid(True, linestyle="--", linewidth=0.4, color=GRID, zorder=0)
    ax1.tick_params(colors=INK_SEC, labelsize=7.8)
    for sp in ("top", "right"):
        ax1.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax1.spines[sp].set_color(RULE_STRONG)
        ax1.spines[sp].set_linewidth(0.8)

    # ---- Panel (b): M3 Cross-Epoch Marginal Attribution ----
    d_pct = np.linspace(0, 5.0, 400)
    share = (1.0 - (1.0 - d_pct / 100.0) ** 64) * 100.0
    d_ex = (1.0 - 89150.0 / 90000.0) * 100.0  # 0.9444%
    sh_ex = (1.0 - (89150.0 / 90000.0) ** 64) * 100.0  # 45.5189%

    ax2.set_facecolor(BG)
    ax2.plot(d_pct, share, color=BRAND, linewidth=2.0, zorder=3)
    ax2.plot([d_ex, d_ex], [0, sh_ex], color=BRAND, linestyle=":", linewidth=0.85, alpha=0.75, zorder=2)
    ax2.plot([0, d_ex], [sh_ex, sh_ex], color=BRAND, linestyle=":", linewidth=0.85, alpha=0.75, zorder=2)
    ax2.scatter([0.0, d_ex], [0.0, sh_ex], color=[DANGER, BRAND], edgecolors=BG, linewidths=0.9, s=36, zorder=5)

    # Direct labeling (no rounded box)
    ax2.annotate(
        f"经典算例：d = {d_ex:.2f}% → 45.52%",
        xy=(d_ex, sh_ex),
        xytext=(1.75, 42.0),
        fontsize=7.6,
        fontweight=W_BOLD,
        color=BRAND,
        arrowprops={"arrowstyle": "-", "color": BRAND, "lw": 0.9, "shrinkA": 2, "shrinkB": 4},
    )
    ax2.text(
        1.75,
        32.5,
        "90,000 B → 89,150 B（两轮复验）",
        fontsize=7.0,
        color=INK_SEC,
    )
    ax2.annotate(
        "抄袭 d = 0 → 0%",
        xy=(0.0, 0.0),
        xytext=(1.25, 6.2),
        fontsize=7.3,
        color=DANGER,
        fontweight=W_BOLD,
        arrowprops={"arrowstyle": "-", "color": DANGER, "lw": 0.8, "shrinkA": 2, "shrinkB": 4},
    )

    ax2.set_title(r"(b) 破纪录越狠分红越厚，抄袭严格拿 0%", fontsize=8.6, fontweight=W_BOLD, color=INK, pad=7, loc="left")
    ax2.set_xlabel("比老冠军稳定多省下的比例 d (%)", fontsize=7.8, color=INK_SEC)
    ax2.set_ylabel("新人科内新增建议分红 (%)", fontsize=7.9, color=INK_SEC)
    ax2.set_ylim(-4, 105)
    ax2.set_xlim(-0.18, 5.1)
    ax2.grid(True, linestyle="--", linewidth=0.4, color=GRID, zorder=0)
    ax2.tick_params(colors=INK_SEC, labelsize=7.8)
    for sp in ("top", "right"):
        ax2.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax2.spines[sp].set_color(RULE_STRONG)
        ax2.spines[sp].set_linewidth(0.8)

    fig.tight_layout(w_pad=1.8)
    _save_both(fig, "fig2_mechanism_curves")


def make_fig3_architecture_light() -> None:
    """Publication-grade system architecture diagram + Dual Subtensor Localnet Proof strip."""
    fig, ax = plt.subplots(figsize=(7.6, 4.65), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(-3, 62)
    ax.axis("off")

    # ---- Zone 1: Off-Chain Unified Rules & Verification (Warm Archival Paper) ----
    z1 = FancyBboxPatch(
        (1.6, 35.4),
        96.8,
        24.8,
        boxstyle="round,pad=0.4,rounding_size=0.9",
        facecolor=PAPER,
        edgecolor=RULE_STRONG,
        linewidth=0.95,
        zorder=1,
    )
    ax.add_patch(z1)
    ax.text(
        3.2,
        57.8,
        "链下统一规则与确定性复算层（所有矿工与验证者共同执行的透明流程）",
        fontsize=8.1,
        fontweight=W_BOLD,
        color=INK,
        va="center",
        zorder=3,
    )
    ax.text(
        96.8,
        57.8,
        "70% 通用底座 + ≤30% 行业倾斜",
        fontsize=7.6,
        fontweight=W_BOLD,
        color=BRAND,
        va="center",
        ha="right",
        zorder=3,
    )

    top_boxes = [
        (3.1, 37.3, 16.0, 17.6, "① 质押汇聚定题", "读确认块历史质押\n先汇总再设上限\n拆钱包偏差 = 0", BG, RULE_STRONG),
        (22.55, 37.3, 16.0, 17.6, "② 先封码后抽题", "代码锁死再等新版本\n每科 24 组独立家族\n题不够宁延不凑数", BG, RULE_STRONG),
        (42.0, 37.3, 16.0, 17.6, "③ 开源免养机提交", "人类 / AI Agent 交代码\n本地预检通过即上链\n无需 24/7 开服务器", BG, RULE_STRONG),
        (61.45, 37.3, 16.0, 17.6, "④ 沙盒双裁判验身", "双验证者独立解压\n100% SHA-256 核验\n改 1 bit 瞬间归零", BRAND_BG, BRAND),
        (80.9, 37.3, 16.0, 17.6, "⑤ 破纪录才分红", "S7 准入 · M12 两轮\nM3 (b'/b)⁶⁴ 归因\n输出 u16 权重行", BRAND_BG, BRAND),
    ]
    for x, y, w, h, title, body, fc, ec in top_boxes:
        box = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.25,rounding_size=0.65",
            facecolor=fc,
            edgecolor=ec,
            linewidth=0.9,
            zorder=3,
        )
        ax.add_patch(box)
        ax.text(x + w / 2, y + h - 3.0, title, ha="center", va="center", fontsize=7.4, fontweight=W_BOLD, color=INK, zorder=4)
        ax.text(x + w / 2, y + 6.9, body, ha="center", va="center", fontsize=6.35, color=INK_SEC, linespacing=1.48, zorder=4)

    for x0, x1 in ((19.45, 22.2), (38.9, 41.65), (58.35, 61.1), (77.8, 80.55)):
        ax.add_patch(
            FancyArrowPatch((x0, 46.1), (x1, 46.1), arrowstyle="-|>", mutation_scale=8.5, color=INK_SEC, lw=1.05, zorder=4)
        )

    # ---- Trust Boundary Divider ----
    ax.plot([1.6, 98.4], [32.6, 32.6], linestyle="--", color=INK_MUTED, linewidth=0.85, zorder=2)
    ax.text(
        50.0,
        32.6,
        "  链下共识约定 / 链上原生权限边界 (Trust Boundary)  ",
        ha="center",
        va="center",
        fontsize=7.0,
        fontweight=W_BOLD,
        color=INK_SEC,
        bbox={"facecolor": BG, "edgecolor": "none", "pad": 1.3},
        zorder=3,
    )

    # ---- Zone 2: Bittensor Subtensor v502 On-Chain Settlement (Soft Veridian Tint) ----
    z2 = FancyBboxPatch(
        (1.6, 11.8),
        96.8,
        18.2,
        boxstyle="round,pad=0.4,rounding_size=0.9",
        facecolor=BRAND_BG,
        edgecolor=BRAND,
        linewidth=0.95,
        zorder=1,
    )
    ax.add_patch(z2)
    ax.text(
        14.8,
        27.8,
        "Bittensor Subtensor v502 链上结算层",
        fontsize=8.1,
        fontweight=W_BOLD,
        color=BRAND,
        va="center",
        ha="left",
        zorder=3,
    )
    ax.text(
        85.2,
        27.8,
        "原生双机制防罚没 · 商业净省透明回购",
        fontsize=7.3,
        fontweight=W_BOLD,
        color=INK_SEC,
        va="center",
        ha="right",
        zorder=3,
    )

    bot_boxes = [
        (
            3.1,
            13.3,
            28.7,
            11.8,
            "⑧ 空档自动回拨机制 0",
            "无赢家或题源不足按 7,200 块退回基础盘\n避开打入 Owner 触发 MinerBurned 罚没",
            BG,
            BRAND,
        ),
        (
            35.65,
            13.3,
            28.7,
            11.8,
            "⑦ Yuma3 双机制并发结算",
            "Mech 0 (≥70% 通用) / Mech 1 (≤30% 专项)\n独立计分汇总发放 Alpha 激励",
            BG,
            BRAND,
        ),
        (
            68.2,
            13.3,
            28.7,
            11.8,
            "⑥ 盲投权重提交 (CRv4)",
            "验证者时间锁加密交卷，防止后手抄票\n全部补丁指纹与日志公开可复查",
            BG,
            INK_SEC,
        ),
    ]
    for x, y, w, h, title, body, fc, ec in bot_boxes:
        box = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.25,rounding_size=0.65",
            facecolor=fc,
            edgecolor=ec,
            linewidth=0.9,
            zorder=3,
        )
        ax.add_patch(box)
        ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="center", fontsize=7.5, fontweight=W_BOLD, color=INK, zorder=4)
        ax.text(x + w / 2, y + 4.3, body, ha="center", va="center", fontsize=6.4, color=INK_SEC, linespacing=1.48, zorder=4)

    ax.add_patch(
        FancyArrowPatch((67.85, 19.2), (64.7, 19.2), arrowstyle="-|>", mutation_scale=9.5, color=BRAND, lw=1.25, zorder=4)
    )
    ax.add_patch(
        FancyArrowPatch((35.3, 19.2), (32.15, 19.2), arrowstyle="-|>", mutation_scale=9.5, color=BRAND, lw=1.25, zorder=4)
    )

    for x_arr in (88.9, 11.1):
        ax.plot([x_arr, x_arr], [29.8, 35.4], color=BG, lw=5.8, solid_capstyle="butt", zorder=4)

    ax.add_patch(
        FancyArrowPatch((88.9, 37.0), (88.9, 25.4), arrowstyle="-|>", mutation_scale=10.0, color=BRAND, lw=1.35, zorder=5)
    )
    ax.add_patch(
        FancyArrowPatch(
            (11.1, 25.4),
            (11.1, 37.0),
            arrowstyle="-|>",
            mutation_scale=10.0,
            color=INK_SEC,
            lw=1.2,
            linestyle="--",
            zorder=5,
        )
    )

    # ---- Zone 3: Obsidian Verified Localnet Proof Strip (2 Clean Stacked Rows — Zero Overlap!) ----
    z3 = FancyBboxPatch(
        (1.6, -1.8),
        96.8,
        11.4,
        boxstyle="round,pad=0.3,rounding_size=0.75",
        facecolor="#14171C",
        edgecolor="#14171C",
        linewidth=0.8,
        zorder=2,
    )
    ax.add_patch(z3)
    ax.text(
        3.2,
        7.5,
        "已跑通官方 Subtensor Localnet v502（NetUID 2）双套 30 笔真实链上验证",
        fontsize=7.3,
        fontweight=W_BOLD,
        color="#38C19A",
        va="center",
        zorder=3,
    )
    ax.text(
        96.8,
        7.5,
        "全部断言 100% 通过 · 0.0000% 对账误差",
        fontsize=6.8,
        fontweight=W_BOLD,
        color="#F2F0EA",
        va="center",
        ha="right",
        zorder=3,
    )
    ax.text(
        3.2,
        3.8,
        "● 实证① 单轨 BF16 结算：UID 3 (ULP) 96.42% (3.953 α) · UID 2 (BitX) 3.58% (0.147 α) · 1-bit 篡改与 Owner 均严格 0.000 α",
        fontsize=6.35,
        color="#D6D3CB",
        va="center",
        zorder=3,
    )
    ax.text(
        3.2,
        0.5,
        "● 实证② 异质双机制分流 (Mech 0 .whl 90% → UID 2，Mech 1 BF16 10% → UID 3)：实链总 Alpha 对账 90.36% / 9.64%（误差 0.0000%）",
        fontsize=6.35,
        color="#F2F0EA",
        va="center",
        zorder=3,
    )

    fig.tight_layout(pad=0.12)
    _save_both(fig, "fig3_architecture_whitepaper")


if __name__ == "__main__":
    make_fig0_meta_method_pipeline()
    make_fig1_smollm2_bars()
    make_fig2_two_panel_curves()
    make_fig3_architecture_light()
    print("Generated 4 publication vector figures (SVG + PNG) in", OUT_DIR)
