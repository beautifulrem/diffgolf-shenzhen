// Diffgolf Academic Whitepaper & Shenzhen Track 1 Official Proposal
// Typeset in Typst 0.15 — Inspired by Bitcoin (Nakamoto 2008) & Bittensor (Rao et al.) Whitepapers
// Structured strictly to the 6 official modules of 2026 Shenzhen Proof of Intelligence AI Ideathon (Track 1)

#set document(
  title: "Diffgolf：面向软件与 AI 模型无损增量更新的开放算法发现子网",
  author: "Diffgolf (Beautifulremi)",
)

#set page(
  paper: "a4",
  margin: (top: 2.0cm, bottom: 1.95cm, left: 2.1cm, right: 2.1cm),
  header: context {
    if counter(page).get().first() > 1 [
      #set text(size: 8pt, fill: rgb("#64748B"), font: ("PingFang SC", "New Computer Modern"))
      #grid(
        columns: (1fr, 1fr),
        align(left)[Diffgolf Whitepaper · Bittensor Track 1 Proposal],
        align(right)[2026 深圳 Proof of Intelligence AI Ideathon],
      )
      #v(-4pt)
      #line(length: 100%, stroke: 0.4pt + rgb("#CBD5E1"))
    ]
  },
  footer: context {
    set text(size: 8pt, fill: rgb("#64748B"), font: ("New Computer Modern", "PingFang SC"))
    line(length: 100%, stroke: 0.4pt + rgb("#CBD5E1"))
    v(-3pt)
    grid(
      columns: (1fr, auto),
      align(left)[严格区分实测、源码核验与商业假设 · 无虚构主网部署或订单],
      align(right)[第 #counter(page).display() 页 / 共 #counter(page).final().first() 页],
    )
  },
)

#set text(
  font: ("New Computer Modern", "Songti SC", "STSong", "PingFang SC"),
  size: 9.75pt,
  fill: rgb("#111827"),
  lang: "zh",
)
#set par(justify: true, leading: 0.72em, spacing: 0.8em)
#set math.equation(numbering: "(1)", number-align: right + horizon)
#show math.equation: set text(font: ("New Computer Modern Math", "New Computer Modern", "Songti SC"), size: 10pt)

#show heading.where(level: 1): it => {
  v(1.1em, weak: true)
  block(breakable: false)[
    #set text(font: ("PingFang SC", "New Computer Modern"), size: 12.5pt, weight: "bold", fill: rgb("#0F172A"))
    #it
    #v(-5pt)
    #line(length: 100%, stroke: 0.8pt + rgb("#0F172A"))
    #v(2pt)
  ]
}

#show heading.where(level: 2): it => {
  v(0.85em, weak: true)
  block(breakable: false)[
    #set text(font: ("PingFang SC", "New Computer Modern"), size: 10.6pt, weight: "bold", fill: rgb("#1E3A8A"))
    #it
  ]
}

#show raw.where(block: false): it => box(
  fill: rgb("#F1F5F9"),
  inset: (x: 3pt, y: 1pt),
  outset: (y: 1pt),
  radius: 2pt,
  text(font: ("Menlo", "PingFang SC"), size: 8.6pt, fill: rgb("#0F172A"), it),
)

// Helper environments: Proposition & Remark (academic whitepaper boxes)
#let theorem_box(kind, title, accent, bg, body) = block(
  width: 100%,
  fill: bg,
  stroke: (left: 2.2pt + accent, top: 0.4pt + rgb("#E2E8F0"), right: 0.4pt + rgb("#E2E8F0"), bottom: 0.4pt + rgb("#E2E8F0")),
  inset: (x: 11pt, y: 8pt),
  radius: (right: 2pt),
  breakable: false,
)[
  #text(font: ("PingFang SC", "New Computer Modern"), weight: "bold", size: 9.5pt, fill: accent)[#kind（#title）]
  #v(2pt)
  #set text(size: 9.4pt)
  #body
]

// Booktabs-style clean academic table helper
#let academic_table(columns, aligns, headers, rows) = {
  set text(size: 8.6pt)
  set par(justify: false, leading: 0.62em)
  show raw.where(block: false): it => box(
    fill: rgb("#F1F5F9"),
    inset: (x: 2.5pt, y: 0.8pt),
    radius: 2pt,
    text(font: ("Menlo", "PingFang SC"), size: 7.7pt, fill: rgb("#0F172A"), it),
  )
  table(
    columns: columns,
    align: aligns,
    inset: (x: 6pt, y: 4pt),
    stroke: (x, y) => (
      top: if y == 0 { 1.1pt + rgb("#0F172A") } else if y == 1 { 0.6pt + rgb("#334155") } else { none },
      bottom: if y == rows.len() { 1.1pt + rgb("#0F172A") } else if y > 0 { 0.3pt + rgb("#E2E8F0") } else { none },
    ),
    fill: (_, y) => if y == 0 { rgb("#F8FAFC") } else { none },
    ..headers.map(h => text(font: ("PingFang SC", "New Computer Modern"), weight: "bold", fill: rgb("#0F172A"), h)),
    ..rows.flatten(),
  )
}

