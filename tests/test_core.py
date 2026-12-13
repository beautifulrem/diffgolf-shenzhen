"""Comprehensive automated regression tests for Diffgolf Shenzhen Track 1 core & API."""

from __future__ import annotations

import math
import os
import subprocess
from dataclasses import replace
from fractions import Fraction as Q
from itertools import permutations
from pathlib import Path

import pytest

from core import strategy_search
from core.codecs import (
    HEADER_BYTES,
    demonstrate_corrupted_patch_rejection,
    run_challenge_suite,
)
from core.demand import (
    SnapshotSupport,
    aggregate_time_averaged_support,
    allocate_demand_budgets,
    hamilton_round,
)
from core.incentives import (
    ProgramBatchInput,
    compute_batch_score_from_items,
    compute_track_m3,
    merge_tracks_to_chain_row,
    preset_scenarios,
)
from core.strategy_search import run_controlled_strategy_search
from subnet import validator

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def test_real_safetensors_bf16_roundtrip_and_ulp_zigzag_beats_bitx() -> None:
    old_b = (DATA_DIR / "ai_bf16_train_old.safetensors").read_bytes()
    new_b = (DATA_DIR / "ai_bf16_train_new.safetensors").read_bytes()
    res = run_challenge_suite(old_b, new_b, "ai_weights")
    by_c = {r["codec"]: r for r in res}
    assert all(r["exact_match"] for r in res)
    assert by_c["ulp_zigzag_bp"]["actual_payload_bytes"] < by_c["bitx_xor_bp"]["actual_payload_bytes"]
    assert by_c["bitx_xor_bp"]["actual_payload_bytes"] < by_c["bp_full"]["actual_payload_bytes"]
    assert by_c["ulp_zigzag_bp"]["protocol_header_bytes"] == HEADER_BYTES


def test_real_wheel_container_exact_roundtrip() -> None:
    old_b = (DATA_DIR / "pkg_wheel_old.whl").read_bytes()
    new_b = (DATA_DIR / "pkg_wheel_new.whl").read_bytes()
    res = run_challenge_suite(old_b, new_b, "pkg_wheel")
    by_c = {r["codec"]: r for r in res}
    assert all(r["exact_match"] for r in res)
    assert by_c["zip_aligned_delta"]["actual_payload_bytes"] < by_c["zstd_raw_delta"]["actual_payload_bytes"]


def test_silent_1bit_corruption_and_stream_corruption_rejected() -> None:
    for ds, dom in [("ai_bf16_train", "ai_weights"), ("pkg_wheel", "pkg_wheel")]:
        ext = "whl" if dom == "pkg_wheel" else "safetensors"
        old_b = (DATA_DIR / f"{ds}_old.{ext}").read_bytes()
        new_b = (DATA_DIR / f"{ds}_new.{ext}").read_bytes()
        rej = demonstrate_corrupted_patch_rejection(old_b, new_b, dom)
        assert rej["exact_match"] is False
        assert "REJECTED" in rej["validator_verdict"]
        if dom == "ai_weights":
            # Same length, only 1 byte differs, yet caught by SHA-256!
            assert rej["same_length_check"] is True
            assert rej["byte_differences"] == 1


def test_n2_exact_worked_45_52_and_22_76() -> None:
    sc = preset_scenarios()["n2_worked_45_52"]
    tr = {k: compute_track_m3([ProgramBatchInput(**p) for p in v]) for k, v in sc["tracks"].items()}
    assert math.isclose(tr["wheel"]["track_shares_pct"]["4"], 45.5189, abs_tol=1e-3)
    assert math.isclose(tr["wheel"]["track_shares_pct"]["3"], 54.4811, abs_tol=1e-3)
    mg = merge_tracks_to_chain_row(sc["track_budgets"], tr)
    by_uid = {r["uid"]: r["suggested_weight_pct"] for r in mg["rows"]}
    assert math.isclose(by_uid[4], 22.7595, abs_tol=1e-3)
    assert math.isclose(by_uid[3], 77.2405, abs_tol=1e-3)
    assert by_uid[0] == 0.0


