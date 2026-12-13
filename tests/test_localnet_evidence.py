"""Cross-check the archived proof and exercise the two-track runner without a live chain."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from copy import deepcopy
from functools import cache
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from core.codecs import HEADER_BYTES, load_verified_pair, sha256_hex
from subnet import e2e_localnet as e2e

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_PATH = ROOT / "docs" / "localnet_e2e_evidence.json"
UIDS = {"owner": 0, "validator": 1, "miner_bitx": 2, "miner_ulp": 3, "miner_tamper": 4}
MINERS = ("miner_bitx", "miner_ulp", "miner_tamper")
AI_ROW = {"2": 2436, "3": 65535}
WHEEL_ROW = {"2": 65535}
SPLIT = [58981, 6554]
COMMON_CHECKS = {
    "subnet_created_and_started",
    "max_uids_trimmed_to_128_for_dual_mechanism",
    "dual_mechanism_2_and_split_verified_onchain",
    "axonless_commitments_verified_via_btcli",
    "validator_permit_and_dividends_active",
    "owner_hotkey_zero_miner_weight_no_burn_trap",
    "tampered_miner_incentive_strictly_zero",
    "tampered_miner_emission_strictly_zero",
}
V2_CHECKS = {
    "registered_hotkeys_match_uids",
    "anchor_after_commitments",
    "distinct_m3_weight_rows",
    "fixture_payloads_match_reference",
    "mech0_weights_verified_via_btcli",
    "mech1_weights_verified_via_btcli",
    "post_yuma_after_both_submissions",
    "neuron_count_and_hotkeys_verified",
    "mech0_incentives_verified",
    "mech1_incentives_verified",
    "default_incentives_match_mech0",
    "miner_pool_excludes_dividends",
    "bitx_emission_gt_ulp_gt_zero",
    "miner_emissions_match_split",
    "extrinsics_succeeded",
}


@cache
def _artifacts(mechid: int):
    dataset = ("pkg_wheel", "ai_bf16_train")[mechid]
    old, new, _ = load_verified_pair(ROOT / "data", dataset)
    patches = e2e._build_patches(mechid, old, new)
    assert [len(p.data) for p in patches[:2]] == ([1664, 7891] if mechid == 0 else [324836, 308365])
    assert [p.codec for p in patches[:2]] == (
        ["zip_aligned_delta", "zstd_raw_delta"] if mechid == 0 else ["bitx_xor_bp", "ulp_zigzag_bp"]
    )
    return dataset, new, patches


def _check_commits(data: dict, receipts: dict, actors: dict, legacy: bool) -> None:
    records = data["onchain_commitments_verified"]
    logs = data["verification_log"]
    assert len(logs) == (3 if legacy else 6)
    if not legacy:
        assert records.keys() == {"mech0", "mech1"}
    # The historical experiment used BF16 on both mechanisms, with a short
    # digest read back only on channel (0, 0). Never grant this exception to v2.
    for mechid in [0] if legacy else [0, 1]:
        dataset, new, patches = _artifacts(1 if legacy else mechid)
        group = records if legacy else records[f"mech{mechid}"]
        assert set(group) == set(MINERS)
        log = {item["actor"]: item for item in logs if legacy or item["mechid"] == mechid}
        assert set(log) == set(MINERS)
        for patch in patches:
            actor = patch.actor
            item, entry = log[actor], group[actor]
            assert item["uid"] == entry["uid"] == UIDS[actor]
            assert item["codec"] == patch.codec and item["payload_bytes"] == len(patch.data)
            assert item["commitment_verified_onchain"] is True
            honest = actor != "miner_tamper"
            assert item["exact_sha256"] is honest
            saving = (len(new) - len(patch.data)) / (len(new) + HEADER_BYTES) if honest else 0
            assert item["net_saving_pct"] == round(saving * 100, 4)
            shown = entry["btcli_show"]
            assert shown["block"] == receipts[f"set_channel_commitment_{actor}_mech{mechid}"]["block"]
            raw = shown["data"].encode()
            field = f"Raw{len(raw)}" if len(raw) <= 128 else "BigRaw"
            assert shown["fields"] == [{field: "0x" + raw.hex()}]
            if legacy:
                expected = {
                    "algo": patch.codec,
                    "cohort": patch.cohort,
                    "bytes": len(patch.data),
                    "patch_sha16": sha256_hex(patch.data)[:16],
                }
            else:
                assert entry["hotkey"] == actors[actor]["hotkey"]
                assert item["cohort"] == patch.cohort and item["dataset"] == dataset
                assert item["patch_sha256"] == sha256_hex(patch.data)
                assert item["expected_sha256"] == sha256_hex(new)
                restored = bytearray(new)
                if not honest:
                    restored[-17 if mechid else len(new) // 2] ^= 1
                assert item["restored_sha256"] == sha256_hex(bytes(restored))
                expected = {
                    "n": data["chain"]["netuid"],
                    "m": mechid,
                    "c": patch.cohort,
                    "a": patch.codec,
                    "b": len(patch.data),
                    "s": sha256_hex(patch.data),
                }
            assert json.loads(raw) == expected


def _check_receipts(data: dict) -> dict:
    chain = data["chain"]
    anchor = chain["anchor_finalized_block"]
    block_hash = chain["anchor_finalized_hash"]
    assert re.fullmatch(r"0x[0-9a-f]{64}", block_hash)
    seed = f"diffgolf:local:{chain['netuid']}:{anchor}:{block_hash}".encode()
    assert chain["blind_draw_seed"] == hashlib.sha256(seed).hexdigest()[:32]
    receipts = {tx["label"]: tx for tx in data["extrinsics"]}
    assert data["extrinsics_count"] == len(receipts) == len(data["extrinsics"]) >= 29
    assert len({tx["extrinsic_id"] for tx in receipts.values()}) == len(receipts)
    for tx in receipts.values():
        assert tx["success"] is True and chain["start_block"] < tx["block"] <= chain["weights_submit_block"]
        assert re.fullmatch(r"0x[0-9a-f]{64}", tx["block_hash"])
        assert int(tx["extrinsic_id"].split("-")[0]) == tx["block"]
    setup = [
        "register_subnet",
        "set_subnet_identity",
        "start_call",
        "trim_subnet_max_128_uids",
        "set_mechanism_count_2",
        "sudo_set_mechanism_emission_split",
        "localnet_disable_commit_reveal_for_fast_e2e",
        "localnet_sudo_set_network_pow_registration_allowed",
        "localnet_sudo_set_min_difficulty",
        "localnet_sudo_set_difficulty",
        "localnet_sudo_set_weights_set_rate_limit",
        *(f"pow_register_{a}" for a in ("validator", *MINERS)),
        "add_stake_validator_200_tao",
    ]
    order = [receipts[name]["block"] for name in setup]
    assert sorted(order) == order
    for actor in UIDS:
        assert any(name.startswith(f"transfer_alice_to_{actor}_") for name in receipts)
    for actor in MINERS:
        for mechid in range(2):
            assert order[-1] < receipts[f"set_channel_commitment_{actor}_mech{mechid}"]["block"] <= anchor
    submitted = [receipts[f"set_weights_mech{i}"]["block"] for i in range(2)]
    assert anchor < min(submitted) <= max(submitted) == chain["weights_submit_block"]
    assert max(submitted) < chain["post_yuma_last_step"] <= chain["post_yuma_block"]
    return receipts


def _check_evidence(data: dict) -> None:
    legacy = "evidence_version" not in data
    assert legacy or data["evidence_version"] == 2
    assert data["status"] == "PASSED_END_TO_END_ON_SUBTENSOR_LOCALNET"
    chain = data["chain"]
    assert chain["spec_version"] == 502 and chain["netuid"] >= 2
    assert chain["subnet_state"] == "started" and chain["subnet_name"] == "Diffgolf"
    assert chain["tempo_blocks"] > 0
    dm = data["dual_mechanism_onchain"]
    assert dm["mechanism_count"] == 2 and dm["ai_support_tao_input"] == 10_000
    assert (dm["mech0_base_pct"], dm["mech1_steered_pct"]) == (90, 10)
    assert dm["chain_split_raw"] == dm["requested_split_u16"] == SPLIT
    assert dm["btcli_mechanism_emissions"] == {"netuid": chain["netuid"], "split": SPLIT}
    checks = {"ulp_incentive_gt_bitx_gt_zero", "ulp_emission_gt_bitx_gt_zero"} if legacy else V2_CHECKS
    assert COMMON_CHECKS | checks <= data["assertions"].keys()
    assert all(v is True for v in data["assertions"].values())
    receipts = _check_receipts(data)
    rows = data["post_yuma_metagraph"]
    actors = {row["actor"]: row for row in rows}
    assert len(rows) == len(UIDS)
    assert {actor: row["uid"] for actor, row in actors.items()} == UIDS
    hotkeys = [actors[a]["hotkey"] for a in UIDS]
    assert len(set(hotkeys)) == 5 and all(hotkeys)
    summary = data["btcli_metagraph_summary"]
    assert summary["netuid"] == chain["netuid"]
    if legacy:
        assert summary["neuron_count"] in (0, len(rows))  # known v1 count bug
    else:
        assert chain["max_neurons"] == 128
        assert summary["neuron_count"] == summary["num_uids"] == len(rows)
        assert summary["hotkeys"] == hotkeys
    _check_commits(data, receipts, actors, legacy)

    weights = {"mech0": AI_ROW if legacy else WHEEL_ROW, "mech1": AI_ROW}
    assert data["submitted_weights_u16"] == (AI_ROW if legacy else weights)
    assert data["btcli_weights_query"].keys() == weights.keys()
    default_inc = [actors[a]["incentive_u16"] for a in UIDS]
    if not legacy:
        assert data["post_yuma_incentives_u16"]["mech0"] == default_inc
    for key, row in weights.items():
        query = data["btcli_weights_query"][key]
        assert {v for v, targets in query.items() if targets} == {"1"}
        assert query["1"] == pytest.approx({u: w / sum(row.values()) for u, w in row.items()}, abs=1e-12)
        incentives = default_inc if legacy else data["post_yuma_incentives_u16"][key]
        assert len(incentives) == len(rows)
        for uid, inc in enumerate(incentives):
            if str(uid) in row:
                assert inc == pytest.approx(row[str(uid)] * 65535 / sum(row.values()), abs=2)
            else:
                assert inc == 0

    assert actors["validator"]["validator_permit"] is True and actors["validator"]["dividends_u16"] > 0
    assert actors["owner"]["emission_rao"] == actors["miner_tamper"]["emission_rao"] == 0
    for r in rows:
        assert type(r["emission_rao"]) is int and r["emission_rao"] >= 0
        assert r["emission_alpha"] == round(r["emission_rao"] / 1e9, 9)
        assert r["incentive_pct"] == round(100 * r["incentive_u16"] / 65535, 4)
    miner_total = sum(actors[a]["emission_rao"] for a in MINERS)
    assert miner_total > 0
    for actor in MINERS:
        assert actors[actor]["dividends_u16"] == 0
        uid = str(UIDS[actor])
        expected = sum(SPLIT[i] / 65535 * row.get(uid, 0) / sum(row.values()) for i, row in enumerate(weights.values()))
        observed = actors[actor]["emission_rao"] / miner_total
        assert observed == pytest.approx(expected, abs=0.0005)
        if not legacy:
            assert data["miner_emission_reconciliation"][uid] == pytest.approx(
                {
                    "expected_pct": expected * 100,
                    "observed_pct": observed * 100,
                    "error_pp": abs(observed - expected) * 100,
                },
                abs=1e-8,
            )


def test_localnet_e2e_evidence_passes_all_chain_invariants() -> None:
    _check_evidence(json.loads(EVIDENCE_PATH.read_text()))


def test_localnet_dual_mechanism_evidence_passes_v2_chain_invariants() -> None:
    dual_path = ROOT / "docs" / "localnet_dual_mech_evidence.json"
    assert dual_path.exists(), "docs/localnet_dual_mech_evidence.json must exist"
    _check_evidence(json.loads(dual_path.read_text()))


@pytest.mark.parametrize(
    "field", ["commitments", "logs", "query", "epoch", "digest", "payout", "receipt", "assertions"]
)
def test_archived_evidence_mutation_must_fail(field) -> None:
    data = json.loads(EVIDENCE_PATH.read_text())
    if field == "commitments":
        data["onchain_commitments_verified"].clear()
    elif field == "logs":
        data["verification_log"].clear()
    elif field == "query":
        data["btcli_weights_query"]["mech1"] = {"1": {"2": 1.0}}
    elif field == "epoch":
        data["chain"]["post_yuma_last_step"] = data["chain"]["weights_submit_block"]
    elif field == "digest":
        records = data["onchain_commitments_verified"]
        show = records.get("mech1", records)["miner_bitx"]["btcli_show"]
        show["data"] = show["data"].replace("bfe11948", "00000000")
    elif field == "payout":
        data["post_yuma_metagraph"][4].update(emission_rao=1, emission_alpha=1e-9)
    elif field == "receipt":
        data["extrinsics"].pop()
        data["extrinsics_count"] -= 1
    else:
        data["assertions"].clear()
    with pytest.raises((AssertionError, KeyError)):
        _check_evidence(data)


@pytest.fixture
def localnet(monkeypatch):
    """In-memory SDK/CLI transport. Real fixtures, codecs, scoring, checks and report writer."""
    bt = MagicMock()
    monkeypatch.setitem(sys.modules, "bittensor", bt)
    sub = bt.Subtensor.return_value
    sub.is_fast_blocks.return_value = True
    sub.spec_version = 502
    sub.block = 1
    sub.finalized_block = 100
    sub.block_info.return_value.hash = "0x" + "1" * 64
    sub.query.side_effect = lambda key, *args: {"SubnetOwnerHotkey": "hk0", "MinAllowedWeights": 1}.get(key[1], 0)
    graph = {
        "block": 115,
        "last_step": 110,
        "tempo": 10,
        "num_uids": 5,
        "netuid": 2,
        "hotkeys": [f"hk{i}" for i in range(5)],
        "validator_permit": [True, True, False, False, False],
        "total_stake": [1] * 5,
        "incentives": [0, 0, 65535, 0, 0],
        "dividends": [0, 65534, 0, 0, 0],
        "emission": [0, 1_000_000_000, 903_576_525, 96_423_475, 0],
    }
    sub.read.side_effect = lambda name, **kwargs: {
        "metagraph": graph,
        "subnet_registration_cost": SimpleNamespace(tao=1),
        "subnet_start_schedule": {"earliest_start_block": 1},
        "mechanism_count": 2,
        "mechanism_emission_split": SPLIT,
    }[name]
    sub.runtime.side_effect = lambda method, args, block: (
        graph if args[1] == 0 else {**graph, "incentives": [0, 0, 2348, 63186, 0]}
    )
    for name in ("network_pow_registration_allowed", "min_difficulty", "difficulty", "weights_set_rate_limit"):
        call = f"sudo_set_{name}"
        getattr(bt.calls.AdminUtils, call).return_value = SimpleNamespace(function=call)

    def wallets(path):
        path.mkdir()
        (path / "test-key").write_text("ephemeral")
        return object(), {
            actor: SimpleNamespace(
                hotkey=SimpleNamespace(ss58_address=f"hk{uid}"), coldkeypub=SimpleNamespace(ss58_address=f"ck{uid}")
            )
            for actor, uid in UIDS.items()
        }

    monkeypatch.setattr(e2e, "_create_ephemeral_wallets", wallets)
    bt.SetChannelCommitment.side_effect = lambda **kwargs: {"op": "commit", **kwargs}
    bt.SetWeights.side_effect = lambda **kwargs: {"op": "weights", **kwargs}
    state = SimpleNamespace(graph=graph, commitments={}, queries=[], weights={}, corrupt=None, block=1, listed=False)

    def submit(intent, *args, **kwargs):
        state.block += 1
        if isinstance(intent, dict):
            mechid = intent["mechid"]
            if intent["op"] == "commit":
                state.commitments[mechid, intent["hotkey_ss58"]] = (state.block, intent["data"])
            else:
                state.block = 101 + mechid
                state.weights[mechid] = dict(zip(intent["uids"], intent["weights"], strict=True))
        return SimpleNamespace(
            success=True,
            block_number=state.block,
            block_hash=f"0x{state.block:064x}",
            extrinsic_id=f"{state.block}-0001",
        )

    sub.execute.side_effect = sub.submit_call.side_effect = submit

    def cli(args, wallet_dir, endpoint):
        assert endpoint == "ws://127.0.0.1:9944"
        if args[:2] == ["subnets", "list"]:
            if state.listed:
                return [{"netuid": 2}]
            state.listed = True
            return []
        if args[:2] == ["subnets", "show"]:
            return {"netuid": 2, "name": "Diffgolf", "state": "started", "max_neurons": 128, "owner_hotkey": "hk0"}
        if args[:2] == ["subnets", "metagraph"]:
            return state.graph
        if args[:2] == ["hparams", "mechanisms"]:
            return {"netuid": 2, "split": SPLIT}
        mechid = int(args[args.index("--mechid") + 1])
        if args[:2] == ["query", "weights"]:
            row = state.weights[mechid]
            return {"1": {str(uid): w / sum(row.values()) for uid, w in row.items()}}
        assert args[:2] == ["commitments", "show"] and args[args.index("--channel") + 1] == "0"
        hotkey = args[args.index("--hotkey") + 1]
        state.queries.append((mechid, hotkey))
        block, raw = state.commitments[mechid, hotkey]
        if state.corrupt == (mechid, hotkey):
            payload = json.loads(raw)
            digest = payload["s"]
            payload["s"] = digest[:-1] + ("0" if digest[-1] != "0" else "1")
            raw = json.dumps(payload, separators=(",", ":"))
        raw_bytes = raw.encode()
        field = f"Raw{len(raw_bytes)}" if len(raw_bytes) <= 128 else "BigRaw"
        return {"block": block, "data": raw, "fields": [{field: "0x" + raw_bytes.hex()}]}

    monkeypatch.setattr(e2e, "_btcli_json", cli)
    return state


def test_two_mechanism_runner_and_v2_evidence(localnet, tmp_path) -> None:
    path = tmp_path / "evidence.json"
    report = e2e.run_localnet_e2e(wallet_dir=tmp_path, report_path=path)
    assert json.loads(path.read_text()) == report
    assert list(tmp_path.iterdir()) == [path]
    assert localnet.weights == {0: {2: 1.0}, 1: {2: 2436 / 65535, 3: 1.0}}
    assert sorted(localnet.queries) == [(m, f"hk{u}") for m in range(2) for u in (2, 3, 4)]
    _check_evidence(report)
    for key in ("mech0", "mech1"):
        damaged = deepcopy(report)
        del damaged["onchain_commitments_verified"][key]["miner_ulp"]
        with pytest.raises(AssertionError):
            _check_evidence(damaged)
    report["btcli_metagraph_summary"]["neuron_count"] = 0
    with pytest.raises(AssertionError):
        _check_evidence(report)


@pytest.mark.parametrize("fault", ["mech0", "mech1", "neuron_count", "emission", "owner", "tamper", "epoch"])
def test_runner_fails_closed_without_destroying_existing_files(localnet, fault, tmp_path, monkeypatch) -> None:
    if fault.startswith("mech"):
        localnet.corrupt = (int(fault[-1]), "hk3")
    elif fault == "neuron_count":
        localnet.graph["num_uids"] = 0
    elif fault == "emission":
        localnet.graph["emission"][2:4] = [700_000_000, 300_000_000]
    elif fault in ("owner", "tamper"):
        localnet.graph["emission"][0 if fault == "owner" else 4] = 1
    else:
        localnet.graph["last_step"] = 101  # after mechanism 0 only
        monkeypatch.setattr(e2e, "time", SimpleNamespace(perf_counter=lambda: 0, monotonic=iter([0, 1, 200]).__next__))
    sentinel = tmp_path / "wallet"
    sentinel.write_text("existing")
    path = tmp_path / "evidence.json"
    path.write_text("previous proof")
    with pytest.raises(RuntimeError, match="Commitment mismatch|Localnet verification failed|No complete Yuma"):
        e2e.run_localnet_e2e(wallet_dir=tmp_path, report_path=path)
    assert sentinel.read_text() == "existing" and path.read_text() == "previous proof"
    assert set(tmp_path.iterdir()) == {sentinel, path}
