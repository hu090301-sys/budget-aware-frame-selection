# Budget-Aware Training-Frame Selection for Endoscopic 3D Gaussian Splatting

Data-efficient training-frame selection for endoscopic surgical scene reconstruction
(EndoNeRF benchmark, 3D Gaussian Splatting / Deform3DGS base): **which frames are worth
training on when only 10–30% of a sequence is affordable?**

This repository contains the selection methods, analysis tooling, evaluation protocol and
experiment record of an independent research project. Every number in this README is
traceable to a checked-in raw result file under `research-notes/reports/`.

## Highlights

- **Selection gains grow as the budget shrinks.** On `pulling`, a quality/coverage-based
  selector (Smart V1) beats uniform sampling by **+1.02 dB PSNR at 10% frames** and
  +1.35 dB at 20%, but only +0.20 dB at 30%
  (`research-notes/reports/lowbudget_results.json`).
- **A coverage-optimized selection can be counter-productive.** Facility-location feature
  coverage *reduces* average coverage (mean feature distance 0.655 vs. 0.459 for uniform)
  and loses −0.16 dB — the "feature-coverage paradox"
  (`research-notes/reports/iteration_final_report.md`, §5.1).
- **Uniform skeleton + local quality swaps (V4) is the robust design.** At 30% budget on
  the large `cutting` sequence it beats uniform by **+0.15 dB PSNR** and beats Smart V1 at
  every budget (+0.31 / +0.37 / +1.31 dB at 30/20/10%); multi-seed PSNR std = 0.00.
  On LPIPS the recommended `w1_t05` variant scores 0.0415 (the `w2_t05` base variant
  reaches 0.0409) — see `docs/results.md` §5 for the per-variant table
  (`research-notes/reports/method_v4_documentation.md`,
  `research-notes/reports/iteration_final_report.md`, §4).
- **Effectiveness is dataset-size dependent.** The same V4 config is −1.23 dB vs. uniform
  on the small `pulling` sequence — negative results and their analysis are part of this
  repository.
- **Honest scope.** Subset training does **not** beat full-frame training on spatially far
  views (36.83 vs. 38.85 dB); the contribution is budget-relative efficiency and a
  mechanistic account of when selection helps.

## Repository layout

```
├── selectors/           Core selection methods (V1 quality/coverage, V2
│                        facility-location + temporal repair, V3 flow-guided;
│                        V4/V5 are documented in docs/ and research-notes/)
├── scripts/             Orchestration (run_*.sh, eval_*.sh, deploy*.sh) and
│                        analysis tools (analyze_*.py, compare_methods.py, …)
├── configs/             Training/schedule configs used in experiments
├── selections/          Checked-in frame-index selections (JSON) for the
│                        uniform / random / smart methods at the tested budgets
│                        and seeds — V4/V5 selection files are not vendored
├── patches/             Patch for the Deform3DGS base framework
│                        (scene/endo_loader.py) + its generator script
├── docs/
│   ├── method.md        Method evolution V1→V5 and design rationale
│   ├── experiments.md   Datasets, splits, budgets, metrics, protocol rules
│   └── results.md       Full result tables, each citing its source file
└── research-notes/      Complete experiment record: reports/, plan/
                         (raw metric JSONs live in research-notes/reports/)
```

Excluded from this repository by design: datasets (`pulling_raw/`, `cutting/`), trained
checkpoints, rendered images, downloaded papers, and deployment logs.

### Code dependencies

- `selectors/smart_selector.py` is the base module (per-frame signals + facility-location
  greedy). `smart_selector_v2.py` and `flow_guided_selector.py` import it;
  `select_frames.py` produces the uniform/random baselines.
- `configs/*.py` are passed to Deform3DGS through `--configs`; `patches/` modifies
  `scene/endo_loader.py` of the pinned upstream framework, which is not vendored here.
- `scripts/analyze_*.py` and `scripts/compare_methods.py` read the raw metric JSONs under
  `research-notes/reports/` (some write back to a local workspace path — inspect before
  running). `scripts/run_*.sh` / `eval_*.sh` expect a configured remote workspace
  (`REMOTE_*` placeholders).

## Method in brief

Frame selection under a fixed budget `K` for 3DGS-style reconstruction training:

1. **V1 — quality/coverage scoring**: rank frames by image quality + feature coverage;
   strong at very low budgets, dataset-size sensitive.
2. **V2 — global coverage optimization** (facility location): optimizes peak coverage but
   clusters selections — average coverage *drops* below uniform. Negative result, retained
   as a design signal.
3. **V4 — uniform skeleton + local quality swap** (recommended, `w=1, θ=0.05`): start from
   uniform sampling and swap in locally higher-quality frames only when quality exceeds the
   local window by a threshold. Robust across seeds and budgets on large sequences.
4. **V5 — adaptive parameters**: per-dataset adaptation of swap aggressiveness to fix V4's
   small-sequence regression. (Full V5 tables pending consolidation into
   `research-notes/`; not quoted here.)

