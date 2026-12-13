// Diffgolf Whitepaper & Shenzhen Track 1 Official Proposal
// Typeset in Typst 0.15 — Precision Paper & Caliper Unified Brand System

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
#let ochre = rgb("#A65E0A")
#let ochre_bg = rgb("#FDF5E6")
#let ochre_border = rgb("#EBD09D")
#let obsidian = rgb("#14171C")

// Official Diffgolf Brand Mark (vector SVG)
#let caliper_mark(scale: 1.0) = box(
  width: 13pt * scale,
  height: 13pt * scale,
  baseline: 2.2pt * scale,
)[
  #image("figures/diffgolf-mark.svg", width: 13pt * scale, height: 13pt * scale)
]

#set document(
  title: "Diffgolf：自适应市场的通用无损增量压缩子网",
  author: "Diffgolf (Beautifulremi)",
)

#set page(
  paper: "a4",
  margin: (top: 1.72cm, bottom: 1.72cm, left: 1.9cm, right: 1.9cm),
  header: context {
    if counter(page).get().first() > 1 [
      #set text(size: 7.7pt, fill: ink_muted, font: ("PingFang SC", "New Computer Modern"))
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
    set text(size: 7.7pt, fill: ink_muted, font: ("New Computer Modern", "PingFang SC"))
    line(length: 100%, stroke: 0.45pt + rule_subtle)
    v(-3pt)
    grid(
      columns: (1fr, auto),
      align(left)[Diffgolf · 通用无损增量压缩算法评测协议],
      align(right)[第 #counter(page).display() 页 / 共 #counter(page).final().first() 页],
    )
  },
)

#set text(
  font: ("PingFang SC", "New Computer Modern", "Songti SC"),
  size: 9.25pt,
  fill: ink,
  lang: "zh",
)
#set par(justify: true, leading: 0.62em, spacing: 0.58em)
#set figure(gap: 4.5pt)
#set heading(numbering: "1.1")
#set math.equation(numbering: "(1)", number-align: right + horizon)
#show math.equation: set text(font: ("New Computer Modern Math", "New Computer Modern", "Songti SC"), size: 9.45pt)

#show heading.where(level: 1): it => {
  v(0.85em, weak: true)
  block(breakable: false, sticky: true)[
    #set text(font: ("PingFang SC", "New Computer Modern"), size: 11.8pt, weight: "bold", fill: ink)
    #if it.numbering != none {
      text(fill: brand, font: ("JetBrainsMono NFM", "PingFang SC"))[#counter(heading).display(it.numbering).]
      h(5pt)
    }
    #it.body
    #v(-4.2pt)
    #line(length: 100%, stroke: 0.8pt + ink)
    #v(1.5pt)
  ]
}

#show heading.where(level: 2): it => {
  v(0.68em, weak: true)
  block(breakable: false, sticky: true)[
    #set text(font: ("PingFang SC", "New Computer Modern"), size: 10.0pt, weight: "bold", fill: ink)
    #if it.numbering != none {
      text(fill: brand, font: ("JetBrainsMono NFM", "PingFang SC"))[#counter(heading).display(it.numbering)]
      h(5pt)
    }
    #it.body
  ]
}

#show raw.where(block: false): it => box(
  fill: paper,
  inset: (x: 2.6pt, y: 0.9pt),
  outset: (y: 0.8pt),
  radius: 2pt,
  text(font: ("JetBrainsMono NFM", "Menlo", "PingFang SC"), size: 7.9pt, fill: ink, it),
)

#show figure.caption: it => {
  set text(size: 8.1pt, fill: ink_sec)
  set par(leading: 0.54em)
  it
}
#show figure.where(kind: table): set block(breakable: true)

#set footnote.entry(
  separator: line(length: 34%, stroke: 0.45pt + rule_strong),
  clearance: 5pt,
  gap: 2.5pt,
  indent: 0pt,
)
#show footnote.entry: it => {
  set text(size: 7.3pt, fill: ink_sec)
  set par(leading: 0.48em, justify: false)
  it
}

// Helper: Editorial Illustration Frame
#let illus_plate(img_path, width: 100%, legend: none) = block(
  width: 100%,
  fill: paper,
  stroke: 0.65pt + rule_strong,
  radius: 3pt,
  clip: true,
  breakable: false,
)[
  #align(center)[#image(img_path, width: width)]
  #if legend != none [
    #line(length: 100%, stroke: 0.45pt + rule_subtle)
    #block(width: 100%, fill: white, inset: (x: 8pt, y: 5pt))[
      #align(left)[#legend]
    ]
  ]
]

// Helper: Callout Box
#let callout_box(kind, title, accent, bg, border_c, body) = block(
  width: 100%,
  fill: bg,
  stroke: (left: 2.2pt + accent, top: 0.45pt + border_c, right: 0.45pt + border_c, bottom: 0.45pt + border_c),
  inset: (x: 9.5pt, y: 6pt),
  radius: (right: 2.5pt),
  breakable: false,
)[
  #text(font: ("PingFang SC", "New Computer Modern"), weight: "bold", size: 9.0pt, fill: accent)[#kind：#title]
  #v(1.5pt)
  #set text(size: 8.75pt, fill: ink)
  #body
]

// Booktabs-style academic table with repeating header & non-splitting rows
#let academic_table(columns, aligns, headers, rows) = {
  set text(size: 8.1pt, fill: ink)
  set par(justify: false, leading: 0.54em)
  show table.cell: set block(breakable: false)
  show raw.where(block: false): it => box(
    fill: paper,
    inset: (x: 2pt, y: 0.6pt),
    radius: 2pt,
    text(font: ("JetBrainsMono NFM", "Menlo", "PingFang SC"), size: 7.2pt, fill: ink, it),
  )
  table(
    columns: columns,
    align: aligns,
    inset: (x: 5pt, y: 3.3pt),
    stroke: (x, y) => (
      top: if y == 0 { 1.05pt + ink } else { none },
      bottom: if y == 0 { 0.65pt + ink_sec } else if y == rows.len() { 1.05pt + ink } else { 0.35pt + rule_subtle },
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
// PAGE 1: COVER, ABSTRACT & HERO EDITORIAL ILLUSTRATION
// =========================================================================
#align(center)[
  #image("figures/diffgolf-horizontal.svg", height: 18pt)
  #v(2pt)
  #text(font: ("PingFang SC", "New Computer Modern"), size: 7.9pt, fill: brand, weight: "bold", tracking: 1.0pt)[
    2026 深圳 PROOF OF INTELLIGENCE AI IDEATHON · TRACK 1: BUILD A SUBNET
  ]
  #v(3pt)
  #text(font: ("PingFang SC", "New Computer Modern"), size: 18.2pt, weight: "bold", fill: ink)[
    Diffgolf：自适应市场的通用无损增量压缩子网
  ]
  #v(3pt)
  #text(font: ("New Computer Modern", "Songti SC"), size: 9.6pt, style: "italic", fill: ink_sec)[
    A Universal Lossless Delta Compression Meta-Method Subnet with Adaptive Demand Steering
  ]
  #v(6pt)
  #text(font: ("PingFang SC", "New Computer Modern"), size: 8.5pt, weight: "bold", fill: ink)[
    团队：Diffgolf · 成员：Beautifulremi　|　#text(font: ("JetBrainsMono NFM", "Menlo"), size: 7.8pt, weight: "regular", fill: ink_sec)[github.com/beautifulrem/diffgolf-shenzhen]　|　2026 年 12 月 13 日 · 深圳
  ]
]

