"""Diffgolf Bittensor v11 Testnet Validator — Live Chain Anchor + Deterministic S7/M12/M3 Weight Generator.

Connects read-only to live Bittensor Testnet (`wss://test.finney.opentensor.ai:443`) to anchor
the finalized block hash as the blind-draw seed, independently decodes and SHA-256 verifies
fixture submissions and computes S7+M12+M3 u16 weights and a dual-mechanism split.
Fixed demo UIDs must never be used to submit a transaction.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from fractions import Fraction as Q
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.codecs import HEADER_BYTES, decode_safetensors, encode_safetensors, load_verified_pair, sha256_hex
from core.demand import SnapshotSupport, aggregate_time_averaged_support, allocate_demand_budgets
from core.incentives import ProgramBatchInput, compute_track_m3, merge_tracks_to_chain_row
from subnet.protocol import default_data_dir, fetch_testnet_chain_anchor


def read_btcli_json(command: list[str]) -> dict | list:
    """Run a validator read-back, failing closed on CLI errors or missing JSON."""
    proc = subprocess.run(command, capture_output=True, text=True, check=False, timeout=60)
    if proc.returncode:
        raise RuntimeError(f"btcli failed (rc={proc.returncode}): {(proc.stderr or proc.stdout).strip()[:500]}")
    return json.loads(proc.stdout)


def run_validator_cycle(
    network: str = "test",
    netuid: int | None = None,
    wallet_name: str = "diffgolf_validator",
    hotkey: str = "default",
    ai_support_tao: float = 10_000.0,
    submit_weights: bool = False,
) -> dict:
    if submit_weights:
        raise ValueError("--submit disabled: simulated UIDs have no verified live hotkey-to-UID binding.")
    # 1. Fetch live finalized block anchor from Bittensor Testnet (or offline fallback if requested)
    chain_anchor = (
        fetch_testnet_chain_anchor(network)
        if network != "offline"
        else {
            "network": "offline",
            "endpoint": "local-offline",
            "spec_version": 502,
            "finalized_block": 0,
            "finalized_hash": "0x" + "0" * 64,
            "blind_draw_seed": "offline-deterministic-seed",
        }
    )

    # 2. Deterministic byte-exact evaluation on real Apache-2.0 BF16 weights
    data_dir = default_data_dir()
    old_b, new_b, _ = load_verified_pair(data_dir, "ai_bf16_train")
    expected_sha = sha256_hex(new_b)
    raw_cost = len(new_b) + HEADER_BYTES

    candidates = [
        (3, "Miner1_BitX", 1, "bitx_xor_bp", encode_safetensors(old_b, new_b, "bitx_xor_bp", "zstd-3")),
        (4, "Miner2_ULP_ZigZag", 2, "ulp_zigzag_bp", encode_safetensors(old_b, new_b, "ulp_zigzag_bp", "zstd-3")),
    ]
    # Add Miner 3 (1-bit silently tampered target -> must be rejected to 0.00%)
    tampered = bytearray(new_b)
    tampered[-17] ^= 0x01
    candidates.append(
        (
            9,
            "Miner3_1Bit_Tamper",
            2,
            "ulp_zigzag_bp",
            encode_safetensors(old_b, bytes(tampered), "ulp_zigzag_bp", "zstd-3"),
        )
    )

    progs: list[ProgramBatchInput] = []
    verification_log = []
    for uid, name, cohort, codec, patch in candidates:
        rec = decode_safetensors(old_b, patch, codec, "zstd-3")
        exact = sha256_hex(rec) == expected_sha and rec == new_b
        cost = len(patch) + HEADER_BYTES
        saving = Q(max(0, raw_cost - cost), raw_cost) if exact else Q(0)
        verification_log.append(
            {
                "uid": uid,
                "name": name,
                "payload_bytes": len(patch),
                "exact_sha256": exact,
                "net_saving_pct": round(float(saving * 100), 4),
            }
        )
        progs.append(
            ProgramBatchInput(
                uid=uid,
                name=name,
                cohort=cohort,
                track="ai_weights",
                batch1_saving=saving,
                batch2_saving=saving,
                exact_all_24=exact,
                program_id=f"{uid}:{cohort}:{codec}",
            )
        )

    m3 = compute_track_m3(progs)
    merged = merge_tracks_to_chain_row({"ai_weights": 1.0}, {"ai_weights": m3})
    weight_digest = hashlib.sha256(json.dumps(merged["rows"], sort_keys=True).encode()).hexdigest()[:16]

    # 3. Compute adaptive 70/30 demand allocation & dual-mechanism u16 split
    agg = aggregate_time_averaged_support(
        [[SnapshotSupport("model_hub_snapshot", Q(str(ai_support_tao)), {"ai_weights": Q(1)})]]
    )
    demand = allocate_demand_budgets(agg, mode="shenzhen_steered", max_step=None)

    active_rows = [r for r in merged["rows"] if r["u16_weight"] > 0]
    uids_arg = ",".join(str(r["uid"]) for r in active_rows)
    weights_u16 = [r["u16_weight"] for r in active_rows]
    weights_arg = ",".join(str(w / 65535.0) for w in weights_u16)
    btcli_cmd = [
        "btcli",
        "tx",
        "set-weights",
        "--netuid",
        str(netuid if netuid is not None else "<NETUID>"),
        "--mechid",
        "1",
        "--wallet",
        wallet_name,
        "--wallet-hotkey",
        hotkey,
        "--network",
        network,
        "--uids",
        uids_arg,
        "--weights",
        weights_arg,
    ]

    return {
        "chain_anchor": chain_anchor,
        "verification_log": verification_log,
        "weight_row_digest": weight_digest,
        "weight_rows": merged["rows"],
        "dual_mechanism_split": demand["dual_mechanism_split"],
        "btcli_weights_command": " ".join(btcli_cmd),
        "submission_status": "dry_run_not_submitted",
        "simulated_uids": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Diffgolf Bittensor v11 Validator CLI")
    parser.add_argument("--network", default="test", choices=("test", "finney", "local", "offline"))
    parser.add_argument("--netuid", type=int, default=None, help="Subnet NetUID for command preview only")
    parser.add_argument("--wallet-name", default="diffgolf_validator")
    parser.add_argument("--hotkey", default="default")
    parser.add_argument("--ai-support-tao", type=float, default=10_000.0)
    parser.add_argument("--submit", action="store_true", help="Disabled until live hotkey-to-UID binding is available")
    args = parser.parse_args()

    res = run_validator_cycle(
        network=args.network,
        netuid=args.netuid,
        wallet_name=args.wallet_name,
        hotkey=args.hotkey,
        ai_support_tao=args.ai_support_tao,
        submit_weights=args.submit,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