// =========================================================================
// TITLE BLOCK (Bitcoin / Bittensor Whitepaper Aesthetic)
// =========================================================================
#align(center)[
  #text(font: ("PingFang SC", "New Computer Modern"), size: 8.5pt, fill: rgb("#059669"), weight: "bold", tracking: 1.2pt)[
    2026 深圳 PROOF OF INTELLIGENCE AI IDEATHON · TRACK 1: BUILD A SUBNET
  ]
  #v(6pt)
  #text(font: ("PingFang SC", "New Computer Modern"), size: 19pt, weight: "bold", fill: rgb("#0F172A"))[
    Diffgolf：面向软件与 AI 模型无损增量更新的\ 开放算法发现子网
  ]
  #v(5pt)
  #text(font: ("New Computer Modern", "Songti SC"), size: 10.5pt, style: "italic", fill: rgb("#475569"))[
    A Peer-to-Peer Lossless Delta Compression Discovery Market with Capped Adaptive Demand Steering
  ]
  #v(10pt)
  #text(font: ("PingFang SC", "New Computer Modern"), size: 10pt, weight: "bold", fill: rgb("#0F172A"))[
    团队：Diffgolf　·　成员：Beautifulremi
  ]
  #v(2pt)
  #text(font: ("Menlo", "PingFang SC"), size: 8.5pt, fill: rgb("#475569"))[
    github.com/beautifulrem/diffgolf-shenzhen　|　2026 年 12 月 13 日 · 深圳
  ]
]

#v(8pt)
#pad(x: 1.0cm)[
  #line(length: 100%, stroke: 0.7pt + rgb("#0F172A"))
  #v(4pt)
  #align(center)[#text(font: ("PingFang SC", "New Computer Modern"), size: 9.8pt, weight: "bold")[摘　要（Abstract）]]
  #v(2pt)
  #set text(size: 9.2pt)
  #par(leading: 0.72em)[
    软件发行包与大语言模型检查点的高频版本迭代正在产生海量的**逐字节无损（bit-exact）**分发成本。商业机构因业务边界各自为营——例如 Firefox 浏览器团队不会去研发 AI 模型权重的无损增量压缩，大模型平台亦无动力打磨系统软件包的容器对齐差分——导致通用无损压缩算法与跨领域元方法长期缺乏共享评测与持续复利。本文提出 **Diffgolf**，一个构建于 Bittensor 生态的开放无损压缩算法发现子网。其核心由三项机制耦合而成：（1）继承冻结研究 N2 的 `S7 + M12 + M3` 协议，坚持**先封程序、后抽未来真实数据**，以 100% 逐字节 SHA-256 精确还原为硬门，按连续两批复测与指数衰减 $(b'/b)^64$ 归因边际净节省；（2）**有上限多领域自适应需求调节**，允许模型平台通过可核历史质押快照（`AlphaV2`）表达方向偏好，但永久锁死 70% 基础探索地板、单域专项封顶 20%、聚合先于饱和以精确免疫拆分钱包套利；（3）吸收 SN120 Affine（无 Axon 一次性提交与入场预检）、SN64 Chutes（Taoflow 商业回购）及 `subtensor@91ecc5cc` 主网块 `9,711,091` 实证，设计原生双机制空档回拨护栏以规避 `MinerBurned` 三次方 Hill 门控死锁。在真实 Apache-2.0 `SmolLM2-135M Base→SFT` 全文件实测中，公开纳入基线的有序整数 ZigZag 方案较工业强基线 BitX 再净省 `+8.10%`（解码 `289.5 MB/s`，冷端开销 `0.15%`）。本文同时交付完全离线可复算 MVP 与 Bittensor v11 测试网脚手架（已实时锚定测试网块 `8,649,763`），并严格披露学术先例与残余攻击边界。
  ]
  #v(3pt)
  #text(size: 8.5pt, fill: rgb("#475569"))[*关键词*：Bittensor 子网；无损增量压缩；AI 权重分发；未来盲测；有上限需求调节；`MinerBurned` 护栏]
  #v(4pt)
  #line(length: 100%, stroke: 0.7pt + rgb("#0F172A"))
]

#v(6pt)

// =========================================================================
// SECTION 1: INTRODUCTION
// =========================================================================
= 1. 引言（Introduction）

