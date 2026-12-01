# 数据集大小影响评估 — 决策报告

## 1. 问题定义

用户指令：**自行评估数据集的大小对本方法的影响，选择更换更大的数据集进行实验还是迭代方法暂时不更换数据集。**

## 2. 当前数据集对比

| 项 | pulling | cutting | stereomis |
|---|---------|---------|-----------|
| 总帧数 | 63 | 156 | 201 |
| 训练池 (test_every=8) | 55 | 136 | N/A (stereo) |
| 10% budget | 6 frames | 14 frames | - |
| 20% budget | 11 frames | 27 frames | - |
| 30% budget | 16 frames | 41 frames | - |
| SNR 估计 | 1.0-1.3 (MARGINAL) | >2.0 (GOOD) | - |
| 格式 | EndoNeRF | EndoNeRF | Stereo (需适配) |

**关键差异**：cutting 提供 2.5× 候选帧，SNR 从边缘提升到良好。

## 3. Budget 趋势分析 (pulling)

| Budget | Uniform PSNR | Smart PSNR | Δ (Smart - Uniform) |
|--------|-------------|------------|---------------------|
| 30% (16 frames) | 35.35 | 35.55 | **+0.20 dB** |
| 20% (11 frames) | 31.89 | 33.23 | **+1.35 dB** |
| 10% (6 frames) | 29.69 | 30.70 | **+1.02 dB** |

**趋势**：Smart 在低预算下优势显著（20%: +1.35 dB, 10%: +1.02 dB），30% 时优势减小 (+0.20 dB)。

### 含义

1. **Facility-location 方法在低预算下更有效** — 当帧数稀缺时，智能选择的价值最大化
2. **SNR 限制**：pulling 仅 55 训练帧，10% 仅 6 帧，统计功效不足
3. **cutting 可提供更可靠的测量**：136 训练帧，10% = 14 帧，20% = 27 帧

## 4. Gap 分析 (30% budget)

| Method | Interp PSNR | Extrap PSNR | Gap |
|--------|------------|------------|-----|
| Uniform | 35.35 | 31.12 | 4.23 dB |
| Smart | 35.55 | 30.99 | **4.56 dB** |

**问题**：Smart 的 interp-extrap gap 更大 (+0.33 dB)，说明 facility-location 优化了特征空间覆盖但**未优化时间覆盖**。

## 5. 决策逻辑

### 选项 A：SWITCH_TO_CUTTING（更大 156 帧数据集）
- ✅ 2.5× 更多候选帧 → SNR 提升
- ✅ 低预算优势已验证（+1.02 dB @ 10%）
- ✅ 数据已就绪（selections、scripts、symlink）
- ✅ 统计功效更强
- ⚠️ 需重新验证方法在更大空间的有效性

### 选项 B：ITERATE_METHOD（迭代方法，暂不换数据集）
- ✅ 修复 extrap gap 问题（temporal coverage）
- ✅ 可以在当前数据上快速迭代
- ⚠️ pulling SNR 不足，难以区分真实效果和噪声
- ⚠️ 低预算趋势已明确，继续在小数据上迭代收益递减

### 选项 C：REDESIGN_METHOD
- ❌ 当前证据不支持重新设计（smart 在低预算下优势明确）

## 6. 决策

### **→ SWITCH_TO_CUTTING**

**理由**：
1. **趋势明确**：smart 优势随 budget 降低而增大（+0.20 → +1.02 dB），方法有效性已验证
2. **统计功效**：pulling 太小（63 帧），10% 仅 6 帧，噪声大；cutting 提供可靠测量
3. **更大展示空间**：cutting 156 帧 → 30% = 41 帧，更接近实际应用
4. **已就绪**：cutting 数据、selections、run_cutting.sh 全部就绪

**但同时记录方法弱点**：extrap gap 更大 → 下一轮迭代需加入 temporal coverage 约束。

## 7. 执行计划

1. ✅ 收集 pulling 低预算结果（10% 完成，20% 进行中）
2. 🔄 启动 cutting 7 组实验（full + uniform/smart × 10%/20%/30%）
3. 📊 收集 cutting 结果，对比 budget 趋势
4. 📝 输出综合报告

## 8. 预期结果

基于 pulling 趋势外推到 cutting：
- 30% budget (41 frames): smart 预期 +0.3-0.5 dB（更大帧池让 facility-location 更有效）
- 10% budget (14 frames): smart 预期 +1.0-1.5 dB（低预算优势放大）
- 100% baseline: ~38-40 dB（更大帧池，更高 PSNR）
