"""Diffgolf Subnet Protocol & Live Bittensor v11 Chain Reader.

Architecture lessons integrated from leading 2026 Bittensor subnets:
  - SN120 Affine: Axon-less submit-once-and-evaluate (no 24/7 HTTP miner server required),
    pre-flight verification before intake registration burn, and paired relative-to-incumbent scoring.
  - SN62 Ridges AI / SN5 Hone: Isolated deterministic container/Wasm grading of open-source code.
  - SN19 BlockMachine / SN75 Hippius: Cryptographic/deterministic ground truth (bit-exact SHA-256)
    instead of gameable subjective LLM judges.
  - SN64 Chutes / SN110 Green Compute: Taoflow-aligned external enterprise revenue -> Alpha buyback.
  - SN114 SOMA & subtensor@91ecc5cc: Dual-mechanism split + safe fixed burn slot avoiding MinerBurned Hill gate.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path


@dataclass(frozen=True)
class MinerSubmissionManifest:
    """Axon-less immutable algorithm submission manifest (committed prior to future blind draw)."""

    miner_hotkey_ss58: str
    track: str  # "ai_weights" | "pkg_wheel" | "pkg_deb" | "general_transfer"
    codec_id: str
    code_commit_sha: str
    preflight_dataset: str
    preflight_payload_bytes: int
    preflight_sha256_exact: bool
    created_utc: str

    def digest(self) -> str:
        raw = json.dumps(asdict(self), sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()


def fetch_testnet_chain_anchor(network: str = "test") -> dict:
    """Connect read-only to live Bittensor Subtensor (v11 SDK) and fetch finalized block anchor."""
    import bittensor as bt  # lazy import so core offline MVP has zero bittensor dependency

    sub = bt.Subtensor(network=network)
    try:
        fin_block = int(sub.finalized_block)
        info = sub.block_info(fin_block)
        return {
            "network": network,
            "endpoint": str(sub.endpoint),
            "spec_version": int(sub.spec_version),
            "finalized_block": fin_block,
            "finalized_hash": str(info.hash),
            "block_timestamp_utc": info.timestamp.isoformat() if info.timestamp else datetime.now(UTC).isoformat(),
            "blind_draw_seed": hashlib.sha256(f"diffgolf:v1:{fin_block}:{info.hash}".encode()).hexdigest(),
        }
    finally:
        sub.close()


def default_data_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "data"
