#!/usr/bin/env python3
"""Analyze low-budget experiment results to decide dataset vs method."""
import json
from pathlib import Path

RUNS_DIR = Path("/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/runs")

def load_results(name):
    path = RUNS_DIR / name / "results.json"
    if not path.exists():
        return None
    with open(path) as f:
        data = json.load(f)
    key = list(data.keys())[0]
    return data[key]

def main():
    experiments = [
        ("uniform_b010", "uniform", 0.10),
        ("smart_seed0_b010", "smart", 0.10),
        ("uniform_b020", "uniform", 0.20),
        ("smart_seed0_b020", "smart", 0.20),
        ("uniform_b030", "uniform", 0.30),
        ("smart_seed0_b030", "smart", 0.30),
    ]
    
    print("=" * 70)
    print("LOW-BUDGET EXPERIMENT ANALYSIS")
    print("=" * 70)
    
    results = {}
    for name, method, budget in experiments:
        r = load_results(name)
        if r:
            results[(method, budget)] = r
            print(f"{name:30s} PSNR={r.get('PSNR', 'N/A'):6.2f}  SSIM={r.get('SSIM', 'N/A'):.4f}")
        else:
            print(f"{name:30s} NOT READY")
    
    # Compute smart vs uniform deltas
    print("\n## Smart vs Uniform Comparison")
    print(f"{'Budget':<10} {'Uniform':<12} {'Smart':<12} {'Δ (dB)':<10} {'Δ%':<8}")
    print("-" * 52)
    
    for budget in [0.10, 0.20, 0.30]:
        u = results.get(("uniform", budget))
        s = results.get(("smart", budget))
        if u and s:
            delta = s["PSNR"] - u["PSNR"]
            delta_pct = delta / u["PSNR"] * 100
            print(f"{budget:.0%}      {u['PSNR']:6.2f}       {s['PSNR']:6.2f}       {delta:+6.2f}     {delta_pct:+5.1f}%")
    
    # Decision logic
    print("\n## Decision Analysis")
    
    deltas = []
    for budget in [0.10, 0.20, 0.30]:
        u = results.get(("uniform", budget))
        s = results.get(("smart", budget))
        if u and s:
            deltas.append((budget, s["PSNR"] - u["PSNR"]))
    
    if len(deltas) >= 2:
        # Check if advantage grows at lower budgets
        low_budget_deltas = [d for b, d in deltas if b <= 0.20]
        high_budget_deltas = [d for b, d in deltas if b > 0.20]
        
        if low_budget_deltas and high_budget_deltas:
            avg_low = sum(low_budget_deltas) / len(low_budget_deltas)
            avg_high = sum(high_budget_deltas) / len(high_budget_deltas)
            
            print(f"Average Δ at low budget (≤20%):  {avg_low:+.3f} dB")
            print(f"Average Δ at high budget (>20%): {avg_high:+.3f} dB")
            
            if avg_low > avg_high * 1.5:
                print("\n✓ Smart advantage GROWS at lower budgets → method is promising")
                print("  → RECOMMENDATION: Switch to cutting dataset (156 frames) for formal evaluation")
            elif avg_low > 0.1:
                print("\n~ Smart advantage is consistent across budgets → method is stable")
                print("  → RECOMMENDATION: Switch to cutting dataset for more robust evaluation")
            else:
                print("\n✗ Smart advantage is weak or inconsistent → method needs improvement")
                print("  → RECOMMENDATION: Iterate method on current data first")
        else:
            print("Insufficient data for budget comparison")
    
    # Save results
    output = {
        "results": {f"{m}_{int(b*100):03d}": r for (m, b), r in results.items()},
        "deltas": {str(b): d for b, d in deltas},
    }
    
    out_path = Path("~/Documents/auto/NewFrameSelector/reports/lowbudget_analysis.json")
    out_path.parent.mkdir(exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nResults saved to: {out_path}")

if __name__ == "__main__":
    main()
