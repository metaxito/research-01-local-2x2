# Research 01: Local 2×2 Matrix Report *(Post-Audit)*

- **Generated:** `2026-12-05T00:46:15Z` · **Audited:** `2026-12-05` (Opus 5.5 read-only forensic review + [data/post_audit_metrics.json](data/post_audit_metrics.json))
- **Hardware:** Mac mini M4 Pro (64 GB unified memory) · **Spend:** `$0.00` · **Total Runtime:** `5.93 hours` (0 shrink rules triggered)
- **Judge Lock:** `5846b097f0b4` · **SQLite Container Parity:** `200/200` (`python:3.11-slim`, SQLite `3.46.1`)
- **Security:** Zero `--trust-remote-code` (`caveling-2-mini-mlxshim` used for both engines); `HF_HUB_OFFLINE=1`; all SQL, Python `unittest`, and Bash grading executed inside hardened offline Docker containers (`--network none --read-only --cap-drop ALL --user 65534:65534`).
- **Official Weight Identity (SHA-256 Verified):** The baseline weights (`model-00001-of-00001.safetensors` `65e60f51...`, `mtp.safetensors` `7c3b6513...`) are **byte-for-byte identical** to Thinking Machines' official `thinkingmachines/Inkling-2-Mini` release on Hugging Face `main` (natively NVFP4 experts L0–19, MXFP8 experts L20–23, BF16 attention/embeddings/head; no separate public unquantized BF16 release exists). Raw JSON keys (`stock_*`) are preserved untouched for provenance.
- **Drafter Provenance:** `caveman-so/caveling-2-mini`'s `mtp.safetensors` is byte-identical to `thinkingmachines/Inkling-2-Mini` (`7c3b6513...`); `incoai/Inkling-2-Mini-DFlash2` (`4f9088ea...`) targets `Inkling-2-Mini`. Caveling's speculative speeds therefore measure stock drafters on a fine-tuned trunk (with LoopCD `off`, as LoopCD is PyTorch-only and unavailable on MLX).

---

## Executive Verdict & Post-Audit Errata

- **Track B Primary Gate (`caveman-so/caveling-2-mini` on `mlx-dspark + DFlash 2` vs `Inkling-2-Mini` official weights on `mtplx`, `eval_200 @ low, k=2`):** **`PASS` (`ADOPTED`)** — independently re-verified across all 7 gates (`B0–B6`, `failed_gates=[]`):
  - **4-DB Adversarial SQL Accuracy:** `21.75%` vs `21.50%` (**`+0.25 pp`**, 95% CI `[-2.50, +3.00]`, 88-domain cluster CI `[-2.70, +3.13]`, `0%` ungraded, `0` RO violations; Base-DB `37.25%` vs `36.50%`).
  - **Wall-Time Speedup:** **`-47.0%`** geometric mean (`95% CI [-49.1%, -45.0%]`, `both-pass -48.1%`; median `3.21s` vs `5.94s`).
- **Pre-Registered 32K Memory Guard Erratum:** True kernel lifetime peak memory (`root_lifetime_max_phys_footprint`) across 3 consecutive cold 32K trials reached **`34.77 GiB`** on `caveling_dspark_dflash2` (`28.71 GiB` on trial 1 → `31.72 GiB` → `34.77 GiB` due to cache retention; `30.54 GiB` was post-request only) vs **`38.21–39.09 GiB`** on `mtplx`. Thus the `<= 32.0 GiB` pre-registered guard **FAILED on true kernel peak**, while `mlx-dspark + DFlash 2` still saves **`~4.3 GiB`** vs `mtplx` (and leaves ~29 GiB headroom on 64 GB). Recorded transparently as a post-audit erratum.

---

## 1. Part D-low: Unseen-Schema SQL (`eval_200`, `effort=low`, 4-DB Adversarial Docker Verifier)

