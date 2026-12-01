#!/usr/bin/env python3
"""
Analyze budget trends across pulling and cutting datasets.

Compares smart vs uniform selection at different budget levels.
"""
import json
import argparse
from pathlib import Path


def load_results(path):
    """Load results JSON file."""
    with open(path) as f:
        return json.load(f)


def compute_deltas(results):
    """Compute smart-uniform deltas for each budget."""
    deltas = {}

    # Pulling dataset
    pulling_uniform = {
        10: results.get("uniform_b010", {}).get("PSNR"),
        20: results.get("uniform_b020", {}).get("PSNR"),
        30: results.get("uniform_b030", {}).get("PSNR"),
    }
    pulling_smart = {
        10: results.get("smart_seed0_b010", {}).get("PSNR"),
        20: results.get("smart_seed0_b020", {}).get("PSNR"),
        30: results.get("smart_seed0_b030", {}).get("PSNR"),
    }

    deltas["pulling"] = {}
    for budget in [10, 20, 30]:
        if pulling_uniform[budget] and pulling_smart[budget]:
            delta = pulling_smart[budget] - pulling_uniform[budget]
            deltas["pulling"][budget] = {
                "uniform": pulling_uniform[budget],
                "smart": pulling_smart[budget],
                "delta": delta,
            }

    return deltas


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pulling-results", required=True,
                    help="JSON file with pulling results")
    ap.add_argument("--cutting-results", required=True,
                    help="JSON file with cutting results")
    ap.add_argument("--output", default=None,
                    help="Output analysis JSON (optional)")
    args = ap.parse_args()

    print("=" * 70)
    print("Budget Trend Analysis")
    print("=" * 70)

    # Load pulling results
    pulling = load_results(args.pulling_results)
    print("\n--- Pulling Dataset (63 frames, 55 train pool) ---")
    for key in sorted(pulling.keys()):
        if "PSNR" in pulling[key]:
            print(f"  {key}: PSNR={pulling[key]['PSNR']:.2f}")

    pulling_deltas = compute_deltas(pulling)
    if pulling_deltas.get("pulling"):
        print("\n  Budget Trends (Smart - Uniform):")
        for budget, data in sorted(pulling_deltas["pulling"].items()):
            print(f"    {budget}%: Δ={data['delta']:+.2f} dB "
                  f"({data['smart']:.2f} vs {data['uniform']:.2f})")

    # Load cutting results
    cutting = load_results(args.cutting_results)
    print("\n--- Cutting Dataset (156 frames, 136 train pool) ---")
    for key in sorted(cutting.keys()):
        if "PSNR" in cutting[key]:
            print(f"  {key}: PSNR={cutting[key]['PSNR']:.2f}")

    cutting_deltas = compute_deltas({
        k.replace("cutting_", ""): v for k, v in cutting.items()
    })
    if cutting_deltas.get("pulling"):
        print("\n  Budget Trends (Smart - Uniform):")
        for budget, data in sorted(cutting_deltas["pulling"].items()):
            print(f"    {budget}%: Δ={data['delta']:+.2f} dB "
                  f"({data['smart']:.2f} vs {data['uniform']:.2f})")

    # Compare across datasets
    print("\n" + "=" * 70)
    print("Cross-Dataset Comparison")
    print("=" * 70)

    for budget in [10, 20, 30]:
        p = pulling_deltas.get("pulling", {}).get(budget)
        c = cutting_deltas.get("pulling", {}).get(budget)
        if p and c:
            print(f"\nBudget {budget}%:")
            print(f"  Pulling: Δ={p['delta']:+.2f} dB")
            print(f"  Cutting: Δ={c['delta']:+.2f} dB")
            print(f"  Larger dataset effect: {c['delta'] - p['delta']:+.2f} dB")

    # Save analysis
    if args.output:
        analysis = {
            "pulling": pulling_deltas.get("pulling", {}),
            "cutting": cutting_deltas.get("pulling", {}),
        }
        with open(args.output, "w") as f:
            json.dump(analysis, f, indent=2)
        print(f"\nSaved analysis to {args.output}")


if __name__ == "__main__":
    main()