def test_duplicate_zero_gain_and_cross_period_regression() -> None:
    for key in ("duplicate_zero_gain", "cross_period_regression"):
        sc = preset_scenarios()[key]
        tr = {k: compute_track_m3([ProgramBatchInput(**p) for p in v]) for k, v in sc["tracks"].items()}
        # Only UID 3 gets 100% of wheel; clone/overfit gets 0
        assert tr["wheel"]["track_shares_pct"] == {"3": 100.0}


def test_batch_score_from_24_items_drops_best_per_window() -> None:
    ref = [100_000] * 24
    cand = [90_000] * 24
    # Inject 1 outlier lucky item per window (50,000 B) -> dropped by trimmed window mean!
    for w in range(4):
        cand[w * 6] = 50_000
    sc = compute_batch_score_from_items(ref, cand)
    assert math.isclose(sc["worst_window_mean"], 0.10, abs_tol=1e-6)
    assert math.isclose(sc["batch_score"], 0.10, abs_tol=1e-6)


def test_demand_single_domain_matches_spec_and_conservation() -> None:
    # Zero support -> ai_weights = 10%, general gets unused 30% -> 40%, sum = 100%
    r0 = allocate_demand_budgets({"ai_weights": 0.0}, max_step=None)
    assert math.isclose(r0["domains"]["ai_weights"]["total_budget_pct"], 10.0, abs_tol=1e-6)
    assert math.isclose(r0["domains"]["general_transfer"]["total_budget_pct"], 40.0, abs_tol=1e-6)
    assert math.isclose(r0["sum_check_pct"], 100.0, abs_tol=1e-6)

    # Half-saturation S = K = 10,000 -> ai_weights = 10 + 10 = 20%
    rk = allocate_demand_budgets({"ai_weights": 10_000.0}, max_step=None)
    assert math.isclose(rk["domains"]["ai_weights"]["total_budget_pct"], 20.0, abs_tol=1e-6)
    assert math.isclose(rk["sum_check_pct"], 100.0, abs_tol=1e-6)

    # Extreme concentration S = 1e12 -> ai_weights capped at 30% (10% base + 20% cap)
    rmax = allocate_demand_budgets({"ai_weights": 1e12}, max_step=None)
    assert rmax["domains"]["ai_weights"]["total_budget_pct"] <= 30.0 + 1e-6
    assert rmax["base_floor_total_pct"] >= 70.0 - 1e-6
    assert math.isclose(rmax["sum_check_pct"], 100.0, abs_tol=1e-6)


def test_demand_split_wallet_invariance_and_multi_domain_cap() -> None:
    one = aggregate_time_averaged_support([[SnapshotSupport("whale", 25_000.0, {"ai_weights": 1.0})]])
    split100 = aggregate_time_averaged_support(
        [[SnapshotSupport(f"s_{i}", 250.0, {"ai_weights": 1.0}) for i in range(100)]]
    )
    a1 = allocate_demand_budgets(one, max_step=None)
    a100 = allocate_demand_budgets(split100, max_step=None)
    assert a1["domains"]["ai_weights"]["total_budget_pct"] == a100["domains"]["ai_weights"]["total_budget_pct"]

    # Multi-domain explosion: 3 domains each 1e9 -> steered sum capped strictly at 30%, base >= 70%
    multi = allocate_demand_budgets({"ai_weights": 1e9, "pkg_deb": 1e9, "pkg_wheel": 1e9}, max_step=None)
    assert math.isclose(multi["active_steered_total_pct"], 30.0, abs_tol=1e-4)
    assert math.isclose(multi["base_floor_total_pct"], 70.0, abs_tol=1e-4)
    assert math.isclose(multi["sum_check_pct"], 100.0, abs_tol=1e-6)


def test_demand_scarcity_defers_without_duplication_and_n2_toggle() -> None:
    sc = allocate_demand_budgets({"ai_weights": 50_000.0}, available_families={"pkg_deb": 24, "pkg_wheel": 24, "ai_weights": 14, "general_transfer": 24})
    assert sc["domains"]["ai_weights"]["panel_status"] == "deferred_scarce_no_duplication"
    assert sc["domains"]["ai_weights"]["panel_required_families"] == 24

    n2 = allocate_demand_budgets({"ai_weights": 50_000.0}, mode="n2_baseline")
    assert n2["domains"]["pkg_deb"]["total_budget_pct"] == 50.0
    assert n2["domains"]["pkg_wheel"]["total_budget_pct"] == 50.0
    assert n2["domains"]["ai_weights"]["total_budget_pct"] == 0.0