#v(6pt)

// Plain-human Abstract (Zero unexplained jargon, zero em-dashes, zero hype)
#block(
  width: 100%,
  fill: paper,
  stroke: (top: 1.25pt + ink, bottom: 0.75pt + rule_strong),
  inset: (x: 11pt, y: 8.5pt),
  breakable: false,
)[
  #text(size: 9.3pt, weight: "bold", fill: brand)[摘要（Abstract）]
  #v(3pt)
  #set text(size: 9.0pt)
  #set par(leading: 0.65em, spacing: 0.48em)
  当联网汽车通过蜂窝网络拉取远程系统更新（OTA）、物联网终端同步固件、开源模型平台向全球节点分发模型权重，或闭源大模型厂商在基础模型与各类微调版本之间内部流转时，接收端通常已经存有旧版本文件。增量压缩只传送把旧版还原为新版所需的补丁，能直接减少传输流量与存储占用，前提是还原出的文件必须与新版*逐字节完全一致（无损）*。

  现实中，不同行业通常只研发适配自身文件格式的专用压缩工具，缺少跨领域共享的盲测基准与持续激励。但信息论底层存在可跨文件类型复用的通用增量压缩“元方法”（对齐、变换、残差折叠与熵编码的组合设计）。

  *Diffgolf* 提出一套运行在 Bittensor（去中心化评测与奖励网络）上的子网协议：
  - *开放通用评测*：全球开发者与能自动写代码的 AI 智能体（子网中的“矿工”）提交开源压缩程序；独立验证者在代码提交后抽取新发布的真实数据盲测，按补丁体积、逐字节正确性与解码速度分配奖励。
  - *按需自适应倾斜*：在永久保留至少 70% 跨行业通用测试预算的前提下，有迫切需求的企业或生态方可质押 Bittensor 网络代币 TAO，提高下一轮盲测中本行业考题的占比（所有行业专项合计不超过 30%），间接引导算法研发向目标领域倾斜。
]

#v(5pt)

// FIGURE 1: Hero Editorial Illustration
#figure(
  illus_plate(
    "figures/illus_silos_hero.jpg",
    width: 83%,
    legend: grid(
      columns: (1fr, 1fr, 1fr),
      gutter: 8pt,
      [
        #text(size: 7.9pt, weight: "bold", fill: ink)[① 车载远程升级（OTA）与物联网] \
        #text(size: 7.35pt, fill: ink_sec)[蜂窝流量按体积计费且存在弱网中断风险，更小的无损补丁直接降低单车升级成本与失败率。]
      ],
      [
        #text(size: 7.9pt, weight: "bold", fill: ink)[② 开源模型托管与分发平台] \
        #text(size: 7.35pt, fill: ink_sec)[单个模型文件常达数十至数百 GB，无损增量压缩能同时降低全球出网流量与集群硬盘占用。]
      ],
      [
        #text(size: 7.9pt, weight: "bold", fill: brand)[③ 闭源大模型基模与微调检查点] \
        #text(size: 7.35pt, fill: ink_sec)[大型模型从同一基模衍生出大量监督微调与强化学习版本，应用无损差分可显著减少内部存储与同步开销。]
      ],
    ),
  ),
  caption: [三类高频文件更新场景的共同需求：从各自维护窄工具转向跨领域通用的无损增量压缩元方法。],
)

#v(4pt)

// Plain-Chinese Progress Summary Box (Replaces cryptic 3 KPI cards!)
#block(
  width: 100%,
  fill: white,
  stroke: 0.6pt + rule_strong,
  radius: 2.5pt,
  inset: (x: 10pt, y: 6pt),
  breakable: false,
)[
  #text(size: 8.6pt, weight: "bold", fill: ink)[当前原型与实验验证进度]
  #v(2.5pt)
  #set text(size: 8.2pt, fill: ink_sec)
  #set par(leading: 0.56em, spacing: 0.32em)
  - *真实开源模型实测*：在 269 MB 开源模型更新测试中，现有公开有序差分方案将补丁从 153.1 MB 缩减至 *140.7 MB*（少传 12.4 MB，再省 8.1%），还原文件与原件逐字节一致；该结果直接作为后续盲测的公共基准。
  - *通用底座与方向上限*：协议将至少 *70%* 测试预算固定用于跨行业通用探索，外部质押最多调节其余 *30%* 专项比例，且已证明拆分多个钱包刷票无法改变预算结果。
  - *本地测试链结算*：已在官方 Bittensor 本地链完成双机制端到端结算验证（共 *60 笔*链上交易全通过），篡改 1 比特的提交奖励归零；实际跨行业泛化与商业付费待后续公测检验。
]

// =========================================================================
// SECTION 1: PROBLEM & UNIVERSAL META-METHOD
// =========================================================================
#pagebreak()
= 跨行业无损增量压缩需求与通用元方法

现代软件与人工智能基础设施每天都在网络和机房中重复传输高度相似的文件版本。智能电动车需要通过蜂窝移动网络拉取数百 MB 的车机系统补丁；开源模型托管平台每天向全球计算节点同步数千个衍生权重；闭源前沿大模型厂商在同一基础模型（Base Model）之上不断保存监督微调（SFT）、强化学习（RL）与安全回滚检查点。

这些场景面临同一个工程约束：*逐字节无损增量压缩（Bit-Exact Lossless Delta Compression）*。接收端结合本地旧版本文件与增量补丁解压后，新文件的每一个比特都必须与原始新版本完全相同（通过密码学哈希 `SHA-256` 校验）。车载固件错 1 个比特可能导致刷写失败，AI 权重错 1 个比特则无法满足合规审计与确定性推理复现。因此，改变参数精度的有损量化（如 FP8）或仅保存少量旁路参数的微调格式（如 LoRA），在许多全参数交付与归档场景下无法替代无损增量压缩。

