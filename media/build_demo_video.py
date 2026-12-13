"""Assemble the 66 s film from the four MP4s. Run after build_animations.py.

uv run --no-project python media/build_demo_video.py [--frames DIR]
The on-screen Mandarin narration is part of each shot. Compose the instrument
sounds offline, and export frame-level hard-wipe comparisons and ffprobe results.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from build_animations import (
    BLACK,
    FPS,
    HOME,
    INK,
    LENGTHS,
    PALE,
    RULE,
    SCENES,
    SUB,
    TRANSITION,
    VERIFY,
    G,
    H,
    Paper,
    W,
    arrow,
    document,
    encoder,
    engine,
    get_frame,
    go,
    mix,
    path,
    preflight,
    probe,
    smooth,
    wipe,
)
from PIL import Image

TOTAL = 66
MOVIE = HOME / "diffgolf_shenzhen_demo.mp4"
START = (5, 17, 31, 44, 57)
assert all(b - a == d for a, b, d in zip(START, START[1:], LENGTHS))


def title(p):
    p.text(90, 94, "2026  Shenzhen Proof of Intelligence AI Ideathon", 32, SUB, "h")
    p.text(1830, 94, "TRACK 1    /    BUILD A SUBNET", 29, SUB, "m", "r")
    p.rule(90, 150, 1830, 150, RULE, 2)
    p.ruler(90, 945, 1740, 148)


def intro(t):
    p = Paper()
    title(p)
    p.mark(100, 324, 142, 0.67 + 0.33 * go(t, 0, 1.2))
    p.text(298, 402 + 17 * (1 - go(t, 0, 1.1)), "Diffgolf", 165, INK, "a")
    p.text(90, 604, "更新文件，能不能只传变化的部分？", 54, INK, "h")
    p.text(90, 721, "无损增量压缩让接收端原样还原新版", 41, G, "h")
    document(p, 1222, 490, "list", INK, 1.12)
    p.text(1222, 729, "已有旧版", 39, INK, "h", "c")
    k = smooth(t, 0.45, 1.64)
    if k:
        x = mix(1275, 1458, k)
        document(p, x, 502 - 100 * (1 - k), "list", G, 0.46)
    if t > 1.25:
        p.text(1358, 495, "+", 51, INK, "b", "c")
        p.text(1458, 729, "小补丁", 39, G, "h", "c")
    arrow(p, 1532, 495, 1532 + 78 * smooth(t, 1.56, 2.22))
    if t > 1.99:
        document(p, 1745, 490 + 40 * (1 - go(t, 2, 2.7)), "list", G, 1.12)
        p.text(1745, 729, "完整新版", 39, G, "h", "c")
        if t > 2.56:
            p.circle(1816, 589, 40, G)
            p.check(1816, 589, PALE, 20)
    return p.render()


def finale(t):
    p = Paper()
    p.mark(90, 67, 67)
    p.text(185, 105, "Diffgolf", 53, INK, "a")
    p.text(1830, 105, "Bittensor 自适应子网    /    深圳", 32, SUB, "h", "r")
    p.rule(90, 175, 1830, 175, RULE, 2)
    engine(p, 1460, 525, 280, 1.55 + smooth(t, 0, 5) * 1.14)
    p.text(100, 362, "下一道题，来自行业需求", 74, INK, "h")
    for j, copy in enumerate(
        ("支持者用 TAO 引导出题方向", "开发者比赛，寻找跨行业通用的压缩方法", "本地链通过 Yuma 结算，结果可核对")
    ):
        k = go(t, 0.38 + j * 0.91, 1.23 + j * 0.91)
        if k:
            y = 511 + 105 * j
            p.check(125, y, G, 20 * k)
            p.text(182, y + 25 * (1 - k), copy, 46, SUB, "h")
    p.ruler(90, 879, 1740, 144, RULE, go(t, 1.5, 4), -1)
    k = smooth(t, 3.34, 4.17)
    p.box(0, H - 158 * k, W, H, BLACK)
    if k > 0.89:
        p.text(960, 1004, "我们公开现有纪录，邀请你用新数据来挑战", 53, PALE, "h", "c")
    return p.render()


def soundtrack(work):
    # Short, dry metal/wood transients. Low-level felt-piano overtones follow
    # the meter, with the last chord allowed to ring out into the end hold.
    sr = 48000
    rng = np.random.default_rng(228)
    mixdown = np.zeros((TOTAL * sr, 2))

    def hit(at, hz, vol, decay, pan=0.0, metal=False):
        ii = round(at * sr)
        size = min(round(6 * decay * sr), len(mixdown) - ii)
        t = np.arange(size) / sr
        a = 2 * np.pi * hz * t
        voice = (
            np.sin(a) + 0.34 * np.sin(2.003 * a) * np.exp(-t / decay) + 0.16 * np.sin(3.01 * a) * np.exp(-2 * t / decay)
        )
        if metal:
            voice += rng.normal(0, 0.46, size) * np.exp(-t / 0.007) + 0.2 * np.sin(5.24 * a)
        voice *= vol * (1 - np.exp(-t / (0.0007 if metal else 0.014))) * np.exp(-t / decay)
        mixdown[ii : ii + size] += voice[:, None] * np.sqrt([0.5 - pan / 2, 0.5 + pan / 2])

    for j, (start, chord) in enumerate(
        (
            (0, (50, 57, 64, 66)),
            (5, (47, 54, 62, 66)),
            (10, (43, 55, 62, 69)),
            (17, (45, 57, 60, 64)),
            (21.5, (47, 54, 62, 66)),
            (26.5, (50, 57, 61, 66)),
            (31, (43, 55, 62, 66)),
            (35, (45, 52, 61, 64)),
            (39.5, (47, 54, 62, 69)),
            (44, (43, 55, 59, 66)),
            (47, (45, 52, 61, 64)),
            (51, (47, 54, 62, 66)),
            (57, (43, 55, 62, 69)),
            (59, (45, 52, 61, 64)),
            (62, (50, 57, 64, 66)),
        )
    ):
        for k, n in enumerate(chord):
            hit(
                start + 0.15 + k * (0.27 if j % 2 else 0.38),
                440 * 2 ** ((n - 69) / 12),
                0.123 / (1 + k * 0.26),
                1.1 if k == 0 else 0.85,
                (k - 1.5) * 0.21,
            )
    for at in (*START, 10.4, 19.6, 24, 39.1, 49.7):
        for n in range(6):
            hit(at + n / 30, 560 + n * 111, 0.052, 0.012, -0.65 + n * 0.24, True)
    # Metal stops line up with the jaws, bit flip, two changes of mix and payouts.
    for at in (
        1.63,
        2.56,
        6.66,
        8.89,
        11.27,
        12.68,
        14.26,
        14.75,
        17.7,
        18.66,
        21.1,
        22.35,
        24.51,
        26.45,
        28.91,
        31.9,
        32.81,
        34.82,
        37.47,
        39.9,
        41.55,
        45.7,
        46.72,
        49.96,
        51.12,
        52.37,
        53.57,
        54.13,
        57.7,
        58.61,
        59.52,
        61.17,
    ):
        hit(at, 225, 0.13, 0.038, 0.05, True)
        hit(at + 0.021, 900, 0.055, 0.028, -0.15, True)
    for at in (11.79, 13.21, 33.58, 36.28, 40.15):
        for n in range(11):
            hit(
                at + 0.59 * (n / 10) ** 1.6,
                1010 - 39 * n,
                0.04,
                0.011,
                0.35 - n * 0.07,
                True,
            )
    mixdown[-sr:] *= np.linspace(1, 0, sr)[:, None]
    out = work / "score.wav"
    with wave.open(str(out), "wb") as f:
        f.setparams((2, 2, sr, 0, "NONE", ""))
        f.writeframes((mixdown * 20400 / np.max(np.abs(mixdown))).astype("<i2").tobytes())
    return out


def decode(file, small=False):
    width, height = (320, 180) if small else (W, H)
    command = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-i",
        str(file),
        "-an",
        "-vf",
        f"scale={width}:{height}:in_color_matrix=bt709:out_range=pc",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as proc:
        assert proc.stdout is not None
        while raw := proc.stdout.read(width * height * 3):
            yield Image.frombytes("RGB", (width, height), raw)
        if proc.wait():
            raise RuntimeError(file)


def chapters():
    static = intro(3)
    for j in range(START[0] * FPS):
        yield intro(j / FPS) if j < 90 else static
    for i in range(4):
        yield from decode(path(i))
    static = finale(7)
    for j in range((TOTAL - START[-1]) * FPS):
        yield finale(j / FPS) if j < 151 else static


def make(work):
    target = work / MOVIE.name
    refs = {}
    with encoder(target, soundtrack(work)) as ff:
        previous = last = None
        for n, frame in enumerate(chapters()):
            if n % FPS == 0 and n // FPS in START:
                previous = last
            last = frame
            if n // FPS in START and n % FPS < TRANSITION:
                frame = wipe(previous, frame, n % FPS)
                refs[n] = np.array(frame.convert("L"))
            ff.stdin.write(frame.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError(target)
    assert n + 1 == FPS * TOTAL
    probe(target, TOTAL, True)
    shutil.move(target, MOVIE)
    return refs


def verify(frames, refs):
    frames.mkdir(parents=True, exist_ok=True)
    for i, seq in enumerate(SCENES):
        for sec, _ in seq[1:]:
            for offset in range(TRANSITION):
                n = round(sec * FPS) + offset
                refs[n + FPS * START[i]] = np.array(get_frame(i, n).convert("L"))
    shots = {
        round(t * FPS)
        for t in (
            0,
            3.5,
            6.2,
            9.67,
            11.93,
            15.45,
            19.21,
            21.5,
            23.55,
            25.6,
            30.5,
            33.1,
            35.2,
            38.73,
            42.7,
            48.98,
            52.3,
            56.5,
            60.25,
            62.5,
            65.96,
        )
    }
    shots.update(n for n in refs if n % FPS == 4)
    errors = []
    stat = []
    for n, frame in enumerate(decode(MOVIE)):
        y = np.asarray(frame.convert("L"))
        stat.append([float(y.mean()), float(y.std())])
        if n in refs:
            diff = np.abs(y.astype("int16") - refs[n])
            errors.append([n, round(float(diff.mean()), 4), round(float(np.mean(diff > 44)), 6)])
        if n in shots:
            frame.save(frames / f"frame_{n:04d}.png")
    assert len(stat) == FPS * TOTAL and min(s[0] for s in stat) > 145 and min(s[1] for s in stat) > 7
    assert len(errors) == len(refs) and all(e[1] < 3 and e[2] < 0.004 for e in errors), errors
    files = [probe(path(i), LENGTHS[i]) for i in range(4)] + [probe(MOVIE, TOTAL, True)]
    for i in range(4):
        assert Image.open(path(i, True)).size == (W, H)
        levels = [np.asarray(img.convert("L")).mean() for img in decode(path(i), small=True)]
        assert min(levels) > 145 and len(levels) == FPS * LENGTHS[i]
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(MOVIE), "-vn", "-f", "f32le", "-"])
    samples = np.frombuffer(raw, dtype="<f4").reshape(-1, 2)
    peak = float(np.max(np.abs(samples)))
    assert peak < 1 and len(samples) >= 48000 * TOTAL
    assert min(np.std(part) for part in np.array_split(samples, TOTAL)) > 0.0001
    loudness = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(MOVIE), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stderr.rsplit("Summary:", 1)[1]
    lufs = float(loudness.split("I:", 1)[1].split()[0])
    true_peak = float(loudness.split("Peak:", 1)[1].split()[0])
    assert true_peak < -1 and -22 < lufs < -14
    report = {
        "integrated_lufs": lufs,
        "true_peak_dbtp": true_peak,
        "audio_sample_rate": 48000,
        "channels": 2,
        "peak_dbfs": round(float(20 * np.log10(peak)), 2),
        "chapter_starts": START,
        "animation_frames_checked": sum(LENGTHS) * FPS,
        "poster_bytes": [path(i, True).stat().st_size for i in range(4)],
        "files": files,
        "frames_checked": len(stat),
        "min_mean_luma": min(s[0] for s in stat),
        "min_std": min(s[1] for s in stat),
        "wipe_frames": len(errors),
        "max_wipe_mae": max(e[1] for e in errors),
        "max_fraction_over_44": max(e[2] for e in errors),
        "stills": sorted(shots),
    }
    (HOME / "video_checks.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=Path, default=VERIFY / "film")
    options = parser.parse_args()
    preflight()
    with tempfile.TemporaryDirectory(prefix="diffgolf-film-") as tmp:
        verify(options.frames, make(Path(tmp)))