def test_hamilton_rounding_conservation() -> None:
    slots = hamilton_round({"a": 0.333, "b": 0.333, "c": 0.334}, 12)
    assert sum(slots.values()) == 12


def test_controlled_strategy_search_generalizes_and_reports_negative_transfer() -> None:
    sr = run_controlled_strategy_search(DATA_DIR, min_decode_mb_s=80.0)
    assert len(sr["search_trace"]) == 12
    assert sr["selected_strategy"]["exact"] is True
    # Unseen BF16 holdout & F16 transfer positive; blind non-container wheel transfer negative!
    hv = sr["heldout_verification"]
    assert hv[0]["gain_over_bitx_pct"] > 0
    assert hv[1]["gain_over_bitx_pct"] > 0
    assert hv[2]["gain_over_bitx_pct"] < 0


def test_zero_negative_inputs_and_pref_overflow_clamped() -> None:
    agg = aggregate_time_averaged_support(
        [[SnapshotSupport("bad", -500.0, {"ai_weights": 1.0}), SnapshotSupport("over", 1000.0, {"ai_weights": 0.8, "pkg_deb": 0.8})]]
    )
    assert agg["ai_weights"] == pytest.approx(500.0)
    assert agg["pkg_deb"] == pytest.approx(500.0)


# --- Mechanism Edge-Case & Boundary Regression Tests ---

def test_inactive_incumbent_routes_to_owner_not_challenger() -> None:
    """Inactive incumbent retains record frontier; share goes to O, NOT challenger."""
    progs = [
        ProgramBatchInput(uid=3, name="Expired Incumbent", cohort=1, track="wheel", batch1_saving=0.10, batch2_saving=0.10, active=False),
        ProgramBatchInput(uid=4, name="Challenger", cohort=2, track="wheel", batch1_saving=0.1085, batch2_saving=0.1085, active=True),
    ]
    res = compute_track_m3(progs)
    assert math.isclose(res["track_shares_pct"]["4"], 45.5189, abs_tol=1e-3)
    assert math.isclose(res["withheld_O_pct"], 54.4811, abs_tol=1e-3)
    assert "3" not in res["track_shares_pct"]


def test_uid_reuse_does_not_inherit_expired_incumbent_share() -> None:
    """A new active program reusing UID 3 MUST NOT inherit an expired cohort-1 winner's share, in either order."""
    expired = ProgramBatchInput(uid=3, name="Old King", cohort=1, track="wheel", batch1_saving=0.10, batch2_saving=0.10, active=False, program_id="commit_old_king")
    reuser = ProgramBatchInput(uid=3, name="New Reuser", cohort=2, track="wheel", batch1_saving=0.05, batch2_saving=0.05, active=True, exact_all_24=False, program_id="commit_new_reuser")
    for order in ([expired, reuser], [reuser, expired]):
        res = compute_track_m3(order)
        assert res["track_shares_pct"] == {}
        assert math.isclose(res["withheld_O_pct"], 100.0, abs_tol=1e-4)


def test_unknown_track_key_raises_and_tiny_diff_preserved() -> None:
    """Unknown track keys raise ValueError; 1e-8 advantage is NOT truncated."""
    with pytest.raises(ValueError, match="Unknown track keys"):
        merge_tracks_to_chain_row({"pkg_deb": 0.5, "pkg_wheel": 0.5}, {"deb": None})

    progs = [
        ProgramBatchInput(uid=1, name="UID1", cohort=1, track="wheel", batch1_saving=0.10, batch2_saving=0.10, commit_order=1),
        ProgramBatchInput(uid=9, name="UID9", cohort=1, track="wheel", batch1_saving=0.10000001, batch2_saving=0.10000001, commit_order=2),
    ]
    res = compute_track_m3(progs)
    assert res["track_shares_pct"] == {"9": 100.0}