== 1.1 具体客户痛点：密集权重与高频软件更新的“逐字节无损”盲区

设想一家类似 Hugging Face 的开源模型托管与推理平台，每日需存储并向全球 GPU 节点分发数千个衍生微调模型与训练检查点（*明确声明：此为典型假设商业案例，当前无已签客户或付款承诺*）。根据 NSDI ’26 *ZipLLM* 调研，公开社区已沉淀超过 3,048 个完整参数微调模型 [9]。在版本回溯、合规审计、确定性推理复现与安全供应链校验场景下，平台必须**逐字节无损还原（Bit-Exact SHA-256）**目标 `safetensors` 文件——既不能用有损量化（如 FP8/W2A16）冒充无损，也无法强求所有全参数微调退化为 LoRA。

现有工业方案在此场景下存在显著结构性空白：

+ **内容定义分块去重在密集浮点更新上完全失效**：Hugging Face Xet 采用约 64 KiB 内容定义分块去重（CDC），对未改块极为高效，但全参数梯度步会微扰几乎每一个 64 KiB 块。我们在 3 对真实 Apache-2.0 `EleutherAI/pythia`（合计 117.29 MB）检查点上实测 64 KiB 固定分块去重代理，块命中率为 **`0 / 1,791`（0.00%）**，退化为普通独立压缩。
+ **工业强基线之上仍存在可部署的真实算法红利**：在真实 Apache-2.0 BF16 Base→SFT 对 `HuggingFaceTB/SmolLM2-135M → Instruct`（269.06 MB 全文件）上，扣除独立字节平面转置（ZipNN 类无旧文件基线，已省 28.56%）与工业逐张量 XOR 差分（`bitx_xor_bp`，再省 20.36%）后，仅引入有序整数 ZigZag 模差（`ulp_zigzag_bp`，与 2026-10 公开论文 *ULPack* [8] 同谱系），在实用 `zstd -3` 档位下仍可较 `bitx_xor_bp` 再净省 **`+8.10%`（12.39 MB）**，单核编码 `320.3 MB/s`、解码 `289.5 MB/s`；全文件冷端自带独立 C/Wasm 解码器（`+200 KiB` 情景估算）仅占总交付体积 **`0.15%`**，彻底突破此前小软件包冷端不可行的经济瓶颈（见图 1）。

#figure(
  image("figures/fig1_smollm2_bars.png", width: 84%),
  caption: [真实 Apache-2.0 `SmolLM2-135M Base→SFT`（269.06 MB）逐字节无损实测对比。`ulp_zigzag_bp` 公开披露 ULPack 先例并直接纳入下一届强基线 $A$，悬赏全网矿工与 AI Agent 持续超越。],
)

== 1.2 打破商业孤岛：从增量压缩走向通用无损算法与元方法

商业机构天然受业务边界切割而各自为营：**你不可能指望 Firefox 浏览器团队去研发 AI 模型权重的无损增量压缩，也很难指望大模型平台去打磨 Debian/Python 软件包的容器对齐差分**。传统巨头虽具备研发通用算法的能力，但缺乏跨行业共享的盲测题库与持续复利激励。Diffgolf 交付的稀缺商品并非“一次性压缩文件”，而是**经未来未见数据连续复验、开源可审计、可跨版本复用的无损算法及其自动组合元方法**。在统一客观度量（完整交付字节数 + 100% SHA-256 精确还原 + 解码吞吐红线）下，不同数据域底层共享的容器感知、字节平面、有序映射与熵编码原语得以开放沉淀与跨域迁移。

#theorem_box("注记 1", "三栏溯源披露与学术诚信红线", rgb("#0369A1"), rgb("#F0F9FF"))[
  为确保评审透明，严格区分三阶段工作：（1）*赛前冻结 N2 基线*：1,641 对软件更新（968 `wheel` + 673 `deb`）、`S7+M12+M3` 规范、51 项既有测试，其中后两季 1,146 对补齐公开工具（Google Archive Patcher + `debdelta`）从 `190.17 MB` 降至 `37.30 MB`（`-80.39%`）——**此降幅归功于现成公开工具，绝非 Diffgolf 发明或客户回款**；（2）*赛前强化调研*：4 对真实模型全文件实测与主网块 `9,711,091` 只读 RPC 审计；（3）*深圳现场新增*：离线微样例编解码与 1-bit 篡改拦截、多领域有上限需求调节与双机制回拨、真实双验证者离线 MVP、Bittensor v11 测试网脚手架（`subnet/`）、24 项回归测试与本白皮书。`ulp_zigzag_bp` 诚实归功 ULPack 先例，仅作为开源公开基线。
]

