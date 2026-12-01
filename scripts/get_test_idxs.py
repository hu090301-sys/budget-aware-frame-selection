import json
import os
import sys

NFS_ROOT = "/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector"
mode = sys.argv[1] if len(sys.argv) > 1 else "all"
dataset = sys.argv[2] if len(sys.argv) > 2 else "cutting"

candidates = [
    os.path.join(NFS_ROOT, "selections", dataset, "dual_test_split.json"),
    os.path.join(NFS_ROOT, "selections", dataset.split("_")[0], "dual_test_split.json"),
]
split_path = None
for p in candidates:
    if os.path.exists(p):
        split_path = p
        break
if split_path is None:
    sys.exit("dual_test_split.json not found for dataset %s (tried: %s)" % (dataset, ", ".join(candidates)))
split = json.load(open(split_path))

if mode == "interp":
    idxs = split["interp_test"]
elif mode == "spatial":
    idxs = split["spatial_test"]
elif mode == "all":
    idxs = split["interp_test"] + split["spatial_test"]
else:
    raise ValueError("mode must be interp|spatial|all")
print(",".join(map(str, idxs)))
