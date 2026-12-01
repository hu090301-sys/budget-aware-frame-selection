# Next Iteration Plan（基于实际实验结果）

## 背景（已验证）

| Method | Interp | Extrap | Δ (gap) |
|--------|--------|--------|---------|
| full (100%) | 38.36 | 33.91 | 4.45 dB |
| uniform (30%) | 35.35 | 31.12 | **4.23 dB** |
| smart (30%) | 35.55 | 30.99 | **4.56 dB** |

**关键发现**：Smart 的 gap 比 uniform 大 0.34 dB，外推鲁棒性更差。

**机制**：Smart 优化特征空间覆盖，但未优化时间覆盖。测试块 [4-11] 边界处，uniform 恰好有帧（index 3, 15），smart 最近帧为 0 和 12。

---

## 迭代方向 B：低预算压测（20% / 10%）+ 覆盖率-PSNR 响应曲线

### 动机
- 30% budget 下 smart 仅比 uniform 好 0.2 dB（interp）
- 论文 Table 7：coverage 优势在 M=1 时最大（+0.60 dB），M=8 衰减到 +0.24
- 极低预算下，选帧方法差异会被放大

### 方法
1. 20% (11 帧) 和 10% (6 帧) 预算下跑 uniform/random/smart
2. 两臂（interp + extrap）各跑一遍
3. 绘制「预算-PSNR 响应曲线」：
   - X 轴：budget % (10 / 20 / 30 / 100)
   - Y 轴：PSNR
   - 三条线：uniform / random / smart
   - 两组线：interp（实线）+ extrap（虚线）

### 预期
- 10% budget 下 smart vs uniform 差距可能拉大到 1+ dB
- 验证 facility-location 在帧数极度稀缺时的核心价值

**优先级**：★★★★（第一轮）

---

## 迭代方向 A：光流/深度先验引导选帧（Flow-Guided Facility Location）

### 动机
- 当前 φ 是静态多模态快照，缺失动态形变信息
- 论文 §6 指出 coverage 应覆盖**形变空间**而非外观空间
- **本次实验已证明**：特征空间覆盖 ≠ 时间覆盖

### 方法
1. 计算稠密光流（RAFT/Farneback）
2. 在 φ 中加入光流特征：
   - `flow_mag`: 光流幅值均值（形变剧烈程度）
   - `flow_dir_hist`: 光流方向直方图 8-bin（形变模式）
   - `flow_div`: 光流散度（组织拉伸/压缩）
3. 重新标定 SIGMA_FEAT（自动中位数距离）
4. 对比：static-φ smart vs flow-φ smart，interp + extrap 两臂

### 预期
- 光流特征使 facility-location 覆盖「形变模式空间」
- 在 extrap 臂（时间块 [4-11]）提升更明显

**优先级**：★★★★★（第二轮）

---

## 执行顺序

**B → A**

- B 先跑（成本低、见效快），快速判断选帧方法在极限条件下的价值
- A 再跑（基于 B 的结论），决定是否值得引入光流

---

## 与论文的对照

| 论文发现 | 本项目验证 | 结论 |
|----------|-----------|------|
| gap 3–12 dB | 4.23–4.56 dB | ✅ 一致 |
| coverage > regularization | smart gap > uniform gap | ❌ 不一致 |
| coverage 在 M=1 最大 | 待测 | ⏳ |
| r = −0.58 (距离-PSNR) | 待测 | ⏳ |

**核心洞察**：对 FDM 形变场，**时间连续性 > 特征空间覆盖**。论文的 coverage-guided 方法需要适配到时间轴。