// =========================================================================
// SECTION 2: INCENTIVE & MECHANISM DESIGN
// =========================================================================
= 2. 激励与机制设计（Incentive & Mechanism Design）

Diffgolf 保留冻结 N2 经数学验证的 `S7 + M12 + M3` 跨届边际归因主干，并新增两项核心协议组件：**（A）有上限多领域自适应需求调节**，以及 **（B）面向 Bittensor dTAO `MinerBurned` 死锁的原生双机制资金护栏**。

== 2.1 入库门控（S7）、连续复测（M12）与跨届归因（M3）

**完整交付成本定义**：对任一测试题 $i$，设接收端已有旧件，候选程序提交载荷 $P_i$，则完整交付字节数包含 137 B 固定协议路由头 $H_"route"$、载荷长度 $|P_i|$、相对预装基线的新增解码器开销 $|D_i^"extra"|$（P0 预装模式为 0，P1 冷端模式计入真实估算）及额外依赖 $|E_i|$：
$ C_i = H_"route" + |P_i| + |D_i^"extra"| + |E_i| . $ <eq-cost>

**先封程序、后出未来考题**：矿工在时刻 $T$ 冻结不可变开源代码包后，验证者观察未来 4 个有效 10 日窗（最多等待 6 窗），在每科 12 个难度格内独立抽取 24 个上游家族（含 8 个首见家族）。候选程序必须先通过 **`S7` 硬门**：（i）24 题 **100% 逐字节 SHA-256 精确还原**（任意 1 bit 偏差或长度不符，整科得分即刻归零）；（ii）相对外部强基线 $A$ 至少 21/24 题各省 $>= 0.5%$，满足每 6 题窗 $>= 4/6$ 命中、去峰均值 $>= 0.5%$ 及首见家族 $>= 6/8$（每窗 $>= 1/2$）。对外部强基线 $A$ 判入库资格，对含既有同科档案的 $B$ 判净增量（禁止候选与自身比较）。

**`M12` 去峰与双批取小**：设第 $w in {1,2,3,4}$ 个 6 题窗内各题带符号节省率为 $s_(w,j) = 1 - C_(w,j) / A_(w,j)$，去掉单窗最有利 1 题后求均值 $overline(s)_w^"trim"$；单批得分 $S_t$ 取最弱窗与全科总字节净节省率的较小值（下界为 0），且同一程序 $p$ 必须在相邻两批独立未来面板均成立：
$ S_t (p) = max(0, thin min(min_(w=1..4) overline(s)_w^"trim", thin 1 - frac(sum_(i=1)^24 C_i, sum_(i=1)^24 A_i))), quad D(p) = min(S_(t-1) (p), thin S_t (p)) . $ <eq-m12>

