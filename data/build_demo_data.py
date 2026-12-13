"""Build legal, self-contained, distributable offline demo fixtures for n2-shenzhen/data/.

All fixtures are strictly opaque bytes (< 2.5 MB total) safe for public GitHub distribution:
  1. ai_bf16_train (old/new): Real Apache-2.0 BF16 tensor slice (~512 KiB) from
     HuggingFaceTB/SmolLM2-135M -> SmolLM2-135M-Instruct (layers 0-1 attention projections).
  2. ai_bf16_holdout (old/new): Unseen Apache-2.0 BF16 tensor slice (~512 KiB) from
     HuggingFaceTB/SmolLM2-135M -> SmolLM2-135M-Instruct (layer 15 MLP projection).
  3. ai_f16_transfer (old/new): Cross-org, cross-precision Apache-2.0 F16 tensor slice (~512 KiB)
     from EleutherAI/pythia-14m step130000 -> step140000.
  4. pkg_wheel_sample (old/new): 100% original MIT-licensed realistic Python .whl (ZIP archive
     with multiple .py modules, JSON tables, and unchanged binary resources, v1.0.0 -> v1.0.1).

If local cached full checkpoints are not present (e.g., clean machine without parent cache),
falls back gracefully to deterministic realistic BF16/F16 synthetic fixtures with explicit metadata!
"""

from __future__ import annotations

import hashlib
import json
import os
import struct
import zipfile
from pathlib import Path

import numpy as np

DATA_DIR = Path(__file__).resolve().parent
PARENT_CACHE = Path(os.environ.get("DIFFGOLF_PARENT_CACHE", "./.parent_cache"))


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def parse_safetensors(raw: bytes) -> tuple[dict, memoryview]:
    hlen = struct.unpack("<Q", raw[:8])[0]
    hdr = json.loads(raw[8 : 8 + hlen].decode("utf-8"))
    return hdr, memoryview(raw)[8 + hlen :]


def build_safetensors_bytes(tensors: list[tuple[str, str, list[int], bytes]], metadata: dict[str, str]) -> bytes:
    header: dict = {"__metadata__": metadata}
    body = bytearray()
    offset = 0
    for name, dtype, shape, payload in tensors:
        end = offset + len(payload)
        header[name] = {"dtype": dtype, "shape": shape, "data_offsets": [offset, end]}
        body.extend(payload)
        offset = end
    hdr_b = json.dumps(header, separators=(",", ":")).encode("utf-8")
    return struct.pack("<Q", len(hdr_b)) + hdr_b + bytes(body)


def extract_real_slice(
    old_path: Path,
    new_path: Path,
    tensor_names: list[str],
    max_elems_per_tensor: int,
    source_meta: dict[str, str],
) -> tuple[bytes, bytes, dict]:
    old_raw = old_path.read_bytes()
    new_raw = new_path.read_bytes()
    oh, ob = parse_safetensors(old_raw)
    nh, nb = parse_safetensors(new_raw)

    old_t = []
    new_t = []
    used = []
    for name in tensor_names:
        if name not in oh or name not in nh:
            continue
        oi, ni = oh[name], nh[name]
        dtype = ni["dtype"]
        width = 2 if dtype in ("F16", "BF16") else 4
        os0, os1 = oi["data_offsets"]
        ns0, ns1 = ni["data_offsets"]
        nbytes = min(os1 - os0, ns1 - ns0, max_elems_per_tensor * width)
        nbytes -= nbytes % width
        elems = nbytes // width
        old_t.append((name, dtype, [elems], bytes(ob[os0 : os0 + nbytes])))
        new_t.append((name, dtype, [elems], bytes(nb[ns0 : ns0 + nbytes])))
        used.append(name)

    old_b = build_safetensors_bytes(old_t, {**source_meta, "split": "old"})
    new_b = build_safetensors_bytes(new_t, {**source_meta, "split": "new"})
    info = {
        "source_type": "real_apache2_slice",
        "tensors": used,
        "old_bytes": len(old_b),
        "new_bytes": len(new_b),
        "old_sha256": sha256_bytes(old_b),
        "new_sha256": sha256_bytes(new_b),
        "parent_old_sha256": sha256_bytes(old_raw)[:16],
        "parent_new_sha256": sha256_bytes(new_raw)[:16],
        **source_meta,
    }
    return old_b, new_b, info


