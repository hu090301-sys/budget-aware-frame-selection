#!/bin/bash
# Run V2 evaluation after training completes
ssh -o BatchMode=yes -o ConnectTimeout=15 -p $REMOTE_PORT REMOTE_USER@REMOTE_HOST << 'ENDSSH'
cd /home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/code/Deform3DGS

echo "=== V2 Evaluation ==="
echo "Model: cutting_smart_v2_b030"
echo "Training: 41 frames (30% budget, temporal repair)"
echo ""

# Check if training completed
if [ -f "/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/runs/cutting_smart_v2_b030/results.json" ]; then
    echo "✓ Training completed"
    echo ""
    echo "Results:"
    cat /home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/runs/cutting_smart_v2_b030/results.json | python3 -m json.tool
    
    echo ""
    echo "=== Comparison ==="
    echo "Uniform: 37.04 dB"
    echo "Smart V1: 36.88 dB"
    echo -n "Smart V2: "
    python3 -c "import json; print(json.load(open('/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/runs/cutting_smart_v2_b030/results.json'))['PSNR'])"
    
else
    echo "⏳ Training still in progress..."
    tail -c 500 /home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/logs/cutting_smart_v2_b030.log | grep -oE "Training progress:.*[0-9]+/3000" | tail -1
fi
ENDSSH
