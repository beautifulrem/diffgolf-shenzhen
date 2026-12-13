// Diffgolf Flagship Whitepaper & Shenzhen Track 1 Official Proposal
// Typeset in Typst 0.15 — Precision Paper & Caliper Unified Brand System
// Story-First Illustrated Design inspired by Bitcoin, Ethereum, Bittensor, Solana & Ridges AI

// =========================================================================
// UNIFIED BRAND DESIGN TOKENS (Aligned across PDF / MVP / Deck / Video)
// =========================================================================
#let ink = rgb("#121417")
#let ink_sec = rgb("#494E57")
#let ink_muted = rgb("#787D86")
#let brand = rgb("#0B6B52")
#let brand_bg = rgb("#E8F3EF")
#let brand_border = rgb("#A5D5C6")
#let paper = rgb("#F6F4EF")
#let tint = rgb("#ECE9E1")
#let rule_subtle = rgb("#DDD9CE")
#let rule_strong = rgb("#B8B3A6")
#let danger = rgb("#C83226")
#let danger_bg = rgb("#FCECEB")
#let ochre = rgb("#A65E0A")
#let ochre_bg = rgb("#FDF5E6")
#let ochre_border = rgb("#EBD09D")
#let obsidian = rgb("#14171C")

// Caliper Mark (24x24 geometric brand emblem: shrinking byte bars + Veridian caliper line)
#let caliper_mark(scale: 1.0) = box(
  width: 13pt * scale,
  height: 10pt * scale,
  baseline: 1.5pt * scale,
)[
  #place(top + left, dy: 0.4pt * scale)[#rect(width: 9.2pt * scale, height: 1.9pt * scale, fill: ink, radius: 0.4pt)]
  #place(top + left, dy: 3.9pt * scale)[#rect(width: 6.8pt * scale, height: 1.9pt * scale, fill: ink_sec, radius: 0.4pt)]
  #place(top + left, dy: 7.4pt * scale)[#rect(width: 4.4pt * scale, height: 1.9pt * scale, fill: ink_muted, radius: 0.4pt)]
  #place(top + right, dx: -0.4pt * scale, dy: 0pt)[#rect(width: 1.9pt * scale, height: 9.8pt * scale, fill: brand, radius: 0.5pt)]
]

#set document(
  title: "Diffgolf：跨行业通用无损增量压缩与自适应算法发现子网",
  author: "Diffgolf (Beautifulremi)",
)

#set page(
  paper: "a4",
  margin: (top: 1.85cm, bottom: 1.85cm, left: 1.95cm, right: 1.95cm),
  header: context {
    if counter(page).get().first() > 1 [
      #set text(size: 7.8pt, fill: ink_muted, font: ("PingFang SC", "New Computer Modern"))
      #grid(
        columns: (1fr, auto),
        align(left)[#caliper_mark(scale: 0.72) #h(4pt) Diffgolf Whitepaper · Bittensor Track 1 Proposal],
        align(right)[2026 深圳 Proof of Intelligence AI Ideathon],
      )
      #v(-4pt)
      #line(length: 100%, stroke: 0.45pt + rule_subtle)
    ]
  },
  footer: context {
    set text(size: 7.8pt, fill: ink_muted, font: ("New Computer Modern", "PingFang SC"))
    line(length: 100%, stroke: 0.45pt + rule_subtle)
    v(-3pt)
    grid(
      columns: (1fr, auto),
      align(left)[Diffgolf · 让全世界的开发者与 AI 竞速发现通用无损压缩元方法],
      align(right)[第 #counter(page).display() 页 / 共 #counter(page).final().first() 页],
    )
  },
)

#set text(
  font: ("PingFang SC", "New Computer Modern", "Songti SC"),
  size: 9.4pt,
  fill: ink,
  lang: "zh",
)
#set par(justify: true, leading: 0.68em, spacing: 0.72em)
#set heading(numbering: "1.1")
#set math.equation(numbering: "(1)", number-align: right + horizon)
#show math.equation: set text(font: ("New Computer Modern Math", "New Computer Modern", "Songti SC"), size: 9.6pt)

#show heading.where(level: 1): it => {
  v(1.0em, weak: true)
  block(breakable: false, sticky: true)[
    #set text(font: ("PingFang SC", "New Computer Modern"), size: 12.2pt, weight: "bold", fill: ink)
    #if it.numbering != none {
      text(fill: brand, font: ("JetBrainsMono NFM", "PingFang SC"))[#counter(heading).display(it.numbering).]
      h(5pt)
    }
    #it.body
    #v(-4.5pt)
    #line(length: 100%, stroke: 0.85pt + ink)
    #v(2pt)
  ]
}

#show heading.where(level: 2): it => {
  v(0.78em, weak: true)
  block(breakable: false, sticky: true)[
    #set text(font: ("PingFang SC", "New Computer Modern"), size: 10.2pt, weight: "bold", fill: ink)
    #if it.numbering != none {
      text(fill: brand, font: ("JetBrainsMono NFM", "PingFang SC"))[#counter(heading).display(it.numbering)]
      h(5.5pt)
    }
    #it.body
  ]
}

#show raw.where(block: false): it => box(
  fill: paper,
  inset: (x: 3pt, y: 1pt),
  outset: (y: 1pt),
  radius: 2pt,
  text(font: ("JetBrainsMono NFM", "Menlo", "PingFang SC"), size: 8.0pt, fill: ink, it),
)

#show figure.caption: it => {
  set text(size: 8.2pt, fill: ink_sec)
  set par(leading: 0.56em)
  it
}

// Helper: Editorial Illustration Frame (Warm archival paper plate with crisp hairline border + structured legend)
#let illus_plate(img_path, width: 100%, legend: none) = block(
  width: 100%,
  fill: paper,
  stroke: 0.7pt + rule_strong,
  radius: 3pt,
  clip: true,
  breakable: false,
)[
  #align(center)[#image(img_path, width: width)]
  #if legend != none [
    #line(length: 100%, stroke: 0.5pt + rule_subtle)
    #block(width: 100%, fill: white, inset: (x: 9pt, y: 6.5pt))[
      #align(left)[#legend]
    ]
  ]
]

// Helper: Callout Box (Veridian / Ochre / Paper)
#let callout_box(kind, title, accent, bg, border_c, body) = block(
  width: 100%,
  fill: bg,
  stroke: (left: 2.4pt + accent, top: 0.45pt + border_c, right: 0.45pt + border_c, bottom: 0.45pt + border_c),
  inset: (x: 10pt, y: 7pt),
  radius: (right: 2.5pt),
  breakable: false,
)[
  #text(font: ("PingFang SC", "New Computer Modern"), weight: "bold", size: 9.2pt, fill: accent)[#kind · #title]
  #v(2pt)
  #set text(size: 8.95pt, fill: ink)
  #body
]

// Helper: 3-column mini metric strip
#let metric_card(num, label, note, accent: brand) = block(
  width: 100%,
  fill: paper,
  stroke: 0.55pt + rule_subtle,
  inset: (x: 8pt, y: 6.5pt),
  radius: 2.5pt,
)[
  #text(font: ("JetBrainsMono NFM", "Menlo", "PingFang SC"), size: 13pt, weight: "bold", fill: accent)[#num]
  #v(1pt)
  #text(size: 8.1pt, weight: "bold", fill: ink)[#label]
  #v(0.5pt)
  #text(size: 7.4pt, fill: ink_sec)[#note]
]