def test_step_limit_never_breached_under_rescaling() -> None:
    """prev=(20,5,5) + demand=(0,30000,30000) MUST keep |delta| <= 5 pp for ALL domains."""
    prev = {"pkg_deb": 0.20, "pkg_wheel": 0.05, "ai_weights": 0.05, "general_transfer": 0.0}
    res = allocate_demand_budgets(
        {"pkg_deb": 0.0, "pkg_wheel": 30_000.0, "ai_weights": 30_000.0},
        prev_steered=prev,
        max_step=0.05,
    )
    for d, prev_v in prev.items():
        got = res["domains"][d]["final_steer_pct"] / 100.0
        assert abs(got - prev_v) <= 0.05 + 1e-9, f"{d}: {prev_v} -> {got}"
    assert res["active_steered_total_pct"] <= 30.0 + 1e-6
    assert math.isclose(res["sum_check_pct"], 100.0, abs_tol=1e-6)


def test_hamilton_exact_ties_and_duplicate_wallet_dedup() -> None:
    """(1,4,1) on 4 seats -> (1,3,0) exact; duplicate wallet_id deduplicated; split-wallet exact seats."""
    assert hamilton_round({"a": 1, "b": 4, "c": 1}, 4) == {"a": 1, "b": 3, "c": 0}
    dup = aggregate_time_averaged_support(
        [[SnapshotSupport("w1", 100.0, {"ai_weights": 1.0}), SnapshotSupport("w1", 100.0, {"ai_weights": 1.0})]]
    )
    assert float(dup["ai_weights"]) == 100.0

    # Exact seat invariance on 2501 vs 100x25.01 boundary
    s_single = aggregate_time_averaged_support(
        [[SnapshotSupport("d", 2501.0, {"pkg_deb": 1.0}), SnapshotSupport("w", 2501.0, {"pkg_wheel": 1.0})]]
    )
    s_split = aggregate_time_averaged_support(
        [[SnapshotSupport("d", 2501.0, {"pkg_deb": 1.0})] + [SnapshotSupport(f"w{i}", 25.01, {"pkg_wheel": 1.0}) for i in range(100)]]
    )
    r1 = allocate_demand_budgets(s_single, max_step=None)
    r2 = allocate_demand_budgets(s_split, max_step=None)
    assert {k: v["extra_research_slots"] for k, v in r1["domains"].items()} == {
        k: v["extra_research_slots"] for k, v in r2["domains"].items()
    }


def test_scarcity_zeroes_slots_reallocates_mech0_and_rejects_nan_inf() -> None:
    """Scarce domain gets 0 extra slots & reallocates steered share to Mechanism 0; NaN/Inf/negative caps raise ValueError."""
    sc = allocate_demand_budgets(
        {"ai_weights": 1e12},
        available_families={"pkg_deb": 24, "pkg_wheel": 24, "ai_weights": 23, "general_transfer": 24},
        max_step=None,
    )
    assert sc["domains"]["ai_weights"]["extra_research_slots"] == 0
    assert sc["scarce_deferred_budget_pct"] == 30.0
    assert sc["dual_mechanism_split"]["mech0_base_pct"] == 100.0
    assert sc["dual_mechanism_split"]["mech1_steered_pct"] == 0.0
    assert sc["dual_mechanism_split"]["u16_sum_check"] == 65535
    assert sum(v["extra_research_slots"] for v in sc["domains"].values()) == 12

    with pytest.raises(ValueError):
        allocate_demand_budgets({"ai_weights": float("inf")})
    with pytest.raises(ValueError):
        allocate_demand_budgets({"ai_weights": 1000.0}, domain_steer_cap=-0.5)
    with pytest.raises(ValueError):
        merge_tracks_to_chain_row({"deb": 1.1, "wheel": -0.1}, {"deb": None, "wheel": None})


def test_duplicate_program_id_cannot_redirect_share() -> None:
    old = ProgramBatchInput(3, "old", 1, "wheel", Q(1, 10), Q(1, 10), active=False, program_id="A")
    for changed in ({"uid": 9, "cohort": 2, "name": "new"}, {"active": True}, {"name": "impostor"}):
        invalid = replace(old, exact_all_24=False, **changed)
        for order in permutations([old, invalid]):
            with pytest.raises(ValueError, match="duplicate program_id"):
                compute_track_m3(list(order))
    assert compute_track_m3([old])["withheld_O_exact"] == 1


