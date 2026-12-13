# Diffgolf 深圳参赛统一事实表（FACTS）

本文件是 Proposal、README、MVP 界面、6 页 Deck、讲稿与 Q&A 的**唯一数字与口径基准**。所有引用严格区分证据等级：`[实测]`、`[历史回放]`、`[链上只读实测]`、`[源码核验]`、`[模拟]`、`[商业假设/待验证]`。

---

## 一、三栏溯源披露（赛前工作 vs 深圳新增）

| 归属阶段 | 具体内容 | 可核验证据 |
|---|---|---|
| **1. 赛前 N2 冻结基线（2026-12-13 前已完成）** | 1,641 对真实软件更新实测（968 wheel + 673 deb）、S7+M12+M3 数学规范、51 项既有研究测试、公开工具补齐（80.39% 降幅）与反例分析 | 冻结目录 `Diffgolf/`，`SHA256SUMS` 307/307 完好、`verify.py` 全通过 |
| **2. 赛前强化调研（2026-12-13 上午）** | 正式串行赛历重算、主网块 `9,711,091` 实时只读 RPC 审计（SN1/13/56/114）、真实 Apache-2.0 `pythia` (F16) 与 `SmolLM2-135M Base→SFT` (BF16) **全文件**无损差分实测、激励红队消融分析 | 赛前离线全文件实测与主网只读 RPC 记录 |
| **3. 深圳现场新增交付（2026-12-13 13:07 起）** | 面向深圳 Track 1 的完整工程仓库：多领域有上限需求调节数学模型与双机制回拨实现、真实秒级离线切片编解码与 1-bit 静默篡改拦截、3 矿工×2 独立验证者本地真实双次解码裁决、受控策略搜索器、瑞士精密风格交互式 Web MVP、Bittensor 测试网子网脚手架（`subnet/`）、24 项自动化回归测试、Typst 学术白皮书版提案 PDF、9 页中文 Deck 与 3 分钟路演套件 | 本独立公开仓库（含完整单元测试、锁文件与离线构建脚本） |

---

## 二、核心实测与链上核验数字

### 1. 历史软件更新实测（N2 冻结，来源：`Diffgolf/studies/wheel/special_fixed.csv`、`headroom.csv`）
- `[实测]` 历史累计实测 **1,641 对**真实开源软件更新（**968 对** PyPI `wheel` + **673 对** Debian `deb`）。
- `[实测]` 在后两季 **1,146 对**历史样本中，假设接收端已有旧件与预装解码器（P0），补齐公开格式专用工具（Google Archive Patcher + zstd、debdelta）后，每科两路加原件回退合计从 **190,167,996 B** 降至 **37,300,528 B**，减少 **80.39%**；七路全试仅再少 **913 B**。
  - **强制口径**：此 80.39% 来自现成公开专用工具，**绝不写作 Diffgolf 发明、子网贡献或客户已实现回款**；且 `debdelta` 虽在兼容临时文件系统上全部 673 对双次还原准确，但仍有 367 对补丁因耗时字段存在摘要差异，尚不构成确定性矿工认证。
  - **经济基线（明确单位口径）**：在此 37.30 MB 之上再多省 3%，每 1,000 台设备下载全部 1,146 包：按边缘蜂窝/计费流量 `\$0.03/MB`（`\$30/GB`）仅省 **`\$33.57`**；若按云 CDN `\$0.03/GB` 计价则仅 **`\$0.0336`**——无论何种口径，仅靠小软件包带宽费均无法撑起独立商业闭环。

