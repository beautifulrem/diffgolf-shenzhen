"""Build static GitHub Pages bundle with real pre-computed fixtures & live JS fallback.

Generates _site/ containing:
  - index.html      (winc.si-style Diffgolf MVP with full client-side interactivity)
  - proposal.pdf    (9-page illustrated Diffgolf Whitepaper PDF)
  - deck.pdf        (9-slide Pitch Deck PDF)
  - deck.pptx       (9-slide Animated Pitch Deck PPTX)
  - demo.mp4        (66s Flagship Demo Video)
  - localnet_e2e_evidence.json / localnet_dual_mech_evidence.json
  - .nojekyll
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from demo.server import ILLUSTRATIONS, app

STATIC_SHIM = r"""
  <script>
    // Static GitHub Pages interactive engine (runs exact pre-measured byte fixtures + live JS M3/demand math)
    (function () {
      const D = window.__DIFFGOLF_STATIC_DATA__;
      if (!D) return;
      const origFetch = window.fetch.bind(window);

      function simIncentives(body) {
        if (body.preset && D.incentive_presets[body.preset]) {
          return D.incentive_presets[body.preset];
        }
        const inc = Math.max(0, Math.min(99, Number(body.incumbent_saving_pct ?? 10))) / 100;
        const b1 = Math.max(0, Math.min(99, Number(body.challenger_b1_pct ?? 10.85))) / 100;
        const b2 = Math.max(0, Math.min(99, Number(body.challenger_b2_pct ?? 10.85))) / 100;
        const hits = Number(body.hits_24 ?? 24);
        const exact = Boolean(body.exact_all_24 ?? true);
        const both = Boolean(body.challenger_both_tracks ?? false);
        const vacant = Boolean(body.deb_vacant ?? false);

        const b0 = 1 - inc;
        const v0 = Math.min(1, Math.max(0, (1 - b0) / 0.05));
        const dEff = exact && hits >= 21 ? Math.min(b1, b2) : 0;
        const b1Cost = 1 - dEff;
        let chalTrack = 0, incTrack = v0, relD = 0;
        if (b1Cost < b0 && dEff > 0) {
          const v1 = Math.min(1, Math.max(0, (1 - b1Cost) / 0.05));
          const r = Math.pow(b1Cost / b0, 64);
          relD = 1 - b1Cost / b0;
          incTrack = v0 * r;
          chalTrack = Math.max(0, v1 - incTrack);
        }
        const whlInc = incTrack * 100, whlChal = chalTrack * 100;
        const debInc = vacant ? 0 : (both ? whlInc : v0 * 100);
        const debChal = vacant ? 0 : (both ? whlChal : 0);
        const gInc = 0.5 * (whlInc + debInc);
        const gChal = 0.5 * (whlChal + debChal);
        const gO = Math.max(0, 100 - gInc - gChal);
        const s = 0.01 * (1 - gO / 100) / (1 - 0.01 * gO / 100);
        const theta = 0.005618583;
        const gate = (s <= 0 ? 0 : (s / (1 + Math.pow(theta / s, 3))) / (0.01 / (1 + Math.pow(theta / 0.01, 3)))) * 100;
        const rows = [
          { uid: 0, name: "空缺留存槽（未分配）", suggested_weight_pct: gO },
          { uid: 3, name: "老冠军矿工", suggested_weight_pct: gInc },
          { uid: 4, name: "新挑战矿工", suggested_weight_pct: gChal },
        ];
        const maxWeight = Math.max(gO, gInc, gChal);
        for (const row of rows) {
          const weight = row.suggested_weight_pct / maxWeight * 65535;
          const floor = Math.floor(weight);
          row.u16_weight = Math.abs(weight - floor - 0.5) < 1e-9 ? floor + floor % 2 : Math.round(weight);
        }
        const sum = rows.reduce((total, row) => total + row.u16_weight, 0);
        for (const row of rows) row.u16_normalized_pct = 100 * row.u16_weight / sum;
        return {
          title: "自定义参数实时演练",
          tracks: { wheel: { track_shares_pct: { "3": whlInc, "4": whlChal }, steps: [{ relative_improvement_d: 0 }, { relative_improvement_d: relD }] } },
          global_row: { rows, miner_burned_ratio_pct: gO, dtao_hill_gate_tao_retention_at_d0_1pct: gate },
        };
      }

      function allocateDemand(body, aiWallets) {
        const mode = body.mode || "shenzhen_steered";
        const sAi = aiWallets.reduce((sum, value) => sum + value, 0);
        const sDeb = Math.max(0, Number(body.deb_support_tao ?? 0));
        const sWhl = Math.max(0, Number(body.wheel_support_tao ?? 0));
        const avail = Number(body.ai_available_families ?? 24);
        const stepLim = Boolean(body.apply_step_limit ?? false);

        if (mode === "n2_baseline") {
          const domains = {
            pkg_deb: { label: "Linux 系统包 (deb)", base_floor_pct: 50, final_steer_pct: 0, total_budget_pct: 50, extra_research_slots: 0, panel_status: "active_24_family_panel" },
            pkg_wheel: { label: "Python 安装包 (wheel)", base_floor_pct: 50, final_steer_pct: 0, total_budget_pct: 50, extra_research_slots: 0, panel_status: "active_24_family_panel" },
            ai_weights: { label: "AI 模型权重 (safetensors)", base_floor_pct: 0, final_steer_pct: 0, total_budget_pct: 0, extra_research_slots: 0, panel_status: "inactive_in_n2" },
            general_transfer: { label: "跨领域通用迁移", base_floor_pct: 0, final_steer_pct: 0, total_budget_pct: 0, extra_research_slots: 0, panel_status: "inactive_in_n2" },
          };
          return { sum_check_pct: 100, base_floor_total_pct: 100, active_steered_total_pct: 0, domains, dual_mechanism_split: null };
        }

        const sat = (s) => 20 * s / (10000 + s);
        const rAi = sat(sAi), rDeb = sat(sDeb), rWhl = sat(sWhl);
        const rSum = rAi + rDeb + rWhl;
        const scale = rSum > 30 ? 30 / rSum : 1;
        let aAi = rAi * scale, aDeb = rDeb * scale, aWhl = rWhl * scale;
        if (stepLim) { aAi = Math.min(aAi, 5); aDeb = Math.min(aDeb, 5); aWhl = Math.min(aWhl, 5); }
        const steerSum = aAi + aDeb + aWhl;
        const unused = Math.max(0, 30 - steerSum);
        const pDeb = 25 + aDeb, pWhl = 25 + aWhl, pAi = 10 + aAi;
        const pGen = 10 + unused;
        const mech1 = aDeb + aWhl + (avail >= 24 ? aAi : 0);
        const mech0 = 100 - mech1;
        const m1u16 = Math.min(19660, Math.round((mech1 / 100) * 65535));
        const m0u16 = 65535 - m1u16;
        const domains = {
          pkg_deb: { label: "Linux 系统包 (deb)", base_floor_pct: 25, final_steer_pct: aDeb, total_budget_pct: pDeb, extra_research_slots: 0, panel_status: "active_24_family_panel" },
          pkg_wheel: { label: "Python 安装包 (wheel)", base_floor_pct: 25, final_steer_pct: aWhl, total_budget_pct: pWhl, extra_research_slots: 0, panel_status: "active_24_family_panel" },
          ai_weights: { label: "AI 模型权重 (safetensors)", base_floor_pct: 10, final_steer_pct: aAi, total_budget_pct: pAi, extra_research_slots: 0, panel_status: avail >= 24 ? "active_24_family_panel" : "deferred_scarce_no_duplication" },
          general_transfer: { label: "跨领域通用迁移", base_floor_pct: 10, final_steer_pct: 0, total_budget_pct: pGen, extra_research_slots: 0, panel_status: "active_24_family_panel" },
        };
        // Hamilton rounding over active domains only. Keep the plan visible if a panel is deferred.
        const keys = Object.keys(domains).filter(k => domains[k].panel_status === "active_24_family_panel");
        const total = keys.reduce((sum, k) => sum + domains[k].total_budget_pct, 0);
        const remainder = {};
        let remaining = 12;
        for (const k of keys) {
          const ideal = 12 * domains[k].total_budget_pct / total;
          const slots = Math.floor(ideal + 1e-12);
          domains[k].extra_research_slots = slots;
          remaining -= slots;
          remainder[k] = ideal - slots;
        }
        keys.sort((a, b) => {
          const diff = remainder[b] - remainder[a];
          return Math.abs(diff) < 1e-12 ? a.localeCompare(b) : diff;
        });
        for (const k of keys.slice(0, remaining)) domains[k].extra_research_slots++;
        return {
          sum_check_pct: pDeb + pWhl + pAi + pGen,
          base_floor_total_pct: 100 - steerSum,
          active_steered_total_pct: mech1,
          domains,
          dual_mechanism_split: {
            mech0_base_pct: mech0, mech1_steered_pct: mech1,
            mech0_u16: m0u16, mech1_u16: m1u16, u16_sum_check: m0u16 + m1u16,
          },
        };
      }

      function simDemand(body) {
        const amount = Math.max(0, Number(body.ai_support_tao ?? 10000));
        const count = Math.max(1, Number(body.split_wallet_count ?? 1));
        // The UI uses whole TAO. Distribute the remainder without losing any stake.
        const wallets = Array.from({length: count}, (_, i) =>
          Math.floor(amount / count) + Number(i < amount % count));
        const allocation = allocateDemand(body, [amount]);
        const single = allocation.domains, split = allocateDemand(body, wallets).domains;
        const difference = field => Math.max(...Object.keys(single).map(k =>
          Math.abs(single[k][field] - split[k][field])));
        return {
          allocation,
          split_wallet_stress_test: {
            single_wallet_count: 1, split_wallet_count: count,
            single_ai_budget_pct: single.ai_weights.total_budget_pct,
            split_ai_budget_pct: split.ai_weights.total_budget_pct,
            max_abs_diff_pct: difference("total_budget_pct"),
            max_slot_diff: difference("extra_research_slots"),
          },
        };
      }

      window.fetch = async function (url, opts) {
        const path = String(url);
        if (path.startsWith("/api/")) {
          const body = opts && opts.body ? JSON.parse(opts.body) : {};
          let resObj = null;
          if (path === "/api/challenge") {
            const key = `${body.dataset || "ai_bf16_train"}__${body.include_p1_decoder ? "p1" : "p0"}`;
            resObj = D.challenges[key];
          } else if (path === "/api/search") {
            resObj = D.search;
          } else if (path === "/api/incentives/simulate") {
            resObj = simIncentives(body);
          } else if (path === "/api/demand/simulate") {
            resObj = simDemand(body);
          }
          if (resObj) {
            return new Response(JSON.stringify(resObj), { status: 200, headers: { "Content-Type": "application/json" } });
          }
        }
        return origFetch(url, opts);
      };
    })();
  </script>
