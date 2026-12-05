# Metaxito Research 01: Inkling-2-Mini, 3.26× faster on a Mac mini M4 Pro (64 GB)

Data, post-audit analysis script, 3-key MLX config shim, and figures for **[Metaxito Research 01](https://metaxito.com/research/01-local-2x2/)** — a pre-registered 2×2 local benchmark (`thinkingmachines/Inkling-2-Mini` vs `caveman-so/caveling-2-mini`, on `mtplx` MTP vs `mlx-dspark + DFlash 2`) run on one Mac mini M4 Pro (64 GB) for `$0`.

![Figure 1: 2×2 Benchmarks](figures/fig1-2x2-benchmarks@2x.png)

## Headline Results (Medians)

| Metric | Inkling · `mtplx` | Inkling · `DFlash 2` | caveling · `mtplx` | **caveling · `DFlash 2`** |
| --- | ---: | ---: | ---: | ---: |
| Chat answer time (high effort, 21 prompts) | 18.7 s | 15.2 s | 11.0 s | **5.7 s** (`3.26×`) |
| Unseen-schema SQL wall time (low effort) | 5.94 s | 3.78 s | 4.92 s | **3.21 s** (`−47.0%` paired) |
| SQL accuracy (low effort, 4-DB adversarial) | 21.50% | 23.00% | 23.50% | **21.75%** (`+0.25 pp`) |
| Live SQL decode speed | 48.1 tok/s | 69.6 tok/s | 48.3 tok/s | **70.2 tok/s** (`+46%`) |
| Decode at 32K context | 31.7 tok/s | 47.2 tok/s | 31.0 tok/s | **48.2 tok/s** (`+52%`) |
| Thinking tokens (high-effort SQL) | 352 | 370.5 | 190.5 | **220** (`−37.5%` med) |
| True kernel RAM peak at 32K (`phys_footprint`) | 39.09 GiB | 34.75 GiB | 38.21 GiB | **34.77 GiB** (`ps` RSS: `9.05`) |
| Greedy-exact vs own AR (21 prompts, temp 0) | **21/21** | 9/21 | **21/21** | 8/21 |

![Figure 2: Two Apple Silicon Surprises](figures/fig2-serving-physics@2x.png)

## What's in This Repository

| Path | Description |
| --- | --- |
| [`REPORT.md`](REPORT.md) | Full post-audit report with errata, engine flags, caveats, and SHA-256 hashes |
| [`data/summary.json`](data/summary.json) | Primary 2×2 results, paired CIs, Holm-adjusted secondary checks, and pinned hashes |
| [`data/post_audit_metrics.json`](data/post_audit_metrics.json) | True kernel lifetime-max memory (`phys_footprint` vs `ps` RSS), wall decomposition, Part C sanity regrade (`32/32`), Part B exactness |
| [`data/supplemental_acceptance_and_tools.json`](data/supplemental_acceptance_and_tools.json) | `mlx-dspark benchmark` DFlash 2 acceptance (`4.66` vs `4.28` tok/round) + normalized 7-prompt `tool_calls` greedy exactness |
| [`scripts/audit_2x2_metrics.py`](scripts/audit_2x2_metrics.py) | Analysis script used to recompute `post_audit_metrics.json` from raw JSONL traces |
| [`shim/caveling-config-shim.diff`](shim/caveling-config-shim.diff) | The 3-key `config.json` diff (`dtype`, `loopcd`, `auto_map`) that lets both `mtplx` and `mlx-dspark` serve `caveling-2-mini` with zero `--trust-remote-code` |
| [`figures/`](figures/) | Both self-contained HTML figure sources and 2× retina PNG exports (`2400×1350`) |

## Credits

Built on open work by Thinking Machines (`Inkling-2-Mini`), Youssofal (`mtplx`), caveman-so (`caveling-2-mini`), incoai (`Inkling-2-Mini-DFlash2`), and ARahim3 (`mlx-dspark`).

## License

Apache-2.0 — see [`LICENSE`](LICENSE).
