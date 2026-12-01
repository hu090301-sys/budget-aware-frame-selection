# Interp-Extrap Gap Analysis Report
## Based on "Mind the Gap" (arXiv:2607.01556)

**Date**: 2026-10-21  
**Protocol**: Fair matched-count interpolation-extrapolation comparison

---

## 1. Experimental Setup

### Test Splits
| Arm | Test Indices | Description |
|-----|-------------|-------------|
| **Interp** | [1, 9, 17, 25, 33, 41, 49, 57] | Standard `test_every=8`, evenly spaced |
| **Extrap** | [4, 5, 6, 7, 8, 9, 10, 11] | Contiguous block, seed=42 |

### Training Configurations
| Method | Budget | Frames | Train Pool |
|--------|--------|--------|------------|
| full | 100% | 55 | all non-test |
| uniform | 30% | 16 | evenly spaced |
| smart | 30% | 16 | facility-location |

---

## 2. Results Table

### 2.1 PSNR Comparison

| Method | Interp PSNR | Extrap PSNR | Δ (gap) | Δ% |
|--------|-------------|-------------|---------|-----|
| full | 38.36 | *pending* | *pending* | *pending* |
| uniform | 35.35 | *pending* | *pending* | *pending* |
| smart | 35.55 | *pending* | *pending* | *pending* |

### 2.2 SSIM / LPIPS

| Method | Interp SSIM | Extrap SSIM | Interp LPIPS | Extrap LPIPS |
|--------|-------------|-------------|--------------|--------------|
| full | *pending* | *pending* | *pending* | *pending* |
| uniform | *pending* | *pending* | *pending* | *pending* |
| smart | *pending* | *pending* | *pending* | *pending* |

---

## 3. Gap Analysis

### 3.1 Primary Finding
*To be filled after experiments*

**Δ = PSNR_interp − PSNR_extrap**

- Uniform gap: *pending* dB
- Smart gap: *pending* dB
- Δ (uniform − smart): *pending* dB

### 3.2 Interpretation
*To be filled*

---

## 4. Temporal Distance Analysis

### 4.1 Method
For each test frame, compute minimum temporal distance to any training frame:
```
d(t) = min_{s ∈ train} |t - s|
```

### 4.2 Pearson Correlation
*To be filled after experiments*

**Expected**: r < 0 (PSNR decreases with temporal distance)

---

## 5. Comparison with Paper Findings

| Metric | Paper (spatial) | Ours (temporal) |
|--------|-----------------|-----------------|
| Gap range | 3-12 dB | *pending* |
| Mean gap | 5.84 dB | *pending* |
| Distance-PSNR r | -0.58 | *pending* |
| Coverage benefit | +0.60 dB @ M=1 | *pending* |

---

## 6. Next Iteration Plan

*To be filled after analysis*

---

## 7. Files

- **Selections**: `selections/extrap_*.json`
- **Analysis script**: `scripts/analyze_gap.py`
- **Run script**: `scripts/run_extrap.sh`
- **Deploy script**: `scripts/deploy_extrap.sh`
