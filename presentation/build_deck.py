"""Build the editable Chinese pitch, click-to-play films, PDF and nine HD proofs.

Run after both media builders. Use --no-pdf for PowerPoint only. All staging stays
in a temporary directory. The PowerPoint and PDF share one slide layout.
"""

from __future__ import annotations

import argparse
import json
import os
import posixpath
import shutil
import subprocess
import sys
import tempfile
from copy import deepcopy
from itertools import chain, combinations
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import lxml.etree as ET
from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT.parent / "media"))
import build_animations as film
import track_evidence as ev

FILE = ROOT / "Diffgolf_Shenzhen_Deck.pptx"
RUNTIME = Path(
    os.environ.get("DIFFGOLF_RUNTIME", Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies")
)
SKILLS = Path.home() / ".codex/plugins/cache/openai-primary-runtime/presentations"
DURATIONS = (12, 25, 23, 23, 38, 17)
assert sum(DURATIONS) == 138
FACT = "docs/FACTS.md §二."
SINGLE = "docs/localnet_e2e_evidence.json"
DUAL = "docs/localnet_dual_mech_evidence.json"


def slides():
    assert ev.ERROR == 1e-8
    pages = [
        {
            "title": "Diffgolf",
            "subtitle": "自适应市场的通用无损增量压缩子网",
            "hook": "只传差异，完整还原 · Bittensor 子网原型",
            "cues": [
                "设备上已经有旧版，为什么还要下载整个文件？Diffgolf 让开发者比赛，看谁能用更小的补丁，一字不差地还原新版。"
            ],
            "sources": [FACT + "2、3、4。三个行业是拟应用场景。子网原型已在本地链测试。"],
        },
        {
            "title": "车机和模型更新，能共用一套方法吗？",
            "subtitle": "让开发者挑战公开基线，找出能按文件结构选算法的通用方案",
            "lines": [
                (256, "SmolLM2 全文件实测", 18, "ink", 1),
                (318, f"新版 {ev.SIZES[0] / 1e6:.1f} MB", 17.5, "sub", 0),
                (376, f"补丁 {ev.SIZES[2] / 1e6:.1f} MB", 24, "green", 1),
                (482, "比 BitX 少传", 17.5, "sub", 0),
                (558, f"{ev.GAIN:.2%}", 48, "green", 1),
                (629, "还原后逐字节一致", 17.5, "ink", 1),
            ],
            "cues": [
                "车机要更新固件，托管平台要分发模型，后训练还会产生许多版本。各家各测各的，结果很难比较。",
                "用同一套规则测 SmolLM2 全文件，公开方法 ULP-ZigZag 比 BitX 少传了 12.39 MB。下一轮，开发者就要挑战这个成绩。",
            ],
            "sources": [
                FACT
                + "2。Apache-2.0 SmolLM2-135M Base 到 Instruct，BF16 全文件。原件 269,060,689 B，BitX 153,096,713 B，ULP-ZigZag 140,702,329 B。",
                "ULPack（arXiv:2610.14184）已研究该差分思路。8.10% 是两种公开基线的全文件差距，均使用 zstd -3。子网的工作是组织竞赛和验证。",
            ],
        },
        {
            "title": "先锁定代码，等新版发布再盲测",
            "subtitle": "验证者先核对还原结果，逐字节一致才比补丁大小",
            "lines": [
                (260, "只改一个比特", 21, "ink", 1),
                (348, "0%", 46, "red", 1),
                (416, "指纹不符，验收失败", 17.5, "sub", 0),
                (512, "照搬旧方案", 21, "ink", 1),
                (587, "0%", 43, "ink", 1),
                (648, "没有新增奖励", 17.5, "sub", 0),
            ],
            "cues": [
                "提交算法的开发者叫矿工。代码锁定后，矿工就不能看题改答案。看放大镜，文件长度没变，只翻转了一位，指纹就对不上了。",
                "挑战者要连续两轮破纪录。两轮各少传 850 字节，算出的单项建议份额是 45.52%。实际奖励还要看链上结算。",
            ],
            "sources": [
                FACT
                + "4。M3 示例中，两轮原纪录均为 90,000 B，挑战者均为 89,150 B。按 1 − (89,150 / 90,000)⁶⁴ 得单项建议份额 45.5189%。",
                DUAL
                + " 的 verification_log，机制 1、UID 4。用 524,687 B 的 SmolLM2 第 0 层切片复算 SHA-256。画面只展示两条指纹的前 8 位。",
            ],
        },
        {
            "title": "TAO 如何影响下一轮出题？",
            "subtitle": "模拟中，支持者质押 TAO 并选定方向。预算占比每轮最多调整 5 个百分点",
            "lines": [
                (250, "单个方向最多追加", 17.5, "sub", 0),
                (321, "20 个百分点", 27, "ochre", 1),
                (407, "同一笔质押", 18, "ink", 1),
                (453, "拆成 100 个钱包", 18, "ink", 1),
                (540, f"仍是 {ev.allocation(100):.0%}", 39, "green", 1),
                (613, "模型预算占比", 17.5, "sub", 0),
            ],
            "cues": [
                "假设企业质押一万枚 TAO，选定模型压缩方向。模型题原有一成基础预算，专项再加一成。第一轮到 15%，第二轮才到 20%。",
                "同一方向先合计质押，所以拆成一百个钱包也不多拿。行业需求影响下一轮研究方向，验证结果决定谁拿奖励。",
            ],
            "sources": [
                FACT
                + "3、4。模拟签名偏好与质押快照，无真实钱包质押。质押本身不自动产生链上投票权。每格代表预算的 5%。",
                "基础探索至少 70%，行业专项合计最多 30%，单个方向最多追加 20 个百分点。半饱和点 10,000 TAO 时，模型预算为基础 10% 加专项 10%。",
                "离线 MVP 关闭步长限制时直接显示目标 20%。动画展示逐轮调整。第 5 页的双机制实验单独给模型专项分配 10%。",
            ],
        },
        {
            "title": "本地链实测，软件包和模型各有赢家",
            "subtitle": "两次独立测试，Yuma 按验证结果分配奖励。篡改者两次都得零",
            "lines": [
                (242, "只比模型切片", 19, "ink", 1),
                (310, f"{ev.INCENTIVES[3]:.1f}%", 43, "green", 1),
                (377, "矿工乙（ULP）的激励份额", 16, "sub", 0),
                (425, f"矿工甲（BitX）占 {ev.INCENTIVES[2]:.1f}%", 16, "sub", 0),
                (468, "篡改者得 0%", 16, "red", 1),
                (555, "现场离线复验", 19, "ink", 1),
                (610, "看篡改被拒，再试拆分钱包", 17, "sub", 0),
            ],
            "cues": [
                "只比模型，乙拿到九成六。分开比，甲赢软件包，乙赢模型。甲也分到部分模型奖励，合计拿到九成多。篡改者两次都没拿到奖励。",
                "切到离线 MVP，选 SmolLM2 训练切片，运行双节点验收。指出篡改一位后指纹不符。再把同一笔质押拆成一百个钱包，模型预算目标仍是 20%。",
            ],
            "sources": [
                "两次均为 Subtensor Localnet v502，NetUID 2。固定样例，关闭提交揭示延迟和权重限频。网页仅离线复算，按算法和角色对照，编号各自独立。",
                SINGLE
                + "，30 笔交易全部成功，区块 #249。两机制用同一 BF16 切片和相同权重。单项激励份额为矿工乙（ULP，UID 3）96.4157%，矿工甲（BitX，UID 2）3.5828%。",
                DUAL
                + "，另 30 笔交易全部成功，区块 #252。基础预算 90% 全给软件包（Mech 0），专项预算 10% 全给模型（Mech 1）。第 4 页的模拟另含 10% 模型基础预算。",
                "双项实收按每名矿工的 Alpha 合计，不含验证者分红。UID 2 占 90.36%，UID 3 占 9.64%。两次实测中，篡改者 UID 4 和 Owner UID 0 均收到 0 Alpha。",
                f"miner_emission_reconciliation 按链上分配及提交权重复算，实收与预期相符。最大对账偏差 {ev.ERROR:.8f} 个百分点（1e-8 pp）。",
            ],
        },
        {
            "title": "邀请企业用真实更新包试测",
            "subtitle": "先测能少传多少，再按下载量和流量单价算能省多少钱",
            "plan": [
                ["开源公测", "公开样本和代码，邀请开发者挑战纪录。"],
                ["企业试点", "按实际单价核算，拟按净节省额分成。"],
                ["主网评估", "先看收益能否覆盖运行成本。"],
            ],
            "close": "带上同一文件的新旧两版，我们一起试测。",
            "cues": [
                "我们想和车企、模型托管平台或后训练团队一起试测。给我们同一文件的两个版本，就能先测出能少传多少，再用你们的下载量和实际单价算账。谢谢！"
            ],
            "sources": [FACT + "1、3 及 §三。尚无签约客户或商业回款，尚未在公开主网或测试网注册子网。"],
        },
        {
            "title": "小软件包还能省多少钱？",
            "subtitle": "累计实测 1,641 对更新。下表取后两季 1,146 对，设备已有旧版和解码器",
            "table": [
                ["传输方式", "传输总量"],
                ["下载完整新版", "190.17 MB"],
                ["使用公开工具", "37.30 MB"],
            ],
            "widths": [409, 320],
            "highlight": [
                "公开工具少传",
                "80.39%",
                "相比下载完整新版",
                "按云端每 GB 0.03 美元算，千台设备各下载整套更新，再省 3% 只值约 3.36 美分。",
                "green",
            ],
            "cues": [
                "公开工具已经省掉八成流量。按这个云端单价，进一步压缩的收益很小。换到蜂窝网络或大模型分发，要按各自的流量和单价重算。"
            ],
            "sources": [
                FACT
                + "1。累计 968 对 wheel 与 673 对 deb。后两季采用 Google Archive Patcher 加 zstd、debdelta 及原件回退，传输量从 190,167,996 B 降至 37,300,528 B。",
                "云端假设按十进制 GB 计价。37,300,528 B × 3% × 1,000 ÷ 10⁹ × 0.03 美元约为 0.0336 美元，即 3.36 美分。",
            ],
        },
        {
            "title": "逐题比较，能防刷分吗？",
            "subtitle": "模拟中，冠军成绩随题波动 3%。256 份随机提交能分走多少奖励？",
            "table": [["另两组模拟", "刷分者份额"], ["256 份有共同波动", "40.62%"], ["4 份优劣互补", "63.93%"]],
            "widths": [364, 365],
            "highlight": [
                "逐题比较后，随机提交所得",
                "0%",
                "原为 50.74% 至 65.74%",
                "这组模拟中，随机提交没分到奖励。另两种风险仍需单独检验。",
                "green",
            ],
            "cues": [
                "让挑战者和冠军答同一道题，就能排除题目难度的影响。左边两组另外测试了共同波动和优劣互补，不能从右边的结果推断它们也会得零。"
            ],
            "sources": [
                FACT
                + "4。冠军逐题波动 3% 时，256 份随机提交未配对得 50.74% 至 65.74%，逐题配对后得 0%。另两组独立实验中，256 份共因试探得 40.62%，4 份负相关互补变体得 63.93%。"
            ],
        },
        {
            "title": "为什么要按文件结构选算法？",
            "subtitle": "同一方法在两份未见过的模型切片上都比 BitX 省。软件包另测两种方法",
            "table": [["模型切片", "比 BitX 少传"], ["SmolLM2 第 15 层", "8.09%"], ["Pythia-14m", "7.93%"]],
            "widths": [452, 277],
            "highlight": [
                "按结构对齐的软件包补丁",
                "1,664 B",
                "直接差分为 7,891 B",
                "这次更新先对齐包内文件，补丁就小了 6,227 字节。两种补丁均不计协议头。",
                "green",
            ],
            "cues": [
                "模型切片可以用同一套配方。换到软件包，我们单独比较了直接差分和按结构对齐。通用的是选择算法的能力。"
            ],
            "sources": [
                FACT
                + "2。第 9 步固定配方为 ulp_zigzag_bp 加 zlib-6。SmolLM2 第 15 层未见切片省 8.09%，Pythia-14m F16 切片省 7.93%。另测的 SmolLM2 第 0 层训练切片省 5.07%，全文件省 8.10%。",
                "原创 MIT 软件包独立比较 zip_aligned_delta 与直接差分。两处字节数仅计补丁载荷，均不含离线 MVP 计入的 137 B 协议头。",
            ],
        },
    ]
    start = 0
    for i, (page, duration) in enumerate(zip(pages[:6], DURATIONS, strict=True)):
        end = start + duration
        timing = f"{start // 60}:{start % 60:02d}–{end // 60}:{end % 60:02d}"
        if i in range(1, 5):
            timing += f"  点击左侧播放 {film.LENGTHS[i - 1]} 秒动画，边播边讲。"
        if i == 4:
            timing += " 留约 20 秒切到离线 MVP 并返回。若时间充裕，可多留 38 秒复验。"
        if i == 5:
            timing += " 主讲到此结束。第 7 至 9 页留作答疑。"
        page["cues"].insert(0, timing)
        start = end
    for page in pages[6:]:
        page["cues"].insert(0, "备用页，按评委提问选讲。")
    return pages


NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "p14": "http://schemas.microsoft.com/office/powerpoint/2010/main",
    "rels": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
}


