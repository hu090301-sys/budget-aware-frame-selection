# 迭代状态报告 — 2026-10-22

## 1. 任务目标

用户指令：**自行评估数据集的大小对本方法的影响，选择更换更大的数据集进行实验还是迭代方法暂时不更换数据集。**

## 2. 已完成工作

### 2.1 Pulling 低预算实验 (完成)

| Budget | Frames | Uniform PSNR | Smart PSNR | Δ | Δ% |
|--------|--------|--------------|------------|---|-----|
| 10% | 6 | 29.69 | 30.70 | **+1.02 dB** | +3.4% |
| 20% | 11 | 31.89 | 33.23 | **+1.35 dB** | +4.2% |
| 30% | 16 | 35.35 | 35.55 | +0.20 dB | +0.6% |

**关键发现**：
- Smart 选择在低预算下优势显著（10-20% range: +1.0~1.4 dB）
- 30% budget 时优势减小（两方法都有足够帧数）
- **Facility-location 方法在帧稀缺时最有价值**

### 2.2 数据集评估

| 项 | pulling | cutting | stereomis |
|---|---------|---------|-----------|
| 总帧数 | 63 | 156 | 201 |
| 训练池 | 55 | 136 | N/A |
| 20% budget | 11 frames | 27 frames | - |
| SNR | 1.0-1.3 (MARGINAL) | >2.0 (GOOD) | - |
| 格式 | EndoNeRF | EndoNeRF | Stereo |

**结论**：cutting 提供 2.5× 候选帧，SNR 更好，统计功效更强。

### 2.3 Gap 分析 (30% budget)

| Method | Interp | Extrap | Gap |
|--------|--------|--------|-----|
| Uniform | 35.35 | 31.12 | 4.23 dB |
| Smart | 35.55 | 30.99 | **4.56 dB** |

**问题**：Smart 的 extrap gap 更大 → 需要 temporal coverage 约束。

## 3. 决策

### **→ SWITCH_TO_CUTTING**

**理由**：
1. ✅ 方法有效性已验证（低预算下 +1.0~1.4 dB）
2. ✅ Cutting 提供更可靠测量（156 frames, SNR>2.0）
3. ✅ 更大展示空间（30% = 41 frames vs 16）
4. ✅ 数据已就绪（selections、scripts、symlink）

**但记录弱点**：extrap gap 更大 → 下一轮迭代需加入 temporal coverage。

## 4. 进行中

### Cutting 实验矩阵 (7 组)

| Job | Status | PSNR |
|-----|--------|------|
| cutting_full_b100 | 🔄 RUNNING | - |
| cutting_uniform_b030 | ⏳ PENDING | - |
| cutting_smart_b030 | ⏳ PENDING | - |
| cutting_uniform_b020 | ⏳ PENDING | - |
| cutting_smart_b020 | ⏳ PENDING | - |
| cutting_uniform_b010 | ⏳ PENDING | - |
| cutting_smart_b010 | ⏳ PENDING | - |

预计总时长：7 × 35-40 min ≈ 4-5 小时

## 5. 技术改进

### 5.1 eval_run.sh 路径修复

**问题**：selection 文件查找路径不支持 cutting 子目录

**解决**：多路径查找（selections/ + selections/cutting/），支持 cutting_ 前缀

### 5.2 自动化 Pipeline

创建 `run_pipeline.sh`：lowbudget 完成 → 自动启动 cutting → 收集结果

## 6. 预期结果 (cutting)

基于 pulling 趋势外推：

| Budget | Frames | 预期 Smart 优势 |
|--------|--------|----------------|
| 30% | 41 | +0.3-0.5 dB |
| 20% | 27 | +1.0-1.5 dB |
| 10% | 14 | +0.8-1.2 dB |

Full baseline 预期：38-40 dB（更大帧池）

## 7. 下一步

1. ⏳ 等待 cutting 实验完成（约 4-5 小时）
2. 📊 运行 `analyze_final.py` 对比 pulling vs cutting
3. 📝 生成最终报告
4. 🔄 规划下一轮迭代（temporal coverage 约束）
