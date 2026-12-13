"""Diffgolf Axon-less Miner Pre-Flight Verifier & Manifest Builder.

Following SN120 Affine's intake-burn discipline, every miner MUST pass local byte-exact
SHA-256 pre-flight verification before committing its immutable codec hash on-chain.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.codecs import run_challenge_suite
from subnet.protocol import MinerSubmissionManifest, default_data_dir


def run_preflight(codec_id: str, dataset: str, hotkey_ss58: str, commit_sha: str) -> MinerSubmissionManifest:
    data_dir = default_data_dir()
    domain = "pkg_wheel" if dataset == "pkg_wheel" else "ai_weights"
    ext = "whl" if domain == "pkg_wheel" else "safetensors"
    old_b = (data_dir / f"{dataset}_old.{ext}").read_bytes()
    new_b = (data_dir / f"{dataset}_new.{ext}").read_bytes()

    suite = run_challenge_suite(old_b, new_b, domain)
    match = next((r for r in suite if r["codec"] == codec_id), None)
    if match is None:
        raise ValueError(f"Unknown codec {codec_id!r} for domain {domain!r}")
    if not match["exact_match"]:
        raise RuntimeError(f"Pre-flight FAILED: {codec_id} did not restore byte-exact SHA-256!")

    return MinerSubmissionManifest(
        miner_hotkey_ss58=hotkey_ss58,
        track=domain,
        codec_id=codec_id,
        code_commit_sha=commit_sha,
        preflight_dataset=dataset,
        preflight_payload_bytes=int(match["actual_payload_bytes"]),
        preflight_sha256_exact=True,
        created_utc=datetime.now(UTC).isoformat(),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Diffgolf Axon-less Miner Pre-Flight & Manifest CLI")
    parser.add_argument("--codec", default="ulp_zigzag_bp", help="Codec identifier to verify")
    parser.add_argument("--dataset", default="ai_bf16_train", help="Pre-flight fixture dataset")
    parser.add_argument("--hotkey", default="5FEcjV2ajPK2aeBy6xmQAWqViMX3sD7xixqS46yP8c7L8pHZ", help="Miner hotkey SS58")
    parser.add_argument("--commit", default="local-working-tree", help="Immutable Git commit hash")
    args = parser.parse_args()

    manifest = run_preflight(args.codec, args.dataset, args.hotkey, args.commit)
    out = {
        "status": "PREFLIGHT_PASSED_EXACT_SHA256",
        "manifest_digest": manifest.digest(),
        "manifest": manifest.__dict__,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