// Booktabs-style academic table with repeating header & non-splitting rows
#let academic_table(columns, aligns, headers, rows) = {
  set text(size: 8.2pt, fill: ink)
  set par(justify: false, leading: 0.56em)
  show table.cell: set block(breakable: false)
  show raw.where(block: false): it => box(
    fill: paper,
    inset: (x: 2.2pt, y: 0.7pt),
    radius: 2pt,
    text(font: ("JetBrainsMono NFM", "Menlo", "PingFang SC"), size: 7.3pt, fill: ink, it),
  )
  table(
    columns: columns,
    align: aligns,
    inset: (x: 5.5pt, y: 3.8pt),
    stroke: (x, y) => (
      top: if y == 0 { 1.1pt + ink } else { none },
      bottom: if y == 0 { 0.65pt + ink_sec } else if y == rows.len() { 1.1pt + ink } else { 0.35pt + rule_subtle },
    ),
    fill: (_, y) => if y == 0 { paper } else { none },
    table.header(
      repeat: true,
      ..headers.map(h => text(font: ("PingFang SC", "New Computer Modern"), weight: "bold", fill: ink, h)),
    ),
    ..rows.flatten(),
  )
}

// =========================================================================
// PAGE 1: COVER STORY, EXECUTIVE SUMMARY & HERO EDITORIAL ILLUSTRATION
// =========================================================================
#align(center)[
  #caliper_mark(scale: 1.05) #h(6pt)
  #text(font: ("PingFang SC", "New Computer Modern"), size: 8.2pt, fill: brand, weight: "bold", tracking: 1.1pt)[
    2026 深圳 PROOF OF INTELLIGENCE AI IDEATHON · TRACK 1: BUILD A SUBNET
  ]
  #v(5pt)
  #text(font: ("PingFang SC", "New Computer Modern"), size: 18pt, weight: "bold", fill: ink)[
    Diffgolf：打破行业孤岛的通用无损增量压缩子网
  ]
  #v(3.5pt)
  #text(font: ("New Computer Modern", "Songti SC"), size: 9.8pt, style: "italic", fill: ink_sec)[
    A Universal Lossless Delta Compression Meta-Method Market with Adaptive TAO Demand Steering
  ]
  #v(6pt)
  #text(font: ("PingFang SC", "New Computer Modern"), size: 8.6pt, weight: "bold", fill: ink)[
    团队：Diffgolf · 成员：Beautifulremi　|　#text(font: ("JetBrainsMono NFM", "Menlo"), size: 7.9pt, weight: "regular", fill: ink_sec)[github.com/beautifulrem/diffgolf-shenzhen]　|　2026 年 12 月 13 日 · 深圳
  ]
]

#v(6pt)

// Executive Summary Box — Readable in 30 seconds by a complete beginner!
#block(
  width: 100%,
  fill: paper,
  stroke: (top: 1.3pt + ink, bottom: 0.8pt + rule_strong),
  inset: (x: 11pt, y: 8.5pt),
)[
  #text(size: 9.4pt, weight: "bold", fill: brand)[一分钟读懂 Diffgolf（Executive Summary）]
  #v(3pt)
  #set text(size: 8.95pt)
  #set par(leading: 0.65em, spacing: 0.45em)
  今天，*智能汽车的蜂窝 OTA 升级、物联网设备固件推送、开源模型托管平台的全球节点同步，以及 OpenAI 等闭源大模型厂商在“基模”与无数“后训练版本”之间的内部流转*，都在为一个共同问题支付巨额流量与存储账单——如何把一个旧版本文件，以*最小补丁体积*、且*100% 逐字节原样无损（bit-exact）*地升级到新版本？

  现实中的困境是：每个行业只顾打磨自己领域的小工具（车厂只看车机包，模型平台只看权重），彼此隔绝，几乎没有一家企业有动力去攻克跨行业的*通用无损增量压缩“元方法”*。*Diffgolf* 利用 Bittensor 去中心化激励网络打破这一僵局：
  - *汇聚全球大脑做通用底座*：全球开发者与 AI Agent 免费提交开源压缩算法，在未来的真实更新数据上同台盲测，谁打破历史最小体积纪录且 100% 逐字节无损还原，谁就自动分红。
  - *TAO 质押自适应“调题偏向”*：在通用底座之上，任何高付费意愿行业只要质押 TAO 支持对应方向，就能提高下一轮考题中本行业题目的占比（专项封顶 30%，通用底座永久锁死 70%），把全球矿工的注意力自然导向该领域，让通用元方法长出行业专长。
  - *已经跑通真代码与实链*：已在真实开源大模型（`SmolLM2-135M Base→SFT`）上复现较工业基线再省 `8.10%`，并在官方 Subtensor Localnet（`spec_version=502`）跑通双套 30 笔真实链上交易与零误差双机制结算。
]

#v(6pt)

// FIGURE 1: Hero Editorial Illustration (Silos -> Universal Caliper Engine)
#figure(
  illus_plate(
    "figures/illus_silos_hero.jpg",
    width: 97%,
    legend: grid(
      columns: (1fr, 1fr, 1fr),
      gutter: 8pt,
      [
        #text(size: 8.0pt, weight: "bold", fill: ink)[① 车载 OTA 与物联网终端] \
        #text(size: 7.45pt, fill: ink_sec)[强依赖昂贵蜂窝流量推送系统与软件包更新，多省 1 MB 就是真金白银与更低断网风险。]
      ],
      [
        #text(size: 8.0pt, weight: "bold", fill: ink)[② 开源模型托管服务商] \
        #text(size: 7.45pt, fill: ink_sec)[单模型动辄数十至数百 GB，无痕增量压缩能同时大幅削减全球带宽与 PB 级存储账单。]
      ],
      [
        #text(size: 8.0pt, weight: "bold", fill: brand)[③ 闭源前沿大模型后训练] \
        #text(size: 7.45pt, fill: ink_sec)[如 OpenAI 级巨型模型，基模与 SFT/RL/推理检查点间应用无损差分，收益呈量级放大。]
      ],
    ),
  ),
  caption: [从三大高付费意愿行业的“各自造轮子”，走向 Diffgolf 游标卡尺所代表的开放、跨领域通用无损增量压缩引擎。],
)

#v(3pt)
#grid(
  columns: (1fr, 1fr, 1fr),
  gutter: 8pt,
  metric_card("+8.10%", "真实大模型全文件再省", "SmolLM2 Base→SFT 较 BitX 降 12.39 MB · 解码 289.5 MB/s"),
  metric_card("70% / ≤30%", "通用底座 + 自适应倾斜", "TAO 质押调高行业考题比例 · 拆 100 钱包 0.0000% 偏差"),
  metric_card("0.0000%", "双套 30 笔实链对账误差", "Localnet v502 实测单轨与 90/10 双机制 · 改 1 bit 归零"),
)

// =========================================================================
// SECTION 1: THE STORY — WHY SILOED INDUSTRIES NEED A UNIVERSAL META-METHOD
// =========================================================================
#pagebreak()
= 为什么各行各业都在寻找“无痕增量压缩”？

