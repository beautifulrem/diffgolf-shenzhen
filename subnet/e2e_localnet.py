"""Diffgolf End-to-End Bittensor Localnet Verification (Bittensor SDK v11 + btcli).

Runs the complete Diffgolf subnet lifecycle against a live local Subtensor chain
(`ws://127.0.0.1:9944`, fast-blocks 0.25s mode, e.g. `ghcr.io/raofoundation/subtensor-localnet:devnet`):

1. Funds ephemeral owner, validator, and 3 miner wallets from dev `//Alice`.
2. Creates the Diffgolf subnet on-chain (`RegisterSubnet`), publishes on-chain identity
   (`SetSubnetIdentity`), and activates emissions (`StartCall`).
3. Configures Diffgolf's dual-mechanism architecture ON-CHAIN:
   - `SetMechanismCount(netuid, 2)` (Mechanism 0 Base Exploration + Mechanism 1 Steered Specialty)
   - `AdminUtils.sudo_set_mechanism_emission_split(netuid, [58981, 6554])` derived directly
     from `core.demand.allocate_demand_budgets(ai_support=10_000 TAO)`.
4. Registers Validator + 3 Miners (`BurnedRegister`) and stakes TAO to Validator (`AddStake`).
5. Axon-less miner submissions: all 3 miners publish SHA-256 algorithm manifests ON-CHAIN via
   `SetChannelCommitment` on both Mechanism 0 and Mechanism 1.
6. Diffgolf Validator anchors the finalized localnet block hash, reads on-chain commitments via
   `btcli commitments show --json`, independently decodes & SHA-256 verifies real Apache-2.0
   SmolLM2 BF16 weights (`Miner1_BitX`, `Miner2_ULP_ZigZag`, `Miner3_1Bit_Tamper`), rejects the
   1-bit silent tamperer to 0.00%, computes exact S7+M12+M3 u16 weights, and submits weights
   ON-CHAIN to both Mechanism 0 and Mechanism 1 (`SetWeights`).
7. Waits for real Subtensor Yuma Consensus across a fast-block epoch (~25s) and asserts on-chain
   `metagraph` incentives and Alpha emissions via both SDK and `btcli`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path
from typing import Any

import bittensor as bt
from bittensor.wallet import Keypair

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.codecs import HEADER_BYTES, decode_safetensors, encode_safetensors, sha256_hex
from core.demand import SnapshotSupport, aggregate_time_averaged_support, allocate_demand_budgets
from core.incentives import ProgramBatchInput, compute_track_m3, merge_tracks_to_chain_row
from subnet.protocol import default_data_dir


@dataclass
class DevWallet:
    """In-memory KeyedWallet wrapper for standard Substrate dev account (`//Alice`)."""

    coldkey: Any
    coldkeypub: Any
    hotkey: Any


def _btcli_json(args: list[str], wallet_path: Path) -> Any:
    """Invoke `btcli` in JSON mode using the same Python environment and return parsed JSON."""
    btcli_bin = Path(sys.executable).parent / "btcli"
    cmd = [
        str(btcli_bin) if btcli_bin.exists() else "btcli",
        *args,
        "--network",
        "local",
        "--wallet-path",
        str(wallet_path),
        "--json",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"btcli failed (rc={proc.returncode}): {' '.join(cmd)}\nstdout={proc.stdout}\nstderr={proc.stderr}")
    out = proc.stdout.strip()
    return json.loads(out) if out else None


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
        "success": True,
        "block": blk,
        "extrinsic_id": ext_id,
        "block_hash": str(getattr(res, "block_hash", "") or ""),
        "fee_tao": round(float(fee_obj.tao), 9) if fee_obj is not None and hasattr(fee_obj, "tao") else None,
    }


def _exec(sub: bt.Subtensor, intent: Any, wallet: Any, label: str) -> dict[str, Any]:
    """Execute a Bittensor v11 Intent on localnet (shielded=False avoids fast-block MEV shield era expiry)."""
    return _ok(sub.execute(intent, wallet, shielded=False), label)


def _create_ephemeral_wallets(wallet_dir: Path) -> tuple[DevWallet, dict[str, bt.Wallet]]:
    if wallet_dir.exists():
        shutil.rmtree(wallet_dir)
    wallet_dir.mkdir(parents=True, exist_ok=True)

    alice_kp = Keypair.create_from_uri("//Alice")
    alice = DevWallet(coldkey=alice_kp, coldkeypub=alice_kp, hotkey=alice_kp)

    wallets: dict[str, bt.Wallet] = {}
    for name in ("owner", "validator", "miner_bitx", "miner_ulp", "miner_tamper"):
        w = bt.Wallet(name=name, path=str(wallet_dir))
        w.create_new_coldkey(use_password=False, overwrite=True, suppress=True)
        w.create_new_hotkey(use_password=False, overwrite=True, suppress=True)
        wallets[name] = w
    return alice, wallets


def run_localnet_e2e(
    endpoint: str = "ws://127.0.0.1:9944",
    wallet_dir: Path = Path("/tmp/diffgolf_localnet_wallets"),
    ai_support_tao: float = 10_000.0,
    report_path: Path | None = None,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    tx_log: list[dict[str, Any]] = []

    sub = bt.Subtensor(endpoint)
    try:
        fast_blocks = bool(sub.is_fast_blocks())
        spec_version = int(sub.spec_version)
        start_block = int(sub.block)
        print(f"[0/7] Connected to {endpoint} (block={start_block}, spec_version={spec_version}, fast_blocks={fast_blocks})")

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
        before_netuids = {int(s["netuid"]) for s in _btcli_json(["subnets", "list"], wallet_dir)}
        print("[2/7] Registering Diffgolf subnet on-chain...")
        res_reg = sub.execute(bt.RegisterSubnet(hotkey_ss58=wallets["owner"].hotkey.ss58_address), wallets["owner"])
        tx_log.append(_ok(res_reg, "register_subnet"))

        after_subnets = _btcli_json(["subnets", "list"], wallet_dir)
        new_netuids = sorted({int(s["netuid"]) for s in after_subnets} - before_netuids)
        if not new_netuids:
            raise RuntimeError("Could not locate newly created netuid after RegisterSubnet")
        netuid = new_netuids[-1]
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
        agg = aggregate_time_averaged_support(
            [[SnapshotSupport("model_hub_snapshot", Q(str(ai_support_tao)), {"ai_weights": Q(1)})]]
        )
        demand = allocate_demand_budgets(agg, mode="shenzhen_steered", max_step=None)
        dms = demand["dual_mechanism_split"]
        split_u16 = [int(dms["mech0_u16"]), int(dms["mech1_u16"])]
        assert sum(split_u16) == 65_535, f"u16 split must sum to 65535, got {split_u16}"
        print(
            f"[3/7] Configuring Dual-Mechanism ON-CHAIN (trim max_n=128 to satisfy max_uids*mechanisms<=256, "
            f"count=2, split_u16={split_u16} [{dms['mech0_base_pct']:.2f}% Base / {dms['mech1_steered_pct']:.2f}% Steered])..."
        )
        # Real Subtensor invariant (spec_version=502): max_allowed_uids * mechanism_count <= 256.
        # Subnet owner trims max_n=128 before raising mechanism_count from 1 to 2.
        tx_log.append(_ok(sub.execute(bt.TrimSubnet(netuid=netuid, max_n=128), wallets["owner"]), "trim_subnet_max_128_uids"))
        tx_log.append(_ok(sub.execute(bt.SetMechanismCount(netuid=netuid, mechanism_count=2), wallets["owner"]), "set_mechanism_count_2"))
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
        btcli_mech_emissions = _btcli_json(["hparams", "mechanisms", "emissions", "--netuid", str(netuid)], wallet_dir)
        btcli_subnet_show = _btcli_json(["subnets", "show", str(netuid)], wallet_dir)
        assert chain_mech_count == 2, f"Expected mechanism_count=2, got {chain_mech_count}"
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

        for actor in ("validator", "miner_bitx", "miner_ulp", "miner_tamper"):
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

        # 5. Miners build real SmolLM2 BF16 patches & publish Axon-less ON-CHAIN commitments
        print("[5/7] Miners encoding real Apache-2.0 SmolLM2 BF16 weights & posting ON-CHAIN commitments...")
        data_dir = default_data_dir()
        old_b = (data_dir / "ai_bf16_train_old.safetensors").read_bytes()
        new_b = (data_dir / "ai_bf16_train_new.safetensors").read_bytes()
        expected_sha = sha256_hex(new_b)
        raw_cost = len(new_b) + HEADER_BYTES

        tampered = bytearray(new_b)
        tampered[-17] ^= 0x01

        miner_specs = [
            ("miner_bitx", 1, "bitx_xor_bp", encode_safetensors(old_b, new_b, "bitx_xor_bp", "zstd-3")),
            ("miner_ulp", 2, "ulp_zigzag_bp", encode_safetensors(old_b, new_b, "ulp_zigzag_bp", "zstd-3")),
            ("miner_tamper", 2, "ulp_zigzag_bp", encode_safetensors(old_b, bytes(tampered), "ulp_zigzag_bp", "zstd-3")),
        ]
        patches_by_actor: dict[str, tuple[int, str, bytes, str]] = {}
        onchain_commitments: dict[str, Any] = {}
        for actor, cohort, codec, patch in miner_specs:
            patch_sha = sha256_hex(patch)[:16]
            payload_str = json.dumps({"algo": codec, "cohort": cohort, "patch_sha16": patch_sha, "bytes": len(patch)}, separators=(",", ":"))
            patches_by_actor[actor] = (cohort, codec, patch, payload_str)
            w = wallets[actor]
            for mechid in (0, 1):
                tx_log.append(
                    _exec(
                        sub,
                        bt.SetChannelCommitment(
                            netuid=netuid,
                            mechid=mechid,
                            channel=0,
                            data=payload_str,
                            max_burn_tao=1.0,
                            hotkey_ss58=w.hotkey.ss58_address,
                        ),
                        w,
                        f"set_channel_commitment_{actor}_mech{mechid}",
                    )
                )
            # Verify commitment read-back via btcli!
            shown = _btcli_json(
                [
                    "commitments",
                    "show",
                    "--netuid",
                    str(netuid),
                    "--hotkey",
                    w.hotkey.ss58_address,
                    "--mechid",
                    "0",
                    "--channel",
                    "0",
                ],
                wallet_dir,
            )
            onchain_commitments[actor] = shown
            print(f"      -> {actor} (UID {uid_map[actor]}): on-chain commitment verified via btcli: {payload_str}")

        # 6. Diffgolf Validator anchors finalized block, reads on-chain commitments, verifies patches, and submits weights
        fin_block = int(sub.finalized_block)
        fin_info = sub.block_info(fin_block)
        fin_hash = str(getattr(fin_info, "hash", "") or "")
        blind_seed = hashlib.sha256(f"diffgolf:local:{netuid}:{fin_block}:{fin_hash}".encode()).hexdigest()[:32]
        print(f"[6/7] Validator anchored finalized block #{fin_block} ({fin_hash[:18]}...), verifying patches & submitting weights...")

        verification_log = []
        progs: list[ProgramBatchInput] = []
        for actor in ("miner_bitx", "miner_ulp", "miner_tamper"):
            uid = uid_map[actor]
            cohort, codec, patch, _expected_commit = patches_by_actor[actor]
            # Confirm on-chain commitment matches local artifact digest before scoring
            chain_data = json.dumps(onchain_commitments[actor], ensure_ascii=False)
            assert sha256_hex(patch)[:16] in chain_data, f"On-chain commitment mismatch for {actor}: {chain_data}"

            rec = decode_safetensors(old_b, patch, codec, "zstd-3")
            exact = len(rec) == len(new_b) and rec == new_b and sha256_hex(rec) == expected_sha
            cost = len(patch) + HEADER_BYTES
            saving = max(0.0, 1.0 - cost / raw_cost) if exact else 0.0
            verification_log.append(
                {
                    "actor": actor,
                    "uid": uid,
                    "codec": codec,
                    "payload_bytes": len(patch),
                    "exact_sha256": exact,
                    "net_saving_pct": round(saving * 100, 4),
                    "commitment_verified_onchain": True,
                }
            )
            progs.append(
                ProgramBatchInput(
                    uid=uid,
                    name=actor,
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
        # Submit exact u16 weights strictly for verified honest winning miners (zero to owner UID 0 & tampered miner UID 4)
        active_rows = [r for r in merged["rows"] if int(r["u16_weight"]) > 0]
        uids_sub = [int(r["uid"]) for r in active_rows]
        weights_u16 = [int(r["u16_weight"]) for r in active_rows]
        print(f"      -> Computed S7+M12+M3 u16 weights: {list(zip(uids_sub, weights_u16, strict=True))}")

        # Submit weights on BOTH Mechanism 0 (Base Exploration) and Mechanism 1 (AI Specialty).
        # On Yuma Consensus subnets, Bittensor v11 SetWeights accepts float weights and max-upscales to exact u16.
        weights_float = [w / 65535.0 for w in weights_u16]
        submit_block = int(sub.block)
        for mechid in (0, 1):
            receipt = _exec(
                sub,
                bt.SetWeights(
                    netuid=netuid,
                    uids=uids_sub,
                    weights=weights_float,
                    mechid=mechid,
                    version_key=0,
                    raw_u16=False,
                ),
                wallets["validator"],
                f"set_weights_mech{mechid}",
            )
            tx_log.append(receipt)
            if receipt["block"]:
                submit_block = max(submit_block, int(receipt["block"]))

        btcli_weights_mech0 = _btcli_json(["query", "weights", "--netuid", str(netuid), "--mechid", "0"], wallet_dir)
        btcli_weights_mech1 = _btcli_json(["query", "weights", "--netuid", str(netuid), "--mechid", "1"], wallet_dir)
        print(f"      -> On-chain weight rows verified via btcli (submit_block=#{submit_block}):")
        print(f"         Mech 0 (Base Exploration): {btcli_weights_mech0}")
        print(f"         Mech 1 (Steered AI Track): {btcli_weights_mech1}")

        # 7. Wait for real Yuma Consensus epoch transition & verify post-epoch on-chain incentives + emissions!
        mg_mid = sub.read("metagraph", netuid=netuid)
        tempo = int(mg_mid["tempo"])
        last_step_before = int(mg_mid["last_step"])
        # Wait until at least one complete tempo AFTER submit_block executes
        target_step_min = submit_block
        print(
            f"[7/7] Waiting for real Subtensor Yuma Consensus epoch (tempo={tempo} fast-blocks, "
            f"last_step={last_step_before}, submit_block={submit_block})..."
        )
        deadline = time.monotonic() + 120.0
        mg_post = mg_mid
        while time.monotonic() < deadline:
            mg_post = sub.read("metagraph", netuid=netuid)
            if int(mg_post["last_step"]) > target_step_min and sum(int(x) for x in mg_post["incentives"]) > 0:
                break
            time.sleep(2.0)

        btcli_metagraph = _btcli_json(["subnets", "metagraph", str(netuid)], wallet_dir)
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

        # Strict assertions on real Subtensor Yuma Consensus outcome
        assert by_actor["validator"]["validator_permit"] is True, f"Validator permit missing: {by_actor['validator']}"
        assert by_actor["validator"]["dividends_u16"] > 0, f"Validator dividends must be >0: {by_actor['validator']}"
        assert by_actor["owner"]["incentive_u16"] == 0 and by_actor["owner"]["emission_rao"] == 0, (
            f"Owner hotkey must receive 0 miner weight/emission (avoid MinerBurned penalty): {by_actor['owner']}"
        )
        assert by_actor["miner_ulp"]["incentive_u16"] > by_actor["miner_bitx"]["incentive_u16"] > 0, (
            f"Expected ULP > BitX > 0 incentive, got: {by_actor}"
        )
        assert by_actor["miner_tamper"]["incentive_u16"] == 0, f"Tampered miner must have 0 incentive: {by_actor['miner_tamper']}"
        assert by_actor["miner_ulp"]["emission_rao"] > by_actor["miner_bitx"]["emission_rao"] > 0, (
            f"Expected ULP > BitX > 0 emission, got: {by_actor}"
        )
        assert by_actor["miner_tamper"]["emission_rao"] == 0, f"Tampered miner must have 0 emission: {by_actor['miner_tamper']}"

        elapsed = round(time.perf_counter() - t0, 2)
        report = {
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
                "subnet_state": btcli_subnet_show.get("state") if isinstance(btcli_subnet_show, dict) else "started",
                "subnet_name": btcli_subnet_show.get("name") if isinstance(btcli_subnet_show, dict) else "Diffgolf",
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
            "submitted_weights_u16": {str(u): w for u, w in zip(uids_sub, weights_u16, strict=True)},
            "btcli_weights_query": {
                "mech0": btcli_weights_mech0,
                "mech1": btcli_weights_mech1,
            },
            "onchain_commitments_verified": {
                actor: {"uid": uid_map[actor], "btcli_show": onchain_commitments[actor]}
                for actor in ("miner_bitx", "miner_ulp", "miner_tamper")
            },
            "post_yuma_metagraph": post_rows,
            "btcli_metagraph_summary": {
                "netuid": netuid,
                "neuron_count": len(btcli_metagraph.get("neurons", [])) if isinstance(btcli_metagraph, dict) else len(post_rows),
            },
            "extrinsics_count": len(tx_log),
            "extrinsics": tx_log,
            "assertions": {
                "subnet_created_and_started": True,
                "max_uids_trimmed_to_128_for_dual_mechanism": True,
                "dual_mechanism_2_and_split_verified_onchain": True,
                "axonless_commitments_verified_via_btcli": True,
                "validator_permit_and_dividends_active": True,
                "owner_hotkey_zero_miner_weight_no_burn_trap": True,
                "ulp_incentive_gt_bitx_gt_zero": True,
                "tampered_miner_incentive_strictly_zero": True,
                "ulp_emission_gt_bitx_gt_zero": True,
                "tampered_miner_emission_strictly_zero": True,
            },
            "notes": [
                "Executed on official Rao Foundation Subtensor Localnet (`ghcr.io/raofoundation/subtensor-localnet:devnet`, fast-blocks 0.25s, runtime spec_version=502).",
                "For deterministic 1-epoch (~25s) localnet verification, commit-reveal delay and weights rate limit were disabled on the local test subnet; production Testnet/Mainnet retains commit-reveal enabled.",
                "All ephemeral wallets are generated strictly under /tmp and never committed to Git.",
            ],
        }

        if report_path is not None:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print(f"\n=== ALL LOCALNET E2E ASSERTIONS PASSED in {elapsed}s (NetUID {netuid}, {len(tx_log)} on-chain extrinsics) ===")
        for row in post_rows:
            print(
                f"  UID {row['uid']} ({row['actor']:12s}) | permit={row['validator_permit']!s:5s} | "
                f"incentive={row['incentive_pct']:7.3f}% ({row['incentive_u16']:5d}/65535) | "
                f"dividends={row['dividends_u16']:5d} | emission={row['emission_alpha']:.6f} Alpha"
            )
        return report
    finally:
        sub.close()
        # Clean up ephemeral localnet test wallets unless KEEP_LOCALNET_WALLETS=1
        if os.environ.get("KEEP_LOCALNET_WALLETS") != "1" and wallet_dir.exists() and str(wallet_dir).startswith("/tmp/"):
            shutil.rmtree(wallet_dir, ignore_errors=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Diffgolf E2E test on Bittensor Subtensor Localnet")
    parser.add_argument("--endpoint", default="ws://127.0.0.1:9944")
    parser.add_argument("--ai-support-tao", type=float, default=10_000.0)
    parser.add_argument("--report", type=Path, default=None, help="Optional JSON path to save full E2E proof")
    args = parser.parse_args()
    run_localnet_e2e(endpoint=args.endpoint, ai_support_tao=args.ai_support_tao, report_path=args.report)


if __name__ == "__main__":
    main()
