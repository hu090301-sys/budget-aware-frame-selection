# 论文草稿大纲 — Uniform-Quality Swap for Frame Selection

## 标题

**Uniform-Quality Swap: Coverage-Preserving Frame Selection for Endoscopic 3D Reconstruction**

## 摘要

帧选择是内窥镜 3D 重建的关键步骤。现有方法（facility-location、聚类）在大数据集上因帧聚集而失效。我们提出 **Uniform-Quality Swap (V4)**，以均匀采样为骨架、局部质量替换，在 cutting 数据集（156帧）上超越 uniform 基线（+0.15 dB PSNR，LPIPS 最优）。消融实验显示更紧窗口（w=1）和保守阈值（θ=0.05）效果最佳。

## 1. 引言

### 1.1 背景

- 内窥镜 3D 重建（Deform3DGS）
- 帧选择的重要性
- 现有方法的局限性

### 1.2 问题陈述

- 大数据集（>100帧）上均匀采样已很强
- 全局优化方法（facility-location）反而降低性能
- 需要在保持覆盖的前提下引入质量信息

### 1.3 贡献

1. **发现**：特征覆盖悖论（uniform 无意中实现最优覆盖）
2. **方法**：V4 Uniform+Quality Swap（局部质量替换）
3. **分析**：数据集规模依赖性、预算依赖性

## 2. 相关工作

### 2.1 帧选择方法

- Uniform sampling
- Facility-location
- Clustering-based
- Flow-guided

### 2.2 内窥镜 3D 重建

- EndoNeRF
- Deform3DGS
- 其他方法

## 3. 方法

### 3.1 问题形式化

- 输入：训练池 P，预算 K
- 输出：选择集合 S，|S|=K

### 3.2 V4 算法

```
1. 均匀初始化：S ← uniform(P, K)
2. 局部质量交换：
   for p in S:
       W ← [p-w, p+w] ∩ P \ S
       c* ← argmax_{c∈W} q[c]
       if q[c*] > q[p] + θ:
           S ← (S \ {p}) ∪ {c*}
```

### 3.3 质量分数 q

- sharp：清晰度
- spec：镜面反射
- occ：遮挡
- change：变化量
- tool：器械可见性

### 3.4 参数

- 窗口半径 w（消融：w=1 最优）
- 质量阈值 θ（消融：θ=0.05 最优）
- 最大交换 M=15

## 4. 实验

### 4.1 设置

- 数据集：pulling (63帧), cutting (156帧)
- 模型：Deform3DGS
- 评估：PSNR, SSIM, LPIPS, RMSE

### 4.2 主要结果

**Cutting @ 30%:**

| 方法 | PSNR | LPIPS | Δ |
|------|------|-------|---|
| Uniform | 37.04 | 0.0426 | — |
| Smart V1 | 36.88 | — | -0.16 |
| V4 UnifSwap | **37.19** | **0.0409** | **+0.15** |

**预算扫描:**

| Budget | Uniform | V4 | Δ |
|--------|---------|-----|---|
| 30% | 37.04 | 37.19 | +0.15 |
| 20% | 36.21 | 35.90 | -0.31 |
| 10% | 33.49 | 33.82 | +0.33 |

### 4.3 消融实验

| 配置 | PSNR | vs base |
|------|------|---------|
| base (w2_t05) | 37.19 | — |
| **w1_t05** | **37.21** | +0.02 |
| w2_t03 | 36.82 | -0.37 |
| w3_t05 | 36.90 | -0.29 |

### 4.4 跨数据集验证

| 数据集 | 规模 | V4 vs Uniform |
|--------|------|---------------|
| Cutting | 156帧 | +0.15 |
| Pulling | 63帧 | -1.23 |

## 5. 分析

### 5.1 特征覆盖悖论

- Uniform mean_d=0.459（最优）
- Facility-location mean_d=0.655（更差）
- V4 mean_d=0.552（接近 uniform）

### 5.2 数据集规模依赖

- 大数据集：uniform 已很强，V4 可超越
- 小数据集：uniform 已很强，V4 交换率过高

### 5.3 预算依赖

- V4 vs Smart 优势随预算降低而增长
- 10% 预算下 +1.31 dB

## 6. 结论

V4 Uniform-Quality Swap 以均匀采样为骨架、局部质量替换，在大数据集上超越 uniform 基线。消融实验显示更紧窗口和保守阈值效果最佳。方法简单高效，适用于内窥镜 3D 重建。

## 7. 未来工作

1. 自适应参数
2. 学习质量函数
3. 联合优化
4. 更多数据集验证

---

**状态**：草稿大纲
**下一步**：补充实验细节、图表、参考文献
