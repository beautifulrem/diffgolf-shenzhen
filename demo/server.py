"""Offline FastAPI backend for the Diffgolf Shenzhen Track 1 interactive demo.

100% offline, zero external CDN/API/wallet dependencies, sub-second real compression
and SHA-256 verification. Core logic lives cleanly in core/ (reusable for future subnet).
"""

from __future__ import annotations

import hashlib
import json
import time
from fractions import Fraction as Q
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from core.codecs import (
    ESTIMATED_DECODER_P1_BYTES,
    HEADER_BYTES,
    decode_safetensors,
    decode_wheel_package,
    demonstrate_corrupted_patch_rejection,
    encode_safetensors,
    encode_wheel_package,
    run_challenge_suite,
    sha256_hex,
)
from core.demand import (
    SnapshotSupport,
    aggregate_time_averaged_support,
    allocate_demand_budgets,
)
from core.incentives import (
    ProgramBatchInput,
    compute_track_m3,
    merge_tracks_to_chain_row,
    preset_scenarios,
)
from core.strategy_search import run_controlled_strategy_search

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="Diffgolf Shenzhen Track 1 Demo", version="1.0.0")


class ChallengeRequest(BaseModel):
    dataset: str = Field(default="ai_bf16_train", pattern="^(ai_bf16_train|ai_bf16_holdout|ai_f16_transfer|pkg_wheel)$")
    include_p1_decoder: bool = False


class IncentiveSimRequest(BaseModel):
    preset: str | None = None
    incumbent_saving_pct: float = Field(default=10.0, ge=0.0, le=90.0)
    challenger_b1_pct: float = Field(default=10.85, ge=-20.0, le=95.0)
    challenger_b2_pct: float = Field(default=10.85, ge=-20.0, le=95.0)
    exact_all_24: bool = True
    hits_24: int = Field(default=24, ge=0, le=24)
    deb_vacant: bool = False
    challenger_both_tracks: bool = False


class DemandSimRequest(BaseModel):
    mode: str = Field(default="shenzhen_steered", pattern="^(shenzhen_steered|n2_baseline)$")
    ai_support_tao: float = Field(default=10_000.0, ge=0.0, le=500_000.0)
    deb_support_tao: float = Field(default=0.0, ge=0.0, le=500_000.0)
    wheel_support_tao: float = Field(default=0.0, ge=0.0, le=500_000.0)
    split_wallet_count: int = Field(default=1, ge=1, le=200)
    ai_available_families: int = Field(default=24, ge=0, le=100)
    apply_step_limit: bool = False
    prev_ai_steered_pct: float = Field(default=0.0, ge=0.0, le=20.0)


def _load_pair(dataset: str) -> tuple[bytes, bytes, str, dict]:
    manifest = json.loads((DATA_DIR / "manifest.json").read_text())
    meta = manifest[dataset]
    if dataset == "pkg_wheel":
        return (
            (DATA_DIR / "pkg_wheel_old.whl").read_bytes(),
            (DATA_DIR / "pkg_wheel_new.whl").read_bytes(),
            "pkg_wheel",
            meta,
        )
    return (
        (DATA_DIR / f"{dataset}_old.safetensors").read_bytes(),
        (DATA_DIR / f"{dataset}_new.safetensors").read_bytes(),
        "ai_weights",
        meta,
    )


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict:
    manifest = json.loads((DATA_DIR / "manifest.json").read_text())
    return {
        "status": "ok",
        "offline_mode": True,
        "datasets": list(manifest.keys()),
        "notice": "100% offline local demonstration; zero wallet or chain write connections.",
    }