def tag(name):
    ns, key = name.split(":")
    return f"{{{NS[ns]}}}{key}"


def add(el, name, **attr):
    return ET.SubElement(el, tag(name), attr)


def xml(el):
    return ET.tostring(el, encoding="utf-8", xml_declaration=True, standalone=True)


def files(stage):
    with ZipFile(stage) as z:
        assert z.testzip() is None
        return {name: z.read(name) for name in z.namelist()}


def pack(stage, parts):
    with ZipFile(stage, "w", ZIP_DEFLATED) as z:
        for name, raw in parts.items():
            z.writestr(name, raw)


def embed(work):
    # Keep the exact same picture and frame in the print and motion versions.
    # Legacy video and Office 2010 media relationships target one internal MP4.
    parts = files(work / "print.pptx")
    # Keep producer metadata generic and identical in both delivery formats.
    metadata = ET.fromstring(parts["docProps/core.xml"])
    for key, value in (
        ("creator", "Diffgolf"),
        ("lastModifiedBy", "Diffgolf"),
        ("title", "Diffgolf | 2026 Shenzhen Proof of Intelligence AI Ideathon"),
    ):
        metadata.find("{*}" + key).text = value
    parts["docProps/core.xml"] = xml(metadata)
    pack(work / "print.pptx", parts)
    types = ET.fromstring(parts["[Content_Types].xml"])
    for i in range(4):
        name = f"ppt/slides/slide{i + 2}.xml"
        link = f"ppt/slides/_rels/slide{i + 2}.xml.rels"
        slide = ET.fromstring(parts[name])
        relationships = ET.fromstring(parts[link])
        (pic,) = slide.findall(".//p:pic", NS)
        # Intentional exact stack. Headless viewers often omit the movie and
        # its native cover together. Reuse its image part immediately behind
        # the player, so those viewers retain the same full-size artwork.
        fallback = deepcopy(pic)
        backing = fallback.find("p:nvPicPr/p:cNvPr", NS)
        backing.clear()
        backing.set("id", str(1 + max(int(el.get("id")) for el in slide.findall(".//p:cNvPr", NS))))
        backing.set("name", f"Static poster {i + 1}")
        fallback.find(".//a:picLocks", NS).set("noSelect", "1")
        pic.addprevious(fallback)
        nv = pic.find("p:nvPicPr", NS)
        props = nv.find("p:cNvPr", NS)
        video = film.path(i)
        props.set("name", video.stem)
        props.set(
            "descr", ("三类更新与公开基线实测", "盲测验收与单项建议份额", "模型题预算调节模拟", "两次本地链结算实测")[i]
        )
        # CT_NonVisualDrawingProps requires the click before the extension list.
        props.insert(0, ET.Element(tag("a:hlinkClick"), action="ppaction://media", nsmap={"a": NS["a"]}))
        options = nv.find("p:nvPr", NS)
        ET.SubElement(options, tag("a:videoFile"), {tag("r:link"): "rIdVideo"}, nsmap={"a": NS["a"], "r": NS["r"]})
        ext = add(add(options, "p:extLst"), "p:ext", uri="{DAA4B4D4-6D71-4841-9C94-3DE7FCFB9230}")
        ET.SubElement(ext, tag("p14:media"), {tag("r:embed"): "rIdMedia"}, nsmap={"p14": NS["p14"], "r": NS["r"]})
        target = f"../media/{video.name}"
        add(relationships, "rels:Relationship", Id="rIdVideo", Type=NS["r"] + "/video", Target=target)
        add(
            relationships,
            "rels:Relationship",
            Id="rIdMedia",
            Type="http://schemas.microsoft.com/office/2007/relationships/media",
            Target=target,
        )
        parts["ppt/media/" + video.name] = video.read_bytes()
        add(types, "ct:Override", PartName="/ppt/media/" + video.name, ContentType="video/mp4")
        timing = ET.Element(tag("p:timing"))
        end = slide.find("p:extLst", NS)
        slide.insert(slide.index(end) if end is not None else len(slide), timing)
        root = add(
            add(add(timing, "p:tnLst"), "p:par"), "p:cTn", id="1", dur="indefinite", restart="never", nodeType="tmRoot"
        )
        node = add(add(add(root, "p:childTnLst"), "p:video"), "p:cMediaNode", vol="0")
        cond = add(node, "p:cTn", id="2", fill="hold", display="0")
        add(add(cond, "p:stCondLst"), "p:cond", delay="indefinite")
        add(add(node, "p:tgtEl"), "p:spTgt", spid=props.get("id"))
        parts[name] = xml(slide)
        parts[link] = xml(relationships)
    parts["[Content_Types].xml"] = xml(types)
    pack(work / "candidate.pptx", parts)