== 三类高频更新场景与传统分块去重的局限

- *车载系统与物联网（OTA）*：终端部署在蜂窝网络边缘，按流量计费远高于数据中心宽带（边缘蜂窝出网常见单价可达 `$0.03/MB`，即 `$30/GB`），且经常在弱网环境下断点续传。缩小补丁体积可直接降低车企的长期流量支出。
- *开源模型托管平台*：据 NSDI ’26 *ZipLLM* 统计，开源社区已积累超过 3,048 个全参数微调模型 [9]。托管服务商既要承担全球节点下载的出网流量，又要为成千上万个相近模型副本支付 PB 级硬盘存储费。无损增量压缩能够同时压缩这两项成本。
- *闭源大模型后训练流转*：前沿闭源模型参数体量更大，研发过程中会基于同一基础模型并行衍生出数十至数百个后训练检查点。在基模与各后训练版本之间应用高速无损差分，可直接减少内部集群存储与跨机房复制时间。

在代码或普通文档上效果良好的按块去重，在全参数模型更新上会失效。全参数梯度更新会同时改变几乎每一个浮点权重，导致固定大小的数据块内容全部变化。我们在 3 对开源 `Pythia` 模型检查点（共 `117 MB`）上实测 `64 KiB` 固定分块去重，结果在 `1,791` 个数据块中*命中率为 0*，只能退化为不利用旧文件的独立压缩。

== 跨领域可复用的四级压缩元方法

商业分工使各行业长期各自为战：车机团队只优化嵌入式固件镜像，模型平台只处理权重张量，浏览器与操作系统团队只维护软件包补丁，没有任何单一企业有动力为其他行业研发通用压缩器。

从数据结构看，不同行业的无损增量压缩共享同一套四级通用操作流程（图 2）：① *结构对齐*（定位旧版与新版中对应的文件块或模型张量，消除位移错位）、② *表示变换*（通过字节平面转置或有序浮点整数映射，把相近的变化位排列到一起）、③ *残差折叠*（用按位异或 XOR 或 ZigZag 有符号模差，将小幅度修改折叠为大片零和小整数）、④ *无损熵编码与完整性校验*（使用 `zstd` 等高速编码器压缩残差，并用 `SHA-256` 校验逐字节还原）。将这四级操作及其自动组合策略纳入同一开放盲测，不同行业的工程经验就能沉淀为可跨领域复用的通用元方法。

#figure(
  placement: auto,
  image("figures/fig0_meta_method_pipeline.svg", width: 92%),
  caption: [跨领域增量压缩的四级通用操作流程，以及车载/物联网、软件包、开源模型与闭源后训练检查点对各操作的适用情况。],
)

真实开源模型实测显示，在现有工业差分基线之上仍有可观压缩空间。以开源 `SmolLM2-135M`（BF16 基模到微调版，全文件 `269 MB`）为例（图 3）：通用压缩 `zstd` 输出 `210.4 MB`，单文件字节平面转置（ZipNN 类）输出 `192.2 MB`，工业逐张量异或差分输出 `153.1 MB`；采用与公开论文 *ULPack* [8] 同谱系的有序浮点 ZigZag 差分后，补丁进一步降至 *`140.7 MB`*，相比异或差分再省 *`8.1%`（少传 12.4 MB）*，单核编码约 `320 MB/s`、解码约 `290 MB/s`。即使冷端未预装解码器，随包附带独立解码器（估算 `+200 KiB`）也仅占总交付体积约 `0.15%`。在 3 对 `Pythia` F16 检查点上，该方法同样较异或差分多省 `2.8%–4.3%`。Diffgolf 将这类已知公开方法直接纳入公共起跑线，激励后续提交在更高基线上取得净改进。

#figure(
  placement: auto,
  image("figures/fig1_smollm2_bars.svg", width: 84%),
  caption: [开源 `SmolLM2-135M`（269 MB 全文件，Apache-2.0）逐字节无损增量实测。有序浮点差分源自 *ULPack* [8] 先例，并直接纳入后续评测的公共基准 $A$。],
)

// =========================================================================
// SECTION 2: ROLES, RULES & FORMAL SCORING
// =========================================================================
= 协议角色、评测约束与激励机制

Diffgolf 运行在 Bittensor 子网上，将“提出行业需求、提交压缩算法、盲测验证结果、按净进步分配奖励”四项职责分配给四个互相制衡的角色（图 4），由去中心化共识协议按周期自动结算。

#figure(
  placement: auto,
  illus_plate(
    "figures/illus_roles_ecosystem.jpg",
    width: 84%,
    legend: grid(
      columns: (1fr, 1fr),
      gutter: 8pt,
      row-gutter: 4.5pt,
      [
        #text(size: 7.8pt, weight: "bold", fill: ochre)[① 行业需求方（车企 / 模型平台 / AI 实验室）] \
        #text(size: 7.25pt, fill: ink_sec)[通过质押网络代币 TAO 表达对特定文件类型的研发需求，在规则上限内提高下一轮该领域考题的预算占比。]
      ],
      [
        #text(size: 7.8pt, weight: "bold", fill: ink)[② 矿工（人类工程师与 AI 智能体）] \
        #text(size: 7.25pt, fill: ink_sec)[离线提交开源压缩与解压代码包，无需运维 24 小时在线服务器；算法越省体积、解码越快、泛化越稳，权重越高。]
      ],
      [
        #text(size: 7.8pt, weight: "bold", fill: brand)[③ 验证者（独立评测节点）] \
        #text(size: 7.25pt, fill: ink_sec)[在代码提交截止后，按链上确认块哈希抽取新发布的真实数据在隔离沙盒中解码，用 SHA-256 核验逐字节一致性。]
      ],
      [
        #text(size: 7.8pt, weight: "bold", fill: brand)[④ Bittensor 结算层（Yuma3 共识）] \
        #text(size: 7.25pt, fill: ink_sec)[汇总各验证者提交的权重，按协议规则向打破历史体积纪录的提交分配子网代币 Alpha 奖励，无净改进则无新增份额。]
      ],
    ),
  ),
  caption: [Diffgolf 四类参与者的职责与闭环交互：需求拉动出题、矿工离线交码、验证者未来盲测、链上共识按净改进结算。],
)

== 三项核心评测约束

