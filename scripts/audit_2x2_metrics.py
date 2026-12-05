#!/usr/bin/env python3
"""Post-audit analysis script for Metaxito Research 01 (local 2x2 matrix).

Recomputes all corrected metrics directly from raw archived JSONL traces and
compact result JSONs without mutating any historical run artifacts:
  1. True kernel lifetime peak memory (`root_lifetime_max_phys_footprint_gib`)
     per arm: load-time boot spike, 1st 32K trial peak, 3-trial steady-state peak,
     post-request footprint, and misleading POSIX RSS.
  2. Wall-time speedup decomposition (TTFT, thinking tokens, decode tok/s).
  3. Fixed Part C sanity regrade (handling LaTeX \\boxed{8} and \\frac{1640}{9} / 182.2).
  4. Exact Part B greedy exactness on 14 non-tool prompts (distinguishing non-empty
     visible matches from 512-tok empty-visible truncations) + cross-engine AR parity.
  5. Part D `LIMIT 1` frequency & D-high discordant-task breakdown.
"""

from __future__ import annotations

import json
import re
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

import argparse

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "data"
TRACE_DIR = REPO_ROOT / "traces"


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def analyze_memory() -> dict[str, Any]:
    rows = _load_jsonl(TRACE_DIR / "part_a_scaling.jsonl")
    idle: dict[str, dict[str, Any]] = {}
    by_arm_ctx: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        if r.get("stage") == "loaded_idle":
            idle[r["arm"]] = r["memory"]
        elif "context_target" in r:
            by_arm_ctx[(r["arm"], int(r["context_target"]))].append(r)

    out: dict[str, Any] = {}
    for arm in sorted(set(idle) | {a for a, _ in by_arm_ctx}):
        im = idle.get(arm) or {}
        trials_32k = sorted(by_arm_ctx.get((arm, 32768), []), key=lambda x: int(x["trial"]))
        trials_8k = sorted(by_arm_ctx.get((arm, 8192), []), key=lambda x: int(x["trial"]))
        trials_256 = sorted(by_arm_ctx.get((arm, 256), []), key=lambda x: int(x["trial"]))

        def _seq(trs: list[dict[str, Any]], fld: str) -> list[float]:
            return [round(float((t.get("memory_after") or {}).get(fld, 0.0)), 3) for t in trs if t.get("memory_after")]

        lmax_32k = _seq(trials_32k, "root_lifetime_max_phys_footprint_gib")
        post_32k = _seq(trials_32k, "phys_footprint_gib")
        rss_32k = _seq(trials_32k, "posix_rss_misleading_gib")
        out[arm] = {
            "idle_phys_gib": im.get("phys_footprint_gib"),
            "boot_spike_lifetime_max_gib": im.get("root_lifetime_max_phys_footprint_gib"),
            "idle_posix_rss_gib": im.get("posix_rss_misleading_gib"),
            "ctx_256_lifetime_max_gib": max(_seq(trials_256, "root_lifetime_max_phys_footprint_gib"), default=None),
            "ctx_8k_lifetime_max_gib": max(_seq(trials_8k, "root_lifetime_max_phys_footprint_gib"), default=None),
            "ctx_32k_trial_lifetime_max_gib": lmax_32k,
            "ctx_32k_first_trial_peak_gib": lmax_32k[0] if lmax_32k else None,
            "ctx_32k_true_kernel_peak_gib": max(lmax_32k) if lmax_32k else None,
            "ctx_32k_post_req_max_gib": max(post_32k) if post_32k else None,
            "ctx_32k_posix_rss_max_gib": max(rss_32k) if rss_32k else None,
            "ctx_32k_output_tokens_per_trial": [t.get("output_tokens_client") for t in trials_32k],
        }
    return out


