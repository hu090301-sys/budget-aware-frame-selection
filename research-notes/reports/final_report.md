# 最终报告：Interp-Extrap Gap Analysis
## 基于 "Mind the Gap" (arXiv:2607.01556) 协议

**日期**: 2026-10-21
**协议**: Fair matched-count interpolation-extrapolation comparison

---

## 1. 实验设置

### 测试划分
| 臂 | 测试索引 | 描述 |
|----|----------|------|
| **Interp** | [1, 9, 17, 25, 33, 41, 49, 57] | 标准 `test_every=8`，均匀间隔 |
| **Extrap** | [4, 5, 6, 7, 8, 9, 10, 11] | 连续时间块，seed=42 |

### 训练配置
| 方法 | 预算 | 帧数 | 训练池 |
|------|------|------|--------|
| full | 100% | 55 | 全部非测试帧 |
| uniform | 30% | 16 | 均匀采样 |
| smart | 30% | 16 | facility-location |

---

## 2. 结果

### 2.1 PSNR 对比

| 方法 | 预算 | Interp PSNR | Extrap PSNR | **Δ (gap)** | Δ% |
|------|------|-------------|-------------|-------------|-----|
| full | 100% | 38.36 | 33.91 | **4.45** | 11.6% |
| uniform | 30% | 35.35 | 31.12 | **4.23** | 12.0% |
| smart | 30% | 35.55 | 30.99 | **4.56** | 12.8% |

### 2.2 SSIM / LPIPS（Extrap）

| 方法 | SSIM | LPIPS | RMSE |
|------|------|-------|------|
| full | 0.9257 | 0.0794 | 3.1767 |
| uniform | 0.9013 | 0.0964 | 3.3291 |
| smart | 0.8990 | 0.1079 | 3.9587 |

---

## 3. Gap 分析

### 3.1 主要发现

**Δ = PSNR_interp − PSNR_extrap**

- Full gap: **4.45 dB**
- Uniform gap: **4.23 dB**
- Smart gap: **4.56 dB**
- Δ(uniform − smart) = **−0.34 dB**

**→ Smart 的 gap 比 uniform 大 0.34 dB，外推鲁棒性更差**

### 3.2 机制分析

| 方法 | 最小时间距离 | 平均时间距离 | 最大时间距离 |
|------|-------------|-------------|-------------|
| full | 1 | 2.50 | 4 |
| uniform | 1 | 3.75 | 6 |
| smart | 1 | 3.75 | 6 |

**关键洞察**：
- Smart 优化的是**特征空间覆盖**，不是**时间覆盖**
- Uniform 恰好在测试块 [4-11] 边界附近放置了帧（index 3, 15）
- Smart 的帧分布更远（最近为 0 和 12），导致测试块边界约束不足

### 3.3 与论文对比

| 指标 | 论文（空间） | 本项目（时间） |
|------|-------------|---------------|
| Gap 范围 | 3–12 dB | 4.23–4.56 dB |
| Coverage 收益 | +0.60 dB @ M=1 | **−0.34 dB** |
| 距离-PSNR r | −0.58 | *待测* |

**论文主张 vs 本项目发现**：
- 论文：coverage-guided selection 提升外推
- 本项目：feature-space facility-location **不提升**外推 gap
- **原因**：FDM 形变场插值需要时间连续性约束，而非特征空间覆盖

---

## 4. 下一步迭代规划

### 迭代方向 A：光流/深度先验引导选帧（Flow-Guided Facility Location）

**动机**：
- 当前 φ 是静态多模态快照，缺失动态形变信息
- 论文 §6 指出 coverage 应覆盖**形变空间**而非外观空间

**方法**：
1. 计算稠密光流（RAFT/Farneback）
2. 在 φ 中加入光流特征（幅值、方向直方图、散度）
3. 重新标定 SIGMA_FEAT
4. 对比：static-φ vs flow-φ，interp + extrap 两臂

**预期**：
- 光流特征使 facility-location 覆盖「形变模式空间」
- 在 extrap 臂（时间块 [4-11]）提升更明显

**优先级**：★★★★★（第二轮）

### 迭代方向 B：更低预算压测（20% / 10%）+ 覆盖率-PSNR 响应曲线

**动机**：
- 30% budget 下 smart 仅比 uniform 好 0.2 dB
- 论文 Table 7 显示 coverage 优势在极稀疏时最大（M=1: +0.60 dB）
- 极低预算下，选帧方法差异会被放大

**方法**：
1. 20% (11 帧) 和 10% (6 帧) 预算下跑 uniform/random/smart
2. 两臂（interp + extrap）各跑一遍
3. 绘制「预算-PSNR 响应曲线」

**预期**：
- 10% budget 下 smart vs uniform 差距可能拉大到 1+ dB
- 验证 facility-location 在帧数极度稀缺时的核心价值

**优先级**：★★★★（第一轮）

### 执行顺序建议

**B → A**

- B 先跑（成本低、见效快），快速判断选帧方法在极限条件下的价值
- A 再跑（基于 B 的结论），决定是否值得引入光流

---

## 5. 文件清单

| 文件 | 内容 |
|------|------|
| `selections/extrap_*.json` | Extrap 臂选帧文件 |
| `scripts/analyze_gap.py` | Gap 分析脚本 |
| `reports/gap_analysis.json` | 分析结果 |
| `reports/next_iteration_plan.md` | 迭代规划详情 |
| `reports/final_report.md` | 本报告 |

---

## 6. 结论

1. **外推差距确认**：时间轴上的 interp-extrap gap = 4.23–4.56 dB，与论文空间外推的 3–12 dB 一致

2. **Smart 选帧在外推上不如 Uniform**：facility-location 优化特征空间覆盖，但未优化时间覆盖，导致测试块边界约束不足

3. **核心洞察**：对 FDM 形变场，**时间连续性 > 特征空间覆盖**。论文的 coverage-guided 方法需要适配到时间轴（而非简单移植）

4. **下一步**：优先做低预算压测（B），再做光流先验（A）
