"""Diffgolf two-mechanism experiment on an isolated Subtensor localnet.

One fixed, hash-checked fixture per mechanism exercises the scoring and
settlement path. This is not a full 24-family qualification round.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import tempfile
import time
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import bittensor as bt

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.codecs import (
    HEADER_BYTES,
    decode_safetensors,
    decode_wheel_package,
    encode_safetensors,
    encode_wheel_package,
    load_verified_pair,
    sha256_hex,
)
from core.demand import allocate_demand_budgets
from core.incentives import ProgramBatchInput, compute_track_m3, merge_tracks_to_chain_row
from subnet.protocol import default_data_dir
from subnet.validator import read_btcli_json

DATASETS = ("pkg_wheel", "ai_bf16_train")
MINERS = ("miner_bitx", "miner_ulp", "miner_tamper")
ACTORS = ("owner", "validator", *MINERS)
# Allow at most 0.05 percentage points for chain fixed-point and rao rounding.
EMISSION_TOLERANCE = 0.0005


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


@dataclass(frozen=True)
class Patch:
    actor: str
    cohort: int
    codec: str
    data: bytes

    def commitment(self, netuid: int, mechid: int, hotkey: str) -> dict:
        """Compact <=128-byte commitment carrying full 256-bit patch SHA-256 (fits Subtensor single RawN field)."""
        del hotkey  # Storage key in Subtensor Commitments pallet already binds the signing hotkey.
        return {
            "n": netuid,
            "m": mechid,
            "c": self.cohort,
            "a": self.codec,
            "b": len(self.data),
            "s": sha256_hex(self.data),
        }


def _build_patches(mechid: int, old: bytes, new: bytes) -> list[Patch]:
    tampered = bytearray(new)
    if mechid == 0:
        # Encode a one-bit wrong target in a valid stream, so the decoder
        # succeeds and only the integrity check rejects it.
        tampered[len(new) // 2] ^= 1
        return [
            Patch("miner_bitx", 2, "zip_aligned_delta", encode_wheel_package(old, new, "zip_aligned_delta")),
            Patch("miner_ulp", 1, "zstd_raw_delta", encode_wheel_package(old, new, "zstd_raw_delta")),
            Patch("miner_tamper", 2, "zstd_raw_delta", encode_wheel_package(old, bytes(tampered), "zstd_raw_delta")),
        ]
    tampered[-17] ^= 1
    return [
        Patch("miner_bitx", 1, "bitx_xor_bp", encode_safetensors(old, new, "bitx_xor_bp", "zstd-3")),
        Patch("miner_ulp", 2, "ulp_zigzag_bp", encode_safetensors(old, new, "ulp_zigzag_bp", "zstd-3")),
        Patch("miner_tamper", 2, "ulp_zigzag_bp", encode_safetensors(old, bytes(tampered), "ulp_zigzag_bp", "zstd-3")),
    ]


def _commitment_matches(shown: dict, expected: dict, block: int) -> bool:
    """Compare decoded data, original SCALE bytes and the channel transaction's block."""
    if not isinstance(shown, dict) or shown.get("block") != block or not isinstance(shown.get("data"), str):
        return False
    raw = shown["data"].encode()
    field = f"Raw{len(raw)}" if len(raw) <= 128 else "BigRaw"
    try:
        decoded = json.loads(raw)
    except ValueError:
        return False
    return (
        decoded == expected
        and raw == json.dumps(expected, separators=(",", ":")).encode()
        and shown.get("fields") == [{field: "0x" + raw.hex()}]
    )


