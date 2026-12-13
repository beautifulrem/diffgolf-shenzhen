# Diffgolf 深圳 Track 1 路演分镜

主讲第 1 至 6 页，共 138 秒，含约 20 秒离线演示。若现场有 3 分钟，可多留 38 秒给演示，保留 4 秒缓冲。第 7 至 9 页仅供答疑。第 2 至 5 页在 PowerPoint 放映模式中点击左侧画面，边播边讲。四段动画静音。演讲者备注包含口播提示和证据来源。PDF 显示相同版式与高清海报。

| 时间 | 页码 | 现场动作与口播重点 |
| --- | --- | --- |
| 0:00–0:12 | 1 | 只传差异，完整还原。设备已有旧版，谁能用更小的补丁还原新版？ |
| 0:12–0:37 | 2 | 播放 12 秒。三类更新用同一套规则比。SmolLM2 全文件实测，ULP-ZigZag 比 BitX 少传 8.10%。这项公开基线是下一轮的挑战目标。 |
| 0:37–1:00 | 3 | 播放 14 秒。先锁定代码再盲测。只改一位得零，照搬没有新增奖励。连续两轮各少传 850 字节，单项建议份额为 45.52%。 |
| 1:00–1:23 | 4 | 播放 13 秒。模拟质押 10,000 TAO，模型题预算从 10% 升到 15%，再到 20%。最终包括基础 10% 和专项 10%。 |
| 1:23–2:01 | 5 | 播放 13 秒。只比模型，乙获 96.4% 激励。独立双项实测中，甲赢软件包，乙赢模型。篡改者两次都得零。切到离线网页复验。 |
| 2:01–2:18 | 6 | 试点拟按净节省额分成，主网仍待评估。用“带上同一文件的新旧两版，我们一起试测。”收尾。 |
| 答疑 | 7 | 公开工具已让 1,146 对软件更新少传 80.39%。按云端每 GB 0.03 美元，千台设备各下载整套更新，再省 3% 约值 3.36 美分。 |
| 答疑 | 8 | 逐题比较后，这组模拟的随机提交得零。另两组模拟中，共同波动和优劣互补仍有风险。 |
| 答疑 | 9 | 同一配方对两个未见模型切片都有效。软件包另测两种方法，按结构对齐少传 6,227 字节。通用的是选择算法的能力。 |

## 第 5 页的现场演示

提前打开离线 MVP 的 SmolLM2 第 0 层训练切片，运行双节点验收，指出长度正确但指纹不同的一行。按算法和角色讲，不跨演示沿用编号。再切到方向调节，把同一笔模拟质押拆给 100 个钱包。关闭步长限制时网页直接显示 20% 的目标占比，动画里的 15% 是中间一轮。回到第 6 页收尾。

双项本地链实验单列软件包基础预算 90% 和模型专项预算 10%。甲也分到部分模型奖励，甲乙两项合计的矿工实收占比分别为 90.36% 和 9.64%，不含验证者分红。实收与预期相符。交易、区块、编号和精确偏差见第 5 页 Sources。

## 在本机离线重建

在仓库根目录运行。使用 macOS 的 PingFang SC、Avenir Next、Menlo，系统的 FFmpeg、ffprobe、Poppler，以及本机 Codex 运行环境中的 Pillow、NumPy、lxml、Node、Artifact Tool 和 LibreOffice。可用 DIFFGOLF_RUNTIME 指定依赖根目录，用 PRESENTATIONS_HOME 指定演示文稿技能目录。

```sh
export DIFFGOLF_RUNTIME="${DIFFGOLF_RUNTIME:-$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies}"
export PYTHONDONTWRITEBYTECODE=1
uv run --offline --no-project --python "$DIFFGOLF_RUNTIME/python/bin/python" python media/build_animations.py
uv run --offline --no-project --python "$DIFFGOLF_RUNTIME/python/bin/python" python media/build_demo_video.py
uv run --offline --no-project --python "$DIFFGOLF_RUNTIME/python/bin/python" python presentation/build_deck.py
```

66 秒影片依次为片头、四段动画和片尾，起点为 0、5、17、31、44、57 秒。影片配有中文字幕、原创音乐和音效。编码、帧数、转场和音量校验见 `media/video_checks.json`。九张全高清预览图保存在系统临时目录的 `trackb_verify` 下，影片抽帧保存在该目录的 `film` 子目录。
