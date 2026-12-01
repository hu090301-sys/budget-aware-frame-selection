#!/usr/bin/env python3
"""
Patch Deform3DGS `scene/endo_loader.py` for frame-subset training.

What the patch does
-------------------
1. Reads an optional selection file from env var `NFS_SELECTION_FILE`
   (JSON written by select_frames.py, key `selected_train_idxs`).
2. Restricts `self.train_idxs` to that subset. `self.test_idxs` stays on
   the fixed EndoNeRF rule and is never touched.
3. Keeps `self.image_times[i] = i / N_total` over the FULL sequence, so
   deformation-field time codes remain absolutely aligned with
   `poses_bounds.npy` regardless of which frames are selected.
4. Restricts point-cloud initialisation (`get_sparse_pts`,
   `search_pts_colors_with_motion`, `calculate_motion_masks`) to the
   selected TRAIN frames only. Without this, unselected/test frames would
   leak into the reconstruction through depth-based init, which would
   invalidate any "these frames contain all core information" claim.

Idempotent: running twice detects the marker and exits 0.
"""

from __future__ import annotations

import os
import sys

MARKER = "NFS_PATCH_V1"

PATCH_IMPORTS = (
    "from utils.general_utils import inpaint_depth, inpaint_rgb\n"
)

PATCH_HELPER = '''
# ---- NFS_PATCH_V1: frame-subset training support -------------------------
import json as _json
import os as _os


def _nfs_load_selected_train_idxs():
    """Return sorted absolute train indices from NFS_SELECTION_FILE, or None."""
    path = _os.environ.get("NFS_SELECTION_FILE", "").strip()
    if not path:
        return None
    if not _os.path.isfile(path):
        raise FileNotFoundError(f"NFS_SELECTION_FILE not found: {path}")
    with open(path) as f:
        rec = _json.load(f)
    idxs = rec.get("selected_train_idxs")
    if idxs is None:
        raise KeyError(f"{path} missing 'selected_train_idxs'")
    idxs = sorted(int(i) for i in idxs)
    if len(idxs) != len(set(idxs)):
        raise ValueError(f"{path} contains duplicate indices")
    return idxs
# ---- end NFS_PATCH_V1 helper --------------------------------------------
'''

PATCH_INIT = (
    "        n_frames = len(self.image_paths)\n"
    "        self.train_idxs = [i for i in range(n_frames) if (i-1) % test_every != 0]\n"
    "        self.test_idxs = [i for i in range(n_frames) if (i-1) % test_every == 0]\n"
    "        self.video_idxs = [i for i in range(n_frames)]\n"
)

PATCH_INIT_NEW = (
    "        n_frames = len(self.image_paths)\n"
    "        self.train_idxs = [i for i in range(n_frames) if (i-1) % test_every != 0]\n"
    "        self.test_idxs = [i for i in range(n_frames) if (i-1) % test_every == 0]\n"
    "        self.video_idxs = [i for i in range(n_frames)]\n"
    "\n"
    "        # ---- NFS_PATCH_V1: restrict training to a frame subset -------\n"
    "        self.n_total_frames = n_frames\n"
    "        _sel = _nfs_load_selected_train_idxs()\n"
    "        if _sel is not None:\n"
    "            _pool = set(self.train_idxs)\n"
    "            _test = set(self.test_idxs)\n"
    "            bad = [i for i in _sel if i not in _pool]\n"
    "            if bad:\n"
    "                raise ValueError(\n"
    "                    f'NFS selection contains non-train indices: {bad[:10]}'\n"
    "                )\n"
    "            if set(_sel) & _test:\n"
    "                raise ValueError('NFS selection leaks test indices')\n"
    "            self.train_idxs = list(_sel)\n"
    "            print(\n"
    "                f'NFS_PATCH: train subset {len(self.train_idxs)}/'\n"
    "                f'{len(_pool)} frames, test {len(self.test_idxs)} fixed'\n"
    "            )\n"
    "        else:\n"
    "            print('NFS_PATCH: no NFS_SELECTION_FILE, using full train pool')\n"
    "        # ---- end NFS_PATCH_V1 init -----------------------------------\n"
)

# Restrict motion-mask accumulation to selected train frames.
PATCH_MOTION = (
    "    def calculate_motion_masks(self, ):\n"
    "        images = []\n"
    "        for j in range(0, len(self.image_poses)):\n"
)

PATCH_MOTION_NEW = (
    "    def calculate_motion_masks(self, ):\n"
    "        images = []\n"
    "        # NFS_PATCH_V1: only selected TRAIN frames, no test/unselected leak\n"
    "        for j in self.train_idxs:\n"
)

# Reference frame for sparse init must be a selected train frame.
PATCH_REF = (
    "    def get_sparse_pts(self, sample=True):\n"
    "        R, T = self.image_poses[0]\n"
    "        depth = np.array(Image.open(self.depth_paths[0]))\n"
)