def _verify_mechanism(
    netuid: int,
    mechid: int,
    old: bytes,
    new: bytes,
    patches: list[Patch],
    uid_map: dict[str, int],
    hotkeys: list[str],
    blocks: dict[str, int],
    cli: Any,
) -> tuple[list[dict], dict, dict[str, int]]:
    """Read each channel independently, then decode its bound patch and compute the u16 row."""
    track = DATASETS[mechid]
    decode = decode_wheel_package if mechid == 0 else decode_safetensors
    expected_sha = sha256_hex(new)
    raw_cost = len(new) + HEADER_BYTES
    logs, programs = [], []
    commitments = {}
    _require(tuple(p.actor for p in patches) == MINERS, f"Incomplete submissions on {track}")
    for p in patches:
        uid = uid_map[p.actor]
        hotkey = hotkeys[uid]
        shown = cli(
            [
                "commitments",
                "show",
                "--netuid",
                str(netuid),
                "--hotkey",
                hotkey,
                "--mechid",
                str(mechid),
                "--channel",
                "0",
            ]
        )
        expected = p.commitment(netuid, mechid, hotkey)
        verified = _commitment_matches(shown, expected, blocks[p.actor])
        _require(verified, f"Commitment mismatch for {p.actor} on {track} (mechid={mechid})")
        commitments[p.actor] = {"uid": uid, "hotkey": hotkey, "btcli_show": shown}
        restored = decode(old, p.data, p.codec)
        restored_sha = sha256_hex(restored)
        exact = restored_sha == expected_sha and restored == new
        if p.actor == "miner_tamper":
            one_bit = len(restored) == len(new) and (int.from_bytes(restored) ^ int.from_bytes(new)).bit_count() == 1
            _require(one_bit and not exact, f"Expected exactly one rejected bit change on {track}")
        else:
            _require(exact, f"Honest patch did not restore {track}: {p.actor}")
        cost = len(p.data) + HEADER_BYTES
        saving = Q(max(0, raw_cost - cost), raw_cost) if exact else Q(0)
        logs.append(
            {
                "mechid": mechid,
                "dataset": track,
                "actor": p.actor,
                "uid": uid,
                "cohort": p.cohort,
                "codec": p.codec,
                "payload_bytes": len(p.data),
                "patch_sha256": expected["s"],
                "expected_sha256": expected_sha,
                "restored_sha256": restored_sha,
                "exact_sha256": exact,
                "net_saving_pct": round(float(saving * 100), 4),
                "commitment_verified_onchain": verified,
            }
        )
        programs.append(
            ProgramBatchInput(
                uid,
                p.actor,
                p.cohort,
                track,
                saving,
                saving,
                exact_all_24=exact,
                program_id=f"{netuid}:{mechid}:{hotkey}:{expected['s']}",
            )
        )

    merged = merge_tracks_to_chain_row({track: 1}, {track: compute_track_m3(programs)}, owner_uid=uid_map["owner"])
    row = {str(r["uid"]): r["u16_weight"] for r in merged["rows"] if r["u16_weight"] > 0}
    return logs, commitments, row


def _weights_match(query: dict, validator_uid: int, row: dict[str, int]) -> bool:
    observed = query.get(str(validator_uid))
    return (
        isinstance(observed, dict)
        and observed.keys() == row.keys()
        and all(math.isclose(observed[u], w / sum(row.values()), rel_tol=0, abs_tol=1e-12) for u, w in row.items())
        and all(not other for uid, other in query.items() if uid != str(validator_uid))
    )


def _reconcile_emissions(split: list[int], weights: dict, rows: list[dict]) -> dict:
    """Exclude validator dividends. Compare actual miner rao with the two normalized rows."""
    miners = [r for r in rows if r["actor"] in MINERS]
    total = sum(r["emission_rao"] for r in miners)
    _require(total > 0 and len(miners) == len(MINERS), "Missing miner emissions")
    result = {}
    for miner in miners:
        uid = str(miner["uid"])
        expected = sum(
            Q(budget, 65535) * Q(weights[f"mech{i}"].get(uid, 0), sum(weights[f"mech{i}"].values()))
            for i, budget in enumerate(split)
        )
        actual = Q(miner["emission_rao"], total)
        result[uid] = {
            "expected_pct": round(float(expected * 100), 8),
            "observed_pct": round(float(actual * 100), 8),
            "error_pp": round(float(abs(actual - expected) * 100), 8),
        }
    return result


def _btcli_json(args: list[str], wallet_path: Path, endpoint: str) -> Any:
    btcli_bin = Path(sys.executable).parent / "btcli"
    return read_btcli_json(
        [
            str(btcli_bin) if btcli_bin.exists() else "btcli",
            *args,
            "--network",
            endpoint,
            "--wallet-path",
            str(wallet_path),
            "--json",
        ]
    )


@dataclass
class DevWallet:
    """In-memory KeyedWallet wrapper for standard Substrate dev account (`//Alice`)."""

    coldkey: Any
    coldkeypub: Any
    hotkey: Any


