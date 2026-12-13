# Diffgolf — 面向软件与 AI 模型权重的无损压缩算法发现子网

> **2026-12-13 Shenzhen Proof of Intelligence AI Ideathon @muShenZhen · Track 1: Build a Subnet**
> **团队**：Diffgolf（成员：Beautifulremi）
> **状态**：完整离线可运行 MVP + 数学参考引擎 + **Bittensor SDK v11 & `btcli` Localnet 30 笔实链闭环验证（`NetUID 2`）** + Typst 白皮书级提案 PDF + 9 页中文路演 Deck + 1080p 离线演示视频（**Web MVP 100% 离线零钱包；Localnet 本地测试链一键可复现；公开主网/测试网尚未注册**）

---

## 一句话定位

**Diffgolf** 是一个运行在 Bittensor 激励框架上的**通用无损压缩算法发现与验收市场**：模型平台与基础设施方可通过**有上限的需求调节机制**表达研发优先级，开发者与 AI Agent 提交可复现的无损压缩算法，验证者在**事前冻结的未来真实数据**上执行逐字节 SHA-256 验收，并按跨届边际净节省（`S7 + M12 + M3`）分配建议权重。

---

## 10 秒快速启动（100% 离线，零外部 CDN，零钱包连接）

```bash
# 1. 启动离线交互演示（默认监听 http://127.0.0.1:8765）
./run_demo.sh

# 2. 运行全部新增工程、数学与 Localnet 链上证据回归测试（25 项，~2.2 秒，支持完全离线）
uv run --offline pytest -q tests/

# 3. 一键运行真实 Bittensor Subtensor Localnet 全闭环测试（需 Docker，约 85 秒，30 笔链上交易）
./subnet/run_localnet_e2e.sh

# 4. 运行 Bittensor v11 无 Axon 矿工预检 & 实连公开测试网最终块验证者（可选联网）
uv run --no-project --with numpy python subnet/miner.py
uv run --no-project --with bittensor --with numpy python subnet/validator.py --network test

# 3. 如需重验本仓库自带的 4 对合法离线样例摘要
python3 -c 'import json, hashlib, pathlib
m = json.loads(pathlib.Path("data/manifest.json").read_text())
for k, v in m.items():
    ext = "whl" if k == "pkg_wheel" else "safetensors"
    for side in ("old", "new"):
        h = hashlib.sha256(pathlib.Path(f"data/{k}_{side}.{ext}").read_bytes()).hexdigest()
        assert h == v[f"{side}_sha256"], (k, side)
print("All 8 fixture SHA-256 hashes verified OK!")'
```

> **环境要求**：macOS / Linux，已安装系统级 `zstd`（`brew install zstd` 或 `apt install zstd`）与 `uv`（或 Python ≥ 3.12 及 `pyproject.toml` 锁文件依赖）。首次联网运行 `uv sync` 预热 `.venv` 后，断网执行 `./run_demo.sh` 即可 100% 离线启动，浏览器打开 `http://127.0.0.1:8765` 体验全部 4 个交互页面。

---

## 核心可复算成果一览（严格区分实测与假设）

