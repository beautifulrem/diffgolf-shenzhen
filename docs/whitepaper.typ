// Diffgolf Academic Whitepaper & Shenzhen Track 1 Official Proposal
// Typeset in Typst 0.15 — Precision Paper & Caliper Unified Brand System
// Inspired by Bitcoin (Nakamoto 2008) & Bittensor (Rao et al.) Whitepapers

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
  title: "Diffgolf：面向软件与 AI 模型无损增量更新的开放算法发现子网",
  author: "Diffgolf (Beautifulremi)",
)

#set page(
  paper: "a4",
  margin: (top: 1.95cm, bottom: 1.9cm, left: 2.05cm, right: 2.05cm),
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
      align(left)[Diffgolf Whitepaper · Bittensor Track 1 Proposal],
      align(right)[第 #counter(page).display() 页 / 共 #counter(page).final().first() 页],
    )
  },
)

#set text(
  font: ("New Computer Modern", "Songti SC", "STSong", "PingFang SC"),
  size: 9.5pt,
  fill: ink,
  lang: "zh",
)
#set par(justify: true, leading: 0.68em, spacing: 0.76em)
#set heading(numbering: "1.1")
#set math.equation(numbering: "(1)", number-align: right + horizon)
#show math.equation: set text(font: ("New Computer Modern Math", "New Computer Modern", "Songti SC"), size: 9.8pt)

#show heading.where(level: 1): it => {
  v(1.05em, weak: true)
  block(breakable: false, sticky: true)[
    #set text(font: ("PingFang SC", "New Computer Modern"), size: 12pt, weight: "bold", fill: ink)
    #if it.numbering != none {
      text(fill: brand, font: ("JetBrainsMono NFM", "PingFang SC"))[#counter(heading).display(it.numbering).]
      h(5pt)
    }
    #it.body
    #v(-4.5pt)
    #line(length: 100%, stroke: 0.8pt + ink)
    #v(2pt)
  ]
}

#show heading.where(level: 2): it => {
  v(0.82em, weak: true)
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
  text(font: ("JetBrainsMono NFM", "Menlo", "PingFang SC"), size: 8.1pt, fill: ink, it),
)

#show figure.caption: it => {
  set text(size: 8.35pt, fill: ink_sec)
  set par(leading: 0.58em)
  it
}

// Helper environments: Proposition (Veridian) & Scope/Boundary Box (Burnished Ochre)
#let callout_box(kind, title, accent, bg, border_c, body) = block(
  width: 100%,
  fill: bg,
  stroke: (left: 2.2pt + accent, top: 0.45pt + border_c, right: 0.45pt + border_c, bottom: 0.45pt + border_c),
  inset: (x: 10.5pt, y: 7.5pt),
  radius: (right: 2pt),
  breakable: false,
)[
  #text(font: ("PingFang SC", "New Computer Modern"), weight: "bold", size: 9.3pt, fill: accent)[#kind（#title）]
  #v(2pt)
  #set text(size: 9.15pt, fill: ink)
  #body
]

// Booktabs-style academic table with repeating header & non-splitting rows
#let academic_table(columns, aligns, headers, rows) = {
  set text(size: 8.35pt, fill: ink)
  set par(justify: false, leading: 0.58em)
  show table.cell: set block(breakable: false)
  show raw.where(block: false): it => box(
    fill: paper,
    inset: (x: 2.2pt, y: 0.7pt),
    radius: 2pt,
    text(font: ("JetBrainsMono NFM", "Menlo", "PingFang SC"), size: 7.4pt, fill: ink, it),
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
// TITLE BLOCK (Precision Paper & Caliper Academic Aesthetic)
// =========================================================================
#align(center)[
  #caliper_mark(scale: 1.05) #h(6pt)
  #text(font: ("PingFang SC", "New Computer Modern"), size: 8.3pt, fill: brand, weight: "bold", tracking: 1.1pt)[
    2026 深圳 PROOF OF INTELLIGENCE AI IDEATHON · TRACK 1: BUILD A SUBNET
  ]
  #v(6pt)
  #text(font: ("PingFang SC", "New Computer Modern"), size: 18.5pt, weight: "bold", fill: ink)[
    Diffgolf：面向软件与 AI 模型无损增量更新的\ 开放算法发现子网
  ]
  #v(4.5pt)
  #text(font: ("New Computer Modern", "Songti SC"), size: 10.2pt, style: "italic", fill: ink_sec)[
    A Peer-to-Peer Lossless Delta Compression Discovery Market with Capped Adaptive Demand Steering
  ]
  #v(9pt)
  #text(font: ("PingFang SC", "New Computer Modern"), size: 9.8pt, weight: "bold", fill: ink)[
    团队：Diffgolf　·　成员：Beautifulremi
  ]
  #v(2pt)
  #text(font: ("JetBrainsMono NFM", "Menlo", "PingFang SC"), size: 8.1pt, fill: ink_sec)[
    github.com/beautifulrem/diffgolf-shenzhen　|　2026 年 12 月 13 日 · 深圳
  ]
]

