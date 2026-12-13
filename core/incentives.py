"""Exact N2 S7 + M12 + M3 incentive reference engine & on-chain bridge model.

Key invariants verified by regression tests:
  1. Preserves historical records of inactive (active=False) incumbents during M3 dilution,
     routing their remaining accrued share to Owner Withheld (O) instead of transferring to challengers.
  2. Tracks historical shares by program_id or a stable local identity tuple,
     preventing UID reuse from inheriting an expired incumbent's historical share.
  3. Uses exact Fraction arithmetic and deterministic tie-break (commit_order, uid, program_id).
  4. Strictly validates all inputs (rejects NaN/Inf, negative budgets, unknown track keys, d0 <= 0)
     and uses explicit None for vacant tracks in merge_tracks_to_chain_row.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from fractions import Fraction as Q

HEADER_BYTES = 137
GAMMA = 64
FULL_BUDGET_SAVING = Q(1, 20)  # 5% net saving unlocks V(b) = 1.0


def _to_exact_fraction(val: float | Q, name: str) -> Q:
    if isinstance(val, Q):
        return val
    if type(val) is int:
        return Q(val)
    if not isinstance(val, float) or not math.isfinite(val):
        raise ValueError(f"{name} must be a finite number, got {val!r}")
    return Q(str(val))


@dataclass(frozen=True)
class ProgramBatchInput:
    """Single program performance on one track across two consecutive 24-item batches."""

    uid: int
    name: str
    cohort: int
    track: str
    batch1_saving: float | Q
    batch2_saving: float | Q
    exact_all_24: bool = True
    hits_24: int = 24
    min_window_hits: int = 6
    min_window_trimmed_pos: float = 0.05
    first_seen_hits_8: int = 8
    first_seen_min_win: int = 2
    active: bool = True
    commit_order: int = 0  # (confirmation_block, tx_index) ordering for exact tie-break
    program_id: str | None = None  # Immutable submission/commit identity (prevents UID reuse inheritance)


def passes_s7(p: ProgramBatchInput) -> tuple[bool, list[str]]:
    """Exact S7 specialist qualification gate check (independent of later identity expiry)."""
    reasons: list[str] = []
    if not math.isfinite(p.batch1_saving) or not math.isfinite(p.batch2_saving):
        reasons.append("non_finite_saving")
    if not math.isfinite(p.min_window_trimmed_pos):
        reasons.append("non_finite_window_mean")
    if p.exact_all_24 is not True:
        reasons.append("non_exact_restore")
    for name, maximum in (("hits_24", 24), ("min_window_hits", 6), ("first_seen_hits_8", 8), ("first_seen_min_win", 2)):
        value = getattr(p, name)
        if type(value) is not int or not 0 <= value <= maximum:
            reasons.append(f"invalid_{name}")
    if reasons:
        return False, reasons
    if p.hits_24 < 21:
        reasons.append(f"hits_24={p.hits_24}<21")
    if p.min_window_hits < 4:
        reasons.append(f"min_window_hits={p.min_window_hits}<4")
    if _to_exact_fraction(p.min_window_trimmed_pos, "min_window_trimmed_pos") < Q(1, 200):
        reasons.append(f"min_win_trimmed={p.min_window_trimmed_pos:.4f}<0.005")
    if p.first_seen_hits_8 < 6:
        reasons.append(f"first_seen_hits={p.first_seen_hits_8}<6")
    if p.first_seen_min_win < 1:
        reasons.append("first_seen_window_miss")
    return (len(reasons) == 0), reasons


def compute_batch_score_from_items(ref_bytes: list[int], cand_bytes: list[int]) -> dict:
    """Exact M12 single-batch score S = max(0, min(net_saving, min_w trimmed_mean_w)) on 24 items (4x6)."""
    if len(ref_bytes) != 24 or len(cand_bytes) != 24:
        raise ValueError("M12 requires exactly 24 items (4 windows x 6 items).")
    if any(r <= 0 for r in ref_bytes):
        raise ValueError("Reference costs must be strictly positive.")
    if any(c < 0 for c in cand_bytes):
        raise ValueError("Candidate costs must be non-negative.")

    window_means: list[Q] = []
    for w in range(4):
        sl = slice(w * 6, (w + 1) * 6)
        rates = [Q(r - c, r) for r, c in zip(ref_bytes[sl], cand_bytes[sl], strict=True)]
        best = max(rates)
        trimmed = (sum(rates) - best) / 5
        window_means.append(trimmed)

    worst_win = min(window_means)
    net_saving = Q(sum(ref_bytes) - sum(cand_bytes), sum(ref_bytes))
    score_q = max(Q(0), min(worst_win, net_saving))
    return {
        "window_trimmed_means": [round(float(x), 6) for x in window_means],
        "worst_window_mean": round(float(worst_win), 6),
        "net_byte_saving": round(float(net_saving), 6),
        "batch_score": round(float(score_q), 6),
        "batch_score_fraction": str(score_q),
    }


def v_budget(rel_cost: Q) -> Q:
    """Total allocatable track budget V(b) = min(1, (1 - b) / 0.05) for relative cost b in (0, 1]."""
    saving = Q(1) - rel_cost
    if saving <= 0:
        return Q(0)
    return min(Q(1), saving / FULL_BUDGET_SAVING)


def compute_track_m3(programs: list[ProgramBatchInput]) -> dict:
    """Exact N2 M12 + M3 cross-cohort share allocation for one track.

    Key Rules:
      1. S7 checks qualification; an inactive (active=False) historical record STILL anchors
         the track cost frontier b_curr during M3 dilution, and its remaining share is routed
         to Owner Withheld (O) AFTER M3 dilution (preventing windfall transfer to later challengers).
      2. Shares are keyed by program_id or (track, uid, cohort, commit_order, name)
         so a newly registered program reusing the same UID cannot inherit an expired winner's share.
      3. Exact Fraction parsing + deterministic tie-break (commit_order, uid, program_id).
    """
    evaluated = []
    by_cohort: dict[int, list[tuple[Q, ProgramBatchInput, str]]] = {}
    entries: dict[str, ProgramBatchInput] = {}
    for p in programs:
        pid = p.program_id
        if pid is None:
            pid = "local:" + json.dumps([p.track, p.uid, p.cohort, p.commit_order, p.name], separators=(",", ":"))
        if not isinstance(pid, str) or not pid.strip() or pid in entries:
            raise ValueError(f"Invalid or duplicate program_id: {pid!r}")
        entries[pid] = p
    if len({p.track for p in programs}) > 1:
        raise ValueError("M3 requires a single track.")
    for p in entries.values():
        if type(p.uid) is not int or p.uid < 0 or type(p.active) is not bool:
            raise ValueError("Invalid program UID or active status.")
        if type(p.cohort) is not int or type(p.commit_order) is not int:
            raise ValueError("Cohort and commit order must be integers.")

    for pid, p in sorted(
        entries.items(), key=lambda item: (item[1].cohort, item[1].commit_order, item[1].uid, item[0])
    ):
        ok, reasons = passes_s7(p)
        s1 = _to_exact_fraction(p.batch1_saving, "batch1_saving") if math.isfinite(p.batch1_saving) else Q(0)
        s2 = _to_exact_fraction(p.batch2_saving, "batch2_saving") if math.isfinite(p.batch2_saving) else Q(0)
        d_q = max(Q(0), min(s1, s2)) if ok else Q(0)
        if s1 >= 1 or s2 >= 1:
            raise ValueError("Savings must leave a strictly positive relative cost.")
        evaluated.append(
            {
                "program_id": pid,
                "uid": p.uid,
                "name": p.name,
                "cohort": p.cohort,
                "s7_pass": ok,
                "active": p.active,
                "s7_reasons": reasons,
                "batch1_saving": round(float(s1), 6),
                "batch2_saving": round(float(s2), 6),
                "two_batch_D": round(float(d_q), 6),
            }
        )
        if ok and d_q > 0:
            by_cohort.setdefault(p.cohort, []).append((d_q, p, pid))

    raw_shares_by_pid: dict[str, Q] = {}
    steps: list[dict] = []
    b_curr = Q(1)
    v_curr = Q(0)

    for cohort in sorted(by_cohort):
        # The canonical ID also breaks ties between two submissions from one UID.
        best_d, winner, win_pid = min(
            by_cohort[cohort], key=lambda item: (-item[0], item[1].commit_order, item[1].uid, item[2])
        )
        b_new = Q(1) - best_d

        if b_new < b_curr:
            v_new = v_budget(b_new)
            r = (b_new / b_curr) ** GAMMA
            for pid_k in list(raw_shares_by_pid):
                raw_shares_by_pid[pid_k] *= r
            new_alloc = max(Q(0), v_new - r * v_curr)
            raw_shares_by_pid[win_pid] = raw_shares_by_pid.get(win_pid, Q(0)) + new_alloc
            steps.append(
                {
                    "cohort": cohort,
                    "winner_uid": winner.uid,
                    "winner_program_id": win_pid,
                    "winner_name": winner.name,
                    "b_prev": round(float(b_curr), 6),
                    "b_new": round(float(b_new), 6),
                    "relative_improvement_d": round(float(Q(1) - b_new / b_curr), 6),
                    "retention_r": round(float(r), 6),
                    "v_prev": round(float(v_curr), 6),
                    "v_new": round(float(v_new), 6),
                    "new_share_pct": round(float(new_alloc * 100), 4),
                    "status": "record_improved" if winner.active else "record_improved_inactive_routed_to_O",
                }
            )
            b_curr = b_new
            v_curr = v_new
        else:
            steps.append(
                {
                    "cohort": cohort,
                    "winner_uid": winner.uid,
                    "winner_program_id": win_pid,
                    "winner_name": winner.name,
                    "b_prev": round(float(b_curr), 6),
                    "b_new": round(float(b_new), 6),
                    "relative_improvement_d": 0.0,
                    "retention_r": 1.0,
                    "v_prev": round(float(v_curr), 6),
                    "v_new": round(float(v_curr), 6),
                    "new_share_pct": 0.0,
                    "status": "no_record_improvement_zero_added",
                }
            )

    # Route inactive (deregistered / expired) program shares strictly to Owner Withheld (O)
    active_shares: dict[int, Q] = {}
    names: dict[int, str] = {}
    inactive_withheld = Q(0)
    for pid_k, s_q in raw_shares_by_pid.items():
        champion = entries[pid_k]
        if champion.active:
            u = champion.uid
            active_shares[u] = active_shares.get(u, Q(0)) + s_q
            names[u] = champion.name
        else:
            inactive_withheld += s_q

    allocated_active = sum(active_shares.values(), Q(0))
    withheld_o = max(Q(0), Q(1) - allocated_active)

    return {
        "evaluated": evaluated,
        "steps": steps,
        "track_shares_pct": {str(u): round(float(s * 100), 4) for u, s in sorted(active_shares.items())},
        "track_shares_exact": active_shares,
        "inactive_routed_to_O_pct": round(float(inactive_withheld * 100), 4),
        "names": names,
        "withheld_O_pct": round(float(withheld_o * 100), 4),
        "withheld_O_exact": withheld_o,
        "final_relative_cost_b": round(float(b_curr), 6),
        "total_allocated_pct": round(float(allocated_active * 100), 4),
    }


def merge_tracks_to_chain_row(
    track_budgets: Mapping[str, float | Q],
    track_results: Mapping[str, dict | None],
    owner_uid: int = 0,
    theta_mainnet: float = 0.005618583,
    assumed_d0: float = 0.01,
) -> dict:
    """Combine per-track suggested weights into one normalized global weight row + u16 encoding + MinerBurned diagnostics."""
    if not track_budgets:
        raise ValueError("track_budgets cannot be empty.")
    if type(owner_uid) is not int or owner_uid < 0:
        raise ValueError("Invalid Owner UID.")
    if not math.isfinite(assumed_d0) or assumed_d0 <= 0 or assumed_d0 >= 1:
        raise ValueError("assumed_d0 must be finite in (0, 1).")
    if not math.isfinite(theta_mainnet) or theta_mainnet < 0:
        raise ValueError("theta_mainnet must be finite and non-negative.")

    budgets_q: dict[str, Q] = {}
    for trk, w in track_budgets.items():
        wq = _to_exact_fraction(w, f"track_budgets[{trk}]")
        if wq < 0:
            raise ValueError(f"Negative track budget not allowed: {trk}={w}")
        budgets_q[trk] = wq

    b_sum = sum(budgets_q.values(), Q(0))
    if b_sum <= 0:
        raise ValueError("Sum of track budgets must be strictly positive.")

    # Reject unknown track keys in track_results (prevents silent pkg_deb vs deb mismatch bug!)
    unknown_keys = set(track_results.keys()) - set(track_budgets.keys())
    if unknown_keys:
        raise ValueError(f"Unknown track keys in track_results: {sorted(unknown_keys)} not in {sorted(track_budgets)}")
    missing = track_budgets.keys() - track_results.keys()
    if missing:
        raise ValueError(f"Missing track results: {sorted(missing)}. Use None for a vacant track.")

    global_q: dict[int, Q] = {owner_uid: Q(0)}
    names: dict[int, str] = {owner_uid: "Owner Withheld (O)"}

    for trk, w_raw in budgets_q.items():
        w_q = w_raw / b_sum
        res = track_results[trk]
        if res is None:
            global_q[owner_uid] += w_q
            continue
        if "track_shares_exact" not in res or "withheld_O_exact" not in res:
            raise ValueError(f"Invalid track result for {trk}")
        if not isinstance(res["track_shares_exact"], dict):
            raise TypeError("Expected a mapping of miner shares.")
        withheld = _to_exact_fraction(res["withheld_O_exact"], "withheld_O_exact")
        shares = {uid: _to_exact_fraction(s, "track share") for uid, s in res["track_shares_exact"].items()}
        if any(type(uid) is not int or uid < 0 or uid == owner_uid for uid in shares):
            raise ValueError(f"Invalid miner UID in {trk}")
        if withheld < 0 or any(s < 0 for s in shares.values()) or withheld + sum(shares.values()) != 1:
            raise ValueError(f"Track shares including withheld must be non-negative and sum to one in {trk}")
        if w_q == 0:
            continue
        global_q[owner_uid] += w_q * withheld
        for uid, s_q in shares.items():
            global_q[uid] = global_q.get(uid, Q(0)) + w_q * s_q
            names[uid] = res.get("names", {}).get(uid, f"UID {uid}")

    if sum(global_q.values(), Q(0)) != 1:
        raise ValueError("The total weight including Owner must equal one.")
    max_q = max(global_q.values())
    # Round-to-nearest-even (Python round on exact Fraction!) matching Subtensor quantization precision
    u16_row = {u: round(v / max_q * 65535) for u, v in sorted(global_q.items())}
    u16_sum = sum(u16_row.values())

    # Form the ratio of Hill gates before converting to float. Both gates can
    # otherwise underflow to zero even when their ratio is close to one.
    burn = global_q[owner_uid]
    d0 = _to_exact_fraction(assumed_d0, "assumed_d0")
    theta = _to_exact_fraction(theta_mainnet, "theta_mainnet")
    ratio = (1 - burn) / (1 - d0 * burn)
    retention = ratio**4 * (d0**3 + theta**3) / ((d0 * ratio) ** 3 + theta**3) if ratio else Q(0)

    rows = []
    for u in sorted(global_q):
        rows.append(
            {
                "uid": u,
                "name": names.get(u, f"UID {u}"),
                "suggested_weight_pct": round(float(global_q[u] * 100), 4),
                "u16_weight": u16_row[u],
                "u16_normalized_pct": round(100.0 * u16_row[u] / u16_sum, 4),
            }
        )

    return {
        "rows": rows,
        "miner_burned_ratio_pct": round(float(burn * 100), 2),
        "dtao_hill_gate_tao_retention_at_d0_1pct": round(float(retention * 100), 2),
        "disclaimer": "Suggested weight row != actual paid Alpha or TAO; actual payout depends on Yuma3 clipping, MinerBurned Hill gate, and AMM liquidity.",
    }


def preset_scenarios() -> dict[str, dict]:
    """Verified N2 reference presets matching Diffgolf/studies/market/current_cases.csv."""
    return {
        "n2_worked_45_52": {
            "title": "N2 经典手算（100k→90k→89,150 B：新人得 45.52% 科内 / 22.76% 全域）",
            "mode": "n2_baseline",
            "track_budgets": {"deb": 0.50, "wheel": 0.50},
            "tracks": {
                "deb": [asdict(ProgramBatchInput(uid=3, name="Incumbent (UID 3)", cohort=1, track="deb", batch1_saving=0.10, batch2_saving=0.10))],
                "wheel": [
                    asdict(ProgramBatchInput(uid=3, name="Incumbent (UID 3)", cohort=1, track="wheel", batch1_saving=0.10, batch2_saving=0.10)),
                    asdict(ProgramBatchInput(uid=4, name="Challenger (UID 4)", cohort=2, track="wheel", batch1_saving=0.1085, batch2_saving=0.1085)),
                ],
            },
        },
        "duplicate_zero_gain": {
            "title": "重复提交 / 抄袭复现（不降低成本 → 新增份额严格 0%）",
            "mode": "n2_baseline",
            "track_budgets": {"deb": 0.50, "wheel": 0.50},
            "tracks": {
                "deb": [asdict(ProgramBatchInput(uid=3, name="Original (UID 3)", cohort=1, track="deb", batch1_saving=0.10, batch2_saving=0.10))],
                "wheel": [
                    asdict(ProgramBatchInput(uid=3, name="Original (UID 3)", cohort=1, track="wheel", batch1_saving=0.10, batch2_saving=0.10)),
                    asdict(ProgramBatchInput(uid=9, name="Clone Copycat (UID 9)", cohort=2, track="wheel", batch1_saving=0.10, batch2_saving=0.10)),
                ],
            },
        },
        "cross_period_regression": {
            "title": "跨期退化（第 1 批过拟合 12%，第 2 批跌回 8% → M12 取小拦住）",
            "mode": "n2_baseline",
            "track_budgets": {"deb": 0.50, "wheel": 0.50},
            "tracks": {
                "deb": [asdict(ProgramBatchInput(uid=3, name="Incumbent (UID 3)", cohort=1, track="deb", batch1_saving=0.10, batch2_saving=0.10))],
                "wheel": [
                    asdict(ProgramBatchInput(uid=3, name="Incumbent (UID 3)", cohort=1, track="wheel", batch1_saving=0.10, batch2_saving=0.10)),
                    asdict(ProgramBatchInput(uid=7, name="Overfit Challenger (UID 7)", cohort=2, track="wheel", batch1_saving=0.12, batch2_saving=0.08)),
                ],
            },
        },
        "same_cohort_race": {
            "title": "同届双雄竞争（UID 4 省 10.85% vs UID 5 省 10.84%：展示 N2 赢家通吃与反例）",
            "mode": "n2_baseline",
            "track_budgets": {"deb": 0.50, "wheel": 0.50},
            "tracks": {
                "deb": [asdict(ProgramBatchInput(uid=3, name="Incumbent (UID 3)", cohort=1, track="deb", batch1_saving=0.10, batch2_saving=0.10))],
                "wheel": [
                    asdict(ProgramBatchInput(uid=3, name="Incumbent (UID 3)", cohort=1, track="wheel", batch1_saving=0.10, batch2_saving=0.10)),
                    asdict(ProgramBatchInput(uid=4, name="Dev A (UID 4, 89,150 B)", cohort=2, track="wheel", batch1_saving=0.1085, batch2_saving=0.1085)),
                    asdict(ProgramBatchInput(uid=5, name="Dev B (UID 5, 89,160 B)", cohort=2, track="wheel", batch1_saving=0.1084, batch2_saving=0.1084)),
                ],
            },
        },
        "vacant_deb_hill_warning": {
            "title": "deb 科空缺（50% 归 O 扣留 + 触发 dTAO MinerBurned 警报）",
            "mode": "n2_baseline",
            "track_budgets": {"deb": 0.50, "wheel": 0.50},
            "tracks": {
                "deb": None,
                "wheel": [
                    asdict(ProgramBatchInput(uid=3, name="Incumbent (UID 3)", cohort=1, track="wheel", batch1_saving=0.10, batch2_saving=0.10)),
                    asdict(ProgramBatchInput(uid=4, name="Challenger (UID 4)", cohort=2, track="wheel", batch1_saving=0.1085, batch2_saving=0.1085)),
                ],
            },
        },
    }