**`M3` 跨届指数稀释（$gamma = 64$）**：从相对成本前沿 $b_0 = 1$ 出发，每届仅选唯一最优整科代表（按不可变提交 ID 绑定历史身份，防止 UID 复用非法继承份额）。当新纪录 $b' = 1 - D(p) < b$ 诞生时，总可分配预算函数 $V(b)$ 与既有份额衰减因子 $r$、新纪录边际新增份额 $Delta w$ 严格定义为：
$ V(b) = min(1, thin frac(1 - b, 0.05)), quad r = (frac(b', b))^64, quad Delta w = V(b') - r thin V(b) . $ <eq-m3>

*经典手算锚点*：设每题外部基准 $A = 100","000" B"$，老冠军 $B = 90","000" B"$（$b=0.90, V(b)=1$），后来者在两批未来面板均稳定压至 $89","150" B"$（$b'=0.8915$，相对老冠军再省 $d = 0.9444%$）。旧份额乘 $r = (89150/90000)^64 = 0.544811$，后来者获科内建议份额 $Delta w = 1 - r = bold(45.5189%)$；若仅改进 `wheel` 科、另一科归原作，则全域建议份额为 **`22.7595%`**（*注：此为协议层建议权重，经 Yuma3 裁剪与 AMM 结算后不等同于实收 Alpha*）。若抄袭者复现 $89","150" B"$ 或第一批过拟合 12%、第二批退化至 8%（$D=8% < 10%$），新增份额均严格为 **`0.0000%`**。

== 2.2 有上限多领域自适应研发方向调节

为响应“允许资金雄厚的模型平台（如假设的 Hugging Face 场景）通过质押引导出题偏向 AI 模型，但防止资本绑架通用研究”的核心诉求，我们在核验 `subtensor@91ecc5cc` 后确立统一链下需求规则：永久锁定 **70% 基础探索地板**（默认 `deb 25% + wheel 25% + ai_weights 10% + general_transfer 10%`），需求专项池硬封顶 **$c_"tot" = 30%$**，单域专项硬封顶 **$c_"dom" = 20%$**，且单届最大变动限幅 **$plus.minus 5" pp"$**、事前冻结仅对下一届生效，并支持一键切回 N2 原版 `50% / 50%`。

验证者统一读取过去 $L$ 个已最终确认历史块快照（基于 `AlphaV2` / `TotalHotkeySharesV2` 状态根证明，时间平均遏制闪电借币）与冷钥签名偏好向量 $alpha_(u,d)$（满足 $sum_d alpha_(u,d) <= 1$ 防一票多投），**先跨钱包线性聚合领域净支持量 $S_d$，再施加半饱和凹变换**：
$ S_d = frac(1, L) sum_(tau=1)^L sum_(u in cal(U)_tau) E_u (tau) dot alpha_(u,d) (tau), quad r_d = c_"dom" dot frac(S_d, K + S_d) quad (K = 10","000" TAO") $ <eq-demand-agg>

$ a_d = cases(r_d \, & "若 " sum_j r_j <= c_"tot", c_"tot" dot frac(r_d, sum_j r_j) \, & "若 " sum_j r_j > c_"tot") , quad p_"gen" = b_"gen" + (c_"tot" - sum_d a_d) , quad sum_(d in cal(D)) p_d equiv 1 . $ <eq-demand-alloc>

当单届步长受 $plus.minus 5" pp"$ 约束且总和越过 $c_"tot"$ 时，仅对正向增量 $max(0, "clamped"_d - "prev"_d)$ 等比压缩，确保**任何领域在任意方向均不突破步长上限**。当仅 `ai_weights` 获支持时，@eq-demand-agg 与 @eq-demand-alloc 精确退化为 $p_"AI" (S_"AI") = 0.10 + 0.20 dot frac(S_"AI", K + S_"AI")$（$S=0 -> 10%$，$S=K -> 20%$，$S -> infinity -> 30%$，见图 2）。任何活跃评分科严格要求 24 家独立新家族；若某域新题不足 24 家，宁可延后开考并清零额外探索槽，**绝不复制题目凑数**。

#theorem_box("命题 1", "拆分钱包精确不变性（Split-Wallet Invariance）", rgb("#059669"), rgb("#ECFDF5"))[
  设任一地址将其有效质押 $E_u$ 任意拆分为 $m$ 个子钱包 ${E_(u,1), dots, E_(u,m)}$ 且满足精确守恒 $sum_(k=1)^m E_(u,k) = E_u$ 与相同偏好 $alpha_(u,d)$。由于 @eq-demand-agg 在施加非线性饱和项 $S_d / (K + S_d)$ *之前* 已对所有钱包完成精确有理数线性求和，拆分前后 $S_d$、$r_d$、$a_d$、总预算 $p_d$ 及精确分数 Hamilton 取整探索槽均保持严格恒等（预算偏差 $equiv 0.000000%$，探索槽偏差 $equiv 0$；已在 `tests/test_api.py` 针对不可除尽的 $m=9$ 与 $m=100$ 回归验证）。*诚实边界*：本性质不能阻止单一巨鲸合法将单域推至 20% 专项上限，亦不能消除质押同时参与共识的耦合风险——后者靠 20% 硬顶、5 pp 限速、未来盲测及显式链下约定披露共同约束。
]

#figure(
  image("figures/fig2_mechanism_curves.png", width: 90%),
  caption: [核心机制数学曲线。（a）有上限需求饱和曲线，展示 70% 基础地板与 30% 单域封顶；（b）M3 跨届边际归因曲线，标注 N2 经典手算锚点（$d=0.94% -> 45.52%$）与抄袭零增收。],
)

== 2.3 基于 `subtensor@91ecc5cc` 源码与主网实证的防 `MinerBurned` 护栏

亲自审计 `RaoFoundation/subtensor@91ecc5cc1ee9`（`subnet_emissions.rs` L354–508、`mechanism.rs` L521–679、`emission_weights.rs` L71–77）并查询 2026-12-13 主网块 `9,711,091`（`specVersion=502`）证实：将空缺或未分配矿工权重长期投向 Owner 关联热钥会计入 `MinerBurned`，触发动态 TAO 排放的三次方 Hill 门控：
$ g(s) = frac(s, 1 + (theta / s)^3), quad theta approx 0.5619% . $ <eq-hill>

主网同块实测显示：**SN1 (Apex)** 因 `MinerBurned = 52.20%` 日 TAO 入池跌至 `0.718 TAO/日`（0.020%），**SN13**（`70.90%`）跌至 `0.023 TAO/日`；而 **SN114 (SOMA)** 配置自定义五槽 `[19% burn, 0% rec, 18% own, 30% val, 33% min]`，固定 `burn` 槽**不触发 `MinerBurned`（0.00%）**，稳定获得 `32.850 TAO/日`（0.913%）（*注：单块截面对照不能单独推断因果，但源码直接证实两条路径会计口径差异*）。