### 2. AI 模型权重 `safetensors` 真实无损实测（来源：`n2-followup` 全文件实测 + `n2-shenzhen/data/` 实时离线切片）
- `[实测·全文件]` 4 对真实 Apache-2.0 `safetensors`（100% 全文件 SHA-256 逐字节无损还原，严格只读不透明字节）：
  - **HuggingFaceTB `SmolLM2-135M → SmolLM2-135M-Instruct`（BF16 真实 Base→SFT，269,060,689 B）**：
    - `zstd -3` 独立压缩：`210,438,407 B`（78.21%）；
    - `bp_full`（无旧文件独立字节平面转置 + `zstd -3`，ZipNN 类基线）：`192,228,748 B`（71.44%，单独靠指数聚集省 28.56%）；
    - `bitx_xor_bp`（逐张量 XOR + 字节平面 + `zstd -3`，工业强基线）：`153,096,713 B`（56.90%，较 `bp_full` 省 20.36%）；
    - `ulp_ord_bp`（无 ZigZag 有序整数模差 + `zstd -3`）：`154,948,932 B`（反输 BitX `-1.21%`，揭示负向 `-1 ULP` 卷绕 `0xFFFF` 陷阱）；
    - **`ulp_zigzag_bp`（有序整数 ZigZag + 字节平面 + `zstd -3`）**：**`140,702,329 B`**（52.29%），**较 `bitx_xor_bp` 再净省 `+8.10%`（12.39 MB）**，单核编码 **320.3 MB/s**、解码 **289.5 MB/s**（`zstd -9` 档 `138,087,984 B`，较 `bitx` 省 `+7.81%`，解码 **330.6 MB/s**）；全文件 P1 冷端自带独立 C/Wasm 解码器（`+200 KiB` 情景估算）占比仅 **`0.15%`**（*注：MVP 离线切片模拟采用轻量 Wasm 变换模块 `+20 KiB` 估算，基于预装 zstd*）。
  - **EleutherAI `pythia-14m/31m` 3 对 F16 检查点（合计 117.29 MB）**：64 KiB 固定块去重代理（Xet 块级代理）命中率 **`0 / 1,791`（0.00%）**；`ulp_zigzag_bp`（`zstd -3`）在 3 对上分别较 `bitx_xor_bp` 再省 **`+4.32%`、`+2.79%`、`+4.03%`**。
  - **强制学术诚信披露**：有序整数差分 + ZigZag 思路已有 2026-10 公开论文 **ULPack**（`arXiv:2610.14184`）系统研究，**ZipLLM**（NSDI '26）亦覆盖 3,048 个完整微调模型；**Diffgolf 不将 `ulp_zigzag_bp` 宣称为独家原创发明，而是将其公开纳入下一轮强基线 $A$**，悬赏奖励任何能持续击败它的新算法与元方法。
- `[实测·深圳离线 MVP 样例]` 4 对合法可分发微样例（总计 2.67 MiB / 2.80 MB，秒级跑通）：
  - `ai_bf16_train`（SmolLM2 层 0 切片，524,687 B）：`ulp_zigzag_bp` = `308,365 B`（较 `bitx` 省 `5.07%`）；
  - `ai_bf16_holdout`（未见层 15 切片，524,684 B）：固定第 9 步配方（`ulp_zigzag_bp + zlib-6`）较 `bitx` 省 **`+8.09%`**；
  - `ai_f16_transfer`（Pythia-14m `step130000→140000` 间隔 10k 步 F16 切片，229,779 B）：固定第 9 步配方较 `bitx` 省 **`+7.93%`**；
  - `pkg_wheel`（原创 MIT `.whl` 更新对，121,181 B）：容器感知 `zip_aligned_delta` = **`1,664 B`（省 `98.52%`，100% 原 `.whl` SHA-256 还原）**，独立跨域反例（非容器感知裸 `zstd` 差分）需 `7,891 B`（含 137 B 头多占 `6,227 B`，相对差 `-345.75%`）。

### 3. Bittensor 源码与链上只读实测（来源：`RaoFoundation/subtensor@91ecc5cc1ee9` + 主网块 `9,711,091`）
- `[链上只读实测]` 2026-12-13 主网块 `9,711,091`（`specVersion=502`）：`TotalNetworks=138 / SubnetLimit=160`、`NetworkLastLockCost=149.995 TAO`（不可退还入池）、`NetworkImmunityPeriod=432,000` 块（~60 天）、`TaoWeight=0.18`、`EmissionGateBar` $\theta=0.5619\%$。
- `[链上只读实测]` 主网四条对标子网实况：
  - **SN1 (Apex)**：`MinerBurned=52.20%` → `SubnetTaoInEmission = 0.7183 TAO/日`（占 3,600 TAO/日 `0.020%`），weights `[0,0,18,41,41]`；
  - **SN13 (Data Universe)**：`MinerBurned=70.90%` → `0.0227 TAO/日`（`0.0006%`）；
  - **SN56 (Gradients)**：`MinerBurned=0.00%` → `12.522 TAO/日`（`0.348%`）；
  - **SN114 (SOMA)**：`MinerBurned=0.00%` → `32.850 TAO/日`（`0.913%`），自定义 weights **`[19% burn, 0% rec, 18% owner, 30% val, 33% miner]`**——链上直接证实固定 `burn` 槽不触发 `MinerBurned`！
- `[源码核验]` 竞品核心实现差异：
  - `macrocosm-os/apex-competition-wiki-compression-public@221795da1c91`（`spec.yaml` L23–33）：仅收 ≤32 MB ONNX 下一字节预测器，固定熵编码器，静态 Wikipedia 文本块，无版本增量与冷端交付计费；
  - `gradients-ai/G.O.D@aa1d06259af6`（`docs/miner_compression.md`）：**有损模型量化**（`W2A16/W3A16` 或带 loss 惩罚的 freeform），非逐字节无损；
  - `unarBos/teutonic@ad867770acc2`：LLM 预训练擂台（`0.0005 bpb` bootstrap LCB over Horizon）。