开放算法评测常见三类失真：针对历史数据集过拟合、偷减精度破坏无损性、复制已有高分代码搭便车。Diffgolf 依据密码学确定性校验原则 [1] 与离线代码评测实践 [6]，设置三项前置约束：

+ *先封存代码，后抽取未来数据*：矿工在截止时刻锁定开源代码摘要；验证者在随后的四个有效 10 日窗口内（最多等待六个窗口）收集新发布的真实软件与模型更新，依据链上已最终确认区块的哈希公开抽题（每科抽取 24 个独立开源上游项目，其中 8 个为历史题库未见过的首见项目）。提交时测试样本尚未发布，无法提前背题。
+ *逐字节无损硬门与解码速度门槛*：验证者在断网沙盒中独立运行解码器，比对还原文件与目标新文件的长度及 `SHA-256` 摘要。只要有 1 个比特偏差，该科得分即归零（`0.00%`）。同时规定最低解码吞吐门槛（演示原型为 `≥ 80 MB/s`，生产目标 `≥ 500 MB/s–1 GB/s`），避免仅靠极慢编码换取微小压缩率。
+ *连续两轮达标与增量归因*：新提交须在相邻两轮完全独立的未来盲测面板上均稳定改善（取两轮较低值），且相对当前纪录有净缩减才获得新增权重。仅复现原冠军代码的净进步为 0，新增建议权重为 `0`。针对多提交试探等对抗攻击的防御演进见第 4.2 节。

== 交付成本、准入条件与评分公式

协议评分分为三层递进规则：*准入门槛*、*两轮稳健评分*与*跨届边际归因*（完整形式化证明见赛前研究归档 [10]）：

- *完整交付成本*：设接收端已持有旧版本，对测试题 $i$，总交付字节数 $C_i$ 包含 `137 B` 固定协议路由头 $H_"route"$、补丁载荷 $|P_i|$、相对预装基线的新增解码器开销 $|D_i^"extra"|$（预装模式为 0，冷端自含模式计入完整估算）及额外依赖 $|E_i|$：
$ C_i = H_"route" + |P_i| + |D_i^"extra"| + |E_i| . $ <eq-cost>
- *准入门槛与两轮取小*：候选程序须在 24 题上 100% 精确还原，且至少 `21/24` 个项目相对外部强基线 $A$ 各省 `≥ 0.5%`（每 6 题窗至少 4/6 达标、8 个首见项目至少 6/8 达标）。对每个 6 题窗去掉最有利 1 题后求带符号平均节省率 $overline(s)_w^"trim"$，单轮得分 $S_t(p)$ 取最弱窗均值与全科总字节净省率的较小值（下界 0），两轮综合得分 $D(p)$ 取相邻两轮较小值：
$ S_t (p) = max(0, thin min(min_(w=1..4) overline(s)_w^"trim", thin 1 - frac(sum_(i=1)^24 C_i, sum_(i=1)^24 A_i))), quad D(p) = min(S_(t-1) (p), thin S_t (p)) . $ <eq-m12>
- *跨届指数稀释（$gamma = 64$）*：从初始相对成本前沿 $b_0 = 1$ 起，每届仅选最优整科代表（按不可变提交 ID 绑定身份）。当新纪录将相对成本从 $b$ 压低至 $b' = 1 - D(p) < b$ 时，总可分配比例 $V(b)$、旧份额留存因子 $r$ 与新纪录新增建议份额 $Delta w$ 定义为：
$ V(b) = min(1, thin frac(1 - b, 0.05)), quad r = (frac(b', b))^64, quad Delta w = V(b') - r thin V(b) . $ <eq-m3>

#callout_box("建议权重计算示例", "90,000 B → 89,150 B", brand, brand_bg, brand_border)[
  设外部公共基准 $A = 100","000" B"$，在位纪录 $B = 90","000" B"$（$b = 0.90$，可分预算已满 $V(b) = 1$）。若新提交在两轮独立盲测中均稳定降至 `89,150 B`（相对在位纪录净改进 $d approx 0.94%$），旧份额乘衰减因子 $r = (89150/90000)^64 approx 0.545$，新纪录获得该科建议权重 *$Delta w approx bold(45.52%)$*（双科均分且另一科归原作者时，全域建议权重为 *`22.76%`*）#footnote[解析精确值：科内建议份额 `45.5189%`（原作者 `54.4811%`），双科均分全域 `22.7595%`；均为协议层建议权重而非链上实收 Alpha。]。若后来者仅复制 `89,150 B` 或首轮过拟合 12%、次轮跌至 8%（$D = 8% < 10%$），新增建议权重均为 *`0`*。
]

// =========================================================================
// SECTION 3: ADAPTIVE DEMAND STEERING & CHAIN CONSTRAINTS
// =========================================================================
= 基于质押的测试预算分配与链上约束

在通用压缩底座之上，模型托管平台、车联网企业或大模型实验室往往希望网络优先攻克特定数据模态的增量难题。Diffgolf 引入*有上限多领域方向调节（Capped Adaptive Demand Steering）*：企业通过质押网络代币 TAO 提高下一轮盲测中目标领域考题的占比，从而改变矿工的边际收益预期，同时用基础探索地板与单域上限防止单一资本垄断全网（图 5）。

#figure(
  placement: auto,
  illus_plate(
    "figures/illus_adaptive_steering.jpg",
    width: 78%,
    legend: [
      #text(size: 7.45pt, fill: ink_sec)[*图解*：左侧行业需求方质押 TAO 转动带限位销的调节旋钮；中央齿轮永久锁定至少 *70%* 基础探索区，仅将最多 *30%* 绿色专项区按质押比例倾斜；右侧流出更多对应行业的考题卡片，引导开发者与 AI 智能体将通用方法向该方向优化。]
    ],
  ),
  caption: [TAO 质押驱动的自适应出题偏向：70% 通用基础锁定与 ≤30% 专项倾斜并存。],
)

== 预算上限、变化速率与钱包拆分不变性

由于 Bittensor 链上质押本身不自带研发投票权 [4]，方向调节采用验证者共同执行的链下确定性规则，并受四项硬边界约束：