想象一下每天在全球互联网与数据中心里悄悄发生的海量搬运：一辆智能电动车夜间通过 4G/5G 蜂窝网络拉取 800 MB 的车机系统补丁；一家开源模型托管平台每天向全球 GPU 集群分发数千个衍生大模型；一家像 OpenAI 这样的前沿闭源大模型实验室，在同一个巨型基模（Base Model）之上不断微调出成百上千个 SFT、强化学习（RL）与安全对齐检查点。

这些看似毫不相干的行业，其实被同一个刚性痛点卡住了脖子——*无痕增量压缩（Bit-Exact Lossless Delta Compression）*。所谓“无痕”，是指接收端拿到旧版本文件和小巧的增量补丁后，解压还原出的新文件必须与原版*每一个比特完全一致（SHA-256 指纹零偏差）*：车载固件错 1 bit 就可能刷机变砖，AI 权重错 1 bit 就无法通过合规审计与确定性复现。因此，常见的“有损量化（如 FP8）”或“只存 LoRA 旁路”在许多核心交付与归档场景里都无法替代无损压缩。

== 三大高商业价值场景与传统方案的失灵

- *车载系统与物联网（Connected Cars & IoT）*：设备分散在移动蜂窝网络边缘，按流量计费极高（边缘蜂窝出网可达 `$0.03/MB` 即 `$30/GB`），且车机与工业网关常面临弱网中断。补丁每缩小一截，直接降低车企每台车的终身流量成本并提升 OTA 成功率。
- *开源模型托管与推理平台（如类 Hugging Face）*：根据 NSDI ’26 *ZipLLM* 统计，社区已沉淀超过 3,048 个全参数微调模型 [9]。托管平台既要为全球节点下载支付天价出网流量，又要为成千上万个近似模型副本支付 PB 级存储费——无痕增量压缩是少数能*“同时省流量 + 省硬盘”*的底层杠杆。
- *闭源前沿大模型厂商（如 OpenAI 类实验室）*：前沿模型体量远超开源小模型，且研发过程中会从同一基模衍生出密集的后训练分支（多阶段 SFT、长思维链 RL、多语种专精与每日安全回滚点）。如果基模与后训练版本之间能实现高速无痕差分，单是内部集群存储与跨机房同步就能省下极可观的基础设施预算。

然而，传统的“按块去重”在全参数模型更新面前几乎完全失效。例如主流的 64 KiB 内容定义分块去重（CDC），只要每个 64 KiB 数据块里有一个浮点权重被梯度微调了一点点，整块指纹就彻底改变。我们在 3 对真实开源 Apache-2.0 `EleutherAI/pythia` 检查点（合计 `117.29 MB`）上实测固定 64 KiB 分块去重，命中率竟然是 *`0 / 1,791`（0.00%）*——增量去重彻底退化成“全量重传”。

== 行业孤岛 vs. 通用压缩“元方法”

既然需求如此迫切，为什么今天还没有一套统治全行业的通用无损增量压缩引擎？答案不是技术上不可能，而是*商业分工形成了天然孤岛*：浏览器团队绝不会花精力研究大模型 BF16 权重的浮点差分，大模型实验室也不会去打磨 Debian 或车机固件的嵌套容器对齐。每家公司只修补自己眼前那块自留地，算法一旦跨出行业边界就无人维护。

但从信息论和工程结构来看，*无损增量压缩底层存在一套跨行业相通的“元方法（Meta-Method）”*（见图 2）。不管面对的是车机镜像、Python 软件包还是千亿参数大模型，极致无损差分都由四步通用原语组合而成：① *结构对齐*（找准旧版与新版的对应块或张量）、② *表示变换*（如字节平面转置或有序浮点整数化，把“微小变动”对齐到一起）、③ *残差折叠*（用 XOR 或 ZigZag 模差把微调折叠成大片零和小整数）、④ *高速熵编码与指纹验身*。

#figure(
  image("figures/fig0_meta_method_pipeline.svg", width: 98%),
  caption: [Diffgolf 的核心技术洞察：表面形态完全不同的四大行业文件，在底层高度复用同一套四级通用增量压缩原语；单家企业无法跨越分工孤岛，而开放算法网络可以把各行业智慧沉淀为持续进化的通用元方法。],
)

真实数据印证了这套元方法的巨大空间。在开源 Apache-2.0 `SmolLM2-135M Base→SFT`（`269.06 MB` 全文件）实测中（图 3），通用 `zstd -3` 仅压到 `210.4 MB`，单文件字节平面优化（ZipNN 类）压到 `192.2 MB`，工业逐张量异或差分（`bitx_xor_bp`）压到 `153.1 MB`；而换用与 2026-10 论文 *ULPack* [8] 同谱系的有序浮点 ZigZag 模差（`ulp_zigzag_bp`）后，交付体积进一步骤降至 *`140.7 MB`*——在工业强基线之上再净省 *`+8.10%`（12.39 MB）*，单核解码速度高达 *`289.5 MB/s`*，即便冷端设备需要随包自带独立解码器（估算 `+200 KiB`），也仅占交付体积的 *`0.15%`*。在 3 对 `pythia` F16 检查点上，该方法同样稳定再省 `+2.79%` 至 `+4.32%`。

#figure(
  image("figures/fig1_smollm2_bars.svg", width: 88%),
  caption: [真实 Apache-2.0 `SmolLM2-135M Base→SFT`（269.06 MB）逐字节无损全文件实测对比。Diffgolf 直接把 `ulp_zigzag_bp` 等已知最强公开方案纳入公共起跑线，悬赏全球开发者与 AI Agent 持续打破新纪录。],
)

// =========================================================================
// SECTION 2: HOW THE 4 ROLES INTERACT (BEGINNER-FRIENDLY ECOSYSTEM STORY)
// =========================================================================
#pagebreak()
= 四个角色如何运转？零基础一图看懂激励闭环

如果你此前并不熟悉 Bittensor，也没关系——可以把 Diffgolf 想象成一场*永不落幕、绝对公正的全球压缩算法奥林匹克*。与传统只评一次、赛后代码就落灰的编程比赛不同，Bittensor 子网把“出题、答题、验卷、发奖金”四件事拆分给四个互相制衡的角色（见图 4），靠真金白银的链上协议全自动运转。