#v(7pt)
#pad(x: 0.9cm)[
  #line(length: 100%, stroke: 0.75pt + ink)
  #v(3.5pt)
  #align(center)[#text(font: ("PingFang SC", "New Computer Modern"), size: 9.6pt, weight: "bold", fill: ink)[摘　要（Abstract）]]
  #v(2pt)
  #set text(size: 9.05pt)
  #set par(leading: 0.66em, spacing: 0.52em)
  开源软件与大语言模型检查点的高频迭代，正持续推高*逐字节无损（bit-exact）*分发的存储与带宽成本。由于行业分工壁垒，浏览器厂商不会研发 AI 权重的无损增量编码，大模型平台亦无动力打磨系统软件包的容器对齐差分，通用无损压缩算法长期缺乏跨领域的开放盲测与持续激励。

  本文提出 *Diffgolf*，一个运行于 Bittensor 的点对点无损压缩算法发现子网。协议围绕三项设计展开：（1）*先封代码、后抽未来数据*的确定性评测机制（`S7 + M12 + M3`），以 100% SHA-256 逐字节还原为硬门，通过连续两轮盲测与指数归因 $(b'/b)^64$ 奖励刷新纪录的边际贡献；（2）*有上限多领域方向调节*，永久保护 70% 基础探索预算，将外部需求引导封顶于 30%（单域专项 20%），通过“先聚合、后饱和”保证拆分钱包精确不变；（3）结合 Subtensor v502 源码审计与主网块 `9,711,091` 只读实测，采用原生双机制空缺回拨，规避 `MinerBurned` 三次方 Hill 门控导致的排放枯竭。

  在真实 Apache-2.0 `SmolLM2-135M Base→SFT`（269.06 MB）全文件实测中，纳入开源起跑线的有序浮点差分方案较工业基线 BitX 再省 `8.10%`（解码 `289.5 MB/s`，冷端解码器占比 `0.15%`）。本文同时交付完全离线可复算原型，并在官方 Subtensor Localnet（`spec_version=502`）完成 30 笔链上交易与真实 Yuma 共识结算验证。
  #v(2.5pt)
  #text(size: 8.3pt, fill: ink_sec)[*关键词*：Bittensor 子网；无损增量压缩；AI 权重分发；未来盲测；有上限需求调节；双机制结算]
  #v(3.5pt)
  #line(length: 100%, stroke: 0.75pt + ink)
]

#v(5pt)

// =========================================================================
// SECTION 1: INTRODUCTION
// =========================================================================
= 引言（Introduction）

== 全参数微调与高频软件发版的无损增量瓶颈

以大型开源模型托管与推理平台的典型分发场景为例，其每日需向全球 GPU 节点存储并同步数千个衍生微调模型与训练检查点。根据 NSDI ’26 *ZipLLM* 统计，公开社区已沉淀超过 3,048 个全参数微调模型 [9]。在版本回溯、合规审计、确定性推理复现与安全供应链校验场景下，接收端必须*逐字节无损还原（Bit-Exact SHA-256）*目标 `safetensors` 文件——既不可由有损量化（如 FP8/W2A16）替代，也无法要求全部全参微调退化为 LoRA。

现有工业方案在这一场景下面临两项明确的结构性缺口：

+ *内容定义分块去重在密集浮点更新上失效*：Hugging Face Xet 采用约 64 KiB 内容定义分块去重（CDC），对未修改块极为高效，但全参数梯度步会微扰几乎每一个 64 KiB 块。我们在 3 对真实 Apache-2.0 `EleutherAI/pythia`（合计 117.29 MB）检查点上实测 64 KiB 固定分块去重代理，块命中率为 *`0 / 1,791`（0.00%）*，整体退化为普通独立压缩。
+ *工业强基线之上仍存在可高速部署的压缩空间*：在真实 Apache-2.0 BF16 Base→SFT 模型对 `HuggingFaceTB/SmolLM2-135M → Instruct`（269.06 MB 全文件）上，扣除独立字节平面转置（ZipNN 类无旧文件基线，省 28.56%）与工业逐张量 XOR 差分（`bitx_xor_bp`，再省 20.36%）后，采用有序整数 ZigZag 模差（`ulp_zigzag_bp`，与 2026-10 公开论文 *ULPack* [8] 同谱系），在实用 `zstd -3` 档位下可较 `bitx_xor_bp` 再净省 *`+8.10%`（12.39 MB）*，单核编码 `320.3 MB/s`、解码 `289.5 MB/s`；全文件冷端自带独立 C/Wasm 解码器（`+200 KiB` 情景估算）仅占总交付体积 *`0.15%`*（见图 1）。在 3 对 `pythia` F16 检查点上，`ulp_zigzag_bp` 亦较 `bitx_xor_bp` 分别再省 `+4.32%`、`+2.79%` 与 `+4.03%`。

#figure(
  image("figures/fig1_smollm2_bars.svg", width: 88%),
  caption: [真实 Apache-2.0 `SmolLM2-135M Base→SFT`（269.06 MB）逐字节无损全文件实测对比。`ulp_zigzag_bp` 源自 ULPack [8] 先例并直接纳入下一届公共基线 $A$，悬赏全球开发者与 AI Agent 持续超越。],
)

