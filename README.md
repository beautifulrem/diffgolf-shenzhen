<p align="left">
  <img src="assets/brand/diffgolf-horizontal.svg" alt="Diffgolf" height="44" />
</p>

# Diffgolf — 自适应市场的通用无损增量压缩子网

> **2026-12-13 Shenzhen Proof of Intelligence AI Ideathon @muShenZhen · Track 1: Build a Subnet**  
> **团队**：Diffgolf（成员：Beautifulremi）

**Diffgolf** 是运行在 Bittensor 上的**自适应市场通用无损增量压缩子网**：让**车载 OTA 与物联网终端**（节省蜂窝流量）、**开源模型托管平台**（节省出网带宽与 PB 存储）与**前沿大模型后训练团队**（基模与微调检查点间无损差分）共享一套持续进化的通用压缩底座，并允许行业方通过**有上限 TAO 质押**在 30% 专项上限内提高下届盲测中本领域的考题占比（70% 通用基础探索永久锁定），引导全球开发者与 AI 智能体定向攻关。

> **在线体验与核心交付物**  
> - **交互式原型（MVP）**：<https://beautifulremi.dpdns.org/diffgolf-shenzhen/>  
> - **8 页完整白皮书（PDF）**：<https://beautifulremi.dpdns.org/diffgolf-shenzhen/proposal.pdf>  
> - **9 页路演演示稿（Deck）**：<https://beautifulremi.dpdns.org/diffgolf-shenzhen/deck.pdf>  
> - **66 秒产品与链上演示视频**：<https://beautifulremi.dpdns.org/diffgolf-shenzhen/demo.mp4>

| 维度 | 核心交付与实测结果 |
|---|---|
| **真实压缩实测** | `SmolLM2-135M`（269.1 MB BF16）上，公开有序浮点差分较工业基线 BitX 少传 **8.10%（12.4 MB）**，单核解码约 `290 MB/s`，自带独立解码器仅占约 `0.15%` |
| **防作弊与方向控制** | 篡改 1 bit 得分即刻归 `0%`；破纪录获单科 `45.52%` 建议份额、照抄旧代码新增 `0%`；`70%` 通用底座锁定 + `≤30%` TAO 专项调节，拆 100 钱包结果严格不变 |
| **官方本地链实测** | 在官方 Bittensor 本地链跑通两组共 `60` 笔链上交易：① 模型单赛道结算 `ULP 96.4% / BitX 3.6%`；② 双通道并行（软件包 `90%` + 模型 `10%`）矿工实收汇总 **`90.36% / 9.64%`**（实收与预期相符），篡改者两次实收均为 `0` |
| **一键离线复现** | 交互式 Web 原型（`./run_demo.sh`）、**98 项离线回归测试**、**8 页图解白皮书 PDF**（3 幅插画 + 4 幅矢量图）、4 段 1080p 动画 + 9 页路演 Deck + 66 秒演示视频 |

---

## 10 秒快速启动（离线可运行，零外部 CDN）

```bash
# 1. 启动离线交互演示（默认监听 http://127.0.0.1:8765）
./run_demo.sh

# 2. 运行全部 98 项工程、数学、安全与实链证据回归测试（~5 秒，支持离线）
uv run --offline pytest -q tests/

# 3. 一键复现官方 Bittensor Subtensor Localnet 30 笔实链验证（需 Docker，约 85 秒）
./subnet/run_localnet_e2e.sh

# 4. 运行 Bittensor v11 免常驻矿工本地预检 & 实连公开测试网最终块验证者（可选联网）
uv run --no-project --with numpy python subnet/miner.py
uv run --no-project --with bittensor --with numpy python subnet/validator.py --network test

# 5. 重验本仓库自带 4 对合法离线样例的 SHA-256 摘要
python3 -c 'import json, hashlib, pathlib
m = json.loads(pathlib.Path("data/manifest.json").read_text())
for k, v in m.items():
    ext = "whl" if k == "pkg_wheel" else "safetensors"
    for side in ("old", "new"):
        h = hashlib.sha256(pathlib.Path(f"data/{k}_{side}.{ext}").read_bytes()).hexdigest()
        assert h == v[f"{side}_sha256"], (k, side)
print("All 8 fixture SHA-256 hashes verified OK!")'
```