def _run_independent_validator(
    validator_label: str,
    old_b: bytes,
    new_b: bytes,
    domain: str,
    miner_submissions: list[dict],
    raw_cost_bytes: int,
    include_p1_decoder: bool,
) -> dict:
    """Independently decode EVERY miner submission, verify byte-exact SHA-256, and score via S7+M12+M3."""
    expected_sha = sha256_hex(new_b)
    t0 = time.perf_counter()
    progs: list[ProgramBatchInput] = []
    verdicts: list[dict] = []

    for sub in miner_submissions:
        codec = sub["codec"]
        patch = sub["patch_bytes"]
        exact = False
        restored_sha = "DECODE_ERROR"
        try:
            if domain == "ai_weights":
                restored = decode_safetensors(old_b, patch, codec, "zstd-3")
            else:
                restored = decode_wheel_package(old_b, patch, codec)
            restored_sha = sha256_hex(restored)
            exact = len(restored) == len(new_b) and restored == new_b and restored_sha == expected_sha
        except (ValueError, KeyError, RuntimeError, OSError, UnicodeDecodeError, OverflowError, Exception) as _err:  # noqa: BLE001
            exact = False

        dec_est = ESTIMATED_DECODER_P1_BYTES.get(codec, 0) if include_p1_decoder else 0
        total_cost = len(patch) + HEADER_BYTES + dec_est
        saving = max(0.0, 1.0 - total_cost / raw_cost_bytes) if exact else 0.0

        verdicts.append(
            {
                "uid": sub["uid"],
                "name": sub["name"],
                "exact_match": exact,
                "restored_sha256_prefix": restored_sha[:16],
                "total_cost_bytes": total_cost,
            }
        )
        progs.append(
            ProgramBatchInput(
                uid=sub["uid"],
                name=sub["name"],
                cohort=sub["cohort"],
                track=domain,
                batch1_saving=saving,
                batch2_saving=saving,
                exact_all_24=exact,
                program_id=f"{sub['uid']}:{sub['cohort']}:{codec}",
            )
        )

    m3_res = compute_track_m3(progs)
    merged = merge_tracks_to_chain_row({domain: 1.0}, {domain: m3_res})
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    digest = hashlib.sha256(json.dumps(merged["rows"], sort_keys=True).encode()).hexdigest()[:16]
    return {
        "validator": validator_label,
        "elapsed_ms": elapsed_ms,
        "miners_passed": sum(1 for v in verdicts if v["exact_match"]),
        "miners_rejected": sum(1 for v in verdicts if not v["exact_match"]),
        "cheater_rejected": not verdicts[-1]["exact_match"],
        "sha256_verified": all(v["exact_match"] for v in verdicts[:-1]) and not verdicts[-1]["exact_match"],
        "verdicts": verdicts,
        "weight_row_digest": digest,
        "m3_res": m3_res,
        "merged": merged,
    }


