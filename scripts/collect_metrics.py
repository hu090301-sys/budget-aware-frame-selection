#!/usr/bin/env python3
"""
Collect PSNR/SSIM/(LPIPS) from Deform3DGS `metrics.py` result JSONs
and emit a single comparison table (CSV + Markdown).

Deform3DGS metrics.py writes results.json inside the evaluated model dir.
We evaluate the FIXED test split (`-p test`), which is identical for every
run because the test rule is (i-1)%8==0 over the full 63-frame sequence.

Usage:
  python collect_metrics.py --runs-dir /path/to/runs --out /path/to/table
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import defaultdict


def find_results(runs_dir: str):
    """Walk runs/*/ looking for results.json written by metrics.py.

    metrics.py writes ``results.json`` at the model_path root with shape::

        {"ours_3000": {"PSNR": .., "SSIM": .., "LPIPS": ..}}

    where the key is the ``ours_<iteration>`` method folder under ``test/``.
    """
    found = []
    for root, _dirs, files in os.walk(runs_dir):
        if "results.json" in files:
            path = os.path.join(root, "results.json")
            with open(path) as f:
                data = json.load(f)
            found.append((path, data))
    return found


def extract_metrics(data: dict, split: str):
    """Return (psnr, ssim, lpips) from any of the observed metrics.py shapes."""
    if not isinstance(data, dict):
        return None, None, None

    # Preferred: {"ours_3000": {"PSNR":..,"SSIM":..,"LPIPS":..}}
    method_vals = {}
    for key, val in data.items():
        if isinstance(val, dict) and ("PSNR" in val or "psnr" in val):
            method_vals[key] = val

    if method_vals:
        # pick the iteration-suffixed method if several, else first
        preferred = sorted(method_vals.keys())
        for k in preferred:
            if str(k).startswith("ours_"):
                chosen = method_vals[k]
                break
        else:
            chosen = method_vals[preferred[0]]
        return (
            chosen.get("PSNR", chosen.get("psnr")),
            chosen.get("SSIM", chosen.get("ssim")),
            chosen.get("LPIPS", chosen.get("lpips")),
        )

    # Fallback shapes
    split_data = None
    if split in data and isinstance(data[split], dict):
        split_data = data[split]
    elif "results" in data and isinstance(data["results"], dict):
        split_data = data["results"].get(split) or data["results"]
    else:
        split_data = data

    return (
        split_data.get("PSNR", split_data.get("psnr")),
        split_data.get("SSIM", split_data.get("ssim")),
        split_data.get("LPIPS", split_data.get("lpips")),
    )


def parse_run_name(name: str):
    """
    Run names look like:
        full_b100
        uniform_b015
        random_seed0_b030
    """
    m = re.match(
        r"^(?P<strategy>full|uniform|random|smart)(?:_seed(?P<seed>\d+))?_b(?P<budget>\d+)$",
        name,
    )
    if not m:
        return {"strategy": name, "seed": None, "budget": None}
    return {
        "strategy": m.group("strategy"),
        "seed": int(m.group("seed")) if m.group("seed") else None,
        "budget": int(m.group("budget")),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", required=True)
    ap.add_argument("--selection-dir", default=None,
                    help="optional: to attach n_selected per run")
    ap.add_argument("--out", required=True, help="output prefix (no ext)")
    ap.add_argument("--split", default="test", choices=["test", "train", "video"])
    args = ap.parse_args()

    sel_counts = {}
    if args.selection_dir and os.path.isdir(args.selection_dir):
        for fn in os.listdir(args.selection_dir):
            if not fn.endswith(".json"):
                continue
            with open(os.path.join(args.selection_dir, fn)) as f:
                rec = json.load(f)
            key = fn[:-5]
            sel_counts[key] = rec.get("n_selected")

    results = find_results(args.runs_dir)
    if not results:
        print(f"WARNING: no results.json under {args.runs_dir}", file=sys.stderr)

    rows = []
    for path, data in results:
        psnr, ssim, lpips = extract_metrics(data, args.split)

        # run name = first path component under runs/ (results.json lives at
        # the model_path root, i.e. runs/<run_name>/results.json).
        run_dir = os.path.dirname(path)
        rel = os.path.relpath(run_dir, args.runs_dir)
        top = rel.split(os.sep)[0] if rel != "." else os.path.basename(args.runs_dir)
        meta = parse_run_name(top)

        n_sel = sel_counts.get(top)
        rows.append({
            "run": top,
            "strategy": meta["strategy"],
            "seed": meta["seed"],
            "budget_pct": meta["budget"],
            "n_selected": n_sel,
            "PSNR": psnr,
            "SSIM": ssim,
            "LPIPS": lpips,
            "results_json": path,
        })

    # deterministic order: budget desc, strategy, seed
    def sort_key(r):
        return (
            -(r["budget_pct"] or 0),
            {"full": 0, "uniform": 1, "random": 2, "smart": 3}.get(r["strategy"], 9),
            r["seed"] if r["seed"] is not None else -1,
            r["run"],
        )
    rows.sort(key=sort_key)

    csv_path = args.out + ".csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else
                           ["run", "strategy", "seed", "budget_pct",
                            "n_selected", "PSNR", "SSIM", "LPIPS", "results_json"])
        w.writeheader()
        for r in rows:
            w.writerow(r)

    # Markdown table grouped by budget
    md_lines = [
        "| Run | Strategy | Seed | Budget | N frames | PSNR | SSIM | LPIPS |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        md_lines.append(
            "| {run} | {strategy} | {seed} | {budget} | {n} | {psnr} | {ssim} | {lpips} |".format(
                run=r["run"],
                strategy=r["strategy"],
                seed=("-" if r["seed"] is None else r["seed"]),
                budget=("-" if r["budget_pct"] is None else f"{r['budget_pct']}%"),
                n=("-" if r["n_selected"] is None else r["n_selected"]),
                psnr=("-" if r["PSNR"] is None else f"{r['PSNR']:.4f}"),
                ssim=("-" if r["SSIM"] is None else f"{r['SSIM']:.4f}"),
                lpips=("-" if r["LPIPS"] is None else f"{r['LPIPS']:.4f}"),
            )
        )

    # mean±std for random seeds per budget
    grouped = defaultdict(list)
    for r in rows:
        if r["strategy"] in ("random", "uniform", "smart") and r["PSNR"] is not None:
            grouped[(r["budget_pct"], r["strategy"])].append(r)

    if grouped:
        md_lines += ["", "### Mean over repeats", "",
                     "| Budget | Strategy | N | PSNR | SSIM | LPIPS |",
                     "|---|---|---|---|---|---|"]
        for (budget, strat) in sorted(grouped, key=lambda x: (-(x[0] or 0), x[1])):
            g = grouped[(budget, strat)]
            def mean_std(key):
                vals = [x[key] for x in g if x[key] is not None]
                if not vals:
                    return "-"
                m = sum(vals) / len(vals)
                if len(vals) == 1:
                    return f"{m:.4f}"
                var = sum((v - m) ** 2 for v in vals) / (len(vals) - 1)
                return f"{m:.4f} ± {var ** 0.5:.4f}"
            md_lines.append(
                f"| {budget}% | {strat} | {len(g)} | "
                f"{mean_std('PSNR')} | {mean_std('SSIM')} | {mean_std('LPIPS')} |"
            )

    md_path = args.out + ".md"
    with open(md_path, "w") as f:
        f.write("\n".join(md_lines) + "\n")

    print(f"wrote {csv_path}")
    print(f"wrote {md_path}")
    print()
    print("\n".join(md_lines))


if __name__ == "__main__":
    sys.exit(main())
