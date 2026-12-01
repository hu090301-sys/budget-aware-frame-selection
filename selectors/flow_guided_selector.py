#!/usr/bin/env python3
"""
Flow-Guided Frame Selector for Endoscopic Videos.

改进方向：使用光流估计运动模式，确保运动多样性。

针对内窥镜动态场景：
- 器械运动
- 组织变形
- 相机移动

方法：
1. 计算相邻帧光流
2. 提取运动特征
3. 聚类运动模式
4. 确保覆盖所有运动模式
"""
import argparse
import json
import os
import sys
import numpy as np
from pathlib import Path

# Import V1 components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smart_selector import (
    load_dataset, fixed_splits, compute_signals, build_phi,
    appearance_arc, kernel_matrix, facility_greedy,
    SIGMA_FEAT, SIGMA_TIME, QUALITY_RHO, WEIGHT_CHANGE,
    RANDOM_SEEDS, DEFAULT_TEST_EVERY, MAX_TS_GAP_POOL
)


def compute_optical_flow(img1, img2):
    """
    Compute optical flow between two images.

    Args:
        img1, img2: grayscale images (H, W)

    Returns:
        flow: optical flow (H, W, 2)
    """
    import cv2

    # Farneback optical flow
    flow = cv2.calcOpticalFlowFarneback(
        img1, img2, None,
        pyr_scale=0.5,
        levels=3,
        winsize=15,
        iterations=3,
        poly_n=5,
        poly_sigma=1.2,
        flags=0
    )
    return flow


