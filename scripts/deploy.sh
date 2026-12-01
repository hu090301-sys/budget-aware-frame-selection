#!/usr/bin/env bash
# Deploy NewFrameSelector to the cloud workspace and prepare the runtime.
#
# STRICT DATA BOUNDARY (see project CLAUDE.md):
#   - reads ONLY the raw pulling data (poses_bounds.npy, images/, depth/, masks/)
#   - NEVER touches EndoGaussian-auto-research/** (forbidden history)
#   - creates a brand-new workspace at /home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
#
# Local usage:
#   bash scripts/deploy.sh

set -euo pipefail

REMOTE_HOST="REMOTE_USER@REMOTE_HOST"
REMOTE_PORT="<port>"
SSH_CMD="ssh -o BatchMode=yes -o ConnectTimeout=20 -p ${REMOTE_PORT}"

REMOTE_ROOT="/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector"
REMOTE_DATA_SRC="/home/REMOTE_DATA_ROOT/REMOTE_USER/EndoGaussian/data/endonerf/pulling"
FORBIDDEN_PATTERN="EndoGaussian-auto-research"

LOCAL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Deform3DGS is cloned as a sibling of NewFrameSelector, not inside it.
LOCAL_CODE="${LOCAL_ROOT}/../Deform3DGS"
REMOTE_CODE_DIR="${REMOTE_ROOT}/code"

if [[ ! -d "${LOCAL_CODE}" ]]; then
  echo "FATAL: local Deform3DGS not found at ${LOCAL_CODE}" >&2
  exit 2
fi

echo "=== [1/5] create remote workspace ==="
${SSH_CMD} "${REMOTE_HOST}" bash -s <<EOF
set -euo pipefail
mkdir -p ${REMOTE_ROOT}/{code,selections,runs,logs,data}
mkdir -p ${REMOTE_CODE_DIR}

# safety: refuse if someone pointed us at the forbidden tree
case "${REMOTE_ROOT}" in
  *${FORBIDDEN_PATTERN}*) echo "FATAL: forbidden path"; exit 3 ;;
esac
echo "remote workspace ready: ${REMOTE_ROOT}"
ls -la ${REMOTE_ROOT}
EOF

echo "=== [2/5] upload Deform3DGS (already patched locally) + scripts + selections ==="
rsync -az -e "${SSH_CMD}" \
  "${LOCAL_CODE}/" \
  "${REMOTE_HOST}:${REMOTE_CODE_DIR}/Deform3DGS/"

rsync -az -e "${SSH_CMD}" \
  "${LOCAL_ROOT}/scripts/" \
  "${REMOTE_HOST}:${REMOTE_ROOT}/scripts/"

rsync -az -e "${SSH_CMD}" \
  "${LOCAL_ROOT}/selections/" \
  "${REMOTE_HOST}:${REMOTE_ROOT}/selections/"

echo "=== [3/5] link raw pulling data (read-only reference, allowed raw files only) ==="
${SSH_CMD} "${REMOTE_HOST}" bash -s <<EOF
set -euo pipefail
# Rebuild a clean data view containing ONLY the allowed raw inputs.
# We deliberately do not copy points3d_*.ply (historical experiment products).
DEST=${REMOTE_ROOT}/data/pulling
rm -rf "\${DEST}"
mkdir -p "\${DEST}"
ln -s ${REMOTE_DATA_SRC}/images "\${DEST}/images"
ln -s ${REMOTE_DATA_SRC}/depth "\${DEST}/depth"
ln -s ${REMOTE_DATA_SRC}/masks "\${DEST}/masks"
cp ${REMOTE_DATA_SRC}/poses_bounds.npy "\${DEST}/poses_bounds.npy"
echo "data view:"
ls -la "\${DEST}"
echo "images: \$(ls \${DEST}/images | wc -l)"
python3 -c "import numpy as np; a=np.load('\${DEST}/poses_bounds.npy'); print('poses_bounds', a.shape)"
EOF

echo "=== [4/5] sanity: patch marker present, selection files present ==="
${SSH_CMD} "${REMOTE_HOST}" bash -s <<EOF
set -euo pipefail
grep -q "NFS_PATCH_V1" ${REMOTE_CODE_DIR}/Deform3DGS/scene/endo_loader.py && echo "OK: loader patched"
ls ${REMOTE_ROOT}/selections/*.json | wc -l
echo "--- selection summary ---"
python3 - <<'PY'
import json, glob, os
for p in sorted(glob.glob('${REMOTE_ROOT}/selections/*.json')):
    r = json.load(open(p))
    print(f"{os.path.basename(p):28s}  {r['strategy']:8s}  budget={r['budget']:.2f}  "
          f"n_sel={r['n_selected']:3d}/{r['n_train_pool']}  seed={r['seed']}")
PY
EOF

echo "=== [5/5] deploy complete ==="
echo "remote root : ${REMOTE_ROOT}"
echo "next        : scripts/run_batch.sh on remote"
