# Cutting 数据集实验中期分析

## 1. 已完成结果

| 实验 | Budget | Frames | PSNR | SSIM | LPIPS |
|------|--------|--------|------|------|-------|
| cutting_full_b100 | 100% | 136 | **38.95** | 0.9683 | 0.0398 |
| cutting_uniform_b030 | 30% | 41 | 37.04 | 0.9566 | 0.0426 |
| cutting_smart_b030 | 30% | 41 | 36.88 | 0.9553 | 0.0421 |
| cutting_smart_b020 | 20% | 27 | 35.53 | 0.9478 | 0.0512 |

**待完成**：
- cutting_uniform_b020 (评估失败，需重试)
- cutting_uniform_b010 (训练中)
- cutting_smart_b010 (待运行)

## 2. 初步发现

### 2.1 30% Budget 对比

| 方法 | PSNR | Δ |
|------|------|---|
| Uniform | 37.04 | - |
| Smart | 36.88 | **-0.16 dB** |

**结论**：Smart < Uniform @ 30% cutting

### 2.2 与 Pulling 数据集对比

| Dataset | 30% Budget Δ |
|---------|--------------|
| Pulling (63 帧) | +0.20 dB |
| Cutting (156 帧) | -0.16 dB |

**发现**：方法效果具有数据集依赖性

### 2.3 可能原因

1. **样本量效应**：cutting 有更多候选帧，均匀采样已足够好
2. **场景复杂度**：cutting 场景更复杂，特征空间覆盖可能不如均匀采样
3. **选择重叠低**：smart 与 uniform 仅 29% 重叠，smart 可能选择了次优帧
4. **30% budget 过高**：需要观察低预算结果

## 3. 待验证假设

### 假设 A：Smart 在低预算占优
- 如果 20% 和 10% 显示 smart > uniform，则趋势与 pulling 一致
- 方法在帧稀缺时更有价值

### 假设 B：方法在 cutting 上无效
- 如果所有 budget 都是 smart < uniform，则需要调整方法
- 考虑 flow-guided 选择或修改特征提取

### 假设 C：结果混杂
- 需要多 seed 验证
- 分析选择质量指标（覆盖度、多样性）

## 4. 下一步

1. ⏳ 等待 uniform_b010 和 smart_b010 完成
2. 🔄 重试 uniform_b020 评估
3. 📊 完成完整对比分析
4. 📝 生成最终报告和决策建议

## 5. V2 选择器准备

已生成 V2 选择（temporal gap repair）：
- 30% budget: max_gap 11→6 (↓45%)
- 20% budget: max_gap 11→8 (↓27%)
- 10% budget: max_gap 15→8 (↓47%)

**待验证**：V2 是否能改善 extrap 性能
