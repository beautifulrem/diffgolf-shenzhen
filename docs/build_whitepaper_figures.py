"""Generate crisp light-paper publication figures for docs/whitepaper.typ (Bitcoin/Bittensor paper style)."""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT_DIR = Path(__file__).resolve().parent / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

mpl.rcParams["font.family"] = "sans-serif"
mpl.rcParams["font.sans-serif"] = ["PingFang SC", "STHeiti", "Heiti TC", "Arial Unicode MS"]
mpl.rcParams["axes.unicode_minus"] = False

INK = "#111827"
SLATE = "#475569"
MUTED = "#94A3B8"
BORDER = "#CBD5E1"
BG = "#FFFFFF"
EMERALD = "#059669"
COBALT = "#1D4ED8"
CRIMSON = "#DC2626"
AMBER = "#B45309"


def make_fig1_smollm2_bars() -> None:
    fig, ax = plt.subplots(figsize=(6.8, 3.0), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)

    labels = ["原件 Raw\n(BF16)", "zstd -3\n独立压缩", "bp_full\n(ZipNN 类)", "bitx_xor_bp\n(工业强基线)", "ulp_zigzag_bp\n(新公开基线)"]
    vals = [269.06, 210.44, 192.23, 153.10, 140.70]
    colors = ["#CBD5E1", "#94A3B8", "#64748B", COBALT, EMERALD]

    x = np.arange(len(labels))
    bars = ax.bar(x, vals, width=0.56, color=colors, edgecolor="#0F172A", linewidth=0.5, zorder=3)

    ax.set_ylim(0, 325)
    ax.set_title("SmolLM2-135M → Instruct 全文件逐字节无损实测 (Apache-2.0) · 公开披露 ULPack 先例",
                 fontsize=8.5, color=SLATE, pad=10, loc="left")
    ax.set_ylabel("交付体积 (MB)", fontsize=9.5, color=INK, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5, color=INK)
    ax.yaxis.grid(True, linestyle="--", linewidth=0.5, color="#E2E8F0", zorder=0)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(BORDER)
        ax.spines[sp].set_linewidth(0.8)
    ax.tick_params(colors=SLATE, labelsize=8.5)

    for b, v in zip(bars, vals, strict=True):
        ax.text(
            b.get_x() + b.get_width() / 2,
            v + 5.5,
            f"{v:.1f} MB",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=INK,
        )

    # Bracket annotation between BitX and ULP-ZigZag
    ax.annotate(
        "再净省 +8.10%\n(-12.39 MB · 解码 289.5 MB/s)",
        xy=(4, 165),
        xytext=(3.2, 248),
        ha="center",
        fontsize=8.2,
        fontweight="bold",
        color=EMERALD,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": "#ECFDF5", "edgecolor": EMERALD, "linewidth": 0.9},
        arrowprops={"arrowstyle": "->", "color": EMERALD, "lw": 1.1, "connectionstyle": "arc3,rad=-0.16"},
    )

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig1_smollm2_bars.png", dpi=300, facecolor=BG)
    plt.close(fig)


