# Diffgolf 深圳 Track 1 路演分镜

九页共 176 秒，留 4 秒缓冲。第 2 至 5 页在 PowerPoint 放映模式中点击左侧画面，边播边讲。四段动画静音。每页的演讲者备注包含口播、时间和来源。PDF 显示相同版式与高清海报。

| 时间 | 页码 | 现场动作与口播重点 |
| --- | --- | --- |
| 0:00–0:12 | 1 | 指向车机和模型图标。设备已有旧版，能不能只传一个小补丁？ |
| 0:12–0:37 | 2 | 播放 12 秒。车载 OTA 与物联网、模型托管、闭源大模型后训练各自优化，经验很难通用。共同出题才能比较跨行业方法。SmolLM2 全文件补丁比 BitX 再省 8.10%。 |
| 0:37–1:00 | 3 | 播放 14 秒。先封代码再抽题，篡改 1 bit 得零，照抄没有新增奖励。45.52% 是两轮都破纪录的单科建议份额。 |
| 1:00–1:23 | 4 | 播放 13 秒。模拟质押 10,000 TAO，模型题占比从 10% 逐轮升到 15%、20%。专项合计最多 30%，通用基础至少 70%。 |
| 1:23–2:01 | 5 | 播放 13 秒。两次独立本地链实测各成功 30 笔。看完单项和双机制结果后切到离线网页复算，预留约 20 秒。 |
| 2:01–2:18 | 6 | 邀请企业试测一对真实更新文件。按净节省额分成和主网上线都属于计划。 |
| 2:18–2:30 | 7 | 公开工具已让 1,146 对软件更新少传 80.39%。云端计费情景下，再省 3% 的价值很有限。 |
| 2:30–2:42 | 8 | 只在冠军成绩随题波动的实验中，同题比较把噪声收益降到零。其余两组模拟仍暴露了风险。 |
| 2:42–2:56 | 9 | 同一配方对两个模型切片都有效，软件包另测时按内部结构对齐更省。回到通用元方法，按文件选择合适的算法。 |

## 第 5 页的现场演示

提前打开本地 MVP 的 SmolLM2 样例。动画结束后，切到网页点“立即压缩并双节点验收”，指出长度正确但指纹不同的一行。再切到方向调节，把同一笔质押拆给 100 个钱包，核对出题占比偏差为零。回到幻灯片。网页只做离线复算，无需连接钱包。

两次结算取自 Subtensor Localnet v502 的 NetUID 2。区块 #249 的 BF16 单项中，ULP 获 96.4%。区块 #252 的独立双机制实验按软件包和模型分配 90% 与 10% 的预算。UID 2 在模型项也得分，两位矿工的实收 Alpha 占比为 90.36% 和 9.64%，不含验证者分红。对账误差四舍五入显示为 0.0000%。

## 在本机离线重建

在仓库根目录运行。使用 macOS 的 PingFang SC、Avenir Next、Menlo，系统的 FFmpeg、ffprobe、Poppler，以及本机 Codex 运行环境中的 Pillow、NumPy、lxml、Node、Artifact Tool 和 LibreOffice。可用 DIFFGOLF_RUNTIME 指定依赖根目录，用 PRESENTATIONS_HOME 指定演示文稿技能目录。

```sh
export DIFFGOLF_RUNTIME="${DIFFGOLF_RUNTIME:-$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies}"
export PYTHONDONTWRITEBYTECODE=1
uv run --offline --no-project --python "$DIFFGOLF_RUNTIME/python/bin/python" python media/build_animations.py
uv run --offline --no-project --python "$DIFFGOLF_RUNTIME/python/bin/python" python media/build_demo_video.py
uv run --offline --no-project --python "$DIFFGOLF_RUNTIME/python/bin/python" python presentation/build_deck.py --pdf
```

66 秒影片依次为片头、四段动画和片尾，起点为 0、5、17、31、44、57 秒。影片配有中文字幕、原创音乐和音效。编码、帧数、转场和音量校验见 `media/video_checks.json`。九张全高清预览图默认输出到 `/tmp/trackb_verify`，影片抽帧保存在该目录的 `film` 子目录。