== 从行业孤岛到开放算法市场

商业机构天然受业务边界约束而各自为战：浏览器团队不会去研发 AI 模型权重的无损增量编码，大模型平台亦无动力打磨 Debian/Python 软件包的容器对齐差分。传统大厂虽具备研发通用算法的能力，却缺少跨行业共享的盲测题库与长期公开激励。

Diffgolf 将交易对象定义为*经未来真实数据连续复验、开源可审计、可跨版本复用的无损压缩算法及其自动组合元方法*。在统一客观度量（含协议头与解码器开销在内的完整交付字节数、100% SHA-256 逐字节还原及解码吞吐红线）下，不同数据域共享的容器对齐、字节平面、有序映射与熵编码原语得以汇入同一套持续演进的开放基准。任何公开的最强工具（包括历史软件专用工具与 ULPack 同谱系方案）均被直接吸收进下一届公共基线 $A$，激励全球开发者与 AI Agent 在更高起跑线上寻找新的可复用突破。

// =========================================================================
// SECTION 2: INCENTIVE & MECHANISM DESIGN
// =========================================================================
= 激励与机制设计（Incentive & Mechanism Design）

Diffgolf 沿用冻结研究 N2 经数学验证的 `S7 + M12 + M3` 跨届边际归因主干，并引入两项协议组件：*（A）有上限多领域方向调节*，以及 *（B）面向 Bittensor dTAO `MinerBurned` 门控的原生双机制空缺回拨*。

== 未来盲测、双轮复验与跨届边际归因（S7 / M12 / M3）

*完整交付成本定义*：对任一测试题 $i$，设接收端已有旧件，候选程序提交载荷 $P_i$，则完整交付字节数包含 137 B 固定协议路由头 $H_"route"$、载荷长度 $|P_i|$、相对预装基线的新增解码器开销 $|D_i^"extra"|$（P0 预装模式为 0，P1 冷端模式计入真实估算）及额外依赖 $|E_i|$：
$ C_i = H_"route" + |P_i| + |D_i^"extra"| + |E_i| . $ <eq-cost>

*先封程序、后出未来考题*：矿工在时刻 $T$ 冻结不可变开源代码包后，验证者观察未来 4 个有效 10 日窗（最多等待 6 窗），在每科 12 个难度格内独立抽取 24 个上游家族（含 8 个首见家族）。候选程序须通过 *`S7` 准入硬门*：（i）24 题 *100% 逐字节 SHA-256 精确还原*（任意 1 bit 偏差或长度不符，整科得分即刻归零）；（ii）相对外部强基线 $A$ 至少 21/24 题各省 ≥ 0.5%，满足每 6 题窗 ≥ 4/6 命中、去峰均值 ≥ 0.5% 及首见家族 ≥ 6/8（每窗 ≥ 1/2）。协议对外部强基线 $A$ 判入库资格，对含既有同科档案的 $B$ 判净增量（禁止候选与自身比较）。

*`M12` 去峰与双轮取小*：设第 $w in {1,2,3,4}$ 个 6 题窗内各题带符号节省率为 $s_(w,j) = 1 - C_(w,j) / A_(w,j)$，去掉单窗最有利 1 题后求均值 $overline(s)_w^"trim"$；单批得分 $S_t$ 取最弱窗与全科总字节净节省率的较小值（下界为 0），且同一程序 $p$ 须在相邻两轮独立未来面板均成立：
$ S_t (p) = max(0, thin min(min_(w=1..4) overline(s)_w^"trim", thin 1 - frac(sum_(i=1)^24 C_i, sum_(i=1)^24 A_i))), quad D(p) = min(S_(t-1) (p), thin S_t (p)) . $ <eq-m12>

