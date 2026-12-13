#!/usr/bin/env bash
# Diffgolf Bittensor v11 Testnet / Localnet Deployment Script
# Verified against Bittensor SDK v11.3.11 + btcli v11 (`spec_version=502`).
# On Testnet: requires >= 1.5 tTAO in owner coldkey (live create_cost verified at 1.0 tTAO on Testnet).
set -euo pipefail

NETWORK="${NETWORK:-test}"
OWNER_WALLET="${OWNER_WALLET:-diffgolf_owner}"
VAL_WALLET="${VAL_WALLET:-diffgolf_validator}"
MINER_WALLET="${MINER_WALLET:-diffgolf_miner}"
HOTKEY="${HOTKEY:-default}"
BTCLI="${BTCLI:-uv run --no-project --with bittensor btcli}"

echo "=== [1/5] Checking live Bittensor ${NETWORK} subnet create-cost ==="
# shellcheck disable=SC2086
$BTCLI subnets create-cost --network "$NETWORK"

echo "=== [2/5] Creating Diffgolf subnet on ${NETWORK} ==="
# shellcheck disable=SC2086
$BTCLI subnets create \
  --network "$NETWORK" \
  --wallet "$OWNER_WALLET" \
  --wallet-hotkey "$HOTKEY" \
  --yes

if [[ -z "${NETUID:-}" ]]; then
  echo "Subnet created! Re-run steps 3-5 with NETUID=<assigned_netuid> to configure dual-mechanism, register Validator/Miner, and submit weights."
  exit 0
fi

echo "=== [3/5] Publishing identity, trimming max_n=128 (max_uids*mechanisms<=256), enabling 2 mechanisms, and starting NetUID ${NETUID} ==="
# shellcheck disable=SC2086
$BTCLI hparams set-identity \
  --netuid "$NETUID" \
  --network "$NETWORK" \
  --wallet "$OWNER_WALLET" \
  --subnet-name "Diffgolf" \
  --github-repo "https://github.com/beautifulrem/diffgolf-shenzhen" \
  --description "Lossless delta compression algorithm discovery subnet with capped adaptive demand steering" \
  --yes
# shellcheck disable=SC2086
$BTCLI hparams trim --netuid "$NETUID" --max-n 128 --network "$NETWORK" --wallet "$OWNER_WALLET" --yes
# shellcheck disable=SC2086
$BTCLI tx set-mechanism-count --netuid "$NETUID" --mechanism-count 2 --network "$NETWORK" --wallet "$OWNER_WALLET" --yes
# shellcheck disable=SC2086
$BTCLI hparams start --netuid "$NETUID" --network "$NETWORK" --wallet "$OWNER_WALLET" --yes

echo "=== [4/5] Registering Validator & Miner hotkeys on NetUID ${NETUID} ==="
# shellcheck disable=SC2086
$BTCLI subnets register --netuid "$NETUID" --network "$NETWORK" --wallet "$VAL_WALLET" --wallet-hotkey "$HOTKEY" --yes
# shellcheck disable=SC2086
$BTCLI subnets register --netuid "$NETUID" --network "$NETWORK" --wallet "$MINER_WALLET" --wallet-hotkey "$HOTKEY" --yes

echo "=== [5/5] Running Diffgolf Validator & submitting S7+M12+M3 weights ==="
uv run --no-project --with bittensor --with numpy python subnet/validator.py \
  --network "$NETWORK" --netuid "$NETUID" --wallet-name "$VAL_WALLET" --hotkey "$HOTKEY" --submit