PATCH_REF_NEW = (
    "    def get_sparse_pts(self, sample=True):\n"
    "        # NFS_PATCH_V1: reference frame = first selected TRAIN frame\n"
    "        _ref = self.train_idxs[0]\n"
    "        R, T = self.image_poses[_ref]\n"
    "        depth = np.array(Image.open(self.depth_paths[_ref]))\n"
)

PATCH_MASK0 = "            mask = np.array(Image.open(self.masks_paths[0]))\n"
PATCH_MASK0_NEW = "            mask = np.array(Image.open(self.masks_paths[_ref]))\n"

PATCH_MASK0B = "            mask = 1 - np.array(Image.open(self.masks_paths[0]))/255.0\n"
# this line appears twice (stereo / else). The else branch in get_sparse_pts:
# we handle by replacing all occurrences of masks_paths[0] inside get_sparse_pts
# via a more targeted replacement below.

PATCH_COLOR = "        color = np.array(Image.open(self.image_paths[0]))/255.0\n"
PATCH_COLOR_NEW = "        color = np.array(Image.open(self.image_paths[_ref]))/255.0\n"

# search_pts_colors_with_motion iterates over every frame; restrict to train.
PATCH_SEARCH = (
    "        for j in range(1,  len(self.image_poses), interval):\n"
)
PATCH_SEARCH_NEW = (
    "        # NFS_PATCH_V1: fuse geometry only from selected TRAIN frames\n"
    "        for j in [t for t in self.train_idxs if t != _ref]:\n"
    "            pass\n"
    "        for j in [t for t in self.train_idxs if t != _ref]:\n"
)

# The `interval` long-sequence guard becomes unused for the subset path;
# keep it harmless. We still need `interval` defined for the dead branch.


def apply_patch(path: str) -> None:
    with open(path) as f:
        src = f.read()

    if MARKER in src:
        print(f"already patched: {path}")
        return

    def sub(old, new, label, required=True, count=1):
        nonlocal src
        n = src.count(old)
        if n == 0:
            if required:
                raise SystemExit(f"FAILED [{label}]: pattern not found")
            return
        if count is not None and n != count and required:
            raise SystemExit(f"FAILED [{label}]: expected {count} hits, got {n}")
        src = src.replace(old, new)
        print(f"  ok [{label}] x{n}")

    sub(PATCH_IMPORTS, PATCH_IMPORTS + PATCH_HELPER, "imports+helper")
    sub(PATCH_INIT, PATCH_INIT_NEW, "init splits", count=1)

    # motion masks: only the definition loop header
    sub(
        "        for j in range(0, len(self.image_poses)):\n",
        "        # NFS_PATCH_V1: only selected TRAIN frames, no test/unselected leak\n"
        "        for j in self.train_idxs:\n",
        "motion_masks loop",
        count=1,
    )

    sub(PATCH_REF, PATCH_REF_NEW, "sparse_pts ref", count=1)

    # Inside get_sparse_pts only: masks_paths[0] / image_paths[0].
    # Live hits: masks_paths[0] x2 (stereo + else branches) and one further
    # hit inside a commented-out line; image_paths[0] x1 live + x1 comment.
    # Replacing the commented hits too is harmless.
    n = src.count("self.masks_paths[0]")
    if n != 3:
        raise SystemExit(f"FAILED [masks_paths0]: expected 3, got {n}")
    src = src.replace("self.masks_paths[0]", "self.masks_paths[_ref]")
    print(f"  ok [masks_paths0 -> _ref] x{n}")

    n = src.count("self.image_paths[0]")
    if n != 2:
        raise SystemExit(f"FAILED [image_paths0]: expected 2, got {n}")
    src = src.replace("self.image_paths[0]", "self.image_paths[_ref]")
    print(f"  ok [image_paths0 -> _ref] x{n}")

    # search_pts_colors_with_motion loop over all frames -> train subset.
    # NOTE: this method has no local `_ref`; the reference frame is
    # `self.train_idxs[0]` (set by get_sparse_pts), so exclude that.
    old_loop = "        for j in range(1,  len(self.image_poses), interval):\n"
    if src.count(old_loop) != 1:
        raise SystemExit("FAILED [search loop]: pattern not found uniquely")
    src = src.replace(
        old_loop,
        "        # NFS_PATCH_V1: fuse geometry only from selected TRAIN frames\n"
        "        for j in [t for t in self.train_idxs if t != self.train_idxs[0]]:\n",
    )
    print("  ok [search loop -> train subset] x1")

    with open(path, "w") as f:
        f.write(src)
    print(f"patched: {path}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: patch_endo_loader.py /path/to/scene/endo_loader.py")
    target = sys.argv[1]
    if not os.path.isfile(target):
        raise SystemExit(f"not found: {target}")
    apply_patch(target)
