# Dataset Comparison for Frame Selection Evaluation

## Available Datasets

| Dataset | Frames | Format | Train Pool (interp) | 30% Budget | Notes |
|---------|--------|--------|---------------------|------------|-------|
| pulling | 63 | EndoNeRF | 55 | 16 | Current, too small |
| cutting | 156 | EndoNeRF | 136 | 41 | **Recommended** |
| stereomis | 201 | StereoMIS | ~176 | ~53 | Stereo, different format |
| scared | varies | SCARED | varies | varies | Multiple subsets |

## Recommendation: Cutting Dataset

### Why Cutting (156 frames)?
1. **2.5× larger than pulling** → stronger statistical signals
2. **Same EndoNeRF format** → no loader changes needed
3. **Already set up** → selections generated, script ready
4. **Good balance** → large enough for significance, small enough for reasonable training time

### Why NOT Stereomis (201 frames)?
1. **Different format** (StereoMIS vs EndoNeRF) → loader changes needed
2. **Stereo cameras** → different characteristics
3. **More complex** → may introduce confounding factors

### Why NOT SCARED?
1. **Multiple subsets** → need to choose one
2. **Different format** → loader changes needed
3. **Less standardized** → harder to compare

## Expected Improvements with Cutting

### Statistical Power
- pulling: 16 selected frames → limited power
- cutting: 41 selected frames → 2.5× more power

### Selection Optimization
- pulling: 55 candidates → limited optimization room
- cutting: 136 candidates → 2.5× more room

### Signal Detection
- pulling: SNR ≈ 1.0-1.3 (marginal)
- cutting: SNR expected > 2.0 (clear)

## Training Time Estimates

| Dataset | Frames | Time/Experiment | 7 Experiments |
|---------|--------|-----------------|---------------|
| pulling | 63 | ~30 min | ~3.5 hours |
| cutting | 156 | ~75 min | ~8.75 hours |
| stereomis | 201 | ~100 min | ~11.7 hours |

## Next Steps

1. **Complete low-budget experiments** on pulling (in progress)
2. **Analyze results** → decide dataset vs method
3. **If switching to cutting**:
   - Run 7 experiments (full, uniform/smart × 10%/20%/30%)
   - Expected time: ~8.75 hours
   - Can run overnight
4. **If iterating method**:
   - Implement flow-guided selection
   - Test on pulling first
   - Then validate on cutting
