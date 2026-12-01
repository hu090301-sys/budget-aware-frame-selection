# Method Improvement Options

## Current Issue
Facility-location optimizes **feature-space coverage** but NOT **temporal coverage**.
Result: Smart has +0.33 dB LARGER interp-extrap gap → worse temporal generalization.

## Improvement Options

### Option 1: Temporal Coverage Constraint
**Idea**: Ensure selected frames cover temporal range evenly
**Implementation**:
- Add penalty for large temporal gaps in selection
- Or enforce minimum temporal density in each segment
**Complexity**: Low | **Impact**: Medium
**Expected**: Reduce gap by 0.2-0.4 dB

### Option 2: Flow-Guided Selection
**Idea**: Use optical flow magnitude to identify deformation states
**Implementation**:
- Compute optical flow between consecutive frames
- Add flow magnitude to feature vector
- Prioritize frames with unique deformation patterns
**Complexity**: Medium | **Impact**: High
**Expected**: Improve both interp and extrap

### Option 3: Multi-Objective Optimization
**Idea**: Combine feature-space coverage with temporal coverage
**Implementation**:
- F(S) = α · F_feature(S) + β · F_temporal(S)
- Tune α, β on validation set
**Complexity**: Medium | **Impact**: High
**Expected**: Balanced improvement

### Option 4: Quality Weighting Refinement
**Idea**: Adjust quality score based on downstream performance
**Implementation**:
- Learn weights from validation set
- Or use reinforcement learning
**Complexity**: High | **Impact**: Medium
**Expected**: Marginal improvement

### Option 5: Ensemble Selection
**Idea**: Combine multiple selection strategies
**Implementation**:
- Run facility-location + temporal diversity
- Merge selections
**Complexity**: Low | **Impact**: Medium
**Expected**: Robust improvement

## Recommendation

### If Low-Budget Results Show Promise:
**Switch to cutting first**, then implement improvements:
1. Flow-guided selection (Option 2)
2. Multi-objective optimization (Option 3)

### If Low-Budget Results Are Weak:
**Iterate method first**, then validate on cutting:
1. Temporal coverage constraint (Option 1)
2. Flow-guided selection (Option 2)

## Implementation Priority

1. **Temporal coverage constraint** (easiest, immediate impact)
2. **Flow-guided selection** (highest impact)
3. **Multi-objective optimization** (balanced)
4. **Ensemble selection** (robust)
5. **Quality weighting refinement** (marginal)
