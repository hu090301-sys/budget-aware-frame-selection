#!/usr/bin/env python3
"""
Extract training loss / PSNR curves from Deform3DGS tqdm progress bars.

Parses lines like:
  Training progress:  45%|████▌     | 1350/3000 [03:12<03:54,  7.15it/s, Loss=0.21, psnr=14.32, point=456789]

Usage (run on remote or after scp'ing logs):
  python extract_loss_curves.py logs/stereomis_full_b100.train.log logs/stereomis_v5_full_b030.train.log
  python extract_loss_curves.py --dir logs/ --pattern '*full*.train.log' --out loss_comparison.csv
"""
from __future__ import annotations

import argparse
import csv
import glob
import os
import re
import sys

# Matches:  Loss=0.37, psnr=7.52   (tqdm postfix)
LOSS_RE = re.compile(r"Loss=([\d.eE+-]+)")
PSNR_RE = re.compile(r"psnr=([\d.eE+-]+)")
# Matches:  | 1350/3000 [  or  1350/3000
ITER_RE = re.compile(r"(\d+)/(\d+)")


def parse_log(path: str) -> list[dict]:
    """Return list of {iter, total, loss, psnr} dicts, one per logged step."""
    rows = []
    with open(path, errors="replace") as f:
        for line in f:
            # tqdm writes updates with \r sometimes; split on that too
            for segment in line.replace("\r", "\n").split("\n"):
                loss_m = LOSS_RE.search(segment)
                psnr_m = PSNR_RE.search(segment)
                iter_m = ITER_RE.search(segment)
                if not (loss_m and iter_m):
                    continue
                rows.append({
                    "iter": int(iter_m.group(1)),
                    "total": int(iter_m.group(2)),
                    "loss": float(loss_m.group(1)),
                    "psnr": float(psnr_m.group(1)) if psnr_m else None,
                })
    # Deduplicate: tqdm rewrites the same line; keep last value per iter
    by_iter = {}
    for r in rows:
        by_iter[r["iter"]] = r
    return [by_iter[k] for k in sorted(by_iter)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="*", help="log file paths")
    ap.add_argument("--dir", help="directory to scan")
    ap.add_argument("--pattern", default="*.train.log", help="glob pattern with --dir")
    ap.add_argument("--out", help="output CSV path")
    args = ap.parse_args()

    paths = list(args.logs)
    if args.dir:
        paths.extend(sorted(glob.glob(os.path.join(args.dir, args.pattern))))
    if not paths:
        print("No log files given.", file=sys.stderr)
        sys.exit(1)

    all_series = {}
    for p in paths:
        name = os.path.basename(p).replace(".train.log", "").replace(".log", "")
        series = parse_log(p)
        all_series[name] = series
        if series:
            first, last = series[0], series[-1]
            print(f"\n=== {name} ({len(series)} points) ===")
            print(f"  start: iter={first['iter']}  loss={first['loss']:.4f}  psnr={first['psnr']}")
            print(f"  end:   iter={last['iter']}  loss={last['loss']:.4f}  psnr={last['psnr']}")
            # sample at 25/50/75%
            for frac in (0.25, 0.5, 0.75):
                idx = int(len(series) * frac)
                if idx < len(series):
                    s = series[idx]
                    print(f"  {int(frac*100):3d}%:  iter={s['iter']}  loss={s['loss']:.4f}  psnr={s['psnr']}")
        else:
            print(f"\n=== {name}: NO DATA ===")

    if args.out:
        with open(args.out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["name", "iter", "total", "loss", "psnr"])
            for name, series in all_series.items():
                for r in series:
                    w.writerow([name, r["iter"], r["total"], r["loss"], r["psnr"]])
        print(f"\nCSV written to {args.out}")


if __name__ == "__main__":
    main()