#figure(
  illus_plate(
    "figures/illus_roles_ecosystem.jpg",
    width: 96%,
    legend: grid(
      columns: (1fr, 1fr),
      gutter: 8pt,
      row-gutter: 6pt,
      [
        #text(size: 8.0pt, weight: "bold", fill: ochre)[① 行业需求方（车企 / 模型平台 / AI 实验室）] \
        #text(size: 7.45pt, fill: ink_sec)[通过质押 TAO 表达“我最需要哪类文件的压缩突破”，合法调高下一轮该领域考题占比（有硬上限，不能垄断全网）。]
      ],
      [
        #text(size: 8.0pt, weight: "bold", fill: ink)[② 矿工（人类压缩工程师 + AI Agent）] \
        #text(size: 7.45pt, fill: ink_sec)[不必 24 小时养昂贵服务器，只需免费开源提交可复用的压缩/解压代码蓝图；算法越通用、越快、压得越小，收益越高。]
      ],
      [
        #text(size: 8.0pt, weight: "bold", fill: brand)[③ 验证者（戴放大镜的独立裁判）] \
        #text(size: 7.45pt, fill: ink_sec)[在矿工代码封存后，才从真实世界抽取全新发布的数据做盲测；用 SHA-256 指纹验身，哪怕篡改 1 bit 瞬间红牌清零。]
      ],
      [
        #text(size: 8.0pt, weight: "bold", fill: brand)[④ Bittensor 奖池天平（Yuma 自动分红）] \
        #text(size: 7.45pt, fill: ink_sec)[汇总所有诚实裁判的打分，只奖励“真打破历史最小纪录”的增量贡献。老冠军躺平会被新人稀释，照抄代码严格拿 0%。]
      ],
    ),
  ),
  caption: [Diffgolf 四大角色闭环交互图：行业需求方用质押拉动出题方向，人类与 AI 矿工提交开源算法，独立验证者用未来数据逐比特验身，Bittensor 奖池天平只按真实净进步自动发奖。],
)

== 三条铁律：为什么刷榜、抄袭和造假在这里行不通？

开放竞赛最怕三件事：*提前泄题背答案、偷偷删数据造假、抄老冠军的代码蹭分红*。借鉴比特币白皮书“用确定性密码学取代人工信任”的思路 [1] 与 Bittensor 头部算法子网 Ridges AI / Affine 的实践 [6]，Diffgolf 用三条极其直观的铁律堵死了所有漏洞：

+ *铁律一：先封代码、再等未来发新版（杜绝“背答案”）*。矿工提交的代码包在截止时刻即刻冻结指纹；验证者接下来才观察*未来四个 10 日窗口*里开源社区或模型仓库新发布的真实软件与权重版本，按链上最终确认区块的随机哈希公开抽题（每科 24 个独立上游家族，含 8 个从未见过的首见家族）。因为交卷时考题在地球上还不存在，任何人都无法提前针对考题作弊。
+ *铁律二：100% 逐字节原样还原，改 1 bit 当场归零（杜绝“偷工减料”）*。验证者把补丁扔进断网沙盒里独立解压，将还原出的文件和真新版本逐位比对 `SHA-256` 哈希。哪怕文件长度一模一样、仅仅翻转了 1 个比特，整科得分也立刻归零（`0.00%`）。同时必须满足解压速度门槛（演示筛选 `≥ 80 MB/s`，生产目标 `≥ 500 MB/s–1 GB/s`），绝不赛出“压得小但慢得没法部署”的玩具算法。
+ *铁律三：连续两轮破纪录才分红，照抄老冠军严格拿 0%（杜绝“碰运气与白嫖”）*。新算法必须在前后两轮完全独立的未来考题上都稳定省下字节（取两轮中的较差值），才能打破历史纪录并从老冠军手里分走对应比例的奖池。如果只是把老冠军的开源代码改个名字重交，净进步 $d = 0$，新增收益严格为 *`0.0000%`*；如果第一轮运气好压低了 12%，第二轮退化回 8%，系统只认 8%，无法撼动 10% 的老冠军。

== 给技术评审的精确数学规格（`S7 + M12 + M3`）

在直观故事背后，每一条铁律都对应严密、可 100% 离线复算的数学公式（完整冻结实证见研究归档 N2 [10]）：

- *完整交付成本（算清每一字节账单）*：对任意测试题 $i$，总成本包含 `137 B` 固定协议路由头 $H_"route"$、压缩载荷 $|P_i|$、相对公共基线的新增解码器体积 $|D_i^"extra"|$（预装模式为 0，冷端模式计入完整自含开销）及其他必要依赖 $|E_i|$：
$ C_i = H_"route" + |P_i| + |D_i^"extra"| + |E_i| . $ <eq-cost>
- *`S7` 准入硬门 + `M12` 去峰双轮取小*：候选算法必须 24 题全部 100% SHA-256 精确还原，且至少 `21/24` 个独立家族相对外部强基线 $A$ 各省 `≥ 0.5%`（每 6 题窗至少 4/6 命中、首见家族至少 6/8 命中）。每个 6 题窗去掉最侥幸的那 1 题后求平均节省率 $overline(s)_w^"trim"$，单轮得分取最弱窗与全科总字节净省率的较小值，并取相邻两轮独立盲测的较小值：
$ S_t (p) = max(0, thin min(min_(w=1..4) overline(s)_w^"trim", thin 1 - frac(sum_(i=1)^24 C_i, sum_(i=1)^24 A_i))), quad D(p) = min(S_(t-1) (p), thin S_t (p)) . $ <eq-m12>
- *`M3` 跨届指数分红（$gamma = 64$）*：从初始前沿 $b_0 = 1$ 出发，每当新算法把相对体积纪录从 $b$ 压低到 $b' = 1 - D(p) < b$，可分配预算比例 $V(b)$、老份额保留系数 $r$ 与新纪录净得份额 $Delta w$ 严格定义为：
$ V(b) = min(1, thin frac(1 - b, 0.05)), quad r = (frac(b', b))^64, quad Delta w = V(b') - r thin V(b) . $ <eq-m3>

#callout_box("一笔账看懂激励有多诱人", "经典解析算例（90,000 B → 89,150 B）", brand, brand_bg, brand_border)[
  假设公共基线 $A$ 需要传 `100,000 B`，老冠军已经压到 `90,000 B`（$b = 0.90$，奖池已满 $V(b) = 1$）。如果一位新人（或 AI Agent）提交了新算法，在连续两轮未来真数据上稳定压到 `89,150 B`（只比老冠军再多省 *`0.9444%`*），旧份额会按 $r = (89150/90000)^64 = 0.544811$ 衰减，这位新人立刻拿走该科建议份额的 *$Delta w = bold(45.5189%)$*（若全网双科均分且另一科仍归原作者，则全域建议份额为 *`22.7595%`*）。既不让老冠军永远躺赢，又保证真正推进技术前沿的新作者能获得丰厚回报；而抄袭复现者的新增份额严格为 *`0.0000%`*。
]

// =========================================================================
// SECTION 3: ADAPTIVE TAO STEERING — HOW INDUSTRIES TILT THE BENCHMARK MIX
// =========================================================================
= 自适应出题偏向：质押 TAO 如何让通用算法为你进化？

前面我们解决了“怎么让全球开发者一起打磨通用无损压缩元方法”。但紧接着有一个极现实的商业问题：*假设一家开源模型托管平台，或者一家智能汽车大厂，眼下最急需针对“大模型权重”或“车机 OTA 镜像”的无损差分突破，它如何引导 Diffgolf 网络把更多研发火力倾斜到自己关心的方向，同时又不把整个网络变成某一家大厂的私有外包？*

Diffgolf 给出的答案是*有上限多领域方向调节（Capped Adaptive Demand Steering）*——用一枚带有物理限位销的精密齿轮，把“通用底座保护”和“商业需求导向”精准统一起来（见图 5）。

