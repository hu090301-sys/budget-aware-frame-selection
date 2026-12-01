#!/usr/bin/env bash
MAX_RETRIES=30
RETRY_INTERVAL=60
for i in $(seq 1 ${MAX_RETRIES}); do
  echo "[retry] attempt ${i}/${MAX_RETRIES} at $(date +%H:%M:%S)"
  if ssh -o BatchMode=yes -o ConnectTimeout=15 -p $REMOTE_PORT REMOTE_USER@REMOTE_HOST 'echo "SSH OK"' 2>/dev/null; then
    echo "[retry] SSH connected! Deploying..."
    bash ~/Documents/auto/NewFrameSelector/scripts/deploy_extrap.sh
    exit 0
  fi
  echo "[retry] SSH failed, waiting ${RETRY_INTERVAL}s..."
  sleep ${RETRY_INTERVAL}
done
echo "[retry] Max retries reached."
exit 1
