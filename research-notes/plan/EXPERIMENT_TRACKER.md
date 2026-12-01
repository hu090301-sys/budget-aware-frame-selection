# Experiment Tracker

**Last updated**: 2026-11-11

## 🚨🚨 重大更正（2026-11-11 文件级核查）：27.60 是幽灵数字，本文件多处判决作废

**事实**：`runs/stereomis_v5_full_b030/results_spatial.json` = **21.11**（非 27.60）；`stereomis_uniform_b030` = 21.38；`stereomis_full_b100` = 22.66。**"V5 spatial 27.60" 从未存在于任何结果文件**（早前会话误读/转抄）。连带作废：+4.94dB 原始主张、"V5@3k 反超 Full@30k +2.62dB"、"调度效应 6.5dB"、"子集长训崩 27.6→21.1"、"V5 gap=2.61 最佳空间一致性"——凡引用 27.60 的论断全部无效。

**文件核证全表（StereoMIS dual 划分，PSNR）**：

| 配置 | V5 53帧 interp | V5 spatial | Uniform 53帧 interp | Uniform spatial | Full 177帧 interp | Full spatial |
| --- | --- | --- | --- | --- | --- | --- |
| 短配置 @3k | 30.21 | 21.11 | 29.80 | 21.38 | 29.59 | 22.66 |
| 短 6k/9k 端点 | — | 21.50 / 21.49 | — | 21.70* | — | — |
| 长配置 @30k | 31.03 | 21.07 | 30.93 | 21.54 | **31.54** | **24.98** |

（*uniform 短 9k 双链并发评测污染，需重评；M3/M3B/M3C 补测进行中）

**真实结论（取代下文全部"关键结论/发现"）**：
1. 子集 spatial 在一切预算/调度/reset/选帧下 plateau **21.0–21.7**（影响 ≤0.6 dB）；V5 不优于 Uniform。
2. Full 的 spatial 优势是**数据量效应**且随预算扩大（3k: 22.66 vs ~21.3；30k: 24.98 vs ~21.1）。
3. 子集唯一真实优势 = **interp 效率**：30% 帧、1/10 预算 @30k 达 Full 的 98.4%（31.03/31.54）。
4. 停止判据信号真实：val 曲线子集 30k 崩（27.07→23.41 / 28.42→24.13）Full 不崩——但 val 绝对值虚高 ~6 dB，只能同 run 内用。
5. v6 定位（据实重构）：必要帧对插值**充分**、对空间外推**不充分**（诚实负结果）+ val 序贯停止 + 效率主张。V5 vs Uniform 差异微弱，不作主贡献。

## ⚖️ Round A 判决（2026-11-11，泄漏修正后）——⚠️ 本节结论 1/2 已被上节更正作废，仅存干净表

**泄漏事故**：`stereomis_full_long30k`（旧）因 `get_test_idxs.py` 无短名回退、NFS_TEST_INDICES 为空，用默认 (i-1)%8==0 划分训练 → dual 测试帧在训练集内 → 28.18 为泄漏值。已归档 `_CONTAMINATED_20261110`，脚本已修（get_test_idxs 短名回退 + run_long_one 空索引硬中止），三个 30k 全部以正确 dual 划分（24 test / 177 pool）重训。

| StereoMIS @30k 等预算（干净） | interp | spatial | gap | spatial LPIPS | spatial SSIM |
| --- | --- | --- | --- | --- | --- |
| Full 177帧 | **31.54** | **24.98** | 6.56 | **0.514** | **0.826** |
| V5 53帧 | 31.03 | 21.07 | 9.96 | 0.528 | 0.805 |
| Uniform 53帧 | 30.93 | 21.54 | 9.40 | 0.524 | 0.804 |

收敛轨迹（干净 Full spatial）：6k 21.85 → 10k 22.55 → 15k 23.79 → 20k 24.41 → 25k 24.84 → 30k 24.98（已收敛，旧轨迹数据作废）

