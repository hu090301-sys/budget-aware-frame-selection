#!/usr/bin/env python3
"""Analyze interp-extrap gap from the Mind the Gap paper protocol."""
import json
import numpy as np
from pathlib import Path

# Interp arm results (from previous experiments)
INTERP = {
    "full":     {"psnr": 38.36, "ssim": None, "lpips": None},
    "uniform":  {"psnr": 35.35, "ssim": None, "lpips": None},
    "smart":    {"psnr": 35.55, "ssim": None, "lpips": None},
}

# Extrap arm results (to be filled from remote runs)
EXTRAP = {
    "full":     {"psnr": None, "ssim": None, "lpips": None},
    "uniform":  {"psnr": None, "ssim": None, "lpips": None},
    "smart":    {"psnr": None, "ssim": None, "lpips": None},
}

EXTRAP_TEST = [4, 5, 6, 7, 8, 9, 10, 11]
N_TOTAL = 63

def load_results(runs_dir, name):
    """Load results.json from a run directory."""
    path = Path(runs_dir) / name / "results.json"
    if not path.exists():
        return None
    with open(path) as f:
        data = json.load(f)
    # results.json format: {"ours_3000": {"PSNR": ..., "SSIM": ..., "LPIPS": ..., "RMSE": ...}}
    key = list(data.keys())[0]
    return data[key]

def compute_gap(interp_psnr, extrap_psnr):
    """Compute the interpolation-extrapolation gap."""
    if interp_psnr is None or extrap_psnr is None:
        return None
    return interp_psnr - extrap_psnr

def temporal_distance_analysis(test_idxs, train_idxs, psnr_values):
    """Compute Pearson correlation between temporal distance and PSNR."""
    if not test_idxs or not train_idxs or not psnr_values:
        return None, None
    
    distances = []
    for t_idx in test_idxs:
        min_dist = min(abs(t_idx - tr_idx) for tr_idx in train_idxs)
        distances.append(min_dist)
    
    if len(distances) < 2 or len(psnr_values) < 2:
        return None, None
    
    # Pearson correlation
    r = np.corrcoef(distances, psnr_values)[0, 1]
    return r, distances

def main():
    runs_dir = "/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/runs"
    
    print("=" * 70)
    print("INTERP-EXTRAP GAP ANALYSIS (Mind the Gap protocol)")
    print("=" * 70)
    
    # Load extrap results if available
    for method in ["full", "uniform", "smart"]:
        if method == "full":
            name = "extrap_full_b100"
        elif method == "uniform":
            name = "extrap_uniform_b030"
        else:
            name = "extrap_smart_seed0_b030"
        
        result = load_results(runs_dir, name)
        if result:
            EXTRAP[method]["psnr"] = result.get("PSNR")
            EXTRAP[method]["ssim"] = result.get("SSIM")
            EXTRAP[method]["lpips"] = result.get("LPIPS")
    
    # Print comparison table
    print("\n## 2x3 Comparison Table")
    print(f"\n{'Method':<12} {'Interp PSNR':<12} {'Extrap PSNR':<12} {'Δ (gap)':<10} {'Δ%':<8}")
    print("-" * 54)
    
    for method in ["full", "uniform", "smart"]:
        interp = INTERP[method]["psnr"]
        extrap = EXTRAP[method]["psnr"]
        gap = compute_gap(interp, extrap)
        gap_pct = (gap / interp * 100) if gap and interp else None
        
        interp_str = f"{interp:.2f}" if interp else "N/A"
        extrap_str = f"{extrap:.2f}" if extrap else "N/A"
        gap_str = f"{gap:.2f}" if gap else "N/A"
        gap_pct_str = f"{gap_pct:.1f}%" if gap_pct else "N/A"
        
        print(f"{method:<12} {interp_str:<12} {extrap_str:<12} {gap_str:<10} {gap_pct_str:<8}")
    
    # Compute smart vs uniform gap difference
    gap_uniform = compute_gap(INTERP["uniform"]["psnr"], EXTRAP["uniform"]["psnr"])
    gap_smart = compute_gap(INTERP["smart"]["psnr"], EXTRAP["smart"]["psnr"])
    
    if gap_uniform and gap_smart:
        delta_gap = gap_uniform - gap_smart
        print(f"\n## Gap Analysis")
        print(f"Uniform gap:  {gap_uniform:.2f} dB")
        print(f"Smart gap:    {gap_smart:.2f} dB")
        print(f"Δ (uniform - smart): {delta_gap:.2f} dB")
        
        if delta_gap > 0:
            print(f"\n✓ Smart has SMALLER gap → better extrapolation robustness")
        elif delta_gap < 0:
            print(f"\n✗ Smart has LARGER gap → worse extrapolation robustness")
        else:
            print(f"\n= Same gap → similar extrapolation robustness")
    
    # Temporal distance analysis
    print(f"\n## Temporal Distance Analysis")
    print(f"Extrap test indices: {EXTRAP_TEST}")
    print(f"(To be filled from per-frame results)")
    
    # Save results
    output = {
        "interp": INTERP,
        "extrap": EXTRAP,
        "extrap_test": EXTRAP_TEST,
        "gaps": {
            "full": compute_gap(INTERP["full"]["psnr"], EXTRAP["full"]["psnr"]),
            "uniform": compute_gap(INTERP["uniform"]["psnr"], EXTRAP["uniform"]["psnr"]),
            "smart": compute_gap(INTERP["smart"]["psnr"], EXTRAP["smart"]["psnr"]),
        }
    }
    
    out_path = Path("~/Documents/auto/NewFrameSelector/reports/gap_analysis.json")
    out_path.parent.mkdir(exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nResults saved to: {out_path}")

if __name__ == "__main__":
    main()
