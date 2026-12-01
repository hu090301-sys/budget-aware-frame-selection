# Results (all numbers traced to checked-in source files)

Conventions: PSNR/SSIM/RMSE ↑ better, LPIPS ↓ better. `pulling` = 63-frame sequence,
`cutting` = 156-frame sequence. Budgets are fractions of the training pool. Every table
names the raw source file under `research-notes/reports/`; if a number is not in this
document, it is not a claim of this repository.

## 1. Budget sweep — Smart V1 vs. uniform (`pulling`, seed 0)

Source: `research-notes/reports/lowbudget_results.json`, `research-notes/reports/final_analysis.json`

| Budget | Method   | PSNR  | SSIM   | LPIPS  | RMSE  | Δ PSNR |
| ------ | -------- | ----- | ------ | ------ | ----- | ------ |
| 10%    | Uniform  | 29.69 | 0.8920 | 0.1300 | 3.868 | —      |
| 10%    | Smart V1 | 30.70 | 0.8975 | 0.1126 | 3.766 | +1.02  |
| 20%    | Uniform  | 31.89 | 0.9126 | 0.1047 | 3.625 | —      |
| 20%    | Smart V1 | 33.23 | 0.9262 | 0.0864 | 3.414 | +1.35  |
| 30%    | Uniform  | 35.35 | —      | —      | —     | —      |
| 30%    | Smart V1 | 35.55 | —      | —      | —     | +0.20  |

**Finding (budget dependence):** selection gains are largest at the tightest budgets; at
30% the advantage nearly vanishes. (30% rows carry PSNR only in the raw dump — no other
metric is claimed.)

## 2. Budget sweep — Smart V1 vs. uniform (`cutting`, seed 0)

Source: `research-notes/reports/cutting_results.json`

| Budget | Method   | PSNR  | SSIM   | LPIPS  | RMSE  | Δ PSNR |
| ------ | -------- | ----- | ------ | ------ | ----- | ------ |
| 10%    | Uniform  | 33.49 | 0.9285 | 0.0612 | 1.823 | —      |
| 10%    | Smart V1 | 32.51 | 0.9131 | 0.0636 | 1.871 | −0.98  |
| 20%    | Uniform  | 36.21 | 0.9528 | 0.0437 | 1.725 | —      |
| 20%    | Smart V1 | 35.53 | 0.9478 | 0.0512 | 1.709 | −0.68  |
| 30%    | Uniform  | 37.04 | 0.9566 | 0.0426 | 1.639 | —      |
| 30%    | Smart V1 | 36.88 | 0.9553 | 0.0421 | 1.642 | −0.16  |
| 100%   | Full     | 38.95 | 0.9683 | 0.0398 | 1.706 | —      |

**Finding (negative result, dataset-size dependence):** the same selector that wins on the
small `pulling` sequence loses to uniform at *every* budget on the large `cutting`
sequence. This is the motivation for V4/V5.

## 3. Interpolation vs. extrapolation gap (`pulling`, 30%)

Source: `research-notes/reports/gap_analysis.json` (extrap test frames: indices 4–11)

| Method   | Interp PSNR | Extrap PSNR | Gap  |
| -------- | ----------- | ----------- | ---- |
| Full     | 38.36       | 33.91       | 4.45 |
| Uniform  | 35.35       | 31.12       | 4.23 |
| Smart V1 | 35.55       | 30.99       | **4.56** |

Extrapolation metrics (full rows, raw dump): Full 33.91 / 0.9257 / 0.0794, Uniform
31.12 / 0.9013 / 0.0964, Smart 30.99 / 0.8990 / 0.1079.

**Finding:** Smart V1 improves interpolation but loses to uniform on extrapolation
(−0.13 dB) — the selection objective does not model temporal/far-view coverage. Open
direction.

## 4. Feature-coverage paradox (`cutting` @ 30%)

Source: `research-notes/reports/iteration_final_report.md`, §5.1;
`research-notes/reports/feature_coverage_analysis.md`

| Method       | mean feature dist | PSNR  | Δ vs. uniform |
| ------------ | ----------------- | ----- | ------------- |
| Uniform      | **0.459**         | 37.04 | —             |
| V1 Facility  | 0.655             | 36.88 | −0.16         |
| V4 UnifSwap  | 0.552             | 37.19 | +0.15         |

**Finding:** optimizing coverage globally (facility location) clusters selections and
*reduces* average coverage below uniform. Uniform sampling is accidentally near-optimal on
this axis.

## 5. V4 — uniform skeleton + local quality swap (`cutting` @ 30%)

Source: `research-notes/reports/method_v4_documentation.md`,
`research-notes/reports/iteration_final_report.md`, §4

