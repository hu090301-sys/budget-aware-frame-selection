# Iteration Report: Dataset Size Impact Assessment

**Date**: 2026-10-22
**Objective**: Evaluate dataset size impact on facility-location frame selection method

## 1. Executive Summary

[To be filled after experiments complete]

## 2. Dataset Size Analysis

| Dataset | Frames | Train Pool | 30% Budget | SNR Estimate |
|---------|--------|------------|------------|--------------|
| pulling | 63 | 55 | 16 | ~1.0-1.3 (MARGINAL) |
| cutting | 156 | 136 | 41 | Expected >2.0 |

**Key Insight**: pulling (63 frames) is too small to show statistically significant differences between selection methods.

## 3. Low-Budget Experiment Results (pulling)

### 3.1 Results Table

| Budget | Method | PSNR | SSIM | Δ (smart - uniform) |
|--------|--------|------|------|---------------------|
| 10% | uniform | [TBD] | [TBD] | |
| 10% | smart | [TBD] | [TBD] | [TBD] |
| 20% | uniform | [TBD] | [TBD] | |
| 20% | smart | [TBD] | [TBD] | [TBD] |
| 30% | uniform | 35.35 | [TBD] | |
| 30% | smart | 35.55 | [TBD] | +0.20 dB |

### 3.2 Budget Trend Analysis

[To be filled]

## 4. Decision Framework

### Option A: Switch to Cutting Dataset (156 frames)
**When to choose**: Smart advantage grows at lower budgets or is consistent
**Benefits**:
- 2.5× more frames → stronger statistical signals
- Larger train pool (136 vs 55) → more room for selection optimization
- Better for formal evaluation and publication

**Costs**:
- ~2.5× training time per experiment
- Need to re-run all baselines

### Option B: Iterate Method on Current Data
**When to choose**: Smart advantage is weak or inconsistent
**Improvements to consider**:
1. **Flow-guided selection**: Add optical flow magnitude to feature
2. **Temporal coverage constraint**: Ensure selected frames cover temporal range
3. **Quality weighting refinement**: Adjust quality score based on downstream performance
4. **Ensemble selection**: Combine facility-location with other strategies

## 5. Recommendation

[To be filled after experiments complete]

## 6. Next Steps

[To be filled]

## 7. Current Analysis (Pre-Experiment)

### 7.1 Gap Analysis Results (pulling, 30% budget)

| Method | Interp PSNR | Extrap PSNR | Gap | Gap Δ vs Uniform |
|--------|-------------|-------------|-----|------------------|
| full | 38.36 | 33.91 | 4.45 | +0.22 |
| uniform | 35.35 | 31.12 | 4.23 | 0.00 |
| smart | 35.55 | 30.99 | 4.56 | **+0.33** |

**Key Finding**: Smart has LARGER gap → worse temporal generalization

### 7.2 Implications

1. **Feature-space coverage ≠ temporal coverage**
   - Facility-location optimizes diversity in feature space
   - But temporal extrapolation requires temporal coverage
   - Selected frames may cluster in feature space but leave temporal gaps

2. **Dataset Size Impact**
   - pulling (63 frames): Too small, SNR ≈ 1.0-1.3
   - cutting (156 frames): 2.5× larger, expected SNR > 2.0
   - Advantage should be more pronounced on larger dataset

3. **Method Improvement Needs**
   - Add temporal coverage constraint
   - Consider flow-guided selection
   - Or multi-objective optimization

### 7.3 Predictions for Low-Budget Experiments

**If method is sound**:
- Smart advantage should GROW at lower budgets
- Expected: +0.3-0.5 dB at 10%, +0.2-0.3 dB at 20%

**If method needs work**:
- Smart advantage shrinks or disappears
- Expected: +0.0-0.1 dB at 10%, +0.1-0.2 dB at 20%

**If method is wrong**:
- Smart is worse than uniform
- Expected: Negative deltas
