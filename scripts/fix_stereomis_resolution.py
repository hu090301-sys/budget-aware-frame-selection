#!/usr/bin/env python3
"""Fix resolution mismatch in search_pts_colors_with_motion for StereoMIS.

Root cause: self.img_wh is (640,512) but actual images are (1280,1024).
ref_mask and motion_mask are at image resolution (1024,1280),
but proj_mask and mask_refine are at img_wh resolution (512,640).

Fix: resize ref_mask and motion_mask to img_wh at function start,
so all mask operations are consistent. Remove the wrong proj_mask resize.
"""
import re

path = "/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/code/Deform3DGS/scene/endo_loader.py"

with open(path) as f:
    content = f.read()

# 1. Fix search_pts_colors_with_motion: resize ref_mask to img_wh at start
old_start = """    def search_pts_colors_with_motion(self, ref_pts, ref_color, ref_mask, ref_c2w):
        # calculating the motion mask
        motion_mask = self.calculate_motion_masks()
        interval = 1
        if len(self.image_poses) > 150: # in case long sequence
            interval = 2
        # NFS_PATCH_V1: fuse geometry only from selected TRAIN frames
        for j in [t for t in self.train_idxs if t != self.train_idxs[0]]:
            ref_mask_not = np.logical_not(ref_mask)
            ref_mask_not = np.logical_or(ref_mask_not, motion_mask[0])"""

new_start = """    def search_pts_colors_with_motion(self, ref_pts, ref_color, ref_mask, ref_c2w):
        # calculating the motion mask
        motion_mask = self.calculate_motion_masks()
        interval = 1
        if len(self.image_poses) > 150: # in case long sequence
            interval = 2
        # NFS_FIX_V2: resize ref_mask and motion_mask to img_wh for consistency
        _H, _W = self.img_wh[1], self.img_wh[0]
        if ref_mask.shape[0] != _H or ref_mask.shape[1] != _W:
            from PIL import Image as _PILImage
            ref_mask = np.array(_PILImage.fromarray(
                (ref_mask * 255).astype(np.uint8)).resize(
                (_W, _H), _PILImage.NEAREST)) > 127
        if motion_mask.shape[1] != _H or motion_mask.shape[2] != _W:
            from PIL import Image as _PILImage
            _mm_resized = []
            for _k in range(motion_mask.shape[0]):
                _mm_resized.append(np.array(_PILImage.fromarray(
                    (motion_mask[_k] * 255).astype(np.uint8)).resize(
                    (_W, _H), _PILImage.NEAREST)) > 127)
            motion_mask = np.array(_mm_resized)
        # NFS_PATCH_V1: fuse geometry only from selected TRAIN frames
        for j in [t for t in self.train_idxs if t != self.train_idxs[0]]:
            ref_mask_not = np.logical_not(ref_mask)
            ref_mask_not = np.logical_or(ref_mask_not, motion_mask[0])"""

if old_start in content:
    content = content.replace(old_start, new_start)
    print("OK: fixed ref_mask/motion_mask resize in search_pts_colors_with_motion")
else:
    print("WARN: could not find search_pts_colors_with_motion start block")

# 2. Remove the wrong proj_mask resize (proj_mask is already at img_wh)
old_proj_fix = """            # NFS_FIX: resize proj_mask to match ref_mask_not if needed
            if proj_mask.shape != ref_mask_not.shape:
                from PIL import Image as _PILImage
                proj_img = _PILImage.fromarray((proj_mask * 255).astype(np.uint8))
                proj_mask = np.array(proj_img.resize(
                    (ref_mask_not.shape[1], ref_mask_not.shape[0]),
                    _PILImage.BILINEAR)) > 127
                proj_mask = proj_mask.astype(np.float32)
            compl_mask = (ref_mask_not * proj_mask)"""

new_proj_fix = """            # NFS_FIX_V2: proj_mask and ref_mask_not both at img_wh now
            compl_mask = (ref_mask_not * proj_mask)"""

if old_proj_fix in content:
    content = content.replace(old_proj_fix, new_proj_fix)
    print("OK: removed wrong proj_mask resize, replaced with clean multiply")
else:
    print("WARN: could not find proj_mask fix block (may already be fixed)")

with open(path, "w") as f:
    f.write(content)

# Verify syntax
import ast
try:
    ast.parse(content)
    print("endo_loader.py is syntactically valid")
except SyntaxError as e:
    print("SYNTAX ERROR: %s" % e)