#figure(
  illus_plate(
    "figures/illus_adaptive_steering.jpg",
    width: 96%,
    legend: grid(
      columns: (1fr, 1fr, 1fr),
      gutter: 8pt,
      [
        #text(size: 8.0pt, weight: "bold", fill: ochre)[① 行业投入质押转动旋钮] \
        #text(size: 7.45pt, fill: ink_sec)[车企、模型托管商或 AI 实验室质押 TAO 支持目标赛道；旋钮自带物理限位销，单域绝不可越界垄断。]
      ],
      [
        #text(size: 8.0pt, weight: "bold", fill: ink)[② 70% 锁死通用 · ≤30% 可调] \
        #text(size: 7.45pt, fill: ink_sec)[中央大齿轮的 70% 底座用挂锁永久封存给跨领域通用探索，仅余最多 30% 绿区随行业质押平滑倾斜。]
      ],
      [
        #text(size: 8.0pt, weight: "bold", fill: brand)[③ 出题比例改变 → 矿工自发转向] \
        #text(size: 7.45pt, fill: ink_sec)[下届盲测中该行业考题卡片增多，矿工与 AI Agent 为了多拿奖，自然把通用元方法向该领域深度特化。]
      ],
    ),
  ),
  caption: [TAO 自适应出题倾斜机制示意图：企业通过质押 TAO 提高下一届盲测中目标领域考题的占比，间接引导全球矿工将通用无损压缩元方法向该行业偏向，同时由 70% 通用挂锁与 30% 硬上限防止大户绑架。],
)

== 四条防绑架护栏：为什么大户砸再多钱也买断不了网络？

在核验 Bittensor `subtensor@91ecc5cc` 源码后，我们将方向调节设为验证者共同执行的透明确定性规则，并设下四道防线：

- *70% 通用探索地板永久锁死*：默认基础盘覆盖 `deb 25%` + `wheel 25%` + `ai_weights 10%` + `general_transfer 10%`，无论外部资本如何涌入，全网至少 70% 的考题与激励永远留给跨行业通用压缩元方法；专项总池硬封顶 *$c_"tot" = 30%$*，单个领域专项硬封顶 *$c_"dom" = 20%$*（因此单一行业最高占比不超过 `10% + 20% = 30%`）。
- *先汇总、再设上限：拆 100 个钱包也占不到一丝便宜*：验证者读取过去 $L$ 个已最终确认历史块快照的质押均值（防闪电借币刷票）与冷钥偏好向量 $alpha_(u,d)$（$sum_d alpha_(u,d) <= 1$ 防一票多投），*先对所有钱包线性求和得到该行业总支持量 $S_d$，再套用半饱和上限函数*：
$ S_d = frac(1, L) sum_(tau=1)^L sum_(u in cal(U)_tau) E_u (tau) dot alpha_(u,d) (tau), quad r_d = c_"dom" dot frac(S_d, K + S_d) quad (K = 10","000" TAO") $ <eq-demand-agg>
$ a_d = cases(r_d \, & "若 " sum_j r_j <= c_"tot", c_"tot" dot frac(r_d, sum_j r_j) \, & "若 " sum_j r_j > c_"tot") , quad p_"gen" = b_"gen" + (c_"tot" - sum_d a_d) , quad sum_(d in cal(D)) p_d equiv 1 . $ <eq-demand-alloc>
- *每届限速 `±5 pp` + 事前冻结*：哪怕巨鲸一夜之间质押翻倍，单届出题占比最多只挪动 5 个百分点，且只对*下一届*生效，绝不在考试中途改规则；当且仅当仅 AI 域获支持时，公式精确简化为 $p_"AI" = 10% + 20% dot S_"AI" / (K + S_"AI")$（0 TAO 时 10%，10,000 TAO 时 20%，无穷大也封顶 30%，见图 6a）。
- *题源不足宁缺毋滥*：任何行业要想开考，必须具备至少 24 个独立新家族；若某域新题不够，系统直接延后开考并把预算退回通用基础盘，绝不复制旧题凑数。

#callout_box("命题 1（已在 98 项自动化测试中验证）", "拆钱包精确不变性（Split-Wallet Invariance）", brand, brand_bg, brand_border)[
  如果某个机构把手里的质押 $E_u$ 任意拆成 $m$ 个马甲钱包（即使拆成不可除尽的 $m = 9$ 或 $m = 100$ 个），由于 @eq-demand-agg 在施加非线性饱和函数*之前*已经完成了精确有理数求和，拆分前后的出题预算与探索槽严格恒等（预算偏差 *$equiv 0.000000%$*）。*诚实边界*：本性质彻底消灭“分身套利”，但允许正当大户在规则上限内将单一行业推至最高 30% 封顶（仍由 70% 底座、5 pp 限速与未来盲测共同制衡）。
]

#figure(
  image("figures/fig2_mechanism_curves.svg", width: 93%),
  caption: [两条核心经济曲线。（a）TAO 质押驱动出题倾斜但单域死守 30% 封顶、拆 100 钱包零偏差；（b）M3 破纪录指数分红曲线，实标经典算例 `45.52%` 与抄袭零收益。],
)

== 链上避坑：用“双机制空缺回拨”绕开 Bittensor `MinerBurned` 罚没陷阱

在深入审计 `RaoFoundation/subtensor@91ecc5cc` 源码并实时读取 2026-12-13 主网块 `9,711,091`（`specVersion=502`）后，我们发现了一个许多新建子网容易踩中的致命机制：在现行 dTAO 规则下，如果某轮没有赢家、验证者习惯性地把空余权重投给子网 Owner 热钥，这笔比例会被链上计入 `MinerBurned`，直接触发三次方 Hill 惩罚门控：
$ g(s) = frac(s, 1 + (theta / s)^3), quad theta approx 0.5619% . $ <eq-hill>

主网同块只读快照非常直观：*SN1 (Apex)* 因 `MinerBurned = 52.20%`，日 TAO 入池跌至 `0.718 TAO/日`；*SN13*（`70.90%`）更跌至 `0.023 TAO/日`；反观 *SN114 (SOMA)*，通过原生固定五槽配置（固定 `burn` 槽不触发 `MinerBurned = 0.00%`），同块稳定获得 `32.850 TAO/日`。

因此，Diffgolf 直接启用 Subtensor v502 原生*双机制架构（Dual Mechanisms）*：`Mechanism 0` 承载 `≥70%` 的通用探索盘，`Mechanism 1` 承载 `≤30%` 的行业自适应专项盘（按 `max_allowed_uids × 2 ≤ 256` 规约裁剪槽位），每届经 7,200 块（约 1 天）限频的 `sudo_set_mechanism_emission_split` 精确下发 `u16` 切分向量（总和恒为 `65,535`）。一旦专项赛无新赢家或新题不足 24 家，*事前直接将专项额度回拨给 `Mechanism 0` 通用盘*；若全网空档则暂停并用固定 `burn+recycle ≤ 33%` 槽托底，彻底避免因误投 Owner 热钥导致子网排放枯竭。

// =========================================================================
// SECTION 4: MINER & VALIDATOR ENGINEERING DESIGN
// =========================================================================
= 矿工与验证者的工程设计：低门槛参与、零主观裁判

