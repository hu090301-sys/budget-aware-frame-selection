#!/usr/bin/env python3
"""
Frame selection for EndoNeRF-style datasets (Deform3DGS loader).

Design contract
---------------
1. `poses_bounds.npy` is NEVER modified. Frame indices are ABSOLUTE indices
   into the sorted image/depth/mask listing of the source dataset.
2. Timestamps stay absolute: the Deform3DGS loader computes
   `time = idx / N_total` over the FULL sequence, so subsetting must not
   renumber frames. This script only emits index lists; it never rewrites
   image files or pose rows.
3. Test split is FIXED and identical for every run:
       test_idxs = [i for i in range(N) if (i-1) % test_every == 0]
   (must match `scene/endo_loader.py`). Selection only draws from the
   remaining train pool.
4. Point-cloud initialization in the patched loader also uses ONLY the
   selected train frames, so unselected frames cannot leak into the
   reconstruction through depth-based init.

Strategies
----------
- uniform : evenly spaced over the train pool, endpoints kept
- random  : uniform random without replacement, 3 fixed seeds

Usage
-----
  python select_frames.py --data-dir /path/to/pulling --out-dir selections
  python select_frames.py --data-dir ... --out-dir ... --budgets 0.25 0.50
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np

# Must match scene/endo_loader.py EndoNeRF_Dataset defaults.
DEFAULT_TEST_EVERY = 8
RANDOM_SEEDS = (0, 1, 2)


def load_n_frames(data_dir: str) -> int:
    """Frame count from poses_bounds.npy (authoritative for Deform3DGS)."""
    pb_path = os.path.join(data_dir, "poses_bounds.npy")
    if not os.path.isfile(pb_path):
        raise FileNotFoundError(f"poses_bounds.npy not found under {data_dir}")
    poses_arr = np.load(pb_path)
    if poses_arr.ndim != 2 or poses_arr.shape[1] != 17:
        raise ValueError(
            f"Unexpected poses_bounds shape {poses_arr.shape}, expected (N, 17)"
        )
    n_poses = poses_arr.shape[0]

    img_dir = os.path.join(data_dir, "images")
    n_imgs = len([f for f in os.listdir(img_dir) if f.endswith(".png")])
    if n_imgs != n_poses:
        raise ValueError(
            f"poses_bounds rows ({n_poses}) != images/*.png ({n_imgs}); "
            "sorted-order alignment would break"
        )
    return n_poses


def fixed_splits(n_frames: int, test_every: int):
    """Reproduce the Deform3DGS EndoNeRF split exactly."""
    test_idxs = [i for i in range(n_frames) if (i - 1) % test_every == 0]
    train_pool = [i for i in range(n_frames) if (i - 1) % test_every != 0]
    return train_pool, test_idxs


def select_uniform(pool, k: int) -> list:
    """Evenly spaced over the pool, endpoints included. Deterministic."""
    if k <= 0:
        return []
    if k >= len(pool):
        return list(pool)
    if k == 1:
        return [pool[0]]
    pos = np.linspace(0, len(pool) - 1, k)
    pos = np.round(pos).astype(int)
    # linspace+round can collide when k << len(pool) is not the case here,
    # but guard anyway so we never emit duplicates.
    seen, out = set(), []
    for p in pos:
        if p not in seen:
            seen.add(p)
            out.append(pool[p])
    # if rounding collapsed anything, fill from the largest gaps
    i = 0
    while len(out) < k and i < len(pool):
        if pool[i] not in seen:
            seen.add(pool[i])
            out.append(pool[i])
        i += 1
    return sorted(out)


def select_random(pool, k: int, seed: int) -> list:
    """Uniform random without replacement. Sorted for stable time order."""
    if k <= 0:
        return []
    if k >= len(pool):
        return list(pool)
    rng = np.random.default_rng(seed)
    chosen = rng.choice(len(pool), size=k, replace=False)
    return sorted(pool[int(i)] for i in chosen)


def build_record(data_dir, strategy, budget, seed, n_frames, train_pool,
                 test_idxs, selected):
    return {
        "schema": "nfs-frame-selection-v1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "data_dir": os.path.abspath(data_dir),
        "strategy": strategy,
        "budget": budget,
        "seed": seed,
        "n_total_frames": n_frames,
        "n_train_pool": len(train_pool),
        "n_test": len(test_idxs),
        "n_selected": len(selected),
        "test_every": DEFAULT_TEST_EVERY,
        "test_idxs": test_idxs,
        "train_pool_idxs": train_pool,
        "selected_train_idxs": selected,
        "notes": (
            "Absolute indices into the sorted (images|depth|masks) listing. "
            "poses_bounds.npy is untouched; loader times stay idx/N_total. "
            "Test split is the fixed EndoNeRF rule (i-1)%8==0 and is never "
            "sampled into the train subset."
        ),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--budgets", nargs="+", type=float, default=[0.25, 0.50],
                    help="Fractions of the TRAIN POOL (not of all frames).")
    ap.add_argument("--test-every", type=int, default=DEFAULT_TEST_EVERY)
    ap.add_argument("--also-full", action="store_true", default=True,
                    help="Emit a 100%% train-pool selection (upper bound).")
    args = ap.parse_args()

    if args.test_every != DEFAULT_TEST_EVERY:
        raise SystemExit(
            f"test_every={args.test_every} must equal {DEFAULT_TEST_EVERY} "
            "to match the Deform3DGS loader."
        )

    n_frames = load_n_frames(args.data_dir)
    train_pool, test_idxs = fixed_splits(n_frames, args.test_every)
    os.makedirs(args.out_dir, exist_ok=True)

    print(f"[select] dataset      : {args.data_dir}")
    print(f"[select] total frames : {n_frames}")
    print(f"[select] train pool   : {len(train_pool)}  (indices {train_pool[:6]}...)")
    print(f"[select] test (fixed) : {len(test_idxs)}  (indices {test_idxs})")

    written = []

    def dump(rec):
        name = rec["strategy"]
        if rec["seed"] is not None:
            name += f"_seed{rec['seed']}"
        budget_pct = int(round(rec["budget"] * 100))
        fname = f"{name}_b{budget_pct:03d}.json"
        path = os.path.join(args.out_dir, fname)
        with open(path, "w") as f:
            json.dump(rec, f, indent=2)
        written.append((path, rec))
        print(f"  -> {fname}: {rec['n_selected']} frames "
              f"({rec['budget']*100:.0f}% of train pool)")

    if args.also_full:
        rec = build_record(args.data_dir, "full", 1.0, None,
                           n_frames, train_pool, test_idxs, list(train_pool))
        dump(rec)

    for budget in args.budgets:
        if not (0.0 < budget <= 1.0):
            raise SystemExit(f"budget must be in (0,1], got {budget}")
        k = int(round(budget * len(train_pool)))
        k = max(1, min(k, len(train_pool)))

        rec = build_record(args.data_dir, "uniform", budget, None,
                           n_frames, train_pool, test_idxs,
                           select_uniform(train_pool, k))
        dump(rec)

        for seed in RANDOM_SEEDS:
            rec = build_record(args.data_dir, "random", budget, seed,
                               n_frames, train_pool, test_idxs,
                               select_random(train_pool, k, seed))
            dump(rec)

    # sanity gates
    test_set = set(test_idxs)
    for path, rec in written:
        sel = rec["selected_train_idxs"]
        assert len(sel) == len(set(sel)), f"duplicates in {path}"
        assert not set(sel) & test_set, f"TEST LEAK in {path}"
        assert set(sel) <= set(train_pool), f"out-of-pool index in {path}"
        assert sel == sorted(sel), f"unsorted indices in {path}"

    print(f"[select] wrote {len(written)} selection files to {args.out_dir}")
    print("[select] sanity: no duplicates, no test leak, all in train pool, sorted.")


if __name__ == "__main__":
    sys.exit(main())
