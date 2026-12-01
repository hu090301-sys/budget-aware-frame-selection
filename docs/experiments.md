# Experiment Protocol

## Datasets

| Sequence  | Frames | Role in the project |
| --------- | ------ | ------------------- |
| `pulling` | 63     | small-sequence stress test (methods must not regress here) |
| `cutting` | 156    | large-sequence main test bed (cross-dataset generalization) |

Inputs per frame: camera poses (`poses_bounds.npy`), RGB `images/`, `depth/`, `masks/`
(EndoNeRF endoscopic benchmark). Data is **not** distributed in this repository.

## Splits

- Train pool / validation / test are **disjoint**; selection methods only see the train
  pool. Selection JSONs (`selections/`) record `n_train_pool`, `n_test`, `n_selected`.
- Dual test-set protocol (large-sequence experiments): an interpolation test set
  (feature-near frames) and a spatial-coverage test set (feature-far frames), each 18
  frames, both disjoint from the 120-frame training pool.
- Extrapolation experiments use a held-out contiguous frame range (e.g. indices 4–11 in
  `research-notes/reports/gap_analysis.json`).

## Budgets and seeds

- Budgets: 10% / 15% / 20% / 30% of the training pool (100% = full-frame upper bound).
- Seeds: 0–2 for every method × budget cell that is claimed stable; reported as
  mean ± std.
- Training schedule configs: `configs/default_6k.py`, `configs/default_9k.py`,
  `configs/default_9k_noreset.py` (schedule/reset variants).

## Metrics

PSNR ↑, SSIM ↑, LPIPS ↓, RMSE ↓, all four always reported:

- PSNR and LPIPS **decouple** — several variants win LPIPS/RMSE while losing PSNR
  (observed repeatedly, e.g. V2). A claim based on one metric alone is not accepted in
  this project.
- Interpolation and extrapolation (feature-near / feature-far) views are scored and
  reported **separately**; single-number averages hide the interp-extrap gap.

## Result format

Raw metric dumps are JSON files of the form:

```json
{ "<method>_<budget>_<seed>": {"SSIM": ..., "PSNR": ..., "LPIPS": ..., "RMSE": ...} }
```

e.g. `research-notes/reports/cutting_results.json`, `lowbudget_results.json`,
`gap_analysis.json`. Analysis scripts (`scripts/analyze_*.py`) consume exactly this shape.
Numbers in `README.md` / `docs/results.md` are copied from these files.

## Evaluation hygiene rules (learned the hard way)

These rules exist because audits of this project caught a **phantom metric** and a
**pipeline contamination** (a validation split rendering identical values to a spatial
split) before they entered any claim:

1. **Wipe render directories** before each evaluation (`test/ours_*` etc.); never score
   against stale renders from a previous run.
2. **Trust only self-contained result keys**: every scored key must resolve to its own
   render directory; a key whose values equal another split's values is a contamination
   alarm, not a coincidence.
3. **Split-leak check**: assert train ∩ val ∩ test = ∅ and that no selection JSON contains
   a test frame index.
4. **Updates-per-frame accounting**: before interpreting any "subset beats full" style
   result, equalize/record optimization steps per frame — subsets otherwise receive
   different training exposure.
5. **Validation-collapse monitoring**: on subsets, validation quality collapses at
   ~30k iterations while training loss keeps falling — long-budget runs need early
   stopping; loss curves are extracted with `scripts/extract_loss_curves.py`.
6. **Claim discipline**: a number that cannot be traced to a checked-in raw result file is
   not written down anywhere (including `docs/results.md` and the README).
