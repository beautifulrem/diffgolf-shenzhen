"""Build the editable Chinese pitch, click-to-play films, PDF and nine HD proofs.

Run after both media builders. Use --pdf for print export. All staging stays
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
DURATIONS = (12, 25, 23, 23, 38, 17, 12, 12, 14)
assert sum(DURATIONS) == 176
FACT = "docs/FACTS.md §二."
SINGLE = "docs/localnet_e2e_evidence.json"
DUAL = "docs/localnet_dual_mech_evidence.json"


def slides():
    pages = [
        {
            "title": "Diffgolf",
            "subtitle": "自适应市场的通用无损增量压缩子网",
            "hook": "Bittensor 子网随行业需求调整考题",
            "cues": ["车机和大模型更新时，设备已经有旧版。能不能只下载一个小补丁，就把新版一字不差地还原出来？"],
            "sources": [FACT + "2、4。行业场景用于说明需求。"],
        },
        {
            "title": "企业各测各的，压缩经验很难跨行业复用",
            "subtitle": "Diffgolf 用同一套规则比较不同更新，找出既能少传字节、又能完整还原的办法",
            "lines": [
                (256, "SmolLM2 全文件实测", 18, "ink", 1),
                (318, "原件 269.1 MB", 17.5, "sub", 0),
                (376, "补丁 140.7 MB", 24, "green", 1),
                (482, "比工业基线 BitX 再省", 17.5, "sub", 0),
                (558, f"+{ev.GAIN:.2%}", 48, "green", 1),
                (629, "100% 逐字节还原", 17.5, "ink", 1),
            ],
            "cues": [
                "车载和物联网设备要更新固件，托管平台要分发模型，闭源大模型后训练还会产生许多版本。各家只测自己的文件，经验很难通用。",
                "我们把不同文件放在一起比。用公开方法测小模型，补丁比 BitX 又小了百分之八点一。这就是下一轮的起点。",
            ],
            "sources": [
                FACT
                + "2。Apache-2.0 SmolLM2-135M Base 到 Instruct，BF16 全文件。原件 269,060,689 B，BitX 153,096,713 B，ULP ZigZag 140,702,329 B。",
                "ULPack（arXiv:2610.14184）已研究该差分思路。这里是公开基线对比，三类行业为拟应用场景。",
            ],
        },
        {
            "title": "先锁定代码，再用新发布的版本盲测",
            "subtitle": "验证者先用 SHA-256 比对文件指纹。还原完全一致，才比较补丁大小",
            "lines": [
                (260, "篡改 1 bit", 21, "ink", 1),
                (348, "0.00%", 46, "red", 1),
                (416, "指纹不符，得分归零", 17.5, "sub", 0),
                (512, "照抄原纪录", 21, "ink", 1),
                (587, "0%", 43, "ink", 1),
                (648, "没有新增奖励", 17.5, "sub", 0),
            ],
            "cues": [
                "先锁住代码，再等新版本发布，这样谁也不能看题改答案。看放大镜，长度没变，只翻转了一位，指纹就对不上了。",
                "复制旧方案也没奖励。若两轮都比原纪录少传八百五十字节，新人的单科建议份额就接近一半。",
            ],
            "sources": [
                FACT + "2、4。M3 手算按 1 − (89,150 / 90,000)⁶⁴ 得 45.5189%，属于科内建议份额。",
                DUAL + "，verification_log 中机制 1 的 UID 4。两个 SHA-256 指纹均已用本地切片复算。",
            ],
        },
        {
            "title": "行业支持者质押 TAO，影响下一轮出题",
            "subtitle": "质押支持模型压缩，模型题占比就会上升，提交算法的矿工也更有动力改进模型压缩",
            "lines": [
                (250, "单个领域的专项上限", 17.5, "sub", 0),
                (321, "20 个百分点", 27, "ochre", 1),
                (407, "同一笔质押", 18, "ink", 1),
                (453, "拆成 100 个钱包", 18, "ink", 1),
                (540, f"{ev.DRIFT:.4%}", 39, "green", 1),
                (613, "出题占比偏差", 17.5, "sub", 0),
            ],
            "cues": [
                "TAO 是网络里的代币。假设企业质押一万枚，支持模型更新。绿色的模型题从一成开始，每轮最多增加五个百分点，两轮后达到两成。",
                "专项合计最多占三成，通用基础至少保留七成。同一个方向先合计质押，所以拆成一百个钱包也没有额外好处。",
            ],
            "sources": [
                FACT
                + "3、4。模拟签名偏好与质押快照，无真实钱包质押。质押本身不自动产生投票权。每格示意 5 个百分点，不代表实际题目数。",
                "模型类基础占 10%，单域专项最多增加 20 个百分点。半饱和点 10,000 TAO 对应总占比 20%。",
            ],
        },
        {
            "title": "两次本地链实测，各有 30 笔交易成功",
            "subtitle": "UID 是链上编号。Yuma 按验证结果分配奖励，矿工收到的代币叫 Alpha",
            "lines": [
                (242, "BF16 单项结算", 19, "ink", 1),
                (310, f"{ev.INCENTIVES[3]:.1f}%", 43, "green", 1),
                (377, "UID 3 的 ULP 激励份额", 16, "sub", 0),
                (425, "UID 2 的 BitX 获 3.6%", 16, "sub", 0),
                (468, "篡改者和 Owner 均为 0%", 16, "sub", 0),
                (555, "离线 MVP 复验", 19, "ink", 1),
                (610, "改 1 bit，再拆分钱包", 17, "sub", 0),
            ],
            "cues": [
                "只比模型，三号拿到九成六。分开比，二号赢软件，三号赢模型。二号在模型项也得分，合计拿到百分之九十点三六。",
                "切到离线网页，选 SmolLM2，点“立即压缩并双节点验收”。看篡改者得零。切到方向调节，把同一笔资金拆成一百个钱包，题目占比没变。",
            ],
            "sources": [
                SINGLE
                + "，v502，NetUID 2，30 笔成功，区块 #249。两机制用同一 BF16 题和同一权重。UID 3 为 96.4157%，UID 2 为 3.5828%，UID 4 与 UID 0 均为零。",
                DUAL
                + "，同版本、同网号的独立运行，另 30 笔成功，区块 #252。Mech 0 软件包 90%，Mech 1 模型 10%。矿工 Alpha 实收 UID 2 为 90.36%，UID 3 为 9.64%。排除验证者分红，最大误差 0.00000001 个百分点，四位小数显示 0.0000%。",
                "两次均为 Localnet 固定样例，关闭提交揭示延迟和权重限频。网页只做离线复算。",
            ],
        },
        {
            "title": "下一步，邀请企业用真实更新包试测",
            "subtitle": "先在公开样本上比算法，再用企业自己的更新验证节省了多少传输费用",
            "plan": [
                ["开源公测", "公开代码和样本，让开发者挑战现有纪录。"],
                ["企业试点", "用实际单价核算节省额，试行按节省额分成。"],
                ["主网计划", "验证成本与收益后，再评估双机制上线。"],
            ],
            "close": "有一对新旧文件，就可以先测出补丁能缩到多小。",
            "cues": [
                "我们想和车企、模型托管平台或后训练团队一起试测。只需要一对新旧文件，就能先验证压缩效果，再按真实流量单价算账。试点分成和主网上线都还在计划中。"
            ],
            "sources": [FACT + "1、3 及 §三。尚无签约客户或商业回款，尚未在公开主网或测试网注册子网。"],
        },
        {
            "title": "小软件包能省下多少带宽费？",
            "subtitle": "累计实测 1,641 对更新。以下只看后两季的 1,146 对，接收端已有旧件和解码器",
            "table": [
                ["传输方式", "总字节数"],
                ["直接传送新版", "190,167,996 B"],
                ["使用公开专用工具", "37,300,528 B"],
            ],
            "widths": [409, 320],
            "highlight": [
                "公开工具带来的降幅",
                "80.39%",
                "对比直接下载完整新版",
                "若再省 3%，千台设备各下载全部样本，按每 GB 0.03 美元计仅省 0.0336 美元。",
                "green",
            ],
            "cues": [
                "已有工具就能让软件包少传八成。即使再省百分之三，按云端单价算，千台设备也只省几美分。这就是我们想试测大模型的原因。"
            ],
            "sources": [
                FACT
                + "1。968 对 wheel 与 673 对 deb。两季样本使用 Google Archive Patcher 加 zstd、debdelta 及原件回退，80.39% 来自这些现成工具。云端费用为假设情景。"
            ],
        },
        {
            "title": "同题比较能挡住哪些刷分手法？",
            "subtitle": "模拟中，原冠军的成绩随题目波动 3%。如果两人答的题不同，靠运气也能分走奖励",
            "table": [["其他模拟攻击", "攻击者获得的份额"], ["256 份同源试探", "40.62%"], ["4 份互补变体", "63.93%"]],
            "widths": [364, 365],
            "highlight": [
                "同题比较后随机试探的份额",
                "0.00%",
                "原先为 50.74% 至 65.74%",
                "同题比较能排除题目难度的影响，仍需检查相似代码和互补变体。",
                "green",
            ],
            "cues": [
                "冠军成绩有波动时，同题比较可以把噪声收益降到零。左边是另外两种模拟攻击，仍然能拿走奖励，后续还要查代码和变体。"
            ],
            "sources": [
                FACT
                + "4。冠军逐题波动 3% 时，未配对的噪声收益为 50.74% 至 65.74%。另两组独立模拟结果为 40.62% 和 63.93%。"
            ],
        },
        {
            "title": "模型和软件包各自适合什么压缩方法？",
            "subtitle": "把同一套压缩方法用在两份未见过的模型数据上，再单独比较两种软件包压缩方法",
            "table": [["模型切片", "比 BitX 再省"], ["SmolLM2 第 15 层", "8.09%"], ["Pythia-14m 检查点", "7.93%"]],
            "widths": [452, 277],
            "highlight": [
                "软件包按内部结构对齐后",
                "1,664 B",
                "直接差分需要 7,891 B",
                "通用元方法要能识别文件结构，再为这次更新选择合适的压缩算法。",
                "green",
            ],
            "cues": [
                "同一套配方在两种模型上都有效。换到软件包，先按内部结构对齐就能少传六千多字节。这正是跨行业竞赛要寻找的能力。谢谢。"
            ],
            "sources": [
                FACT
                + "2。第 9 步配方为 ulp_zigzag_bp 加 zlib-6。两个百分比均为切片结果。原创 MIT 软件包的两种补丁大小均不含 137 B 协议头。"
            ],
        },
    ]
    start = 0
    for i, (page, duration) in enumerate(zip(pages, DURATIONS, strict=True)):
        end = start + duration
        timing = f"{start // 60}:{start % 60:02d}–{end // 60}:{end % 60:02d}"
        if i in range(1, 5):
            timing += f"  点击左侧播放 {film.LENGTHS[i - 1]} 秒动画，边播边讲。"
        if i == 4:
            timing += " 留约 20 秒切到离线 MVP 并返回。"
        page["cues"].insert(0, timing)
        start = end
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
            "descr", ("三个行业与模型压缩实测", "盲测验收和破纪录分红", "模型题占比调整模拟", "两次本地链结算实测")[i]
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
    for i, page in enumerate(pages):
        lines = [
            page["title"],
            page["subtitle"],
            *[line[1] for line in page.get("lines", [])],
            *chain.from_iterable(page.get("table", [])),
        ]
        for line in lines:
            assert "".join(line.split()) in "".join(extracted[i].split()), (i + 1, line, extracted[i])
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
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--previews", type=Path, default=film.VERIFY)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="diffgolf-deck-") as tmp:
        build(Path(tmp).resolve(), args.previews if args.pdf else None)


if __name__ == "__main__":
    main()