因此，Diffgolf 采用 Subtensor 原生双机制执行层（`Mechanism 0 基础探索盘 ≥70%`、`Mechanism 1 活跃专项盘 ≤30%`，在 Yuma 下满足 `max_allowed_uids × 2 ≤ 256`）：每次换届由 `core/demand.py` 计算精确 `u16` 切分向量（和恒为 `65,535`），经 7,200 块（~1 天）限频的 `sudo_set_mechanism_emission_split` 执行；当某专项无新突破或题源稀缺（`<24` 家）时，**事前将其专项比例回拨至 `Mechanism 0` 基础盘**；若全网全部领域均空缺，触发全空轮停止条件，暂停开考并依赖安全的固定 `burn+recycle ≤ 33%` 槽，绝不长期把排放打入 Owner 热钥。

== 2.4 诚实披露的残余攻击面与缓解路线

我们拒绝隐瞒反例：在 N2 红队模拟中，（1）256 份零均值噪声受跨 4 批 10% 候选共因驱动时仍可获得 `40.62%` 模拟份额；在位者相对 $A$ 存在 3% 逐题波动时，非配对打分可令噪声掠夺 `50.74%–65.74%`；（2）同主故意构造 4 份负相关互补变体可解析获 `63.93%`。借鉴 **SN120 Affine**（`2026-12-06` 上线的配对 `is-better` SPRT 序列检验与入场单次注册烧毁 [6]）与 **SN56 Gradients**（`dedup_check.py` 开源去重 [5]），下一阶段将推进**配对相对在位者 $B$ 计分**（模拟已将共享波动噪声压至 `0.00%`）、**入场不可退还押金/烧毁**及**开源代码消融去重**联合防御。

// =========================================================================
// SECTION 3: MINER DESIGN
// =========================================================================
= 3. 贡献者设计（Miner Design）

== 3.1 无 Axon 一次性提交与三级贡献计量

借鉴 2026 年头部算法子网 **SN120 Affine** 的无 Axon 范式，Diffgolf 矿工（人类压缩工程师或受控 AI Coding/Search Agent）**无需维护 24/7 在线 HTTP 推理服务器**，只需在入场预检通过后提交不可变开源代码包与声明清单，由验证者按块哈希盲抽离线复跑。我们严格区分三级贡献：（1）*成熟算法移植*（Archive Patcher、BitX、ULPack 等）公开合入下届基线 $A$；（2）*受控策略/参数组合搜索*（如本 MVP Tab 4 的 12 步原子原语 × 后端网格）允许参赛但须在未来留出集稳定净胜；（3）*独立算法发明与跨领域元方法*通过消融与多域迁移获得跨届复利。

#academic_table(
  (1.2fr, 2.3fr, 2.1fr),
  (left, left, left),
  ([接口与约束项], [协议规格定义], [安全与可部署性说明]),
  (
    ([提交形态（无 Axon）], [不可变开源代码包（Git Commit / Wasm 模块）+ 科目声明 + 本地预检清单（`subnet/miner.py`）], [借鉴 SN120 Affine 入场烧毁纪律：本地须先过 SHA-256 预检再上链，避免无效提交浪费注册槽。]),
    ([编码接口 I/O], [`(old_bytes, new_bytes, domain_id) → patch_bytes`（加 137 B 路由头）], [严格只读不透明字节；禁止网络访问、系统时钟、随机数与外挂预训练大模型权重。]),
    ([解码接口 I/O], [`(old_bytes, patch_bytes) → restored_bytes`], [硬门：`len(restored) == len(new)` 且 `SHA-256` 完全一致；1 bit 静默篡改得分严格归 `0.00%`。]),
    ([算力与吞吐红线], [无网隔离沙盒 + 固定内存/CPU 限额；Tab 4 搜索筛选设 `decode ≥ 80 MB/s`，生产目标 `≥ 500 MB/s–1 GB/s`], [实测 `zstd -19` 编码仅约 4 MB/s，无吞吐门槛会赛出不可部署的慢速冠军；MVP Tab 1 中 CLI 子进程有约 7 ms 进程开销，生产采用库内链接 `libzstd`（全文件实测 `289.5 MB/s`）。]),
  ),
)

// =========================================================================
// SECTION 4: VALIDATOR DESIGN
// =========================================================================
= 4. 评估者设计（Validator Design）

== 4.1 抗耗尽题源发现与双验证者确定性复算