*`M3` 跨届指数稀释（$gamma = 64$）*：从相对成本前沿 $b_0 = 1$ 出发，每届仅选唯一最优整科代表（按不可变提交 ID 绑定历史身份，防止 UID 复用非法继承份额）。当新纪录 $b' = 1 - D(p) < b$ 诞生时，总可分配预算函数 $V(b)$、既有份额衰减因子 $r$ 与新纪录边际新增份额 $Delta w$ 严格定义为：
$ V(b) = min(1, thin frac(1 - b, 0.05)), quad r = (frac(b', b))^64, quad Delta w = V(b') - r thin V(b) . $ <eq-m3>

*经典解析算例*：设每题外部基准 $A = 100","000" B"$，老冠军 $B = 90","000" B"$（$b=0.90, V(b)=1$），后来者在两轮未来面板均稳定压至 $89","150" B"$（$b'=0.8915$，相对老冠军再省 $d = 0.9444%$）。旧份额乘 $r = (89150/90000)^64 = 0.544811$，后来者获科内建议份额 $Delta w = 1 - r = bold(45.5189%)$；若仅改进 `wheel` 科、另一科归原作，则全域建议份额为 *`22.7595%`*（建议份额与实收 Alpha 的结算口径见第 7 节）。若抄袭者复现 $89","150" B"$ 或第一轮过拟合 12%、第二轮退化至 8%（$D=8% < 10%$），新增份额均严格为 *`0.0000%`*。

== 有上限多领域方向调节与拆钱包不变性

为使模型平台能够透明表达对 AI 权重压缩的研发优先级，同时防止单一资本垄断通用探索，协议在核验 `subtensor@91ecc5cc` 后确立统一链下需求规则：永久锁定 *70% 基础探索地板*（默认 `deb 25% + wheel 25% + ai_weights 10% + general_transfer 10%`），需求专项池硬封顶 *$c_"tot" = 30%$*，单域专项硬封顶 *$c_"dom" = 20%$*，单届最大变动限幅 *$plus.minus 5" pp"$* 且事前冻结仅对下一届生效；协议保留一键切回 N2 原版 `50% / 50%` 静态配置的能力。

验证者统一读取过去 $L$ 个已最终确认历史块快照（基于 `AlphaV2` / `TotalHotkeySharesV2` 状态根证明，时间平均遏制闪电借币）与冷钥签名偏好向量 $alpha_(u,d)$（满足 $sum_d alpha_(u,d) <= 1$ 防一票多投），*先跨钱包线性聚合领域净支持量 $S_d$，再施加半饱和凹变换*：
$ S_d = frac(1, L) sum_(tau=1)^L sum_(u in cal(U)_tau) E_u (tau) dot alpha_(u,d) (tau), quad r_d = c_"dom" dot frac(S_d, K + S_d) quad (K = 10","000" TAO") $ <eq-demand-agg>

$ a_d = cases(r_d \, & "若 " sum_j r_j <= c_"tot", c_"tot" dot frac(r_d, sum_j r_j) \, & "若 " sum_j r_j > c_"tot") , quad p_"gen" = b_"gen" + (c_"tot" - sum_d a_d) , quad sum_(d in cal(D)) p_d equiv 1 . $ <eq-demand-alloc>

当单届步长受 $plus.minus 5" pp"$ 约束且总和越过 $c_"tot"$ 时，仅对正向增量 $max(0, "clamped"_d - "prev"_d)$ 等比压缩，确保*任何领域在任意方向均不突破步长上限*。当仅 `ai_weights` 获支持时，@eq-demand-agg 与 @eq-demand-alloc 精确退化为 $p_"AI" (S_"AI") = 0.10 + 0.20 dot frac(S_"AI", K + S_"AI")$（$S=0 -> 10%$，$S=K -> 20%$，$S -> infinity -> 30%$，见图 2）。任何活跃评分科须具备 24 家独立新家族；若某域新题不足 24 家，协议延后该域开考并清零额外探索槽，不复制题目凑数。

#callout_box("命题 1", "拆分钱包精确不变性（Split-Wallet Invariance）", brand, brand_bg, brand_border)[
  设任一地址将其有效质押 $E_u$ 任意拆分为 $m$ 个子钱包 ${E_(u,1), dots, E_(u,m)}$ 且满足精确守恒 $sum_(k=1)^m E_(u,k) = E_u$ 与相同偏好 $alpha_(u,d)$。由于 @eq-demand-agg 在施加非线性饱和项 $S_d / (K + S_d)$ *之前* 已对所有钱包完成精确有理数线性求和，拆分前后 $S_d$、$r_d$、$a_d$、总预算 $p_d$ 及精确分数 Hamilton 取整探索槽均保持严格恒等（预算偏差 $equiv 0.000000%$，探索槽偏差 $equiv 0$；已在 `tests/test_api.py` 针对不可除尽的 $m=9$ 与 $m=100$ 回归验证）。*适用边界*：本性质旨在消除分身套利，不阻止单一大户在规则上限内将单域专项推至 20% 封顶；单一大户影响力由 20% 硬顶、5 pp 限速与未来盲测共同界定。
]

#figure(
  image("figures/fig2_mechanism_curves.svg", width: 92%),
  caption: [核心机制数学曲线。（a）有上限需求饱和曲线，展示 70% 基础探索地板、30% 单域硬封顶及拆钱包零偏差点；（b）M3 跨届边际归因曲线，标注经典解析算例（$d=0.94% -> 45.52%$）与抄袭零增收。],
)

== 双机制空缺回拨：规避 dTAO `MinerBurned` 门控死锁

审计 `RaoFoundation/subtensor@91ecc5cc1ee9`（`subnet_emissions.rs` L354–508、`mechanism.rs` L521–679、`emission_weights.rs` L71–77）并查询 2026-12-13 主网块 `9,711,091`（`specVersion=502`）证实：将空缺或未分配矿工权重长期投向 Owner 关联热钥会计入 `MinerBurned`，触发动态 TAO 排放的三次方 Hill 门控：
$ g(s) = frac(s, 1 + (theta / s)^3), quad theta approx 0.5619% . $ <eq-hill>

