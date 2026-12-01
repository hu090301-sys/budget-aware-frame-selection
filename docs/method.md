# Method Evolution: V1 → V5

The problem: given a training budget `K` (10–30% of frames) for endoscopic scene
reconstruction with 3D Gaussian Splatting, choose the `K` frames that maximize
reconstruction quality. Baselines: uniform sampling, random sampling, and (upper bound)
full-frame training.

Design constraints discovered during the project:

1. **Coverage and quality compete.** Pure quality ranking clusters frames; pure coverage
   objectives pick geometrically redundant frames.
2. **The budget regime matters.** Heuristics that help at 30% can hurt at 10%, and vice
   versa — every method is reported across budgets.
3. **The dataset size matters.** A design tuned on a 156-frame sequence can regress on a
   63-frame one; parameter adaptation is part of the method, not an afterthought.

---

## V1 — Quality + coverage scoring (`selectors/smart_selector.py`)

Rank frames by a combined score of image-level quality and feature-space coverage; take
top-`K`.

- **Wins:** +1.02 dB over uniform at 10% budget on `pulling`, +1.35 dB at 20%.
  The advantage grows as the budget shrinks — the clinically relevant regime.
- **Loses:** every budget on `cutting` (−0.98 / −0.68 / −0.16 dB); extrapolation views
  (−0.13 dB vs. uniform).
- **Diagnosis:** the score models neither dataset scale nor temporal/far-view coverage.

## V2 — Global coverage optimization (`selectors/smart_selector_v2.py`)

Facility-location style selection: greedily maximize coverage of the feature space.

- **Result (negative):** selections cluster; *average* feature coverage drops below
  uniform (mean feature distance 0.655 vs. 0.459), and PSNR follows (−0.16 dB).
- **Lesson (the "feature-coverage paradox"):** peak-coverage objectives are not
  average-coverage objectives. This negative result is kept because it redirected the
  design: don't optimize coverage globally — preserve it and improve locally.

## V3 — Stratified flow (`selectors/flow_guided_selector.py`)

Stratified selection guided by optical-flow magnitude, aiming at motion coverage.

- **Result:** motion coverage reaches 100% but LPIPS degrades; an intermediate variant
  sits at −0.08 dB vs. uniform on `cutting` @ 30%. Retained as a diagnostic axis
  (temporal/flow coverage is a real gap — see V5/future work), not as the final method.

## V4 — Uniform skeleton + local quality swap (recommended)

`selectors/` + `configs/default_9k.py`; full documentation in
`research-notes/reports/method_v4_documentation.md`.

Algorithm:

1. Start from a uniform skeleton of `K` frames (preserves the empirically near-optimal
   average feature coverage of uniform sampling).
2. For each selected frame, look at a local temporal window of size `w`.
3. If a candidate frame's local quality exceeds the current frame's by a threshold `θ`,
   swap it in (local replacement only — never re-organize the skeleton).

Optimal parameters from ablation (`cutting` @ 30%): **w = 1, θ = 0.05** (PSNR 37.21,
multi-seed std 0.00). Tighter windows are better (w=1 > w=2 > w=3); a moderate threshold
beats both aggressive (θ=0.03) and extreme (θ=0.10) variants.

- **Wins:** +0.15 dB over uniform with best LPIPS on `cutting` @ 30%; beats Smart V1 at
  every budget (+0.31 / +0.37 / +1.31 dB at 30/20/10%).
- **Loses:** −1.23 dB vs. uniform on the small `pulling` sequence (the swap aggressiveness
  that helps a 156-frame sequence overfits a 63-frame one).

## V5 — Adaptive parameters (documentation only)

Per-dataset adaptation of the swap window/threshold (e.g., more conservative swaps on
small sequences) to close V4's small-sequence regression while keeping its large-sequence
gain.

- Status: implemented and run on the remote workspace; full metric tables are not
  consolidated into checked-in raw files, so this repository quotes no V5 numbers.
  `selectors/fix_v5_selector.py` is a one-off syntax-fix helper for that remote script,
  **not** the V5 selector implementation. Consolidation is the first pending task
  (see `research-notes/plan/`).

## Evaluation tooling

- `scripts/compare_methods.py` — method × budget × metric comparison tables.
- `scripts/analyze_gap.py` — interpolation/extrapolation gap analysis.
- `scripts/analyze_budget_trends.py` — budget-dependence trends.
- `scripts/extract_loss_curves.py` — training-dynamics diagnostics (the tool that surfaced
  the validation collapse at ~30k iterations on subsets: the real long-budget bottleneck is
  training dynamics/early stopping, not frame selection).

## Open directions (from the project's own negative results)

1. **Temporal / feature-far coverage**: selection objectives that explicitly cover the
   extrapolation axis (current methods trade extrap quality for interp quality).
2. **Training dynamics under subsets**: early stopping / regularization as the binding
   constraint at long budgets.
3. **Joint acquisition + selection**: optimize the camera trajectory and the training
   subset together rather than selecting post-hoc.