优秀协议不仅要故事动人，还必须让真实开发者“零负担接入”、让裁判“廉价且无法偷懒”。参考以太坊白皮书“把状态转移接口定义得像积木一样清晰” [2] 与 2026 年头部 Bittensor 算法子网 *SN120 Affine* 的演进经验 [6]，我们将矿工与验证者的职责精简到了极致。

== 矿工设计：免 24/7 养服务器，人类与 AI Agent 同台竞速

许多传统子网要求矿工租用昂贵 GPU 集群 24 小时挂着 HTTP 接口待命，把大量擅长算法研究的独立工程师和高校团队挡在门外。Diffgolf 彻底取消了常驻推理服务器：无论是人类工程师还是自主编码的 AI Agent，只需在本地跑通 SHA-256 预检，把不可变的开源代码包（Git Commit 或 Wasm 模块）提交上链即可离场，等待未来盲测自动结算。协议清晰划分三级贡献梯度：
- *成熟公开算法移植*（如 Archive Patcher、BitX、ULPack）：直接公开纳入下一届公共起跑线 $A$，抬高全行业基准；
- *受控原语组合搜索*（如本仓库 MVP 的 12 步变换 × 编码器策略搜索）：允许参赛，但必须在未来留出集稳定净胜；
- *跨行业原创算法与自动元方法*：通过代码消融与多域迁移验证，赢取跨届持续分红。

#academic_table(
  (1.18fr, 2.32fr, 2.1fr),
  (left, left, left),
  ([矿工接口项], [协议标准规格], [安全边界与可部署性保障]),
  (
    ([免常驻开源提交], [不可变开源代码包（Git / Wasm）+ 赛道声明 + 本地预检摘要（`subnet/miner.py`）], [借鉴 SN120 Affine 单次入场烧毁纪律：本地须先通过 SHA-256 预检再上链，防止垃圾代码占槽。]),
    ([编码器标准输入/输出], [`(old_bytes, new_bytes, domain_id) → patch_bytes`（含 `137 B` 协议头）], [严格只读不透明字节流；断网沙盒禁止时钟、随机数与外挂超大预训练模型权重。]),
    ([解码器标准输入/输出], [`(old_bytes, patch_bytes) → restored_bytes`], [硬门：`len(restored) == len(new)` 且 `SHA-256` 逐位一致；1 bit 偏差整科直接归 `0.00%`。]),
    ([工业吞吐红线], [固定内存/CPU 限额；演示筛选 `decode ≥ 80 MB/s`，生产目标 `≥ 500 MB/s–1 GB/s`], [实测 `zstd -19` 编码仅约 `4 MB/s`，不设速度红线会赛出“慢到没法上线”的冠军；生产直连 `libzstd`（实测 `289.5 MB/s`）。]),
  ),
)

== 验证者设计：动态防枯竭题库、确定性加密真值与反作弊演进

- *动态全库发现，不靠死名单*：我们的赛前历史回放发现，如果只盯着固定的 260 个 npm 包白名单，半年后首见新家族会暴跌 85%。因此生产验证者直接对接全注册表自动化发现（Debian / PyPI / 经 `≥90` 天历史与 OSI 开源许可过滤的 Hugging Face 模型库，防止免费小号刷假模型投毒），并按组织与构建链去重；随机种子由 Bittensor 最终确认区块哈希决定（已实连公开测试网块 `8,649,763` 哈希 `0xb020207c...`）。
- *零主观性的加密真值 + 极低成本抓懒裁判*：呼应 *SN19 BlockMachine* 与 *SN75 Hippius* 代表的 2026 Bittensor 确定性验证浪潮，Diffgolf 的逐字节 SHA-256 校验没有任何主观打分空间。验证者通过 Subtensor 时间锁加密（CRv4）盲交权重防抄票，协议还可随时混入“仅改 1 bit”的廉价金丝雀补丁，瞬间识破不解压直接抄分的懒惰节点。本仓库交互原型已内置 `Validator A` 与 `Validator B` 双独立进程复算，确保结论可逐位核对。
- *有界历史算力与配对打分演进*：我们将历史复测档案库封顶于 Pareto 前沿 $M <= 16$，把第 20 届单验证者算力从无界库的 `14,208` 核时压缩至 `2,688` 核时（节省 *81.1%*）。针对红队模拟发现的共因噪声（`40.62%`）与互补变体攻击（`63.93%`），生产演进版直接吸收 *SN120 Affine* 的*同题配对相对在位者 $B$ 评分*（模拟已将共享波动噪声从 `50.74%–65.74%` 压至 `0.00%`）与 *SN56 Gradients* 的开源代码去重审计 [5, 6]。

// =========================================================================
// SECTION 5: BUSINESS LOGIC, LANDSCAPE & ROADMAP
// =========================================================================
= 为什么是 Bittensor？商业逻辑、生态对比与落地路线

评委常问一个尖锐的问题：*“这事直接去 Kaggle 办一场比赛、或者让大厂自研不就行了吗？为什么非要建一条 Bittensor 子网？”* 答案藏在三个对比里：① 传统竞赛（如 Kaggle，托管费约 `$100k`）是一次性静态榜单，赛后很快过拟合且代码停更；② 单个企业自研受限于自身业务边界，车厂和模型厂永远不会凑在一起研发通用元方法；③ 只有 Bittensor 子网把*跨行业持续未来盲测 + 开源代码复利积累 + TAO 自适应商业倾斜*揉成了一套永动机制（表 1）。

#figure(
  kind: table,
  caption: [Diffgolf 与 2026 主流 Bittensor 子网及传统方案的定位对比与机制借鉴。],
  academic_table(
    (1.12fr, 1.52fr, 1.62fr, 1.44fr),
    (left, left, left, left),
    ([子网 / 方案], [真实源码 / 公开事实], [任务边界与局限], [Diffgolf 的吸收与差异化]),
    (
      ([SN1 Apex [4]], [仅收 ≤32 MB ONNX 下一字节预测器，固定熵码，静态 Wiki 文本；块 `9,711,091` `MinerBurned=52.2%` → `0.718 TAO/日`], [不做版本增量、不接可执行编解码器、静态文本易饱和且陷入高烧毁陷阱], [面向未来真实软件与 AI 模型增量更新，采用双机制回拨避开高 `MinerBurned` 罚没]),
      ([SN56 Gradients [5]], [有损模型量化锦标赛（`W2A16/W3A16` + 精度损失预算）；含开源 `dedup_check.py`], [有损精度变化不可用于合规审计、车机刷写与逐字节无损分发], [死守 100% SHA-256 逐字节无损硬门；直接吸收其开源代码去重审计]),
      ([SN120 Affine [6]], [免常驻一次性代码提交 + 入场烧毁 + `2026-12-06` 配对 `is-better` SPRT 检验], [聚焦 LLM 推理蒸馏，而非数据压缩], [*核心借鉴*：离线预检提交、入场烧毁纪律与同题配对相对在位者演进]),
      ([SN64 Chutes / SN19 [7]], [用真实外部法币/API 收入驱动公开市场 Alpha 回购，契合 `Taoflow` 净流入排放模型], [Chutes 属算力租赁，无算法发现竞赛], [*商业借鉴*：Phase 2–3 将企业按净省分成导入透明 Alpha 回购，不把质押充作收入]),
      ([SN62 Ridges AI], [隔离沙盒自动化评测开源代码与 AI Agent 提交], [聚焦通用软件工程 PR 解决], [验证人类工程师与 AI Agent 同台沙盒客观评测的成熟路径]),
      ([自研 / Kaggle / 悬赏], [归属清晰、单次资金直达率高；Kaggle Featured 约 `$100k`], [单次静态赛易过拟合且赛后停更；各行业彼此孤立不建通用元方法], [先以无资金开源公测验证持续突破，成立后再以商业净省分成支撑主网]),
    ),
  ),
)