主网同块只读实测显示：*SN1 (Apex)* 因 `MinerBurned = 52.20%` 日 TAO 入池降至 `0.718 TAO/日`（0.020%），*SN13*（`70.90%`）降至 `0.023 TAO/日`；而 *SN114 (SOMA)* 配置自定义五槽 `[19% burn, 0% rec, 18% own, 30% val, 33% min]`，固定 `burn` 槽*不触发 `MinerBurned`（0.00%）*，稳定获得 `32.850 TAO/日`（0.913%）。单块截面虽不可单独推断宏观因果，但源码直接证实两条路径在 `MinerBurned` 会计口径上的本质差异。

因此，Diffgolf 采用 Subtensor 原生双机制执行层（`Mechanism 0 基础探索盘 ≥70%`、`Mechanism 1 活跃专项盘 ≤30%`，在 Yuma 下满足 `max_allowed_uids × 2 ≤ 256`）：每次换届由 `core/demand.py` 计算精确 `u16` 切分向量（和恒为 `65,535`），经 7,200 块（约 1 天）限频的 `sudo_set_mechanism_emission_split` 执行；当某专项无新突破或题源稀缺（`<24` 家）时，*事前将其专项比例回拨至 `Mechanism 0` 基础盘*；若全网全部领域均空缺，触发全空轮暂停机制并配合安全的固定 `burn+recycle ≤ 33%` 槽，避免将排放长期打入 Owner 热钥。

== 对抗博弈分析与配对评分演进

在红队压力测试中，跨期固定参考系下存在两类高阶博弈边界：（1）256 份零均值噪声受跨 4 批 10% 候选共因驱动时，模拟可获 `40.62%` 份额；当在位冠军相对外部基线 $A$ 存在 3% 逐题波动时，非配对打分可令噪声掠夺 `50.74%–65.74%`；（2）同一主体刻意构造 4 份负相关互补变体可解析获 `63.93%`。借鉴 *SN120 Affine*（`2026-12-06` 上线的配对 `is-better` SPRT 序列检验与单次入场烧毁 [6]）与 *SN56 Gradients*（`dedup_check.py` 开源代码去重 [5]），协议演进路线将把资格与净增评分切换为*逐题配对相对在位者 $B$*（红队模拟已将共享波动噪声压至 `0.00%`），并叠加不可退还提交成本与开源代码消融去重，形成联合防线。

// =========================================================================
// SECTION 3: MINER DESIGN
// =========================================================================
= 贡献者设计（Miner Design）

== 免常驻服务的开源提交接口与三级贡献梯度

借鉴 2026 年头部算法子网 *SN120 Affine* 的离线代码提交模式，Diffgolf 矿工（人类压缩工程师或受控 AI Coding/Search Agent）*无需维护 24/7 在线 HTTP 推理服务器*，只需在本地入场预检通过后提交不可变开源代码包与声明清单，由验证者按确认块哈希盲抽离线复跑。协议清晰区分三级贡献梯度：（1）*成熟算法移植*（Archive Patcher、BitX、ULPack 等）公开合入下届公共基线 $A$；（2）*受控策略/参数组合搜索*（如原型 Tab 4 的 12 步原子原语 × 后端网格）允许参赛但须在未来留出集稳定净胜；（3）*独立算法发明与跨领域元方法*通过消融与多域迁移获得跨届持续收益。

#academic_table(
  (1.18fr, 2.32fr, 2.1fr),
  (left, left, left),
  ([接口与约束项], [协议规格定义], [安全与可部署性说明]),
  (
    ([免常驻提交形态], [不可变开源代码包（Git Commit / Wasm 模块）+ 科目声明 + 本地预检清单（`subnet/miner.py`）], [借鉴 SN120 Affine 入场烧毁纪律：本地须先过 SHA-256 预检再上链，避免无效提交浪费注册槽。]),
    ([编码接口 I/O], [`(old_bytes, new_bytes, domain_id) → patch_bytes`（含 137 B 路由头）], [严格只读不透明字节；禁止网络访问、系统时钟、随机数与外挂预训练大模型权重。]),
    ([解码接口 I/O], [`(old_bytes, patch_bytes) → restored_bytes`], [硬门：`len(restored) == len(new)` 且 `SHA-256` 完全一致；1 bit 静默篡改得分严格归 `0.00%`。]),
    ([算力与吞吐红线], [无网隔离沙盒 + 固定内存/CPU 限额；演示筛选 `decode ≥ 80 MB/s`，生产目标 `≥ 500 MB/s–1 GB/s`], [实测 `zstd -19` 编码仅约 4 MB/s，无吞吐门槛会赛出不可部署的慢速冠军；生产采用库内链接 `libzstd`（全文件实测 `289.5 MB/s`）。]),
  ),
)

// =========================================================================
// SECTION 4: VALIDATOR DESIGN
// =========================================================================
= 评估者设计（Validator Design）

== 动态题源发现与确定性双节点复算

历史回放表明，静态白名单（如 260 包 npm）后半年首见家族衰减高达 85%。生产验证者因此采用*全注册表自动化发现 + 组织/构建链去重*（Debian 归档 + PyPI + 经 $>= 90$ 天历史与 OSI 开源许可过滤的 Hugging Face 衍生权重，防范免费账号刷题投毒）。抽样种子由 Bittensor 已最终确认块哈希确定性派生（见 `subnet/protocol.py`，已实连测试网最终块 `8,649,763` 哈希 `0xb020207c...`），确保企业与矿工事前均无法预知考题。