| 维度 | 核心结果 | 证据等级 | 复现位置 |
|---|---|---|---|
| **AI 权重真实字节无损压缩** | `SmolLM2-135M Base→SFT`（269.1 MB BF16 全文件）：`zstd` 210.4 MB → `bp_full` 192.2 MB → `bitx_xor_bp` 153.1 MB → **`ulp_zigzag_bp` 140.7 MB（较 BitX 再省 `+8.10%`，解码 `289.5 MB/s`，P1 冷端 `+200 KiB` 占比 `0.15%`）**；`pythia` 64 KiB 分块去重代理命中率 **`0 / 1,791`** | `[实测]` | [docs/FACTS.md](docs/FACTS.md) · [core/codecs.py](core/codecs.py) |
| **学术诚信与基线定位** | 有序整数差分 + ZigZag 已有 2026-10 公开论文 **ULPack** (`arXiv:2610.14184`) 及 **ZipLLM** (NSDI '26) 先例；**Diffgolf 不将其宣称为独家原创**，而是纳入公开基线 $A$，奖励未来持续击败它的方法 | `[文献核验]` | [docs/PROPOSAL.md](docs/PROPOSAL.md) |
| **1-bit 静默篡改硬拒收** | 构造 100% 合法、解压长度完全一致但末字节差 1 bit 的恶意权重补丁，仅靠 SHA-256 硬门即刻拦截，矿工当期建议权重严格 **`0.00%`** | `[实测·MVP]` | [core/codecs.py](core/codecs.py) |
| **受控策略搜索与正/负迁移** | 仅在训练切片上按 `decode ≥ 80 MB/s` 搜出配方，在未见 BF16 层留出集净省 **`+8.09%`**、跨机构 Pythia F16 净省 **`+7.93%`**；跨到 `.whl` 裸字节差分呈现诚实负迁移 **`-345.75%`**，证明领域特化价值 | `[实测·MVP]` | [core/strategy_search.py](core/strategy_search.py) |
| **N2 跨届激励参考手算** | `S7 + M12 + M3` 精确分数实现：外部 $A=100{,}000\text{ B}$、原作 $90{,}000\text{ B}$、挑战者 $89{,}150\text{ B}$（两批一致）→ 挑战者精确得 **`45.5189%`** 科内建议份额（全域 `22.7595%`）；抄袭同结果得 **`0.0000%`** | `[解析精确]` | [core/incentives.py](core/incentives.py) · [tests/test_core.py](tests/test_core.py) |
| **有上限多领域需求调节** | `70%` 基础探索地板 + `≤30%` 专项池（单域上限 `20%`、步长 `±5 pp/届`、半饱和 $K=10{,}000$ TAO）；聚合先于饱和确保 1 钱包 vs 100 拆分钱包差值精确 **`0.000000`**；支持一键切换原 N2 `50/50` 基准 | `[解析精确]` | [core/demand.py](core/demand.py) · [tests/test_core.py](tests/test_core.py) |
| **Bittensor Localnet 实链闭环** | 官方 `Subtensor Localnet`（`spec_version=502`）上 30 笔真实交易全通：**`NetUID 2` (`Diffgolf`)**、`TrimSubnet(128)` + `SetMechanismCount(2)` + `split=[58981, 6554]`、无 Axon 链上承诺与双机制权重均经 `btcli` 读回；真实 Yuma 结算：`ULP 96.416% (3.953 α)` > `BitX 3.583% (0.147 α)`，**1-bit 篡改与 Owner 均 `0.000 α`** | `[实测·本地链]` | [subnet/e2e_localnet.py](subnet/e2e_localnet.py) · [docs/localnet_e2e_evidence.json](docs/localnet_e2e_evidence.json) |
| **Bittensor 源码与链上实证** | 核验 `subtensor@91ecc5cc1ee9` 与 2026-12-13 主网块 `9,711,091`：SN1 Apex (`MinerBurned=52.20%`) 仅 `0.718 TAO/日`，SN114 SOMA 采用固定 burn 槽 (`MinerBurned=0.00%`) 获 `32.850 TAO/日`；另实连公开测试网锚定块 `8,649,763` | `[源码核验 + 链上只读]` | [docs/PROPOSAL.md](docs/PROPOSAL.md) · [docs/FACTS.md](docs/FACTS.md) |
| **历史软件更新基线披露** | N2 冻结 1,641 对实测中后两季 1,146 对补齐公开工具后从 `190.17 MB` 降至 `37.30 MB`（`-80.39%`）。**该降幅归功于现成公开专用工具，绝非 Diffgolf 发明或客户回款** | `[历史实测·N2]` | [docs/FACTS.md](docs/FACTS.md) |

---

## 三栏溯源披露（赛前工作 vs 深圳新增）

为保持严格透明，本仓库明确区分三阶段来源：

1. **赛前 N2 冻结基线（2026-12-13 赛前完成）**：1,641 对 `wheel`/`deb` 真实软件更新测试、`S7 + M12 + M3` 激励规范、51 项既有研究测试、公开工具 80.39% 基线与反例分析（原件冻结于外部研究归档，未改动）。
2. **赛前强化调研（2026-12-13 上午）**：主网块 `9,711,091` 只读 RPC 审计、`SmolLM2-135M` 与 `pythia` 全文件 Apache-2.0 无损实测、激励红队 E3/E4 消融分析。
3. **本次深圳现场新增交付（2026-12-13 13:07 起）**：本独立工程仓库全部代码与文档——包括 [core/](core/) 可复用引擎（编解码、SHA-256 验真、受控策略搜索、精确分数 `S7+M12+M3`、有上限多领域需求调节）、[demo/](demo/) 100% 离线 16:9 交互 Web MVP、[data/](data/) 合法微样例与归属声明、[tests/](tests/) 22 项自动化与数学边界回归测试、[docs/PROPOSAL.md](docs/PROPOSAL.md) 官方六模块提案、[presentation/](presentation/) 6 页可编辑中文 Deck 与 [docs/PITCH_AND_QA.md](docs/PITCH_AND_QA.md) 路演答辩套件。

---

## 仓库结构与可复用性边界

```text
.
├── core/                       # [可复用至未来真实子网] 核心协议、编解码、验收与激励引擎
│   ├── codecs.py               # 7 路 AI 权重无损编码 + 3 路 .whl 编码 + SHA-256 验真 + 1-bit 篡改演示
│   ├── strategy_search.py      # 12 步受控参数/策略空间搜索（含解码吞吐门槛与留出/跨精度/独立跨域反例复核）
│   ├── incentives.py           # 精确 Fraction 实现的 S7 + M12 + M3 跨届边际归因（不可变 program_id 防 UID 复用）
│   └── demand.py               # 多领域有上限需求调节（70/30 地板与上限、精确拆钱包不变性、双机制 u16 切分）
├── subnet/                     # [Bittensor v11 实链闭环与测试网脚手架] 吸收 SN120 Affine 无 Axon 与 SN64 Taoflow 经验
│   ├── e2e_localnet.py         # 7 步 30 笔交易完整 Localnet 实链闭环（SDK v11 + btcli + 真实 Yuma 结算）
│   ├── run_localnet_e2e.sh     # 一键拉起官方 Subtensor Localnet 并复现全链上验证
│   ├── protocol.py             # 无 Axon 不可变提交清单 + 实时测试网最终块锚定（已实测锚定块 8,649,763）
│   ├── miner.py                # 入场前本地 SHA-256 预检 CLI（防无效烧毁）
│   ├── validator.py            # 实连测试网最终块 + 确定性复算 + btcli v11 `tx set-weights` 生成器
│   └── deploy_testnet.sh       # 测试网建网（create_cost 1.0 tTAO）、TrimSubnet(128)、双机制与注册一键脚本
├── demo/                       # [深圳现场演示层] 瑞士精密浅色科研仪表盘（与 core/ 彻底解耦）
│   ├── server.py               # FastAPI 离线本地后端（双独立验证者真实二次解码，零外网/零钱包）
│   └── static/index.html       # 1920×1080 零 CDN 前端（含 M3 曲线 / 70-30 饱和曲线 / 2D Pareto 散点 SVG）
├── data/                       # 4 对可合法分发离线微样例（总计 2.67 MiB / 2.80 MB）
│   ├── build_demo_data.py      # 可复现样例构建脚本
│   ├── manifest.json           # 8 个文件的 SHA-256 可信清单
│   ├── NOTICE.md               # Apache-2.0 权重切片与 MIT .whl 合法归属与修改声明
│   └── LICENSE-APACHE-2.0.txt  # Apache License 2.0 完整正文
├── tests/                      # 25 项新增工程、故障注入、数学边界与 Localnet 证据回归测试
│   ├── test_core.py            # 编解码往返、1-bit 拒收、45.52% 手算、UID 复用防护、拆钱包 0 误差
│   ├── test_api.py             # FastAPI 全端点、故障注入清零与 k=9 拆钱包回归测试
│   └── test_localnet_evidence.py  # Localnet 30 笔链上交易与 Yuma 共识结算 JSON 证据不变量测试
├── docs/                       # 正式参赛白皮书提案、统一事实表、演讲与 Q&A 套件
│   ├── whitepaper.typ          # Typst 学术白皮书源码（参照 Bitcoin/Bittensor 白皮书排版）
│   ├── Diffgolf_Proposal_Shenzhen.pdf  # 7 页出版级中文白皮书 PDF（矢量数学公式 + 3 图 + 10 参考文献）
│   ├── PROPOSAL.md             # 官方六模块中文提案（Markdown 直读版）
│   ├── FACTS.md                # 全项目唯一数值与证据等级基准
│   └── PITCH_AND_QA.md         # 3 分钟逐页讲稿、90s/30s 版、现场操作卡、故障回退与 14 题 Q&A
├── presentation/               # 6 页主 Deck + 3 页备用页（含可编辑 PPTX 与 PDF，Slide 5 嵌新版实图）
├── media/                      # 35 秒 1080p H.264 离线兜底演示视频（MP4）与复现脚本
├── delivery/                   # Typeform 提交字段、4 张 16:9 高清兜底截图与交付核验总表
└── run_demo.sh                 # 一键离线启动脚本（含 zstd 与临时目录检查）
```

---

## 明确非声明（严禁误读）

- 本项目已在本地官方 `Subtensor Localnet`（`spec_version=502`）上完成 **`NetUID 2`** 完整 30 笔交易与 Yuma 共识实测，但**尚未**在公开 Bittensor 主网或测试网注册付费 NetUID，无真实公开链经济排放。
- 文中提及的「模型平台」（类 Hugging Face 场景）为**假设商业案例**，无合作协议、无客户背书、无商业回款。
- 界面展示的「建议份额」和 `u16` 权重行仅代表协议层数学建议，不等于 Yuma 共识裁剪与动态 TAO 池后的实收 Alpha。
- `data/` 中的开源权重切片严格作为**不透明二进制测试载荷**用于无损压缩实验，不被加载执行推理。
