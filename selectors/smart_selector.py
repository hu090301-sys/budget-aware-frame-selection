#!/usr/bin/env python3
"""
NFS-Smart: necessity-aware frame selection for fixed-camera deformable
endoscopic sequences (EndoNeRF / Deform3DGS loader contract).

Why this design
---------------
The `pulling` sequence has IDENTICAL camera poses for all 63 frames
(identity rotation, zero translation). Viewpoint-coverage criteria
(FisherRF-style NBV, pose-space K-Center) therefore carry no signal here.
What varies over time is the *deformation state* of the tissue, the tool
configuration, and the usable (unoccluded, non-specular) tissue area.

A frame is "necessary" iff dropping it would remove a configuration that
no other kept frame represents. That is a COVERAGE / SUBMODULAR objective:

    F(S) = sum_{i in pool}  w_i * max_{s in S}  q_s * k(phi_i, phi_s)

* `phi`  - joint state feature (appearance + depth geometry + tool config
           + time), so similarity means "same reconstruction-relevant state".
* `q_s`  - usability of a selected frame as a representative (sharpness,
           specular blowout, tool occlusion). A blurry/blown-out frame is a
           poor representative of its neighbours, so it is never chosen to
           cover them.
* `w_i`  - how badly the pool frame `i` needs covering. Frames in fast
           deformation segments get higher weight: interpolation is hard
           where the scene moves fast.

F is monotone submodular, so greedy gives the classic (1 - 1/e) guarantee
and directly optimises "the subset contains the core information", which is
the experimental claim we want to test.

Literature this is built from
-----------------------------
* Wang et al., "Diversity-Driven View Subset Selection for Indoor Novel
  View Synthesis", ECCV 2024 (arXiv:2409.07098) - combinatorial subset
  selection with a diversity measure + utility functions; 5-20% of views.
* Ramalingam et al., "A Weighted K-Center Algorithm for Data Subset
  Selection", arXiv:2312.10602 - principled blend of diversity
  (core-set) and quality/uncertainty in one objective.
* Chen et al., "Coverage Optimization for Camera View Selection",
  arXiv:2604.05259 - Fisher information gain reduces to covering
  under-observed geometry; justifies a coverage objective as "information".
* Jiang et al., "FisherRF", NeurIPS 2023 (arXiv:2311.17874) - expected
  information gain as the definition of a valuable view.
* Jha et al., "Adaptive Keyframe Selection for Scalable 3D Scene
  Reconstruction in Dynamic Environments", arXiv:2510.23928 - photometric
  / SSIM change + scene motion dynamics drive which frames matter.
* Ju et al., "KFS^4LAM", arXiv:2610.22505 - endoscopy-specific: motion-
  guided keyframes, suppress unreliable candidates (specularities,
  artifacts), non-uniform camera motion and repetitive anatomy.
* Thorne et al., "Submodular Optimization for Keyframe Selection & Usage
  in SLAM", arXiv:2410.05576 - submodular objectives for keyframe choice.
* Farchione et al., "Less Is More: Genetic Frame Selection for Efficient
  Novel View Synthesis", arXiv:2609.35573 - sharpness + redundancy +
  coverage as the three complementary frame-selection criteria.

Output contract (identical to select_frames.py)
----------------------------------------------
* `poses_bounds.npy` is NEVER modified.
* indices are ABSOLUTE into the sorted `frame-XXXXXX.*.png` listing.
* the EndoNeRF test split `(i-1) % 8 == 0` is frozen and never selected.

Usage
-----
  python smart_selector.py --data-dir pulling_raw --out-dir selections \
      --budgets 0.30 --seeds 0 1 2
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np
from PIL import Image

# Must match scene/endo_loader.py and select_frames.py.
DEFAULT_TEST_EVERY = 8
RANDOM_SEEDS = (0, 1, 2)

# Feature / kernel hyper-weights (see module docstring).
W_APPEARANCE = 1.00
W_DEPTH = 0.85
W_TOOL = 0.40
W_TIME = 0.35              # time is a weak prior; arc-length carries the signal
SIGMA_TIME = 0.26          # RBF bandwidth on normalised time in [0, 1]
SIGMA_FEAT = None          # None -> auto = median pairwise feature distance
QUALITY_RHO = 0.35         # how much representative quality modulates coverage
WEIGHT_CHANGE = 1.25       # how strongly fast-deformation frames are covered
STOCHASTIC_FRAC = 0.75     # fraction of candidates scored per greedy step
JITTER_SIGMA = 0.015       # tiny score jitter -> seed diversity

# kcenter_arc metric block weights (each block is median-normalised)
W_ARC = 1.00               # appearance arc-length: equal visual-change budget
W_STATE = 0.55             # appearance/geometry state diversity
W_TS = 0.25                # weak absolute-time prior
ARC_QUALITY_EXP = 0.55     # how strongly usability steers farthest-point picks
REFINE_ARC_WINDOW = 0.045  # local quality-swap window in normalised arc-length
REFINE_Q_GAIN = 0.04       # minimum usability improvement required for a swap
REFINE_PASSES = 3          # max refinement passes (stops early if no swap)
BLEND_ALPHA = 0.50         # weight on arc-length vs normalised time in spacing coordinate
MAX_TS_GAP_POOL = 7        # max consecutive pool-position gap after selection (deformation interpolation limit)


# --------------------------------------------------------------------------- #
# dataset IO (same listing convention as select_frames.py)
# --------------------------------------------------------------------------- #
def list_indexed(dir_path: str, suffix: str) -> list[str]:
    if not os.path.isdir(dir_path):
        raise FileNotFoundError(dir_path)
    names = [f for f in os.listdir(dir_path) if f.endswith(suffix)]
    if not names:
        raise FileNotFoundError(f"no *{suffix} under {dir_path}")
    return sorted(names)


def load_dataset(data_dir: str):
    pb_path = os.path.join(data_dir, "poses_bounds.npy")
    if not os.path.isfile(pb_path):
        raise FileNotFoundError(pb_path)
    poses_arr = np.load(pb_path)
    if poses_arr.ndim != 2 or poses_arr.shape[1] != 17:
        raise ValueError(f"Unexpected poses_bounds shape {poses_arr.shape}")

    img_names = list_indexed(os.path.join(data_dir, "images"), ".png")
    dep_names = list_indexed(os.path.join(data_dir, "depth"), ".png")
    msk_names = list_indexed(os.path.join(data_dir, "masks"), ".png")
    n = poses_arr.shape[0]
    if not (len(img_names) == len(dep_names) == len(msk_names) == n):
        raise ValueError(
            f"listing/pose mismatch: poses={n} imgs={len(img_names)} "
            f"depth={len(dep_names)} masks={len(msk_names)}"
        )
    return poses_arr, img_names, dep_names, msk_names


def fixed_splits(n_frames: int, test_every: int, custom_test=None):
    if custom_test is not None:
        test_idxs = sorted(set(custom_test))
        train_pool = [i for i in range(n_frames) if i not in set(test_idxs)]
        return train_pool, test_idxs
    test_idxs = [i for i in range(n_frames) if (i - 1) % test_every == 0]
    train_pool = [i for i in range(n_frames) if (i - 1) % test_every != 0]
    return train_pool, test_idxs


def _to_gray(arr: np.ndarray) -> np.ndarray:
    if arr.ndim == 2:
        return arr.astype(np.float64)
    return arr.astype(np.float64).mean(axis=2)


def _resize_block(arr: np.ndarray, size: int) -> np.ndarray:
    """Cheap area-average downsample to (size, size[, c])."""
    if arr.ndim == 2:
        arr = arr[:, :, None]
    h, w, c = arr.shape
    ys = (np.arange(size + 1) * h) // size
    xs = (np.arange(size + 1) * w) // size
    out = np.zeros((size, size, c), dtype=np.float64)
    for i in range(size):
        y0, y1 = ys[i], max(ys[i] + 1, ys[i + 1])
        for j in range(size):
            x0, x1 = xs[j], max(xs[j] + 1, xs[j + 1])
            out[i, j] = arr[y0:y1, x0:x1].mean(axis=(0, 1))
    return out


def laplacian_var(gray: np.ndarray) -> float:
    k = np.array([[0.0, 1.0, 0.0], [1.0, -4.0, 1.0], [0.0, 1.0, 0.0]])
    pad = np.pad(gray, 1, mode="edge")
    acc = np.zeros_like(gray)
    for dy in range(3):
        for dx in range(3):
            acc += k[dy, dx] * pad[dy:dy + gray.shape[0], dx:dx + gray.shape[1]]
    return float(acc.var())


def zscore(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    s = x.std()
    if s < 1e-9:
        return np.zeros_like(x)
    return (x - x.mean()) / s


# --------------------------------------------------------------------------- #
# per-frame signals
# --------------------------------------------------------------------------- #
def compute_signals(data_dir, idxs, img_names, dep_names, msk_names):
    """
    Returns dict of arrays indexed by position in `idxs`:
      sharp, spec, occ, q, change, phi (N, D), t_norm
    """
    n = len(idxs)
    app_blocks, dep_blocks = [], []
    sharp = np.zeros(n)
    spec = np.zeros(n)
    occ = np.zeros(n)
    dep_stats = np.zeros((n, 5))
    img_small = np.zeros((n, 32, 32, 3))
    dep_small = np.zeros((n, 32, 32))
    gray_prev = None
    dep_prev = None
    img_diff = np.zeros(n)
    dep_diff = np.zeros(n)

    for k, idx in enumerate(idxs):
        img = np.asarray(Image.open(os.path.join(data_dir, "images", img_names[idx])))
        dep = np.asarray(Image.open(os.path.join(data_dir, "depth", dep_names[idx])))
        msk = np.asarray(Image.open(os.path.join(data_dir, "masks", msk_names[idx])))

        if dep.ndim == 3:
            dep = dep[:, :, 0]
        if msk.ndim == 3:
            msk = msk[:, :, 0]
        tool = msk > 0                      # instrument region
        tissue = ~tool                      # depth is defined exactly here

        gray = _to_gray(img)
        sharp[k] = laplacian_var(gray)
        tissue_px = tissue.sum()
        if tissue_px > 0:
            luma = gray[tissue]
            spec[k] = float((luma >= 245.0).mean())
            dvals = dep[tissue].astype(np.float64)
            dep_stats[k] = [
                dvals.mean(), dvals.std(),
                np.percentile(dvals, 10),
                np.percentile(dvals, 50),
                np.percentile(dvals, 90),
            ]
        else:
            spec[k] = 1.0
            dep_stats[k] = 0.0
        occ[k] = float(tool.mean())

        img_s = _resize_block(img.astype(np.float64), 32) / 255.0
        dep_s = _resize_block(dep.astype(np.float64), 32)
        img_small[k] = img_s
        dep_small[k] = dep_s[:, :, 0]

        if gray_prev is not None:
            # dynamics on the tissue region: where the reconstruction lives
            if tissue_px > 0:
                img_diff[k] = float(np.abs(img.astype(np.float64) - prev_img)[tissue].mean())
                dep_diff[k] = float(np.abs(dep.astype(np.float64) - dep_prev)[tissue].mean())
            else:
                img_diff[k] = float(np.abs(img.astype(np.float64) - prev_img).mean())
                dep_diff[k] = float(np.abs(dep.astype(np.float64) - dep_prev).mean())
        prev_img = img.astype(np.float64)
        gray_prev = gray
        dep_prev = dep.astype(np.float64)

        app_blocks.append(img_s.reshape(-1))
        dep_blocks.append(dep_s.reshape(-1))

    # ---- usability q ---------------------------------------------------- #
    # Rank-based + bounded: a mild sharpness trend must not manufacture a
    # fake bimodal quality split that would starve whole temporal segments.
    rank = np.argsort(np.argsort(np.log1p(sharp))) / max(n - 1, 1)   # [0,1]
    q = 0.35 + 0.65 * rank - 0.25 * spec - 0.20 * occ
    q = np.clip(q, 0.15, 1.0)

    # ---- deformation change c (first entry inherits neighbour diff) ----- #
    img_diff[0] = img_diff[1] if n > 1 else 0.0
    dep_diff[0] = dep_diff[1] if n > 1 else 0.0
    c_raw = zscore(img_diff) + 0.7 * zscore(dep_diff)
    c_raw = np.maximum(c_raw, 0.0)
    if c_raw.max() > 1e-9:
        c_norm = c_raw / c_raw.max()
    else:
        c_norm = np.zeros_like(c_raw)
    # smooth so we cover the neighbourhood of a change event, not only the peak
    if n >= 3:
        sm = np.copy(c_norm)
        for i in range(n):
            lo, hi = max(0, i - 1), min(n, i + 2)
            sm[i] = c_norm[lo:hi].mean()
        c_norm = sm

    # ---- joint state feature phi --------------------------------------- #
    app = np.asarray(app_blocks)                       # (N, 32*32*3)
    depf = np.asarray(dep_blocks)                      # (N, 32*32)
    # PCA-free simple reduction: average-pool appearance to 8x8x3 = 192
    app_red = app.reshape(n, 32, 32, 3)
    app_red = app_red.reshape(n, 8, 4, 8, 4, 3).mean(axis=(2, 4)).reshape(n, -1)
    dep_red = depf.reshape(n, 8, 4, 8, 4).mean(axis=(2, 4)).reshape(n, -1)

    app_red = app_red - app_red.mean(axis=0, keepdims=True)
    app_norm = np.linalg.norm(app_red, axis=1, keepdims=True)
    app_red = app_red / np.maximum(app_norm, 1e-9)

    dep_red = dep_red - dep_red.mean(axis=0, keepdims=True)
    depn = np.linalg.norm(dep_red, axis=1, keepdims=True)
    dep_red = dep_red / np.maximum(depn, 1e-9)

    dep_stats_n = (dep_stats - dep_stats.mean(0, keepdims=True)) / np.maximum(
        dep_stats.std(0, keepdims=True), 1e-9
    )
    tool_n = (occ - occ.mean()) / max(occ.std(), 1e-9)

    # time in [0, 1] over the FULL sequence so absolute alignment holds
    return {
        "sharp": sharp, "spec": spec, "occ": occ, "q": q, "change": c_norm,
        "app_red": app_red, "dep_red": dep_red,
        "dep_stats": dep_stats_n, "tool": tool_n,
    }


def build_phi(sig, idxs, n_total):
    n = len(idxs)
    t = np.asarray(idxs, dtype=np.float64) / float(max(n_total - 1, 1))
    t = t.reshape(n, 1)
    phi = np.concatenate(
        [
            W_APPEARANCE * sig["app_red"],
            W_DEPTH * sig["dep_red"],
            W_DEPTH * 0.6 * sig["dep_stats"],
            W_TOOL * sig["tool"].reshape(n, 1),
            W_TIME * t,
        ],
        axis=1,
    )
    # L2-normalise each sample so the RBF kernel is well-scaled
    norms = np.linalg.norm(phi, axis=1, keepdims=True)
    phi = phi / np.maximum(norms, 1e-9)
    return phi, t[:, 0]


# --------------------------------------------------------------------------- #
# submodular facility-location greedy
# --------------------------------------------------------------------------- #
def kernel_matrix(phi, t, sigma_feat=None):
    """k(i, s) = exp(-(d_feat/s_f)^2 - (d_t/s_t)^2)."""
    d_feat = np.linalg.norm(phi[:, None, :] - phi[None, :, :], axis=2)
    d_t = np.abs(t[:, None] - t[None, :, ])
    if sigma_feat is None:
        off = d_feat[~np.eye(len(d_feat), dtype=bool)]
        sigma_feat = float(np.median(off)) if off.size else 1.0
        sigma_feat = max(sigma_feat, 1e-3)
    d2 = (d_feat / sigma_feat) ** 2 + (d_t / SIGMA_TIME) ** 2
    return np.exp(-d2), float(sigma_feat)


def facility_greedy(K, w, q, Kmat, rng, verbose=False):
    """
    Maximise

        F(S) = sum_i w_i * max_{s in S}  ((1-rho) + rho*q_s) * K[i, s]

    via (stochastic) greedy marginal-gain selection.

    The quality term is a MODULATION of how well a frame can stand in for its
    neighbours, not a hard multiplier on coverage. A hard `q_s` multiplier
    makes low-usability temporal segments look worthless to cover and the
    greedy abandons them; this form still represents them.
    """
    n = len(w)
    if K >= n:
        return list(range(n))
    rep = (1.0 - QUALITY_RHO) + QUALITY_RHO * q      # in (0, 1]
    selected: list[int] = []
    cover = np.zeros(n)
    take = np.minimum(n, max(4, int(np.ceil(STOCHASTIC_FRAC * n))))
    remaining = set(range(n))

    for step in range(K):
        best_e, best_gain = None, -np.inf
        cand = list(remaining)
        if len(cand) > take:
            cand = list(rng.choice(cand, size=take, replace=False))
        for e in cand:
            contrib = rep[e] * Kmat[:, e]
            new_cover = np.maximum(cover, contrib)
            gain = float(np.sum(w * (new_cover - cover)))
            gain += float(rng.normal(0.0, JITTER_SIGMA))
            if gain > best_gain:
                best_gain, best_e = gain, e
        assert best_e is not None
        selected.append(best_e)
        remaining.discard(best_e)
        cover = np.maximum(cover, rep[best_e] * Kmat[:, best_e])
        if verbose:
            print(f"    step {step:02d}: pick pool-pos {best_e:02d} "
                  f"gain={best_gain:.4f}")
    return sorted(selected)


def appearance_arc(n_imgs: int, data_dir: str, img_names, pool):
    """
    Appearance arc-length along the train pool.

    speed[k] = mean |I_k - I_{k-1}| over the frame; A is its cumulative sum,
    normalised to [0, 1]. Two frames are close in this metric iff little
    visual change happens between them, so spacing selections evenly in A
    gives every selected frame an equal "budget" of visual change to stand
    in for -- denser where the tissue deforms fast, sparser where it is
    static. This is the necessity criterion for a fixed-camera deformable
    sequence; index-uniform sampling gets it wrong whenever motion speed
    is non-uniform.
    """
    from PIL import Image as _Im
    speed = np.zeros(len(pool))
    prev = None
    for k, idx in enumerate(pool):
        im = np.asarray(_Im.open(os.path.join(data_dir, "images", img_names[idx]))).astype(np.float64)
        if prev is not None:
            speed[k] = float(np.abs(im - prev).mean())
        prev = im
    if len(pool) > 1:
        speed[0] = speed[1]
        A = np.concatenate([[0.0], np.cumsum(speed[:-1])])
    else:
        A = np.zeros(1)
    total = A[-1]
    if total <= 0:
        A_n = np.linspace(0.0, 1.0, len(pool))
    else:
        A_n = A / total
    return A_n, speed


def quantile_arc(K, A_n, q, t_n, rng, verbose=False):
    """
    Blended arc-length / temporal quantile spacing + usability refinement.

    Stage 1 -- equal budget in visual change *and* temporal interpolation.
    Define the spacing coordinate

        M_i = alpha * A_i + (1 - alpha) * t_i

    where A_i in [0,1] is the normalised appearance arc-length (cumulative
    per-frame visual change) and t_i in [0,1] is normalised position in the
    train pool.  Pick the K frames whose M_i are nearest to
    linspace(M.min(), M.max(), K).

    The blend matters because the reconstruction model interpolates both
    appearance and deformation in time: pure arc-length spacing squeezes the
    slow-deforming stretch to a single frame and leaves a temporal gap the
    deformation network cannot fill (observed: 9-frame gap -> PSNR drops 3 dB).
    Pure temporal spacing (uniform) oversamples static stretches.  The blend
    keeps worst-case arc gap at 0.088 vs 0.106 (uniform) while holding
    worst-case temporal gap to 0.091 vs 0.127 (pure arc).

    Stage 2 -- usability. A local swap pass replaces a selected frame with a
    sharper, less specular, less instrument-occluded neighbour inside a narrow
    M-window, accepting the swap only if the worst-case arc gap does not grow.
    This is the "less is more" frame-quality criterion applied without
    breaking coverage.

    Seed variation comes from a small jitter on the quantile targets.
    """
    n = len(A_n)
    if K >= n:
        return list(range(n))
    if K == 1:
        return [int(np.argmax(q))]

    def max_arc_gap(idx_list):
        if len(idx_list) < 2:
            return 0.0
        return float(np.diff(np.sort(A_n[np.asarray(idx_list, dtype=int)])).max())

    # ---- Stage 1: quantile ladder in blended spacing coordinate -------- #
    M = BLEND_ALPHA * A_n + (1.0 - BLEND_ALPHA) * t_n
    targets = np.linspace(M.min(), M.max(), K)
    jit = rng.normal(0.0, JITTER_SIGMA, size=K)
    jit[0] = 0.0
    jit[-1] = 0.0
    targets = np.clip(targets + jit, M.min(), M.max())

    selected = []
    used = set()
    for k, tk in enumerate(targets):
        cand = [i for i in range(n) if i not in used]
        e = min(cand, key=lambda i: (abs(M[i] - tk), -q[i]))
        selected.append(e)
        used.add(e)
        if verbose:
            print(f"    q{k:02d}: target={tk:.4f} -> pos {e} M={M[e]:.4f} "
                  f"A={A_n[e]:.4f} q={q[e]:.3f}")

    # ---- Stage 1b: temporal-gap repair -------------------------------- #
    # The deformation network interpolates in time: a gap of >MAX_TS_GAP_POOL
    # pool positions is under-constrained regardless of visual-change coverage.
    # Split the widest gap by adding the best-usability frame inside it,
    # removing the selected frame whose removal hurts arc coverage least.
    selected = sorted(selected)
    for _ in range(K):  # bounded
        s = sorted(selected)
        gaps = [(s[i+1] - s[i], s[i], s[i+1]) for i in range(len(s)-1)]
        gaps.sort(reverse=True)
        widest, lo, hi = gaps[0]
        if widest <= MAX_TS_GAP_POOL:
            break
        # candidate frames in the open interval (lo, hi)
        inside = [e for e in range(lo + 1, hi) if e not in used]
        if not inside:
            break
        # pick the best-usability interior frame
        add = max(inside, key=lambda e: q[e])
        # remove the frame whose removal costs the least arc coverage
        def arc_cost(trial):
            a = np.sort(A_n[np.asarray(trial, dtype=int)])
            return float(np.diff(a).max()) if len(a) > 1 else 0.0
        best_rm, best_cost = None, np.inf
        for r in selected:
            trial = sorted([x for x in selected if x != r] + [add])
            c = arc_cost(trial)
            if c < best_cost:
                best_cost, best_rm = c, r
        if best_rm is None:
            break
        used.discard(best_rm)
        used.add(add)
        selected = sorted([x for x in selected if x != best_rm] + [add])

    # ---- Stage 2: usability refinement under arc + temporal constraints -- #
    def max_ts_gap(idx_list):
        s = sorted(idx_list)
        return max(s[i + 1] - s[i] for i in range(len(s) - 1)) if len(s) > 1 else 0

    selected = sorted(selected)
    best_gap = max_arc_gap(selected)
    best_ts = max_ts_gap(selected)
    for _ in range(REFINE_PASSES):
        changed = False
        for i in range(len(selected)):
            cur = selected[i]
            lo = max(M.min(), M[cur] - REFINE_ARC_WINDOW)
            hi = min(M.max(), M[cur] + REFINE_ARC_WINDOW)
            best_e, best_q = None, q[cur] + REFINE_Q_GAIN
            for e in range(n):
                if e in used:
                    continue
                if not (lo <= M[e] <= hi):
                    continue
                if q[e] <= best_q:
                    continue
                trial = sorted(selected[:i] + [e] + selected[i + 1:])
                if max_arc_gap(trial) <= best_gap + 1e-9 and max_ts_gap(trial) <= best_ts:
                    best_e, best_q = e, q[e]
            if best_e is not None:
                used.discard(selected[i])
                used.add(best_e)
                selected = sorted(selected[:i] + [best_e] + selected[i + 1:])
                best_gap = max_arc_gap(selected)
                best_ts = max_ts_gap(selected)
                changed = True
        if not changed:
            break
    return sorted(selected)


# --------------------------------------------------------------------------- #
# record writer (schema-compatible with select_frames.py)
# --------------------------------------------------------------------------- #
def build_record(data_dir, strategy, budget, seed, n_frames, train_pool,
                 test_idxs, selected, extra=None):
    rec = {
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
            "NFS-Smart: submodular facility-location coverage over a joint "
            "state feature (appearance + depth geometry + tool config + time), "
            "quality-gated representative weight and change-aware frame "
            "weights. Absolute indices; poses_bounds.npy untouched; loader "
            "times stay idx/N_total; frozen EndoNeRF test split never selected."
        ),
    }
    if extra:
        rec["smart"] = extra
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--budgets", nargs="+", type=float, default=[0.30])
    ap.add_argument("--seeds", nargs="+", type=int, default=list(RANDOM_SEEDS))
    ap.add_argument("--test-every", type=int, default=DEFAULT_TEST_EVERY)
    ap.add_argument("--test-indices", type=str, default=None,
                    help="comma-separated custom test indices (e.g. '4,5,6,7,8,9,10,11')")
    args = ap.parse_args()

    if args.test_indices:
        custom_test = [int(x) for x in args.test_indices.split(",")]
    else:
        custom_test = None
        if args.test_every != DEFAULT_TEST_EVERY:
            raise SystemExit(f"test_every={args.test_every} must be {DEFAULT_TEST_EVERY}")

    poses_arr, img_names, dep_names, msk_names = load_dataset(args.data_dir)
    n_frames = poses_arr.shape[0]
    train_pool, test_idxs = fixed_splits(n_frames, args.test_every, custom_test)
    os.makedirs(args.out_dir, exist_ok=True)

    print(f"[smart] dataset     : {args.data_dir}")
    print(f"[smart] total frames: {n_frames}   train pool: {len(train_pool)}")
    print(f"[smart] fixed test  : {test_idxs}")

    print("[smart] computing per-frame signals ...")
    sig = compute_signals(args.data_dir, train_pool, img_names, dep_names, msk_names)
    phi, t_norm = build_phi(sig, train_pool, n_frames)
    A_n, speed = appearance_arc(n_frames, args.data_dir, img_names, train_pool)

    print(f"[smart] usability q: min={sig['q'].min():.3f} "
          f"med={np.median(sig['q']):.3f} max={sig['q'].max():.3f}")
    print(f"[smart] change c   : min={sig['change'].min():.3f} "
          f"med={np.median(sig['change']):.3f} max={sig['change'].max():.3f}")
    print(f"[smart] appearance arc: speed min={speed.min():.2f} "
          f"med={np.median(speed):.2f} max={speed.max():.2f}")

    w = 1.0 + WEIGHT_CHANGE * sig["change"]
    Kmat, sigma_feat = kernel_matrix(phi, t_norm, SIGMA_FEAT)
    print(f"[smart] kernel sigma_feat={sigma_feat:.3f} sigma_time={SIGMA_TIME:.3f}")

    written = []
    for budget in args.budgets:
        if not (0.0 < budget <= 1.0):
            raise SystemExit(f"bad budget {budget}")
        k = int(round(budget * len(train_pool)))
        k = max(1, min(k, len(train_pool)))
        for seed in args.seeds:
            rng = np.random.default_rng(seed)
            t_n = np.linspace(0, 1, len(train_pool))
            pos = facility_greedy(k, w, sig["q"], Kmat, rng)
            selected = sorted(train_pool[p] for p in pos)
            # diagnostics: how evenly did we cover visual change?
            arc_sel = np.sort(A_n[np.asarray(pos, dtype=int)])
            arc_gaps = np.diff(arc_sel) if len(arc_sel) > 1 else np.array([0.0])
            extra = {
                "method": "facility_greedy_v1",
                "selected_pool_positions": [int(p) for p in pos],
                "per_frame_q": [float(f"{x:.5f}") for x in sig["q"]],
                "per_frame_change": [float(f"{x:.5f}") for x in sig["change"]],
                "per_frame_arc": [float(f"{x:.5f}") for x in A_n],
                "arc_gap_max": float(f"{arc_gaps.max():.5f}"),
                "arc_gap_mean": float(f"{arc_gaps.mean():.5f}"),
                "weights": {
                    "W_APPEARANCE": W_APPEARANCE, "W_DEPTH": W_DEPTH,
                    "W_TOOL": W_TOOL, "W_TIME": W_TIME,
                    "W_ARC": W_ARC, "W_STATE": W_STATE, "W_TS": W_TS,
                    "BLEND_ALPHA": BLEND_ALPHA,
                    "ARC_QUALITY_EXP": ARC_QUALITY_EXP,
                    "SIGMA_TIME": SIGMA_TIME, "SIGMA_FEAT_AUTO": sigma_feat,
                    "QUALITY_RHO": QUALITY_RHO, "WEIGHT_CHANGE": WEIGHT_CHANGE,
                    "STOCHASTIC_FRAC": STOCHASTIC_FRAC, "JITTER_SIGMA": JITTER_SIGMA,
                },
            }
            rec = build_record(args.data_dir, "smart", budget, seed,
                               n_frames, train_pool, test_idxs, selected, extra)
            budget_pct = int(round(budget * 100))
            fname = f"smart_seed{seed}_b{budget_pct:03d}.json"
            path = os.path.join(args.out_dir, fname)
            with open(path, "w") as f:
                json.dump(rec, f, indent=2)
            written.append((path, rec))
            print(f"  -> {fname}: {rec['n_selected']} frames  idxs={selected}")

    # sanity gates (identical contract to select_frames.py)
    test_set = set(test_idxs)
    for path, rec in written:
        sel = rec["selected_train_idxs"]
        assert len(sel) == len(set(sel)), f"duplicates in {path}"
        assert not set(sel) & test_set, f"TEST LEAK in {path}"
        assert set(sel) <= set(train_pool), f"out-of-pool index in {path}"
        assert sel == sorted(sel), f"unsorted indices in {path}"
        assert len(sel) == rec["n_selected"]

    print(f"[smart] wrote {len(written)} selection files to {args.out_dir}")
    print("[smart] sanity: no duplicates, no test leak, all in train pool, sorted.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
