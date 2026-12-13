"""Assemble the 66 s film from the four MP4s. Run after build_animations.py.

uv run --no-project python media/build_demo_video.py [--frames DIR]
The on-screen Mandarin narration is part of each shot. Compose the instrument
sounds offline, and export frame-level hard-wipe comparisons and ffprobe results.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
from build_animations import (
    BLACK,
    BONE,
    BUILD,
    FPS,
    HAIR,
    HOME,
    INK,
    LENGTHS,
    LIVE,
    RULE,
    SCENES,
    SUB,
    G,
    H,
    Paper,
    W,
    encoder,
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
START = (4, 16, 30, 43, 56)
CUE = "让全球开发者与 AI，竞速打造更省流量的无损压缩算法"


def intro(t):
    p = Paper()
    p.text(90, 89, "TRACK 1    /    BUILD A SUBNET", 29, SUB, "m")
    p.text(1830, 89, "2026-12-13    深圳", 29, SUB, "m", "r")
    p.rule(90, 147, 1830, 147, RULE)
    p.mark(380, 357, 222, go(t, 0, 1.31))
    p.text(673, 477 + 38 * (1 - go(t, 0, 1.18)), "Diffgolf", 226, INK, "a")
    p.text(960, 692 + 40 * (1 - go(t, 0.12, 1.22)), CUE, 48, INK, "h", "c")
    p.ruler(90, 929, 1740, 150, RULE, go(t, 0, 1.62))
    x = mix(1814, 992, go(t, 0.17, 2.36))
    p.poly([(x - 15, 901), (x + 15, 901), (x, 925)], G)
    p.rule(x, 931, x, 974, G, 4)
    return p.render()


def finale(t):
    p = Paper()
    p.mark(90, 71, 60)
    p.text(173, 105, "Diffgolf", 48, INK, "a")
    p.text(1830, 105, "SHENZHEN    /    2026", 29, SUB, "m", "r")
    p.rule(90, 176, 1830, 176, RULE)
    # The 158 px film strip remains below the 15 percent dark-area limit.
    for j, (x, label, value) in enumerate(
        (
            (90, "269 MB 实测再省", "8.1%"),
            (708, "拆百钱包误差", "0"),
            (1306, "官方本地链 Yuma 闭环", "30 笔"),
        )
    ):
        if j:
            p.rule(x - 66, 272, x - 66, 521, HAIR, 2)
        q = go(t, j * 0.26, 0.82 + j * 0.26)
        p.text(x, 293, label, 37, SUB, "h")
        if q:
            p.text(x, 442 + (1 - q) * 51, value, 104, G if not j else INK, "b")
    p.ruler(90, 625, 1740, 150, RULE, go(t, 0.35, 1.86), -1)
    p.box(0, 706, 1920, 864, BLACK)
    q = smooth(t, 1.35, 2.03)
    p.text(
        960,
        mix(784, 748, q),
        "今天我们公开最强基线；",
        round(mix(57, 39, q)),
        BONE,
        "h",
        "c",
    )
    if t > 1.88:
        q = smooth(t, 1.88, 3.01)
        row = Paper()
        row.box(0, 706, 1920, 864, BLACK)
        words = [
            ("明天任何人或 AI 只要在未来数据上", BONE),
            ("多省下字节", LIVE),
            ("，奖励就归你。", BONE),
        ]
        from build_animations import S, font

        pos = (W - sum(font("h", 48).getlength(s) / S for s, _ in words)) / 2
        for s, c in words:
            row.text(pos, 817, s, 48, c, "h")
            pos += font("h", 48).getlength(s) / S
        edge = round(q * W) * S
        p.im.paste(row.im.crop((0, 781 * S, edge, 864 * S)), (0, 781 * S))
    p.text(90, 970, "Beautifulremi", 33, INK, "a")
    p.text(1830, 970, "TRACK 1    /    BUILD A SUBNET", 28, SUB, "m", "r")
    return p.render()


def soundtrack():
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
            np.sin(a)
            + 0.34 * np.sin(2.003 * a) * np.exp(-t / decay)
            + 0.16 * np.sin(3.01 * a) * np.exp(-2 * t / decay)
        )
        if metal:
            voice += rng.normal(0, 0.46, size) * np.exp(-t / 0.007) + 0.2 * np.sin(
                5.24 * a
            )
        voice *= (
            vol * (1 - np.exp(-t / (0.0007 if metal else 0.014))) * np.exp(-t / decay)
        )
        mixdown[ii : ii + size] += voice[:, None] * np.sqrt(
            [0.5 - pan / 2, 0.5 + pan / 2]
        )

    for j, (start, chord) in enumerate(
        (
            (0, (50, 57, 64, 66)),
            (4, (47, 54, 62, 66)),
            (10, (43, 55, 62, 69)),
            (16, (45, 57, 60, 64)),
            (21.5, (47, 54, 62, 66)),
            (26.5, (50, 57, 61, 66)),
            (30, (43, 55, 62, 66)),
            (35, (45, 52, 61, 64)),
            (39.5, (47, 54, 62, 69)),
            (43, (43, 55, 59, 66)),
            (47, (45, 52, 61, 64)),
            (51, (47, 54, 62, 66)),
            (56, (43, 55, 62, 69)),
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
    for at in START:
        for n in range(6):
            hit(at + n / 30, 560 + n * 111, 0.052, 0.012, -0.65 + n * 0.24, True)
    for at in (
        1.24,
        7.03,
        8,
        10.61,
        11.55,
        12.5,
        13.45,
        17.16,
        18.62,
        20.35,
        24.1,
        25.23,
        26.62,
        28.94,
        31.19,
        32.7,
        34.27,
        35.82,
        38.14,
        39.6,
        42,
        44.21,
        45.3,
        46.45,
        47.4,
        49.84,
        51.75,
        52.95,
        54.6,
        58,
    ):
        hit(at, 225, 0.16, 0.038, 0.05, True)
        hit(at + 0.021, 900, 0.08, 0.028, -0.15, True)
    for at in (10.57, 11.51, 12.48, 13.43, 19.2, 36.64):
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
    out = BUILD / "score.wav"
    with wave.open(str(out), "wb") as f:
        f.setparams((2, 2, sr, 0, "NONE", ""))
        f.writeframes(
            (mixdown * 24000 / np.max(np.abs(mixdown))).astype("<i2").tobytes()
        )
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
    for j in range(120):
        yield intro(j / FPS) if j < 72 else static
    for i in range(4):
        yield from decode(path(i))
    static = finale(7)
    for j in range(300):
        yield finale(j / FPS) if j < 100 else static


def make():
    target = BUILD / MOVIE.name
    refs = {}
    with encoder(target, soundtrack()) as ff:
        previous = last = None
        for n, frame in enumerate(chapters()):
            if n % FPS == 0 and n // FPS in START:
                previous = last
            last = frame
            if n // FPS in START and n % FPS < 6:
                frame = wipe(previous, frame, n % FPS)
                refs[n] = np.array(frame.convert("L"))
            ff.stdin.write(frame.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError(target)
    assert n + 1 == FPS * TOTAL
    probe(target, TOTAL, True)
    target.replace(MOVIE)
    return refs


def verify(frames, refs):
    frames.mkdir(parents=True, exist_ok=True)
    for i, seq in enumerate(SCENES):
        for sec, _ in seq[1:]:
            for offset in range(6):
                n = round(sec * FPS) + offset
                refs[n + FPS * START[i]] = np.array(get_frame(i, n).convert("L"))
    shots = {
        round(t * FPS)
        for t in (
            2.5,
            7.45,
            10.3,
            15.35,
            18.98,
            21.1,
            23,
            29.5,
            32.8,
            36.7,
            38.96,
            42.5,
            46.7,
            49.5,
            55.55,
            57.75,
            62.5,
            65.5,
        )
    }
    shots.update(n for n in refs if n % 6 == 2)
    errors = []
    stat = []
    for n, frame in enumerate(decode(MOVIE)):
        y = np.asarray(frame.convert("L"))
        stat.append([float(y.mean()), float(y.std())])
        if n in refs:
            diff = np.abs(y.astype("int16") - refs[n])
            errors.append(
                [n, round(float(diff.mean()), 4), round(float(np.mean(diff > 44)), 6)]
            )
        if n in shots:
            frame.save(frames / f"frame_{n:04d}.png")
    assert (
        len(stat) == FPS * TOTAL
        and min(s[0] for s in stat) > 145
        and min(s[1] for s in stat) > 7
    )
    assert len(errors) == len(refs) and all(
        e[1] < 3 and e[2] < 0.004 for e in errors
    ), errors
    files = [probe(path(i), LENGTHS[i]) for i in range(4)] + [probe(MOVIE, TOTAL, True)]
    for i in range(4):
        assert Image.open(path(i, True)).size == (W, H)
        levels = [
            np.asarray(img.convert("L")).mean() for img in decode(path(i), small=True)
        ]
        assert min(levels) > 145 and len(levels) == FPS * LENGTHS[i]
    report = {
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
    parser.add_argument("--frames", type=Path, default=HOME / "preview_frames")
    options = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    preflight()
    verify(options.frames, make())
