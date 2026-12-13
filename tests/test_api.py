"""End-to-end API tests for the Diffgolf Shenzhen offline FastAPI demo server."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import demo.server as srv
from demo.server import app

client = TestClient(app)


def test_health_and_index_served_offline() -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["offline_mode"] is True

    h = client.get("/")
    assert h.status_code == 200
    assert "Diffgolf" in h.text
    for name in ("studio.css", "studio.js", "arena.css", "arena.js"):
        assert f'="./static/{name}' in h.text
        assert client.get(f"/static/{name}").status_code == 200
    for step in ("challenge", "incentives", "demand", "search"):
        assert f'data-tab="{step}"' in h.text
        assert f'id="tab-{step}"' in h.text
    for name in srv.ILLUSTRATIONS:
        url = f"/illustrations/{name}.jpg"
        assert f'src=".{url}"' in h.text
        figure = client.get(url)
        assert figure.status_code == 200
        assert figure.headers["content-type"] == "image/jpeg"
    assert client.get("/illustrations/missing.jpg").status_code == 404
    # Zero external CDN or remote font links in HTML!
    assert "https://cdn." not in h.text
    assert "fonts.googleapis.com" not in h.text


def test_challenge_api_all_datasets() -> None:
    for ds in ("ai_bf16_train", "ai_bf16_holdout", "ai_f16_transfer", "pkg_wheel"):
        r = client.post("/api/challenge", json={"dataset": ds, "include_p1_decoder": False})
        assert r.status_code == 200
        body = r.json()
        assert all(c["exact_match"] for c in body["codecs"])
        assert isinstance(body["codecs"][0]["decode_mb_s"], (int, float))
        arena = body["arena_adjudication"]
        assert arena["adjudication_status"] == "VERIFIED"
        assert arena["execution_ok"] and arena["verification_ok"] and arena["consensus_match"]
        assert body["corruption_test"]["exact_match"] is False
        assert len(body["arena_adjudication"]["validators"]) == 2
        v0, v1 = body["arena_adjudication"]["validators"]
        assert v0["weight_row_digest"] == v1["weight_row_digest"]
        assert v0["consensus_match"] is True
        assert v0["miners_passed"] == 2
        assert v0["miners_rejected"] == 1


def test_challenge_api_fault_injection_rejects_failing_candidate(monkeypatch) -> None:
    """Codex-G P0-1 regression: if a normal candidate fails decode verification, its weight MUST be 0%."""
    orig_suite = srv.run_challenge_suite

    def corrupted_suite(old_b: bytes, new_b: bytes, domain: str):
        res = orig_suite(old_b, new_b, domain)
        for row in res:
            if row["codec"] == "ulp_zigzag_bp":
                row["exact_match"] = False
        return res

    monkeypatch.setattr(srv, "run_challenge_suite", corrupted_suite)
    r = client.post("/api/challenge", json={"dataset": "ai_bf16_train", "include_p1_decoder": False})
    assert r.status_code == 200
    body = r.json()
    by_uid = {row["uid"]: row["suggested_weight_pct"] for row in body["arena_adjudication"]["weight_rows"]}
    assert by_uid.get(4, 0.0) == 0.0
    assert by_uid[3] == 100.0
    v0, v1 = body["arena_adjudication"]["validators"]
    assert v0["miners_passed"] == 1
    assert v0["miners_rejected"] == 2
    assert v0["weight_row_digest"] == v1["weight_row_digest"]


def test_incentives_api_all_presets() -> None:
    presets = client.get("/api/incentives/presets").json()
    for key in presets:
        r = client.post("/api/incentives/simulate", json={"preset": key})
        assert r.status_code == 200
        rows = r.json()["global_row"]["rows"]
        assert abs(sum(x["suggested_weight_pct"] for x in rows) - 100.0) < 0.02


def test_demand_api_split_invariance_and_n2_toggle() -> None:
    # Include k=9 (non-terminating binary fraction 10000/9) with equal deb support!
    for k_split in (9, 100):
        r = client.post(
            "/api/demand/simulate",
            json={
                "mode": "shenzhen_steered",
                "ai_support_tao": 10000.0,
                "deb_support_tao": 10000.0,
                "split_wallet_count": k_split,
            },
        )
        assert r.status_code == 200
        body = r.json()
        st = body["split_wallet_stress_test"]
        assert st["passed_invariance"] is True
        assert st["max_abs_diff_pct"] == 0.0
        assert st["max_slot_diff"] == 0
        assert body["allocation"]["dual_mechanism_split"]["u16_sum_check"] == 65535

    r_n2 = client.post("/api/demand/simulate", json={"mode": "n2_baseline", "ai_support_tao": 50000.0})
    assert r_n2.status_code == 200
    assert r_n2.json()["allocation"]["domains"]["pkg_deb"]["total_budget_pct"] == 50.0


def test_search_api() -> None:
    r = client.post("/api/search")
    assert r.status_code == 200
    body = r.json()
    assert len(body["search_trace"]) == 12
    assert body["heldout_verification"][0]["gain_over_bitx_pct"] > 0
    assert body["heldout_verification"][2]["gain_over_bitx_pct"] < 0
    assert body["heldout_verification"][2]["exact"] is True
    assert body["heldout_verification"][2]["decode_mb_s"] > 0


@pytest.mark.parametrize("target", ["decode_safetensors", "_run_independent_validator"])
def test_double_validator_runtime_failure_is_not_success(monkeypatch, target) -> None:
    def fail(*args, **kwargs):
        raise RuntimeError("validator unavailable")

    monkeypatch.setattr(srv, target, fail)
    arena = client.post("/api/challenge", json={}).json()["arena_adjudication"]
    assert arena["adjudication_status"] == "VALIDATOR_RUNTIME_ERROR"
    assert not arena["execution_ok"] and not arena["verification_ok"] and not arena["consensus_match"]
    assert all(not v["sha256_verified"] and not v["consensus_match"] for v in arena["validators"])
    assert arena["weight_rows"] == [] and arena["m3_steps"] == []


@pytest.mark.parametrize("alter", ["rows", "digest", "verdicts", "exception"])
def test_validator_divergence_blocks_adjudication(monkeypatch, alter) -> None:
    validate = srv._run_independent_validator

    def divergent(label, *args, **kwargs):
        result = validate(label, *args, **kwargs)
        if label.startswith("Validator B"):
            if alter == "exception":
                raise RuntimeError("B unavailable")
            if alter == "digest":
                result["weight_row_digest"] = "different"
            elif alter == "rows":
                result["merged"]["rows"][1]["u16_weight"] += 1
            else:
                result["verdicts"][-1]["restored_sha256"] = "0" * 64
        return result

    monkeypatch.setattr(srv, "_run_independent_validator", divergent)
    arena = client.post("/api/challenge", json={}).json()["arena_adjudication"]
    assert not arena["consensus_match"]
    assert arena["weight_rows"] == [] and arena["m3_steps"] == []
    if alter == "exception":
        assert arena["adjudication_status"] == "VALIDATOR_RUNTIME_ERROR"
    else:
        assert arena["execution_ok"] and arena["verification_ok"]
        assert arena["adjudication_status"] == "CONSENSUS_DIVERGENCE"


def test_matching_invalid_restores_do_not_create_owner_rewards(monkeypatch) -> None:
    monkeypatch.setattr(srv, "decode_safetensors", lambda *args: b"wrong output")
    arena = client.post("/api/challenge", json={}).json()["arena_adjudication"]
    assert arena["execution_ok"] and arena["consensus_match"] and not arena["verification_ok"]
    assert arena["adjudication_status"] == "NO_VALID_CANDIDATE"
    assert not arena["weight_rows"]


@pytest.mark.parametrize(
    "endpoint,field",
    [
        ("/api/incentives/simulate", "challenger_b1_pct"),
        ("/api/demand/simulate", "ai_support_tao"),
        ("/api/incentives/simulate", "hits_24"),
        ("/api/challenge", "include_p1_decoder"),
    ],
)
@pytest.mark.parametrize("literal", ["NaN", "Infinity", "-Infinity", "1e999"])
def test_nonfinite_http_numbers_return_422(endpoint, field, literal) -> None:
    response = client.post(endpoint, content=f'{{"{field}":{literal}}}', headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]


def test_manifest_hash_mismatch_blocks_challenge(tmp_path: Path, monkeypatch) -> None:
    manifest = json.loads((srv.DATA_DIR / "manifest.json").read_text())
    ds = "ai_bf16_train"
    manifest[ds]["new_sha256"] = "0" * 64
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    for path in srv.DATA_DIR.glob(f"{ds}_*.safetensors"):
        (tmp_path / path.name).write_bytes(path.read_bytes())
    monkeypatch.setattr(srv, "DATA_DIR", tmp_path)
    response = client.post("/api/challenge", json={"dataset": ds})
    assert response.status_code == 503
    assert "arena_adjudication" not in response.json()