历史回放表明静态白名单（如 260 包 npm）后半年首见家族衰减高达 85%。因此生产验证者采用**全注册表自动化发现 + 组织/构建链去重**（Debian 归档 + PyPI + 经 $>= 90$ 天历史与 OSI 开源许可过滤的 Hugging Face 衍生权重，防范免费账号刷题投毒）。抽样种子由 Bittensor 已最终确认块哈希确定性派生（见 `subnet/protocol.py`，已实时锚定测试网最终块 `8,649,763` 哈希 `0xb020207c...`），确保企业与矿工事前均无法预知考题。

本仓库 MVP 已实现**真实双独立验证者复算**（`demo/server.py`）：`Validator A` 与 `Validator B` 分别独立从原始补丁字节执行两次完整解码、SHA-256 核验与 `S7+M12+M3` 计分，各自生成权重行摘要后比对一致性；通过故障注入回归测试证实，任何正常候选一旦出现 1 bit 解码偏差即刻归零（`0.00%`）。

== 4.2 防验证者偷懒、抄票与算力膨胀

+ **确定性加密真值（2026 生态大势）**：正如 **SN19 BlockMachine** 与 **SN75 Hippius** 引领的 2026 Bittensor 趋势——从易操纵的主观 LLM-Judge 转向可加密复验的确定性真值——Diffgolf 的逐字节 SHA-256 校验零主观性、极速可复算，且可随时注入低成本 1-bit 篡改金丝雀样本瞬间识别偷懒验证者。
+ **CRv4 承诺-揭示与 Yuma3 诚实边界**：验证者通过 Subtensor 时间锁加密（CRv4）提交权重遏制后手抄票；但我们通过链上算例诚实指出，即便 3/4 等权验证者诚实，1 名滞后/恶意节点仍可令目标矿工获得 `+23.93%` 相对通胀，因此必须叠加公开复算日志与偏差告警。
+ **Pareto 前沿有界复测**：将历史复测档案库封顶于 $M <= 16$，使第 20 届单验证者算力从无界库的 `14,208` 核时降至 `2,688` 核时（节省 **81.1%**）。

// =========================================================================
// SECTION 5: BUSINESS LOGIC & MARKET RATIONALE
// =========================================================================
= 5. 业务逻辑与市场依据（Business Logic & Market Rationale）

== 5.1 2026 Bittensor 头部子网生态对标与借鉴吸收

我们不仅核验了直接竞品的固定 Commit 源码，更系统调研了 2026 年排放与收入排名前列的 Bittensor 代表子网，清晰界定差异化站位并吸收已验证设计模式：

#academic_table(
  (1.15fr, 1.5fr, 1.65fr, 1.45fr),
  (left, left, left, left),
  ([子网 / 方案], [真实源码 / 公开事实], [核心局限与任务区隔], [Diffgolf 的吸收或差异化]),
  (
    ([SN1 Apex [4]], [仅收 ≤32 MB ONNX 下一字节预测器，固定熵编码器，静态 Wiki 文本；块 `9,711,091` `MinerBurned=52.2%` → `0.718 TAO/日`], [不做版本增量、不接可执行编解码器、静态文本易饱和且陷入高烧毁死锁], [面向未来真实软件与 AI 权重版本增量，采用双机制回拨规避高 `MinerBurned`]),
    ([SN56 Gradients [5]], [有损模型量化锦标赛（`W2A16/W3A16` + 损失预算惩罚）；含开源 `dedup_check.py`], [有损精度变化不可用于合规审计与逐字节无损分发], [坚持 100% 逐字节 SHA-256 无损硬门；吸收其开源代码去重审计]),
    ([SN120 Affine [6]], [无 Axon 一次性提交 + 入场单次烧毁 + `2026-12-06` 配对 `is-better` SPRT 序列检验], [聚焦 LLM 推理蒸馏而非无损压缩], [*核心借鉴*：引入无 Axon 预检提交、入场烧毁与配对相对在位者 $B$ 演进]),
    ([SN64 Chutes / SN19 / SN110 [7]], [真实法币/API 收入驱动公开市场 Alpha 回购，契合 2026 `Taoflow` 净流入排放模型], [Chutes 为 TEE 算力租赁，无算法发现竞赛], [*商业借鉴*：Phase 2–3 企业净省分成对接透明 Alpha 回购，不把质押充作收入]),
    ([SN62 Ridges AI / SN5 Hone], [隔离容器自动化评测开源代码与 AI Agent 提交], [聚焦软件工程任务解决], [验证人类与 AI Agent 同台沙盒评测的可行性]),
    ([自研 / Kaggle / 悬赏], [归属明确、资金直达率高（80%–93%）；Kaggle Featured 托管费 ~\$100k], [单次静态榜易过拟合、赛后停更；*但同预算四方对照尚待实证*], [以无资金前瞻验证先行，只有持续净突破成立才启动生产主网]),
  ),
)