def check(stage, pages):
    parts = files(stage)
    assert sum(name.endswith(".mp4") for name in parts) == 4
    assert len([n for n in parts if n.startswith("ppt/slides/slide") and n.endswith(".xml")]) == 9
    for i, page in enumerate(pages, 1):
        slide = ET.fromstring(parts[f"ppt/slides/slide{i}.xml"])
        visible = slide.xpath("//a:t/text()", namespaces=NS)
        assert page["title"] in visible and page["subtitle"] in visible
        notes = ET.fromstring(parts[f"ppt/notesSlides/notesSlide{i}.xml"])
        (body,) = notes.xpath("//p:sp[p:nvSpPr/p:nvPr/p:ph[@type='body']]/p:txBody", namespaces=NS)
        paras = body.findall("a:p", NS)
        expected = ["Notes", *page["cues"], "", "", "Sources", *page["sources"]]
        values = ["".join(p.itertext()).strip() for p in paras]
        assert values == expected, (i, values)
        for p, copy in zip(paras, expected, strict=True):
            if copy in ("Notes", "Sources"):
                assert p.find(".//a:rPr", NS).get("b") in ("1", "true")
            elif copy:
                assert p.find(".//a:buChar", NS) is not None
        if i >= 7:
            assert [s.text for s in slide.findall(".//a:tc//a:t", NS)] == list(chain.from_iterable(page["table"]))
        if i not in range(2, 6):
            continue
        rels = ET.fromstring(parts[f"ppt/slides/_rels/slide{i}.xml.rels"])
        targets = {
            el.get("Id"): posixpath.normpath(posixpath.join("ppt/slides", el.get("Target"))).lstrip("/") for el in rels
        }
        fallback, pic = slide.findall(".//p:pic", NS)
        assert fallback.find(".//a:blip", NS).get(tag("r:embed")) == pic.find(".//a:blip", NS).get(tag("r:embed"))
        assert all(
            fallback.find(f".//a:xfrm/a:{key}", NS).attrib == pic.find(f".//a:xfrm/a:{key}", NS).attrib
            for key in ("off", "ext")
        )
        assert fallback.find(".//a:hlinkClick", NS) is None
        assert pic.find(".//a:hlinkClick", NS).get("action") == "ppaction://media"
        assert pic.find(".//p:cNvPr", NS).get("id") == slide.find(".//p:video//p:spTgt", NS).get("spid")
        for name, attr, poster in [
            ("a:videoFile", "r:link", False),
            ("p14:media", "r:embed", False),
            ("a:blip", "r:embed", True),
        ]:
            key = pic.find(".//" + name, NS).get(tag(attr))
            assert parts[targets[key]] == film.path(i - 2, poster).read_bytes()
    print("Checked 9 slides and notes, 4 click targets, byte-identical movies and posters, 3 editable tables.")