**关键结论（⚠️ 1/2 已作废，见顶部更正）**：
1. ~~"欠拟合假象"判决本身作废：…… V5@3k = 27.60 反超 +2.62 dB~~ **作废：27.60 是幽灵数字，真实值 21.11，V5@3k 低于 Full@3k（22.66），无任何反超**。subset-beats-full 全程未成立。
2. ~~"子集过拟合"：@3k→@30k 崩 27.6→21.1 (-6.53)~~ **作废**：真实 @3k 21.11 → @30k 21.07（-0.04），子集在全预算平的；不存在长训崩溃（val 崩溃仍在，见停止判据）。
3. 等预算 @30k：Full 赢 spatial（24.98 vs 21.07）；interp 上 V5 达 Full 的 98.4%（31.03/31.54）。✅ 仍成立
4. C2 gap：@30k V5 9.96 / Full 6.56（子集 gap 更大，空间一致性更差）。✅ 以 30k 表为准，@3k 的 gap 2.61 为幽灵派生值
5. LPIPS-PSNR 解耦观察保留（LPIPS@30k 0.528），但"PSNR 崩"表述作废。

## Long-Training Validation (30k iter) — ⚠️ 整节作废（含 28.18 泄漏值与 27.60 幽灵值；干净数据见顶部更正表）

**判决实验结果（2026-11-09）**：Full StereoMIS @30k spatial = **28.18**（@3k 时 22.66，+5.52 dB），反超 V5@3k 的 27.60。**"+4.94 dB 子集胜全帧"确认为欠拟合假象**，论文结论修正为："necessary frames：30% 帧 + 1/10 训练预算达到充分训练质量的 97.9%"。

| StereoMIS        | interp | spatial | gap | spatial LPIPS |
| ---------------- | ------ | ------- | --- | ------------- |
| Full @3k         | 29.77  | 22.66   | 7.11 | 0.555         |
| **Full @30k**    | **32.03** | **28.18** | 3.85 | **0.488** |
| V5 @3k (53帧)    | 30.21  | 27.60   | 2.61 | 0.592         |

**仍然成立**：V5 beat Uniform（+0.38/+6.22 @3k）；V5 gap=2.61 最佳空间一致性（Full@30k 也有 3.85）；V5 以 30% 帧 + 1/10 预算达 27.60 ≈ Full@30k 的 97.9%。

**Loss 曲线（任务 3 完成）**：Full@3k 最后 750 iter psnr 25.96→30.13 陡升（未收敛）；V5@3k 1500 iter 后走平（22~23.6）。`logs/loss_comparison_stereomis.csv`。

| Run                      | Dataset   | Method      | Status                          | Result               |
| ------------------------ | --------- | ----------- | ------------------------------- | -------------------- |
| stereomis\_full\_long30k | StereoMIS | Full (177f) | ✅ 训练+评测完成                  | interp=32.03 spatial=28.18 |
| cutting\_v5\_long30k     | Cutting   | V5 (53f)    | ✅ 训练完成，待评测                | train psnr 44.94     |
| cutting\_full\_long30k   | Cutting   | Full (120f) | 🔄 训练中（GPU 4，OOM 重试后正常）  | —                    |

**下一轮关键缺口**：stereomis V5 @30k 等预算对照；cutting 30k 双方法评测。

## M2 停止判据数据 + 调度发现（2026-11-11）

**VAL 曲线**（池内验证帧 1,49,95,130,165,200）vs **SPATIAL**（同 run checkpoint）：

| iter | 3k | 6k | 10k | 15k | 20k | 25k | 30k |
| --- | --- | --- | --- | --- | --- | --- | --- |
| V5 val | 24.76 | 26.75 | -- | 26.98 | **27.07** | 27.05 | **23.41** ❌ |
| Uniform val | 25.01 | 26.88 | 27.23 | 28.19 | 28.39 | **28.42** | **24.13** ❌ |
| Full val | 25.18 | 23.46 | 24.32 | 23.79 | 26.57 | 27.01 | **27.10** ↑ |
| V5 spatial（长配置） | 19.95 | 20.46 | 20.97 | 21.04 | 21.05 | -- | 21.07 |
| Full spatial | 19.69 | 21.85 | 22.55 | 23.79 | 24.41 | 24.84 | 24.98 |