== 5.2 单位一致的买方经济账与三阶段门控路线

我们严守财务诚实并统一计价单位：
- **小软件包无法单独回本**：在 N2 后两季 1,146 对软件更新（37.30 MB）上再省 3%，每 1,000 台设备按边缘计费流量 `$0.03/MB`（`$30/GB`）仅省 `$33.57`，若按云 CDN `$0.03/GB` 则仅 `$0.0336`。
- **大模型权重的复合支付意愿**：按 AWS S3 Standard `$0.023/GB/月` 计，假设 50,000 份 70B BF16 检查点（每份约 140 GB，总计 7 PB），纯对象存储多省 1.51%–5% 年省约 `$2.91万–$9.66万`；**真正的强支付意愿来自三项叠加**：① 超大规模模型/容器注册表的存储 + 跨区出网总账单（HF Xet `$18/TB/月`、CDN `$0.01–$0.05/GB`）；② **高速无损解码（$>= 1" GB/s"$）缩短 GPU 集群弹性冷启动的昂贵算力闲置时间**；③ 跨机构开源算法复利免去重复自研成本。

**三阶段门控落地路线（附明确停止条件）**：
+ **Phase 1（0–3 个月 · 无资金前瞻基准与测试网验证）**：开源全部强基线（含 `bitx`、`ulp_zigzag` 与吞吐红线）并完成 Bittensor 测试网全流程验证，实测验证在强基线之上能否持续产出 $>= 3%$ 可高速部署的新突破。*停止条件*：若连续两季无有效新突破，应退回按需公开悬赏而非强行上主网。
+ **Phase 2（3–9 个月 · 客户按净省分成试点）**：与 1–2 家模型平台/云存储团队开展按核验净省分成（如净省 10% 试报价，*当前为商业假设*）的托管试点，验证真实复购并将部分收入路由至透明 Alpha 回购以测试 Taoflow 飞轮。
+ **Phase 3（9–18 个月 · 生产级双机制主网与通用元方法生态）**：仅当 Phase 1–2 证实持续新突破与外部回购现金流覆盖锁仓（主网块 `9,711,091` 快照约 150 TAO，动态浮动）与验证成本后，正式部署主网并拓展至 OCI 容器、科学浮点数据与跨领域自动元压缩器。

// =========================================================================
// SECTION 6: SYSTEM ARCHITECTURE & WORKFLOWS
// =========================================================================
= 6. 系统架构与工作流（System Architecture & Workflows）

图 3 完整串联了 Diffgolf 从链下自适应需求路由、无 Axon 矿工提交、双验证者确定性复算到 Bittensor Subtensor v502 链上结算的八步闭环，并清晰标出链上与链下的权限边界。

#figure(
  image("figures/fig3_architecture_whitepaper.png", width: 86%),
  caption: [Diffgolf 链下统一规则与确定性评测 — Bittensor Subtensor v502 链上结算八步闭环架构图。],
)

== 6.1 链上原生强制、Localnet 实链闭环与测试网就绪状态

#academic_table(
  (1.15fr, 2.0fr, 2.55fr),
  (left, left, left),
  ([层次与模块], [链上原生强制（Subtensor v502）], [实链闭环验证（Localnet + Testnet）]),
  (
    ([身份与双机制], [动态锁仓（主网约 150 TAO；测试网实测 `1.0 tTAO`）、`max_uids × mechanisms ≤ 256`], [Localnet 实测 **`NetUID 2`**：`TrimSubnet(128)` + `SetMechanismCount(2)` + `split=[58981, 6554]`，经 `btcli` 精确读回。]),
    ([承诺与路由], [`SetChannelCommitment`、`AlphaV2` 状态根与 7,200 块双机制限频], [3 矿工将 SmolLM2 摘要上链并经 `btcli commitments show` 读回；70/30 上限与拆钱包 0 误差全过测。]),
    ([复验与结算], [CRv4、Yuma3 裁剪与五槽硬界（`miner ≥ 33%`, `burn+rec ≤ 33%`）], [Localnet **30 笔交易** Yuma 结算：`ULP 96.4% (3.95 α)`、`BitX 3.6% (0.15 α)`、**篡改与 Owner 均 `0 α`**；测试网已锚定块 `8,649,763`。]),
  ),
)

// =========================================================================
// REFERENCES (Academic Whitepaper Bibliography)
// =========================================================================
#v(2pt)
= 参考文献与固定源码锚点（References）

#set text(size: 8.0pt)
#set par(leading: 0.55em, spacing: 0.22em, justify: false)

#enum(
  numbering: "[1]",
  tight: true,
  spacing: 0.32em,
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
