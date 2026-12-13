"""Regression tests verifying the archived Bittensor Subtensor Localnet E2E proof."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_PATH = ROOT / "docs" / "localnet_e2e_evidence.json"


def test_localnet_e2e_evidence_passes_all_chain_invariants() -> None:
    assert EVIDENCE_PATH.exists(), "docs/localnet_e2e_evidence.json must exist"
    data = json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))

    assert data["status"] == "PASSED_END_TO_END_ON_SUBTENSOR_LOCALNET"
    assert data["chain"]["spec_version"] == 502
    assert data["chain"]["netuid"] >= 2
    assert data["chain"]["subnet_state"] == "started"

    # Dual-mechanism on-chain verification
    dm = data["dual_mechanism_onchain"]
    assert dm["mechanism_count"] == 2
    assert sum(dm["requested_split_u16"]) == 65_535
    assert dm["chain_split_raw"] == dm["requested_split_u16"]
    assert dm["btcli_mechanism_emissions"]["split"] == dm["requested_split_u16"]

    # Every assertion recorded must be True
    assert len(data["assertions"]) >= 10
    assert all(v is True for v in data["assertions"].values())

    # All recorded extrinsics succeeded
    assert data["extrinsics_count"] == len(data["extrinsics"]) >= 25
    assert all(tx["success"] is True for tx in data["extrinsics"])

    # Post-Yuma on-chain metagraph assertions
    rows = {r["actor"]: r for r in data["post_yuma_metagraph"]}
    assert rows["owner"]["incentive_u16"] == 0
    assert rows["owner"]["emission_rao"] == 0
    assert rows["validator"]["validator_permit"] is True
    assert rows["validator"]["dividends_u16"] > 0
    assert rows["miner_ulp"]["incentive_u16"] > rows["miner_bitx"]["incentive_u16"] > 0
    assert rows["miner_ulp"]["emission_rao"] > rows["miner_bitx"]["emission_rao"] > 0
    assert rows["miner_tamper"]["incentive_u16"] == 0
    assert rows["miner_tamper"]["emission_rao"] == 0

    # Mechanism 0 and Mechanism 1 weights both verified via btcli
    assert "mech0" in data["btcli_weights_query"]
    assert "mech1" in data["btcli_weights_query"]
    assert data["btcli_weights_query"]["mech0"]
    assert data["btcli_weights_query"]["mech1"]