def export_pdf(work, previews, env, pages):
    office = shutil.which("soffice") or RUNTIME / "bin/override/soffice"
    conf = work / "fonts.conf"
    conf.write_text(f"""<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig><dir>{film.PF.parent}</dir><dir>{film.FONTS}</dir><dir>/Library/Fonts</dir>
<cachedir>{work}/fc</cachedir></fontconfig>""")
    env = dict(env, FONTCONFIG_FILE=str(conf), TMPDIR=str(work))
    subprocess.run(
        [
            office,
            f"-env:UserInstallation={(work / 'lo').as_uri()}",
            "--headless",
            "--convert-to",
            'pdf:impress_pdf_Export:{"UseLosslessCompression":{"type":"boolean","value":"true"},"ReduceImageResolution":{"type":"boolean","value":"false"}}',
            "--outdir",
            work,
            work / "print.pptx",
        ],
        check=True,
        env=env,
    )
    pdf = work / "print.pdf"
    subprocess.run(
        ["pdftoppm", "-png", "-scale-to-x", "1920", "-scale-to-y", "1080", pdf, work / "slide"], env=env, check=True
    )
    previews.mkdir(parents=True, exist_ok=True)
    pngs = sorted(work.glob("slide-*.png"))
    assert len(pngs) == 9
    for i, png in enumerate(pngs, 1):
        with Image.open(png) as im:
            assert im.size == (1920, 1080) and im.getpixel((3, 3))[:3] == (246, 244, 239)
        shutil.copyfile(png, previews / f"slide-{i}.png")
    extracted = subprocess.check_output(["pdftotext", "-layout", pdf, "-"]).decode().split("\f")
    assert len(extracted) == len(pages) + 1
    for i, page in enumerate(pages):
        lines = [
            page["title"],
            page["subtitle"],
            page.get("hook", ""),
            *[line[1] for line in page.get("lines", [])],
            *chain.from_iterable(page.get("plan", [])),
            page.get("close", ""),
            *chain.from_iterable(page.get("table", [])),
            *page.get("highlight", [])[:-1],
        ]
        text = "".join(extracted[i].split())
        for line in lines:
            assert "".join(line.split()) in text, (i + 1, line, extracted[i])
    doc = ET.fromstring(subprocess.check_output(["pdftotext", "-bbox-layout", pdf, "-"]))
    count = 0
    for i, page in enumerate(doc.findall(".//{*}page"), 1):
        boxes = []
        for line in page.findall(".//{*}line"):
            box = tuple(float(line.get(key)) for key in ("xMin", "yMin", "xMax", "yMax"))
            a, b, c, d = box
            assert 0 < a < c < float(page.get("width")) and 0 < b < d < float(page.get("height")), (i, box)
            boxes.append(box)
        count += len(boxes)
        # Poster captions are checked in the film renderer. No editable line may
        # cross into the poster's reserved 16:9 rectangle (PDF units are points).
        if 2 <= i <= 5:
            boxes.append((12, 141.75, 660, 506.25))
        for (a, b, c, d), (x, y, u, v) in combinations(boxes, 2):
            assert min(c, u) <= max(a, x) or min(d, v) <= max(b, y), (i, a, b, c, d, x, y, u, v)
    print(f"Poppler checked {count} text lines. No overlap or clipping.")
    return pdf


