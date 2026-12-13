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
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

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
DANGER = "#C83226"

MONO_FONT = "JetBrainsMono Nerd Font Mono"
W_BOLD = 600  # PingFang SC Semibold (avoids matplotlib weight-700 fallback warning)


def _save_both(fig: plt.Figure, stem: str) -> None:
    fig.savefig(OUT_DIR / f"{stem}.svg", format="svg", facecolor=BG, bbox_inches="tight", pad_inches=0.04)
    fig.savefig(OUT_DIR / f"{stem}.png", format="png", dpi=300, facecolor=BG, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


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

    ax1.set_title("(a) 有上限需求饱和曲线（聚合先于饱和）", fontsize=8.8, fontweight=W_BOLD, color=INK, pad=7, loc="left")
    ax1.set_xlabel(r"领域总有效支持量 $S_{\mathrm{AI}} / K$  ($K = 10{,}000$ TAO)", fontsize=7.9, color=INK_SEC)
    ax1.set_ylabel("AI 域下届总预算 (%)", fontsize=7.9, color=INK_SEC)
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

    ax2.set_title(r"(b) M3 跨届边际归因曲线 ($\gamma = 64$)", fontsize=8.8, fontweight=W_BOLD, color=INK, pad=7, loc="left")
    ax2.set_xlabel("相对在位冠军的稳定净改进 d (%)", fontsize=7.9, color=INK_SEC)
    ax2.set_ylabel("挑战者科内新增建议份额 (%)", fontsize=7.9, color=INK_SEC)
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
    """Publication-grade system architecture diagram with zero text-border collisions and white arrow jackets."""
    fig, ax = plt.subplots(figsize=(7.6, 3.65), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 52)
    ax.axis("off")

    # ---- Zone 1: Off-Chain Unified Rules & Verification (Warm Archival Paper) ----
    z1 = FancyBboxPatch(
        (1.6, 25.4),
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
        47.8,
        "链下统一规则与确定性复算层（Off-Chain Deterministic Protocol）",
        fontsize=8.3,
        fontweight=W_BOLD,
        color=INK,
        va="center",
        zorder=3,
    )
    ax.text(
        96.8,
        47.8,
        "70% 基础探索地板 + ≤30% 自适应专项",
        fontsize=7.6,
        fontweight=W_BOLD,
        color=BRAND,
        va="center",
        ha="right",
        zorder=3,
    )

    # Five top boxes (width 16.0, gap 3.45 => visible arrow stems + generous inner padding)
    top_boxes = [
        (3.1, 27.3, 16.0, 17.6, "① 历史快照聚合", "读确认块 H 状态根\n先聚合、再饱和\n拆钱包误差为 0", BG, RULE_STRONG),
        (22.55, 27.3, 16.0, 17.6, "② 事前盲抽冻结", "代码锁后未来抽题\n每科 24 独立家族\n稀缺延后绝不复制", BG, RULE_STRONG),
        (42.0, 27.3, 16.0, 17.6, "③ 免常驻提交", "人类 / AI Agent 提交\n开源包与本地预检\n无 24/7 HTTP 服务", BG, RULE_STRONG),
        (61.45, 27.3, 16.0, 17.6, "④ 隔离沙盒复验", "双验证者独立解码\n100% SHA-256 核验\n1-bit 篡改即归零", BRAND_BG, BRAND),
        (80.9, 27.3, 16.0, 17.6, "⑤ 跨届边际评分", "S7 准入 · M12 两轮\nM3 (b'/b)⁶⁴ 归因\n输出建议 u16 权重", BRAND_BG, BRAND),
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
        ax.text(x + w / 2, y + h - 3.0, title, ha="center", va="center", fontsize=7.5, fontweight=W_BOLD, color=INK, zorder=4)
        ax.text(x + w / 2, y + 6.9, body, ha="center", va="center", fontsize=6.4, color=INK_SEC, linespacing=1.48, zorder=4)

    for x0, x1 in ((19.45, 22.2), (38.9, 41.65), (58.35, 61.1), (77.8, 80.55)):
        ax.add_patch(
            FancyArrowPatch((x0, 36.1), (x1, 36.1), arrowstyle="-|>", mutation_scale=8.5, color=INK_SEC, lw=1.05, zorder=4)
        )

    # ---- Trust Boundary Divider ----
    ax.plot([1.6, 98.4], [22.6, 22.6], linestyle="--", color=INK_MUTED, linewidth=0.85, zorder=2)
    ax.text(
        50.0,
        22.6,
        "  链下约定 / 链上原生权限边界 (Trust Boundary)  ",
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
        (1.6, 1.8),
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
        17.8,
        "Bittensor Subtensor v502 链上结算层",
        fontsize=8.2,
        fontweight=W_BOLD,
        color=BRAND,
        va="center",
        ha="left",
        zorder=3,
    )
    ax.text(
        85.2,
        17.8,
        "原生双机制防罚没 · 透明 Alpha 回购",
        fontsize=7.3,
        fontweight=W_BOLD,
        color=INK_SEC,
        va="center",
        ha="right",
        zorder=3,
    )

    # Generous width (28.8) & concise 2-line copy => large safety margins inside every border
    bot_boxes = [
        (
            3.1,
            3.3,
            28.7,
            11.8,
            "⑧ 空档回拨与下届冻结",
            "无赢家/稀缺按 7,200 块回拨机制 0\n辅以固定 burn 槽，避开 Owner 罚没",
            BG,
            BRAND,
        ),
        (
            35.65,
            3.3,
            28.7,
            11.8,
            "⑦ Yuma3 结算与双机制分配",
            "Mech 0 (≥70%) / Mech 1 (≤30%)\n净省分成对接透明 Alpha 回购",
            BG,
            BRAND,
        ),
        (
            68.2,
            3.3,
            28.7,
            11.8,
            "⑥ 盲投权重提交 (CRv4)",
            "验证者时间锁加密提交 u16 权重行\n阻断后手抄票 · 源码与日志全公开",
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
        ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="center", fontsize=7.6, fontweight=W_BOLD, color=INK, zorder=4)
        ax.text(x + w / 2, y + 4.3, body, ha="center", va="center", fontsize=6.5, color=INK_SEC, linespacing=1.48, zorder=4)

    # Bottom horizontal flow arrows: ⑥ -> ⑦ -> ⑧
    ax.add_patch(
        FancyArrowPatch((67.85, 9.2), (64.7, 9.2), arrowstyle="-|>", mutation_scale=9.5, color=BRAND, lw=1.25, zorder=4)
    )
    ax.add_patch(
        FancyArrowPatch((35.3, 9.2), (32.15, 9.2), arrowstyle="-|>", mutation_scale=9.5, color=BRAND, lw=1.25, zorder=4)
    )

    # Cross-layer vertical arrows with crisp white jackets bridging outer borders & Trust Boundary
    for x_arr in (88.9, 11.1):
        ax.plot([x_arr, x_arr], [19.8, 25.4], color=BG, lw=5.8, solid_capstyle="butt", zorder=4)

    # ⑤ -> ⑥ (downward, x = 88.9, aligns cleanly with Box ⑤ center and clears bottom right header)
    ax.add_patch(
        FancyArrowPatch((88.9, 27.0), (88.9, 15.4), arrowstyle="-|>", mutation_scale=10.0, color=BRAND, lw=1.35, zorder=5)
    )
    # ⑧ -> ① (upward dashed feedback, x = 11.1, aligns cleanly with Box ① center and clears bottom left header)
    ax.add_patch(
        FancyArrowPatch(
            (11.1, 15.4),
            (11.1, 27.0),
            arrowstyle="-|>",
            mutation_scale=10.0,
            color=INK_SEC,
            lw=1.2,
            linestyle="--",
            zorder=5,
        )
    )

    fig.tight_layout(pad=0.15)
    _save_both(fig, "fig3_architecture_whitepaper")


if __name__ == "__main__":
    make_fig1_smollm2_bars()
    make_fig2_two_panel_curves()
    make_fig3_architecture_light()
    print("Generated 3 publication figures (SVG + PNG) in", OUT_DIR)
