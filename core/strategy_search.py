"""Controlled Strategy & Parameter Search (Honest Meta-Search, NOT claimed as de-novo AI invention).

Searches a transparent, bounded primitive space:
  transform in {zstd_full, bp_full, bitx_xor_bp, ulp_ord_bp, ulp_zigzag_bp}
  backend   in {zlib-1, zlib-6, zstd-1, zstd-3, zstd-6}
Evaluates on training pair (real Apache-2.0 BF16 layer 0), picks best strategy under a hard
decompression-speed floor (>= 80 MB/s), then verifies generalization on:
  1. Unseen held-out BF16 layer 15 (same model family, unseen weights)
  2. Cross-org, cross-precision F16 Pythia-14m 10k-step transfer pair
  3. Independent comparison of raw and ZIP-aware deltas on a .whl package
"""

from __future__ import annotations

import time
from pathlib import Path

from core.codecs import (
    HEADER_BYTES,
    decode_safetensors,
    decode_wheel_package,
    encode_safetensors,
    encode_wheel_package,
    load_verified_pair,
    sha256_hex,
)

SEARCH_GRID: list[tuple[str, str]] = [
    ("zstd_full", "zlib-1"),
    ("zstd_full", "zstd-3"),
    ("bp_full", "zstd-1"),
    ("bp_full", "zstd-3"),
    ("bitx_xor_bp", "zlib-6"),
    ("bitx_xor_bp", "zstd-1"),
    ("bitx_xor_bp", "zstd-3"),
    ("ulp_ord_bp", "zstd-3"),
    ("ulp_zigzag_bp", "zlib-6"),
    ("ulp_zigzag_bp", "zstd-1"),
    ("ulp_zigzag_bp", "zstd-3"),
    ("ulp_zigzag_bp", "zstd-6"),
]


def _eval_pair(old_b: bytes, new_b: bytes, transform: str, backend: str) -> dict:
    t0 = time.perf_counter()
    payload = encode_safetensors(old_b, new_b, transform, backend)
    enc_ms = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    rec = decode_safetensors(old_b, payload, transform, backend)
    dec_ms = (time.perf_counter() - t1) * 1000.0
    exact = rec == new_b and sha256_hex(rec) == sha256_hex(new_b)
    tot = len(payload) + HEADER_BYTES
    raw_tot = len(new_b) + HEADER_BYTES
    return {
        "transform": transform,
        "backend": backend,
        "payload_bytes": len(payload),
        "total_bytes": tot,
        "saving_vs_raw_pct": round((1.0 - tot / raw_tot) * 100.0, 2) if exact else -100.0,
        "encode_ms": round(enc_ms, 2),
        "decode_ms": round(dec_ms, 2),
        "decode_mb_s": (len(new_b) / 1e6) / max(1e-6, dec_ms / 1000.0),
        "exact": exact,
    }


def _comparison(split: str, candidate: dict, baseline: dict, positive: str) -> dict:
    exact = candidate["exact"] and baseline["exact"]
    cost, reference = candidate["total_bytes"], baseline["total_bytes"]
    gain = round(100 * (reference - cost) / reference, 2)
    if not exact:
        verdict = "候选或基线未通过无损验真，收益无效"
    elif gain > 0:
        verdict = positive
    elif gain == 0:
        verdict = "未取得压缩收益"
    else:
        verdict = f"负迁移，较基线多占 {cost - reference:,} B"
    return {
        "split": split,
        "winner_bytes": cost,
        "baseline_bitx_bytes": reference,
        "gain_over_bitx_pct": gain if exact else 0.0,
        "decode_mb_s": round(candidate["decode_mb_s"], 1),
        "exact": exact,
        "verdict": verdict,
    }


