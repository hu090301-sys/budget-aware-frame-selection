#!/usr/bin/env bash
# Deploy extrap experiment files to remote server and launch.
set -uo pipefail

REMOTE="ssh -o BatchMode=yes -o ConnectTimeout=30 -p $REMOTE_PORT REMOTE_USER@REMOTE_HOST"
NFS_ROOT="/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector"

echo "[deploy] copying selections..."
scp -o BatchMode=yes -o ConnectTimeout=30 -P $REMOTE_PORT \
  ~/Documents/auto/NewFrameSelector/selections/extrap_*.json \
  REMOTE_USER@REMOTE_HOST:${NFS_ROOT}/selections/

echo "[deploy] copying scripts..."
scp -o BatchMode=yes -o ConnectTimeout=30 -P $REMOTE_PORT \
  ~/Documents/auto/NewFrameSelector/scripts/run_extrap.sh \
  REMOTE_USER@REMOTE_HOST:${NFS_ROOT}/scripts/

echo "[deploy] copying loader patch..."
scp -o BatchMode=yes -o ConnectTimeout=30 -P $REMOTE_PORT \
  ~/Documents/auto/Deform3DGS/scene/endo_loader.py \
  REMOTE_USER@REMOTE_HOST:${NFS_ROOT}/code/Deform3DGS/scene/

echo "[deploy] launching experiments..."
${REMOTE} "cd ${NFS_ROOT} && nohup bash scripts/run_extrap.sh > logs/extrap_all.log 2>&1 & echo 'launched pid='\$!"

echo "[deploy] done. Monitor with:"
echo "  ssh -p $REMOTE_PORT REMOTE_USER@REMOTE_HOST 'tail -f ${NFS_ROOT}/logs/extrap_all.log'"