- *基础地板与专项上限分离*：全网永久保留 *70% 基础探索地板*（默认分配为 Linux 软件包 25%、Python 软件包 25%、AI 模型权重 10%、跨领域迁移 10%）。外部质押仅调节剩余 *30% 专项池*（$c_"tot" = 30%$），且单一领域专项增量封顶 *$c_"dom" = 20%$*。以 AI 权重为例，其目标总占比最高为 `30%`（10% 基础 + 20% 专项）#footnote[若某个 25% 基础地板领域获得满额 20% 专项增量，其目标总占比可达 45%，但全网跨领域基础探索总额仍恒 ≥70%。]。
- *聚合先于饱和（防拆钱包刷票）*：验证者读取过去 $L$ 个已最终确认历史块快照的质押均值（防闪电借币突击），结合账户冷钥（持有 TAO 的私钥）签名的偏好向量 $alpha_(u,d)$（约束 $sum_d alpha_(u,d) <= 1$ 防重复投票），先对全部钱包有效质押 $E_u (tau)$ 线性求和得到领域总支持量 $S_d$，再施加半饱和常数 $K = 10","000" TAO"$ 的凹变换：
$ S_d = frac(1, L) sum_(tau=1)^L sum_(u in cal(U)_tau) E_u (tau) dot alpha_(u,d) (tau), quad r_d = c_"dom" dot frac(S_d, K + S_d) $ <eq-demand-agg>
$ a_d = cases(r_d \, & "若 " sum_j r_j <= c_"tot", c_"tot" dot frac(r_d, sum_j r_j) \, & "若 " sum_j r_j > c_"tot") , quad p_"gen" = b_"gen" + (c_"tot" - sum_d a_d) , quad sum_(d in cal(D)) p_d equiv 1 . $ <eq-demand-alloc>
- *每届限速 `±5 pp` 与事前冻结*：单届任意领域预算变动不超过 5 个百分点，且只对下一届生效。仅 AI 领域获支持时，限速前目标占比为 $p_"AI" = 10% + 20% dot S_"AI" / (K + S_"AI")$（图 6a）；受 `±5 pp/届` 限速约束，从 10% 升至 20% 至少需跨越两届。
- *稀缺延后原则*：任一活跃评分赛道必须满足 24 个独立新家族；若某领域新题不足，协议延后该域开考并将未用专项额度退回通用探索池，不复制旧题凑数。

#callout_box("命题 1", "钱包拆分不变性（Split-Wallet Invariance）", brand, brand_bg, brand_border)[
  假设账户总有效质押 $E_u$ 与偏好向量 $alpha_(u,d)$ 保持不变，将该质押任意拆分为 $m$ 个子钱包。由于 @eq-demand-agg 在非线性饱和变换之前完成精确有理数线性求和，拆分前后各领域预算 $p_d$ 与探索名额严格一致（偏差恒为 `0`，已在 $m = 9$ 与 $m = 100$ 下通过自动化回归验证）。*适用前提*：本性质消除同等质押下的拆分套利，不限制大户在规则上限内将单域专项推向 `+20 pp` 封顶。
]

#figure(
  placement: auto,
  image("figures/fig2_mechanism_curves.svg", width: 90%),
  caption: [核心机制量化曲线。（a）AI 领域限速前目标占比随质押量变化及拆钱包零偏差点；（b）跨届边际归因曲线（$gamma = 64$）与数值示例。],
)

== 空缺预算回拨与链上排放约束

在 Bittensor 动态激励机制（dTAO）下，若某轮无赢家时验证者将剩余权重投向子网创建者（Owner）热钥，链上会将其计入矿工销毁比例（`MinerBurned`）[4]，进而触发动态 TAO 入池的三次方衰减门控：
$ g(s) = frac(s, 1 + (theta / s)^3), quad theta approx 0.5619% . $ <eq-hill>

主网链上口径对照清楚印证了两条路径的会计差异 [4]：高 Owner 销毁路径的 *SN1*（`MinerBurned` 52.2%）与 *SN13*（70.9%）当日折算入池分别为 `0.72` 与 `0.02 TAO/日`；而采用固定 19% `burn` 槽的 *SN114 (SOMA)* 不计入 `MinerBurned`（0%），同期入池为 `32.9 TAO/日`（单时点口径对照，源码证实两类销毁适用不同会计路径）。

为此，Diffgolf 采用 Bittensor 原生*双机制并行轨道*：基础轨道（机制 0）承载 `≥70%` 通用探索盘，专项轨道（机制 1）承载 `≤30%` 行业倾斜盘，每届通过链上配额切分接口更新比例（双机制节点上限 128，链上调参限频约 1 天）#footnote[链上原生约束见 [4]：`max_allowed_uids × 2 ≤ 256`；通过 7,200 块限频的 `sudo_set_mechanism_emission_split` 下发总和为 `65,535` 的 `u16` 切分向量；固定五槽规则限制 `burn + recycle ≤ 33%`。]。当专项赛道无赢家或新题不足 24 家时，事前将专项配额回拨至基础轨道；若全网空缺，则启用固定销毁与回收槽（上限 33%），彻底避开 Owner 销毁惩罚。

// =========================================================================
// SECTION 4: MINER & VALIDATOR ENGINEERING DESIGN
// =========================================================================
= 矿工提交接口与验证流程

Diffgolf 将矿工与验证者的职责分离为离线开源提交与确定性沙盒核验，类似 SN120 Affine 的静态代码提交接口 [6]。

== 离线开源提交接口与三级贡献梯度

Diffgolf 不要求矿工租用服务器维持 24/7 在线 HTTP 推理接口。人类工程师或 AI 智能体在本地完成 SHA-256 预检后，提交不可变的开源代码包（Git Commit 或 WebAssembly 模块）即可退出，等待验证者按未来块哈希离线复算。协议将提交分为三级：① *成熟公开算法移植*（如 Archive Patcher、BitX、ULPack），直接吸收进下一届公共基准 $A$；② *受控策略与参数组合搜索*（如原型中的 12 步变换 × 编码器网格），允许参赛但须在未来留出集净胜；③ *跨行业原创算法与自动组合元方法*，通过消融与多模态验证获得跨届持续权重。

#block(breakable: false)[
#figure(
  kind: table,
  caption: [矿工离线提交接口、编解码规格与解码速度门槛。],
  academic_table(
    (1.18fr, 2.32fr, 2.1fr),
    (left, left, left),
    ([接口约束项], [协议标准规格], [安全边界与部署说明]),
    (
      ([离线提交形态], [不可变开源代码包（Git / Wasm）+ 赛道声明 + 本地 `SHA-256` 预检摘要], [借鉴 SN120 Affine 入场烧毁费机制：本地须先过 SHA-256 预检再上链，降低无效提交占槽。]),
      ([编码器接口], [`(old, new, domain) → patch` \ （自动封装 `137 B` 协议路由头）], [仅读取不透明字节流；断网沙盒禁止时钟、随机数与外挂预训练模型权重。]),
      ([解码器接口], [`(old, patch) → restored` \ （独立还原新版目标文件）], [硬门：`len(restored) == len(new)` 且 `SHA-256` 逐位一致；任意 1 比特偏差即零分。]),
      ([解码速度门槛], [固定内存与 CPU 限额；原型筛选 `decode ≥ 80 MB/s`，生产规划 `≥ 500 MB/s–1 GB/s`], [实测 `zstd -19` 编码仅约 `4 MB/s`，速度门槛用于过滤无法落地的极慢方案；全文件单核实测解码约 `290 MB/s`。]),
    ),
  ),
)
]

