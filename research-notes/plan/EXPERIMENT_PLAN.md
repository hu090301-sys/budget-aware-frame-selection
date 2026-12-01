# Experiment Plan — Necessary Frames（必要帧）

**Problem**: 内窥镜动态场景重建中，训练帧高度冗余；多少帧是「必要的」，能否不看测试真值自动停止？
**Method Thesis**: 质量加权覆盖的次模选帧 + 基于重建饱和度的序贯停止判据，自动找到 N_min，以 30% 帧 ≈ 充分训练质量的 98%、1/10 训练成本完成重建。
**Date**: 2026-11-10
**状态**: Round A（等预算判决批次）已获用户批准；后续两轮自主迭代。

## Claim Map

| Claim | Why It Matters | Minimum Convincing Evidence | Linked Blocks |
|-------|-----------------|-----------------------------|---------------|
| **C1（主）** 必要帧充分性：选帧子集以 30% 帧 + 1/10 训练预算达到全帧充分训练质量的 ≥97%，且停止判据自动落在预算-质量曲线拐点 | 核心科学问题"多少帧够"，替代工程性卖点 | 等预算三方对比（Full/V5/Uniform @3k/30k）+ 自动 N_min 与拐点吻合 | B1, B2, B4 |
| **C2（辅）** 空间一致性：等预算下选帧子集的 interp→spatial gap 小于均匀采样（2.61 vs 8.45 @3k） | 解释为什么"必要帧"不只是省数据还更稳 | 等预算 gap 对比 + 多 seed | B1, B4 |
| **反命题 A**（排除）"子集胜全帧"只是训练预算混杂 | 我们自己踩过的坑，审稿人必查 | 30k 判决已排除 +0.94dB 假象（Full@30k 反超）；论文写入等预算协议 | B1（已部分完成） |
| **反命题 B**（排除）"任意 30% 帧都行" | 否则选帧方法无意义 | Uniform/Random@30% 对照 | B1 |
| **反命题 C**（排除）"V5 增益只来自质量项" | 换掉"启发式拼接"批评 | 质量/覆盖/新颖度三项消融 | B2 |

## Paper Storyline

- **Main paper must prove**: C1（必要帧 + 自动停止）为主标题概念；B1 主表 + B2 停止判据验证 + B4 预算曲线
- **Appendix can support**: 多 seed、超参敏感性、LPIPS-PSNR 解耦分析、失败案例
- **Experiments intentionally cut**: LLM/VLM 成分（本方法刻意非 frontier，跳过 frontier 块）；k-center/关键帧之外的更多基线家族（3 个家族封顶）

## Experiment Blocks

### Block 1: 等预算主表（Main anchor）
- **Claim tested**: C1 + C2 + 反命题 A/B
- **Why this block exists**: 判决后唯一能支撑"必要帧"的证据形态是等预算三方对比
- **Dataset / split / task**: StereoMIS + Cutting（Pulling 抽查），dual test（interp/spatial）
- **Compared systems**: Full(100%) / V5(30%) / Uniform(30%) × {3k, 30k}
- **Metrics**: decisive = spatial PSNR、gap、N_min 效率（质量/训练成本）；secondary = interp PSNR、SSIM、LPIPS、RMSE
- **Setup details**: Deform3DGS、default.py @3k 与 default_long.py @30k、updates/frame 对齐标注、seed=6666
- **Success criterion**: V5@30k ≥ 97% Full@30k spatial 且训练成本 ≤1/3；V5@30k > Uniform@30k
- **Failure interpretation**: 若 V5@30k < Uniform@30k → C2 崩，C1 退化为纯效率故事；若 V5@30k ≪ 97% → 必要帧命题降级为"30% 不够"，需重定预算档
- **Table / figure target**: 主表（Table 1）+ 预算-质量曲线（Figure 2）
- **Priority**: MUST-RUN

### Block 2: 停止判据验证（Novelty isolation）
- **Claim tested**: C1 的"自动 N_min"部分 + 反命题 C
- **Why this block exists**: 停止判据是方法新颖性的核心，必须独立验证
- **Dataset / split / task**: 3 数据集；池内验证帧（不碰测试）
- **Compared systems**: V5-静态阈值 vs V5-序贯停止（v6）vs 质量-only vs 覆盖-only vs 新颖度-only
- **Metrics**: 自动 N_min 与人工拐点的偏差、各消融 PSNR
- **Success criterion**: 自动 N_min 落在人工拐点 ±10% 帧数内；三项各有贡献
- **Failure interpretation**: 停止判据偏差大 → 阈值校准问题（可修）；单项消融无差异 → 方法简化为单信号（更简洁也是结果）
- **Table / figure target**: Table 2（消融）+ Figure 3（停止点示意）
- **Priority**: MUST-RUN（迭代第 2 轮）

### Block 3: 简洁性检查（Simplicity check）
- **Claim tested**: 方法复杂度是必要的
- **Compared systems**: V5-贪心 vs 完整 facility-location 优化器（更强但笨重）
- **Success criterion**: 贪心与完整优化器质量相当（差 <0.2dB）→ 用贪心正确
- **Failure interpretation**: 优化器显著更强 → 理论保证部分要如实引用 (1-1/e) 缺口
- **Priority**: NICE-TO-HAVE（附录）

### Block 4: 收敛轨迹与失败分析
- **Claim tested**: 反命题 A 的预算曲线证据
- **Setup**: stereomis_full_long30k 的 6k/10k/15k/20k/25k checkpoint 评测 spatial（已存 checkpoint，零训练成本）
- **Success criterion**: Full 收敛曲线单调逼近 V5@30k，证明 3k 结论是预算截断效应
- **Priority**: MUST-RUN（零成本）

## Run Order and Milestones

| Milestone | Goal | Runs | Decision Gate | Cost | Risk |
|-----------|------|------|---------------|------|------|
| **M1 = Round A**（本轮） | 等预算判决补全 | A1: stereomis_v5_long30k；A1b: stereomis_uniform_long30k；A2: Full 6k~25k 轨迹；A3: cutting 30k 双方法评测 | V5@30k ≥97% Full@30k → C1 成立 | ~2 GPU·h 训练 + 9 评测 | GPU 显存紧张（OOM 重试包装已验证） |
| M2 = 迭代 2 | 停止判据 v6 + 消融 | 序贯停止实现 + B2 消融 5 组 | 自动 N_min 在拐点 ±10% | ~3 GPU·h | 验证帧泄漏风险（严格池内） |
| M3 = 迭代 3 | 基线与规模 | Random/K-center/多样性基线 + 第 4-5 数据集 + 深度 RMSE | 主表补全 | ~5 GPU·h | 新数据集管线 |

## Compute and Data Budget
- Total estimated GPU-hours: ~10（M1-M3）
- 数据：现有 3 数据集 + StereoMIS 其他段（仅原始数据，守数据边界）
- Biggest bottleneck: 共享 GPU 显存（OOM 重试包装兜底）

## Risks and Mitigations
- **V5@30k 反而不如 Uniform@30k**：C2 降级，C1 效率故事仍成立；提前想好双结局叙述
- **GPU 争抢 OOM**：run_long_retry.sh 自动重试；评测错峰
- **验证帧泄漏**：停止判据只用池内验证帧（train pool 的 10%），代码审查 + 显式断言

## Final Checklist
- [x] Main paper tables are covered（B1 主表）
- [x] Novelty is isolated（B2）
- [x] Simplicity is defended（B3）
- [x] Frontier contribution explicitly not claimed（非 frontier 设计）
- [x] Nice-to-have separated（B3 → 附录）
