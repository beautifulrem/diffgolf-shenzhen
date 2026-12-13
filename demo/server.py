"""Offline FastAPI backend for the Diffgolf Shenzhen Track 1 interactive demo.

100% offline, zero external CDN/API/wallet dependencies, sub-second real compression
and SHA-256 verification. Core logic lives cleanly in core/ (reusable for future subnet).
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import time
from fractions import Fraction as Q
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from core.codecs import (
    ESTIMATED_DECODER_P1_BYTES,
    HEADER_BYTES,
    decode_safetensors,
    decode_wheel_package,
    demonstrate_corrupted_patch_rejection,
    encode_safetensors,
    encode_wheel_package,
    load_verified_pair,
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
ILLUSTRATIONS = ("silos_hero", "roles_ecosystem", "adaptive_steering")

logger = logging.getLogger(__name__)
app = FastAPI(title="Diffgolf Shenzhen Track 1 Demo", version="1.0.0")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
    # Pydantic echoes invalid inputs. JSONResponse cannot encode raw NaN or Infinity.
    errors = jsonable_encoder(exc.errors(), custom_encoder={float: lambda x: x if math.isfinite(x) else str(x)})
    return JSONResponse({"detail": errors}, status_code=422)


class DemoRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, strict=True)


class ChallengeRequest(DemoRequest):
    dataset: str = Field(default="ai_bf16_train", pattern="^(ai_bf16_train|ai_bf16_holdout|ai_f16_transfer|pkg_wheel)$")
    include_p1_decoder: bool = False


class IncentiveSimRequest(DemoRequest):
    preset: str | None = None
    incumbent_saving_pct: float = Field(default=10.0, ge=0.0, le=90.0)
    challenger_b1_pct: float = Field(default=10.85, ge=-20.0, le=95.0)
    challenger_b2_pct: float = Field(default=10.85, ge=-20.0, le=95.0)
    exact_all_24: bool = True
    hits_24: int = Field(default=24, ge=0, le=24)
    deb_vacant: bool = False
    challenger_both_tracks: bool = False


class DemandSimRequest(DemoRequest):
    mode: str = Field(default="shenzhen_steered", pattern="^(shenzhen_steered|n2_baseline)$")
    ai_support_tao: float = Field(default=10_000.0, ge=0.0, le=500_000.0)
    deb_support_tao: float = Field(default=0.0, ge=0.0, le=500_000.0)
    wheel_support_tao: float = Field(default=0.0, ge=0.0, le=500_000.0)
    split_wallet_count: int = Field(default=1, ge=1, le=200)
    ai_available_families: int = Field(default=24, ge=0, le=100)
    apply_step_limit: bool = False
    prev_ai_steered_pct: float = Field(default=0.0, ge=0.0, le=20.0)


def _load_pair(dataset: str) -> tuple[bytes, bytes, str, dict]:
    try:
        old, new, meta = load_verified_pair(DATA_DIR, dataset)
    except (OSError, KeyError, ValueError) as exc:
        raise HTTPException(503, "Dataset integrity verification failed") from exc
    return old, new, "pkg_wheel" if dataset == "pkg_wheel" else "ai_weights", meta


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/illustrations/{name}.jpg")
def illustration(name: str) -> FileResponse:
    if name not in ILLUSTRATIONS:
        raise HTTPException(status_code=404)
    return FileResponse(ROOT_DIR / "docs" / "figures" / f"illus_{name}.jpg")


@app.get("/proposal.pdf")
def proposal() -> FileResponse:
    return FileResponse(ROOT_DIR / "docs/Diffgolf_Proposal_Shenzhen.pdf")


@app.get("/deck.pdf")
def pitch_deck() -> FileResponse:
    return FileResponse(ROOT_DIR / "presentation/Diffgolf_Shenzhen_Deck.pdf")


@app.get("/demo.mp4")
def demo_video() -> FileResponse:
    return FileResponse(ROOT_DIR / "media/diffgolf_shenzhen_demo.mp4")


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
        error = None
        try:
            if domain == "ai_weights":
                restored = decode_safetensors(old_b, patch, codec, "zstd-3")
            else:
                restored = decode_wheel_package(old_b, patch, codec)
            restored_sha = sha256_hex(restored)
            exact = restored == new_b and restored_sha == expected_sha and sub.get("suite_ok", True)
        except Exception as exc:
            # Every demo submission, including the one-bit tamper, is a valid stream.
            logger.exception("Decoder failed for %s on UID %s", validator_label, sub["uid"])
            error = type(exc).__name__

        dec_est = ESTIMATED_DECODER_P1_BYTES.get(codec, 0) if include_p1_decoder else 0
        total_cost = len(patch) + HEADER_BYTES + dec_est
        saving = Q(max(0, raw_cost_bytes - total_cost), raw_cost_bytes) if exact else Q(0)

        verdicts.append(
            {
                "uid": sub["uid"],
                "name": sub["name"],
                "codec": codec,
                "patch_sha256": sha256_hex(patch),
                "restored_sha256": restored_sha,
                "execution_error": error,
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
    execution_ok = all(v["execution_error"] is None for v in verdicts)
    cheater_rejected = verdicts[-1]["execution_error"] is None and not verdicts[-1]["exact_match"]
    verification_ok = cheater_rejected and any(v["exact_match"] for v in verdicts[:-1])
    decision = {"verdicts": verdicts, "rows": merged["rows"], "expected_sha256": expected_sha}
    digest = hashlib.sha256(json.dumps(decision, sort_keys=True).encode()).hexdigest()
    return {
        "validator": validator_label,
        "elapsed_ms": elapsed_ms,
        "miners_passed": sum(1 for v in verdicts if v["exact_match"]),
        "miners_rejected": sum(1 for v in verdicts if not v["exact_match"]),
        "execution_ok": execution_ok,
        "verification_ok": verification_ok,
        "cheater_rejected": cheater_rejected,
        "sha256_verified": all(v["exact_match"] for v in verdicts[:-1]) and cheater_rejected,
        "verdicts": verdicts,
        "weight_row_digest": digest[:16],
        "decision_sha256": digest,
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
        tampered_new = bytearray(new_b)
        tampered_new[len(new_b) // 2] ^= 0x01
        c3 = "zstd_raw_delta"
        p3 = encode_wheel_package(old_b, bytes(tampered_new), c3)

    # Keep the original bytes for independent verification. A failed benchmark
    # disqualifies only that submission, without manufacturing a decoder error.
    miner_subs = [
        {
            "uid": 3,
            "name": f"Miner 1 · {c1} (既有强基线)",
            "cohort": 1,
            "codec": c1,
            "patch_bytes": p1,
            "suite_ok": by_codec[c1]["exact_match"],
        },
        {
            "uid": 4,
            "name": f"Miner 2 · {c2} (新挑战者)",
            "cohort": 2,
            "codec": c2,
            "patch_bytes": p2,
            "suite_ok": by_codec[c2]["exact_match"],
        },
        {"uid": 9, "name": "Miner 3 · 1-bit 静默篡改作弊", "cohort": 2, "codec": c3, "patch_bytes": p3},
    ]

    # Run TWO genuinely independent validator verification passes from raw patch bytes!
    def validate(label: str) -> dict:
        try:
            return _run_independent_validator(label, old_b, new_b, domain, miner_subs, raw_cost, req.include_p1_decoder)
        except Exception as exc:
            logger.exception("Adjudication failed for %s", label)
            return {
                "validator": label,
                "elapsed_ms": 0.0,
                "miners_passed": 0,
                "miners_rejected": 0,
                "execution_ok": False,
                "verification_ok": False,
                "sha256_verified": False,
                "cheater_rejected": False,
                "weight_row_digest": "ERROR",
                "runtime_error": type(exc).__name__,
            }

    val_a = validate("Validator A (独立复算节点 #1)")
    val_b = validate("Validator B (独立复算节点 #2)")
    execution_ok = val_a["execution_ok"] and val_b["execution_ok"]
    verification_ok = val_a["verification_ok"] and val_b["verification_ok"]

    # Compare every deterministic result, including the full hash and exact
    # rational scores. Local timing and validator labels necessarily differ.
    def decision(result: dict) -> dict:
        return {k: v for k, v in result.items() if k not in ("validator", "elapsed_ms")}

    consensus_ok = execution_ok and decision(val_a) == decision(val_b)
    if not execution_ok:
        status = "VALIDATOR_RUNTIME_ERROR"
    elif not consensus_ok:
        status = "CONSENSUS_DIVERGENCE"
    elif not verification_ok:
        status = "NO_VALID_CANDIDATE" if val_a["cheater_rejected"] else "REJECTED_INVALID_PATCH"
    else:
        status = "VERIFIED"

    validators = [
        {
            "validator": v["validator"],
            "elapsed_ms": v["elapsed_ms"],
            "miners_passed": v["miners_passed"],
            "miners_rejected": v["miners_rejected"],
            "sha256_verified": v["sha256_verified"],
            "cheater_rejected": v["cheater_rejected"],
            "weight_row_digest": v["weight_row_digest"],
            "execution_ok": v["execution_ok"],
            "verification_ok": v["verification_ok"],
            "runtime_error": v.get("runtime_error"),
            "verdicts": v.get("verdicts", []),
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
                "note": "双验证者独立解码、核验 SHA-256 并计算权重。仅在验真通过且裁决一致时返回奖励行。本地演示每科仅用一对样例，未执行完整 24 家族考试。",
                "execution_ok": execution_ok,
                "verification_ok": verification_ok,
                "adjudication_status": status,
                "m3_steps": val_a["m3_res"]["steps"] if status == "VERIFIED" else [],
                "weight_rows": val_a["merged"]["rows"] if status == "VERIFIED" else [],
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

    s_inc = Q(str(req.incumbent_saving_pct)) / 100
    s_b1 = Q(str(req.challenger_b1_pct)) / 100
    s_b2 = Q(str(req.challenger_b2_pct)) / 100
    inc_deb = ProgramBatchInput(
        uid=3, name="Incumbent (UID 3)", cohort=1, track="deb", batch1_saving=s_inc, batch2_saving=s_inc
    )
    inc_whl = ProgramBatchInput(
        uid=3, name="Incumbent (UID 3)", cohort=1, track="wheel", batch1_saving=s_inc, batch2_saving=s_inc
    )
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

    prev = {"ai_weights": Q(str(req.prev_ai_steered_pct)) / 100} if req.apply_step_limit else None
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