@app.post("/api/challenge")
def api_challenge(req: ChallengeRequest) -> JSONResponse:
    old_b, new_b, domain, meta = _load_pair(req.dataset)
    suite = run_challenge_suite(old_b, new_b, domain)
    corrupt = demonstrate_corrupted_patch_rejection(old_b, new_b, domain)

    by_codec = {r["codec"]: r for r in suite}
    raw_cost = by_codec["raw"]["total_cost_p0_bytes"]
    if domain == "ai_weights":
        c1, c2 = "bitx_xor_bp", "ulp_zigzag_bp"
        p1 = encode_safetensors(old_b, new_b, c1, "zstd-3")
        p2 = encode_safetensors(old_b, new_b, c2, "zstd-3")
        # Miner 3 submits a valid zstd stream encoding a 1-bit silently tampered target
        tampered_new = bytearray(new_b)
        tampered_new[-17] ^= 0x01
        p3 = encode_safetensors(old_b, bytes(tampered_new), c2, "zstd-3")
        c3 = c2
    else:
        c1, c2 = "zstd_raw_delta", "zip_aligned_delta"
        p1 = encode_wheel_package(old_b, new_b, c1)
        p2 = encode_wheel_package(old_b, new_b, c2)
        p3_raw = bytearray(p2)
        p3_raw[min(len(p3_raw) - 1, len(p3_raw) // 2)] ^= 0xFF
        p3 = bytes(p3_raw)
        c3 = c2

    # If a codec in the benchmark suite itself failed verification (e.g. fault-injection test),
    # propagate that failure cleanly into the submission bytes so NO invalid candidate can win weight!
    miner_subs = [
        {"uid": 3, "name": f"Miner 1 · {c1} (既有强基线)", "cohort": 1, "codec": c1, "patch_bytes": p1 if by_codec[c1]["exact_match"] else b"CORRUPTED"},
        {"uid": 4, "name": f"Miner 2 · {c2} (新挑战者)", "cohort": 2, "codec": c2, "patch_bytes": p2 if by_codec[c2]["exact_match"] else b"CORRUPTED"},
        {"uid": 9, "name": "Miner 3 · 1-bit 静默篡改作弊", "cohort": 2, "codec": c3, "patch_bytes": p3},
    ]

    # Run TWO genuinely independent validator verification passes from raw patch bytes!
    val_a = _run_independent_validator("Validator A (独立复算节点 #1)", old_b, new_b, domain, miner_subs, raw_cost, req.include_p1_decoder)
    val_b = _run_independent_validator("Validator B (独立复算节点 #2)", old_b, new_b, domain, miner_subs, raw_cost, req.include_p1_decoder)
    consensus_ok = val_a["weight_row_digest"] == val_b["weight_row_digest"]

    validators = [
        {
            "validator": v["validator"],
            "elapsed_ms": v["elapsed_ms"],
            "miners_passed": v["miners_passed"],
            "miners_rejected": v["miners_rejected"],
            "sha256_verified": v["sha256_verified"],
            "cheater_rejected": v["cheater_rejected"],
            "weight_row_digest": v["weight_row_digest"],
            "consensus_match": consensus_ok,
        }
        for v in (val_a, val_b)
    ]

    return JSONResponse(
        {
            "dataset": req.dataset,
            "domain": domain,
            "meta": meta,
            "header_bytes": HEADER_BYTES,
            "include_p1_decoder": req.include_p1_decoder,
            "codecs": suite,
            "corruption_test": corrupt,
            "arena_adjudication": {
                "note": "本区由 Validator A 与 Validator B 分别独立执行两次真实解码、SHA-256 核验与 S7+M12+M3 权重计算后比对摘要（单对样例离线本地演示，非完整 24 家族全届考试）。",
                "m3_steps": val_a["m3_res"]["steps"],
                "weight_rows": val_a["merged"]["rows"],
                "validators": validators,
                "consensus_match": consensus_ok,
            },
        }
    )


@app.get("/api/incentives/presets")
def api_incentive_presets() -> dict:
    return preset_scenarios()


@app.post("/api/incentives/simulate")
def api_incentives_simulate(req: IncentiveSimRequest) -> JSONResponse:
    if req.preset:
        presets = preset_scenarios()
        if req.preset in presets:
            sc = presets[req.preset]
            tr = {
                k: (None if v is None else compute_track_m3([ProgramBatchInput(**p) for p in v]))
                for k, v in sc["tracks"].items()
            }
            mg = merge_tracks_to_chain_row(sc["track_budgets"], tr)
            return JSONResponse(
                {
                    "title": sc["title"],
                    "track_budgets": sc["track_budgets"],
                    "tracks": {
                        k: (None if v is None else {kk: vv for kk, vv in v.items() if not kk.endswith("_exact")})
                        for k, v in tr.items()
                    },
                    "global_row": mg,
                }
            )

    s_inc = req.incumbent_saving_pct / 100.0
    s_b1 = req.challenger_b1_pct / 100.0
    s_b2 = req.challenger_b2_pct / 100.0
    inc_deb = ProgramBatchInput(uid=3, name="Incumbent (UID 3)", cohort=1, track="deb", batch1_saving=s_inc, batch2_saving=s_inc)
    inc_whl = ProgramBatchInput(uid=3, name="Incumbent (UID 3)", cohort=1, track="wheel", batch1_saving=s_inc, batch2_saving=s_inc)
    chal_whl = ProgramBatchInput(
        uid=4,
        name="Challenger (UID 4)",
        cohort=2,
        track="wheel",
        batch1_saving=s_b1,
        batch2_saving=s_b2,
        exact_all_24=req.exact_all_24,
        hits_24=req.hits_24,
    )

    tracks_in: dict[str, list[ProgramBatchInput] | None] = {"wheel": [inc_whl, chal_whl], "deb": None}
    if not req.deb_vacant:
        deb_list = [inc_deb]
        if req.challenger_both_tracks:
            deb_list.append(
                ProgramBatchInput(
                    uid=4,
                    name="Challenger (UID 4)",
                    cohort=2,
                    track="deb",
                    batch1_saving=s_b1,
                    batch2_saving=s_b2,
                    exact_all_24=req.exact_all_24,
                    hits_24=req.hits_24,
                )
            )
        tracks_in["deb"] = deb_list

    tr = {k: (None if v is None else compute_track_m3(v)) for k, v in tracks_in.items()}
    budgets = {"deb": 0.50, "wheel": 0.50}
    mg = merge_tracks_to_chain_row(budgets, tr)
    return JSONResponse(
        {
            "title": "自定义 S7 + M12 + M3 交互模拟",
            "track_budgets": budgets,
            "tracks": {
                k: (None if v is None else {kk: vv for kk, vv in v.items() if not kk.endswith("_exact")})
                for k, v in tr.items()
            },
            "global_row": mg,
        }
    )


@app.post("/api/demand/simulate")
def api_demand_simulate(req: DemandSimRequest) -> JSONResponse:
    # Use exact Fractions so splitting total stake across k wallets conserves sum exactly (no IEEE-754 1/9 drift!)
    ai_q = Q(str(req.ai_support_tao))
    deb_q = Q(str(req.deb_support_tao))
    whl_q = Q(str(req.wheel_support_tao))
    single_snap = [
        [
            SnapshotSupport("enterprise_single", ai_q, {"ai_weights": Q(1)}),
            SnapshotSupport("deb_supporter", deb_q, {"pkg_deb": Q(1)}),
            SnapshotSupport("wheel_supporter", whl_q, {"pkg_wheel": Q(1)}),
        ]
    ]
    k_split = req.split_wallet_count
    part_ai_q = ai_q / k_split
    split_snap = [
        [SnapshotSupport(f"split_ai_{i}", part_ai_q, {"ai_weights": Q(1)}) for i in range(k_split)]
        + [
            SnapshotSupport("deb_supporter", deb_q, {"pkg_deb": Q(1)}),
            SnapshotSupport("wheel_supporter", whl_q, {"pkg_wheel": Q(1)}),
        ]
    ]

    agg_single = aggregate_time_averaged_support(single_snap)
    agg_split = aggregate_time_averaged_support(split_snap)

    prev = {"ai_weights": req.prev_ai_steered_pct / 100.0, "pkg_deb": 0.0, "pkg_wheel": 0.0, "general_transfer": 0.0} if req.apply_step_limit else None
    avail = {"pkg_deb": 24, "pkg_wheel": 24, "ai_weights": req.ai_available_families, "general_transfer": 24}

    res_single = allocate_demand_budgets(
        agg_single,
        mode=req.mode,
        prev_steered=prev,
        available_families=avail,
        max_step=0.05 if req.apply_step_limit else None,
    )
    res_split = allocate_demand_budgets(
        agg_split,
        mode=req.mode,
        prev_steered=prev,
        available_families=avail,
        max_step=0.05 if req.apply_step_limit else None,
    )

    max_diff = max(
        abs(res_single["domains"][d]["total_budget_pct"] - res_split["domains"][d]["total_budget_pct"])
        for d in res_single["domains"]
    )
    max_slot_diff = max(
        abs(res_single["domains"][d]["extra_research_slots"] - res_split["domains"][d]["extra_research_slots"])
        for d in res_single["domains"]
    )
    return JSONResponse(
        {
            "allocation": res_single,
            "split_wallet_stress_test": {
                "single_wallet_count": 1,
                "split_wallet_count": k_split,
                "single_ai_budget_pct": res_single["domains"]["ai_weights"]["total_budget_pct"],
                "split_ai_budget_pct": res_split["domains"]["ai_weights"]["total_budget_pct"],
                "single_ai_slots": res_single["domains"]["ai_weights"]["extra_research_slots"],
                "split_ai_slots": res_split["domains"]["ai_weights"]["extra_research_slots"],
                "max_abs_diff_pct": round(max_diff, 8),
                "max_slot_diff": max_slot_diff,
                "passed_invariance": max_diff == 0.0 and max_slot_diff == 0,
            },
            "signal_vs_chain_note": "演示使用本地模拟历史快照（无钱包连接）；需求信号仅冻结下一届研究任务预算，绝不直接改写链上评分或指定赢家。",
        }
    )


@app.post("/api/search")
def api_strategy_search() -> JSONResponse:
    return JSONResponse(run_controlled_strategy_search(DATA_DIR, min_decode_mb_s=80.0))
