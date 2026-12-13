# Data Attribution, License & Modification Notice (`data/`)

All demo fixtures stored in `data/` are strictly treated as **opaque binary byte payloads** for lossless compression and SHA-256 verification tests. No model weights are executed for inference, and no wheel package is installed.

---

## 1. Real Apache-2.0 Model Weight Slices (`ai_bf16_train`, `ai_bf16_holdout`, `ai_f16_transfer`)

These three `.safetensors` pairs are small deterministic tensor slices extracted locally from publicly distributed **Apache License 2.0** checkpoints so that the offline competition repository remains lightweight (2.67 MiB / 2.80 MB total across all 4 pairs) while demonstrating real BF16 Base→SFT and F16 training-step weight updates.

### A. `ai_bf16_train` & `ai_bf16_holdout` (BF16 Base → SFT)
- **Upstream Repositories**:
  - Old: `https://huggingface.co/HuggingFaceTB/SmolLM2-135M` (`model.safetensors`, full-file SHA-256 prefix `80521b40281d6ce7...`)
  - New: `https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct` (`model.safetensors`, full-file SHA-256 prefix `5af571cbf074e6d2...`)
- **Upstream License**: Apache License 2.0 (HuggingFaceTB / Hugging Face)
- **Modification Statement**: Extracted 2 small BF16 tensor slices (`131,072` BF16 elements = 262,144 B per tensor, ~524 KiB per `.safetensors` file) via `data/build_demo_data.py` without altering the underlying BF16 bit representation of the sliced elements:
  - `ai_bf16_train`: `model.layers.0.self_attn.q_proj.weight` + `model.layers.0.self_attn.o_proj.weight`
    - `ai_bf16_train_old.safetensors`: `524,687 B`, SHA-256 `c36449615b99d7d2719285b40885135c2006054e1232f5e895f166dd060bf758`
    - `ai_bf16_train_new.safetensors`: `524,687 B`, SHA-256 `e149ceda85399d95b4083e16d5a7b9547d739bd2cb96fdf3dc84aeac3f093e1a`
  - `ai_bf16_holdout`: `model.layers.15.mlp.gate_proj.weight` + `model.layers.15.mlp.up_proj.weight`
    - `ai_bf16_holdout_old.safetensors`: `524,684 B`, SHA-256 `25da126863de99c20fc7130304690a5ae57d924856d56183442408cd4043f6e1`
    - `ai_bf16_holdout_new.safetensors`: `524,684 B`, SHA-256 `cf840dafdf92af4295b5d5b5b4dcfcead72aa94204997c4e2825270440631ed2`

### B. `ai_f16_transfer` (F16 Pretraining `step130000 → step140000`, 10k-Step Interval)
- **Upstream Repository**:
  - `https://huggingface.co/EleutherAI/pythia-14m`
  - Old revision: `step130000` (`model.safetensors`, full-file SHA-256 prefix `327ec8ced168e1be...`)
  - New revision: `step140000` (`model.safetensors`, full-file SHA-256 prefix `5ac655e21f6d9e95...`)
- **Upstream License**: Apache License 2.0 (EleutherAI)
- **Modification Statement**: Extracted 2 small F16 tensor slices (`gpt_neox.layers.0.attention.query_key_value.weight` and `gpt_neox.layers.2.mlp.dense_h_to_4h.weight`, ~230 KiB per `.safetensors` file) via `data/build_demo_data.py` without modifying the sliced F16 bit representation:
  - `ai_f16_transfer_old.safetensors`: `229,779 B`, SHA-256 `701a71b0305c4961440f9f2bf6109e37c3c50088d24c25d56894ba731acea52f`
  - `ai_f16_transfer_new.safetensors`: `229,779 B`, SHA-256 `cba0a98cc2506ff5b2ed859fb693d98a77a4f6c129344cbea29610aac07feeb6`

### C. Apache License 2.0 Summary Notice
Licensed under the Apache License, Version 2.0 (the "License"); you may not use these weight slices except in compliance with the License. You may obtain a copy of the License at `https://www.apache.org/licenses/LICENSE-2.0` (and in `data/LICENSE-APACHE-2.0.txt` in this directory). Unless required by applicable law or agreed to in writing, software and data distributed under the License are distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.

---

## 2. Original Synthetic Python Wheel Fixture (`pkg_wheel`)

- **Files**:
  - `pkg_wheel_old.whl` (`120,886 B`, SHA-256 `430a48b53b5fad377d52be634bf090b08fd453de921f7408f1b706936927c09c`)
  - `pkg_wheel_new.whl` (`121,181 B`, SHA-256 `e729f1bf845358cef9dfc0ee8c957f56d0a944efa1ddb89cb631df3e3ddaf818`)
- **Origin & License**: 100% original deterministic fixture generated locally by `data/build_demo_data.py` (MIT License) to demonstrate DEFLATE container-aware lossless diffing (`121,181 B → 1,664 B`, exact `.whl` SHA-256 restoration) and cross-domain negative transfer without redistributing third-party PyPI binaries.