Details and rationale: [`docs/method.md`](docs/method.md).

## Datasets

The experiments use the public **EndoNeRF** endoscopic benchmark sequences `pulling`
(63 frames) and `cutting` (156 frames), consumed as `poses_bounds.npy`, `images/`,
`depth/`, `masks/`. **No dataset is included in this repository** — obtain it from the
official EndoNeRF / Deform3DGS release and place it under `data/` locally.

## Installation

```bash
# 1. Base reconstruction framework (pinned), with our loader patch
git clone https://github.com/jinlab-imvr/Deform3DGS.git
cd Deform3DGS && git checkout b06f0a5
git apply /path/to/this-repo/patches/deform3dgs_endo_loader.patch
pip install -r requirements.txt        # base framework dependencies (torch ≥ 1.13 etc.)

# 2. Selection + analysis tooling (this repository)
cd /path/to/this-repo
pip install -r requirements.txt
```

The base framework (Deform3DGS / 3D Gaussian Splatting) is **research-only, non-commercial**
— see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Reproducing results

```bash
# 1. Produce (or reuse) a frame selection for budget 30%, seed 0
python selectors/smart_selector.py --data-dir data/pulling --out-dir selections \
       --budgets 0.30 --seeds 0
# Ready-made uniform/random/smart selections for the tested budgets and seeds live in
# selections/; V4/V5 selection files are not included.

# 2. Train the base framework on the selected frames (see configs/ for schedules),
#    then render and score with the evaluation protocol in docs/experiments.md:
#    PSNR / SSIM / LPIPS / RMSE, interpolation and extrapolation views reported
#    separately, results written to a JSON matching research-notes/reports/*.json.

# 3. Inspect results with the analysis helpers in scripts/ (they read the JSONs in
#    research-notes/reports/; several have no CLI flags and write to a local path)
```

Evaluation protocol rules that matter (full version in
[`docs/experiments.md`](docs/experiments.md)):

- train/val/test frames are disjoint; selection never sees test frames;
- interpolation (feature-near) and extrapolation (feature-far) views are scored separately;
- all four metrics are reported — PSNR and LPIPS can disagree;
- render directories are wiped before each evaluation to avoid stale-result contamination.

## Results summary

`pulling`, Smart V1 vs. uniform (PSNR, dB, seed 0)
(`research-notes/reports/lowbudget_results.json`):

| Budget | Uniform | Smart V1 | Δ      |
| ------ | ------- | -------- | ------ |
| 10%    | 29.69   | 30.70    | +1.02  |
| 20%    | 31.89   | 33.23    | +1.35  |
| 30%    | 35.35   | 35.55    | +0.20  |

`cutting`, V4 (uniform+quality swap, w=1 θ=0.05) vs. baselines @ 30%
(`research-notes/reports/iteration_final_report.md`, §4):

| Method              | PSNR  | SSIM   | LPIPS  | RMSE  |
| ------------------- | ----- | ------ | ------ | ----- |
| Uniform 30%         | 37.04 | 0.9566 | 0.0426 | 1.639 |
| Smart V1 30%        | 36.88 | 0.9553 | 0.0421 | 1.642 |
| **V4 w1_t05 (30%)** | 37.21 | 0.9574 | 0.0415 | 1.672 |
| Full 100%           | 38.95 | 0.9683 | 0.0398 | 1.706 |

Full tables — including budget sweeps, the interp/extrap gap analysis, the ablation matrix
and the feature-coverage paradox — are in [`docs/results.md`](docs/results.md); every table
cites its raw source file.

## What does not work (kept on purpose)

- **Global coverage optimization** (facility location) clusters selections and degrades
  average coverage → worse than uniform (−0.16 dB on `cutting`).
- **Smart V1 on large sequences** is negative at every budget on `cutting` (−0.98 / −0.68 /
  −0.16 dB at 10/20/30%) despite winning on `pulling`.
- **Extrapolation views**: Smart V1 improves interpolation but *loses* to uniform on
  extrapolation (30.99 vs. 31.12 dB) — temporal/feature-far coverage is not optimized
  (`research-notes/reports/gap_analysis.json`).
- **Subset methods do not surpass full-frame training** on spatially far views.

## Evaluation rigor

An audit of this project caught a phantom metric and a pipeline contamination issue before
they entered any claim; the resulting hygiene rules (split-leak checks, updates-per-frame
accounting, wipe render dirs, trust only self-contained result keys) are documented in
[`docs/experiments.md`](docs/experiments.md) and are the reason the tables above can be
trusted.

## License & citation

Original code in this repository is released under the [MIT License](LICENSE). The base
framework and any derivative code in `patches/` remain under their upstream
research-only licenses — see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

If you build on this work, please cite the EndoNeRF benchmark and the Deform3DGS / 3D
Gaussian Splatting line of work, and this repository (see `CITATION.cff`).