def analyze_wall_decomposition() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, fname in (("d_low", "part_d_low.jsonl"), ("d_high", "part_d_high.jsonl")):
        rows = _load_jsonl(TRACE_DIR / fname)
        by_cell: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in rows:
            if r.get("status") == "graded":
                by_cell[r["cell"]].append(r)
        out[name] = {}
        for cell, cr in sorted(by_cell.items()):
            ttfts = [r["ttft_s"] for r in cr if r.get("ttft_s") is not None]
            ttfas = [r["ttfa_s"] for r in cr if r.get("ttfa_s") is not None]
            walls = [r["wall_s"] for r in cr]
            thinks = [r["thinking_tokens"] for r in cr]
            vis = [r["visible_tokens"] for r in cr]
            tps = [r["decode_tok_s"] for r in cr if r.get("decode_tok_s") is not None]
            limit1 = sum(1 for r in cr if re.search(r"\bLIMIT\s+1\b", r.get("visible_text") or "", re.IGNORECASE))
            limit1_pass = sum(
                1 for r in cr
                if re.search(r"\bLIMIT\s+1\b", r.get("visible_text") or "", re.IGNORECASE) and r.get("passed")
            )
            out[name][cell] = {
                "n": len(cr),
                "med_ttft_s": round(statistics.median(ttfts), 3) if ttfts else None,
                "med_ttfa_s": round(statistics.median(ttfas), 3) if ttfas else None,
                "med_wall_s": round(statistics.median(walls), 3) if walls else None,
                "med_thinking_tok": round(statistics.median(thinks), 1) if thinks else None,
                "med_visible_tok": round(statistics.median(vis), 1) if vis else None,
                "med_decode_tok_s": round(statistics.median(tps), 2) if tps else None,
                "limit1_count": limit1,
                "limit1_pct": round(100.0 * limit1 / len(cr), 2),
                "limit1_adv_pass": limit1_pass,
            }
    return out


def regrade_part_c_fixed() -> dict[str, Any]:
    rows = _load_jsonl(TRACE_DIR / "part_c_high.jsonl")
    by_cell: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "total": 0})
    fixed_cases: list[dict[str, Any]] = []
    remaining_fails: list[dict[str, Any]] = []

    for r in rows:
        g = r.get("grade") or {}
        if not g.get("gradable"):
            continue
        pid = r["prompt_id"]
        vis = r.get("visible_text") or ""
        orig_ok = bool(g.get("correct"))
        new_ok = orig_ok

        if not orig_ok and pid == "reason-3":
            # Accept \boxed{8} in addition to plain-text 8 valid seatings
            if re.search(r"(?:\\boxed\{\s*8\s*\}|\*\*\s*8\s*\*\*|\b8\s+(?:valid\s+)?seatings)", vis[-800:], re.IGNORECASE):
                new_ok = True
                fixed_cases.append({"key": r["key"], "prompt_id": pid, "reason": "latex_boxed_8"})
        elif not orig_ok and pid == "reason-4":
            time_ok = bool(re.search(r"11:16(?::40|\s*(?:and\s+)?40\s*s)", vis, re.IGNORECASE))
            dist_ok = bool(re.search(r"(?:182\.2\d*|1640\s*/\s*9|\\frac\{1640\}\{9\}|182\s*(?:2/9|\\frac\{2\}\{9\}|⅔))", vis))
            if time_ok and dist_ok:
                new_ok = True
                fixed_cases.append({"key": r["key"], "prompt_id": pid, "reason": "latex_frac_or_182_2"})

        by_cell[r["cell"]]["total"] += 1
        if new_ok:
            by_cell[r["cell"]]["passed"] += 1
        else:
            remaining_fails.append({"key": r["key"], "prompt_id": pid, "detail": g.get("detail")})

    return {
        "per_cell": dict(by_cell),
        "false_negatives_fixed": len(fixed_cases),
        "fixed_cases": fixed_cases,
        "remaining_fails": remaining_fails,
    }