def _ok(res: Any, label: str) -> dict[str, Any]:
    """Assert an ExtrinsicResult succeeded and return compact receipt info."""
    if not getattr(res, "success", False):
        raise RuntimeError(f"Extrinsic failed [{label}]: {res}")
    ext_id = str(getattr(res, "extrinsic_id", "") or "")
    blk = getattr(res, "block_number", None)
    if blk is None and "-" in ext_id:
        try:
            blk = int(ext_id.split("-", 1)[0])
        except ValueError:
            blk = None
    fee_obj = getattr(res, "fee", None)
    return {
        "label": label,
        "success": bool(res.success),
        "block": blk,
        "extrinsic_id": ext_id,
        "block_hash": str(getattr(res, "block_hash", "") or ""),
        "fee_tao": round(float(fee_obj.tao), 9) if fee_obj is not None and hasattr(fee_obj, "tao") else None,
    }


def _exec(sub: bt.Subtensor, intent: Any, wallet: Any, label: str) -> dict[str, Any]:
    """Execute a Bittensor v11 Intent on localnet (shielded=False avoids fast-block MEV shield era expiry)."""
    return _ok(sub.execute(intent, wallet, shielded=False), label)


def _create_ephemeral_wallets(wallet_dir: Path) -> tuple[DevWallet, dict[str, bt.Wallet]]:
    import bittensor as bt
    from bittensor.wallet import Keypair

    # Only the caller's freshly created child directory may contain keys.
    wallet_dir.mkdir(mode=0o700, exist_ok=False)

    alice_kp = Keypair.create_from_uri("//Alice")
    alice = DevWallet(coldkey=alice_kp, coldkeypub=alice_kp, hotkey=alice_kp)

    wallets: dict[str, bt.Wallet] = {}
    for name in ACTORS:
        w = bt.Wallet(name=name, path=str(wallet_dir))
        w.create_new_coldkey(use_password=False, overwrite=False, suppress=True)
        w.create_new_hotkey(use_password=False, overwrite=False, suppress=True)
        wallets[name] = w
    return alice, wallets


def run_localnet_e2e(
    endpoint: str = "ws://127.0.0.1:9944",
    wallet_dir: Path | None = None,
    ai_support_tao: float = 10_000.0,
    report_path: Path | None = None,
) -> dict[str, Any]:
    """Treat a supplied wallet_dir as a parent. Only remove our private temporary child."""
    if wallet_dir is not None:
        wallet_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="diffgolf-localnet-", dir=wallet_dir) as directory:
        return _run_experiment(endpoint, Path(directory) / "wallets", ai_support_tao, report_path)