== 题源发现、结果校验与对抗演进

- *动态题源发现*：历史统计显示，静态包名白名单在半年内的新题枯竭率高达 85%。生产协议改用全注册表自动化发现（Debian 归档、PyPI 及经 `≥90` 天历史与 OSI 许可过滤的 Hugging Face 仓库，防止新号刷题投毒），并按维护组织与构建链去重；抽样种子由 Bittensor 最终确认区块哈希公开派生（已完成公开测试网只读区块锚定验证 [4]）。
- *确定性校验与复测算力上限*：无损压缩的 `SHA-256` 核验无主观争议，且可混入“仅篡改 1 比特”的低成本金丝雀样本检测未执行真实解码的验证者。生产网规划通过 Subtensor 时间锁加密（CRv4，延迟公开权重）遏制后手抄票；数值算例显示 3/4 诚实验证者下 1 名滞后节点仍可制造约 `24%` 权重通胀，故叠加公开复算日志告警。历史档案库限制于 Pareto 前沿（体积与速度均不被支配的候选集）$M <= 16$，将第 20 届单验证者算力由无界库的 `14,208` 核时压至 `2,688` 核时（减少 `81%`）。
- *红队对抗与配对评分演进*：压力模拟表明，仅靠绝对分数难以彻底抵御批量噪声试探或互补变体攻击（极端情景下可窃取 `41%–66%` 份额）#footnote[红队基线模拟：256 份跨 4 批 10% 共因噪声获 `40.62%`；4 份负相关互补变体解析获 `63.93%`；在位者存在 3% 逐题波动时非配对打分可令噪声获 `50.74%–65.74%`。]。为此，演进协议引入*同题配对比较*（逐题相对在位纪录直接比对，模拟已将共享波动噪声压至 `0`）[6]、开源代码去重审计 [5] 与不可退还入场费，协同封堵刷分套利。

// =========================================================================
// SECTION 5: LANDSCAPE, ECONOMICS & PHASED PLAN
// =========================================================================
= 方案比较、成本测算与分阶段计划

表 2 从任务目标、无损约束与激励周期三个维度，对比 Diffgolf 与现有代表性 Bittensor 子网及传统研发组织形式（企业自研及单次托管费约 `$100k` 的公开竞赛）[4][5][6][7]。

#figure(
  kind: table,
  caption: [Diffgolf 与 2026 年代表 Bittensor 子网及传统研发组织形式的比较。],
  academic_table(
    (1.12fr, 1.54fr, 1.6fr, 1.44fr),
    (left, left, left, left),
    ([子网 / 方案], [公开机制特点], [任务范围与局限], [Diffgolf 的设计取舍]),
    (
      ([SN1 Apex [5]], [仅收 ≤32 MB ONNX 文本预测器与静态 Wiki 文本；空缺权重易触发高销毁惩罚（快照 `MinerBurned` 52.2%，入池 `0.72 TAO/日`）[4]], [不支持版本增量与可执行编解码器，静态文本易饱和，空缺权重触发高烧毁门控], [面向未来真实软件与模型版本增量，采用双机制回拨避开高 `MinerBurned` 区间]),
      ([SN56 Gradients [5]], [有损模型量化竞赛（`W2A16/W3A16` 加精度惩罚），内置开源代码去重审计], [有损精度变动不适用于合规审计、固件刷写与逐字节无损分发], [执行 100% SHA-256 无损硬门，并吸收开源代码去重审计流程]),
      ([SN120 Affine [6]], [离线代码提交 + 入场烧毁费 + 配对胜率序列检验（SPRT）], [任务聚焦大语言模型推理蒸馏，而非无损数据压缩], [借鉴离线预检提交、入场成本与同题配对相对在位者评分演进]),
      ([SN64 Chutes / SN19 [7]], [由外部 API/法币收入驱动公开市场 Alpha 回购，契合 `Taoflow` 净流入排放模型], [Chutes 属算力服务市场，不设通用算法竞赛], [Phase 2–3 规划将企业净省分成对接透明 Alpha 回购，不将质押计作收入]),
      ([SN62 Ridges AI], [采用隔离沙盒自动化评测开源代码与 AI 智能体提交的软件工程任务], [聚焦代码仓库 PR 修复而非压缩编解码器], [印证人类开发者与 AI 智能体同台离线沙盒客观评测的工程路径]),
      ([自研 / Kaggle / 悬赏], [归属清晰、资金直达率高（80%–93%）；Kaggle Featured 约 `$100k`], [一次性静态榜易过拟合且赛后停更；单一企业缺乏跨行业通用研发动力], [先通过无资金开源公测检验持续净突破，再决定是否启动常驻主网]),
    ),
  ),
)

== 成本节省情景测算

按公开云厂商与蜂窝资费测算，不同数据模态的带宽与存储支付意愿差异显著：
- *小体积软件包的带宽边界*：基于 1,146 对真实开源软件包（共 `37.3 MB`）[10] 测算，即便再省 3%，按云 CDN（`$0.03/GB`）每千台仅省约 `$0.03`，按高价蜂窝流量（`$0.03/MB`）每千台也仅省约 `$34`。仅靠小包带宽节省难以独立支撑常驻子网成本。
- *大规模模型存储与分发的复合情景*：以 AWS S3 Standard 周期存储费（`$0.023/GB/月`）测算，50,000 份 70B BF16 检查点（每份约 `140 GB`，合计 `7 PB`）若无损差分多省 `1.5%–5%`，仅对象存储每年可省约 `$2.9 万–$9.7 万`。更高价值来自三项情景叠加（待商业试点核验）：① 周期对象存储与跨区出网带宽双重支出（参考 HF Xet `$18/TB/月` 公开标价）；② 高速无损解码缩短 GPU 集群弹性扩容时的冷启动等待；③ 跨机构共享开源压缩元方法，减少各平台重复研发。

== 分阶段验证计划

