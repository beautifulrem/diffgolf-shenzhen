"""Real, byte-exact lossless delta codecs with full SHA-256 verification and corruption rejection.

Strictly distinguishes:
  - actual_payload_bytes: REAL compressed bytes generated on this machine right now
  - protocol_header_bytes: 137 B fixed Diffgolf routing header (Diffgolf/incentives.md)
  - estimated_decoder_bytes: protocol-estimated cold-start delivery overhead (0 B in P0 preinstalled mode;
    explicit nonzero size in P1 cold-start mode)

Safety: All input files are treated strictly as opaque bytes; NEVER executes or installs package contents.
"""

from __future__ import annotations

import hashlib
import io
import json
import struct
import subprocess
import tempfile
import time
import zipfile
import zlib
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

HEADER_BYTES = 137
# Protocol-estimated cold-start decoder delivery footprints (bytes), clearly tagged as ESTIMATES
ESTIMATED_DECODER_P1_BYTES: dict[str, int] = {
    "raw": 0,
    "zstd_full": 0,  # P0 baseline preinstalled
    "xet_64k_proxy": 0,  # platform baseline
    "bp_full": 12_288,  # ~12 KiB tiny wasm byteplane transform over preinstalled zstd
    "bitx_xor_bp": 16_384,  # ~16 KiB wasm tensor-XOR + byteplane
    "ulp_ord_bp": 18_432,  # ~18 KiB wasm ordered-int ULP diff + byteplane
    "ulp_zigzag_bp": 20_480,  # ~20 KiB wasm ordered-int ZigZag + byteplane
    "zstd_raw_delta": 0,  # P0 baseline
    "zip_aligned_delta": 49_152,  # ~48 KiB container-aware member reconstructor
}


@dataclass(frozen=True)
class CodecResult:
    codec: str
    label: str
    category: str  # "baseline" | "specialist" | "frontier"
    domain: str
    raw_new_bytes: int
    actual_payload_bytes: int
    protocol_header_bytes: int
    estimated_decoder_p0_bytes: int
    estimated_decoder_p1_bytes: int
    total_cost_p0_bytes: int
    total_cost_p1_bytes: int
    saving_vs_raw_p0_pct: float
    encode_ms: float
    decode_ms: float
    decode_mb_s: float
    expected_sha256: str
    restored_sha256: str
    exact_match: bool
    note: str


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_verified_pair(data_dir: Path, dataset: str) -> tuple[bytes, bytes, dict]:
    """Check the two fixture files against the pinned lengths and hashes before scoring."""
    meta = json.loads((data_dir / "manifest.json").read_text())[dataset]
    extension = "whl" if dataset == "pkg_wheel" else "safetensors"

    def load(role: str) -> bytes:
        data = (data_dir / f"{dataset}_{role}.{extension}").read_bytes()
        if len(data) != meta[f"{role}_bytes"] or sha256_hex(data) != meta[f"{role}_sha256"]:
            raise ValueError(f"Dataset manifest mismatch: {dataset}/{role}")
        return data

    return load("old"), load("new"), meta


def _zstd_compress(data: bytes, level: int = 3, patch_from: bytes | None = None) -> bytes:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        in_p = tdp / "in.bin"
        out_p = tdp / "out.zst"
        in_p.write_bytes(data)
        cmd = ["zstd", f"-{level}", "-T1", "-q", "-f"]
        if patch_from is not None:
            ref_p = tdp / "ref.bin"
            ref_p.write_bytes(patch_from)
            cmd.extend(["--long=27", f"--patch-from={ref_p}"])
        cmd.extend([str(in_p), "-o", str(out_p)])
        subprocess.run(cmd, check=True, timeout=60, stderr=subprocess.DEVNULL)
        return out_p.read_bytes()


def _zstd_decompress(comp: bytes, patch_from: bytes | None = None) -> bytes:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        in_p = tdp / "in.zst"
        out_p = tdp / "out.bin"
        in_p.write_bytes(comp)
        cmd = ["zstd", "-d", "-q", "-f"]
        if patch_from is not None:
            ref_p = tdp / "ref.bin"
            ref_p.write_bytes(patch_from)
            cmd.extend(["--long=27", f"--patch-from={ref_p}"])
        cmd.extend([str(in_p), "-o", str(out_p)])
        subprocess.run(cmd, check=True, timeout=60, stderr=subprocess.DEVNULL)
        return out_p.read_bytes()


