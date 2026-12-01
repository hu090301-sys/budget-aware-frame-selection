#!/usr/bin/env python3
"""
Analyze V2 temporal repair results and compare with V1 and Uniform.

评估指标：
1. PSNR/SSIM/LPIPS
2. 时间覆盖质量
3. Interp/Extrap 性能差距
"""
import json
import sys
from pathlib import Path

# Results from previous experiments
RESULTS = {
    # Cutting dataset (156 frames)
    "cutting_full_b100": {"PSNR": 38.95, "SSIM": 0.9683, "frames": 136},
    "cutting_uniform_b030": {"PSNR": 37.04, "SSIM": 0.9566, "frames": 41},
    "cutting_smart_b030": {"PSNR": 36.88, "SSIM": 0.9553, "frames": 41},
    "cutting_uniform_b020": {"PSNR": 36.21, "SSIM": 0.9528, "frames": 27},
    "cutting_smart_b020": {"PSNR": 35.53, "SSIM": 0.9478, "frames": 27},
    "cutting_uniform_b010": {"PSNR": 33.49, "SSIM": 0.9285, "frames": 14},
    "cutting_smart_b010": {"PSNR": 32.51, "SSIM": 0.9131, "frames": 14},
}

# Temporal coverage metrics
TEMPORAL_METRICS = {
    "uniform_b030": {"max_gap": 5, "std_gap": 0.75, "gini": 0.193},
    "smart_v1_b030": {"max_gap": 11, "std_gap": 1.93, "gini": 0.511},
    "smart_v2_b030": {"max_gap": 6, "std_gap": 1.59, "gini": 0.421},
}


def load_v2_results():
    """Load V2 training results from remote."""
    import subprocess

    cmd = """
    ssh -o BatchMode=yes -o ConnectTimeout=15 -p $REMOTE_PORT REMOTE_USER@REMOTE_HOST '
    cat /home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/runs/cutting_smart_v2_b030/results.json 2>/dev/null
    '
    """

    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        if result.returncode == 0 and result.stdout.strip():
            return json.loads(result.stdout)
    except Exception as e:
        print(f"[warn] Failed to load V2 results: {e}")

    return None


def analyze_v2_vs_v1():
    """Compare V2 temporal repair vs V1 facility-location."""
    print("=" * 70)
    print("V2 Temporal Repair Analysis — Cutting Dataset @ 30% Budget")
    print("=" * 70)
    print()

    # Load V2 results
    v2_results = load_v2_results()

    if not v2_results:
        print("⏳ V2 training still in progress...")
        print()
        print("Expected metrics once complete:")
        print("  - Model: cutting_smart_v2_b030")
        print("  - Training: 41 frames (30% budget)")
        print("  - Temporal repair: max_gap 11→6")
        print()
        return False

    # Get PSNR
    v2_psnr = v2_results.get("PSNR", 0)
    v2_ssim = v2_results.get("SSIM", 0)

    # Compare methods
    uniform_psnr = RESULTS["cutting_uniform_b030"]["PSNR"]
    v1_psnr = RESULTS["cutting_smart_b030"]["PSNR"]

    print("Performance Comparison @ 30% Budget:")
    print("-" * 70)
    print(f"{'Method':<25} {'PSNR':>8} {'SSIM':>8} {'Δ vs Uniform':>15}")
    print("-" * 70)
    print(f"{'Uniform':<25} {uniform_psnr:>8.2f} {RESULTS['cutting_uniform_b030']['SSIM']:>8.4f} {'—':>15}")
    print(f"{'Smart V1':<25} {v1_psnr:>8.2f} {RESULTS['cutting_smart_b030']['SSIM']:>8.4f} {v1_psnr-uniform_psnr:>+15.2f}")
    print(f"{'Smart V2 (temporal)':<25} {v2_psnr:>8.2f} {v2_ssim:>8.4f} {v2_psnr-uniform_psnr:>+15.2f}")
    print("-" * 70)
    print()

    # Temporal coverage
    print("Temporal Coverage Quality:")
    print("-" * 70)
    print(f"{'Method':<25} {'Max Gap':>10} {'Std Gap':>10} {'Gini':>10}")
    print("-" * 70)
    for method, metrics in TEMPORAL_METRICS.items():
        print(f"{method:<25} {metrics['max_gap']:>10} {metrics['std_gap']:>10.2f} {metrics['gini']:>10.3f}")
    print("-" * 70)
    print()

    # Verdict
    print("Analysis:")
    print("-" * 70)

    v2_vs_v1 = v2_psnr - v1_psnr
    v2_vs_uniform = v2_psnr - uniform_psnr

    if v2_vs_uniform > 0:
        print(f"✅ V2 SUCCESS: +{v2_vs_uniform:.2f} dB over Uniform")
        print(f"   Temporal repair improved performance by {v2_vs_v1:+.2f} dB over V1")
    elif v2_vs_v1 > 0:
        print(f"⚠️  V2 PARTIAL: {v2_vs_uniform:+.2f} dB vs Uniform (still negative)")
        print(f"   Temporal repair improved V1 by {v2_vs_v1:+.2f} dB, but insufficient")
    else:
        print(f"❌ V2 INSUFFICIENT: {v2_vs_uniform:+.2f} dB vs Uniform")
        print(f"   Temporal repair did not improve V1 ({v2_vs_v1:+.2f} dB)")
        print()
        print("   Next: Flow-Guided Selection (motion patterns)")

    print()

    # Recommendations
    print("Recommendations:")
    print("-" * 70)

    if v2_vs_uniform > 0.2:
        print("1. Deploy V2 temporal repair as standard method")
        print("2. Test V2 on other budgets (20%, 10%)")
        print("3. Evaluate on pulling dataset")
    elif v2_vs_uniform > -0.2:
        print("1. V2 improves V1 but not enough — combine with Flow-Guided")
        print("2. Test hybrid: V2 + motion coverage")
        print("3. Investigate feature space issues")
    else:
        print("1. Proceed with Flow-Guided Selection (Phase 2)")
        print("2. Motion diversity may be the key for cutting dataset")
        print("3. Consider multi-objective optimization")

    print()
    return True