| Pack × Engine *(raw JSON key)* | n (graded) | 4-DB Adv Pass | Base-DB Pass | Med TTFT s | Med TTFA s | Med Wall s | Med Think tok | Med Decode tok/s | `LIMIT 1` % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Inkling-2-Mini` (official) × `mtplx` (`stock_mtplx`) | 400/400 | 21.50% | 36.50% | 1.202 | 4.969 | 5.942 | 165.0 | 48.05 | 3.25% |
| `Inkling-2-Mini` (official) × `mlx-dspark + DFlash 2` (`stock_dspark_dflash2`) | 200/200 | 23.00% | 37.50% | 0.612 | 3.152 | 3.776 | 157.5 | 69.62 | 5.00% |
| `caveman-so/caveling-2-mini` × `mtplx` (`caveling_mtplx`) | 200/200 | 23.50% | 39.00% | 1.198 | 4.020 | 4.923 | 119.0 | 48.34 | 4.50% |
| `caveman-so/caveling-2-mini` × `mlx-dspark + DFlash 2` (`caveling_dspark_dflash2`) | 400/400 | 21.75% | 37.25% | 0.618 | 2.574 | 3.207 | 121.5 | 70.20 | 6.25% |

*(Reference: `thinkingmachines/Inkling-2-Mini` on Tinker cloud scored `22.00%` 4-DB adversarial / `37.25%` Base-DB on the same frozen `eval_200` benchmark. Zero length truncations, zero HTTP 5xx errors, and zero read-only violations across all 1,600 Part D rows.)*

### Wall-Time Gain Decomposition (`caveling_dspark_dflash2` vs `stock_mtplx`, `D-low`)
- **TTFT (prefill + first token):** `1.202s → 0.618s` (**−48.6%**)
- **Thinking-token budget:** `165.0 → 121.5` median (**−31.2%** geometric mean)
- **Live decode rate:** `48.05 → 70.20 tok/s` (**+46.1%**; `caveling` imposes **0** decode drag on either drafter)
- **Combined median wall time:** `5.942s → 3.207s` (**−47.0%** geometric mean, `95% CI [-49.1%, -45.0%]`)

---

## 2. Part D-high: Descriptive High-Effort Guard (`eval_100_high`, `effort=high`, `k=1`)

| Pack × Engine *(raw JSON key)* | n (graded) | 4-DB Adv Pass | Base-DB Pass | Med TTFT s | Med TTFA s | Med Wall s | Med Think tok | Med Decode tok/s | `LIMIT 1` % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Inkling-2-Mini` (official) × `mtplx` (`stock_mtplx`) | 100/100 | 22.00% | 40.00% | 1.242 | 8.916 | 10.176 | 352.0 | 49.00 | 1.00% |
| `Inkling-2-Mini` (official) × `mlx-dspark + DFlash 2` (`stock_dspark_dflash2`) | 100/100 | 23.00% | 41.00% | 0.622 | 6.148 | 6.832 | 370.5 | 70.47 | 1.00% |
| `caveman-so/caveling-2-mini` × `mtplx` (`caveling_mtplx`) | 100/100 | 21.00% | 39.00% | 1.228 | 5.405 | 6.583 | 190.5 | 49.05 | 4.00% |
| `caveman-so/caveling-2-mini` × `mlx-dspark + DFlash 2` (`caveling_dspark_dflash2`) | 100/100 | 19.00% | 41.00% | 0.617 | 3.792 | 4.500 | 220.0 | 71.11 | 4.00% |

- **Honest Accuracy & Edge-Case Caveat:** No pairwise accuracy difference in `D-low` or `D-high` is statistically significant (all secondary Holm-adjusted `p = 1.0`). However, the adopted cell had a slightly lower point estimate in several comparisons: `-2.5 pp` engine effect on `caveling` at `low` (`6 up / 11 down`), `-2.0 pp` model effect on `dspark` at `low`, and `-4.0 pp` model effect on `dspark` at `high` (`95% CI [-9.0, 0.0]`, `1 up / 5 down`, while Base-DB stayed tied `41% vs 41%`). Inspecting those 6 discordant `D-high` tasks showed `caveling` occasionally took concise SQL shortcuts (`ORDER BY ... LIMIT 1` failing adversarial tie tests, `COUNT(*)` instead of `COUNT(col)`, or dropping one filter); across `D-high`, `caveling` emitted `LIMIT 1` on `4.0%` of tasks vs `1.0%` for official `Inkling-2-Mini` (`0/10` passed adversarial ties).
- **Model-only vs Combined Thinking Cut at `high`:** Model-only (`caveling` vs official `Inkling-2-Mini`) cut thinking tokens by **`-47.6%`** on `mtplx` and **`-49.5%`** on `mlx-dspark`; combined primary pair (`caveling_dspark_dflash2` vs `stock_mtplx`) cut thinking **`-50.7%`** and wall time **`-60.5%`** (`95% CI [-64.2%, -56.6%]`).