> **环境要求**：macOS / Linux，已安装系统级 `zstd`（`brew install zstd` 或 `apt install zstd`）与 `uv`（或 Python ≥ 3.12 及 `pyproject.toml` 锁文件依赖）。首次 `uv sync` 预热 `.venv` 后，断网运行 `./run_demo.sh` 即可在 `http://127.0.0.1:8765` 体验全部 4 个交互页面。

---

## 核心可复算成果一览

| 维度 | 核心结果 | 证据等级 | 复现位置 |
|---|---|---|---|
| **AI 权重真实字节无损压缩** | `SmolLM2-135M Base→SFT`（269.1 MB BF16 全文件）：`zstd` 210.4 MB → `bp_full` 192.2 MB → `bitx_xor_bp` 153.1 MB → **`ulp_zigzag_bp` 140.7 MB（较 BitX 再省 `+8.10%`，解码 `289.5 MB/s`，P1 冷端 `+200 KiB` 占比 `0.15%`）**；`pythia` 64 KiB 分块去重代理命中率 **`0 / 1,791`** | `[实测]` | [docs/FACTS.md](docs/FACTS.md) · [core/codecs.py](core/codecs.py) |
| **先例归属与开源起跑线** | `ULP-ZigZag` 源自 2026-10 公开论文 **ULPack**（`arXiv:2610.14184`），社区微调规模参见 **ZipLLM**（NSDI '26）；Diffgolf 将其直接纳入公共基线 $A$，悬赏全球持续超越 | `[文献核验]` | [docs/PROPOSAL.md](docs/PROPOSAL.md) |
| **1-bit 静默篡改拦截** | 构造解压长度完全一致、仅末字节差 1 bit 的恶意补丁，SHA-256 硬门即刻拦截，矿工当期建议权重严格 **`0.00%`** | `[实测·MVP]` | [core/codecs.py](core/codecs.py) |
| **受控策略搜索与跨域检验** | 在训练切片按 `decode ≥ 80 MB/s` 搜出固定配方，在未见 BF16 层留出集净省 **`+8.09%`**、跨机构 Pythia F16 净省 **`+7.93%`**；跨至 `.whl` 裸字节差分呈负迁移 **`-345.75%`**，验证分科评测必要性 | `[实测·MVP]` | [core/strategy_search.py](core/strategy_search.py) |
| **跨届激励解析算例** | `S7 + M12 + M3` 精确分数实现：外部 $A=100{,}000\text{ B}$、原作 $90{,}000\text{ B}$、挑战者 $89{,}150\text{ B}$（两轮一致）→ 挑战者获 **`45.5189%`** 科内建议份额（全域 `22.7595%`）；抄袭同结果得 **`0.0000%`** | `[解析精确]` | [core/incentives.py](core/incentives.py) · [tests/test_core.py](tests/test_core.py) |
| **有上限多领域方向调节** | `70%` 基础探索地板 + `≤30%` 专项池（单域上限 `20%`、步长 `±5 pp/届`、半饱和 $K=10{,}000$ TAO）；先聚合后饱和确保 1 钱包 vs 100 拆分钱包差值精确 **`0.000000`**；支持一键切回原 N2 `50/50` 配置 | `[解析精确]` | [core/demand.py](core/demand.py) · [tests/test_core.py](tests/test_core.py) |
| **Bittensor Localnet 双机制实链验证** | 官方 `Subtensor Localnet`（`spec_version=502`）两轮 30 笔真实交易全通过：**`NetUID 2` (`Diffgolf`)**、`TrimSubnet(128)` + `SetMechanismCount(2)` + `split=[58981, 6554]`、256-bit 无 Axon 承诺与双机制权重均经 `btcli` 读回；真实 Yuma 结算：BF16 同轨 `ULP 96.416% / BitX 3.583%`，异轨双机制（`.whl 90% + BF16 10%`）精确对账 **`UID 2 90.36% (3.705 α)` / `UID 3 9.64% (0.395 α)`**，两场 1-bit 篡改与 Owner 均 **`0.000 α`** | `[实测·本地链]` | [subnet/e2e_localnet.py](subnet/e2e_localnet.py) · [docs/localnet_dual_mech_evidence.json](docs/localnet_dual_mech_evidence.json) |
| **Subtensor 源码与主网只读审计** | 核验 `subtensor@91ecc5cc1ee9` 与 2026-12-13 主网块 `9,711,091`：SN1 Apex（`MinerBurned=52.20%`）日入池 `0.718 TAO/日`，SN114 SOMA 采用固定 burn 槽（`MinerBurned=0.00%`）获 `32.850 TAO/日`；另实连公开测试网读取最终块 `8,649,763` | `[源码核验 + 链上只读]` | [docs/PROPOSAL.md](docs/PROPOSAL.md) · [docs/FACTS.md](docs/FACTS.md) |
| **历史软件更新基线对照** | N2 冻结 1,641 对软件实测中，后两季 1,146 对补齐现成公开专用工具后从 `190.17 MB` 降至 `37.30 MB`（`-80.39%`，作为历史公开工具基线对照） | `[历史实测·N2]` | [docs/FACTS.md](docs/FACTS.md) |

