#!/usr/bin/env python3
"""Make data-driven decision on dataset switch vs method iteration."""
import json
from pathlib import Path

RUNS_DIR = Path("/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/runs")
REPORTS_DIR = Path("~/Documents/auto/NewFrameSelector/reports")

def load_results(name):
    path = RUNS_DIR / name / "results.json"
    if not path.exists():
        return None
    with open(path) as f:
        data = json.load(f)
    key = list(data.keys())[0]
    return data[key]

def analyze_budget_trend():
    """Analyze if smart advantage grows at lower budgets."""
    experiments = [
        ("uniform_b010", "uniform", 0.10),
        ("smart_seed0_b010", "smart", 0.10),
        ("uniform_b020", "uniform", 0.20),
        ("smart_seed0_b020", "smart", 0.20),
        ("uniform_b030", "uniform", 0.30),
        ("smart_seed0_b030", "smart", 0.30),
    ]
    
    results = {}
    for name, method, budget in experiments:
        r = load_results(name)
        if r:
            results[(method, budget)] = r
    
    # Compute deltas
    deltas = {}
    for budget in [0.10, 0.20, 0.30]:
        u = results.get(("uniform", budget))
        s = results.get(("smart", budget))
        if u and s:
            deltas[budget] = s["PSNR"] - u["PSNR"]
    
    return deltas

def make_decision(deltas):
    """Make decision based on budget trend."""
    if not deltas:
        return "INSUFFICIENT_DATA", "No results available"
    
    # Check if advantage grows at lower budgets
    low_budget = [d for b, d in deltas.items() if b <= 0.20]
    high_budget = [d for b, d in deltas.items() if b > 0.20]
    
    if not low_budget or not high_budget:
        return "INSUFFICIENT_DATA", "Need results at multiple budgets"
    
    avg_low = sum(low_budget) / len(low_budget)
    avg_high = sum(high_budget) / len(high_budget)
    
    # Decision logic
    if avg_low > avg_high * 1.5:
        return "SWITCH_TO_CUTTING", f"Smart advantage grows at low budget ({avg_low:.3f} vs {avg_high:.3f} dB)"
    elif avg_low > 0.1:
        return "SWITCH_TO_CUTTING", f"Smart advantage is consistent ({avg_low:.3f} dB at low budget)"
    elif avg_low > 0.0:
        return "ITERATE_METHOD", f"Smart advantage is weak ({avg_low:.3f} dB at low budget)"
    else:
        return "REDESIGN_METHOD", f"Smart is worse at low budget ({avg_low:.3f} dB)"

def main():
    print("=" * 70)
    print("DATA-DRIVEN DECISION: Dataset Switch vs Method Iteration")
    print("=" * 70)
    
    # Load gap analysis
    gap_file = REPORTS_DIR / "gap_analysis.json"
    if gap_file.exists():
        with open(gap_file) as f:
            gap = json.load(f)
        print("\n## Gap Analysis (pulling, 30% budget)")
        print(f"Smart gap:   {gap['gaps']['smart']:.2f} dB")
        print(f"Uniform gap: {gap['gaps']['uniform']:.2f} dB")
        print(f"Delta:       {gap['gaps']['smart'] - gap['gaps']['uniform']:+.2f} dB")
    
    # Analyze budget trend
    deltas = analyze_budget_trend()
    
    print("\n## Budget Trend Analysis")
    if deltas:
        for budget, delta in sorted(deltas.items()):
            print(f"  {budget:.0%}: {delta:+.3f} dB")
    else:
        print("  No results available yet")
    
    # Make decision
    decision, reason = make_decision(deltas)
    
    print("\n" + "=" * 70)
    print("DECISION")
    print("=" * 70)
    print(f"\nDecision: {decision}")
    print(f"Reason:   {reason}")
    
    if decision == "SWITCH_TO_CUTTING":
        print("\n✓ RECOMMENDATION: Switch to cutting dataset (156 frames)")
        print("  - Larger dataset will amplify true advantages")
        print("  - Expected SNR > 2.0 (vs 1.0-1.3 on pulling)")
        print("  - 7 experiments × ~75 min = ~8.75 hours")
    elif decision == "ITERATE_METHOD":
        print("\n~ RECOMMENDATION: Iterate method on current data")
        print("  - Add temporal coverage constraint")
        print("  - Consider flow-guided selection")
        print("  - Validate improvements before scaling")
    elif decision == "REDESIGN_METHOD":
        print("\n✗ RECOMMENDATION: Redesign method")
        print("  - Current approach is not working")
        print("  - Need fundamental changes")
    else:
        print("\n? RECOMMENDATION: Wait for more data")
        print("  - Insufficient results to make decision")
    
    # Save decision
    output = {
        "deltas": {str(b): d for b, d in deltas.items()},
        "decision": decision,
        "reason": reason,
    }
    
    out_path = REPORTS_DIR / "decision.json"
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nDecision saved to: {out_path}")

if __name__ == "__main__":
    main()