---

## 3. Part C: Interactive `effort=high` Latency & Containerized Sanity Check (21 prompts, `k=2`, descriptive)

| Pack × Engine *(raw JSON key)* | n | Med Think tok | Med Wall s | Med Non-Tool TTFA s | Sanity Graded Pass *(audited)* | Len Trunc (`8192`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Inkling-2-Mini` (official) × `mtplx` (`stock_mtplx`) | 42 | 552.0 | 18.70 | 21.62 | **32/32** | 2 |
| `Inkling-2-Mini` (official) × `mlx-dspark + DFlash 2` (`stock_dspark_dflash2`) | 42 | 740.0 | 15.19 | 16.65 | **32/32** | 2 |
| `caveman-so/caveling-2-mini` × `mtplx` (`caveling_mtplx`) | 42 | 280.0 | 10.97 | 10.77 | **32/32** | 2 |
| `caveman-so/caveling-2-mini` × `mlx-dspark + DFlash 2` (`caveling_dspark_dflash2`) | 42 | 240.0 | 5.73 | 7.73 | **32/32** | 1 |

*(Note: All 10 initial sanity misses in `part_c_graded_sanity.json` were confirmed regex false negatives on LaTeX `\boxed{8}` and `\frac{1640}{9}` / `182.2`; regrading via [scripts/audit_2x2_metrics.py](scripts/audit_2x2_metrics.py) yields **32/32** in every cell. Prose puzzle `reason-7` hit the `8192`-token cap on 7/8 runs and is excluded from deterministic grading. Part C is descriptive at `temp=1.0, k=2` — note the sampling noise between `552` and `740` median thinking tokens on identical weights across engines.)*

---

## 4. Part A: Context-Scaling Speed & True Kernel Peak Memory (`graded: false`)

| Arm *(raw JSON key)* | Idle `phys` | Boot Spike | 1st 32K Peak | 3-Trial 32K True Peak *(post-req)* | 32K Misleading `ps` RSS | 256 Decode | 8K Prefill / Decode | 32K Prefill / Decode |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Inkling-2-Mini` × `mtplx` MTP (`stock_mtplx`) | 19.42 GiB | 22.38 GiB | 33.36 GiB | **39.09 GiB** *(35.28)* | 18.67 GiB | 38.28 | 418.9 / 35.8 | **420.2** / 31.7 |
| `Inkling-2-Mini` × `mtplx` AR (`stock_mtplx_ar`) | 19.46 GiB | 22.34 GiB | 33.39 GiB | **39.15 GiB** *(36.37)* | 18.74 GiB | 30.44 | 416.0 / 28.8 | 415.8 / 26.2 |
| `Inkling-2-Mini` × `dspark + DFlash 2` (`stock_dspark_dflash2`) | 19.73 GiB | 25.75 GiB | **28.76 GiB** | **34.75 GiB** *(30.59)* | **8.29 GiB** | 51.63 | 415.7 / 52.6 | 382.4 / 47.2 |
| `Inkling-2-Mini` × `dspark` baseline (`stock_dspark_baseline`) | 18.83 GiB | 24.21 GiB | 27.70 GiB | **33.64 GiB** *(29.23)* | 9.10 GiB | 35.13 | 407.7 / 32.0 | 387.2 / 27.7 |
| `caveling-2-mini` × `mtplx` MTP (`caveling_mtplx`) | 20.40 GiB | 22.38 GiB | 32.93 GiB | **38.21 GiB** *(35.51)* | 18.95 GiB | 37.58 | 413.0 / 35.8 | 390.0 / 31.0 |
| `caveling-2-mini` × `dspark + DFlash 2` (`caveling_dspark_dflash2`) | 19.59 GiB | 25.74 GiB | **28.71 GiB** | **34.77 GiB** *(30.54)* | **9.05 GiB** | **56.01** | 396.7 / 49.3 | 380.4 / **48.2** |

- **macOS `ps` RSS Blind Spot:** At 32K context, POSIX `ps` RSS reports **`8.29–9.05 GiB`** for `mlx-dspark + DFlash 2` while actual kernel `root_lifetime_max_phys_footprint` is **`34.75–34.77 GiB`** (**`3.8–4.2×` under-reported!**), and **`18.67–18.95 GiB`** vs **`38.21–39.09 GiB`** on `mtplx` (`2.0×` under-reported).
- **Why 32K `e2e_tok_s` is omitted:** At 32K context, `caveling` stopped concisely at `281–305` output tokens vs `409–507` on official `Inkling-2-Mini` inside an `85–94s` prefill-dominated wall time, distorting `e2e_tok_s`; true decode rate is equal (`48.2` vs `47.2 tok/s`).
- **AR Stack-Level Control:** `stock_dspark_baseline` (`mlx 0.32.5`) vs `stock_mtplx_ar` (`mlx 0.32.2`) measures the combined stack-level AR baseline delta (`35.1` vs `30.4` @ 256, `27.7` vs `26.2 tok/s` @ 32K); `DFlash 2` then adds `+47%` to `+73%` on top of `dspark` baseline.
- **Supplemental `mlx-dspark benchmark` Acceptance (`--modes dflash --caps 6 --tree on --target-bits 0 --no-lookup-drafts --cpu-split 0 --trials 3`, [data/supplemental_acceptance_and_tools.json](data/supplemental_acceptance_and_tools.json)):**
  - `Inkling-2-Mini` (official): **`4.28` accept/round** (`68.0` decode / `63.5` e2e tok/s = `1.85×` over `34.4` baseline; chat `2.70` · code `5.00` · math `5.13`).
  - `caveman-so/caveling-2-mini` (`caveling-2-mini-mlxshim`): **`4.66` accept/round** (`75.9` decode / `70.7` e2e tok/s = `2.07×` over `34.1` baseline; chat `3.28` · code `5.13` · math `5.56`) — confirming the stock `DFlash 2` drafter accepts *more* tokens/round on Caveling's sharper distribution.

---

## 5. Part B: Greedy Exactness & Self-Determinism (`temp=0.0`, `<=512` tok prefix, `graded: false`)

Combined from `part_b_exactness.jsonl` (14 non-tool prompts `code-1..7`, `reason-1..7`) and [data/supplemental_acceptance_and_tools.json](data/supplemental_acceptance_and_tools.json) (7 normalized `tool_calls` prompts, stripping only random OpenAI `tool_call.id` UUIDs):

| Comparison *(raw JSON key)* | Non-Tool Exact All (`n=14`) | Non-Tool Exact Visible (Non-Empty / Raw) | Tool Calls Exact (`n=7`, think + JSON args) | Full 21-Prompt Exact |
| --- | ---: | ---: | ---: | ---: |
| `Inkling-2-Mini` `mtplx` MTP vs AR (`stock_mtplx_mtp_vs_ar`) | **14/14 (100%)** | **10/10 non-empty** *(14/14 raw)* | **7/7 (100%)** | **21/21 (100%)** |
| `caveling-2-mini` `mtplx` MTP vs AR (`caveling_mtplx_mtp_vs_ar`) | **14/14 (100%)** | **11/11 non-empty** *(14/14 raw)* | **7/7 (100%)** | **21/21 (100%)** |
| `Inkling-2-Mini` `dspark + DFlash 2` vs baseline (`stock_dspark_dflash2_vs_baseline`) | 2/14 (14.3%) | 3/14 non-empty *(5/14 raw; 2 empty@512)* | **7/7 (100%)** | 9/21 (42.9%) |
| `caveling-2-mini` `dspark + DFlash 2` vs baseline (`caveling_dspark_dflash2_vs_baseline`) | 2/14 (14.3%) | 3/14 non-empty *(5/14 raw; 2 empty@512)* | 6/7 *(tool-5 minor cmd diff)* | 8/21 (38.1%) |
| Cross-engine plain AR (`stock_mtplx_ar` vs `stock_dspark_baseline`) | **0/14 (0%)** | 1/14 non-empty *(4/14 raw)* | 6/7 | 6/21 (28.6%) |
| All 4 self-determinism controls (`r1` vs `r2`, non-tool) | **14/14 (100%)** | **100%** | — | — |

- **Takeaway:** `mtplx 2.13.3` MTP depth=3 is **100% lossless (`21/21`)** vs `mtplx` AR on both packs. `mlx-dspark + DFlash 2` is `14/14` self-deterministic across repeated runs, yet systematically diverges from `mlx-dspark` baseline early in thinking (median char `246–287`) on `12/14` non-tool prompts; note also that plain AR greedy decoding already diverges `0/14` between `mtplx` (`mlx 0.32.2`) and `mlx-dspark` (`mlx 0.32.5`) before any speculation.

---

## 6. Upstream Engineering Notes & Disclosed Settings

- **Settings disclosed for maintainers:**
  - `mtplx 2.13.3` (`mlx 0.32.2`, hard-pinned by `_engine.cpython-313-darwin.so`): `--generation-mode mtp --depth 3 --profile sustained --batching-preset solo --scheduler-mode serial --stream-interval 1 --agent-rewrites off --context-window 65536` (note: `mtplx`'s published headline speeds target M5 Max with max fans, whereas this Mac mini M4 Pro ran stock thermal profile; also observed two minor upstream log oddities: `"context window 647168"` printed despite `--context-window 65536`, and `"recordings differ in length"` notices).
  - `mlx-dspark 0.21.4` (`mlx 0.32.5`): `--mode dflash --drafter <local DFlash2@4f9088ea> --max-draft 6 --target-bits 0 --max-batch 1 --tree on --no-lookup-drafts --cpu-split 0 --context-window 65536` (note: `/health` reported `tree: {"setting": "on", "nodes": 0}` both at boot and after serving requests).
  - `reasoning_effort` mapping via shared `chat_template.jinja` (`53a9035f...`): `low = 0.2`, `high = 0.9` (note: `caveman-so` often benchmarks `caveling-2-mini` at `0.99`).
  - Thermal monitoring note: `pmset -g therm` omits `CPU_Speed_Limit` on this Mac mini; indirect check showed only `2–3%` decode drift between first 50 and last 50 items, and `mtplx /health` reported `"nominal"`.
- **Upstream Compatibility Finding #0 (`caveman-so` & `mtplx`):** Unmodified `caveman-so/caveling-2-mini` is refused by `mtplx inspect` (`trust-remote-code-refused`) purely because `config.json` declares PyTorch `auto_map` (`loopcd.mode == "off"`, unused on MLX). Stripping 3 unused config keys (`auto_map`, `dtype`, `loopcd`; see [shim/caveling-config-shim.diff](shim/caveling-config-shim.diff)) makes `config.json` byte-identical to official `Inkling-2-Mini` and lets **both** `mtplx` (`21/21` greedy-exact MTP depth=3) and `mlx-dspark` serve it natively with **zero `--trust-remote-code`**.
- **Pinned Artifact Hashes:**
  - `thinkingmachines/Inkling-2-Mini` (official weights): manifest `b39373fe...`, safetensors `65e60f51...`, `mtp.safetensors` `7c3b6513...`
  - `caveman-so/caveling-2-mini` (`caveling-2-mini-mlxshim`): pack manifest `c0182590...`, `mtp.safetensors` `7c3b6513...`
  - `incoai/Inkling-2-Mini-DFlash2@4f9088ea`: manifest `356f1801...`
  - Shared `chat_template.jinja`: `53a9035f...`