def build(work, previews):
    ev.verify()
    pages = slides()
    film.deck_artwork(work)
    for i in range(4):
        film.probe(film.path(i), film.LENGTHS[i])
        shutil.copyfile(film.path(i, True), work / f"poster{i + 1}.png")
    (work / "slides.json").write_text(json.dumps(pages, ensure_ascii=False))
    skill = os.environ.get("PRESENTATIONS_HOME") or str(max(SKILLS.glob("*/skills/presentations")))
    env = dict(
        os.environ,
        PRESENTATIONS_HOME=skill,
        RUNTIME_NODE_MODULES=str(RUNTIME / "node/node_modules"),
        RUNTIME_PYTHON=str(RUNTIME / "python/bin/python"),
        PYTHONDONTWRITEBYTECODE="1",
    )
    (work / "node_modules").symlink_to(env["RUNTIME_NODE_MODULES"], target_is_directory=True)
    shutil.copyfile(ROOT / "layout.mjs", work / "layout.mjs")
    node = RUNTIME / "node/bin/node"
    subprocess.run([node, "--check", "layout.mjs"], cwd=work, env=env, check=True)
    subprocess.run([node, "layout.mjs"], cwd=work, env=env, check=True)
    embed(work)
    subprocess.run([node, "layout.mjs", "finalize"], cwd=work, env=env, check=True)
    final = work / "out/deck.pptx"
    check(final, pages)
    if previews:
        pdf = export_pdf(work, previews, env, pages)
        shutil.copyfile(pdf, FILE.with_suffix(".pdf"))
        print("PDF and 9 full-HD images verified.")
    shutil.copyfile(final, FILE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--previews", type=Path, default=film.VERIFY)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="diffgolf-deck-") as tmp:
        build(Path(tmp).resolve(), args.previews if args.pdf else None)


if __name__ == "__main__":
    main()
