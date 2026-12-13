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
    """Universal Meta-Method 4-stage pipeline + cross-industry primitive applicability matrix."""
    fig, ax = plt.subplots(figsize=(7.6, 3.25), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(2.5, 49.5)
    ax.axis("off")

    # Top banner (Zero em-dash, plain calm technical title)
    ax.text(
        1.5,
        47.2,
        "跨领域增量压缩的通用四级操作与不同文件类型的适用情况",
        fontsize=8.7,
        fontweight=W_BOLD,
        color=INK,
        va="center",
    )
    ax.plot([1.5, 98.5], [44.8, 44.8], color=RULE_SUBTLE, lw=0.8)

    # ---- Left panel: 4-Stage Pipeline (x: 1.5 .. 57.5) ----
    ax.text(1.5, 42.1, "A. 四级通用增量压缩流水线（旧版 + 新版 → 无损补丁）", fontsize=7.5, fontweight=W_BOLD, color=BRAND, va="center")

    stages = [
        (1.5, 23.8, 12.2, 15.6, "01 结构对齐", "按文件内部块或张量\n对齐旧版与新版\n消除整体偏移错位", PAPER, RULE_STRONG),
        (15.7, 23.8, 12.2, 15.6, "02 表示变换", "字节平面转置或\n有序浮点整数映射\n聚拢相近变化位", PAPER, RULE_STRONG),
        (29.9, 23.8, 12.2, 15.6, "03 残差折叠", "异或或 ZigZag 模差\n将小幅权重微调\n折叠为零与小整数", BRAND_BG, BRAND),
        (44.1, 23.8, 12.6, 15.6, "04 熵编码与校验", "无损熵编码生成补丁\n硬门：SHA-256 校验\n逐字节 100% 还原", BRAND_BG, BRAND),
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
        ax.text(x + w / 2, y + h - 2.8, title, ha="center", va="center", fontsize=7.2, fontweight=W_BOLD, color=INK, zorder=3)
        ax.text(x + w / 2, y + 5.9, desc, ha="center", va="center", fontsize=6.1, color=INK_SEC, linespacing=1.45, zorder=3)

    for x0, x1 in ((13.95, 15.45), (28.15, 29.65), (42.35, 43.85)):
        ax.add_patch(
            FancyArrowPatch((x0, 31.6), (x1, 31.6), arrowstyle="-|>", mutation_scale=8.0, color=BRAND, lw=1.1, zorder=4)
        )

    # Bottom factual summary strip (Calm, zero slop)
    ax.add_patch(
        FancyBboxPatch(
            (1.5, 4.2),
            55.2,
            16.8,
            boxstyle="round,pad=0.3,rounding_size=0.8",
            facecolor=PAPER,
            edgecolor=RULE_SUBTLE,
            lw=0.85,
            zorder=2,
        )
    )
    ax.text(3.2, 18.6, "跨行业共性：文件格式各异，但“对齐差异 + 降低熵值”的步骤相通", fontsize=7.15, fontweight=W_BOLD, color=INK, va="center", zorder=3)
    bullets = [
        ("● 行业分工现状：", "车企侧重固件镜像，模型平台侧重权重格式，彼此缺少共享评测。", INK_SEC),
        ("● 通用元方法：", "将四级压缩原语与自动组合策略纳入统一盲测，跨模态筛选算法。", BRAND),
        ("● 需求导向倾斜：", "质押 TAO 可提高对应领域考题比例（专项封顶 30%），引导定向优化。", OCHER),
    ]
    y_b = 14.5
    for lead, txt, col in bullets:
        ax.text(3.2, y_b, lead, fontsize=6.25, fontweight=W_BOLD, color=col, va="center", zorder=3)
        ax.text(16.6, y_b, txt, fontsize=6.05, color=INK_SEC, va="center", zorder=3)
        y_b -= 4.4

    # ---- Right panel: Cross-Industry Shared Primitive Matrix (x: 59.5 .. 98.5) ----
    ax.text(59.5, 42.1, "B. 四类文件对四级操作的适用情况", fontsize=7.5, fontweight=W_BOLD, color=BRAND, va="center")
    ax.add_patch(
        FancyBboxPatch(
            (59.5, 4.2),
            39.0,
            35.2,
            boxstyle="round,pad=0.25,rounding_size=0.75",
            facecolor=BG,
            edgecolor=RULE_STRONG,
            lw=0.9,
            zorder=2,
        )
    )

    cols = ["结构\n对齐", "字节\n转置", "残差\n折叠", "无损\n熵码"]
    col_x = [76.2, 81.8, 87.4, 93.0]
    for cx, cname in zip(col_x, cols, strict=True):
        ax.text(cx, 36.2, cname, ha="center", va="center", fontsize=6.35, fontweight=W_BOLD, color=INK, linespacing=1.18, zorder=3)
    ax.plot([60.8, 97.2], [32.8, 32.8], color=RULE_SUBTLE, lw=0.75, zorder=3)

    rows = [
        ("车载 OTA / 物联网", "蜂窝流量计费 · 弱网升级", [2, 1, 2, 2]),
        ("系统 / Python 软件", ".deb / .whl 嵌套压缩包", [2, 1, 1, 2]),
        ("开源模型托管平台", "PB 存储与全球节点同步", [2, 2, 2, 2]),
        ("闭源大模型后训练", "基础模型 → 微调检查点", [2, 2, 2, 2]),
    ]
    row_y = [29.4, 23.4, 17.4, 11.4]
    for ry, (title, sub, scores) in zip(row_y, rows, strict=True):
        ax.text(61.2, ry + 1.1, title, ha="left", va="center", fontsize=6.6, fontweight=W_BOLD, color=INK, zorder=3)
        ax.text(61.2, ry - 1.35, sub, ha="left", va="center", fontsize=5.55, color=INK_MUTED, zorder=3)
        if ry > 12:
            ax.plot([60.8, 97.2], [ry - 3.05, ry - 3.05], color="#F0EDE6", lw=0.6, zorder=2)
        for cx, sc in zip(col_x, scores, strict=True):
            if sc == 2:
                ax.add_patch(Circle((cx, ry), radius=1.4, facecolor=BRAND, edgecolor=BRAND, lw=0.6, zorder=4))
                ax.text(cx, ry, "●", ha="center", va="center", fontsize=4.8, color=BG, zorder=5)
            else:
                ax.add_patch(Circle((cx, ry), radius=1.3, facecolor=OCHER_BG, edgecolor=OCHER, lw=1.0, zorder=4))

    ax.plot([60.8, 97.2], [8.1, 8.1], color=RULE_SUBTLE, lw=0.65, zorder=2)
    ax.add_patch(Circle((62.2, 6.0), radius=0.8, facecolor=BRAND, edgecolor=BRAND, zorder=4))
    ax.text(63.8, 6.0, "常用操作", va="center", fontsize=5.8, color=INK_SEC, zorder=4)
    ax.add_patch(Circle((73.0, 6.0), radius=0.8, facecolor=OCHER_BG, edgecolor=OCHER, lw=0.95, zorder=4))
    ax.text(74.6, 6.0, "按需组合（取决于文件结构）", va="center", fontsize=5.8, color=INK_SEC, zorder=4)

    fig.tight_layout(pad=0.08)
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
        "异或差分基线\nbitx_xor_bp",
        "有序整数差分\nulp_zigzag_bp",
    ]
    vals = [269.06, 210.44, 192.23, 153.10, 140.70]
    colors = ["#DFDCD3", "#C2BEB4", "#969288", "#3A3E46", BRAND]

    x = np.arange(len(labels))
    bar_w = 0.54
    bars = ax.bar(x, vals, width=bar_w, color=colors, edgecolor="none", linewidth=0.0, zorder=3)

    ax.set_ylim(0, 318)
    ax.set_xlim(-0.52, 4.58)
    ax.set_title(
        "SmolLM2-135M（基模 → 指令微调版）全文件逐字节无损实测（Apache-2.0 · 269.06 MB）",
        fontsize=8.5,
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
        val_txt = f"{v:.2f} MB" if idx >= 3 else f"{v:.1f} MB"
        ax.text(
            b.get_x() + b.get_width() / 2,
            v + 5.0,
            val_txt,
            ha="center",
            va="bottom",
            fontsize=8.1,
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
        "相比异或差分减少 8.10%",
        ha="left",
        va="top",
        fontsize=8.8,
        fontweight=W_BOLD,
        color=BRAND,
    )
    ax.text(
        x_accent + 0.10,
        265.0,
        "少传 12.39 MB · 单核解码 289.5 MB/s",
        ha="left",
        va="top",
        fontsize=7.7,
        color=INK_SEC,
    )
    ax.text(
        x_accent + 0.10,
        243.0,
        "自含解码器额外占比约 0.15%（估算）",
        ha="left",
        va="top",
        fontsize=7.4,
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
    ax1.text(3.05, 31.1, "AI 领域封顶 30%（10% 地板 + 20% 专项）", fontsize=7.1, color=DANGER, ha="center", fontweight=W_BOLD)
    ax1.text(3.0, 4.3, "AI 领域基础地板 10%（全网基础 ≥ 70%）", fontsize=7.1, color=INK_SEC, ha="center")

    ax1.set_title("(a) TAO 质押与 AI 目标占比（限速前）", fontsize=8.5, fontweight=W_BOLD, color=INK, pad=7, loc="left")
    ax1.set_xlabel(r"AI 领域有效质押量 $S_{\mathrm{AI}} / K$  ($K = 10{,}000$ TAO)", fontsize=7.7, color=INK_SEC)
    ax1.set_ylabel("AI 领域目标占比（限速前，%）", fontsize=7.7, color=INK_SEC)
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
        "无净改进 d = 0 → 0%",
        xy=(0.0, 0.0),
        xytext=(1.25, 6.2),
        fontsize=7.3,
        color=DANGER,
        fontweight=W_BOLD,
        arrowprops={"arrowstyle": "-", "color": DANGER, "lw": 0.8, "shrinkA": 2, "shrinkB": 4},
    )

    ax2.set_title(r"(b) 相对体积改进与新增建议权重 ($\gamma = 64$)", fontsize=8.5, fontweight=W_BOLD, color=INK, pad=7, loc="left")
    ax2.set_xlabel("相对原纪录的稳定净改进 d (%)", fontsize=7.7, color=INK_SEC)
    ax2.set_ylabel("新纪录科内新增建议权重 (%)", fontsize=7.7, color=INK_SEC)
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
        (3.1, 37.3, 16.0, 17.6, "① 质押汇总定题", "读确认块历史质押\n先汇总再设上限\n拆钱包偏差为 0", BG, RULE_STRONG),
        (22.55, 37.3, 16.0, 17.6, "② 代码封存与抽题", "代码锁死再抽新版\n每科 24 组独立家族\n题不足延后不凑数", BG, RULE_STRONG),
        (42.0, 37.3, 16.0, 17.6, "③ 离线开源提交", "人类或 AI 交代码\n本地预检后上链\n无需常驻在线服务", BG, RULE_STRONG),
        (61.45, 37.3, 16.0, 17.6, "④ 隔离沙盒解码", "多验证者独立解码\n100% SHA-256 核验\n改 1 bit 即归零", BRAND_BG, BRAND),
        (80.9, 37.3, 16.0, 17.6, "⑤ 边际权重计算", "准入门槛与两轮取小\n指数衰减 (b'/b)⁶⁴\n输出 u16 建议权重", BRAND_BG, BRAND),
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
        "原生双机制预算回拨 · 规划接入回购",
        fontsize=7.2,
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
            "⑧ 空缺预算回拨机制 0",
            "无赢家或题源不足按 7,200 块退回基础盘\n避开打入 Owner 触发 MinerBurned 门控",
            BG,
            BRAND,
        ),
        (
            35.65,
            13.3,
            28.7,
            11.8,
            "⑦ Yuma3 双机制并行结算",
            "Mech 0 (≥70% 基础) / Mech 1 (≤30% 专项)\n独立计分汇总发放子网 Alpha 奖励",
            BG,
            BRAND,
        ),
        (
            68.2,
            13.3,
            28.7,
            11.8,
            "⑥ 加密提交权重 (生产规划 CRv4)",
            "生产网启用时间锁加密延迟公开权重\n本地链实验中关闭限频与加密以测结算",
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
        "官方 Subtensor Localnet v502（NetUID 2）两组 30 笔本地链实验结果",
        fontsize=7.25,
        fontweight=W_BOLD,
        color="#38C19A",
        va="center",
        zorder=3,
    )
    ax.text(
        96.8,
        7.5,
        "最大对账偏差 0.00000001 个百分点",
        fontsize=6.7,
        fontweight=W_BOLD,
        color="#F2F0EA",
        va="center",
        ha="right",
        zorder=3,
    )
    ax.text(
        3.2,
        3.8,
        "● 实验① 双机制同一 BF16 样例：UID 3 (ULP) 96.42% (3.953 α) · UID 2 (BitX) 3.58% (0.147 α) · 改 1 bit 与 Owner 为 0.000 α",
        fontsize=6.15,
        color="#D6D3CB",
        va="center",
        zorder=3,
    )
    ax.text(
        3.2,
        0.5,
        "● 实验② 异质双机制 (Mech 0 .whl 约 90% → UID 2；Mech 1 BF16 约 10% → UID 3 96.4% / UID 2 3.6%)：总 Alpha 对账 90.36% / 9.64%",
        fontsize=6.05,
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
