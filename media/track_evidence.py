"""Read-only checks on the three sources behind the film and presentation."""

import json
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
FACTS = (DOCS / "FACTS.md").read_text().replace("{,}", ",")
SIZES = (269060689, 153096713, 140702329)
GAIN = 1 - SIZES[-1] / SIZES[-2]
RECORD, NEW = 90000, 89150
SHARE = 1 - (NEW / RECORD) ** 64


def run_data(name):
    evidence = json.loads((DOCS / f"localnet_{name}_evidence.json").read_text())
    chain = evidence["chain"]
    assert evidence["status"] == "PASSED_END_TO_END_ON_SUBTENSOR_LOCALNET"
    assert (chain["spec_version"], chain["netuid"]) == (502, 2)
    assert all(evidence["assertions"].values())
    assert evidence["extrinsics_count"] == len(evidence["extrinsics"]) == 30
    assert all(row["success"] for row in evidence["extrinsics"])
    assert evidence["dual_mechanism_onchain"]["chain_split_raw"] == [58981, 6554]
    assert all(row["commitment_verified_onchain"] for row in evidence["verification_log"])
    return evidence


SINGLE = run_data("e2e")
DUAL = run_data("dual_mech")
SPLIT = DUAL["dual_mechanism_onchain"]
RECON = DUAL["miner_emission_reconciliation"]
ERROR = max(row["error_pp"] for row in RECON.values())
INCENTIVES = {row["uid"]: row["incentive_pct"] for row in SINGLE["post_yuma_metagraph"]}
TAMPER = next(row for row in DUAL["verification_log"] if row["mechid"] == 1 and row["uid"] == 4)
STAKE = int(SPLIT["ai_support_tao_input"])


def allocation(wallets):
    # Aggregate before saturation, using exact rational arithmetic (FACTS §二.4).
    total = sum([Fraction(STAKE, wallets)] * wallets)
    return Fraction(1, 10) + Fraction(1, 5) * total / (total + 10000)


DRIFT = float(abs(allocation(1) - allocation(100)))


def verify():
    for keyword in [
        *(f"{n:,} B" for n in SIZES),
        f"+{GAIN:.2%}",
        f"{SHARE:.4%}",
        "89,150",
        "90,000",
        "100%",
        "Apache-2.0",
        "10,000",
        "±5 pp",
        "0.000000",
        "20%",
        "30%",
        "70%",
        "1,641",
        "1,146",
        "80.39%",
        "40.62%",
        "63.93%",
        "50.74%",
        "65.74%",
        "8.09%",
        "7.93%",
        "1,664",
        "7,891",
    ]:
        assert keyword in FACTS, keyword
    assert STAKE == 10000 and allocation(1) == allocation(100) == Fraction(1, 5)
    original = bytearray((ROOT / "data/ai_bf16_train_new.safetensors").read_bytes())
    assert len(original) == 524687 and original[-17] == 188
    assert sha256(original).hexdigest() == TAMPER["expected_sha256"]
    original[-17] ^= 1
    assert sha256(original).hexdigest() == TAMPER["restored_sha256"] and not TAMPER["exact_sha256"]
    assert {row["dataset"] for row in DUAL["verification_log"] if row["mechid"] == 0} == {"pkg_wheel"}
    assert {row["dataset"] for row in DUAL["verification_log"] if row["mechid"] == 1} == {"ai_bf16_train"}
    assert [round(INCENTIVES[i], 1) for i in (3, 2, 4, 0)] == [96.4, 3.6, 0, 0]
    assert SINGLE["chain"]["post_yuma_block"] == 249 and DUAL["chain"]["post_yuma_block"] == 252
    assert [SPLIT["mech0_base_pct"], SPLIT["mech1_steered_pct"]] == [90, 10]
    amounts = {row["uid"]: row["emission_rao"] for row in DUAL["post_yuma_metagraph"] if row["uid"] >= 2}
    rows = {k: [row.get(str(i), 0) for i in range(5)] for k, row in DUAL["submitted_weights_u16"].items()}
    assert [max(range(len(rows[k])), key=rows[k].__getitem__) for k in ("mech0", "mech1")] == [2, 3]
    for uid, amount in amounts.items():
        row = RECON[str(uid)]
        observed = 100 * amount / sum(amounts.values())
        predicted = sum(
            100 * split / 65535 * rows[key][uid] / sum(rows[key])
            for key, split in zip(("mech0", "mech1"), SPLIT["chain_split_raw"], strict=True)
        )
        assert abs(observed - row["observed_pct"]) < 1e-8 and abs(predicted - row["expected_pct"]) < 1e-8
        assert abs(abs(observed - predicted) - row["error_pp"]) < 1e-8
    assert [round(RECON[k]["observed_pct"], 2) for k in ("2", "3", "4")] == [90.36, 9.64, 0]
    assert ERROR < 0.00005


if __name__ == "__main__":
    verify()