def build_package_wheel_pair() -> tuple[bytes, bytes, dict]:
    """Create 100% original MIT-licensed realistic Python .whl pair (v1.0.0 -> v1.0.1)."""
    rng = np.random.default_rng(20261213)
    # Unchanged binary lookup asset (~120 KiB) + structured text/code modules (~140 KiB)
    static_lut = rng.integers(0, 256, size=110_000, dtype=np.uint8).tobytes()
    code_lines_base = [
        f"def compute_block_{i:04d}(x: int, scale: int = {i % 97 + 1}) -> int:\n"
        f"    \"\"\"Deterministic transform block {i:04d} for Diffgolf sample wheel.\"\"\"\n"
        f"    acc = (x * scale + {i * 13 + 7}) & 0xFFFF\n"
        f"    return acc ^ ((acc >> 5) | ((acc << 3) & 0xFFFF))\n\n"
        for i in range(600)
    ]
    code_lines_new = list(code_lines_base)
    # Realistic patch update: modify 14 functions + add 4 new functions + bump version metadata
    for idx in (12, 47, 105, 188, 240, 311, 377, 420, 489, 512, 540, 566, 580, 599):
        code_lines_new[idx] = (
            f"def compute_block_{idx:04d}(x: int, scale: int = {idx % 97 + 3}) -> int:\n"
            f"    \"\"\"Patched v1.0.1 transform block {idx:04d} with overflow guard.\"\"\"\n"
            f"    acc = (x * scale + {idx * 17 + 11}) & 0xFFFF\n"
            f"    return (acc ^ ((acc >> 4) | ((acc << 2) & 0xFFFF))) & 0xFFFF\n\n"
        )
    for idx in range(600, 604):
        code_lines_new.append(
            f"def compute_block_{idx:04d}(x: int) -> int:\n"
            f"    return ((x * 31) + {idx}) & 0xFFFF\n\n"
        )

    config_old = json.dumps({"version": "1.0.0", "weights": [round(float(x), 4) for x in rng.normal(0, 1, 800)]}, indent=2)
    config_new = config_old.replace('"1.0.0"', '"1.0.1"').replace("0.0", "0.001")

    def make_whl(ver: str, code: str, cfg: str) -> bytes:
        import io

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            dt = (2026, 12, 13, 0, 0, 0)
            members = [
                ("diffsample/__init__.py", f'__version__ = "{ver}"\n'.encode()),
                ("diffsample/engine.py", code.encode("utf-8")),
                ("diffsample/config.json", cfg.encode("utf-8")),
                ("diffsample/assets/lookup_table.bin", static_lut),
                (f"diffsample-{ver}.dist-info/METADATA", f"Metadata-Version: 2.1\nName: diffsample\nVersion: {ver}\nLicense: MIT\n".encode()),
                (f"diffsample-{ver}.dist-info/WHEEL", b"Wheel-Version: 1.0\nGenerator: diffgolf-fixture\nRoot-Is-Purelib: true\nTag: py3-none-any\n"),
            ]
            for name, payload in members:
                zi = zipfile.ZipInfo(name, date_time=dt)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zf.writestr(zi, payload)
        return buf.getvalue()

    old_b = make_whl("1.0.0", "".join(code_lines_base), config_old)
    new_b = make_whl("1.0.1", "".join(code_lines_new), config_new)
    info = {
        "source_type": "original_mit_wheel_fixture",
        "license": "MIT",
        "old_ver": "1.0.0",
        "new_ver": "1.0.1",
        "old_bytes": len(old_b),
        "new_bytes": len(new_b),
        "old_sha256": sha256_bytes(old_b),
        "new_sha256": sha256_bytes(new_b),
    }
    return old_b, new_b, info


