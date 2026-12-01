#!/usr/bin/env bash
# Recovery script: run after SSH outage to verify running jobs and launch missing one.
# Usage: bash scripts/recover_and_launch.sh
set -uo pipefail

REMOTE="ssh -o BatchMode=yes -o ConnectTimeout=30 -p $REMOTE_PORT REMOTE_USER@REMOTE_HOST"
NFS_ROOT="/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector"

echo "[recovery] 1. Check running training processes..."
${REMOTE} "ps aux | grep 'train.py' | grep -v grep | awk '{print \$2, \$12, \$13, \$14, \$15, \$16}'"

echo ""
echo "[recovery] 2. Check training logs..."
${REMOTE} "ls -lh ${NFS_ROOT}/logs/*long30k* 2>/dev/null; echo '---'; for f in ${NFS_ROOT}/logs/*long30k*.train.log; do echo \"== \$f ==\"; tail -3 \"\$f\" 2>/dev/null; done"

echo ""
echo "[recovery] 3. Launch cutting_full_long30k (GPU 3) if not running..."
${REMOTE} "cd ${NFS_ROOT} && bash scripts/run_long_one.sh cutting_full_long30k cutting /home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/selections/cutting/dual_full_b100.json 3 > logs/launch_cutting_full_long30k.log 2>&1 & echo \"PID cutting_full_long30k=\$!\""

echo ""
echo "[recovery] 4. Extract loss curves (task 3)..."
${REMOTE} "cd ${NFS_ROOT} && python scripts/extract_loss_curves.py logs/stereomis_full_b100.train.log logs/stereomis_v5_full_b030.train.log --out logs/loss_comparison.csv"

echo ""
echo "[recovery] done. GPU status:"
${REMOTE} "nvidia-smi --query-gpu=index,memory.used,memory.total,utilization.gpu --format=csv,noheader"