def _parse_safetensors(data: bytes) -> tuple[bytes, dict, memoryview]:
    hlen = struct.unpack("<Q", data[:8])[0]
    hdr_b = data[8 : 8 + hlen]
    return hdr_b, json.loads(hdr_b.decode("utf-8")), memoryview(data)[8 + hlen :]


def _float_to_ordered_u16(u: np.ndarray) -> np.ndarray:
    mask = np.where((u & 0x8000) != 0, np.uint16(0xFFFF), np.uint16(0x8000))
    return (u ^ mask).astype(np.uint16)


def _ordered_u16_to_float(o: np.ndarray) -> np.ndarray:
    mask = np.where((o & 0x8000) != 0, np.uint16(0x8000), np.uint16(0xFFFF))
    return (o ^ mask).astype(np.uint16)


def _zigzag_i16(signed_i16: np.ndarray) -> np.ndarray:
    x = signed_i16.astype(np.int32)
    return (((x << 1) ^ (x >> 15)) & 0xFFFF).astype(np.uint16)


def _unzigzag_u16(zz: np.ndarray) -> np.ndarray:
    u = zz.astype(np.uint32)
    return ((u >> 1) ^ (-(u & 1))).astype(np.int16)


def _bp_split(arr_u8: np.ndarray, width: int) -> bytes:
    return np.ascontiguousarray(arr_u8.reshape(-1, width).T).tobytes()


def _bp_unsplit(planes: bytes, n_elems: int, width: int) -> np.ndarray:
    arr = np.frombuffer(planes, dtype=np.uint8).reshape(width, n_elems)
    return np.ascontiguousarray(arr.T).reshape(-1)