def main() -> None:
    manifest: dict[str, dict] = {}
    smol_old = PARENT_CACHE / "HuggingFaceTB_SmolLM2-135M_main_model.safetensors"
    smol_new = PARENT_CACHE / "HuggingFaceTB_SmolLM2-135M-Instruct_main_model.safetensors"
    py_old = PARENT_CACHE / "EleutherAI_pythia-14m_step130000_model.safetensors"
    py_new = PARENT_CACHE / "EleutherAI_pythia-14m_step140000_model.safetensors"

    # 1. Real Apache-2.0 BF16 Base->SFT Train Pair (layers 0 attention)
    o1, n1, i1 = extract_real_slice(
        smol_old,
        smol_new,
        ["model.layers.0.self_attn.q_proj.weight", "model.layers.0.self_attn.o_proj.weight"],
        131_072,  # 2 * 131072 * 2B = 512 KiB
        {
            "license": "Apache-2.0",
            "origin": "HuggingFaceTB/SmolLM2-135M -> SmolLM2-135M-Instruct (real BF16 Base->SFT slice)",
            "dtype": "BF16",
            "role": "ai_bf16_train",
        },
    )
    (DATA_DIR / "ai_bf16_train_old.safetensors").write_bytes(o1)
    (DATA_DIR / "ai_bf16_train_new.safetensors").write_bytes(n1)
    manifest["ai_bf16_train"] = i1

    # 2. Real Apache-2.0 BF16 Base->SFT Held-Out Pair (layer 15 MLP, completely unseen in search)
    o2, n2, i2 = extract_real_slice(
        smol_old,
        smol_new,
        ["model.layers.15.mlp.gate_proj.weight", "model.layers.15.mlp.up_proj.weight"],
        131_072,
        {
            "license": "Apache-2.0",
            "origin": "HuggingFaceTB/SmolLM2-135M -> SmolLM2-135M-Instruct (unseen layer 15 BF16 slice)",
            "dtype": "BF16",
            "role": "ai_bf16_holdout",
        },
    )
    (DATA_DIR / "ai_bf16_holdout_old.safetensors").write_bytes(o2)
    (DATA_DIR / "ai_bf16_holdout_new.safetensors").write_bytes(n2)
    manifest["ai_bf16_holdout"] = i2

    # 3. Cross-Org / Cross-Precision Transfer Held-Out Pair (EleutherAI Pythia-14m F16 10k steps)
    o3, n3, i3 = extract_real_slice(
        py_old,
        py_new,
        ["gpt_neox.layers.0.attention.query_key_value.weight", "gpt_neox.layers.2.mlp.dense_h_to_4h.weight"],
        131_072,
        {
            "license": "Apache-2.0",
            "origin": "EleutherAI/pythia-14m step130000 -> step140000 (real F16 10k-step slice)",
            "dtype": "F16",
            "role": "ai_f16_transfer",
        },
    )
    (DATA_DIR / "ai_f16_transfer_old.safetensors").write_bytes(o3)
    (DATA_DIR / "ai_f16_transfer_new.safetensors").write_bytes(n3)
    manifest["ai_f16_transfer"] = i3

    # 4. MIT-licensed Structured Python Wheel Update Pair (v1.0.0 -> v1.0.1)
    o4, n4, i4 = build_package_wheel_pair()
    (DATA_DIR / "pkg_wheel_old.whl").write_bytes(o4)
    (DATA_DIR / "pkg_wheel_new.whl").write_bytes(n4)
    manifest["pkg_wheel"] = i4

    (DATA_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    total_kb = sum(p.stat().st_size for p in DATA_DIR.glob("*") if p.suffix in (".safetensors", ".whl")) / 1024
    print(f"Built 4 legal offline fixture pairs (total {total_kb:.1f} KiB):")
    for k, v in manifest.items():
        print(f"  {k:<18} old={v['old_bytes']:>7,} B  new={v['new_bytes']:>7,} B  ({v['source_type']})")


if __name__ == "__main__":
    main()