def _run_experiment(endpoint: str, wallet_dir: Path, ai_support_tao: float, report_path: Path | None) -> dict:
    import bittensor as bt

    def cli(args: list[str]) -> Any:
        return _btcli_json(args, wallet_dir, endpoint)

    dms = allocate_demand_budgets({"ai_weights": ai_support_tao}, max_step=None)["dual_mechanism_split"]
    split_u16 = [dms["mech0_u16"], dms["mech1_u16"]]
    _require(sum(split_u16) == 65535 and 0 < split_u16[1] <= 19660, f"Invalid experiment split {split_u16}")
    fixtures = [load_verified_pair(default_data_dir(), dataset) for dataset in DATASETS]
    checks: dict[str, bool] = {}

    def check(key: str, condition: bool) -> None:
        checks[key] = bool(condition)
        _require(checks[key], f"Localnet verification failed: {key}")

    t0 = time.perf_counter()
    tx_log: list[dict[str, Any]] = []

    sub = bt.Subtensor(endpoint)
    try:
        fast_blocks = bool(sub.is_fast_blocks())
        spec_version = int(sub.spec_version)
        start_block = int(sub.block)
        print(
            f"[0/7] Connected to {endpoint} (block={start_block}, spec_version={spec_version}, fast_blocks={fast_blocks})"
        )

        # 1. Create ephemeral wallets & fund from //Alice
        alice, wallets = _create_ephemeral_wallets(wallet_dir)
        # On fast-blocks localnet, new subnets default to tempo=10 which collides with AdminFreezeWindow=10;
        # clear localnet AdminFreezeWindow once via dev //Alice sudo so subnet owner AdminUtils calls work as on mainnet (tempo=360).
        if fast_blocks:
            cur_freeze = int(sub.query(("SubtensorModule", "AdminFreezeWindow")) or 0)
            if cur_freeze > 0:
                inner_fz = sub.compose(bt.calls.AdminUtils.sudo_set_admin_freeze_window(window=0))
                res_fz = sub.submit_call(bt.calls.Sudo.sudo(call=inner_fz), alice)
                tx_log.append(_ok(res_fz, "localnet_bootstrap_clear_admin_freeze_window"))
        reg_cost_tao = float(sub.read("subnet_registration_cost").tao)
        owner_fund = max(2_000.0, reg_cost_tao + 500.0)
        funding_plan = {
            "owner": owner_fund,
            "validator": 300.0,
            "miner_bitx": 25.0,
            "miner_ulp": 25.0,
            "miner_tamper": 25.0,
        }
        print(f"[1/7] Funding ephemeral actors from //Alice (subnet create_cost={reg_cost_tao:.2f} TAO)...")
        for actor, amount in funding_plan.items():
            res = sub.execute(bt.Transfer(dest_ss58=wallets[actor].coldkeypub.ss58_address, amount_tao=amount), alice)
            tx_log.append(_ok(res, f"transfer_alice_to_{actor}_{amount:.0f}_tao"))

        # 2. Create Diffgolf subnet, publish identity, and start emissions
        before_netuids = {int(s["netuid"]) for s in cli(["subnets", "list"])}
        print("[2/7] Registering Diffgolf subnet on-chain...")
        res_reg = sub.execute(bt.RegisterSubnet(hotkey_ss58=wallets["owner"].hotkey.ss58_address), wallets["owner"])
        tx_log.append(_ok(res_reg, "register_subnet"))

        after_subnets = cli(["subnets", "list"])
        new_netuids = sorted({int(s["netuid"]) for s in after_subnets} - before_netuids)
        _require(len(new_netuids) == 1, f"Ambiguous subnet creation: {new_netuids}")
        netuid = new_netuids[0]
        _require(
            sub.query(("SubtensorModule", "SubnetOwnerHotkey"), [netuid]) == wallets["owner"].hotkey.ss58_address,
            "New subnet owner mismatch",
        )
        print(f"      -> Diffgolf assigned NetUID = {netuid}")

        res_id = sub.execute(
            bt.SetSubnetIdentity(
                netuid=netuid,
                subnet_name="Diffgolf",
                github_repo="https://github.com/beautifulrem/diffgolf-shenzhen",
                description="Lossless delta compression algorithm discovery subnet with capped adaptive demand steering",
            ),
            wallets["owner"],
        )
        tx_log.append(_ok(res_id, "set_subnet_identity"))

        # Wait until start_call is allowed, then activate the subnet
        sched = sub.read("subnet_start_schedule", netuid=netuid)
        earliest = int(sched["earliest_start_block"])
        if sub.block < earliest:
            print(f"      -> Waiting for earliest start block #{earliest} (current #{sub.block})...")
            sub.wait_for_block(earliest)
        res_start = sub.execute(bt.StartCall(netuid=netuid), wallets["owner"])
        tx_log.append(_ok(res_start, "start_call"))

        # 3. Configure Dual-Mechanism & Exact Capped Adaptive Demand Split ON-CHAIN
        print(
            f"[3/7] Configuring Dual-Mechanism ON-CHAIN (trim max_n=128 to satisfy max_uids*mechanisms<=256, "
            f"count=2, split_u16={split_u16} [{dms['mech0_base_pct']:.2f}% Base / {dms['mech1_steered_pct']:.2f}% Steered])..."
        )
        # Real Subtensor invariant (spec_version=502): max_allowed_uids * mechanism_count <= 256.
        # Subnet owner trims max_n=128 before raising mechanism_count from 1 to 2.
        tx_log.append(
            _ok(sub.execute(bt.TrimSubnet(netuid=netuid, max_n=128), wallets["owner"]), "trim_subnet_max_128_uids")
        )
        tx_log.append(
            _ok(
                sub.execute(bt.SetMechanismCount(netuid=netuid, mechanism_count=2), wallets["owner"]),
                "set_mechanism_count_2",
            )
        )
        tx_log.append(
            _ok(
                sub.submit_call(
                    bt.calls.AdminUtils.sudo_set_mechanism_emission_split(netuid=netuid, maybe_split=split_u16),
                    wallets["owner"],
                ),
                "sudo_set_mechanism_emission_split",
            )
        )
        # Fast-blocks localnet testing override: disable commit-reveal delay so 1-epoch Yuma completes in ~3s.
        # Production mainnet/testnet retains commit-reveal enabled.
        tx_log.append(
            _ok(
                sub.submit_call(
                    bt.calls.AdminUtils.sudo_set_commit_reveal_weights_enabled(netuid=netuid, enabled=False),
                    wallets["owner"],
                ),
                "localnet_disable_commit_reveal_for_fast_e2e",
            )
        )

        # Verify on-chain mechanism config via BOTH SDK and btcli
        chain_mech_count = int(sub.read("mechanism_count", netuid=netuid))
        chain_mech_split = sub.read("mechanism_emission_split", netuid=netuid)
        btcli_mech_emissions = cli(["hparams", "mechanisms", "emissions", "--netuid", str(netuid)])
        btcli_subnet_show = cli(["subnets", "show", str(netuid)])
        check(
            "subnet_created_and_started",
            btcli_subnet_show["netuid"] == netuid
            and btcli_subnet_show["state"] == "started"
            and btcli_subnet_show["name"] == "Diffgolf"
            and btcli_subnet_show["owner_hotkey"] == wallets["owner"].hotkey.ss58_address,
        )
        check("max_uids_trimmed_to_128_for_dual_mechanism", btcli_subnet_show["max_neurons"] == 128)
        check(
            "dual_mechanism_2_and_split_verified_onchain",
            chain_mech_count == 2
            and chain_mech_split == split_u16
            and btcli_mech_emissions == {"netuid": netuid, "split": split_u16},
        )
        print(f"      -> On-chain verified: mechanism_count={chain_mech_count}, split={chain_mech_split}")

        # 4. Register Validator + 3 Miners and stake TAO onto Validator
        # On 0.25s fast-blocks localnet, MEV Shield's 8-block era (2s) can expire before offchain decryption;
        # enable low-difficulty native PoW registration on the localnet test subnet (12s Testnet/Mainnet uses BurnedRegister).
        print("[4/7] Registering Validator + 3 Miners via native PowRegister and staking Validator...")
        for call in (
            bt.calls.AdminUtils.sudo_set_network_pow_registration_allowed(netuid=netuid, registration_allowed=True),
            bt.calls.AdminUtils.sudo_set_min_difficulty(netuid=netuid, min_difficulty=100),
            bt.calls.AdminUtils.sudo_set_difficulty(netuid=netuid, difficulty=100),
            bt.calls.AdminUtils.sudo_set_weights_set_rate_limit(netuid=netuid, weights_set_rate_limit=0),
        ):
            inner = sub.compose(call)
            tx_log.append(_ok(sub.submit_call(bt.calls.Sudo.sudo(call=inner), alice), f"localnet_{call.function}"))

        # A legitimate wheel row has only one nonzero weight after u16 quantization.
        if int(sub.query(("SubtensorModule", "MinAllowedWeights"), [netuid]) or 0) > 1:
            call = bt.calls.AdminUtils.sudo_set_min_allowed_weights(netuid=netuid, min_allowed_weights=1)
            tx_log.append(
                _ok(
                    sub.submit_call(bt.calls.Sudo.sudo(call=sub.compose(call)), alice),
                    "localnet_sudo_set_min_allowed_weights",
                )
            )
            _require(
                int(sub.query(("SubtensorModule", "MinAllowedWeights"), [netuid])) == 1,
                "Localnet minimum weight count did not change",
            )

        for actor in ("validator", *MINERS):
            w = wallets[actor]
            pow_intent = sub.mine_pow_registration(
                netuid=netuid,
                hotkey_ss58=w.hotkey.ss58_address,
                coldkey_ss58=w.coldkeypub.ss58_address,
            )
            tx_log.append(_exec(sub, pow_intent, w, f"pow_register_{actor}"))
        tx_log.append(
            _exec(
                sub,
                bt.AddStake(
                    hotkey_ss58=wallets["validator"].hotkey.ss58_address,
                    netuid=netuid,
                    amount_tao=200.0,
                    slippage_protection=False,
                ),
                wallets["validator"],
                "add_stake_validator_200_tao",
            )
        )

        mg_pre = sub.read("metagraph", netuid=netuid)
        hk_to_uid = {hk: idx for idx, hk in enumerate(mg_pre["hotkeys"])}
        uid_map = {actor: hk_to_uid[wallets[actor].hotkey.ss58_address] for actor in wallets}
        print(f"      -> Registered UIDs on NetUID {netuid}: {uid_map}")

        hotkeys = mg_pre["hotkeys"]
        check(
            "registered_hotkeys_match_uids",
            uid_map == {name: i for i, name in enumerate(ACTORS)} and len(hotkeys) == len(ACTORS),
        )

        print("[5/7] Publishing separate wheel and BF16 patch commitments...")
        patches = {}
        blocks = {}
        for mechid, (old, new, _) in enumerate(fixtures):
            patches[mechid] = _build_patches(mechid, old, new)
            blocks[mechid] = {}
        check(
            "fixture_payloads_match_reference",
            [[len(p.data) for p in entries if p.actor != "miner_tamper"] for entries in patches.values()]
            == [[1664, 7891], [324836, 308365]],
        )
        for actor in MINERS:
            wallet = wallets[actor]
            hotkey = wallet.hotkey.ss58_address
            for mechid, candidates in patches.items():
                patch = next(p for p in candidates if p.actor == actor)
                payload = json.dumps(patch.commitment(netuid, mechid, hotkey), separators=(",", ":"))
                receipt = _exec(
                    sub,
                    bt.SetChannelCommitment(
                        netuid=netuid,
                        mechid=mechid,
                        channel=0,
                        data=payload,
                        max_burn_tao=1.0,
                        hotkey_ss58=hotkey,
                    ),
                    wallet,
                    f"set_channel_commitment_{actor}_mech{mechid}",
                )
                tx_log.append(receipt)
                blocks[mechid][actor] = int(receipt["block"])

        last_commit = max(max(b.values()) for b in blocks.values())
        deadline = time.monotonic() + 120
        while int(sub.finalized_block) < last_commit:
            _require(time.monotonic() < deadline, "Commitment finalization timed out")
            time.sleep(0.5)
        fin_block = int(sub.finalized_block)
        fin_info = sub.block_info(fin_block)
        fin_hash = str(getattr(fin_info, "hash", "") or "")
        blind_seed = hashlib.sha256(f"diffgolf:local:{netuid}:{fin_block}:{fin_hash}".encode()).hexdigest()[:32]
        print(
            f"[6/7] Validator anchored finalized block #{fin_block} ({fin_hash[:18]}...), verifying patches & submitting weights..."
        )

        check(
            "anchor_after_commitments", fin_block >= last_commit and fin_hash.startswith("0x") and len(fin_hash) == 66
        )
        verification_log = []
        commitments = {}
        submitted = {}
        for mechid, (old, new, _) in enumerate(fixtures):
            key = f"mech{mechid}"
            logs, commitments[key], submitted[key] = _verify_mechanism(
                netuid,
                mechid,
                old,
                new,
                patches[mechid],
                uid_map,
                hotkeys,
                blocks[mechid],
                cli,
            )
            verification_log.extend(logs)
        check(
            "axonless_commitments_verified_via_btcli",
            len(verification_log) == 2 * len(MINERS)
            and all(v["commitment_verified_onchain"] for v in verification_log),
        )
        # Regression targets for these pinned data and codecs. Never use them as the submitted row.
        check("distinct_m3_weight_rows", submitted == {"mech0": {"2": 65535}, "mech1": {"2": 2436, "3": 65535}})
        print(f"      -> Verified M3 rows {submitted}")

        submit_blocks = []
        for mechid in range(len(DATASETS)):
            graph = sub.read("metagraph", netuid=netuid)
            _require(
                graph["hotkeys"] == hotkeys and graph["validator_permit"][uid_map["validator"]],
                "UID mapping or validator permit changed before submission",
            )
            row = submitted[f"mech{mechid}"]
            receipt = _exec(
                sub,
                bt.SetWeights(
                    netuid=netuid,
                    uids=[int(uid) for uid in row],
                    weights=[w / 65535.0 for w in row.values()],
                    mechid=mechid,
                    version_key=0,
                    raw_u16=False,
                ),
                wallets["validator"],
                f"set_weights_mech{mechid}",
            )
            tx_log.append(receipt)
            submit_blocks.append(int(receipt["block"]))
        submit_block = max(submit_blocks)
        queried = {}
        for mechid in range(len(DATASETS)):
            key = f"mech{mechid}"
            queried[key] = cli(["query", "weights", "--netuid", str(netuid), "--mechid", str(mechid)])
            check(
                f"{key}_weights_verified_via_btcli", _weights_match(queried[key], uid_map["validator"], submitted[key])
            )

        print(f"[7/7] Waiting for Yuma settlement after both submissions (block #{submit_block})...")
        deadline = time.monotonic() + 120
        while True:
            mg_post = sub.read("metagraph", netuid=netuid)
            if int(mg_post["last_step"]) > submit_block and all(
                int(mg_post["emission"][uid_map[a]]) > 0 for a in MINERS[:2]
            ):
                break
            _require(time.monotonic() < deadline, "No complete Yuma settlement after both submissions")
            time.sleep(1.0)

        tempo = int(mg_post["tempo"])
        post_block = int(mg_post["block"])
        check(
            "post_yuma_after_both_submissions",
            fin_block < min(submit_blocks) and submit_block < int(mg_post["last_step"]) <= post_block,
        )
        btcli_metagraph = cli(["subnets", "metagraph", str(netuid)])
        neuron_count = int(btcli_metagraph["num_uids"])
        check(
            "neuron_count_and_hotkeys_verified",
            neuron_count == len(btcli_metagraph["hotkeys"]) == int(mg_post["num_uids"]) == len(ACTORS)
            and btcli_metagraph["hotkeys"] == mg_post["hotkeys"] == hotkeys
            and int(btcli_metagraph["netuid"]) == netuid,
        )
        # The default metagraph carries mechanism 0 incentives and combined
        # emissions. Read each mechanism's own incentives at the very same block.
        incentives = {}
        for mechid in range(len(DATASETS)):
            key = f"mech{mechid}"
            graph = sub.runtime(("SubnetInfoRuntimeApi", "get_mechagraph"), [netuid, mechid], block=post_block)
            _require(graph["hotkeys"] == hotkeys and int(graph["block"]) == post_block, f"Stale {key} metagraph")
            incentives[key] = [int(v) for v in graph["incentives"]]
            row = submitted[key]
            check(
                f"{key}_incentives_verified",
                len(incentives[key]) == neuron_count
                and all(
                    abs(inc - 65535 * row[str(uid)] / sum(row.values())) <= 2 if str(uid) in row else inc == 0
                    for uid, inc in enumerate(incentives[key])
                ),
            )
        check("default_incentives_match_mech0", incentives["mech0"] == list(mg_post["incentives"]))

        post_rows = []
        by_actor: dict[str, dict[str, Any]] = {}
        trust_list = mg_post.get("trust") or []
        consensus_list = mg_post.get("consensus") or []
        for actor, uid in sorted(uid_map.items(), key=lambda kv: kv[1]):
            row = {
                "actor": actor,
                "uid": uid,
                "hotkey": mg_post["hotkeys"][uid],
                "validator_permit": bool(mg_post["validator_permit"][uid]),
                "total_stake_alpha": round(float(mg_post["total_stake"][uid]) / 1e9, 6),
                "incentive_u16": int(mg_post["incentives"][uid]),
                "incentive_pct": round(int(mg_post["incentives"][uid]) / 65535.0 * 100.0, 4),
                "dividends_u16": int(mg_post["dividends"][uid]),
                "emission_rao": int(mg_post["emission"][uid]),
                "emission_alpha": round(int(mg_post["emission"][uid]) / 1e9, 9),
                "consensus_u16": int(consensus_list[uid]) if uid < len(consensus_list) else None,
                "trust_u16": int(trust_list[uid]) if uid < len(trust_list) else None,
            }
            post_rows.append(row)
            by_actor[actor] = row

        check(
            "validator_permit_and_dividends_active",
            by_actor["validator"]["validator_permit"] and by_actor["validator"]["dividends_u16"] > 0,
        )
        check(
            "owner_hotkey_zero_miner_weight_no_burn_trap",
            by_actor["owner"]["incentive_u16"] == by_actor["owner"]["emission_rao"] == 0,
        )
        check(
            "tampered_miner_incentive_strictly_zero", all(v[uid_map["miner_tamper"]] == 0 for v in incentives.values())
        )
        check("tampered_miner_emission_strictly_zero", by_actor["miner_tamper"]["emission_rao"] == 0)
        check("miner_pool_excludes_dividends", all(by_actor[a]["dividends_u16"] == 0 for a in MINERS))
        check(
            "bitx_emission_gt_ulp_gt_zero",
            by_actor["miner_bitx"]["emission_rao"] > by_actor["miner_ulp"]["emission_rao"] > 0,
        )
        reconciliation = _reconcile_emissions(split_u16, submitted, post_rows)
        check(
            "miner_emissions_match_split",
            all(r["error_pp"] <= EMISSION_TOLERANCE * 100 for r in reconciliation.values()),
        )
        check("extrinsics_succeeded", all(tx["success"] and tx["block"] for tx in tx_log))

        elapsed = round(time.perf_counter() - t0, 2)
        report = {
            "evidence_version": 2,
            "status": "PASSED_END_TO_END_ON_SUBTENSOR_LOCALNET",
            "elapsed_sec": elapsed,
            "chain": {
                "endpoint": endpoint,
                "spec_version": spec_version,
                "fast_blocks": fast_blocks,
                "netuid": netuid,
                "tempo_blocks": tempo,
                "start_block": start_block,
                "anchor_finalized_block": fin_block,
                "anchor_finalized_hash": fin_hash,
                "blind_draw_seed": blind_seed,
                "weights_submit_block": submit_block,
                "post_yuma_block": int(mg_post["block"]),
                "post_yuma_last_step": int(mg_post["last_step"]),
                "subnet_state": btcli_subnet_show["state"],
                "subnet_name": btcli_subnet_show["name"],
                "max_neurons": btcli_subnet_show["max_neurons"],
            },
            "dual_mechanism_onchain": {
                "mechanism_count": chain_mech_count,
                "requested_split_u16": split_u16,
                "chain_split_raw": chain_mech_split,
                "btcli_mechanism_emissions": btcli_mech_emissions,
                "ai_support_tao_input": ai_support_tao,
                "mech0_base_pct": dms["mech0_base_pct"],
                "mech1_steered_pct": dms["mech1_steered_pct"],
            },
            "verification_log": verification_log,
            "submitted_weights_u16": submitted,
            "btcli_weights_query": queried,
            "onchain_commitments_verified": commitments,
            "post_yuma_metagraph": post_rows,
            "post_yuma_incentives_u16": incentives,
            "miner_emission_reconciliation": reconciliation,
            "btcli_metagraph_summary": {
                "netuid": btcli_metagraph["netuid"],
                "neuron_count": neuron_count,
                "num_uids": btcli_metagraph["num_uids"],
                "hotkeys": btcli_metagraph["hotkeys"],
            },
            "extrinsics_count": len(tx_log),
            "extrinsics": tx_log,
            "assertions": checks,
            "notes": [
                "One fixed fixture per mechanism, with a finalized block anchor. Not a full 24-family round.",
                "Localnet only. Commit-reveal and the weight rate limit were disabled for this experiment.",
                "Default metagraph incentive is mechanism 0. Miner emission shares exclude validator dividends.",
            ],
        }

        if report_path is not None:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=report_path.parent) as staging:
                staged = Path(staging) / "evidence.json"
                staged.write_text(
                    json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
                )
                staged.replace(report_path)

        print(
            f"\n=== ALL LOCALNET E2E ASSERTIONS PASSED in {elapsed}s (NetUID {netuid}, {len(tx_log)} on-chain extrinsics) ==="
        )
        for row in post_rows:
            print(
                f"  UID {row['uid']} ({row['actor']:12s}) | permit={row['validator_permit']!s:5s} | "
                f"incentive={row['incentive_pct']:7.3f}% ({row['incentive_u16']:5d}/65535) | "
                f"dividends={row['dividends_u16']:5d} | emission={row['emission_alpha']:.6f} Alpha"
            )
        return report
    finally:
        sub.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Diffgolf E2E test on Bittensor Subtensor Localnet")
    parser.add_argument("--endpoint", default="ws://127.0.0.1:9944")
    parser.add_argument("--ai-support-tao", type=float, default=10_000.0)
    parser.add_argument("--report", type=Path, default=None, help="Optional JSON path to save full E2E proof")
    args = parser.parse_args()
    run_localnet_e2e(endpoint=args.endpoint, ai_support_tao=args.ai_support_tao, report_path=args.report)


if __name__ == "__main__":
    main()