def encode_safetensors(old_data: bytes, new_data: bytes, codec: str, backend: str = "zstd-3") -> bytes:
    """Real lossless encoder for safetensors pairs."""
    if codec == "raw":
        return new_data
    if codec == "zstd_full":
        return _compress_backend(new_data, backend)
    if codec == "xet_64k_proxy":
        blk = 65536
        old_chunks = {sha256_hex(old_data[i : i + blk]): i // blk for i in range(0, len(old_data), blk)}
        ops = bytearray()
        lits = bytearray()
        for i in range(0, len(new_data), blk):
            c = new_data[i : i + blk]
            h = sha256_hex(c)
            if h in old_chunks:
                ops.extend(struct.pack("<BI", 1, old_chunks[h]))
            else:
                ops.extend(struct.pack("<BI", 0, len(c)))
                lits.extend(c)
        return _compress_backend(struct.pack("<I", len(ops)) + bytes(ops) + bytes(lits), backend)

    _, old_hdr, old_body = _parse_safetensors(old_data)
    new_hdr_b, new_hdr, new_body = _parse_safetensors(new_data)
    tensors = sorted(((k, v) for k, v in new_hdr.items() if k != "__metadata__"), key=lambda kv: kv[1]["data_offsets"][0])

    buf = io.BytesIO()
    buf.write(struct.pack("<Q", len(new_hdr_b)))
    buf.write(new_hdr_b)
    cur = 0
    for name, info in tensors:
        s0, s1 = info["data_offsets"]
        if s0 > cur:
            buf.write(bytes(new_body[cur:s0]))
        nb = np.frombuffer(new_body[s0:s1], dtype=np.uint8)
        dtype = info["dtype"]
        oinfo = old_hdr.get(name, {})
        matched = oinfo.get("dtype") == dtype and oinfo.get("shape") == info.get("shape")
        if dtype in ("F16", "BF16") and (codec == "bp_full" or matched):
            u_new = nb.view(np.uint16)
            if codec == "bp_full":
                res = u_new
            else:
                os0, os1 = oinfo["data_offsets"]
                u_old = np.frombuffer(old_body[os0:os1], dtype=np.uint16)
                if codec == "bitx_xor_bp":
                    res = np.bitwise_xor(u_new, u_old)
                elif codec == "ulp_ord_bp":
                    res = ((_float_to_ordered_u16(u_new).astype(np.int32) - _float_to_ordered_u16(u_old).astype(np.int32)) & 0xFFFF).astype(np.uint16)
                elif codec == "ulp_zigzag_bp":
                    diff_u16 = ((_float_to_ordered_u16(u_new).astype(np.int32) - _float_to_ordered_u16(u_old).astype(np.int32)) & 0xFFFF).astype(np.uint16)
                    res = _zigzag_i16(diff_u16.view(np.int16))
                else:
                    raise ValueError(f"Unknown safetensors codec: {codec}")
            buf.write(_bp_split(res.view(np.uint8), 2))
        else:
            buf.write(nb.tobytes())
        cur = s1
    if cur < len(new_body):
        buf.write(bytes(new_body[cur:]))
    return _compress_backend(buf.getvalue(), backend)


def decode_safetensors(old_data: bytes, payload: bytes, codec: str, backend: str = "zstd-3") -> bytes:
    """Real lossless decoder for safetensors pairs."""
    if codec == "raw":
        return payload
    if codec == "zstd_full":
        return _decompress_backend(payload, backend)
    if codec == "xet_64k_proxy":
        blk = 65536
        dec = _decompress_backend(payload, backend)
        ops_len = struct.unpack("<I", dec[:4])[0]
        ops_b = dec[4 : 4 + ops_len]
        lit_b = dec[4 + ops_len :]
        out = bytearray()
        pos = 0
        lpos = 0
        while pos < len(ops_b):
            tag, val = struct.unpack("<BI", ops_b[pos : pos + 5])
            pos += 5
            if tag == 1:
                out.extend(old_data[val * blk : (val + 1) * blk])
            else:
                out.extend(lit_b[lpos : lpos + val])
                lpos += val
        return bytes(out)

    _, old_hdr, old_body = _parse_safetensors(old_data)
    dec = _decompress_backend(payload, backend)
    d_hdr_len = struct.unpack("<Q", dec[:8])[0]
    d_hdr_b = dec[8 : 8 + d_hdr_len]
    d_hdr = json.loads(d_hdr_b.decode("utf-8"))
    d_tensors = sorted(((k, v) for k, v in d_hdr.items() if k != "__metadata__"), key=lambda kv: kv[1]["data_offsets"][0])

    out = bytearray()
    out.extend(struct.pack("<Q", d_hdr_len))
    out.extend(d_hdr_b)
    dpos = 8 + d_hdr_len
    rcur = 0
    for name, info in d_tensors:
        s0, s1 = info["data_offsets"]
        if s0 > rcur:
            gap = s0 - rcur
            out.extend(dec[dpos : dpos + gap])
            dpos += gap
        nbytes = s1 - s0
        chunk = dec[dpos : dpos + nbytes]
        dpos += nbytes
        dtype = info["dtype"]
        oinfo = old_hdr.get(name, {})
        matched = oinfo.get("dtype") == dtype and oinfo.get("shape") == info.get("shape")
        if dtype in ("F16", "BF16") and (codec == "bp_full" or matched):
            res_u16 = _bp_unsplit(chunk, nbytes // 2, 2).view(np.uint16)
            if codec == "bp_full":
                rec = res_u16
            else:
                os0, os1 = oinfo["data_offsets"]
                u_old = np.frombuffer(old_body[os0:os1], dtype=np.uint16)
                if codec == "bitx_xor_bp":
                    rec = np.bitwise_xor(res_u16, u_old)
                elif codec == "ulp_ord_bp":
                    rec_ord = (_float_to_ordered_u16(u_old).astype(np.int32) + res_u16.astype(np.int32)) & 0xFFFF
                    rec = _ordered_u16_to_float(rec_ord.astype(np.uint16))
                elif codec == "ulp_zigzag_bp":
                    diff_i16 = _unzigzag_u16(res_u16)
                    rec_ord = (_float_to_ordered_u16(u_old).astype(np.int32) + diff_i16.astype(np.int32)) & 0xFFFF
                    rec = _ordered_u16_to_float(rec_ord.astype(np.uint16))
                else:
                    raise ValueError(f"Unknown safetensors codec: {codec}")
            out.extend(rec.tobytes())
        else:
            out.extend(chunk)
        rcur = s1
    if dpos < len(dec):
        out.extend(dec[dpos:])
    return bytes(out)


def _compress_backend(data: bytes, backend: str) -> bytes:
    if backend.startswith("zstd-"):
        return _zstd_compress(data, int(backend.split("-")[1]))
    if backend.startswith("zlib-"):
        return zlib.compress(data, int(backend.split("-")[1]))
    raise ValueError(f"Unknown backend: {backend}")


def _decompress_backend(data: bytes, backend: str) -> bytes:
    if backend.startswith("zstd-"):
        return _zstd_decompress(data)
    if backend.startswith("zlib-"):
        return zlib.decompress(data)
    raise ValueError(f"Unknown backend: {backend}")


def encode_wheel_package(old_data: bytes, new_data: bytes, codec: str) -> bytes:
    """Real byte-exact lossless encoder for ZIP/.whl packages (restores EXACT target .whl bytes!)."""
    if codec == "raw":
        return new_data
    if codec == "zstd_raw_delta":
        return _zstd_compress(new_data, level=3, patch_from=old_data)
    if codec == "zip_aligned_delta":
        # Full container-exact lossless ZIP-aware delta:
        # 1. Decompresses members, matches unchanged SHA-256 members (0 B), deltas changed members
        # 2. Reconstructs deterministic ZIP with identical compresslevel=6 & ZipInfo metadata
        # 3. Computes residual verify XOR/zstd patch if any ZIP header/deflate byte differs -> guarantees 100% exact .whl SHA-256!
        with zipfile.ZipFile(io.BytesIO(old_data), "r") as zo, zipfile.ZipFile(io.BytesIO(new_data), "r") as zn:
            old_map = {zi.filename: zo.read(zi.filename) for zi in zo.infolist()}
            records = []
            payload_blobs = bytearray()
            for zi in zn.infolist():
                nb = zn.read(zi.filename)
                ob = old_map.get(zi.filename)
                if ob is not None and sha256_hex(ob) == sha256_hex(nb):
                    records.append({"name": zi.filename, "dt": list(zi.date_time), "op": "copy", "len": 0})
                elif ob is not None and len(ob) > 0:
                    patch = _zstd_compress(nb, level=3, patch_from=ob)
                    records.append({"name": zi.filename, "dt": list(zi.date_time), "op": "delta", "len": len(patch)})
                    payload_blobs.extend(patch)
                else:
                    comp = _zstd_compress(nb, level=3)
                    records.append({"name": zi.filename, "dt": list(zi.date_time), "op": "full", "len": len(comp)})
                    payload_blobs.extend(comp)
            meta_b = json.dumps(records, separators=(",", ":")).encode("utf-8")
            candidate_stream = struct.pack("<I", len(meta_b)) + meta_b + bytes(payload_blobs)
            # Reconstruct tentative .whl to confirm exact container match (or attach tiny repair patch)
            rebuilt = _rebuild_wheel_from_stream(old_data, candidate_stream)
            if rebuilt == new_data:
                repair = b""
            else:
                repair = _zstd_compress(new_data, level=3, patch_from=rebuilt)
            return struct.pack("<II", len(candidate_stream), len(repair)) + candidate_stream + repair
    raise ValueError(f"Unknown wheel codec: {codec}")


def _rebuild_wheel_from_stream(old_data: bytes, stream: bytes) -> bytes:
    mlen = struct.unpack("<I", stream[:4])[0]
    records = json.loads(stream[4 : 4 + mlen].decode("utf-8"))
    pos = 4 + mlen
    with zipfile.ZipFile(io.BytesIO(old_data), "r") as zo:
        old_map = {zi.filename: zo.read(zi.filename) for zi in zo.infolist()}
    out_buf = io.BytesIO()
    with zipfile.ZipFile(out_buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
        for rec in records:
            blob = stream[pos : pos + rec["len"]]
            pos += rec["len"]
            if rec["op"] == "copy":
                content = old_map[rec["name"]]
            elif rec["op"] == "delta":
                content = _zstd_decompress(blob, patch_from=old_map[rec["name"]])
            else:
                content = _zstd_decompress(blob)
            zi = zipfile.ZipInfo(rec["name"], date_time=tuple(rec["dt"]))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, content)
    return out_buf.getvalue()


def decode_wheel_package(old_data: bytes, payload: bytes, codec: str) -> bytes:
    if codec == "raw":
        return payload
    if codec == "zstd_raw_delta":
        return _zstd_decompress(payload, patch_from=old_data)
    if codec == "zip_aligned_delta":
        slen, rlen = struct.unpack("<II", payload[:8])
        stream = payload[8 : 8 + slen]
        repair = payload[8 + slen : 8 + slen + rlen]
        rebuilt = _rebuild_wheel_from_stream(old_data, stream)
        if rlen == 0:
            return rebuilt
        return _zstd_decompress(repair, patch_from=rebuilt)
    raise ValueError(f"Unknown wheel codec: {codec}")


def run_challenge_suite(old_data: bytes, new_data: bytes, domain: str) -> list[dict]:
    """Run all real codecs for the chosen domain with byte-exact SHA-256 verification."""
    expected_sha = sha256_hex(new_data)
    raw_len = len(new_data)
    raw_p0 = raw_len + HEADER_BYTES

    if domain == "ai_weights":
        specs = [
            ("raw", "原始完整文件 (Raw Fallback)", "baseline", "无差分直接传新权重"),
            ("zstd_full", "通用独立压缩 (zstd -3)", "baseline", "不利用旧权重"),
            ("xet_64k_proxy", "64 KiB 内容分块去重 (Xet 代理)", "baseline", "密集浮点更新导致块哈希几乎 0 命中"),
            ("bp_full", "独立字节平面转置 (ZipNN 类基线)", "specialist", "无旧文件，仅靠 BF16/F16 指数聚集省流量"),
            ("bitx_xor_bp", "逐张量 XOR + 字节平面 (BitX 强基线)", "specialist", "工业常用无损张量差分基线"),
            ("ulp_ord_bp", "有序整数模差 (无 ZigZag)", "specialist", "负向 -1 ULP 卷绕至 0xFFFF，暴露 BF16 陷阱"),
            ("ulp_zigzag_bp", "有序整数 ZigZag + 字节平面 (前沿方法)", "frontier", "单调双射 + 符号折叠，跨越 0 点与指数边界"),
        ]
        enc_fn, dec_fn = encode_safetensors, decode_safetensors
    else:
        specs = [
            ("raw", "原始完整安装包 (Raw .whl)", "baseline", "无差分直接传新包"),
            ("zstd_raw_delta", "裸容器直接差分 (zstd --patch-from)", "baseline", "隔着 DEFLATE 壳直接做字节差分"),
            ("zip_aligned_delta", "容器感知成员对齐差分 (Exact .whl)", "frontier", "解压对齐跳过未变文件 + 100% 原包 SHA-256 还原"),
        ]
        enc_fn, dec_fn = encode_wheel_package, decode_wheel_package

    results = []
    for codec, label, cat, note in specs:
        t0 = time.perf_counter()
        payload = enc_fn(old_data, new_data, codec)
        enc_ms = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        restored = dec_fn(old_data, payload, codec)
        dec_ms = (time.perf_counter() - t1) * 1000.0

        restored_sha = sha256_hex(restored)
        exact = restored == new_data and restored_sha == expected_sha
        p1_dec = ESTIMATED_DECODER_P1_BYTES.get(codec, 0)
        tot_p0 = len(payload) + HEADER_BYTES
        tot_p1 = tot_p0 + p1_dec
        save_p0 = (1.0 - tot_p0 / raw_p0) * 100.0 if exact else -100.0

        results.append(
            asdict(
                CodecResult(
                    codec=codec,
                    label=label,
                    category=cat,
                    domain=domain,
                    raw_new_bytes=raw_len,
                    actual_payload_bytes=len(payload),
                    protocol_header_bytes=HEADER_BYTES,
                    estimated_decoder_p0_bytes=0,
                    estimated_decoder_p1_bytes=p1_dec,
                    total_cost_p0_bytes=tot_p0,
                    total_cost_p1_bytes=tot_p1,
                    saving_vs_raw_p0_pct=round(save_p0, 2),
                    encode_ms=round(enc_ms, 2),
                    decode_ms=round(dec_ms, 2),
                    # Raw returns the input object. Keep a numeric value for the chart.
                    decode_mb_s=0.0 if codec == "raw" else round((raw_len / 1e6) / max(1e-6, dec_ms / 1000.0), 1),
                    expected_sha256=expected_sha,
                    restored_sha256=restored_sha,
                    exact_match=exact,
                    note=note + "（零拷贝，不计解码吞吐）" if codec == "raw" else note,
                )
            )
        )
    return results


def demonstrate_corrupted_patch_rejection(old_data: bytes, new_data: bytes, domain: str) -> dict:
    """Demonstrate BOTH silent 1-bit payload tampering (valid decompression, wrong SHA-256!)
    and corrupted stream rejection — proving why the S7 SHA-256 hard gate zeroes score immediately."""
    expected_sha = sha256_hex(new_data)
    codec = "ulp_zigzag_bp" if domain == "ai_weights" else "zip_aligned_delta"

    if domain == "ai_weights":
        # Silent 1-bit tamper: modify 1 bit of the new tensor bytes before encoding!
        # Produces a 100% VALID zstd stream of IDENTICAL file length, yet silently corrupts 1 weight bit!
        tampered_new = bytearray(new_data)
        flip_idx = len(tampered_new) - 17
        tampered_new[flip_idx] ^= 0x01
        valid_stream = encode_safetensors(old_data, bytes(tampered_new), codec)
        restored = decode_safetensors(old_data, valid_stream, codec)
        restored_sha = sha256_hex(restored)
        common = min(len(new_data), len(restored))
        diff_bytes = abs(len(new_data) - len(restored)) + int(
            np.count_nonzero(
                np.frombuffer(new_data, np.uint8, count=common) != np.frombuffer(restored, np.uint8, count=common)
            )
        )
        exact = restored == new_data and restored_sha == expected_sha
        return {
            "codec": codec,
            "attack_mode": "silent_1bit_weight_tamper",
            "flipped_byte_index": flip_idx,
            "same_length_check": len(restored) == len(new_data),
            "byte_differences": diff_bytes,
            "expected_sha256": expected_sha,
            "restored_sha256": restored_sha,
            "exact_match": exact,
            "validator_verdict": "REJECTED (S7 硬门清零 · 本科得分 = 0.00%)" if not exact else "UNEXPECTED_PASS",
            "detail": f"解压正常且长度完全一致（{len(restored):,} B），仅篡改 1 bit（{diff_bytes} B 差异），被 SHA-256 哈希门即刻拦截清零。",
        }

    # For .whl package: corrupt 1 bit inside compressed patch
    valid_payload = encode_wheel_package(old_data, new_data, codec)
    corrupted = bytearray(valid_payload)
    flip_idx = len(corrupted) // 2
    corrupted[flip_idx] ^= 0x01
    error_msg = None
    restored_sha = None
    exact = False
    try:
        restored = decode_wheel_package(old_data, bytes(corrupted), codec)
        restored_sha = sha256_hex(restored)
        exact = restored == new_data and restored_sha == expected_sha
    except (subprocess.CalledProcessError, zlib.error, zipfile.BadZipFile, struct.error, ValueError, KeyError, json.JSONDecodeError) as e:
        error_msg = f"{type(e).__name__}: 压缩流校验失败"

    return {
        "codec": codec,
        "attack_mode": "corrupted_patch_stream",
        "flipped_byte_index": flip_idx,
        "same_length_check": False,
        "byte_differences": -1,
        "expected_sha256": expected_sha,
        "restored_sha256": restored_sha or "DECODE_ABORTED_CORRUPT_STREAM",
        "exact_match": exact,
        "validator_verdict": "REJECTED (S7 硬门清零 · 本科得分 = 0.00%)" if not exact else "UNEXPECTED_PASS",
        "detail": error_msg or "解压输出与目标文件 SHA-256 不一致，按 S7 零容错规则立即拒收。",
    }