**发现 1（停止判据有信号）✅ 仍成立**：子集 val 在 30k 崩溃（V5 -3.64 / Uniform -4.29），Full 不崩。ε-停止规则（增益<0.1dB 即停）会停在 20k 附近，避开崩溃点。
**发现 2（调度 > 选帧）❌ 作废**：短配置 @3k spatial 真实值 21.11（非 27.60），与长配置 ~21 一致——**不存在 6.5dB 调度效应**。M3/M3B/M3C 短调度实测（20.7–21.7）证实：调度、reset 次数、预算对子集 spatial 影响 ≤0.6 dB。
**结论（修正）**：v6 = （必要帧效率主张 + 空间不充分诚实刻画 + val 序贯停止）；"升级为训练协议"的动机消失（协议变量无实质影响）。
**M3 调度对照已启动**：stereomis_v5_short6k / stereomis_v5_short9k / stereomis_uniform_short9k（短配置），+ 短配置 b030 val 校准。
**待补**：V5 val it10000、V5 spatial it25000（2 个漏评）。

**外审批评（DeepSeek，2026-11-11）及回应计划**：
- (a) val 闭环/泄漏：6 验证帧与选帧同源，停止规则未在独立测试上证明泛化 → 论文协议改为"选帧前预留 val"，M3 短配置曲线补"规则选点 vs spatial 最优"吻合度。
- (b) 归因混杂：updates/frame、reset 次数、帧数同时变，6.5dB 不能单独归因 opacity reset → **已加消融 stereomis_v5_short9k_noreset**（同 9k 调度但 0 次 reset），与 short9k(3 resets) 对照隔离 reset 效应。
- (c) 比较公平性：V5短@3k vs Full长@30k 预算/调度不同 → 论文分层陈述：协议级比较（v6 全流程 vs 标准训练）+ 等预算等调度表（M3 补 6k/9k 点）。

## Cross-Dataset Results (V5 vs Uniform @ 30% budget) — ⚠️ StereoMIS 行作废（27.60 幽灵值，真实 V5 spatial 21.11 < Uniform 21.38）；Pulling 行仍有效

| Dataset              | Method      | Interp PSNR | Spatial PSNR | Gap  | Interp LPIPS | Spatial LPIPS | <br /> |
| -------------------- | ----------- | ----------- | ------------ | ---- | ------------ | ------------- | :----- |
| **Pulling (63f)**    | **V5-full** | **36.96**   | **33.46**    | 3.50 | **0.064**    | 0.073         | <br /> |
| Pulling (63f)        | Uniform     | 36.82       | 33.43        | 3.39 | 0.064        | **0.073**     | <br /> |
| Pulling (63f)        | Full        | 39.96       | 38.85        | 1.11 | —            | —             | <br /> |
| Cutting (156f)       | V4          | 38.35       | 36.83        | 1.52 | —            | —             | <br /> |
| Cutting (156f)       | Uniform     | 38.59       | 36.83        | 1.76 | —            | —             | <br /> |
| Cutting (156f)       | Full        | 39.96       | 38.85        | 1.11 | —            | —             | <br /> |
| **StereoMIS (201f)** | **V5-full** | **30.21**   | **27.60**    | 2.61 | **0.569**    | 0.592         | <br /> |
| **StereoMIS (201f)** | **Uniform** | 29.83       | **21.38**    | 8.45 | 0.575        | **0.566**     | <br /> |
| StereoMIS (201f)     | Full        | 29.77       | 22.66        | 7.11 | 0.569        | 0.555         | Done   |

## 🎯 V5 vs Uniform vs Full Comparison

| Dataset       | Metric  | V5        | Uniform | Full  | V5-Uni    | V5-Full    |
| ------------- | ------- | --------- | ------- | ----- | --------- | ---------- |
| **Pulling**   | Interp  | **36.96** | 36.82   | 39.96 | **+0.14** | -3.00      |
| **Pulling**   | Spatial | **33.46** | 33.43   | 38.85 | **+0.03** | -5.39      |
| **StereoMIS** | Interp  | **30.21** | 29.83   | 29.77 | **+0.38** | **+0.44**  |
| **StereoMIS** | Spatial | **27.60** | 21.38   | 22.66 | **+6.22** | **+4.94**  |