== 算清商业账单：从哪类客户切入最赚钱？

我们拒绝空喊口号，而是用公开云厂商与蜂窝资费诚实测算不同行业的支付意愿：
- *小体积普通软件包的云 CDN 边界*：在 N2 历史后两季 1,146 对桌面/系统包（`37.30 MB`）上再省 3%，普通云 CDN（`$0.03/GB`）每千台设备仅省 `$0.0336`——单靠普通软件 CDN 费撑不起独立子网；但一旦切入*高单价蜂窝车载 OTA（`$0.03/MB`）*，同样千台即省 `$33.57`，百万辆联网车规模便进入高价值区间。
- *大模型托管商与闭源前沿实验室的复合大账单*：以 AWS S3 Standard（`$0.023/GB/月`）为例，仅 50,000 份 70B BF16 检查点（每份约 `140 GB`、总计 `7 PB`），无损差分每多省 `1.51%–5%` 就能单在静态对象存储上年省 *`$2.91万–$9.66万`*；真正的商业爆发来自三重叠加——① *对象存储 + 全球出网双重账单*（HF Xet `$18/TB/月` + 跨区出网）；② *高速无损解码（`≥ 1 GB/s`）直接缩短昂贵 GPU 集群扩容冷启动等待时间*；③ *把分散在各家的底层压缩研发外包给全网开源生态*，大幅降低重复招人成本。

== 三阶段务实落地路线（绝不空转主网）

+ *Phase 1（0–3 个月 · 开源强基线公测与测试网盲测）*：公开包括 `bitx`、`ulp_zigzag` 与吞吐红线在内的全套起跑线代码，在 Bittensor 测试网运行真实盲测，用硬数据检验全球矿工与 AI Agent 能否在强基线之上持续产出 `≥ 3%` 的可部署新突破。
+ *Phase 2（3–9 个月 · 高价值客户按净省分成试点）*：选取 1–2 家模型托管平台、车联网 OTA 团队或 AI 实验室开展托管试点，按*经客户核验的实际净省成本分成*（示例试报价 10%），将部分商业现金流接入公开市场 Alpha 回购，打通 `Taoflow` 真实商业闭环。
+ *Phase 3（9–18 个月 · 生产主网与全行业元方法生态）*：当持续新突破与外部现金流足以覆盖主网注册锁仓（块 `9,711,091` 快照约 `150 TAO`）与验证成本后，正式启动生产级双机制主网，逐步扩展至车机 OTA 镜像、OCI 容器与科学浮点数据。

// =========================================================================
// SECTION 6: SYSTEM ARCHITECTURE & DUAL REAL LOCALNET PROOFS
// =========================================================================
= 系统架构与官方 Subtensor Localnet 双实链验证

为了让评委看到的不是停留在纸面上的白皮书，我们把整套设计做成了*完全可离线复算、并且已在官方 Bittensor 本地链真实出块结算的工程系统*。图 7 展示了从链下透明定题、开源提交、双节点沙盒验身到 Subtensor v502 链上结算的完整八步闭环，以及我们在本地链跑通的两套 30 笔真实交易实证。

#figure(
  image("figures/fig3_architecture_whitepaper.svg", width: 98%),
  caption: [Diffgolf 八步端到端系统架构（标明链下共识约定与链上原生权限的清晰信任边界）及官方 Subtensor Localnet v502 双套 30 笔实链验证总览。],
)

== 双套 30 笔实链验证：从单轨防作弊到异质双机制零误差对账

除实连公开 Bittensor 测试网读取最终确认块 `8,649,763`（动态创建费 `1.0 tTAO`）外，我们使用 `bittensor 11.3.11` 与 `btcli`，在官方 Rao Foundation `Subtensor Localnet`（`4.0.0-dev-91ecc5cc1ee`，`spec_version=502`）上完整跑通了*两套独立的 30 笔真实链上交易*（`subnet/e2e_localnet.py`，完整证据 JSON 公开在仓库 `docs/` 目录中），全部 98 项自动化测试 `100%` 通过（表 2）：

#figure(
  kind: table,
  caption: [Subtensor v502 链上原生权限约束与 `NetUID 2` 双套 30 笔 Localnet 实链验证记录。],
  academic_table(
    (1.12fr, 1.98fr, 2.6fr),
    (left, left, left),
    ([验证维度], [Subtensor v502 链上原生约束], [实链端到端可核验结果（NetUID 2 · Diffgolf）]),
    (
      ([身份与双机制配置], [动态注册锁仓（主网约 150 TAO；测试网实测 `1.0 tTAO`）、`max_uids × mechanisms ≤ 256`], [依次执行 `TrimSubnet(128)` → `SetMechanismCount(2)` → `SetMechanismEmissionSplit([58981, 6554])`（精确 `90% / 10%`），经 `btcli` 原样读回。]),
      ([免养机链上承诺], [`SetChannelCommitment`（单字段 `RawN ≤ 128 B` 避开大载荷解析边界）], [矿工把压缩补丁的完整 256-bit `SHA-256` 摘要与赛道承诺写入链上，经 `btcli commitments show` 在 `mechid=0` 与 `mechid=1` 双双精确读回。]),
      ([实证① 单轨 BF16 结算], [Yuma 共识独立结算 + Owner 零矿工权重防 `MinerBurned` 陷阱], [30 笔交易全部成功（`localnet_e2e_evidence.json`）：*`UID 3 (ULP) = 96.416% (3.953 α)`*、`UID 2 (BitX) = 3.583% (0.147 α)`、*1-bit 篡改 `UID 4` 与 `UID 0 Owner` 均严格 `0.000 α`*。]),
      ([实证② 异质双机制分流], [两条机制并发跑不同赛道并按 `90% / 10%` 自动汇总发放 Alpha], [30 笔交易全部成功（`localnet_dual_mech_evidence.json`）：`Mech 0 (.whl 90%) → UID 2 100%`，`Mech 1 (BF16 10%) → UID 3 96.42% / UID 2 3.58%`；链上实发 Alpha 精确对账 *`UID 2 = 3.7047 α (90.3577%)`*、*`UID 3 = 0.3953 α (9.6423%)`*（对账误差 *`0.0000%`*），篡改者与 Owner 仍为 `0.0000 α`。]),
    ),
  ),
)

