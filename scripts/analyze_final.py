#!/usr/bin/env python3
"""
Final analysis: compare pulling vs cutting, budget trends, and make recommendation.
"""
import json
import sys
from pathlib import Path

REMOTE_RUNS = "/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/runs"
LOCAL_REPORTS = Path("~/Documents/auto/NewFrameSelector/reports")

def load_results(runs_dir, name):
    """Load results.json from a run directory (remote or local)."""
    path = Path(runs_dir) / name / "results.json"
    if not path.exists():
        return None
    with open(path) as f:
        data = json.load(f)
    key = list(data.keys())[0]
    return data[key]

def compute_delta(smart, uniform):
    """Compute smart - uniform delta."""
    if smart is None or uniform is None:
        return None
    return smart - uniform

def main():
    # Pulling results (from lowbudget_results.json)
    pulling_file = LOCAL_REPORTS / "lowbudget_results.json"
    pulling = {}
    if pulling_file.exists():
        with open(pulling_file) as f:
            pulling = json.load(f)

    # Cutting results (from remote - need to fetch)
    cutting = {}
    for name in [
        "cutting_full_b100",
        "cutting_uniform_b030", "cutting_smart_b030",
        "cutting_uniform_b020", "cutting_smart_b020",
        "cutting_uniform_b010", "cutting_smart_b010",
    ]:
        result = load_results(REMOTE_RUNS, name)
        if result:
            cutting[name] = result

    print("=" * 80)
    print("FINAL ANALYSIS: Pulling vs Cutting Dataset Comparison")
    print("=" * 80)

    # === Pulling Results ===
    print("\n## Pulling Dataset (63 frames, 55 train pool)")
    print(f"{'Budget':<10} {'Uniform PSNR':<14} {'Smart PSNR':<14} {'Δ (Smart-Uni)':<15}")
    print("-" * 55)

    pulling_budgets = {
        "10%": ("uniform_b010", "smart_seed0_b010"),
        "20%": ("uniform_b020", "smart_seed0_b020"),
        "30%": ("uniform_b030", "smart_seed0_b030"),  # from gap analysis
    }

    pulling_deltas = {}
    for budget, (uni_key, smart_key) in pulling_budgets.items():
        uni = pulling.get(uni_key, {}).get("PSNR")
        smart = pulling.get(smart_key, {}).get("PSNR")
        if uni and smart:
            delta = compute_delta(smart, uni)
            pulling_deltas[budget] = delta
            print(f"{budget:<10} {uni:<14.2f} {smart:<14.2f} {delta:+.2f} dB")
        else:
            uni_str = f"{uni:.2f}" if uni else "N/A"
            smart_str = f"{smart:.2f}" if smart else "N/A"
            print(f"{budget:<10} {uni_str:<14} {smart_str:<14} N/A")

    # === Cutting Results ===
    print("\n## Cutting Dataset (156 frames, 136 train pool)")
    print(f"{'Budget':<10} {'Uniform PSNR':<14} {'Smart PSNR':<14} {'Δ (Smart-Uni)':<15}")
    print("-" * 55)

    cutting_budgets = {
        "10%": ("cutting_uniform_b010", "cutting_smart_b010"),
        "20%": ("cutting_uniform_b020", "cutting_smart_b020"),
        "30%": ("cutting_uniform_b030", "cutting_smart_b030"),
    }

    cutting_deltas = {}
    for budget, (uni_key, smart_key) in cutting_budgets.items():
        uni = cutting.get(uni_key, {}).get("PSNR")
        smart = cutting.get(smart_key, {}).get("PSNR")
        if uni and smart:
            delta = compute_delta(smart, uni)
            cutting_deltas[budget] = delta
            print(f"{budget:<10} {uni:<14.2f} {smart:<14.2f} {delta:+.2f} dB")
        else:
            uni_str = f"{uni:.2f}" if uni else "N/A"
            smart_str = f"{smart:.2f}" if smart else "N/A"
            print(f"{budget:<10} {uni_str:<14} {smart_str:<14} N/A")

    # === Full Baseline ===
    if "cutting_full_b100" in cutting:
        full = cutting["cutting_full_b100"]
        print(f"\n## Full Baseline (cutting)")
        print(f"  PSNR:  {full.get('PSNR', 'N/A'):.2f}")
        print(f"  SSIM:  {full.get('SSIM', 'N/A'):.4f}")
        print(f"  LPIPS: {full.get('LPIPS', 'N/A'):.4f}")

    # === Trend Analysis ===
    print("\n## Trend Analysis: Smart Advantage vs Budget")
    print(f"{'Budget':<10} {'Pulling Δ':<12} {'Cutting Δ':<12} {'Improvement':<15}")
    print("-" * 50)

    for budget in ["10%", "20%", "30%"]:
        p_delta = pulling_deltas.get(budget)
        c_delta = cutting_deltas.get(budget)
        if p_delta is not None and c_delta is not None:
            improvement = c_delta - p_delta
            print(f"{budget:<10} {p_delta:+.2f} dB    {c_delta:+.2f} dB    {improvement:+.2f} dB")
        else:
            p_str = f"{p_delta:+.2f} dB" if p_delta is not None else "N/A"
            c_str = f"{c_delta:+.2f} dB" if c_delta is not None else "N/A"
            print(f"{budget:<10} {p_str:<12} {c_str:<12} N/A")

    # === Recommendation ===
    print("\n" + "=" * 80)
    print("RECOMMENDATION")
    print("=" * 80)

    if cutting_deltas.get("10%") and cutting_deltas.get("10%") > 0.5:
        print("\n✓ Smart selection shows STRONG advantage on cutting dataset")
        print("  → Method is validated at scale")
        print("  → Next: address extrap gap (add temporal coverage)")
    elif cutting_deltas.get("10%") and cutting_deltas.get("10%") > 0:
        print("\n△ Smart selection shows MODEST advantage on cutting dataset")
        print("  → Method works but needs improvement")
        print("  → Next: iterate method (temporal coverage or flow-guided)")
    else:
        print("\n✗ Smart selection shows NO advantage on cutting dataset")
        print("  → Method needs redesign")
        print("  → Next: rethink selection criteria")

    # Save results
    output = {
        "pulling": pulling,
        "cutting": cutting,
        "pulling_deltas": pulling_deltas,
        "cutting_deltas": cutting_deltas,
    }
    out_path = LOCAL_REPORTS / "final_analysis.json"
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nResults saved to: {out_path}")

if __name__ == "__main__":
    main()