**Spatial gap (interp→spatial)**: V5=2.61, Uniform=8.45, Full=7.11 — V5 大幅改善空间泛化

## Dynamic Budget (V5-dynamic, fixed!)

| Dataset   | Pool Size | Selected | Ratio | Quality Threshold          |
| --------- | --------- | -------- | ----- | -------------------------- |
| Pulling   | 51        | 16       | 31%   | 0.03 (gain = q × cov\_gap) |
| Cutting   | 120       | 22       | 18%   | 0.03 (gain = q × cov\_gap) |
| StereoMIS | 177       | 17       | 10%   | 0.03 (gain = q × cov\_gap) |

**Fix**: 原 `0.6*q + 0.4*cov` 永远 > 0.3 导致全选；改为 `q × (dist/size)`，quality-weighted coverage gap，gap 缩小后 gain 自然 < 0.03 停止。

### Key Findings — ⚠️ 1/2/4/5/6 撤回（基于 27.60 幽灵值；真实 V5 spatial=21.11），7 仍成立

1. ~~V5 beats Uniform on BOTH datasets~~ **撤回 StereoMIS spatial 部分**：真实 V5 21.11 **低于** Uniform 21.38；interp 差距 +0.38 仍在但微弱。Pulling 行（+0.14/+0.03）仍成立。
2. ~~Spatial generalization +6.22 dB~~ **撤回**：V5 无空间优势，子集全部 plateau ~21。
3. **LPIPS**: V5 wins LPIPS on StereoMIS interp (0.569 vs 0.575) but loses on spatial (0.592 vs 0.566). Report all metrics.（数值以顶部更正表为准）
4. ~~V5 gap=2.61 最佳一致性~~ **撤回**：2.61 为幽灵派生值；真实 @3k gap V5 9.10 / Uniform 8.42 / Full 6.93，@30k V5 9.96 / Full 6.56——子集 gap 反而更大。
5. ~~V5 spatial 27.60 >> Full 22.66 (+4.94dB)~~ **撤回**：27.60 不存在；真实 21.11 < 22.66。
6. ~~V5 将 gap 缩小到 2.61~~ **撤回**（同 4）。
7. **Dynamic budget 修复完成**: 三数据集自动选择 10%-31%，不再全选。Pulling 16/51, Cutting 22/120, StereoMIS 17/177。✅

## Round A Runs（2026-11-10 批次，等预算判决补全）

| Run ID | Purpose | System / Variant | Split | Metrics | Priority | Status | Notes |
|--------|---------|------------------|-------|---------|----------|--------|-------|
| R020 | A1 等预算关键对照 | stereomis V5@30k (53f, dual_v5_full_b030) | stereomis dual | PSNR,SSIM,LPIPS | MUST | 🔄 LAUNCHING | vs Full@30k=28.18 判 C1 |
| R021 | A1b 等预算三方补全 | stereomis Uniform@30k (53f, dual_uniform_b030) | stereomis dual | PSNR,SSIM,LPIPS | MUST | 🔄 LAUNCHING | 判 C2 |
| R022 | A2 收敛轨迹 | stereomis Full @6k/10k/15k/20k/25k | stereomis spatial | PSNR | MUST | 🔄 LAUNCHING | checkpoint 已存，零训练 |
| R023 | A3 cutting 等预算 | cutting V5@30k 评测 | cutting dual | PSNR,SSIM,LPIPS | MUST | ⏳ QUEUED | 等 cutting_full 训完 |
| R024 | A3 cutting 等预算 | cutting Full@30k 评测 | cutting dual | PSNR,SSIM,LPIPS | MUST | ⏳ QUEUED | 同上 |

## Detailed Runs