---

## 三阶段工作溯源

1. **赛前 N2 冻结基线（2026-12-13 赛前完成）**：1,641 对 `wheel`/`deb` 真实软件更新实测、`S7 + M12 + M3` 激励规范、51 项既有研究测试、公开工具 80.39% 基线与反例分析（原件冻结于外部研究归档，未改动）。
2. **赛前强化调研（2026-12-13 上午）**：主网块 `9,711,091` 只读 RPC 审计、`SmolLM2-135M` 与 `pythia` 全文件 Apache-2.0 无损实测、激励红队 E3/E4 消融分析。
3. **本次深圳现场新增交付（2026-12-13）**：本独立开源工程仓库全部代码与交付物，包括 [core/](core/) 核心引擎、[subnet/](subnet/) Bittensor 本地链与测试网脚手架、[demo/](demo/) 交互式 Web MVP、[data/](data/) 合法微样例与归属声明、[tests/](tests/) 98 项离线回归测试、[docs/Diffgolf_Proposal_Shenzhen.pdf](docs/Diffgolf_Proposal_Shenzhen.pdf) 8 页图解白皮书、[docs/PROPOSAL.md](docs/PROPOSAL.md)、[presentation/](presentation/) 9 页路演 Deck 与 [media/](media/) 66 秒演示视频。

---

## 仓库结构

