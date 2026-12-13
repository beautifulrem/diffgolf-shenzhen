# Diffgolf 深圳 Track 1 最终交付核验清单（CHECKLIST）

> **更新时间**：2026-12-13 14:18 CST（距 16:30 内部交接尚余 >2 小时，距 17:00 硬截止尚余 >2.5 小时）  
> **团队与赛道**：团队 `Diffgolf` · 成员 `Beautifulremi` · Track 1: Build a Subnet  
> **状态口径**：严格标注为 `已验证` / `未验证` / `受阻` / `因时间取消`，每项附真实文件、命令或实测证据。

---

## 一、参赛有效性（官方硬条件）

| 交付项 | 状态 | 核验证据 / 路径 / 说明 |
|---|---|---|
| 官方六模块中文提案（Markdown） | **已验证** | `docs/PROPOSAL.md`（完整涵盖引言、激励、矿工、验证者、商业与架构 6 模块，同步 2026 头部子网对标） |
| 学术白皮书级中文提案 PDF（矢量公式） | **已验证** | `docs/Diffgolf_Proposal_Shenzhen.pdf`（1.0 MB，Typst 0.15.2 参照 Bitcoin/Bittensor 白皮书排版，7 页平衡无截断，真矢量数学公式 `(1)–(6)`、命题 1 证明、3 张出版级浅色图、10 条参考文献，7 页均已 `pdftoppm` 逐页视觉验完） |
| 统一事实表与三栏溯源披露 | **已验证** | `docs/FACTS.md`（严格区分赛前冻结 N2、赛前全文件/主网审计与深圳现场新增；80.39% 明确归功公开工具，ULPack 先例公开披露） |
| Typeform 提交字段清单 | **已验证** | `delivery/SUBMISSION.md`（公开仓脱敏版，个人联系邮箱仅保留于本地私密交接单）；已只读核验 Typeform 第 1 题字段（共 5 题），**严格未代点最终提交** |
| 公开 GitHub 仓库与未登录链接核验 | **已验证** | `https://github.com/beautifulrem/diffgolf-shenzhen`（已公开推送 `main`，6 条核心链接——仓库首页、Typst 白皮书 PDF、Markdown 提案、Deck PDF/PPTX 与 1080p MP4 视频——均经未登录 `curl` 实测返回 HTTP `200`） |
| 最终 Typeform 表单提交 | **受阻（须本人执行）** | 按合规与授权边界，须由团队负责人本人打开 `https://xsxo494365r.typeform.com/to/HKlPa5UB` 核对 Q2–Q5 字段后在 **16:50 前**点击提交 |

---

## 二、工程 MVP 与 Bittensor 测试网证据

| 交付项 | 状态 | 核验证据 / 路径 / 说明 |
|---|---|---|
| 核心可复用协议引擎（`core/`） | **已验证** | `core/codecs.py`（7 路 AI + 3 路 `.whl` + 1-bit 静默篡改）、`core/incentives.py`（精确 Fraction S7+M12+M3 + 不可变 `program_id` 防 UID 复用）、`core/demand.py`（70/30 上限、拆钱包精确 0 误差、双机制 `u16` 切分）、`core/strategy_search.py`（12 步搜索 + 留出/跨域真实解码） |
| 合法可分发离线样例与合规声明（`data/`） | **已验证** | 4 对真实/原创样例共 `2.67 MiB (2.80 MB)`；8/8 文件与 `data/manifest.json` SHA-256 逐一匹配；附 `data/NOTICE.md`（上游 URL、哈希、修改声明）与完整 `data/LICENSE-APACHE-2.0.txt` |
| 瑞士精密浅色离线 Web MVP（`demo/`） | **已验证** | `demo/server.py`（真实双独立验证者二次解码复算）+ `demo/static/index.html`（零 CDN、零钱包、3 张实时 SVG 数学曲线：M3 衰减曲线 / 70-30 饱和曲线 / 2D Pareto 散点图）；已在 `1920×1080` 浏览器逐按钮实测通过，0 Console 报错、0 失败请求 |
| 一键离线启动与锁文件 | **已验证** | `run_demo.sh`（通过 `shellcheck`，含系统 `zstd` 与临时目录检查）、`pyproject.toml` + `uv.lock`；经干净隔离副本实测安装、测试与离线启动 |
| 新增工程、红队与实链证据测试（`tests/`） | **已验证** | `uv run --offline pytest -q tests/`：**25/25 全部通过**，覆盖故障注入验真清零、双验证者一致、`k=9` 与 `k=100` 拆钱包零误差、UID 复用防护、双机制 `u16` 和恒为 65,535 与 Localnet 30 笔链上交易证据不变量；`ruff check` 0 警告 |
| Bittensor SDK v11 + `btcli` Localnet 全闭环 | **已验证（30 笔真实链上交易）** | 在官方 Rao Foundation `Subtensor Localnet`（`4.0.0-dev-91ecc5cc1ee`, `spec_version=502`）上运行 `./subnet/run_localnet_e2e.sh` 85.25s 全通：注册并启动 **`NetUID 2` (`Diffgolf`)**、`TrimSubnet(128)` + `SetMechanismCount(2)` + `split=[58981, 6554]`（`btcli` 读回一致）、3 矿工 `SetChannelCommitment` 上链与 `btcli commitments show` 核验、双机制 `SetWeights` 与真实 Yuma 结算：`ULP 96.416% (3.953 α)` > `BitX 3.583% (0.147 α)`，**1-bit 篡改与 Owner 均 `0.000 α`**（见 `docs/localnet_e2e_evidence.json`） |
| Bittensor v11 公开测试网脚手架（`subnet/`） | **已验证（实连测试网锚定）** | `subnet/miner.py` 预检通过（摘要 `9a585b41...`）；`subnet/validator.py --network test` 使用 `bittensor 11.3.11` 实连 `wss://test.finney.opentensor.ai:443` 锚定最终块 **`8,649,763`**，生成 `btcli v11 tx set-weights` 指令，实测公开测试网 `create_cost = 1.0 tTAO`；`subnet/deploy_testnet.sh` 与 `subnet/run_localnet_e2e.sh` 均通过 `shellcheck` |
| 公开测试网 NetUID 链上注册 | **受阻（待公开水龙头入账）** | 公开测试网 PoW 水龙头已关闭（官方指引需 Discord `#faucet` 或导师转入）。本地同版 Subtensor Localnet 已 100% 跑通全部 30 笔上链流程；公开测试网专用钱包已备于仓外 `~/.bittensor/wallets/`（Owner Coldkey `5DFwbqZ2Z8dXSCHVDdXoAF5z3WV52khR4KBqPGfzcLSVxpN9`），入账 ~2 tTAO 后运行 `./subnet/deploy_testnet.sh` 即可 10 秒上公开测试网 |