"""


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    client = TestClient(app)
    challenges = {}
    for ds in ("ai_bf16_train", "ai_bf16_holdout", "ai_f16_transfer", "pkg_wheel"):
        for p1 in (False, True):
            r = client.post("/api/challenge", json={"dataset": ds, "include_p1_decoder": p1})
            assert r.status_code == 200, (ds, p1, r.text)
            challenges[f"{ds}__{'p1' if p1 else 'p0'}"] = r.json()

    incentive_presets = {}
    for pk in ("n2_worked_45_52", "duplicate_zero_gain", "cross_period_regression", "vacant_deb_hill_warning"):
        r = client.post("/api/incentives/simulate", json={"preset": pk})
        assert r.status_code == 200, (pk, r.text)
        incentive_presets[pk] = r.json()

    r_search = client.post("/api/search")
    assert r_search.status_code == 200
    search_data = r_search.json()

    static_payload = {
        "challenges": challenges,
        "incentive_presets": incentive_presets,
        "search": search_data,
    }

    html = (ROOT / "demo/static/index.html").read_text(encoding="utf-8")
    # Inject static pre-measured payload + fetch shim before the page's main script
    inject = (
        f"<script>window.__DIFFGOLF_STATIC_DATA__ = {json.dumps(static_payload, ensure_ascii=False)};</script>"
        + STATIC_SHIM
    )
    anchor = "  <script>\n    const $ = (id) => document.getElementById(id);"
    assert anchor in html, "Could not find script anchor in demo/static/index.html"
    # The interactive graphic and motion styles are shared with the offline FastAPI demo.
    assets = out_dir / "static"
    assets.mkdir(exist_ok=True)
    for name in ("studio.css", "studio.js", "arena.css", "arena.js"):
        shutil.copy2(ROOT / "demo/static" / name, assets / name)
    illustrations = out_dir / "illustrations"
    illustrations.mkdir(exist_ok=True)
    for name in ILLUSTRATIONS:
        shutil.copy2(ROOT / "docs/figures" / f"illus_{name}.jpg", illustrations / f"{name}.jpg")
    html = html.replace(anchor, inject + "\n" + anchor, 1)
    (out_dir / "index.html").write_text(html, encoding="utf-8")

    # Copy flagship deliverables to clean canonical URLs matching Typeform!
    shutil.copy2(ROOT / "docs/Diffgolf_Proposal_Shenzhen.pdf", out_dir / "proposal.pdf")
    shutil.copy2(ROOT / "presentation/Diffgolf_Shenzhen_Deck.pdf", out_dir / "deck.pdf")
    shutil.copy2(ROOT / "presentation/Diffgolf_Shenzhen_Deck.pptx", out_dir / "deck.pptx")
    shutil.copy2(ROOT / "media/diffgolf_shenzhen_demo.mp4", out_dir / "demo.mp4")
    shutil.copy2(ROOT / "docs/localnet_e2e_evidence.json", out_dir / "localnet_e2e_evidence.json")
    shutil.copy2(ROOT / "docs/localnet_dual_mech_evidence.json", out_dir / "localnet_dual_mech_evidence.json")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Built static GitHub Pages bundle in {out_dir} ({len(list(out_dir.iterdir()))} files)")


if __name__ == "__main__":
    main()