本仓库原型已实现*真实双独立验证者复算*（`demo/server.py`）：`Validator A` 与 `Validator B` 分别独立从原始补丁字节执行两次完整解码、SHA-256 核验与 `S7 + M12 + M3` 计分，各自生成权重行摘要后比对一致性；通过故障注入回归测试证实，任何候选一旦出现 1 bit 解码偏差即刻归零（`0.00%`）。

== 验证者激励对齐与有界复算开销

+ *确定性加密真值*：呼应 *SN19 BlockMachine* 与 *SN75 Hippius* 引领的 2026 Bittensor 趋势——从主观打分转向可加密复验的确定性真值——Diffgolf 的逐字节 SHA-256 校验零主观性、单核高速可复算，并可随时注入极低成本的 1-bit 篡改金丝雀样本瞬间识别偷懒验证者。
+ *盲投防抄票（CRv4）与 Yuma3 边界*：验证者通过 Subtensor 时间锁加密（CRv4）提交权重遏制后手抄票。数值算例表明，即便 3/4 等权验证者诚实，1 名滞后或恶意节点仍可令目标矿工获得 `+23.93%` 相对通胀，因此须叠加公开复算日志与偏差告警。
+ *Pareto 前沿有界复测*：将历史复测档案库封顶于 $M <= 16$，使第 20 届单验证者算力从无界库的 `14,208` 核时降至 `2,688` 核时（节省 *81.1%*）。

// =========================================================================
// SECTION 5: BUSINESS LOGIC & MARKET RATIONALE
// =========================================================================
= 业务逻辑与市场依据（Business Logic & Market Rationale）

== 生态定位对比与设计取舍

我们对照固定 Commit 源码核验了直接竞品，并参考 2026 年头部 Bittensor 子网的运行机制，明确任务边界与设计取舍（见表 1）：

#figure(
  kind: table,
  caption: [2026 Bittensor 代表子网与传统方案的任务边界及设计取舍对比。],
  academic_table(
    (1.12fr, 1.52fr, 1.62fr, 1.44fr),
    (left, left, left, left),
    ([子网 / 方案], [真实源码 / 公开事实], [核心局限与任务区隔], [Diffgolf 的吸收或差异化]),
    (
      ([SN1 Apex [4]], [仅收 ≤32 MB ONNX 下一字节预测器，固定熵编码器，静态 Wiki 文本；块 `9,711,091` `MinerBurned=52.2%` → `0.718 TAO/日`], [不做版本增量、不接可执行编解码器、静态文本易饱和且陷入高烧毁死锁], [面向未来真实软件与 AI 权重版本增量，采用双机制回拨规避高 `MinerBurned`]),
      ([SN56 Gradients [5]], [有损模型量化锦标赛（`W2A16/W3A16` + 损失预算惩罚）；含开源 `dedup_check.py`], [有损精度变化不可用于合规审计与逐字节无损分发], [坚持 100% 逐字节 SHA-256 无损硬门；吸收其开源代码去重审计]),
      ([SN120 Affine [6]], [免常驻一次性提交 + 入场单次烧毁 + `2026-12-06` 配对 `is-better` SPRT 序列检验], [聚焦 LLM 推理蒸馏而非无损压缩], [*核心借鉴*：引入离线代码预检提交、入场烧毁与配对相对在位者 $B$ 演进]),
      ([SN64 Chutes / SN19 / SN110 [7]], [真实法币/API 收入驱动公开市场 Alpha 回购，契合 2026 `Taoflow` 净流入排放模型], [Chutes 为 TEE 算力租赁，无算法发现竞赛], [*商业借鉴*：Phase 2–3 企业净省分成对接透明 Alpha 回购，不把质押视作收入]),
      ([SN62 Ridges AI / SN5 Hone], [隔离容器自动化评测开源代码与 AI Agent 提交], [聚焦软件工程任务解决], [验证人类与 AI Agent 同台沙盒评测的可行性]),
      ([自研 / Kaggle / 悬赏], [归属明确、资金直达率高（80%–93%）；Kaggle Featured 托管费约 \$100k], [单次静态榜易过拟合、赛后停更；同预算四方对照尚待实证], [以无资金前瞻验证先行，持续净突破成立后再启动生产主网]),
    ),
  ),
)

== 单位经济模型与分阶段落地路线

不同数据模态的带宽经济性存在量级差异，我们在统一计价单位下测算买方支付意愿：
- *小体积软件包的经济边界*：在 N2 后两季 1,146 对软件更新（37.30 MB）上再省 3%，每 1,000 台设备按边缘蜂窝计费 `$0.03/MB`（`$30/GB`）省 `$33.57`，按云 CDN `$0.03/GB` 仅省 `$0.0336`——单靠小包带宽费难以支撑独立子网。
- *超大规模 AI 权重分发的复合支付意愿*：按 AWS S3 Standard `$0.023/GB/月` 计，50,000 份 70B BF16 检查点（每份约 140 GB，总计 7 PB）仅纯对象存储多省 1.51%–5% 即年省约 `$2.91万–$9.66万`；更强的支付意愿来自三项叠加：① 超大规模模型与容器注册表的存储 + 跨区出网总账单（HF Xet `$18/TB/月`、CDN `$0.01–$0.05/GB`）；② *高速无损解码（≥ 1 GB/s）缩短 GPU 集群弹性扩容冷启动的昂贵算力闲置时间*；③ 跨机构开源算法持续积累，降低各平台重复自研开销。