+ *Phase 1（0–3 个月 · 开源公测与测试网盲测）*：公开发布包含异或与有序整数差分及解码速度门槛的公共基线，在 Bittensor 测试网运行真实盲测，检验强基线之上能否持续产出 `≥ 3%` 的可部署净改进。
+ *Phase 2（3–9 个月 · 企业净省分成试点）*：与 1–2 家模型托管平台、车联网 OTA 团队或大模型实验室开展试点，按核验后的实际成本净省分成（示例报价 10%），测试外部现金流向公开市场 Alpha 回购的传导。
+ *Phase 3（9–18 个月 · 主网评估与多模态扩展）*：仅当 Phase 1–2 证明持续新突破与外部现金流足以覆盖主网注册锁仓（当前约 `150 TAO` [4]）与验证运维成本时，再启动生产级双机制主网，逐步扩展至车机镜像、OCI 容器与科学浮点数据。

// =========================================================================
// SECTION 6: ARCHITECTURE & LOCALNET SETTLEMENT EXPERIMENTS
// =========================================================================
= 系统架构与本地链结算实验

本方案已完成完全离线的可执行原型，并在官方 Bittensor 本地测试链上完成了两组端到端出块与结算实验。图 7 展示了链下统一规则、链上原生权限边界与本地链实验汇总。

#figure(
  placement: auto,
  image("figures/fig3_architecture_whitepaper.svg", width: 93%),
  caption: [Diffgolf 八步端到端系统架构（标明链下约定与链上权限边界）及官方本地链结算验证结果。],
)

== 本地测试链实验设计与结算结果

我们已在官方 Bittensor 本地链完成两组端到端出块与结算实验（共 60 笔链上交易全量上链确认），并只读连通公开测试网验证区块锚定流程；整套协议配套 98 项自动化测试，全部离线通过（表 3）#footnote[实验环境与条件：基于 `bittensor 11.3.11` 与官方 `Subtensor Localnet`（`v502`，commit `91ecc5cc1ee`，本地 `NetUID 2`），脚本见 `subnet/e2e_localnet.py`。每机制使用 1 组固定微样例并锚定最终确认块；为在单周期快速观测结算结果，本地链关闭了加密提交延迟（CRv4）与权重限频（生产网保持开启）。另只读实连公开测试网锚定最终块 `8,649,763`（创建费 `1.0 tTAO`）。]。

#figure(
  kind: table,
  caption: [Bittensor 链上约束与官方本地测试链端到端结算实测（两组共 60 笔链上交易）。],
  academic_table(
    (1.12fr, 1.98fr, 2.6fr),
    (left, left, left),
    ([验证维度], [Bittensor 链上约束], [官方本地链端到端实测结果]),
    (
      ([身份与双机制配置], [动态注册锁仓（主网约 `150 TAO`，测试网 `1 TAO`）；双机制节点上限 128], [完成子网创建、双机制开启及 `90% / 10%` 预算切分配置，经链上命令行工具原样读回（底层 `u16` 向量 `[58981, 6554]`）。]),
      ([离线链上承诺], [无服务器链上承诺通道（单字段 `≤ 128 B`）], [矿工离线将补丁校验摘要写入双机制通道并经链上原样读回（实验②在两条机制均写入完整 256-bit `SHA-256`，实验①采用 16 位十六进制前缀格式）。]),
      ([实验① 同赛道结算], [Yuma3 独立结算 + Owner 零矿工权重规避 `MinerBurned`], [30 笔交易全通过：有序整数方案（`UID 3`）获 *`96.4%`* 矿工奖励，异或方案（`UID 2`）获 `3.6%`；篡改 1 比特者（`UID 4`）与 Owner 均为 `0`（原始 Alpha 明细见证据 JSON）。]),
      ([实验② 双赛道并行], [两条机制并发跑不同赛道并按约 `90% / 10%` 汇总发放 Alpha], [30 笔交易全通过：轨道 0（`.whl` 90%）判 `UID 2` 得 `100%`，轨道 1（`BF16` 10%）判 `UID 3` 得 `96.4%`、`UID 2` 得 `3.6%`；链上实收份额汇总为 *`90.36% / 9.64%`*（对账误差 `≤ 10⁻⁸` 个百分点），篡改者与 Owner 仍为 `0`。]),
    ),
  ),
)

#v(4pt)
#block(
  width: 100%,
  fill: obsidian,
  radius: 3pt,
  inset: (x: 11pt, y: 8pt),
  breakable: false,
)[
  #text(font: ("PingFang SC", "New Computer Modern"), size: 8.8pt, weight: "bold", fill: rgb("#38C19A"))[
    离线复现命令与链上证据文件
  ]
  #v(3.5pt)
  #set text(font: ("JetBrainsMono NFM", "Menlo", "PingFang SC"), size: 7.7pt, fill: rgb("#F2F0EA"))
  #set par(leading: 0.72em, spacing: 0.32em, justify: false)
  #text(fill: rgb("#9AA1AC"))[\# 1. 运行全部 98 项离线核心算法、激励、双机制与拆钱包回归测试（约 5 秒）] \
  uv run --offline pytest -q tests/ \
  #text(fill: rgb("#9AA1AC"))[\# 2. 启动离线交互式双验证者原型（浏览器打开 http://127.0.0.1:8765）] \
  PORT=8765 ./run_demo.sh \
  #text(fill: rgb("#9AA1AC"))[\# 3. 查阅两组共 60 笔官方本地链原始结算证据（JSON）] \
  docs/localnet_e2e_evidence.json　|　docs/localnet_dual_mech_evidence.json
]

// =========================================================================
// SECTION 7: SCOPE, PRIOR ART, LIMITATIONS & REFERENCES
// =========================================================================
= 研究范围、已有工作与局限性

表 4 区分了赛前冻结研究底座与本次深圳现场新增交付，并明确已有先例归属与现阶段边界。

#figure(
  kind: table,
  caption: [三阶段工作溯源清单（赛前研究归档与本次深圳现场交付清晰区隔）。],
  academic_table(
    (1.32fr, 2.68fr, 1.7fr),
    (left, left, left),
    ([归属阶段], [核心工作内容], [可核验证据]),
    (
      ([1. 赛前冻结研究基线], [1,641 对真实软件更新实测（968 `wheel` + 673 `deb`）、准入/评分/归因数学规范、51 项既有研究测试与公开工具对照], [307 份冻结归档文件 `SHA-256` 校验全通过 [10]]),
      ([2. 赛前强化调研], [赛历重算、主网对标子网只读链上审计（SN1/13/56/114）[4]、4 对开源模型全文件无损实测与红队消融], [离线全文件实测日志与主网只读快照]),
      ([3. 深圳现场新增交付], [有上限多领域需求引擎、离线微样例编解码与 1-bit 篡改拦截、双验证者交互原型、Bittensor 本地链 60 笔结算实验、98 项自动化测试与本方案], [本开源仓库代码、锁文件与本地链证据 JSON]),
    ),
  ),
)

