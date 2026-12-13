// Browser version of the slider scenarios in demo/server.py. Each track starts at full budget (saving >= 5%).
function incentiveSimulation(p) {
  if (p.preset) return measurements.presets[p.preset];
  const saved = Math.min(p.challenger_b1_pct, p.challenger_b2_pct);
  const d =
    p.exact_all_24 && p.hits_24 >= 21
      ? Math.max(0, (saved - p.incumbent_saving_pct) / (100 - p.incumbent_saving_pct))
      : 0;
  const share = 100 * (1 - (1 - d) ** 64);
  const winner = share * (p.challenger_both_tracks && !p.deb_vacant ? 1 : 0.5);
  const held = p.deb_vacant ? 50 : 0;
  const totals = [held, 100 - held - winner, winner];
  const max = Math.max(...totals);
  const weights = totals.map((x) => Math.round((x / max) * 65535));
  const sum = weights.reduce((a, b) => a + b);
  const rows = totals.map((value, i) => ({
    uid: [0, 3, 4][i],
    name: ["空缺留存", "老冠军", "挑战者"][i],
    suggested_weight_pct: value,
    u16_weight: weights[i],
    u16_normalized_pct: (weights[i] / sum) * 100,
  }));
  const ratio = (1 - held / 100) / (1 - (0.01 * held) / 100),
    theta = 0.005618583;
  const retention = (ratio ** 4 * (0.01 ** 3 + theta ** 3)) / ((0.01 * ratio) ** 3 + theta ** 3);
  return {
    title: "自定义 S7 + M12 + M3 交互模拟",
    tracks: {
      wheel: { track_shares_pct: { 4: share }, steps: [{}, { relative_improvement_d: d }] },
    },
    global_row: {
      rows,
      miner_burned_ratio_pct: held,
      dtao_hill_gate_tao_retention_at_d0_1pct: 100 * retention,
    },
  };
}
function demandSimulation(p) {
  const k = p.split_wallet_count;
  if (p.mode === "n2_baseline") {
    const result = structuredClone(measurements.baseline);
    result.split_wallet_stress_test.split_wallet_count = k;
    return result;
  }
  const keys = ["pkg_deb", "pkg_wheel", "ai_weights", "general_transfer"];
  const sum = (values) => values.reduce((a, b) => a + b, 0);
  function allocate(wallets) {
    // Preserve integer TAO totals, distributing the remainder to the first wallets.
    const ai = sum(
      Array.from(
        { length: wallets },
        (_, i) => Math.floor(p.ai_support_tao / wallets) + (i < p.ai_support_tao % wallets ? 1 : 0),
      ),
    );
    const claims = [p.deb_support_tao, p.wheel_support_tao, ai, 0].map(
      (v) => (20 * v) / (10000 + v),
    );
    const scale = 30 / Math.max(30, sum(claims));
    const extra = claims.map((x) => Math.min(x * scale, p.apply_step_limit ? 5 : 20));
    const base = [25, 25, 10, 10],
      free = 30 - sum(extra);
    const totals = base.map((x, i) => x + extra[i] + (i === 3 ? free : 0));
    const scarce = p.ai_available_families < 24;
    const active = totals.map((x, i) => (i === 2 && scarce ? 0 : x));
    const quota = active.map((x) => (12 * x) / sum(active));
    const slots = quota.map((x) => Math.floor(x + 1e-10));
    const order = keys
      .map((key, i) => ({ key, i, part: Math.round((quota[i] - slots[i]) * 1e10) }))
      .sort((a, b) => b.part - a.part || a.key.localeCompare(b.key));
    for (const { i } of order.slice(0, 12 - sum(slots))) slots[i]++;
    const steered = sum(extra) - (scarce ? extra[2] : 0);
    const u = Math.min(19660, Math.round((65535 * steered) / 100 + 1e-10));
    const domains = Object.fromEntries(
      keys.map((key, i) => [
        key,
        {
          label: measurements.baseline.allocation.domains[key].label,
          base_floor_pct: base[i],
          final_steer_pct: extra[i],
          total_budget_pct: totals[i],
          extra_research_slots: slots[i],
          panel_status: active[i] ? "active_24_family_panel" : "deferred_scarce_no_duplication",
        },
      ]),
    );
    return {
      domains,
      sum_check_pct: sum(totals),
      base_floor_total_pct: 70 + free,
      active_steered_total_pct: steered,
      dual_mechanism_split: {
        mech0_base_pct: 100 - steered,
        mech1_steered_pct: steered,
        mech0_u16: 65535 - u,
        mech1_u16: u,
        u16_sum_check: 65535,
        execution_note: scarce ? "AI 题源不足，专项份额回拨基础盘。" : "各领域题源均已就绪。",
      },
    };
  }
  const allocation = allocate(1),
    split = allocate(k);
  const delta = (field) =>
    Math.max(
      ...keys.map((key) => Math.abs(allocation.domains[key][field] - split.domains[key][field])),
    );
  return {
    allocation,
    split_wallet_stress_test: {
      single_ai_budget_pct: allocation.domains.ai_weights.total_budget_pct,
      split_ai_budget_pct: split.domains.ai_weights.total_budget_pct,
      split_wallet_count: k,
      max_abs_diff_pct: delta("total_budget_pct"),
      max_slot_diff: delta("extra_research_slots"),
    },
  };
}
