# /// script
# requires-python = ">=3.13"
# dependencies = ["Pillow==13.0.0", "fonttools==4.69.1", "numpy==2.5.5"]
# ///
"""在 media/ 中执行 uv run --offline build_demo_video.py，重建成片和五张验收帧。

依赖本机的 PingFang SC、FFmpeg (libx264)、ffprobe 和已缓存的上述 Python 包。
画面只读取相邻目录的原始 PNG。数值口径见 docs/FACTS.md 第二节。
"""

from __future__ import annotations

import json
import math
import shutil
import struct
import subprocess
import tempfile
from functools import cache
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTCollection
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
SHOTS = HERE.parent / "delivery/screenshots"
CHART = HERE.parent / "presentation/assets/chart_bf16_bars.png"
TABS = (
    "01_tab1_compression_arena.png",
    "02_tab2_incentives_m3.png",
    "03_tab3_demand_steering.png",
    "04_tab4_strategy_search.png",
)
MOVIE = "diffgolf_shenzhen_demo.mp4"
W, H, FPS = 1920, 1080, 30
CUTS = (0, 5, 11, 18, 24, 30, 35)
TOTAL = CUTS[-1] * FPS
CHECKS = (2, 8, 15, 27, 33)
WHITE, SUB, CYAN, MINT, RED = "#F4F8FF", "#B7CADE", "#43E4F9", "#4EEABB", "#FF767D"
BAND = 920
LANCZOS = Image.Resampling.LANCZOS


