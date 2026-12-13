#!/usr/bin/env bash
# Run the two-mechanism experiment on an isolated fast-blocks Subtensor.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"
CONTAINER_NAME="${CONTAINER_NAME:-diffgolf_localnet_$$_${RANDOM}}"
IMAGE="${SUBTENSOR_LOCALNET_IMAGE:-ghcr.io/raofoundation/subtensor-localnet:devnet}"
REPORT_PATH="${REPORT_PATH:-docs/localnet_e2e_evidence.json}"
KEEP_CONTAINER="${KEEP_CONTAINER:-0}"
SDK=(uv run --no-project --with bittensor==11.3.11 --with numpy python)

for tool in docker uv zstd; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "Error — $tool is required for localnet verification." >&2
    exit 1
  fi
done

container_id=""
cleanup_localnet() {
  local rc=$?
  if [[ -n "$container_id" && ( "$KEEP_CONTAINER" != 1 || "$rc" != 0 ) ]]; then
    docker rm -f "$container_id" >/dev/null || echo "Could not remove $container_id" >&2
  fi
}
trap cleanup_localnet EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Bind to a free loopback port unless explicitly configured. Never replace an existing container.
echo "=== [Localnet] Starting $CONTAINER_NAME ($IMAGE) ==="
container_id=$(docker run -d --name "$CONTAINER_NAME" -p "127.0.0.1:${LOCALNET_RPC_PORT:-}:9944" "$IMAGE")
endpoint="ws://$(docker port "$container_id" 9944/tcp)"
echo "=== [Localnet] Waiting for $endpoint RPC readiness ==="
READY=0
for _ in $(seq 1 40); do
  if "${SDK[@]}" -c 'import sys, bittensor as bt; s=bt.Subtensor(sys.argv[1]); _=s.block; s.close()' "$endpoint" >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 1
done

if [[ "$READY" -ne 1 ]]; then
  echo "Error — localnet did not become ready on $endpoint." >&2
  docker logs "$container_id" 2>&1 | tail -n 30 >&2 || true
  exit 1
fi

echo "=== [Localnet] Verifying wheel and BF16 tracks via SDK and btcli ==="
"${SDK[@]}" subnet/e2e_localnet.py --endpoint "$endpoint" --report "$REPORT_PATH"
echo "=== [Localnet] Evidence written to $REPORT_PATH ==="