def test_program_order_permutation_invariance() -> None:
    base = ProgramBatchInput(3, "A", 1, "wheel", Q(1, 10), Q(1, 10), program_id="a")
    programs = [
        replace(base, name="B", program_id="b"),
        base,
        replace(base, name="other", program_id=None, cohort=2, uid=5),
        replace(base, name="invalid", program_id=None, cohort=2, uid=6, exact_all_24=False),
    ]
    reference = compute_track_m3(programs)
    assert reference["steps"][0]["winner_program_id"] == "a"
    for order in permutations(programs):
        assert compute_track_m3(list(order)) == reference


def test_fraction_preserves_single_byte_improvement() -> None:
    high = compute_batch_score_from_items([10_000_000] * 24, [8_999_999] * 24)
    assert high["batch_score"] == 0.1
    better = Q(high["batch_score_fraction"])
    incumbent = ProgramBatchInput(1, "old", 1, "track", 0.1, 0.1)
    challenger = ProgramBatchInput(2, "new", 2, "track", better, better)
    result = compute_track_m3([incumbent, challenger])
    assert result["track_shares_exact"][1] == ((1 - better) / Q(9, 10)) ** 64
    assert result["track_shares_exact"][2] > 0


@pytest.mark.parametrize("invalid", [{"hits_24": 25}, {"min_window_hits": math.nan}, {"first_seen_min_win": 3}])
def test_invalid_s7_counts_do_not_qualify(invalid) -> None:
    p = ProgramBatchInput(7, "test", 1, "wheel", 0.1, 0.1, **invalid)
    assert compute_track_m3([p])["track_shares_exact"] == {}


def test_missing_track_requires_explicit_none_and_bad_shares_are_rejected() -> None:
    track = compute_track_m3([ProgramBatchInput(1, "a", 1, "wheel", 0.15, 0.15)])
    with pytest.raises(ValueError, match="Missing track"):
        merge_tracks_to_chain_row({"wheel": 1, "deb": 1}, {"wheel": track})
    ok = merge_tracks_to_chain_row({"wheel": Q(1, 2), "deb": Q(1, 2)}, {"wheel": track, "deb": None})
    assert ok["miner_burned_ratio_pct"] == 50
    for share, withheld in ((0, 0), (-1, 2), (2, -1), (2, 0), (0.1, 0.1), (math.nan, 0)):
        invalid = {**track, "track_shares_exact": {1: share}, "withheld_O_exact": withheld}
        with pytest.raises(ValueError):
            merge_tracks_to_chain_row({"wheel": 1}, {"wheel": invalid})


@pytest.mark.parametrize("d0,theta", [(1e-110, 0.01), (0.01, 1e150), (0.01, 1e308), (5e-324, 1e308), (0.99, 0)])
def test_hill_gate_extremes(d0, theta) -> None:
    track = compute_track_m3([ProgramBatchInput(1, "a", 1, "wheel", 0.1, 0.1)])
    retention = []
    for active in (0, 1, 2):
        merged = merge_tracks_to_chain_row(
            {"wheel": active, "deb": 2 - active}, {"wheel": track, "deb": None}, assumed_d0=d0, theta_mainnet=theta
        )
        retention.append(merged["dtao_hill_gate_tao_retention_at_d0_1pct"])
    assert retention[0] == 0 < retention[1] < retention[2] == 100


def test_split_u16_never_exceeds_30_percent() -> None:
    for support in (0, 1, 9_999, 10_000, 10_001, 1e20):
        budgets = allocate_demand_budgets(dict.fromkeys(("ai_weights", "pkg_wheel", "pkg_deb"), support))
        split = budgets["dual_mechanism_split"]
        assert 0 <= split["mech1_u16"] <= 19660
        assert split["mech0_u16"] == 65535 - split["mech1_u16"] >= 45875
        if support >= 10_000:
            assert split["mech1_u16"] == 19660


@pytest.mark.parametrize(
    "params",
    [
        {"mode": "unknown"},
        {"domain_support": {"ai_weights": math.nan}, "mode": "n2_baseline"},
        {"domain_support": {"ai_weights": -1}},
        {"domain_support": {"bad": 1}},
        {"half_saturation_k": math.inf},
        {"max_step": -0.01},
        {"max_step": math.nan},
        {"prev_steered": {"ai_weights": math.inf}, "max_step": None},
        {"prev_steered": {"ai_weights": 0.2, "pkg_deb": 0.2}},
        {"available_families": {"ai_weights": -1}},
        {"available_families": {"pkg_deb": 23.5}},
        {"research_slots_total": 1.5},
        {"research_slots_total": True},
    ],
)
def test_invalid_demand_inputs(params) -> None:
    args: dict = {"domain_support": {}, **params}
    with pytest.raises(ValueError):
        allocate_demand_budgets(**args)