#v(10pt)
#block(
  width: 100%,
  fill: obsidian,
  radius: 3.5pt,
  inset: (x: 13pt, y: 10pt),
  breakable: false,
)[
  #text(font: ("PingFang SC", "New Computer Modern"), size: 9.2pt, weight: "bold", fill: rgb("#38C19A"))[
    一分钟离线复现入口（给评委与独立研究者的本地核验命令）
  ]
  #v(5pt)
  #set text(font: ("JetBrainsMono NFM", "Menlo", "PingFang SC"), size: 7.9pt, fill: rgb("#F2F0EA"))
  #set par(leading: 0.78em, spacing: 0.42em, justify: false)
  #text(fill: rgb("#9AA1AC"))[\# 1. 复现全部 98 项核心算法、激励、双机制与拆钱包 0 误差测试（约 5 秒）] \
  uv run --offline pytest -q tests/ \
  #text(fill: rgb("#9AA1AC"))[\# 2. 启动离线交互式双验证者赛场 MVP（浏览器打开 http://127.0.0.1:8765）] \
  PORT=8765 ./run_demo.sh \
  #text(fill: rgb("#9AA1AC"))[\# 3. 查阅官方 Subtensor Localnet v502 双套 30 笔实链结算原始证据] \
  docs/localnet_e2e_evidence.json　|　docs/localnet_dual_mech_evidence.json
]

// =========================================================================
// SECTION 7: SCOPE, PRIOR ART, LIMITATIONS & REFERENCES
// =========================================================================
#pagebreak()
= 研究范围、先例归属与诚实局限性（Scope & Limitations）

我们坚持最高标准的工程与学术诚实：把“赛前沉淀的研究底座”与“本次深圳现场新增交付”清晰切分，绝不把公开开源工具或前人论文的成果冒充为本项目原创，也不回避现阶段的商业与技术边界。

#figure(
  kind: table,
  caption: [三阶段工作溯源清单（赛前研究归档与本次深圳现场交付清晰区隔）。],
  academic_table(
    (1.32fr, 2.68fr, 1.7fr),
    (left, left, left),
    ([归属阶段], [核心工作内容], [可独立核验证据]),
    (
      ([1. 赛前 N2 冻结基线], [1,641 对真实软件更新实测（968 `wheel` + 673 `deb`）、`S7 + M12 + M3` 数学规范、51 项既有研究测试、公开工具补齐与反例分析], [外部冻结归档 `SHA256SUMS` 307/307 完好、`verify.py` 全通过]),
      ([2. 赛前强化调研], [串行赛历重算、主网块 `9,711,091` 只读 RPC 审计（SN1/13/56/114）、4 对真实 Apache-2.0 `SmolLM2` / `pythia` 全文件实测与红队消融], [离线全文件实测日志与主网只读 RPC 快照]),
      ([3. 深圳现场新增交付], [有上限多领域需求引擎、离线微样例编解码与 1-bit 篡改拦截、双验证者交互 MVP、Bittensor v11 脚手架与双套 30 笔 Localnet 实链验证、98 项自动化测试、动画/演示视频与本图解白皮书], [本开源仓库源码、锁文件、`localnet_*_evidence.json`]),
    ),
  ),
)

#callout_box("诚实边界声明", "先例归属、结算口径与理性停止条件", ochre, ochre_bg, ochre_border)[
  + *公开工具与前人论文归属*：N2 后两季 1,146 对历史软件更新引入现有公开专用工具（Google Archive Patcher + `zstd`、`debdelta`）后从 `190.17 MB` 降至 `37.30 MB`（`-80.39%`），该降幅归功于公开工具；`ulp_zigzag_bp` 对应 2026-10 公开论文 *ULPack*（`arXiv:2610.14184`）[8]。两者在 Diffgolf 中均直接作为公共起跑线 $A$，不计作子网原创或矿工新增收益。
  + *当前部署与商业边界*：双套 30 笔端到端实链结算已在官方本地 `Subtensor Localnet`（`NetUID 2`, `spec_version=502`）完整跑通，并实连公开测试网读取最终块 `8,649,763`；公开 Bittensor 主网与测试网目前尚未注册付费 NetUID。文中车联网、模型托管商与前沿大模型后训练的商业测算均属典型行业账单模型与待验证商业假设，目前无已签约付费客户。
  + *协议建议权重与实收 Alpha 口径*：`45.5189%`、`22.7595%` 为验证者协议层建议权重份额；链上实收 Alpha 另受 Yuma3 质押中位裁剪、验证者分布与动态 TAO 池流动性影响。此外，链上质押本身不自带治理投票功能，需求方向调节属于验证者基于最终确认块 `AlphaV2` 状态根共同执行的链下共识约定。
  + *理性治理停止条件*：在 Phase 1 开源公测期间，如果在纳入 `bitx` 与 `ulp_zigzag` 的强基线之上，连续两季都未出现满足工业解码速度门槛的可复用净突破，项目应当诚实退回按需公开悬赏，绝不为了“发币或占坑”而长期空转维持付费主网。
]

// =========================================================================
// REFERENCES
// =========================================================================
#v(6pt)
#heading(level: 1, numbering: none)[参考文献与固定源码版本（References）]

#set text(size: 8.0pt, fill: ink)
#set par(leading: 0.56em, spacing: 0.28em, justify: false)

#enum(
  numbering: "[1]",
  tight: true,
  spacing: 0.36em,
  [S. Nakamoto. *Bitcoin: A Peer-to-Peer Electronic Cash System*. 2008. `bitcoin.org/bitcoin.pdf`],
  [V. Buterin. *Ethereum: A Next-Generation Smart Contract and Decentralized Application Platform*. 2014. `ethereum.org/en/whitepaper`],
  [Y. Rao, J. Steeves, A. Shaabana, D. Attevelt. *Bittensor: A Peer-to-Peer Intelligence Market*; A. Yakovenko. *Solana: A New Architecture for a High Performance Blockchain*. `bittensor.com/whitepaper` · `solana.com/solana-whitepaper.pdf`],
  [Opentensor / RaoFoundation. *Subtensor v502 Source Audit* (`mechanism.rs`, `emission_weights.rs`, `subnet_emissions.rs`, `stake_utils.rs`). Pinned Commit `91ecc5cc1ee9`; Mainnet Block `9,711,091` & Testnet Block `8,649,763` (`2026-12-13`).],
  [Macrocosmos. *Apex Wiki Compression Competition* (`spec.yaml`, `referee/scoring.py`, Pinned `221795da1c91`); Gradients AI. *G.O.D Miner Compression & Deduplication* (`dedup_check.py`, Pinned `aa1d06259af6`).],
  [Affine Foundation. *SN120 Affine v2 Protocol: Axon-less Submission, Intake Burn & Paired SPRT `is-better` Test*. `github.com/AffineFoundation/affine`, Dec 2026.],
  [SubConnect & FalconX Research. *State of Bittensor Taoflow Mechanics & Subnet Revenue Index (SN64 Chutes, SN19 BlockMachine, SN114 SOMA)*. 2026.],
  [*ULPack*: Ordered Floating-Point Integer Mapping & ZigZag Lossless Model Delta Compression. `arXiv:2610.14184`, Oct 2026.],
  [*ZipLLM*: Systematic Analysis of 3,048 Full-Parameter Fine-Tuned Open Models and Weight Compression. NSDI ’26.],
  [Diffgolf N2 Frozen Research Archive. *1,641 Real Software Update Pairs (`wheel`/`deb`), S7+M12+M3 Specification & Verification Suite*. 307 files SHA-256 verified untouched.],
)
