# Cutting 数据集实验分析报告（草稿）

## 1. 实验概述

**目标**：验证 facility-location 选择方法在更大数据集（cutting, 156 帧）上的有效性。

**方法对比**：
- Uniform：均匀采样
- Smart (V1)：facility-location 特征空间覆盖

**预算设置**：10%, 20%, 30% (14, 27, 41 frames from 136 train pool)

## 2. 实验矩阵

| 实验 | Budget | Frames | PSNR | SSIM | LPIPS |
|------|--------|--------|------|------|-------|
| cutting_full_b100 | 100% | 136 | 38.95 | 0.9683 | 0.0398 |
| cutting_uniform_b030 | 30% | 41 | 37.04 | 0.9566 | 0.0426 |
| cutting_smart_b030 | 30% | 41 | 36.88 | 0.9553 | 0.0421 |
| cutting_uniform_b020 | 20% | 27 | - | - | - |
| cutting_smart_b020 | 20% | 27 | - | - | - |
| cutting_uniform_b010 | 10% | 14 | - | - | - |
| cutting_smart_b010 | 10% | 14 | - | - | - |

## 3. 初步发现（30% budget）

**结果**：Smart (36.88) < Uniform (37.04)，差距 -0.16 dB

**与 pulling 对比**：
- Pulling 30%: Smart +0.20 dB
- Cutting 30%: Smart -0.16 dB

**可能原因**：
1. **数据集特性差异**：cutting 场景更复杂，特征空间覆盖可能不如均匀采样有效
2. **样本量影响**：cutting 有更多候选帧（136 vs 55），均匀采样已经足够好
3. **选择重叠低**：smart 与 uniform 仅 29% 重叠，smart 可能选择了次优帧
4. **30% budget 可能过高**：需要观察 10% 和 20% 的结果

## 4. 待观察

- [ ] 20% budget 结果（是否趋势反转）
- [ ] 10% budget 结果（低预算下 smart 是否占优）
- [ ] V2 (temporal gap repair) 效果验证

## 5. 下一步决策点

### 如果 smart 在所有 budget 都不占优：
- 方法在 cutting 上无效 → 需要调整特征提取或核函数
- 考虑 flow-guided 选择（内窥镜运动模式）

### 如果 smart 在低预算占优：
- 趋势与 pulling 一致 → 方法有效但需要在低预算使用
- 继续 V2 改进（temporal coverage）

### 如果结果混杂：
- 需要多 seed 验证
- 分析选择质量（覆盖度、多样性指标）