def test_negative_transfer_verdict_and_no_feasible_strategy(monkeypatch) -> None:
    monkeypatch.setattr(strategy_search, "SEARCH_GRID", [("zstd_full", "zlib-1")])
    report = run_controlled_strategy_search(DATA_DIR, min_decode_mb_s=0)
    for item in report["heldout_verification"][:2]:
        assert item["gain_over_bitx_pct"] < 0
        assert "负迁移" in item["verdict"] and "正向" not in item["verdict"]
    assert run_controlled_strategy_search(DATA_DIR, min_decode_mb_s=1e20)["status"] == "no_feasible_strategy"


@pytest.mark.parametrize("cost,exact,base_exact", [(100, True, True), (90, False, True), (90, True, False)])
def test_invalid_or_zero_gain_never_reports_success(cost, exact, base_exact) -> None:
    item = strategy_search._comparison(
        "heldout",
        {"total_bytes": cost, "exact": exact, "decode_mb_s": 100},
        {"total_bytes": 100, "exact": base_exact},
        "正向泛化成功",
    )
    assert item["gain_over_bitx_pct"] == 0 and "正向" not in item["verdict"]
    assert item["exact"] == (exact and base_exact)


def test_validator_requires_live_hotkey_uid_binding_and_precise_weights(monkeypatch) -> None:
    def no_network(*args, **kwargs):
        pytest.fail("Simulated UIDs must be rejected before any chain access")

    monkeypatch.setattr(validator, "fetch_testnet_chain_anchor", no_network)
    for network in ("offline", "local", "test", "finney"):
        with pytest.raises(ValueError, match="simulated UIDs"):
            validator.run_validator_cycle(network=network, netuid=2, submit_weights=True)
    report = validator.run_validator_cycle(network="offline", netuid=2)
    cmd = report["btcli_weights_command"].split()
    floats = [float(s) for s in cmd[cmd.index("--weights") + 1].split(",")]
    assert floats == [2436 / 65535, 1.0]
    assert report["submission_status"] == "dry_run_not_submitted"
    with pytest.raises(RuntimeError, match="rc=17"):
        validator.read_btcli_json(["bash", "-c", "exit 17"])


def test_deploy_existing_netuid_never_creates_subnet() -> None:
    deploy = ROOT / "subnet/deploy_testnet.sh"
    for script in (deploy, ROOT / "subnet/run_localnet_e2e.sh"):
        subprocess.run(["bash", "-n", str(script)], check=True)
    source = deploy.read_text()
    assert source.index('if [[ -z "${NETUID:-}" ]]') < source.index("subnets create ")
    assert "--subnet-name" not in source and "--submit" not in source
    # Only the shell function can run here, even on a developer workstation with real wallets.
    fake = """
    fake_cli() {
      echo "$*" >&2
      if [[ "$1 $2" == "subnets show" ]]; then
        printf '{"netuid":2,"neurons":%s,"max_neurons":256,"state":"registered"}' "$NEURONS"
      fi
    }
    source "$1"
    """
    for netuid, confirm, count, ok in (
        ("", "", 1, True),
        ("2", "", 1, False),
        ("2", "2", 129, False),
        ("2", "2", 1, True),
    ):
        env = {
            "PATH": os.environ["PATH"],
            "NETUID": netuid,
            "BTCLI": "fake_cli",
            "NEURONS": str(count),
            "CONFIRM_TRIM_NETUID": confirm,
        }
        result = subprocess.run(
            ["bash", "-c", fake, "deploy", str(deploy)], env=env, capture_output=True, text=True, check=False
        )
        assert (result.returncode == 0) == ok, result.stderr
        assert result.stderr.count("subnets create ") == int(not netuid)
        assert ("hparams trim " in result.stderr) == bool(netuid and ok)
        if netuid and ok:
            assert "--name Diffgolf" in result.stderr
