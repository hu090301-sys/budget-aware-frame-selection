# Decision Framework: Dataset Switch vs Method Iteration

## Current Evidence (pulling, 63 frames)

### Interpolation Results
- Smart: 35.55 dB (+0.20 vs uniform)
- Uniform: 35.35 dB
- **SNR ≈ 1.0-1.3** → MARGINAL, may not be statistically significant

### Extrapolation Results (temporal block holdout)
- Smart: 30.99 dB (-0.13 vs uniform)
- Uniform: 31.12 dB
- **Smart is WORSE at temporal generalization**

### Gap Analysis
- Smart gap: 4.56 dB (LARGER = worse)
- Uniform gap: 4.23 dB
- **Smart has +0.33 dB larger gap** → feature-space coverage ≠ temporal coverage

## Decision Criteria

### Switch to Cutting (156 frames) IF:
1. ✓ Smart advantage GROWS at lower budgets (10%, 20%)
2. ✓ Smart advantage is consistent across budgets
3. ✓ Method shows clear signal despite low SNR

**Rationale**: Larger dataset amplifies true advantages; current results limited by small sample size

### Iterate Method on Current Data IF:
1. ✗ Smart advantage shrinks or disappears at lower budgets
2. ✗ Smart is consistently worse than uniform
3. ✗ Gap analysis shows fundamental method flaw

**Rationale**: Method needs fixing before scaling; larger dataset won't fix core issues

## Low-Budget Predictions

### Scenario A: Method is Sound
- Smart advantage should GROW at lower budgets (more critical selection)
- Expected: +0.3-0.5 dB at 10%, +0.2-0.3 dB at 20%
- **Decision**: Switch to cutting for formal evaluation

### Scenario B: Method Needs Work
- Smart advantage shrinks or disappears at lower budgets
- Expected: +0.0-0.1 dB at 10%, +0.1-0.2 dB at 20%
- **Decision**: Iterate method (flow-guided, temporal coverage)

### Scenario C: Method is Wrong
- Smart is worse than uniform at lower budgets
- Expected: Negative deltas
- **Decision**: Fundamental redesign needed

## Method Improvement Options (if needed)

### 1. Temporal Coverage Constraint
- Ensure selected frames cover temporal range evenly
- Add penalty for large temporal gaps
- **Complexity**: Low | **Impact**: Medium

### 2. Flow-Guided Selection
- Use optical flow magnitude to identify deformation states
- Prioritize frames with unique deformation patterns
- **Complexity**: Medium | **Impact**: High

### 3. Quality Weighting Refinement
- Adjust quality score based on downstream performance
- Learn weights from validation set
- **Complexity**: Medium | **Impact**: Medium

### 4. Ensemble Selection
- Combine facility-location with temporal diversity
- Multi-objective optimization
- **Complexity**: High | **Impact**: High

## Recommendation Logic

```
IF low_budget_advantage_grows:
    SWITCH_TO_CUTTING
ELIF low_budget_advantage_consistent:
    SWITCH_TO_CUTTING (with method improvements planned)
ELIF low_budget_advantage_shrinks:
    ITERATE_METHOD (flow-guided or temporal coverage)
ELSE:
    REDESIGN_METHOD
```