- `[源码核验]` `subtensor` 多机制与权限（`mechanism.rs` L521–679、`emission_weights.rs` L71–77、`subnet_emissions.rs` L354–508、`stake_utils.rs` L2260–2308）：
  - Yuma 下 `max_allowed_uids × mechanism_count ≤ 256`（默认上限 2，全局硬顶 16）；改数量与 `sudo_set_mechanism_emission_split`（u16 之和=65535）均限频 **7,200 块（~1 天）**；
  - 五槽权重硬界：`burn+recycle ≤ 33%`、`owner ≤ 33%`、`validator ≤ 50%`、`miner ≥ 33%`；
  - **企业质押不自动产生研发投票权**；历史质押快照需基于最终确认块哈希 $H$ 读取 `AlphaV2` / `TotalHotkeySharesV2` / `TotalHotkeyAlpha` 状态根证明。

- `[实测·本地测试链]` **Bittensor SDK v11.3.11 + `btcli` 端到端 Localnet 实链闭环（`subnet/e2e_localnet.py` → `docs/localnet_e2e_evidence.json`）**：在官方 Rao Foundation `Subtensor Localnet`（`4.0.0-dev-91ecc5cc1ee`，`spec_version=502`，0.25s fast-blocks，`ws://127.0.0.1:9944`）上用时 `85.25s` 连续执行 **30 笔真实链上交易**全部成功：
  - 创建并启动子网 **`NetUID 2` (`Diffgolf`)**，捕获真实运行时约束 `max_allowed_uids * mechanism_count <= 256`，以子网所有者执行 `TrimSubnet(2, 128)` + `SetMechanismCount(2, 2)` + `sudo_set_mechanism_emission_split(2, [58981, 6554])`，经 `btcli hparams mechanisms emissions --netuid 2` 读回精确 `[58981, 6554]`（`90.00% Base / 10.00% Steered`）。
  - 3 名矿工通过无 Axon `SetChannelCommitment` 将 SmolLM2 BF16 补丁 SHA-256 发布上链并经 `btcli commitments show` 读回；验证者锚定最终块 `#228` 完成复验，在机制 0 与机制 1 均提交精确权重并经 `btcli query weights --mechid 0/1` 核验。
  - 真实 Subtensor Yuma 共识跨 epoch 结算后，`btcli subnets metagraph 2` 实测：`UID 3 (ULP_ZigZag)` 获 **`96.416%` 激励（`63186/65535`，`3.953083 α`）**、`UID 2 (BitX)` 获 **`3.583%`（`2348/65535`，`0.146940 α`）**、`UID 4 (1-bit 篡改)` 严格 **`0.000%`（`0 α`）**、`UID 0 (Owner 热钥)` 严格 **`0 α`**（零 `MinerBurned` 惩罚）、`UID 1 (Validator)` 获分红 **`65534/65535`（`4.100023 α`）**。
- `[实测·公开测试网只读]` `subnet/validator.py --network test` 实连 `wss://test.finney.opentensor.ai:443`（`spec_version=502`）锚定最终块 **`8,649,763`**，实测公开测试网子网创建费 `1.0 tTAO`。

### 4. 激励参考手算与已披露反例（来源：`Diffgolf/incentives.md`、`n2-followup` E3/E4、`core/incentives.py`、`core/demand.py`）
- `[解析精确]` **N2 经典手算**：每题外部 $A=100{,}000\text{ B}$、原作 $B=90{,}000\text{ B}$、后来者 $89{,}150\text{ B}$（两批一致），后来者得 **`45.5189%`** 科内建议份额（原作 `54.4811%`）；单科贡献、另一科归原作时，全域建议份额为 **`22.7595%`**（原作 `77.2405%`）。**绝不称作实付 Alpha。**
- `[模拟·反例披露]` 持续 10% 候选共因零均值试探（256 份）在 N2 拿 `40.62%`；4 份负相关互补变体精确解析掠夺 `63.93%`；在位者相对 $A$ 存在 3% 逐题波动时非配对打分可令 256 份噪声掠夺 `50.74%–65.74%`（配对相对在位者 $B$ 可将其压至 `0.00%`）。
- `[解析精确]` **深圳有上限多领域需求调节**：70% 基础探索地板（`deb 25% + wheel 25% + ai_weights 10% + general 10%`）+ 至多 30% 需求专项（单域专项上限 `20%`、步长限频 `±5 pp/届`、半饱和 $K=10{,}000$ TAO）；单域 `ai_weights` 在 $S=0 / K / \infty$ 下精确对应 `10% / 20% / 30%`；1 钱包 vs 100 拆分钱包差值精确为 **`0.000000`**；零需求时 30% 专项全部回流通用探索。

---

## 三、严禁虚构清单
- **无**公开主网或公开测试网已资助注册的 NetUID（本地 Subtensor `Localnet` `NetUID 2` 已完成 30 笔真实交易端到端闭环，但严格区分于公开主网/测试网部署），**无**已签约客户或商业回款，**无**实时真实钱包质押，**无**已提交回执。Web MVP 现场演示明示为 **100% 离线本地复算与真实字节实测**。