| Method              | PSNR  | SSIM   | LPIPS  | RMSE  |
| ------------------- | ----- | ------ | ------ | ----- |
| Uniform 30%         | 37.04 | 0.9566 | 0.0426 | 1.639 |
| Smart V1 30%        | 36.88 | 0.9553 | 0.0421 | 1.642 |
| **V4 w1_t05 (30%)** | **37.21** | **0.9574** | **0.0415** | 1.672 |
| Full 100%           | 38.95 | 0.9683 | 0.0398 | 1.706 |

V4 vs. Smart V1 across budgets (`cutting`): +1.31 dB @ 10%, +0.37 dB @ 20%, +0.31 dB @ 30%
— the advantage grows as the budget shrinks.

### 5.1 Parameter ablation (`cutting` @ 30%)

| Variant | PSNR  | SSIM   | LPIPS  | RMSE  | Params     |
| ------- | ----- | ------ | ------ | ----- | ---------- |
| base    | 37.19 | 0.9566 | 0.0409 | 1.650 | w=2, θ=0.05 |
| **w1_t05** | **37.21** | **0.9574** | 0.0415 | 1.672 | w=1, θ=0.05 |
| w2_t03 | 36.82 | 0.9542 | 0.0429 | 1.686 | w=2, θ=0.03 |
| w2_t10 | 36.80 | 0.9544 | 0.0435 | 1.657 | w=2, θ=0.10 |
| w3_t05 | 36.90 | 0.9551 | 0.0430 | 1.719 | w=3, θ=0.05 |

Tighter windows are better; a moderate threshold (θ=0.05) beats both aggressive and
extreme settings. LPIPS-PSNR decoupling appears across variants — always report both.

### 5.2 Multi-seed stability (w1_t05, `cutting` @ 30%)

| Seed | PSNR  | SSIM   | LPIPS  | RMSE  |
| ---- | ----- | ------ | ------ | ----- |
| 0    | 37.21 | 0.9574 | 0.0415 | 1.672 |
| 1    | 37.21 | 0.9573 | 0.0419 | 1.659 |
| 2    | 37.21 | 0.9574 | 0.0420 | 1.718 |
| Avg  | 37.21 | 0.9574 | 0.0418 | 1.683 |

PSNR std = 0.00 across seeds.

### 5.3 Cross-dataset (V4 @ 30%)

| Dataset        | Frames | V4 vs. Uniform | V4 vs. Smart V1 |
| -------------- | ------ | -------------- | -------------- |
| `cutting`      | 156    | **+0.15 dB**   | +0.31 dB       |
| `pulling`      | 63     | **−1.23 dB**   | +0.49 dB       |

The small-sequence regression motivates V5 (adaptive swap aggressiveness); V5's tables are
not consolidated into checked-in raw files yet and therefore carry no numbers here.

## 6. Dual test-set evaluation (`cutting`, train pool 120 frames)

Source: `research-notes/reports/iteration_final_report.md`, §8 (2026-10-22)

Protocol: 120-frame training pool, two disjoint 18-frame test sets — interpolation
(feature-near) and spatial coverage (feature-far); no method trains on any test frame.

**Interpolation (feature-near):**

| Method       | PSNR  | SSIM   | LPIPS  | RMSE  |
| ------------ | ----- | ------ | ------ | ----- |
| V4 w1_t05    | 38.35 | 0.9642 | 0.0398 | 1.674 |
| Uniform 30%  | **38.59** | **0.9657** | **0.0388** | **1.626** |
| Full 100%    | 39.96 | 0.9718 | 0.0369 | 1.670 |

**Spatial coverage (feature-far):**

| Method       | PSNR  | SSIM   | LPIPS  | RMSE  |
| ------------ | ----- | ------ | ------ | ----- |
| V4 w1_t05    | 36.83 | **0.9572** | 0.0418 | 2.006 |
| Uniform 30%  | 36.83 | 0.9570 | **0.0410** | **1.934** |
| Full 100%    | **38.85** | 0.9683 | 0.0395 | 1.977 |

**Generalization gap (interp − spatial):** V4 1.52 dB < Uniform 1.76 dB < Full 1.11 dB
(V4 is more robust to feature-far views than uniform, both below full-frame).

**Findings:**
1. On feature-near views uniform is slightly better than V4 (+0.24 dB);
2. On feature-far views V4 and uniform tie (36.83);
3. Full-frame training remains the ceiling on both splits — subset methods trade absolute
   quality for training efficiency; this repository does not claim otherwise.

## 7. Evaluation rigor notes

- The project's own audits caught (a) a phantom metric that would have inflated a claim,
  and (b) a pipeline contamination where a validation split rendered identical values to a
  spatial split. Both were fixed before reporting; the hygiene rules that caught them are
  in `docs/experiments.md`.
- Underfitting accounting (updates per frame, split leakage) was applied before any
  "subset ≥ full" style claim was considered; such claims are **not** made here.