def run_controlled_strategy_search(data_dir: Path, min_decode_mb_s: float = 80.0) -> dict:
    """Execute transparent strategy-space search with held-out & negative-transfer audit."""
    tr_old, tr_new, _ = load_verified_pair(data_dir, "ai_bf16_train")
    ho_old, ho_new, _ = load_verified_pair(data_dir, "ai_bf16_holdout")
    f16_old, f16_new, _ = load_verified_pair(data_dir, "ai_f16_transfer")
    whl_old, whl_new, _ = load_verified_pair(data_dir, "pkg_wheel")

    trace = []
    best_so_far = None
    for step, (tf, be) in enumerate(SEARCH_GRID, start=1):
        res = _eval_pair(tr_old, tr_new, tf, be)
        feasible = res["exact"] and res["decode_mb_s"] >= min_decode_mb_s
        res["decode_mb_s"] = round(res["decode_mb_s"], 1)
        is_new_best = feasible and (best_so_far is None or res["total_bytes"] < best_so_far["total_bytes"])
        if is_new_best:
            best_so_far = res
        trace.append(
            {
                "step": step,
                **res,
                "meets_speed_gate": feasible,
                "is_new_best": is_new_best,
            }
        )

    if best_so_far is None:
        return {
            "status": "no_feasible_strategy",
            "method_disclosure": "没有配方同时通过无损验真与解码速度门槛，未执行留出评测。",
            "speed_gate_mb_s": min_decode_mb_s,
            "selected_strategy": {"transform": "无可行策略", "backend": "—", "total_bytes": 0, "exact": False},
            "search_trace": trace,
            "heldout_verification": [],
        }
    win_tf, win_be = best_so_far["transform"], best_so_far["backend"]

    # Held-out verification vs industrial baseline (bitx_xor_bp + zstd-3)
    ho_win = _eval_pair(ho_old, ho_new, win_tf, win_be)
    ho_base = _eval_pair(ho_old, ho_new, "bitx_xor_bp", "zstd-3")

    f16_win = _eval_pair(f16_old, f16_new, win_tf, win_be)
    f16_base = _eval_pair(f16_old, f16_new, "bitx_xor_bp", "zstd-3")

    # Independent cross-domain counterexample: raw non-container delta vs ZIP-aware specialist on .whl (real decode + SHA-256!)
    whl_naive_p = encode_wheel_package(whl_old, whl_new, "zstd_raw_delta")
    t_wn = time.perf_counter()
    whl_naive_rec = decode_wheel_package(whl_old, whl_naive_p, "zstd_raw_delta")
    whl_naive_ms = max(1e-3, (time.perf_counter() - t_wn) * 1000.0)
    whl_naive_exact = whl_naive_rec == whl_new and sha256_hex(whl_naive_rec) == sha256_hex(whl_new)
    whl_naive = len(whl_naive_p) + HEADER_BYTES

    whl_spec_p = encode_wheel_package(whl_old, whl_new, "zip_aligned_delta")
    whl_spec_rec = decode_wheel_package(whl_old, whl_spec_p, "zip_aligned_delta")
    whl_spec_exact = whl_spec_rec == whl_new and sha256_hex(whl_spec_rec) == sha256_hex(whl_new)
    whl_spec = len(whl_spec_p) + HEADER_BYTES

    return {
        "method_disclosure": f"受控策略组合搜索，训练筛选门槛为解码速度 ≥ {min_decode_mb_s:g} MB/s。实时结果受本机计时波动影响，软件包对照独立评测。",
        "speed_gate_mb_s": min_decode_mb_s,
        "selected_strategy": best_so_far,
        "search_trace": trace,
        "heldout_verification": [
            _comparison("留出验证集：SmolLM2-135M 未见第 15 层 (BF16 Base→SFT)", ho_win, ho_base, "正向泛化成功"),
            _comparison(
                "跨组织跨精度迁移：EleutherAI Pythia-14m (step130000→140000, F16)",
                f16_win,
                f16_base,
                "跨机构跨精度正向迁移",
            ),
            _comparison(
                "独立跨域对照：无容器结构裸差分 vs ZIP 容器感知差分 (.whl)",
                {"total_bytes": whl_naive, "exact": whl_naive_exact, "decode_mb_s": len(whl_new) / 1000 / whl_naive_ms},
                {"total_bytes": whl_spec, "exact": whl_spec_exact},
                "裸差分优于容器感知差分",
            ),
        ],
    }
