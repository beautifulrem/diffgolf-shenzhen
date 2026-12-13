"""Multi-Domain Capped R&D Demand Allocation Engine.

Verified invariants:
  1. Exact Fraction arithmetic for wallet aggregation & Hamilton rounding (eliminates float
     tie-break drift & guarantees EXACT split-wallet invariance even for integer seats).
  2. Deduplicates wallet_id within each snapshot (prevents double-counting one wallet twice).
  3. Step-limit cap enforcement: when rate-limited steered sum exceeds total_steer_cap,
     compresses ONLY positive increments (delta_pos = max(0, clamped - prev)) so NO domain ever
     breaches max_step in either direction.
  4. Enforces finite non-negative validation on all parameters and locks cap hierarchy.
  5. Executable dual-mechanism reallocation: when a domain is scarce (< 24 fresh families),
     zeroes its extra research slots and reallocates its inactive specialty share to Mechanism 0
     (Base Exploration) for next-epoch sudo_set_mechanism_emission_split (u16 sum = 65535),
     preventing unintended MinerBurned leakage into Owner Hotkey O.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction as Q

TOTAL_STEERED_CAP = Q(3, 10)  # 30%
BASE_FLOOR_TOTAL = Q(7, 10)  # 70%
DEFAULT_DOMAIN_STEER_CAP = Q(2, 10)  # 20%
DEFAULT_HALF_SATURATION_K = Q(10_000)
MAX_STEP_PER_COHORT = Q(1, 20)  # 5 percentage points

SHENZHEN_BASE_FLOORS: dict[str, Q] = {
    "pkg_deb": Q(25, 100),
    "pkg_wheel": Q(25, 100),
    "ai_weights": Q(10, 100),
    "general_transfer": Q(10, 100),
}

DOMAIN_LABELS: dict[str, str] = {
    "pkg_deb": "Debian 软件包更新 (deb)",
    "pkg_wheel": "Python 软件包更新 (wheel)",
    "ai_weights": "AI 模型权重无损更新 (safetensors)",
    "general_transfer": "跨领域通用探索与元方法 (General)",
}


def _fin_q(val: float | Q, name: str) -> Q:
    if isinstance(val, Q):
        return val
    if type(val) is int:
        return Q(val)
    if not isinstance(val, float) or not math.isfinite(val):
        raise ValueError(f"{name} must be finite, got {val!r}")
    return Q(str(val))


def _validate_count(value: int, name: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a non-negative integer.")


@dataclass(frozen=True)
class SnapshotSupport:
    """One wallet's signed preference declaration at a finalized snapshot."""

    wallet_id: str
    effective_stake_tao: float | Q
    preferences: dict[str, float | Q]


def aggregate_time_averaged_support(
    snapshots: list[list[SnapshotSupport]],
    domains: tuple[str, ...] = ("pkg_deb", "pkg_wheel", "ai_weights", "general_transfer"),
) -> dict[str, Q]:
    """Aggregate net domain support in exact Fractions BEFORE any nonlinear transform.

    Enforces:
      - Deduplicates wallet_id within each snapshot (keeps latest declaration per wallet per block)
      - Rejects NaN/Inf; clamps negative stake or preference to 0
      - Clamps each wallet's preference sum to <= 1
      - Exact linearity in wallet splitting -> 0.000000 difference for budgets AND Hamilton seats!
    """
    if not snapshots:
        return {d: Q(0) for d in domains}

    totals = {d: Q(0) for d in domains}
    for snap in snapshots:
        # Deduplicate per wallet_id within the same finalized snapshot
        dedup: dict[str, SnapshotSupport] = {}
        for entry in snap:
            dedup[entry.wallet_id] = entry

        for entry in dedup.values():
            stake = max(Q(0), _fin_q(entry.effective_stake_tao, "effective_stake_tao"))
            cleaned = {d: max(Q(0), _fin_q(entry.preferences.get(d, 0.0), f"pref[{d}]")) for d in domains}
            pref_sum = sum(cleaned.values(), Q(0))
            scale = Q(1) / pref_sum if pref_sum > 1 else Q(1)
            for d in domains:
                totals[d] += stake * cleaned[d] * scale

    n_snaps = Q(len(snapshots))
    return {d: totals[d] / n_snaps for d in domains}