def make_fig2_two_panel_curves() -> None:
    """Two-panel academic figure: (a) Capped Demand Saturation Curve; (b) M3 Exponential Dilution Curve."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.85), dpi=300)
    fig.patch.set_facecolor(BG)

    # Panel (a): Adaptive Demand Steering p_AI(S_AI) = 10% + 20% * S/(K+S)
    s_k = np.linspace(0, 6.0, 400)  # in units of K (K = 10,000 TAO)
    p_ai = 10.0 + 20.0 * s_k / (1.0 + s_k)
    ax1.set_facecolor(BG)
    ax1.axhspan(0, 10, color="#F1F5F9", alpha=0.9, zorder=1)
    ax1.plot(s_k, p_ai, color=COBALT, linewidth=2.0, zorder=3, label=r"$p_{\mathrm{AI}}(S)$")
    ax1.axhline(30.0, color=CRIMSON, linestyle="--", linewidth=1.0, zorder=2)
    ax1.axhline(10.0, color=SLATE, linestyle=":", linewidth=0.9, zorder=2)
    ax1.scatter([0, 1.0, 5.0], [10.0, 20.0, 26.67], color=[SLATE, EMERALD, COBALT], s=26, zorder=4)
    ax1.annotate(
        "S = K (10k TAO) → 20.0%",
        xy=(1.0, 20.0),
        xytext=(1.85, 14.5),
        fontsize=7.5,
        fontweight="bold",
        color=EMERALD,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "#ECFDF5", "edgecolor": EMERALD, "linewidth": 0.7},
        arrowprops={"arrowstyle": "->", "color": EMERALD, "lw": 0.9},
    )
    ax1.text(3.35, 30.8, "单域硬封顶 30% (10%地板+20%上限)", fontsize=7.2, color=CRIMSON, ha="center")
    ax1.text(3.0, 4.2, "基础探索地板保底 10%（全网 ≥70%）", fontsize=7.2, color=SLATE, ha="center")
    ax1.set_title("(a) 有上限需求饱和曲线 (聚合先于饱和)", fontsize=9.0, fontweight="bold", color=INK, pad=6)
    ax1.set_xlabel("领域总有效支持量 S_AI / K  (K = 10,000 TAO)", fontsize=8.0, color=SLATE)
    ax1.set_ylabel("AI 域下届总预算 (%)", fontsize=8.0, color=SLATE)
    ax1.set_ylim(0, 35)
    ax1.set_xlim(-0.15, 6.1)
    ax1.grid(True, linestyle="--", linewidth=0.45, color="#E2E8F0")
    for sp in ("top", "right"):
        ax1.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax1.spines[sp].set_color(BORDER)

    # Panel (b): M3 Challenger Share 1 - (1 - d)^64
    d_pct = np.linspace(0, 5.0, 400)
    share = (1.0 - (1.0 - d_pct / 100.0) ** 64) * 100.0
    d_ex = (1.0 - 89150.0 / 90000.0) * 100.0  # 0.9444%
    sh_ex = (1.0 - (89150.0 / 90000.0) ** 64) * 100.0  # 45.52%

    ax2.set_facecolor(BG)
    ax2.plot(d_pct, share, color=EMERALD, linewidth=2.0, zorder=3)
    ax2.scatter([0.0, d_ex], [0.0, sh_ex], color=[CRIMSON, EMERALD], s=30, zorder=4)
    ax2.plot([d_ex, d_ex], [0, sh_ex], color=EMERALD, linestyle=":", linewidth=0.9)
    ax2.plot([0, d_ex], [sh_ex, sh_ex], color=EMERALD, linestyle=":", linewidth=0.9)
    ax2.annotate(
        f"N2 经典手算\nd = {d_ex:.2f}% → 45.52%",
        xy=(d_ex, sh_ex),
        xytext=(2.35, 36.0),
        fontsize=7.6,
        fontweight="bold",
        color=EMERALD,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "#ECFDF5", "edgecolor": EMERALD, "linewidth": 0.8},
        arrowprops={"arrowstyle": "->", "color": EMERALD, "lw": 1.0},
    )
    ax2.text(0.18, 6.0, "抄袭 d=0 → 0%", fontsize=7.4, color=CRIMSON, fontweight="bold")
    ax2.set_title("(b) M3 跨届边际归因曲线 (γ = 64)", fontsize=9.0, fontweight="bold", color=INK, pad=6)
    ax2.set_xlabel("相对在位冠军的稳定净改进 d (%)", fontsize=8.0, color=SLATE)
    ax2.set_ylabel("挑战者科内新增建议份额 (%)", fontsize=8.0, color=SLATE)
    ax2.set_ylim(-3, 105)
    ax2.set_xlim(-0.15, 5.1)
    ax2.grid(True, linestyle="--", linewidth=0.45, color="#E2E8F0")
    for sp in ("top", "right"):
        ax2.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax2.spines[sp].set_color(BORDER)

    fig.tight_layout(w_pad=2.0)
    fig.savefig(OUT_DIR / "fig2_mechanism_curves.png", dpi=300, facecolor=BG)
    plt.close(fig)


def make_fig3_architecture_light() -> None:
    """Clean Satoshi/Bittensor publication-style vector-like block diagram on white paper."""
    fig, ax = plt.subplots(figsize=(7.2, 3.65), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 52)
    ax.axis("off")

    # Zone 1: Off-Chain Unified Rules & Verification
    z1 = FancyBboxPatch((1.5, 23.5), 97.0, 26.5, boxstyle="round,pad=0.6,rounding_size=1.2",
                        facecolor="#F8FAFC", edgecolor="#94A3B8", linewidth=1.0)
    ax.add_patch(z1)
    ax.text(3.5, 47.6, "链下统一规则与确定性复算层（Off-Chain Deterministic Protocol）",
            fontsize=8.8, fontweight="bold", color=COBALT, va="center")
    ax.text(96.5, 47.6, "70% 基础探索地板  +  ≤30% 自适应需求专项",
            fontsize=7.8, fontweight="bold", color=SLATE, va="center", ha="right")

    top_boxes = [
        (3.5, 26.0, 17.0, 18.0, "① 历史快照聚合", "读最终确认块 H\nAlphaV2 状态根\n先聚合再饱和\n防拆钱包套利", "#EFF6FF", COBALT),
        (22.8, 26.0, 17.0, 18.0, "② 事前盲抽冻结", "代码锁定后抽题\n未来 4×10 日窗\n每科 24 独立家族\n稀缺延后不复制", "#FFFFFF", SLATE),
        (42.1, 26.0, 17.0, 18.0, "③ 无 Axon 提交", "人类 / AI Agent\n提交开源不可变包\n入场预检 SHA-256\n(借鉴 SN120 Affine)", "#FFFFFF", SLATE),
        (61.4, 26.0, 17.0, 18.0, "④ 隔离沙盒复验", "双验证者独立解码\n100% 逐字节核验\n1-bit 偏差即 0%\n含头与解码器开销", "#ECFDF5", EMERALD),
        (80.7, 26.0, 16.0, 18.0, "⑤ 跨届边际评分", "S7 21/24 准入门\nM12 两批取小\nM3 (b'/b)^64 稀释\n生成建议 u16 行", "#ECFDF5", EMERALD),
    ]
    for x, y, w, h, title, body, fc, ec in top_boxes:
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=0.9",
                             facecolor=fc, edgecolor=ec, linewidth=1.0)
        ax.add_patch(box)
        ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="center", fontsize=7.9, fontweight="bold", color=INK)
        ax.text(x + w / 2, y + 7.2, body, ha="center", va="center", fontsize=6.7, color=SLATE, linespacing=1.42)

    for x0, x1 in ((20.7, 22.6), (40.0, 41.9), (59.3, 61.2), (78.6, 80.5)):
        ax.add_patch(FancyArrowPatch((x0, 35.0), (x1, 35.0), arrowstyle="-|>", mutation_scale=9, color=SLATE, lw=1.0))

    # Divider label
    ax.plot([1.5, 98.5], [21.3, 21.3], linestyle="--", color="#64748B", linewidth=0.9)
    ax.text(50, 21.3, "  链下约定 / 链上原生权限边界 (Trust Boundary)  ", ha="center", va="center",
            fontsize=7.2, fontweight="bold", color=SLATE,
            bbox={"facecolor": BG, "edgecolor": "none", "pad": 1.2})

    # Zone 2: Bittensor Subtensor v502 On-Chain Settlement
    z2 = FancyBboxPatch((1.5, 1.8), 97.0, 17.8, boxstyle="round,pad=0.6,rounding_size=1.2",
                        facecolor="#F0FDF4", edgecolor=EMERALD, linewidth=1.0)
    ax.add_patch(z2)
    ax.text(14.5, 17.2, "Bittensor Subtensor v502 链上结算层",
            fontsize=8.4, fontweight="bold", color=EMERALD, va="center", ha="left")
    ax.text(85.5, 17.2, "双机制防 MinerBurned · Taoflow 飞轮",
            fontsize=7.4, fontweight="bold", color=SLATE, va="center", ha="right")

    bot_boxes = [
        (3.5, 3.4, 28.0, 11.2, "⑧ 空档回拨与下届冻结", "专项无赢家/稀缺时经 7,200 块限频回拨机制 0\n辅以固定 burn 槽(≤33%)，避开 Owner 热钥罚没", "#FFFFFF", EMERALD),
        (36.0, 3.4, 28.0, 11.2, "⑦ Yuma3 裁剪与 Taoflow 飞轮", "Mech 0 基础盘(≥70%) / Mech 1 专项盘(≤30%)\n商业净省分成 → 公开 Alpha 回购 (借鉴 SN64)", "#FFFFFF", EMERALD),
        (68.5, 3.4, 28.2, 11.2, "⑥ CRv4 承诺-揭示权重提交", "Validator 经时间锁加密提交 u16 权重行\n阻断后手抄票；代码与日志全开源可复算", "#FFFFFF", COBALT),
    ]
    for x, y, w, h, title, body, fc, ec in bot_boxes:
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=0.9",
                             facecolor=fc, edgecolor=ec, linewidth=1.0)
        ax.add_patch(box)
        ax.text(x + w / 2, y + h - 2.3, title, ha="center", va="center", fontsize=7.9, fontweight="bold", color=INK)
        ax.text(x + w / 2, y + 4.2, body, ha="center", va="center", fontsize=6.6, color=SLATE, linespacing=1.42)

    # Arrows: 5 -> 6 (down at x=91.5, clear of text), 6 -> 7 -> 8 (left), 8 -> 1 (up at x=8.5, clear of text)
    ax.add_patch(FancyArrowPatch((91.5, 25.7), (91.5, 14.9), arrowstyle="-|>", mutation_scale=10, color=COBALT, lw=1.2))
    ax.add_patch(FancyArrowPatch((68.2, 9.0), (64.3, 9.0), arrowstyle="-|>", mutation_scale=10, color=EMERALD, lw=1.2))
    ax.add_patch(FancyArrowPatch((35.7, 9.0), (31.8, 9.0), arrowstyle="-|>", mutation_scale=10, color=EMERALD, lw=1.2))
    ax.add_patch(FancyArrowPatch((8.5, 14.9), (8.5, 25.7), arrowstyle="-|>", mutation_scale=10, color=COBALT, lw=1.2, linestyle="--"))

    fig.tight_layout(pad=0.2)
    fig.savefig(OUT_DIR / "fig3_architecture_whitepaper.png", dpi=300, facecolor=BG)
    plt.close(fig)


if __name__ == "__main__":
    make_fig1_smollm2_bars()
    make_fig2_two_panel_curves()
    make_fig3_architecture_light()
    print("Generated 3 publication figures in", OUT_DIR)