---

## 三、路演、视觉与兜底材料

| 交付项 | 状态 | 核验证据 / 路径 / 说明 |
|---|---|---|
| 可编辑中文 16:9 PPTX + PDF Deck | **已验证** | `presentation/Diffgolf_Shenzhen_Deck.pptx`（570 KB）+ `presentation/Diffgolf_Shenzhen_Deck.pdf`（946 KB）：6 页主讲 + 3 页备用共 9 页，Slide 1 已填实名团队，Slide 5 已嵌入新版瑞士浅色 MVP 实图，Slide 8 已清除内部路径引用，9 页全视觉验完 |
| 3 分钟逐页讲稿 + 90s/30s + 操作卡 + 14 题 Q&A | **已验证** | `docs/PITCH_AND_QA.md`：纯口播 600 汉字 + 80 英文/数字项（约 712 音节）+ 18–20s 交互点击，实测总时长 **166–182 秒（2 分 46 秒 – 3 分 02 秒）**，严守 3 分钟主讲节奏 |
| 1080p H.264 离线兜底演示视频 | **已验证** | `media/diffgolf_shenzhen_demo.mp4`（9.8 MB，1920×1080，16:9，30 fps，35.0s，H.264 `yuv420p` `bt709` `+faststart`，静音无版权风险），已更新为新版瑞士浅色 UI 并通过 `ffprobe` 与 5 张关键帧视觉验完 |
| 4 张 16:9 静态高清兜底截图 | **已验证** | `delivery/screenshots/01..04_*.png`（精确 16:9，无选区高亮、无标签裁切） |
| 离线总包 ZIP | **已验证** | `delivery/Diffgolf_Shenzhen_Offline_Pack.zip`（仓外/本地打包，未重复推入 Git，含全部现场必需文件） |

---

## 四、独立复核、安全边界与冻结基线保护

| 核查项 | 状态 | 核验证据 / 结论 |
|---|---|---|
| 独立多视角审查（机制/数学/红队/盲审） | **已验证** | 全部采用 `gpt-6.3-astra` + `reasoning_effort="xhigh"` 独立只读/盲审执行并逐项验证日志头与退出码；最终盲审发现的 **2 项 P0**（验真失败候选清零、双验证者真正独立二次解码）与 **11 项 P1** 已全部修复并落入自动化回归测试 |
| 公开仓敏感信息与私有路径扫描 | **已验证** | `rg` 扫描全部公开追踪文件：私钥、凭证、个人邮箱、本机绝对路径与内部临时目录均为 **0 命中** |
| 赛前冻结 N2 基线完好复验 | **已验证** | 外部冻结目录 `Diffgolf/` 重跑 `shasum -a 256 -cs SHA256SUMS`（307/307）与 `python3 -I verify.py` 全部通过，零修改 |
| 可复用组件 vs 现场演示边界 | **已验证** | `core/` 与 `subnet/` 零界面耦合、可直接复用于未来测试网/主网；`demo/`、`presentation/`、`media/`、`delivery/` 严格隔离为深圳参赛演示与交付层 |
