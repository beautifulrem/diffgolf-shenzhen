#!/usr/bin/env bash
# Diffgolf One-Click Bittensor Subtensor Localnet End-to-End Verification
# Launches official Rao Foundation fast-blocks localnet container (`spec_version=502`)
# and runs full Bittensor SDK v11 + btcli lifecycle verification.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

CONTAINER_NAME="${CONTAINER_NAME:-diffgolf_localnet}"
IMAGE="${SUBTENSOR_LOCALNET_IMAGE:-ghcr.io/raofoundation/subtensor-localnet:devnet}"
REPORT_PATH="${REPORT_PATH:-docs/localnet_e2e_evidence.json}"
KEEP_CONTAINER="${KEEP_CONTAINER:-1}"

if ! command -v docker >/dev/null 2>&1; then
  echo "Error: docker is required to run Subtensor localnet." >&2
  exit 1
fi
if ! command -v uv >/dev/null 2>&1; then
  echo "Error: uv is required to run Bittensor SDK v11 + btcli." >&2
  exit 1
fi

echo "=== [Localnet] Starting clean Subtensor fast-blocks container ($IMAGE) ==="
docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
docker run -d --name "$CONTAINER_NAME" -p 9944:9944 -p 9945:9945 "$IMAGE" >/dev/null

echo "=== [Localnet] Waiting for ws://127.0.0.1:9944 RPC readiness ==="
READY=0
for _ in $(seq 1 40); do
  if uv run --no-project --with bittensor python -c "import bittensor as bt; s=bt.Subtensor('local'); _=s.block; s.close()" >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 1
done

if [[ "$READY" -ne 1 ]]; then
  echo "Error: Subtensor localnet did not become ready on ws://127.0.0.1:9944." >&2
  docker logs "$CONTAINER_NAME" 2>&1 | tail -n 30 >&2 || true
  exit 1
fi

echo "=== [Localnet] Executing Diffgolf 7-step E2E SDK + btcli verification ==="
uv run --no-project --with bittensor --with numpy python subnet/e2e_localnet.py --report "$REPORT_PATH"

if [[ "$KEEP_CONTAINER" != "1" ]]; then
  docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
fi

echo "=== [Localnet] Evidence written to $REPORT_PATH ==="