def analyze_part_b_exactness() -> dict[str, Any]:
    rows = _load_jsonl(TRACE_DIR / "part_b_exactness.jsonl")
    by_k = {(r["arm"], r["run"], r["prompt_id"]): r for r in rows}
    non_tool_pids = sorted({r["prompt_id"] for r in rows if not r["prompt_id"].startswith("tool-")})
    tool_pids = sorted({r["prompt_id"] for r in rows if r["prompt_id"].startswith("tool-")})

    def _compare(a1: str, r1: str, a2: str, r2: str) -> dict[str, Any]:
        nt_all = 0
        nt_vis_all = 0
        nt_vis_nonempty = 0
        nt_both_empty_vis = 0
        first_diffs: list[int] = []
        for pid in non_tool_pids:
            x, y = by_k[(a1, r1, pid)], by_k[(a2, r2, pid)]
            tx, ty = x["thinking_text"] + "\n" + x["visible_text"], y["thinking_text"] + "\n" + y["visible_text"]
            if tx == ty:
                nt_all += 1
            else:
                # first differing char index
                lim = min(len(tx), len(ty))
                idx = next((i for i in range(lim) if tx[i] != ty[i]), lim)
                first_diffs.append(idx)
            vx, vy = x["visible_text"], y["visible_text"]
            if vx == vy:
                nt_vis_all += 1
                if vx.strip():
                    nt_vis_nonempty += 1
                else:
                    nt_both_empty_vis += 1
        tool_think_eq = sum(
            1 for pid in tool_pids
            if by_k[(a1, r1, pid)]["thinking_text"] == by_k[(a2, r2, pid)]["thinking_text"]
        )
        return {
            "n_non_tool": len(non_tool_pids),
            "non_tool_exact_all": nt_all,
            "non_tool_exact_vis_raw": nt_vis_all,
            "non_tool_exact_vis_nonempty": nt_vis_nonempty,
            "non_tool_both_empty_vis": nt_both_empty_vis,
            "non_tool_first_diff_char_med": int(statistics.median(first_diffs)) if first_diffs else None,
            "tool_thinking_only_exact": f"{tool_think_eq}/{len(tool_pids)}",
        }

    return {
        "stock_mtplx_mtp_vs_ar": _compare("stock_mtplx", "r1", "stock_mtplx_ar", "r1"),
        "caveling_mtplx_mtp_vs_ar": _compare("caveling_mtplx", "r1", "caveling_mtplx_ar", "r1"),
        "stock_dspark_dflash2_vs_baseline": _compare("stock_dspark_dflash2", "r1", "stock_dspark_baseline", "r1"),
        "caveling_dspark_dflash2_vs_baseline": _compare("caveling_dspark_dflash2", "r1", "caveling_dspark_baseline", "r1"),
        "cross_engine_stock_mtplx_ar_vs_dspark_baseline": _compare("stock_mtplx_ar", "r1", "stock_dspark_baseline", "r1"),
        "self_det_stock_mtplx_ar": _compare("stock_mtplx_ar", "r1", "stock_mtplx_ar", "r2"),
        "self_det_stock_mtplx_mtp": _compare("stock_mtplx", "r1", "stock_mtplx", "r2"),
        "self_det_stock_dspark_baseline": _compare("stock_dspark_baseline", "r1", "stock_dspark_baseline", "r2"),
        "self_det_stock_dspark_dflash2": _compare("stock_dspark_dflash2", "r1", "stock_dspark_dflash2", "r2"),
    }


def main() -> int:
    global TRACE_DIR, OUT_DIR
    ap = argparse.ArgumentParser(description="Recompute post-audit metrics from raw JSONL traces.")
    ap.add_argument("--trace-dir", type=Path, default=TRACE_DIR, help="Directory with part_a/b/c/d JSONL traces")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR, help="Output directory for post_audit_metrics.json")
    args = ap.parse_args()
    TRACE_DIR = args.trace_dir
    OUT_DIR = args.out_dir
    payload = {
        "schema_version": 1,
        "hypothesis_id": "H-LOCAL-2X2-MATRIX-V1",
        "memory_true_kernel_peak": analyze_memory(),
        "wall_time_decomposition_and_limit1": analyze_wall_decomposition(),
        "part_c_regrade_fixed": regrade_part_c_fixed(),
        "part_b_exactness_clean": analyze_part_b_exactness(),
    }
    out_path = OUT_DIR / "post_audit_metrics.json"
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
