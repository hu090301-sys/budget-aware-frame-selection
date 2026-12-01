# Preparation Status Report

**Date**: 2026-10-22 00:35
**Status**: Waiting for low-budget experiments to complete

## Completed Preparations

### 1. Dataset Setup
- ✓ pulling (63 frames): Current experiments running
- ✓ cutting (156 frames): Symlink created, selections generated
- ✓ stereomis (201 frames): Available for future use

### 2. Selection Files Generated

**pulling**:
- ✓ uniform_b010.json (6 frames)
- ✓ uniform_b020.json (11 frames)
- ✓ uniform_b030.json (16 frames)
- ✓ smart_seed0_b010.json (6 frames)
- ✓ smart_seed0_b020.json (11 frames)
- ✓ smart_seed0_b030.json (16 frames)

**cutting**:
- ✓ cutting_full_b100.json (136 frames)
- ✓ uniform_b010.json (14 frames)
- ✓ uniform_b020.json (27 frames)
- ✓ uniform_b030.json (41 frames)
- ✓ smart_seed0_b010.json (14 frames)
- ✓ smart_seed0_b020.json (27 frames)
- ✓ smart_seed0_b030.json (41 frames)

### 3. Scripts Deployed
- ✓ run_lowbudget.sh (running on remote)
- ✓ run_cutting.sh (ready for deployment)
- ✓ analyze_lowbudget.py (ready)
- ✓ make_decision.py (ready)

### 4. Analysis Documents
- ✓ decision_framework.md
- ✓ method_improvements.md
- ✓ dataset_comparison.md
- ✓ iteration_report_template.md

## Current Experiments (pulling)

| Experiment | Status | Progress |
|------------|--------|----------|
| uniform_b010 | Training | 78% (2330/3000) |
| smart_seed0_b010 | Pending | - |
| uniform_b020 | Pending | - |
| smart_seed0_b020 | Pending | - |

**Estimated completion**: ~97 minutes from now

## Next Steps (After Experiments)

1. **Run analysis script** → compute budget trend
2. **Run decision script** → data-driven recommendation
3. **Execute recommendation**:
   - If SWITCH_TO_CUTTING: Launch 7 cutting experiments (~8.75 hours)
   - If ITERATE_METHOD: Implement improvements, test on pulling
   - If REDESIGN_METHOD: Fundamental redesign needed

## Decision Framework Summary

**Switch to cutting IF**:
- Smart advantage GROWS at lower budgets
- Or smart advantage is consistent across budgets

**Iterate method IF**:
- Smart advantage shrinks at lower budgets
- Or smart is consistently worse than uniform

**Redesign IF**:
- Smart is fundamentally wrong approach