def extract_flow_features(flow):
    """
    Extract motion features from optical flow.

    Args:
        flow: optical flow (H, W, 2)

    Returns:
        features: motion feature vector
    """
    # Compute flow statistics
    magnitude = np.sqrt(flow[:, :, 0]**2 + flow[:, :, 1]**2)
    angle = np.arctan2(flow[:, :, 1], flow[:, :, 0])

    # Motion statistics
    mean_mag = np.mean(magnitude)
    std_mag = np.std(magnitude)
    max_mag = np.max(magnitude)

    # Direction statistics (circular)
    mean_angle = np.arctan2(np.mean(np.sin(angle)), np.mean(np.cos(angle)))
    angle_std = np.std(angle)

    # Flow field complexity (entropy-like)
    hist_mag, _ = np.histogram(magnitude, bins=10, range=(0, max_mag + 1e-6))
    hist_mag = hist_mag / (hist_mag.sum() + 1e-6)
    entropy = -np.sum(hist_mag * np.log(hist_mag + 1e-6))

    # Spatial distribution
    h, w = magnitude.shape
    center_flow = magnitude[h//4:3*h//4, w//4:3*w//4].mean()
    border_flow = (magnitude.sum() - center_flow * (h//2) * (w//2)) / (h * w - (h//2) * (w//2))

    features = np.array([
        mean_mag,
        std_mag,
        max_mag,
        mean_angle,
        angle_std,
        entropy,
        center_flow,
        border_flow
    ])

    return features


def compute_motion_patterns(data_dir, train_pool, img_names):
    """
    Compute motion patterns for each frame using optical flow.

    Args:
        data_dir: path to dataset
        train_pool: list of training frame indices
        img_names: list of image filenames

    Returns:
        patterns: array of motion features (n_frames, n_features)
    """
    import cv2

    print("[flow] computing motion patterns...")
    patterns = []

    for i, idx in enumerate(train_pool):
        if i == 0:
            # First frame: use zero flow
            patterns.append(np.zeros(8))
            continue

        # Load consecutive frames
        prev_idx = train_pool[i - 1]
        img1_path = os.path.join(data_dir, "images", img_names[prev_idx])
        img2_path = os.path.join(data_dir, "images", img_names[idx])

        img1 = cv2.imread(img1_path, cv2.IMREAD_GRAYSCALE)
        img2 = cv2.imread(img2_path, cv2.IMREAD_GRAYSCALE)

        if img1 is None or img2 is None:
            patterns.append(np.zeros(8))
            continue

        # Resize for efficiency
        h, w = img1.shape
        scale = 256 / max(h, w)
        if scale < 1:
            img1 = cv2.resize(img1, (int(w * scale), int(h * scale)))
            img2 = cv2.resize(img2, (int(w * scale), int(h * scale)))

        # Compute flow
        flow = compute_optical_flow(img1, img2)

        # Extract features
        features = extract_flow_features(flow)
        patterns.append(features)

        if (i + 1) % 20 == 0:
            print(f"[flow] processed {i+1}/{len(train_pool)} frames")

    patterns = np.array(patterns)

    # Normalize features
    patterns = (patterns - patterns.mean(axis=0)) / (patterns.std(axis=0) + 1e-6)

    return patterns


def cluster_motion_patterns(patterns, n_clusters=5):
    """
    Cluster motion patterns to identify distinct motion modes.

    Args:
        patterns: motion feature array (n_frames, n_features)
        n_clusters: number of clusters

    Returns:
        labels: cluster labels for each frame
        centers: cluster centers
    """
    from sklearn.cluster import KMeans

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(patterns)
    centers = kmeans.cluster_centers_

    return labels, centers


def flow_guided_select(patterns, labels, centers, q, budget, rng):
    """
    Select frames guided by motion patterns.

    Ensures coverage of all motion modes while maintaining quality.

    Args:
        patterns: motion feature array
        labels: cluster labels
        centers: cluster centers
        q: usability scores
        budget: number of frames to select
        rng: random number generator

    Returns:
        selected: list of selected pool positions
    """
    n_clusters = len(centers)
    frames_per_cluster = budget // n_clusters
    remaining = budget % n_clusters

    selected = []

    # Select from each cluster
    for cluster_id in range(n_clusters):
        # Get frames in this cluster
        cluster_frames = np.where(labels == cluster_id)[0]

        if len(cluster_frames) == 0:
            continue

        # Compute distance to cluster center (for diversity)
        distances = np.linalg.norm(patterns[cluster_frames] - centers[cluster_id], axis=1)

        # Score: balance quality and diversity
        # Prefer high quality and close to center
        scores = q[cluster_frames] - 0.3 * distances

        # Select top frames
        n_select = frames_per_cluster + (1 if cluster_id < remaining else 0)
        n_select = min(n_select, len(cluster_frames))

        top_indices = np.argsort(scores)[-n_select:]
        selected.extend(cluster_frames[top_indices].tolist())

    # Sort by temporal position
    selected = sorted(list(set(selected)))

    # Trim to budget if needed
    if len(selected) > budget:
        # Remove lowest quality frames
        qualities = [q[i] for i in selected]
        keep_indices = np.argsort(qualities)[-budget:]
        selected = sorted([selected[i] for i in keep_indices])

    return selected


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--budgets", nargs="+", type=float, default=[0.30])
    ap.add_argument("--seeds", nargs="+", type=int, default=list(RANDOM_SEEDS))
    ap.add_argument("--test-every", type=int, default=DEFAULT_TEST_EVERY)
    ap.add_argument("--test-indices", type=str, default=None)
    ap.add_argument("--n-clusters", type=int, default=5,
                    help="number of motion clusters")
    ap.add_argument("--flow-weight", type=float, default=0.5,
                    help="weight for motion coverage vs quality")
    args = ap.parse_args()

    if args.test_indices:
        custom_test = [int(x) for x in args.test_indices.split(",")]
    else:
        custom_test = None

    poses_arr, img_names, dep_names, msk_names = load_dataset(args.data_dir)
    n_frames = poses_arr.shape[0]
    train_pool, test_idxs = fixed_splits(n_frames, args.test_every, custom_test)
    os.makedirs(args.out_dir, exist_ok=True)

    print(f"[flow] dataset     : {args.data_dir}")
    print(f"[flow] total frames: {n_frames}   train pool: {len(train_pool)}")
    print(f"[flow] fixed test  : {test_idxs}")
    print(f"[flow] n_clusters  : {args.n_clusters}")

    # Compute signals (for quality scores)
    print("[flow] computing per-frame signals ...")
    sig = compute_signals(args.data_dir, train_pool, img_names, dep_names, msk_names)

    # Compute motion patterns
    patterns = compute_motion_patterns(args.data_dir, train_pool, img_names)

    # Cluster motion patterns
    labels, centers = cluster_motion_patterns(patterns, args.n_clusters)

    # Print cluster statistics
    for i in range(args.n_clusters):
        count = np.sum(labels == i)
        print(f"[flow] cluster {i}: {count} frames")

    written = []
    for budget in args.budgets:
        if not (0.0 < budget <= 1.0):
            raise SystemExit(f"bad budget {budget}")
        k = int(round(budget * len(train_pool)))
        k = max(1, min(k, len(train_pool)))

        for seed in args.seeds:
            rng = np.random.default_rng(seed)
            pos = flow_guided_select(patterns, labels, centers, sig["q"], k, rng)
            selected = sorted(train_pool[p] for p in pos)

            # Compute temporal gaps
            sel_pool = sorted(pos)
            ts_gaps = [sel_pool[i+1] - sel_pool[i] for i in range(len(sel_pool)-1)]
            max_ts_gap = max(ts_gaps) if ts_gaps else 0

            # Compute motion coverage
            selected_labels = set(labels[p] for p in pos)
            motion_coverage = len(selected_labels) / args.n_clusters

            extra = {
                "method": "flow_guided",
                "selected_pool_positions": [int(p) for p in pos],
                "max_temporal_gap": int(max_ts_gap),
                "mean_temporal_gap": float(np.mean(ts_gaps)) if ts_gaps else 0,
                "motion_coverage": float(motion_coverage),
                "n_motion_clusters": args.n_clusters,
            }

            out_name = f"flow_guided_seed{seed}_b{int(round(budget*100)):03d}.json"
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
            print(f"[flow] wrote {out_path}  ({len(selected)} frames, "
                  f"motion_coverage={motion_coverage:.2f})")

    print(f"[flow] done. {len(written)} files written.")


if __name__ == "__main__":
    main()