*分阶段稳健落地路线*：
+ *Phase 1（0–3 个月 · 开源公测基准与测试网验证）*：开源全部强基线（含 `bitx`、`ulp_zigzag` 与吞吐红线）并在 Bittensor 测试网完成全流程验证，检验在公开强基线之上能否持续产出 $>= 3%$ 可高速部署的新突破。
+ *Phase 2（3–9 个月 · 按净省分成商业试点）*：与 1–2 家模型平台或云存储团队开展按核验净省分成（示例试报价为净省 10%）的托管试点，验证商业复购并将部分收入路由至公开 Alpha 回购，实测收入向排放的传导效果。
+ *Phase 3（9–18 个月 · 生产级双机制主网与通用元方法生态）*：当 Phase 1–2 证实持续新突破与外部现金流覆盖注册锁仓（主网块 `9,711,091` 快照约 150 TAO，动态浮动）与验证成本后，正式上线生产主网，并逐步拓展至 OCI 容器、科学浮点数据与自动元压缩器。

// =========================================================================
// SECTION 6: SYSTEM ARCHITECTURE & WORKFLOWS
// =========================================================================
= 系统架构与工作流（System Architecture & Workflows）

图 3 串联了 Diffgolf 从链下自适应需求路由、免常驻开源提交、双验证者确定性复算到 Bittensor Subtensor v502 链上结算的八步全流程，并显式标出链下协议约定与链上原生权限的信任边界。

#figure(
  image("figures/fig3_architecture_whitepaper.svg", width: 96%),
  caption: [Diffgolf 链下统一规则与确定性评测 — Bittensor Subtensor v502 链上结算八步系统架构图。],
)

== 链上/链下权限边界与 Localnet 实链验证

除实连公开测试网读取最终块 `8,649,763`（创建费 `1.0 tTAO`）外，我们已在官方 Rao Foundation `Subtensor Localnet`（`4.0.0-dev-91ecc5cc1ee`，`spec_version=502`）用 `bittensor 11.3.11` 与 `btcli` 跑通 *30 笔真实链上交易*（`subnet/e2e_localnet.py`，完整证据见 `docs/localnet_e2e_evidence.json`），逐项核验链上原生权限边界（见表 2）。

#figure(
  kind: table,
  caption: [Subtensor v502 链上原生权限约束与 `NetUID 2` 30 笔 Localnet 实链验证结果。],
  academic_table(
    (1.12fr, 2.02fr, 2.56fr),
    (left, left, left),
    ([层次与模块], [链上原生强制（Subtensor v502）], [实链端到端验证（Localnet + Testnet）]),
    (
      ([身份与双机制], [动态锁仓（主网约 150 TAO；测试网实测 `1.0 tTAO`）、`max_uids × mechanisms ≤ 256`], [Localnet 实测 *`NetUID 2` (`Diffgolf`)*：`TrimSubnet(128)` + `SetMechanismCount(2)` + `split=[58981, 6554]`（`90%/10%`），经 `btcli` 精确读回。]),
      ([承诺与路由], [`SetChannelCommitment`、`AlphaV2` 状态根与 7,200 块双机制限频], [3 名矿工将 SmolLM2 BF16 补丁摘要上链并经 `btcli commitments show` 读回；70/30 上限与拆钱包 0 误差通过全部 25 项回归测试。]),
      ([复验与结算], [CRv4、Yuma3 裁剪与五槽硬界（`miner ≥ 33%`, `burn+rec ≤ 33%`）], [Localnet *30 笔交易* Yuma 结算：`ULP 96.416% (3.953 α)`、`BitX 3.583% (0.147 α)`、*1-bit 篡改与 Owner 均严格 `0.000 α`*；公开测试网已实连读取块 `8,649,763`。]),
    ),
  ),
)

// =========================================================================
// SECTION 7: SCOPE, PRIOR ART & LIMITATIONS
// =========================================================================
#pagebreak()
= 研究范围、先例归属与局限性（Scope, Prior Art & Limitations）

为便于同行评审与工程复现，本节集中记录本文的三阶段工作溯源、既有学术与开源先例归属、当前部署边界与停止条件。