| Run ID | Milestone | Purpose                         | System / Variant | Split                     | Metrics              | Priority | Status      | Notes                               |
| ------ | --------- | ------------------------------- | ---------------- | ------------------------- | -------------------- | -------- | ----------- | ----------------------------------- |
| R001   | M0        | Sanity: pulling dual test split | Full (all train) | pulling dual test         | PSNR                 | MUST     | ✅ DONE      | Full interp=39.96 spatial=38.85     |
| R002   | M1        | Baseline: Uniform on pulling    | Uniform b030     | pulling dual test         | PSNR,SSIM,LPIPS,RMSE | MUST     | 🔄 TRAINING | GPU 5                               |
| R003   | M1        | Baseline: V4 on pulling         | V4 w1\_t05       | pulling dual test         | PSNR,SSIM,LPIPS,RMSE | MUST     | ⏭ SKIP      | Superseded by V5                    |
| R004   | M2        | V5-θ-adaptive on pulling        | V5-θ             | pulling dual test         | PSNR,swap\_rate      | MUST     | ⏭ SKIP      | Selection generated, not trained    |
| R005   | M2        | V5-w-adaptive on pulling        | V5-w             | pulling dual test         | PSNR,swap\_rate      | MUST     | ⏭ SKIP      | Selection generated, not trained    |
| R006   | M2        | V5-M-adaptive on pulling        | V5-M             | pulling dual test         | PSNR,swap\_rate      | MUST     | ⏭ SKIP      | Selection generated, not trained    |
| R007   | M2        | V5-full on pulling              | V5 full          | pulling dual test         | PSNR,swap\_rate      | MUST     | ✅ DONE      | interp=36.96 spatial=33.46 gap=3.50 |
| R008   | M3        | V5 main on stereomis            | V5 full          | stereomis dual test       | PSNR,SSIM,LPIPS      | MUST     | 🔄 TRAINING | GPU 7, 201 frames                   |
| R009   | M3        | V5 main on pulling              | V5 full          | pulling dual test         | PSNR,SSIM,LPIPS      | MUST     | ✅ DONE      | See R007                            |
| R016   | M3        | Uniform on stereomis            | Uniform b030     | stereomis dual test       | PSNR,SSIM,LPIPS      | MUST     | ⏳ PENDING   | After V5                            |
| R017   | M3        | Full on stereomis               | Full b100        | stereomis dual test       | PSNR,SSIM,LPIPS      | MUST     | ⏳ PENDING   | After Uniform                       |
| R018   | M3        | Uniform on pulling              | Uniform b030     | pulling dual test         | PSNR,SSIM,LPIPS      | MUST     | 🔄 TRAINING | GPU 5                               |
| R010   | M4        | V5-dynamic on cutting           | V5 dynamic       | cutting dual test         | PSNR, n\_frames      | MUST     | ⏳ PENDING   | Dynamic budget (bug: selects all)   |
| R011   | M4        | V5-dynamic on pulling           | V5 dynamic       | pulling dual test         | PSNR, n\_frames      | MUST     | ⏳ PENDING   | —                                   |
| R012   | M5        | V5 dual test on cutting         | V5 full          | cutting dual test interp  | PSNR                 | NICE     | ⏳ PENDING   | —                                   |
| R013   | M5        | V5 dual test on cutting         | V5 full          | cutting dual test spatial | PSNR                 | NICE     | ⏳ PENDING   | —                                   |
| R014   | M6        | V5 multi-seed on cutting        | V5 full seed=1   | cutting dual test         | PSNR                 | NICE     | ⏳ PENDING   | —                                   |
| R015   | M6        | V5 multi-seed on cutting        | V5 full seed=2   | cutting dual test         | PSNR                 | NICE     | ⏳ PENDING   | —                                   |

## Key Observations

1. **Pulling V5 interp-spatial gap = 3.50 dB** — larger than Cutting V4's gap (1.52). Small dataset hurts spatial generalization.
2. **StereoMIS resolution fix** applied: ref\_mask/motion\_mask resized to img\_wh (640×512). Training now passes data loading.
3. **GPU contention**: All 8 GPUs heavily used by other processes. Waiting for memory to run evaluations.