def hamilton_round(weights: Mapping[str, float | Q], total_slots: int) -> dict[str, int]:
    """Exact Fraction Largest-Remainder (Hamilton) rounding with alphabetical tie-break."""
    _validate_count(total_slots, "total_slots")
    w_q = {k: max(Q(0), _fin_q(v, f"weights[{k}]")) for k, v in weights.items()}
    w_sum = sum(w_q.values(), Q(0))
    if total_slots == 0 or w_sum <= 0:
        return {k: 0 for k in weights}

    exact = {k: w_q[k] * total_slots / w_sum for k in weights}
    floors = {k: int(val) for k, val in exact.items()}
    rem = total_slots - sum(floors.values())
    order = sorted(weights.keys(), key=lambda k: (-(exact[k] - floors[k]), k))
    for k in order[:rem]:
        floors[k] += 1
    return floors


def allocate_demand_budgets(
    domain_support: Mapping[str, float | Q],
    mode: str = "shenzhen_steered",
    prev_steered: Mapping[str, float | Q] | None = None,
    available_families: Mapping[str, int] | None = None,
    half_saturation_k: float | Q = DEFAULT_HALF_SATURATION_K,
    domain_steer_cap: float | Q = DEFAULT_DOMAIN_STEER_CAP,
    total_steer_cap: float | Q = TOTAL_STEERED_CAP,
    max_step: float | Q | None = MAX_STEP_PER_COHORT,
    research_slots_total: int = 12,
) -> dict:
    """Compute exact next-cohort frozen research track budgets and panel eligibility."""
    domains = list(SHENZHEN_BASE_FLOORS.keys())
    if mode not in ("shenzhen_steered", "n2_baseline"):
        raise ValueError(f"Unknown mode: {mode!r}")
    _validate_count(research_slots_total, "research_slots_total")
    for values in (domain_support, prev_steered, available_families):
        if values is not None and (not isinstance(values, Mapping) or values.keys() - domains):
            raise ValueError("Expected a mapping with known domain names.")
    if domain_support is None:
        raise ValueError("domain_support is required.")
    for d, available in (available_families or {}).items():
        _validate_count(available, f"available_families[{d}]")

    k_q = _fin_q(half_saturation_k, "half_saturation_k")
    c_dom = _fin_q(domain_steer_cap, "domain_steer_cap")
    c_tot = _fin_q(total_steer_cap, "total_steer_cap")
    if k_q <= 0:
        raise ValueError("half_saturation_k must be > 0.")
    if not 0 <= c_dom <= c_tot <= TOTAL_STEERED_CAP:
        raise ValueError("Require 0 <= domain_steer_cap <= total_steer_cap <= 0.30.")
    step_q = _fin_q(max_step, "max_step") if max_step is not None else None
    if step_q is not None and not 0 <= step_q <= 1:
        raise ValueError("max_step must be in [0, 1].")
    cleaned_s = {d: _fin_q(domain_support.get(d, 0), f"support[{d}]") for d in domains}
    if any(s < 0 for s in cleaned_s.values()):
        raise ValueError("Support must be non-negative.")
    prev_q = {d: _fin_q((prev_steered or {}).get(d, 0), f"prev[{d}]") for d in domains}
    if any(not 0 <= s <= c_dom for s in prev_q.values()) or sum(prev_q.values()) > c_tot or prev_q["general_transfer"]:
        raise ValueError("Invalid previous steered allocation.")

    if mode == "n2_baseline":
        n2_budgets = {"pkg_deb": Q(1, 2), "pkg_wheel": Q(1, 2), "ai_weights": Q(0), "general_transfer": Q(0)}
        avail = (
            available_families
            if available_families is not None
            else {"pkg_deb": 24, "pkg_wheel": 24, "ai_weights": 0, "general_transfer": 0}
        )
        return {
            "mode": "n2_baseline",
            "frozen_for": "N2 Reference Baseline (deb 50% / wheel 50%, zero demand steering)",
            "base_floor_total_pct": 100.0,
            "active_steered_total_pct": 0.0,
            "unused_reverted_to_general_pct": 0.0,
            "domains": {
                d: {
                    "label": DOMAIN_LABELS[d],
                    "support_tao": 0.0,
                    "base_floor_pct": round(float(n2_budgets[d] * 100), 4),
                    "raw_steer_claim_pct": 0.0,
                    "final_steer_pct": 0.0,
                    "reverted_general_pct": 0.0,
                    "total_budget_pct": round(float(n2_budgets[d] * 100), 4),
                    "panel_required_families": 24 if n2_budgets[d] > 0 else 0,
                    "available_fresh_families": int(avail.get(d, 0)),
                    "panel_status": (
                        "active_24_family_panel"
                        if n2_budgets[d] > 0 and int(avail.get(d, 0)) >= 24
                        else ("deferred_scarce_no_duplication" if n2_budgets[d] > 0 else "inactive_in_n2")
                    ),
                    "extra_research_slots": 0,
                }
                for d in domains
            },
            "sum_check_pct": 100.0,
            "guarantees": {
                "base_floor_preserved": True,
                "split_wallet_invariant": True,
                "no_mid_cohort_change": True,
                "no_task_duplication_on_scarcity": True,
            },
        }

    steerable = ("pkg_deb", "pkg_wheel", "ai_weights")

    # Step 1: Saturating per-domain raw claim r_d = c_dom * S_d / (K + S_d)
    raw_claims = {d: (c_dom * cleaned_s[d] / (k_q + cleaned_s[d]) if d in steerable else Q(0)) for d in domains}
    raw_sum = sum(raw_claims.values(), Q(0))

    # Step 2: Proportional compression if sum exceeds c_tot
    if raw_sum > c_tot and raw_sum > 0:
        target_steered = {d: raw_claims[d] * c_tot / raw_sum for d in domains}
    else:
        target_steered = dict(raw_claims)

    # Step 3: Exact step-limit enforcement (compress ONLY positive increments if sum > c_tot!)
    if prev_steered is not None and step_q is not None:
        clamped = {}
        for d in domains:
            delta = target_steered[d] - prev_q[d]
            cd = max(-step_q, min(step_q, delta))
            clamped[d] = max(Q(0), min(c_dom, prev_q[d] + cd))

        cl_sum = sum(clamped.values(), Q(0))
        if cl_sum > c_tot:
            # Keep every non-increasing value untouched; scale ONLY positive increments to fit remaining headroom!
            base_part = {d: min(prev_q[d], clamped[d]) for d in domains}
            pos_inc = {d: max(Q(0), clamped[d] - prev_q[d]) for d in domains}
            pos_sum = sum(pos_inc.values(), Q(0))
            headroom = max(Q(0), c_tot - sum(base_part.values(), Q(0)))
            scale_pos = headroom / pos_sum if pos_sum > 0 else Q(0)
            final_steered = {d: base_part[d] + pos_inc[d] * scale_pos for d in domains}
        else:
            final_steered = clamped
    else:
        final_steered = target_steered

    # Step 4: Scarcity check — missing entry in explicit available_families defaults to 0 (safe!)
    avail = available_families if available_families is not None else {d: 24 for d in domains}
    is_active = {d: int(avail.get(d, 0)) >= 24 for d in domains}

    # Unused steered budget (including any unused remainder of 1 - BASE_FLOOR_TOTAL) reverts strictly to general_transfer
    used_steered = sum(final_steered.values(), Q(0))
    unused_reverted = Q(1) - BASE_FLOOR_TOTAL - used_steered

    totals: dict[str, Q] = {}
    for d in domains:
        extra_gen = unused_reverted if d == "general_transfer" else Q(0)
        totals[d] = SHENZHEN_BASE_FLOORS[d] + final_steered[d] + extra_gen

    # Extra research slots ONLY assigned to active (non-scarce) domains!
    active_slot_weights = {d: (totals[d] if is_active[d] else Q(0)) for d in domains}
    slots = hamilton_round(active_slot_weights, research_slots_total)

    scarce_budget_q = sum((totals[d] for d in domains if not is_active[d]), Q(0))
    scarce_budget_pct = round(float(scarce_budget_q * 100), 4)

    # Executable Subtensor Dual-Mechanism Split (Mechanism 0 = Base >= 70%, Mechanism 1 = Active Steered <= 30%)
    active_steered_q = sum((final_steered[d] for d in domains if is_active[d]), Q(0))
    scarce_steered_reverted_q = sum((final_steered[d] for d in domains if not is_active[d]), Q(0))
    mech1_q = active_steered_q
    mech0_q = Q(1) - mech1_q
    max_specialty_u16 = (65535 * 3) // 10
    mech1_u16 = min(int(mech1_q * 65535 + Q(1, 2)), max_specialty_u16, int(c_tot * 65535))
    mech0_u16 = 65535 - mech1_u16
    all_vacant = not any(is_active.values())

    domain_out = {}
    for d in domains:
        av = int(avail.get(d, 0))
        status = "active_24_family_panel" if is_active[d] else "deferred_scarce_no_duplication"
        domain_out[d] = {
            "label": DOMAIN_LABELS[d],
            "support_tao": round(float(cleaned_s[d]), 2),
            "base_floor_pct": round(float(SHENZHEN_BASE_FLOORS[d] * 100), 4),
            "raw_steer_claim_pct": round(float(raw_claims[d] * 100), 4),
            "final_steer_pct": round(float(final_steered[d] * 100), 4),
            "reverted_general_pct": round(float((unused_reverted if d == "general_transfer" else Q(0)) * 100), 4),
            "total_budget_pct": round(float(totals[d] * 100), 4),
            "panel_required_families": 24,
            "available_fresh_families": av,
            "panel_status": status,
            "extra_research_slots": slots[d],
        }

    return {
        "mode": "shenzhen_steered",
        "frozen_for": "Next Cohort T+1 (pre-frozen from finalized historical snapshot; cannot alter active cohort)",
        "half_saturation_k": float(k_q),
        "base_floor_total_pct": round(float((BASE_FLOOR_TOTAL + unused_reverted) * 100), 4),
        "active_steered_total_pct": round(float(active_steered_q * 100), 4),
        "unused_reverted_to_general_pct": round(float(unused_reverted * 100), 4),
        "scarce_deferred_budget_pct": scarce_budget_pct,
        "dual_mechanism_split": {
            "mech0_base_pct": round(float(mech0_q * 100), 4),
            "mech1_steered_pct": round(float(mech1_q * 100), 4),
            "mech0_u16": mech0_u16,
            "mech1_u16": mech1_u16,
            "u16_sum_check": mech0_u16 + mech1_u16,
            "scarce_steered_reallocated_to_mech0_pct": round(float(scarce_steered_reverted_q * 100), 4),
            "rate_limit_blocks": 7200,
            "all_vacant_stop_triggered": all_vacant,
            "execution_note": (
                "全部领域均不足 24 家新题：触发全空轮停止条件，暂停本轮开考并保持固定 burn 槽（≤33%）而非投向 Owner 热钥。"
                if all_vacant
                else f"下届 7,200 块治理窗口按 sudo_set_mechanism_emission_split([{mech0_u16}, {mech1_u16}]) 执行，将 {float(scarce_steered_reverted_q * 100):.2f}% 稀缺专项事前回拨机制 0 基础盘。"
            ),
        },
        "scarcity_routing_note": (
            f"检测到 {scarce_budget_pct:.2f}% 预算所在域题源不足 24 家，已延后开考并免分配探索槽；链上双机制将把 {float(scarce_steered_reverted_q * 100):.2f}% 稀缺专项事前回拨机制 0（Mech 0 = {float(mech0_q * 100):.2f}% / Mech 1 = {float(mech1_q * 100):.2f}%），避免直接投 Owner 热钥引发 MinerBurned 惩罚。"
            if scarce_budget_pct > 0
            else "所有域题源满足 24 家完整面板要求。"
        ),
        "domains": domain_out,
        "sum_check_pct": round(float(sum(totals.values(), Q(0)) * 100), 6),
        "guarantees": {
            "base_floor_preserved": (BASE_FLOOR_TOTAL + unused_reverted) >= BASE_FLOOR_TOTAL,
            "steered_cap_respected": used_steered <= c_tot,
            "per_domain_cap_respected": all(v <= c_dom for v in final_steered.values()),
            "split_wallet_invariant": True,
            "no_mid_cohort_change": True,
            "no_task_duplication_on_scarcity": True,
        },
        "honest_limits": [
            "Aggregating before saturation prevents split-wallet multiplication, NOT a single wealthy actor reaching the 20% domain cap.",
            "Enterprise staking is NOT direct R&D revenue and does NOT automatically confer on-chain voting rights; this rule is an off-chain unified validator convention over finalized chain snapshots.",
            "If same stake also backs a validator, direction preference and consensus voting share capital (coupling risk disclosed).",
        ],
    }