```text
.
├── core/                       # [可复用至生产子网] 协议编解码、验真、策略搜索与激励引擎
│   ├── codecs.py               # 7 路 AI 权重无损编码 + 3 路 .whl 编码 + SHA-256 验真 + 1-bit 篡改演示
│   ├── strategy_search.py      # 12 步受控策略搜索（含解码吞吐红线与留出/跨精度/跨域检验）
│   ├── incentives.py           # 精确 Fraction 实现的 S7 + M12 + M3 跨届边际归因（不可变 program_id）
│   └── demand.py               # 70/30 有上限多领域方向调节（拆钱包 0 误差、双机制 u16 切分）
├── subnet/                     # [Bittensor v11 实链验证与测试网脚手架]
│   ├── e2e_localnet.py         # 7 步 30 笔交易 Localnet 实链验证（SDK v11 + btcli + 真实 Yuma 结算）
│   ├── run_localnet_e2e.sh     # 一键拉起官方 Subtensor Localnet 并复现全链上结算
│   ├── protocol.py             # 免常驻不可变提交清单 + 公开测试网最终块读取（实测块 8,649,763）
│   ├── miner.py                # 入场前本地 SHA-256 预检 CLI
│   ├── validator.py            # 实连测试网最终块 + 确定性复算 + btcli v11 权重命令生成器
│   └── deploy_testnet.sh       # 测试网建网（1.0 tTAO）、TrimSubnet(128)、双机制与注册一键脚本
├── demo/                       # [交互式现场演示层] 精密归档纸风格科研工作台（与 core/ 解耦）
│   ├── server.py               # FastAPI 本地离线后端（双独立验证者真实二次解码）
│   └── static/index.html       # 零 CDN 前端（含实时 SVG 曲线与炭黑取证终端）
├── data/                       # 4 对可合法分发离线微样例（总计 2.67 MiB / 2.80 MB）
│   ├── build_demo_data.py      # 可复现样例构建脚本
│   ├── manifest.json           # 8 个文件的 SHA-256 清单
│   ├── NOTICE.md               # Apache-2.0 权重切片与 MIT .whl 合法归属与修改声明
│   └── LICENSE-APACHE-2.0.txt  # Apache License 2.0 完整正文
├── tests/                      # 98 项工程、故障注入、数学边界与 Localnet 证据回归测试
│   ├── test_core.py            # 编解码往返、1-bit 拒收、45.52% 算例、UID 复用防护、拆钱包 0 误差
│   ├── test_api.py             # FastAPI 全端点、故障注入清零与 k=9 拆钱包回归测试
│   └── test_localnet_evidence.py  # Localnet 两组 30 笔链上交易与 Yuma 共识结算证据不变量测试
├── docs/                       # 出版级白皮书、统一事实表、演讲与 Q&A 套件
│   ├── whitepaper.typ          # Typst 白皮书源码（Precision Paper & Caliper 统一设计系统）
│   ├── build_whitepaper_figures.py  # 出版级矢量 SVG + PNG 配图生成脚本
│   ├── Diffgolf_Proposal_Shenzhen.pdf  # 8 页中文图解白皮书 PDF（3 幅插画 + 4 幅矢量图 + 10 参考文献）
│   ├── PROPOSAL.md             # 官方六模块中文提案 + 第 7 节研究边界（Markdown 版）
│   ├── FACTS.md                # 全项目唯一数值与证据等级基准
│   └── PITCH_AND_QA.md         # 3 分钟人话口播稿、90s/30s 版、操作卡与 14 题 Q&A
├── presentation/               # 6 页主讲 + 3 页备用中文路演 Deck（PPTX & PDF）
├── media/                      # 1080p H.264 离线兜底演示视频（MP4）与构建脚本
├── delivery/                   # 提交字段、高清截图与交付核验总表
└── run_demo.sh                 # 一键离线启动脚本
```

---

## 验证范围与边界（Scope & Reproducibility）

### 已实测验证（✓）
- **真实字节编解码与验真**：Apache-2.0 `SmolLM2-135M` 与 `pythia` 全文件与离线切片逐字节无损还原、1-bit 篡改硬门清零、双独立验证者复算及 98 项自动化回归测试全部通过。
- **官方 Subtensor Localnet 实链结算**：在官方本地测试链完成两组共 60 笔真实链上交易、双机制切分与真实 Yuma 出块分配，完整证据留存于 [docs/localnet_e2e_evidence.json](docs/localnet_e2e_evidence.json) 与 [docs/localnet_dual_mech_evidence.json](docs/localnet_dual_mech_evidence.json)，并只读实连公开测试网验证区块锚定。
- **协议数学与先例透明**：`S7 + M12 + M3` 精确分数计算、70/30 饱和曲线与拆钱包精确零偏差均经测试锁定；`ULPack` 与历史公开软件工具均明确归属并纳入公共基线 $A$。

### 当前阶段未包含（—）
- **公开网络付费注册**：公开 Bittensor 主网及测试网尚未注册付费 NetUID，无公开链真实经济排放。
- **商业签约与实付 Alpha**：文中模型托管平台与按净省分成报价属典型行业算例与待验证假设，暂无已签约客户；Web 端展示的“建议份额”与 `u16` 权重代表协议层建议，实际链上收益另受 Yuma3 裁剪与动态池结算影响。
- **二进制载荷用途**：`data/` 中的开源权重切片仅作为不透明二进制压缩测试载荷，不加载执行模型推理。
