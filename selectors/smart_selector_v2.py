#!/usr/bin/env python3
"""
NFS-Smart V2: facility-location + temporal coverage repair.

改进点：在 facility_greedy 选择后加入 temporal gap repair，减小 extrap gap。

与 V1 的差异：
- V1: facility_greedy 纯特征空间覆盖
- V2: facility_greedy + temporal gap repair（借鉴 quantile_arc Stage 1b）

目标：保持 interp 性能，减小 extrap gap。
"""
import argparse
import json
import os
import sys
import numpy as np

# Import V1 components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smart_selector import (
    load_dataset, fixed_splits, compute_signals, build_phi,
    appearance_arc, kernel_matrix, facility_greedy,
    SIGMA_FEAT, SIGMA_TIME, QUALITY_RHO, WEIGHT_CHANGE,
    RANDOM_SEEDS, DEFAULT_TEST_EVERY, MAX_TS_GAP_POOL
)


def temporal_gap_repair(selected, pool_positions, q, max_gap=MAX_TS_GAP_POOL, max_iter=10):
    """
    Repair temporal gaps in selected frames.

    After facility-location selection, ensure no gap > max_gap in pool positions.
    If a gap is too wide, add the best-usability frame inside it and remove
    the frame whose removal hurts coverage least.

    Args:
        selected: list of selected pool positions (sorted)
        pool_positions: array mapping pool pos -> original frame idx
        q: usability scores for each pool position
        max_gap: maximum allowed gap between consecutive pool positions
        max_iter: maximum repair iterations

    Returns:
        sorted list of repaired pool positions
    """
    if len(selected) < 2:
        return selected

    selected = sorted(selected)
    used = set(selected)

    for _ in range(max_iter):
        # Find gaps
        gaps = [(selected[i+1] - selected[i], selected[i], selected[i+1])
                for i in range(len(selected)-1)]
        gaps.sort(reverse=True)
        widest, lo, hi = gaps[0]

        if widest <= max_gap:
            break  # All gaps acceptable

        # Find candidates inside the gap
        inside = [e for e in range(lo + 1, hi) if e not in used]
        if not inside:
            break  # No candidates to add

        # Pick best usability frame in gap
        add = max(inside, key=lambda e: q[e])

        # Find frame to remove (least valuable)
        # Prefer removing frames that are close to neighbors
        best_rm = None
        best_cost = float('inf')
        for r in selected:
            trial = sorted([x for x in selected if x != r] + [add])
            # Cost = new maximum gap (we want to minimize this)
            trial_gaps = [trial[i+1] - trial[i] for i in range(len(trial)-1)]
            new_max_gap = max(trial_gaps) if trial_gaps else 0
            # Also consider usability loss
            usab_loss = q[r]
            cost = new_max_gap + 0.1 * usab_loss
            if cost < best_cost:
                best_cost = cost
                best_rm = r

        if best_rm is None:
            break

        # Apply swap
        selected = sorted([x for x in selected if x != best_rm] + [add])
        used.discard(best_rm)
        used.add(add)

    return selected


def facility_greedy_with_temporal(K, w, q, Kmat, rng, max_gap=MAX_TS_GAP_POOL, verbose=False):
    """
    Facility-location greedy with temporal coverage constraint.

    1. Run facility_greedy to get feature-space coverage
    2. Repair temporal gaps
    """
    # Stage 1: facility-location selection
    pos = facility_greedy(K, w, q, Kmat, rng, verbose=verbose)

    # Stage 2: temporal gap repair
    pos = temporal_gap_repair(pos, None, q, max_gap=max_gap)

    return pos


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--budgets", nargs="+", type=float, default=[0.30])
    ap.add_argument("--seeds", nargs="+", type=int, default=list(RANDOM_SEEDS))
    ap.add_argument("--test-every", type=int, default=DEFAULT_TEST_EVERY)
    ap.add_argument("--test-indices", type=str, default=None,
                    help="comma-separated custom test indices")
    ap.add_argument("--max-gap", type=int, default=MAX_TS_GAP_POOL,
                    help="maximum temporal gap in pool positions")
    args = ap.parse_args()

    if args.test_indices:
        custom_test = [int(x) for x in args.test_indices.split(",")]
    else:
        custom_test = None

    poses_arr, img_names, dep_names, msk_names = load_dataset(args.data_dir)
    n_frames = poses_arr.shape[0]
    train_pool, test_idxs = fixed_splits(n_frames, args.test_every, custom_test)
    os.makedirs(args.out_dir, exist_ok=True)

    print(f"[smart_v2] dataset     : {args.data_dir}")
    print(f"[smart_v2] total frames: {n_frames}   train pool: {len(train_pool)}")
    print(f"[smart_v2] fixed test  : {test_idxs}")
    print(f"[smart_v2] max temporal gap: {args.max_gap}")

    print("[smart_v2] computing per-frame signals ...")
    sig = compute_signals(args.data_dir, train_pool, img_names, dep_names, msk_names)
    phi, t_norm = build_phi(sig, train_pool, n_frames)
    A_n, speed = appearance_arc(n_frames, args.data_dir, img_names, train_pool)

    w = 1.0 + WEIGHT_CHANGE * sig["change"]
    Kmat, sigma_feat = kernel_matrix(phi, t_norm, SIGMA_FEAT)
    print(f"[smart_v2] kernel sigma_feat={sigma_feat:.3f} sigma_time={SIGMA_TIME:.3f}")

    written = []
    for budget in args.budgets:
        if not (0.0 < budget <= 1.0):
            raise SystemExit(f"bad budget {budget}")
        k = int(round(budget * len(train_pool)))
        k = max(1, min(k, len(train_pool)))
        for seed in args.seeds:
            rng = np.random.default_rng(seed)
            pos = facility_greedy_with_temporal(
                k, w, sig["q"], Kmat, rng,
                max_gap=args.max_gap, verbose=False
            )
            selected = sorted(train_pool[p] for p in pos)

            # Compute temporal gaps
            sel_pool = sorted(pos)
            ts_gaps = [sel_pool[i+1] - sel_pool[i] for i in range(len(sel_pool)-1)]
            max_ts_gap = max(ts_gaps) if ts_gaps else 0

            extra = {
                "method": "facility_greedy_v2_temporal",
                "selected_pool_positions": [int(p) for p in pos],
                "max_temporal_gap": int(max_ts_gap),
                "mean_temporal_gap": float(np.mean(ts_gaps)) if ts_gaps else 0,
                "max_gap_limit": int(args.max_gap),
            }

            out_name = f"smart_v2_seed{seed}_b{int(round(budget*100)):03d}.json"
            out_path = os.path.join(args.out_dir, out_name)
            payload = {
                "dataset": os.path.basename(os.path.normpath(args.data_dir)),
                "budget": budget,
                "seed": seed,
                "n_selected": len(selected),
                "selected_train_idxs": [int(x) for x in selected],
                "test_idxs": [int(x) for x in test_idxs],
                **extra,
            }
            with open(out_path, "w") as f:
                json.dump(payload, f, indent=2)
            written.append(out_path)
            print(f"[smart_v2] wrote {out_path}  ({len(selected)} frames, "
                  f"max_ts_gap={max_ts_gap})")

    print(f"[smart_v2] done. {len(written)} files written.")


if __name__ == "__main__":
    main()