#figure(
  kind: table,
  caption: [三阶段工作溯源清单（赛前研究归档与本次深圳现场交付清晰区隔）。],
  academic_table(
    (1.32fr, 2.68fr, 1.7fr),
    (left, left, left),
    ([归属阶段], [核心工作内容], [可核验证据]),
    (
      ([1. 赛前 N2 冻结基线], [1,641 对真实软件更新实测（968 `wheel` + 673 `deb`）、`S7 + M12 + M3` 规范、51 项既有研究测试、公开工具补齐与反例分析], [外部冻结归档 `SHA256SUMS` 307/307 完好、`verify.py` 全通过]),
      ([2. 赛前强化调研], [串行赛历重算、主网块 `9,711,091` 只读 RPC 审计（SN1/13/56/114）、4 对真实 Apache-2.0 `SmolLM2` / `pythia` 全文件实测与红队消融], [离线全文件实测日志与主网只读 RPC 记录]),
      ([3. 深圳现场新增交付], [有上限需求调节与双机制引擎、离线微样例编解码与 1-bit 篡改拦截、双验证者交互 MVP、Bittensor v11 脚手架与 Localnet 30 笔实链验证、25 项回归测试与本白皮书], [本开源仓库代码、锁文件、`localnet_e2e_evidence.json`]),
    ),
  ),
)

#callout_box("研究边界与局限性", "先例归属、结算口径与停止条件", ochre, ochre_bg, ochre_border)[
  + *公开工具与学术先例归属*：N2 后两季 1,146 对历史软件更新补齐现有公开专用工具（Google Archive Patcher + `zstd`、`debdelta`）后从 `190.17 MB` 降至 `37.30 MB`（`-80.39%`），该降幅归功于既有公开工具；`ulp_zigzag_bp` 对应 2026-10 公开论文 *ULPack*（`arXiv:2610.14184`）[8]。两者在 Diffgolf 中均作为公共起跑线 $A$，不计作子网原创或矿工新增贡献。
  + *当前部署与商业边界*：链上端到端验证已在官方本地 `Subtensor Localnet`（`NetUID 2`, `spec_version=502`）完成 30 笔交易与 Yuma 结算，并实连公开测试网读取最终块 `8,649,763`；公开 Bittensor 主网与测试网尚未注册付费 NetUID。文中模型托管平台与按净省分成报价属典型行业算例与待验证商业假设，当前无已签约客户或商业回款。
  + *协议权重与实收排放口径*：文中 `45.5189%`、`22.7595%` 等指标为验证者协议层建议份额；链上实收 Alpha 另受 Yuma3 质押中位裁剪、验证者分布与动态 TAO 池流动性影响。同时，链上质押不自动赋予研发投票权，需求调节属基于最终确认块 `AlphaV2` 状态根的链下共识约定。
  + *理性治理停止条件*：Phase 1 开源公测期间，若在包含 `bitx` 与 `ulp_zigzag` 的强基线之上连续两季未出现满足吞吐门槛的可复用净突破，项目应退回按需公开悬赏，避免长期空转维持常驻主网。
]

// =========================================================================
// REFERENCES (Academic Whitepaper Bibliography)
// =========================================================================
#v(4pt)
#heading(level: 1, numbering: none)[参考文献与固定源码版本（References）]

#set text(size: 8.0pt, fill: ink)
#set par(leading: 0.56em, spacing: 0.26em, justify: false)

#enum(
  numbering: "[1]",
  tight: true,
  spacing: 0.38em,
  [S. Nakamoto. *Bitcoin: A Peer-to-Peer Electronic Cash System*. 2008. `bitcoin.org/bitcoin.pdf`],
  [Y. Rao, J. Steeves, A. Shaabana, D. Attevelt. *Bittensor: A Peer-to-Peer Intelligence Market*. Opentensor Foundation. `bittensor.com/whitepaper`],
  [Opentensor / RaoFoundation. *Subtensor v502 Source Audit* (`mechanism.rs`, `emission_weights.rs`, `subnet_emissions.rs`, `stake_utils.rs`). Pinned Commit `91ecc5cc1ee9`; Mainnet Block `9,711,091` & Testnet Block `8,649,763` (`2026-12-13`).],
  [Macrocosmos. *Apex Wiki Compression Competition* (`spec.yaml`, `referee/scoring.py`). Pinned Commit `221795da1c91`.],
  [Gradients AI. *G.O.D Miner Compression & Deduplication* (`docs/miner_compression.md`, `dedup_check.py`). Pinned Commit `aa1d06259af6`.],
  [Affine Foundation. *SN120 Affine v2 Protocol: Axon-less Submission, Intake Burn & Paired SPRT `is-better` Test*. `github.com/AffineFoundation/affine`, Dec 2026.],
  [SubConnect & FalconX Research. *State of Bittensor Taoflow Mechanics & Subnet Revenue Index (SN64 Chutes, SN19 BlockMachine, SN110 Green Compute)*. 2026.],
  [*ULPack*: Ordered Floating-Point Integer Mapping & ZigZag Lossless Model Delta Compression. `arXiv:2610.14184`, Oct 2026.],
  [*ZipLLM*: Systematic Analysis of 3,048 Full-Parameter Fine-Tuned Open Models and Weight Compression. NSDI ’26.],
  [Diffgolf N2 Frozen Research Archive. *1,641 Real Software Update Pairs (`wheel`/`deb`), S7+M12+M3 Specification & Verification Suite*. 307 files SHA-256 verified untouched.],
)
