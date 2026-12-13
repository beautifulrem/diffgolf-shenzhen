#!/usr/bin/env bash
# Diffgolf Bittensor v11 Testnet / Localnet deployment. Validator UIDs are simulated.
set -euo pipefail

NETWORK="${NETWORK:-test}"
OWNER_WALLET="${OWNER_WALLET:-diffgolf_owner}"
VAL_WALLET="${VAL_WALLET:-diffgolf_validator}"
MINER_WALLET="${MINER_WALLET:-diffgolf_miner}"
HOTKEY="${HOTKEY:-default}"
read -r -a cli <<< "${BTCLI:-uv run --no-project --with bittensor==11.3.11 btcli}"

if [[ "$NETWORK" != test && "$NETWORK" != local ]]; then
  echo "Only test and local networks are supported." >&2
  exit 1
fi

if [[ -z "${NETUID:-}" ]]; then
  echo "Checking creation cost and creating a subnet on $NETWORK"
  "${cli[@]}" subnets create-cost --network "$NETWORK"
  "${cli[@]}" subnets create --network "$NETWORK" --wallet "$OWNER_WALLET" --wallet-hotkey "$HOTKEY" --yes
  echo "Re-run with NETUID=<assigned_netuid> to configure the subnet."
  exit 0
fi

if [[ ! "$NETUID" =~ ^[1-9][0-9]{0,4}$ ]] || (( NETUID > 65535 )); then
  echo "Invalid NETUID" >&2
  exit 1
fi
info=$("${cli[@]}" subnets show "$NETUID" --network "$NETWORK" --json)
if ! jq -e --argjson id "$NETUID" '
    .netuid == $id and (.neurons | type == "number") and (.max_neurons | type == "number")
    and .neurons >= 0 and .neurons <= 128 and .max_neurons >= .neurons
  ' <<< "$info" >/dev/null; then
  echo "Refusing to trim. Check the subnet identity and capacity. More than 128 neurons could cause deregistrations." >&2
  exit 1
fi
max_n=$(jq -r '.max_neurons' <<< "$info")
owner_args=(--netuid "$NETUID" --network "$NETWORK" --wallet "$OWNER_WALLET" --yes)
if (( max_n > 128 )); then
  echo "WARNING — trimming $NETWORK subnet $NETUID from $max_n slots to 128 can deregister neurons." >&2
  if [[ "${CONFIRM_TRIM_NETUID:-}" != "$NETUID" ]]; then
    echo "Verify ownership and capacity first. Set CONFIRM_TRIM_NETUID=$NETUID to allow this trim." >&2
    exit 1
  fi
  "${cli[@]}" hparams trim "${owner_args[@]}" --max-n 128
fi

echo "Publishing identity and enabling two mechanisms on NetUID $NETUID"
"${cli[@]}" hparams set-identity "${owner_args[@]}" \
  --name "Diffgolf" \
  --github-repo "https://github.com/beautifulrem/diffgolf-shenzhen" \
  --description "Lossless delta compression algorithm discovery subnet with capped adaptive demand steering"
"${cli[@]}" tx set-mechanism-count "${owner_args[@]}" --mechanism-count 2
if [[ $(jq -r '.state' <<< "$info") != started ]]; then
  "${cli[@]}" hparams start "${owner_args[@]}"
fi

echo "Registering validator and miner on NetUID $NETUID"
for wallet in "$VAL_WALLET" "$MINER_WALLET"; do
  "${cli[@]}" subnets register --netuid "$NETUID" --network "$NETWORK" --wallet "$wallet" --wallet-hotkey "$HOTKEY" --yes
done

echo "Registration complete. Weight submission is disabled for simulated UIDs."