#callout_box("研究边界与停止条件", "先例归属、部署范围与结算口径", ochre, ochre_bg, ochre_border)[
  + *公开工具与已有论文归属*：历史软件更新实测中 `80.4%` 的体积降幅（`190.2 MB → 37.3 MB`）归功于现有开源专用工具（Archive Patcher、debdelta 等；注：`debdelta` 部分补丁含耗时元数据，尚不具备确定性校验 [10]）；AI 权重有序整数差分亦源自公开论文 *ULPack* [8]。上述已知方案均直接纳入公共起跑线 $A$，不计作本项目原创或矿工新增收益。
  + *部署范围与商业假设*：端到端链上结算目前仅在官方本地测试链完成，公开测试网仅作只读连通验证，主网与公开测试网尚未注册子网；文中各行业成本节省均为情景测算，当前无已签约付费客户。
  + *建议权重与实收排放口径*：评分公式输出的为验证者协议层建议权重，矿工实收 Alpha 另受链上 Yuma3 共识裁剪与流动性池动态影响。链上质押不自带治理投票权，方向调节由验证者基于最终确认块质押快照共同执行（对应链上状态存储字段见 [4]）。
  + *治理停止条件*：Phase 1 开源公测期间，若在包含异或与有序整数差分的强基线之上，连续两季未出现满足解码吞吐门槛的可复用净改进，项目应退回按需公开悬赏，不启动或维持常驻主网。
]

// =========================================================================
// REFERENCES
// =========================================================================
#v(4pt)
#heading(level: 1, numbering: none)[参考文献与技术溯源（References & Technical Pointers）]

#set text(size: 7.9pt, fill: ink)
#set par(leading: 0.54em, spacing: 0.24em, justify: false)

#enum(
  numbering: "[1]",
  tight: true,
  spacing: 0.32em,
  [S. Nakamoto. *Bitcoin: A Peer-to-Peer Electronic Cash System*. 2008. `bitcoin.org/bitcoin.pdf`],
  [V. Buterin. *Ethereum: A Next-Generation Smart Contract and Decentralized Application Platform*. 2014. `ethereum.org/en/whitepaper`],
  [Y. Rao, J. Steeves, A. Shaabana, D. Attevelt. *Bittensor: A Peer-to-Peer Intelligence Market*; A. Yakovenko. *Solana: A New Architecture for a High Performance Blockchain*. `bittensor.com/whitepaper` · `solana.com/solana-whitepaper.pdf`],
  [Opentensor / RaoFoundation. *Subtensor v502 Source & Chain Snapshot* (Commit `91ecc5cc1ee9`; `mechanism.rs`, `emission_weights.rs`, `subnet_emissions.rs`, `stake_utils.rs`; storage maps `AlphaV2` / `TotalHotkeySharesV2` / `TotalHotkeyAlpha`; extrinsic `sudo_set_mechanism_emission_split`, capacity `max_allowed_uids × mechanisms ≤ 256`). Mainnet Block `9,711,091` (`SN1` / `SN13` / `SN114`, lock cost `~150 TAO`) & Testnet Block `8,649,763` (`0xb020207c...`, `1.0 tTAO`), `2026-12-13`.],
  [Macrocosmos. *Apex Wiki Compression Competition* (`spec.yaml`, `referee/scoring.py`, Pinned `221795da1c91`); Gradients AI. *G.O.D Miner Compression & Deduplication* (`dedup_check.py`, Pinned `aa1d06259af6`).],
  [Affine Foundation. *SN120 Affine v2 Protocol: Axon-less Submission, Intake Burn & Paired SPRT `is-better` Test*. `github.com/AffineFoundation/affine`, Dec 2026.],
  [SubConnect & FalconX Research. *State of Bittensor Taoflow Mechanics & Subnet Revenue Index (SN64 Chutes, SN19 BlockMachine, SN114 SOMA)*. 2026.],
  [*ULPack*: Ordered Floating-Point Integer Mapping & ZigZag Lossless Model Delta Compression. `arXiv:2610.14184`, Oct 2026.],
  [*ZipLLM*: Systematic Analysis of 3,048 Full-Parameter Fine-Tuned Open Models and Weight Compression. NSDI ’26.],
  [Diffgolf Pre-Event Frozen Research Archive (`N2`). *1,641 Real Software Update Pairs (`wheel`/`deb`), S7+M12+M3 Formal Specification, Public-Tool Baseline (190.17 MB → 37.30 MB; incl. `debdelta` timing-metadata non-determinism note on 367/673 pairs) & 51 Verification Tests*. 307 files SHA-256 verified untouched.],
)

#v(8pt)
#block(
  width: 100%,
  fill: paper,
  stroke: 0.65pt + rule_strong,
  radius: 2.5pt,
  inset: (x: 10pt, y: 6.5pt),
  breakable: false,
)[
  #text(font: ("PingFang SC", "New Computer Modern"), size: 8.3pt, weight: "bold", fill: brand)[在线交付物与开源入口]
  #v(2.5pt)
  #set text(size: 7.7pt, fill: ink_sec)
  #grid(
    columns: (1fr, 1fr),
    gutter: 10pt,
    row-gutter: 4pt,
    [*交互式实时原型（MVP）* \ #link("https://beautifulremi.dpdns.org/diffgolf-shenzhen/")[#text(font: ("JetBrainsMono NFM", "Menlo"), size: 7.2pt, fill: brand)[beautifulremi.dpdns.org/diffgolf-shenzhen/]]],
    [*开源代码与复现仓库* \ #link("https://github.com/beautifulrem/diffgolf-shenzhen")[#text(font: ("JetBrainsMono NFM", "Menlo"), size: 7.2pt, fill: brand)[github.com/beautifulrem/diffgolf-shenzhen]]],
    [*路演演示文档（Deck）* \ #link("https://beautifulremi.dpdns.org/diffgolf-shenzhen/deck.pdf")[#text(font: ("JetBrainsMono NFM", "Menlo"), size: 7.2pt, fill: brand)[beautifulremi.dpdns.org/diffgolf-shenzhen/deck.pdf]]],
    [*产品与链上演示视频* \ #link("https://beautifulremi.dpdns.org/diffgolf-shenzhen/demo.mp4")[#text(font: ("JetBrainsMono NFM", "Menlo"), size: 7.2pt, fill: brand)[beautifulremi.dpdns.org/diffgolf-shenzhen/demo.mp4]]],
  )
]
