// The four short explanations and the technical tables use the same results.
window.arena = (() => {
  const el = (id) => document.getElementById(id);
  const number = (id) => Number(el(id).value);
  const active = (selector, matches) =>
    document.querySelectorAll(selector).forEach((button) => {
      button.setAttribute("aria-pressed", String(matches(button.dataset)));
    });
  const pct = (n) => Number(n.toFixed(2)) + "%";
  const kb = (bytes) => (bytes / 1000).toFixed(1) + " KB";
  const sampleNames = {
    ai_bf16_train: "SmolLM2 · 基础模型到微调版的权重片段",
    ai_bf16_holdout: "SmolLM2 · 换一层未参与搜索的权重",
    ai_f16_transfer: "Pythia · 两次训练存档之间的更新",
    pkg_wheel: "Python 安装包样例 · 从 1.0.0 到 1.0.1",
  };
  const methods = {
    raw: "直接发送新版文件",
    bp_full: "把权重中相同位置的字节排在一起再压缩",
    zstd_full: "直接压缩新版文件",
    xet_64k_proxy: "把文件切成小块，复用没变的块",
    bitx_xor_bp: "对齐旧版和新版的权重，只记录哪些比特变了",
    ulp_ord_bp: "给相邻的浮点数编号，记录编号的变化",
    ulp_zigzag_bp: "对齐两版模型的权重，把微小的增减写成容易压缩的小整数",
    zip_aligned_delta: "拆开两个安装包，复用没变的文件，只给变过的文件做补丁",
    zstd_raw_delta: "直接比较两个安装包的字节，省去额外的拆包工具",
  };
  document.querySelectorAll("[data-sample]").forEach((button) =>
    button.addEventListener("click", () => {
      el("datasetSelect").value = button.dataset.sample;
      el("datasetSelect").dispatchEvent(new Event("change"));
    }),
  );
  function trial(data, sample, best, raw, size) {
    const isPackage = data.domain === "pkg_wheel";
    active("[data-sample]", (d) => (d.sample === "pkg_wheel") === isPackage);
    el("trialName").textContent = sampleNames[sample];
    el("trialMode").textContent = window.__DIFFGOLF_STATIC_DATA__
      ? "实测回放 · 逐字节比对"
      : "本地实测 · 逐字节比对";
    const count = data.codecs.length;
    const decoder = data.include_p1_decoder
      ? "这次也算上了首次下载解码器的估算大小。"
      : "假设接收端已有解码工具。";
    el("trialStory").textContent =
      "连同整份发送，我们比较了 " +
      count +
      " 种方案。最省流量的做法是" +
      methods[best.codec] +
      "，少传了 " +
      kb(raw - size) +
      "。" +
      decoder;
    const judges = data.arena_adjudication.validators;
    const verified =
      judges.length === 2 && data.arena_adjudication.adjudication_status === "VERIFIED";
    const blocked = verified && judges.every((v) => v.miners_rejected > 0);
    const toggle = el("tamperTest");
    const verdict = el("fileVerdict");
    function present(altered) {
      toggle.setAttribute("aria-pressed", String(altered));
      toggle.textContent = altered ? "返回正常更新" : "如果只改动 1 个比特呢？";
      verdict.classList.toggle("rejected", altered);
      verdict.textContent = altered
        ? blocked
          ? "×  两位验证者都拒收了被改动的文件。这份提交得分为零。"
          : "未确认两位验证者都拦截了改动。"
        : verified
          ? "✓  两位验证者独立还原，比对结果一致。"
          : "尚未取得一致的验证结果。";
    }
    present(false);
    toggle.onclick = () => present(toggle.getAttribute("aria-pressed") !== "true");
  }

  function split(id, name, newcomer, previous) {
    const vacant = Math.max(0, 100 - previous - newcomer);
    const block = el(id);
    block.innerHTML =
      '<div class="share-line"><b></b><span></span></div><div class="share-meter" aria-hidden="true"><i></i><i></i></div>';
    block.querySelector("b").textContent = name;
    block.querySelector("span").textContent =
      "新人 " +
      pct(newcomer) +
      " · 原冠军 " +
      pct(previous) +
      (vacant >= 0.005 ? " · 未分配 " + pct(vacant) : "");
    const [fresh, champion] = block.querySelectorAll("i");
    fresh.style.width = newcomer + "%";
    champion.style.width = previous + "%";
  }
  function rewards(preset, track, newcomer, previous, total) {
    active("[data-preset]", (d) => d.preset === preset);
    const incumbent = number("slInc"),
      first = number("slB1"),
      second = number("slB2");
    const lower = Math.min(first, second);
    [incumbent, first, second].forEach((rate, i) => {
      const node = el(["recordCost", "firstCost", "secondCost"][i]);
      node.textContent = Number((100 - rate).toFixed(2)) + " MB";
      node.classList.toggle("better", rate > incumbent);
    });
    let why;
    if (!el("chkExact").checked) why = "有文件未能完整还原。即使补丁再小，这次也没有新增奖励。";
    else if (number("slHits") < 21)
      why = "24 组里至少要有 21 组达标。这次通过的组数不够，新人拿不到份额。";
    else if (el("chkVacant").checked)
      why =
        "另一场 Linux 软件包比赛无人达标。按这个固定分配的示例，一半份额暂时空缺，模拟的子网收益也会下降。";
    else if (lower > incumbent)
      why =
        "两轮都打破了纪录。按较差的一轮，新人每 100 MB 还能少传 " +
        Number((lower - incumbent).toFixed(2)) +
        " MB。改进越大，新人分得越多。原冠军过去的贡献也有回报。";
    else if (preset === "duplicate_zero_gain")
      why =
        "沿用公开代码是允许的。但两轮成绩都只追平了原纪录，没有带来额外节省，所以没有新增奖励。";
    else if (Math.max(first, second) > incumbent)
      why = "只有一轮超过了原纪录。换一批文件后也要赢，才能说明这个办法值得持续奖励。";
    else why = "两轮都要比原纪录传得更少。试着在下方把两轮成绩都调高一点。";
    el("rewardStory").textContent = why;
    split("trackSplit", "这条赛道", newcomer, Number(track.track_shares_pct["3"] || 0));
    split("allSplit", "整个子网", total, previous);
    const both = el("chkBoth").checked && !el("chkVacant").checked;
    el("shareMeaning").textContent = both
      ? "新人参加了两个各占一半的赛道，两边的成绩一起计入全网。"
      : "这条赛道占总奖励的一半。新人在这里拿到 " +
        pct(newcomer) +
        "，折合全网 " +
        pct(total) +
        "。";
  }

  const budgetCells = Array.from({ length: 100 }, () => {
    const cell = document.createElement("i");
    el("budgetGrid").append(cell);
    return cell;
  });
  document.querySelectorAll("[data-tao]").forEach((button) =>
    button.addEventListener("click", () => {
      el("slSAi").value = button.dataset.tao;
      el("slSAi").dispatchEvent(new Event("input"));
    }),
  );
  function budget(body, allocation) {
    const fixed = body.mode === "n2_baseline";
    const ai = allocation.domains.ai_weights;
    const paused = ai.panel_status.startsWith("deferred");
    active("[data-tao]", (d) => !fixed && Number(d.tao) === body.ai_support_tao);
    document.querySelectorAll("#tab-demand input,[data-tao]").forEach((control) => {
      control.disabled = fixed;
    });
    el("modeN2Btn").setAttribute("aria-pressed", String(fixed));
    el("modeShenzhenBtn").setAttribute("aria-pressed", String(!fixed));
    const labels = {
      pkg_deb: "Linux 系统包",
      pkg_wheel: "Python 安装包",
      ai_weights: "AI 模型",
      general_transfer: "通用探索",
    };
    // Round cumulative boundaries so that the diagram always contains 100 squares.
    let cursor = 0,
      edge = 0;
    el("budgetKey").replaceChildren();
    for (const [key, label] of Object.entries(labels)) {
      const amount = allocation.domains[key].total_budget_pct;
      edge += amount;
      while (cursor < Math.round(edge)) budgetCells[cursor++].dataset.domain = key;
      const row = document.createElement("div");
      row.dataset.domain = key;
      row.innerHTML = "<span></span><b></b>";
      row.querySelector("span").textContent = label;
      row.querySelector("b").textContent = pct(amount);
      el("budgetKey").append(row);
    }
    const boost = pct(ai.total_budget_pct);
    let note =
      "AI 的基础份额是 10%，当前计划为 " +
      boost +
      "。行业合计最多引导三成，没用完的份额留给通用探索。";
    if (body.ai_support_tao > 0)
      note =
        "AI 从基础的 10% 提高到 " + boost + "。支持越多，额外影响越小。所有行业合计最多引导三成。";
    if (body.apply_step_limit)
      note = "上轮专项为零，每个行业本轮最多增加 5 个百分点，AI 的计划份额为 " + boost + "。";
    if (paused)
      note = "新题不足 24 组。AI 的 " + boost + " 仅为计划，本轮暂缓开考，专项份额回到基础通道。";
    if (fixed) note = "旧模式只考两类软件包，各占一半。切回自适应模式，行业需求才能改变出题计划。";
    el("budgetStory").textContent = note;
  }

  function search(data, names, replay) {
    const grid = el("raceGrid"),
      trace = data.search_trace;
    const eligible = trace.filter((t) => t.meets_speed_gate);
    const winner = eligible.find((t) => t.total_bytes === data.selected_strategy.total_bytes);
    const smallest = trace.reduce((a, b) => (b.total_bytes < a.total_bytes ? b : a));
    const describe = (t) => names[t.transform] + " + " + t.backend;
    el("searchMode").textContent = window.__DIFFGOLF_STATIC_DATA__
      ? "实测回放 · 预设组合"
      : "本地实测 · 预设组合";
    el("raceStatus").textContent =
      trace.length +
      " 组尝试 · " +
      eligible.length +
      " 组达标" +
      (winner ? " · 第 " + winner.step + " 组胜出" : " · 本次没有胜者");
    const held = data.heldout_verification.slice(0, 2);
    const good = held.filter((row) => row.exact && row.gain_over_bitx_pct > 0).length;
    el("searchStory").textContent = winner
      ? "固定胜出组合，在两份没参与筛选的模型样本上复验。其中 " +
        good +
        " 份比常用的异或差分方案传得更少。"
      : "这次没有同时满足两项条件的方案，因此没有继续复验。";
    function show(t) {
      active("[data-attempt]", (d) => Number(d.attempt) === t.step);
      const outcome = !t.exact
        ? "文件还原失败。"
        : !t.meets_speed_gate
          ? "解压没达到速度要求。"
          : winner === t
            ? "它在达标方案里传得最少。"
            : "速度达标，但还有更小的方案。";
      const reason =
        winner === t && !smallest.meets_speed_gate && smallest.total_bytes < t.total_bytes
          ? "第 " +
            smallest.step +
            " 组更小，但" +
            (smallest.exact ? "解压只有 " + smallest.decode_mb_s + " MB/s。" : "没能完整还原。")
          : "";
      const title = document.createElement("strong");
      title.textContent = "第 " + t.step + " 组 · " + describe(t);
      const stats = document.createElement("span");
      stats.textContent = "传输 " + kb(t.total_bytes) + " · 解压 " + t.decode_mb_s + " MB/s";
      el("raceChoice").replaceChildren(title, stats, outcome + reason);
    }
    grid.replaceChildren();
    trace.forEach((t, i) => {
      const cell = document.createElement("button");
      cell.dataset.attempt = t.step;
      cell.className = t === winner ? "won" : t.meets_speed_gate ? "passed" : "missed";
      const mark = t === winner ? "★" : t.meets_speed_gate ? "✓" : "×";
      cell.setAttribute(
        "aria-label",
        "第 " + t.step + " 组，" + (t === winner ? "胜出" : t.meets_speed_gate ? "达标" : "未通过"),
      );
      cell.textContent = String(t.step).padStart(2, "0") + " " + mark;
      cell.addEventListener("click", () => show(t));
      grid.append(cell);
      if (replay) cell.style.setProperty("--delay", i * 95 + "ms");
    });
    show(winner || smallest);
    grid.classList.toggle("replay", replay);
  }
  return { trial, rewards, budget, search };
})();
