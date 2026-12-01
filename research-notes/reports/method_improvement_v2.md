# 方法改进方案 V2 — Temporal Coverage Constraint

## 1. 问题回顾

**当前方法** (Facility-Location V1)：
```
F(S) = Σ_i w_i · max_s ((1-ρ) + ρq_s) · K(i,s)
```

**问题**：优化特征空间覆盖，但未优化时间覆盖 → extrap gap 更大

## 2. 改进方案

### 2.1 方案 A：Temporal Spacing Constraint（简单）

在 greedy 选择中加入最小时间间隔约束：

```python
def select_with_spacing(candidates, budget, min_spacing=2):
    selected = []
    for c in greedy_select(candidates, budget):
        if all(abs(c.idx - s.idx) >= min_spacing for s in selected):
            selected.append(c)
        if len(selected) == budget:
            break
    return selected
```

**优点**：实现简单，保证均匀时间覆盖
**缺点**：可能排斥有价值的密集特征帧

### 2.2 方案 B：Temporal Diversity Term（推荐）

修改目标函数，加入时间多样性项：

```
F'(S) = F(S) + λ · TemporalDiversity(S)

TemporalDiversity(S) = Σ_{t in timeline} min_{s in S} |t - s.time|
```

**优点**：软约束，平衡特征和时间覆盖
**缺点**：需要调 λ

### 2.3 方案 C：Flow-Guided Selection（高影响）

使用光流估计运动模式，确保运动多样性：

```python
def compute_flow_diversity(selected, flow_maps):
    # 选中帧的光流模式应该覆盖所有运动模式
    patterns = cluster(flow_maps[selected])
    return len(patterns) / total_patterns
```

**优点**：直接针对动态场景（内窥镜关键）
**缺点**：需要光流估计，计算成本高

### 2.4 方案 D：Multi-Objective Optimization

使用 Pareto 优化同时优化：
1. 特征空间覆盖（facility-location）
2. 时间覆盖（temporal spacing）
3. 运动覆盖（flow diversity）

**优点**：全面
**缺点**：复杂度高

## 3. 推荐方案

**Phase 1**: 方案 B（Temporal Diversity Term）
- 实现简单，直接解决问题
- 保留 facility-location 优势
- 可调参数 λ

**Phase 2**: 方案 C（Flow-Guided）
- 针对内窥镜动态场景
- 可能显著提升 extrap 性能

## 4. 实现计划

### 4.1 修改 smart_selector.py

```python
def objective_with_temporal(S, features, times, quality, kernel, lambda_temp=0.3):
    # 原 facility-location 项
    fl_term = facility_location(S, features, quality, kernel)

    # 时间覆盖项：负的最小距离和（鼓励均匀覆盖）
    temporal_term = 0
    for t in timeline:
        min_dist = min(abs(t - s.time) for s in S)
        temporal_term -= min_dist

    return fl_term + lambda_temp * temporal_term
```

### 4.2 调参策略

- λ_temp ∈ [0.1, 0.5]
- 在 pulling 数据上验证
- 目标：减小 extrap gap，保持 interp 性能

## 5. 验证指标

| 指标 | 目标 |
|------|------|
| Interp PSNR | ≥ 当前（35.55 @ 30%） |
| Extrap PSNR | ≥ 31.5（当前 30.99） |
| Gap | ≤ 4.2（当前 4.56） |
| Low-budget Δ | ≥ +1.0 dB（保持） |

## 6. 与 Cutting 实验结合

- 先用 cutting 验证 V1 方法在大数据集的表现
- 同时实现 V2（temporal coverage）
- 对比 V1 vs V2 on cutting