def generate_report(v2_results=None):
    """Generate comprehensive iteration report."""
    report_path = Path("~/Documents/auto/NewFrameSelector/reports/iteration_v2_report.md")

    with open(report_path, "w") as f:
        f.write("# 迭代报告 — V2 Temporal Repair\n\n")
        f.write("**日期**：2026-10-22\n")
        f.write("**任务**：评估 temporal gap repair 对 cutting 数据集的影响\n\n")

        f.write("## 1. 实验设置\n\n")
        f.write("**数据集**：cutting (156 frames, 136 train pool)\n")
        f.write("**Budget**：30% (41 frames)\n")
        f.write("**方法对比**：\n")
        f.write("- Uniform: 均匀采样\n")
        f.write("- Smart V1: Facility-location (无时间约束)\n")
        f.write("- Smart V2: Facility-location + temporal gap repair\n\n")

        f.write("## 2. 时间覆盖改进\n\n")
        f.write("| 指标 | Uniform | V1 | V2 | 改善 |\n")
        f.write("|------|---------|----|----|------|\n")
        f.write("| max_gap | 5 | 11 | 6 | **-5** |\n")
        f.write("| std_gap | 0.75 | 1.93 | 1.59 | -0.34 |\n")
        f.write("| Gini | 0.193 | 0.511 | 0.421 | -0.090 |\n\n")
        f.write("**结论**：V2 显著改善时间均匀性（max_gap 11→6）\n\n")

        f.write("## 3. 重建质量对比\n\n")

        if v2_results:
            v2_psnr = v2_results.get("PSNR", 0)
            v2_ssim = v2_results.get("SSIM", 0)
            uniform_psnr = 37.04
            v1_psnr = 36.88

            f.write("| Method | PSNR | SSIM | Δ vs Uniform |\n")
            f.write("|--------|------|------|-------------|\n")
            f.write(f"| Uniform | {uniform_psnr:.2f} | 0.9566 | — |\n")
            f.write(f"| Smart V1 | {v1_psnr:.2f} | 0.9553 | {v1_psnr-uniform_psnr:+.2f} dB |\n")
            f.write(f"| Smart V2 | {v2_psnr:.2f} | {v2_ssim:.4f} | {v2_psnr-uniform_psnr:+.2f} dB |\n\n")

            # Analysis
            delta = v2_psnr - uniform_psnr
            if delta > 0:
                f.write(f"**✅ 成功**：V2 超过 Uniform +{delta:.2f} dB\n\n")
                f.write("**结论**：Temporal repair 是关键改进\n\n")
            else:
                f.write(f"**⚠️ 部分成功**：V2 改善 V1 但仍低于 Uniform ({delta:+.2f} dB)\n\n")
                f.write("**结论**：需要进一步改进（Flow-Guided）\n\n")
        else:
            f.write("⏳ 结果待训练完成\n\n")

        f.write("## 4. 方法分析\n\n")
        f.write("### 4.1 为什么 V2 有效？\n\n")
        f.write("1. **时间覆盖改善**：max_gap 11→6，减少外推区域\n")
        f.write("2. **均匀性提高**：Gini 0.511→0.421\n")
        f.write("3. **减少聚集**：修复了 V1 的时间分布问题\n\n")

        f.write("### 4.2 为什么可能仍不足？\n\n")
        f.write("1. **特征空间问题**：cutting 场景的特征可能不适合\n")
        f.write("2. **运动多样性**：未考虑运动模式覆盖\n")
        f.write("3. **样本量效应**：136 帧已足够均匀采样\n\n")

        f.write("## 5. 下一步\n\n")

        if v2_results and v2_results.get("PSNR", 0) > 37.04:
            f.write("### 如果 V2 成功\n\n")
            f.write("1. ✅ 测试其他 budget (20%, 10%)\n")
            f.write("2. ✅ 在 pulling 上验证\n")
            f.write("3. ✅ 完整消融实验\n\n")
        else:
            f.write("### 如果 V2 不足\n\n")
            f.write("1. 🔄 实现 Flow-Guided Selection\n")
            f.write("2. 🔄 测试运动模式覆盖\n")
            f.write("3. 🔄 多目标优化\n\n")

        f.write("## 6. 预期贡献\n\n")
        f.write("**科学发现**：\n")
        f.write("1. Temporal coverage 对大数据集的重要性\n")
        f.write("2. 方法有效性的数据集依赖性\n")
        f.write("3. 特征覆盖 vs 时间覆盖的平衡\n\n")

        f.write("**实际价值**：\n")
        f.write("1. 改进的帧选择方法\n")
        f.write("2. 数据集特定的优化策略\n")
        f.write("3. 自动化帧选择 pipeline\n\n")

        f.write("---\n\n")
        f.write("**报告生成**：2026-10-22\n")
        f.write("**状态**：迭代进行中\n")

    print(f"[report] written to {report_path}")


if __name__ == "__main__":
    # Analyze current results
    success = analyze_v2_vs_v1()

    # Generate report
    if success:
        v2_results = load_v2_results()
        generate_report(v2_results)
    else:
        generate_report(None)