def ease(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


@cache
def faces():
    candidates = [
        Path("/System/Library/Fonts/PingFang.ttc"),
        *Path("/System/Library/AssetsV2").glob("com_apple_MobileAsset_Font*/*/AssetData/PingFang.ttc"),
    ]
    for path in candidates:
        if not path.is_file():
            continue
        result = {}
        with TTCollection(path, lazy=True) as ttc:
            for i, face in enumerate(ttc.fonts):
                family, style = ImageFont.truetype(path, 24, index=i).getname()
                if family == "PingFang SC" and style in ("Medium", "Semibold"):
                    result[style] = path, i, set(face.getBestCmap())
        if len(result) == 2:
            return result
    raise RuntimeError("本机缺少 PingFang SC Medium / Semibold")


@cache
def font(size: int, style: str):
    path, index, _ = faces()[style]
    return ImageFont.truetype(path, size, index=index)


def line(im, x, y, size, value, color=WHITE, *, medium=False, center=False, right=W):
    """按字面中心线排版，逐字检查字体覆盖和成片边界。支持句中着色。"""
    runs = [(value, color)] if isinstance(value, str) else value
    style = "Medium" if medium else "Semibold"
    f = font(size, style)
    missing = {c for s, _ in runs for c in s if ord(c) not in faces()[style][2]}
    if missing:
        raise ValueError(f"PingFang SC 缺字 {missing}")
    if center:
        x -= sum(f.getlength(s) for s, _ in runs) / 2
    draw = ImageDraw.Draw(im)
    for s, ink in runs:
        pos = round(x), y
        a, b, c, d = draw.textbbox(pos, s, font=f, anchor="lm")
        if a < 0 or b < 0 or c > right or d > H:
            raise ValueError(f"文字越界 {s} {(a, b, c, d)}")
        draw.text(pos, s, font=f, fill=ink, anchor="lm")
        x += f.getlength(s)


@cache
def background():
    # 低幅度抖动使深色渐变在投影和 8-bit 编码下保持平滑。
    y, x = np.mgrid[:H, :W].astype(np.float32)
    a = np.exp(-(((x - 1590) / 840) ** 2 + ((y - 330) / 730) ** 2))
    b = np.exp(-(((x - 180) / 820) ** 2 + ((y - 990) / 650) ** 2))
    noise = np.random.default_rng(2026).uniform(-0.7, 0.7, x.shape)
    rgb = np.stack([7 + 3 * a + 3 * b, 15 + 26 * a + 10 * b, 30 + 31 * a + 23 * b], axis=2)
    return Image.fromarray((rgb + noise[..., None]).astype("uint8"))


def caption(im, value, size=48):
    drawing = ImageDraw.Draw(im, "RGBA")
    drawing.rectangle((0, BAND, W, H), fill=(2, 8, 19, 206))
    drawing.line((0, BAND, W, BAND), fill=(153, 195, 222, 73), width=2)
    line(im, W // 2, 995, size, value, center=True, right=W - 66)


def eyebrow(im, x, y, label):
    ImageDraw.Draw(im).rectangle((x, y - 2, x + 54, y + 2), fill=CYAN)
    line(im, x + 76, y, 28, label, CYAN)


def brand(im, x, y):
    line(im, x, y, 39, [("Diffgolf", WHITE), (" ·", CYAN)])


@cache
def shot(index):
    with Image.open(SHOTS / TABS[index]) as src:
        if src.size != (1024, 576):
            raise ValueError(f"{TABS[index]} 尺寸变化，请复核裁剪和标注坐标")
        return src.convert("RGB")


@cache
def title():
    im = background().copy()
    ImageDraw.Draw(im).rectangle((122, 140, 193, 145), fill=CYAN)
    line(im, 220, 141, 36, "2026 深圳 Proof of Intelligence AI Ideathon · Track 1", SUB, medium=True)
    line(im, 110, 330, 178, [("Diffgolf", WHITE), (" ·", CYAN)])
    line(im, 117, 556, 82, "面向软件与 AI 模型的")
    line(im, 117, 672, 82, "无损压缩算法发现子网", CYAN)
    caption(im, [("100%", MINT), (" 离线可复算", WHITE), ("  ·  ", SUB), ("零外部依赖", WHITE)], 51)
    return im


@cache
def strands():
    # 片头装饰只取原始柱图 PNG 的字节作为粒子亮度，不编码测量值。
    return np.frombuffer(CHART.read_bytes(), np.uint8, count=56 * 96, offset=128).reshape(56, 96)


def opening(t):
    im = title().copy()
    # 双倍采样的流线在右侧汇聚，保留左侧中文的对比度。
    left = 965
    w = W - left
    art = Image.new("RGB", (2 * w, 2 * BAND))
    draw = ImageDraw.Draw(art)
    u = np.linspace(0, 1, 321)
    for k, row in enumerate(strands()):
        v = k / 55
        phase = 0.49 * t + 2.7 * v
        bend = 0.54 + 0.065 * math.sin(t * 0.55)
        mid = 539 - 187 * u + 117 * np.sin(u * 5.8 + 0.46 * t)
        spread = (u - bend) * 1.75
        y = mid + spread * ((v - 0.5) * 590 + 150 * np.sin(5 * u + phase))
        y += 65 * np.cos(6.3 * u + 3.4 * v + t * 0.56)
        ink = (36 + round(37 * v), round(120 + 126 * v), round(255 - 60 * v))
        draw.line(list(zip(2 * w * u, 2 * y)), fill=tuple(round(a * (0.35 + 0.44 * v)) for a in ink), width=2)
        pos = (np.arange(96) / 96 + 0.092 * t + k * 0.031) % 1
        for x0, y0, level in zip(2 * w * pos, 2 * np.interp(pos, u, y), row):
            if level < 86:
                continue
            radius = 1 + int(level) // 98
            draw.ellipse((x0 - radius, y0 - radius, x0 + radius, y0 + radius), fill=ink)
    art = art.resize((w, BAND), LANCZOS)
    halo = art.resize((w // 6, BAND // 6)).filter(ImageFilter.GaussianBlur(4)).resize(art.size)
    ramp = np.minimum(1, np.arange(w, dtype=np.float32) / 355)
    alpha = ramp * ramp * (3 - 2 * ramp)
    rgb = np.asarray(im.crop((left, 0, W, BAND)), np.float32)
    rgb += (np.asarray(art, np.float32) + 0.7 * np.asarray(halo)) * alpha[None, :, None]
    im.paste(Image.fromarray(np.minimum(rgb, 255).astype("uint8")), (left, 0))
    return im


@cache
def results():
    im = background().copy()
    eyebrow(im, 95, 97, "全文件实测")
    brand(im, 1630, 93)
    line(im, 91, 195, 64, "模型权重更新，能省多少？")
    line(im, 96, 318, 33, "SmolLM2-135M   ·   BF16   ·   Base → SFT", SUB, medium=True)
    line(im, 948, 318, 31, "压缩后大小（MB）", SUB, medium=True)
    with Image.open(CHART) as png:
        plot = png.convert("RGBA").resize((1118, 516), LANCZOS)
    im.paste(plot, (82, 350), plot)
    d = ImageDraw.Draw(im)
    d.line((1260, 306, 1260, 828), fill="#355169", width=2)
    d.line((1330, 551, 1814, 551), fill="#355169", width=2)
    line(im, 1330, 335, 29, "Pythia  ·  64 KiB 固定块去重", SUB, medium=True)
    line(im, 1330, 400, 40, "Xet 代理")
    line(im, 1325, 479, 71, "0/1,791", CYAN)
    line(im, 1588, 488, 40, "命中")
    line(im, 1330, 621, 29, "ULP-ZigZag  ·  BF16 全文件", SUB, medium=True)
    line(im, 1330, 690, 40, "SmolLM2 较 BitX 再省")
    line(im, 1325, 778, 87, "+8.10%", MINT)
    caption(im, [("公开披露 ", WHITE), ("ULPack", CYAN), (" 先例并纳入基线", WHITE)])
    return im


# 截图上不改写任何文字。标题、投影用大字与字幕在画面外侧单独排版。
CHAPTERS = (
    (
        "压缩竞技场",
        ("解码长度一致，", "仍未通过哈希校验。"),
        "0.00%",
        "篡改者建议权重",
        RED,
        [("1-bit 静默篡改", WHITE), ("  →  ", SUB), ("SHA-256 拒收 ", WHITE), ("0.00%", RED)],
    ),
    (
        "激励引擎",
        ("连续两批测试，", "挑战者都胜过原作。"),
        "45.52%",
        "挑战者科内建议份额",
        MINT,
        [("S7+M12+M3 精确跨届归因：", WHITE), ("45.52%", MINT), (" 经典手算 / 抄袭 0% / 规避 MinerBurned", WHITE)],
    ),
    (
        "需求调节",
        ("先汇总同领域支持量，", "再计算专项预算。"),
        "0.000000%",
        "拆分钱包最大偏差",
        CYAN,
        [("70%", CYAN), (" 基础探索地板 + ", WHITE), ("≤30%", CYAN), (" 专项封顶 · 拆钱包偏差 0.000000%", WHITE)],
    ),
)
SX, SY, SW, SH = 528, 58, 1328, 830


@cache
def chapter(index):
    title_text, detail, value, label, ink, words = CHAPTERS[index]
    im = background().copy()
    brand(im, 78, 100)
    eyebrow(im, 79, 260, f"离线 MVP   /   0{index + 1}")
    line(im, 74, 345, 67, title_text, right=SX - 24)
    for j, part in enumerate(detail):
        line(im, 77, 464 + 54 * j, 37, part, SUB, medium=True, right=SX - 15)
    ImageDraw.Draw(im).line((80, 605, 459, 605), fill="#344B68", width=2)
    line(im, 74, 703, 69 if index == 2 else 98, value, ink, right=SX - 14)
    line(im, 79, 799, 34, label, WHITE, medium=True, right=SX - 15)
    caption(im, words, (55, 46, 50)[index])
    return im


@cache
def viewport():
    # 1024x576 (16:9) 瑞士精密浅色 UI：裁掉两侧空白页边距，上下用同色画布补齐至 SW/SH 比例，放大核心仪表盘。
    src = shot(0)
    inner = src.crop((54, 0, 970, 515))
    pad = 96
    page = Image.new("RGB", (inner.width + 2 * pad, inner.height + 2 * pad), src.getpixel((4, 120)))
    page.paste(inner, (pad, pad))
    return page, pad, inner.width, inner.height


def screen(index, t):
    if index:
        return still_screen(index)
    page, pad, iw, ih = viewport()
    zoom = 0.96 + 0.04 * ease((t - 0.25) / 5.8)
    width = iw / zoom
    height = width * SH / SW
    x0 = (iw - width) / 2
    y0 = (ih - height) / 2
    box = (max(0.0, pad + x0), max(0.0, pad + y0), min(float(page.width), pad + x0 + width), min(float(page.height), pad + y0 + height))
    pic = page.resize((SW, SH), LANCZOS, box=box)
    return pic


@cache
def still_screen(index):
    src = shot(index)
    inner = src.crop((54, 0, 970, 515))
    # 等比例填充上下浅灰背景，严防拉伸变形
    bg_c = src.getpixel((4, 120))
    canvas = Image.new("RGB", (SW, SH), bg_c)
    scaled_h = round(SW * inner.height / inner.width)
    resized = inner.resize((SW, scaled_h), LANCZOS)
    canvas.paste(resized, (0, (SH - scaled_h) // 2))
    return canvas


@cache
def rounded_mask(size):
    mask = Image.new("L", (size[0] * 3, size[1] * 3))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width - 1, mask.height - 1), radius=52, fill=255)
    return mask.resize(size, LANCZOS)


def mount(im, pic, x, y):
    rect = (x - 2, y - 2, x + pic.width + 1, y + pic.height + 1)
    ImageDraw.Draw(im).rounded_rectangle(rect, radius=19, fill="#35536A")
    im.paste(pic, (x, y), rounded_mask(pic.size))


def demo(index, t):
    im = chapter(index).copy()
    mount(im, screen(index, t), SX, SY)
    return im


@cache
def close():
    im = background().copy()
    eyebrow(im, 90, 110, "离线 MVP   /   04")
    line(im, 84, 212, 64, "迁移验证")
    # 保留新版 Tab 4 右侧留出、跨精度和独立跨域反例三张卡片，清晰放大投影。
    panel = shot(3).crop((555, 104, 965, 368)).resize((690, 444), LANCZOS)
    mount(im, panel, 84, 340)
    brand(im, 1630, 93)
    line(im, 842, 267, 76, "「今天我们公开")
    line(im, 918, 393, 76, [("自己的", WHITE), ("最强基线，", MINT)])
    line(im, 918, 565, 72, "明天任何人或 AI Agent")
    line(im, 918, 692, 72, "都可以击败它；")
    caption(im, [("只有经未来复验多省下的字节，", WHITE), ("才值得获得奖励。", CYAN), ("」", WHITE)], 58)
    return im


def reveal(im, rect, t, after):
    """由底色淡入一组实际测量结果，数值始终保持原样。"""
    level = ease((t - after) / 0.48)
    if level < 1:
        part = Image.blend(background().crop(rect), im.crop(rect), level)
        im.paste(part, rect[:2])


def scene(number, t):
    if number == 0:
        return opening(t)
    if number == 1:
        im = results().copy()
        reveal(im, (1300, 280, 1870, 538), t, 0.06)
        reveal(im, (1300, 565, 1870, 882), t, 0.73)
        return im
    if number == 5:
        return close().copy()
    i = number - 2
    im = demo(i, t)
    reveal(im, (55, 623, 500, 864), t, 0.8)
    return im


@cache
def progress():
    strip = Image.new("RGB", (W, 10))
    draw = ImageDraw.Draw(strip)
    for x in range(W):
        u = x / (W - 1)
        draw.line((x, 0, x, 9), fill=(35, round(189 + 53 * u), round(250 - 54 * u)))
    return strip


def frame(n):
    t = n / FPS
    k = sum(t >= cut for cut in CUTS[1:])
    # 交叉淡化以指定时码为中心，不从素材时长中扣减过渡时间。
    # 末 12 帧回到与首帧相同的片头，便于无声循环。
    half = 7
    start, end = CUTS[k] * FPS, CUTS[k + 1] * FPS
    current = scene(k, t - CUTS[k])
    if k > 0 and n - start < half:
        old = scene(k - 1, t - CUTS[k - 1])
        current = Image.blend(old, current, ease((n - start + half) / (2 * half)))
    elif k < 5 and end - n < half:
        new = scene(k + 1, t - CUTS[k + 1])
        current = Image.blend(current, new, ease((n - end + half) / (2 * half)))
    elif TOTAL - n <= 12:
        current = Image.blend(current, opening(0), ease((n + 13 - TOTAL) / 12))
    length = round((n + 1) * W / TOTAL)
    draw = ImageDraw.Draw(current)
    draw.rectangle((0, 0, W, 9), fill="#24384F")
    current.paste(progress().crop((0, 0, length, 10)))
    for cut in CUTS[1:-1]:
        x = round(cut * W / CUTS[-1])
        draw.rectangle((x - 3, 0, x + 2, 9), fill="#070F1E")
    return current


def encode(path):
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{W}x{H}",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,setsar=1",
        "-c:v",
        "libx264",
        "-threads",
        "6",
        "-preset",
        "slow",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-profile:v",
        "high",
        "-level:v",
        "4.1",
        "-g",
        str(FPS * 2),
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_range",
        "tv",
        "-movflags",
        "+faststart",
        str(path),
    ]
    # RGB 帧直接经管道送入编码器，无需落地 1,050 张 PNG。
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        assert encoder.stdin is not None
        with encoder.stdin as pipe:
            for n in range(TOTAL):
                if n % FPS == 0 and n // FPS in CUTS:
                    print(f"渲染 {n // FPS:02d}s  {n}/{TOTAL}", flush=True)
                pipe.write(frame(n).tobytes())
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, cmd)


def atoms(path):
    """依次读取 MP4 顶层 box，不在压缩图像的字节流里查找字符串。"""
    size = path.stat().st_size
    with path.open("rb") as f:
        while f.tell() < size:
            start = f.tell()
            length, tag = struct.unpack(">I4s", f.read(8))
            if length == 1:
                length = struct.unpack(">Q", f.read(8))[0]
            if not length:
                length = size - start
            if length < f.tell() - start or start + length > size:
                raise ValueError("无效的 MP4 box")
            yield tag
            f.seek(start + length)


def verify(path):
    probe = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(path)]
        )
    )
    if len(probe["streams"]) != 1:
        raise ValueError("必须只有一条视频流")
    video = probe["streams"][0]
    expected = {
        "codec_type": "video",
        "codec_name": "h264",
        "pix_fmt": "yuv420p",
        "width": W,
        "height": H,
        "display_aspect_ratio": "16:9",
        "sample_aspect_ratio": "1:1",
        "avg_frame_rate": "30/1",
        "r_frame_rate": "30/1",
        "nb_read_frames": str(TOTAL),
        "color_space": "bt709",
    }
    for key, value in expected.items():
        if video.get(key) != value:
            raise ValueError(f"{key} 实际 {video.get(key)}，期望 {value}")
    for item in (video, probe["format"]):
        if float(item["duration"]) != CUTS[-1]:
            raise ValueError(f"时长错误 {item['duration']}")
    boxes = list(atoms(path))
    if boxes.index(b"moov") > boxes.index(b"mdat"):
        raise ValueError("faststart 未生效")
    print(expected, video["duration"], boxes, flush=True)


def extract(path, second):
    out = path.with_name(f"frame_{second:02d}s.png")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-y",
            "-ss",
            str(second),
            "-i",
            str(path),
            "-frames:v",
            "1",
            "-vf",
            "scale=in_color_matrix=bt709:in_range=tv:out_range=full",
            "-update",
            "1",
            str(out),
        ],
        check=True,
    )
    with Image.open(out) as im:
        if im.size != (W, H):
            raise ValueError(out)
        im.verify()
    return out


def main():
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"找不到 {tool}")
    print("PingFang SC", faces()["Semibold"][:2], flush=True)
    # 先在同卷临时目录中完成编码和核验，失败时保留上一版成片。
    with tempfile.TemporaryDirectory(prefix=".render-", dir=HERE) as staging:
        path = Path(staging) / MOVIE
        encode(path)
        verify(path)
        frames = [extract(path, s) for s in CHECKS]
        dest = HERE / ".verify_frames"
        dest.mkdir(exist_ok=True)
        for png in frames:
            png.replace(dest / png.name)
        path.replace(HERE / MOVIE)
    print(HERE / MOVIE, f"{len(CHECKS)} 张验收帧", dest)


if __name__ == "__main__":
    main()
