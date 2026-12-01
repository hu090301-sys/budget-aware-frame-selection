# 执行状态报告
## 2026-10-21

---

## ✅ 已完成（本地）

### 1. Loader 修改
- 文件：`Deform3DGS/scene/endo_loader.py`
- 修改：添加 `NFS_TEST_INDICES` 环境变量支持（NFS_PATCH_V2）
- 兼容：不设环境变量时保持原 `test_every=8` 行为

### 2. Extrap 测试集
- 算法：`rng = np.random.default_rng(42); start = rng.integers(0, 56)`
- 结果：`start=4`, test = `[4, 5, 6, 7, 8, 9, 10, 11]`
- Train pool：55 帧

### 3. 选帧文件（selections/）
| 文件 | 帧数 | 说明 |
|------|------|------|
| extrap_full_b100.json | 55 | 全部 train pool |
| extrap_uniform_b030.json | 16 | 均匀采样 |
| extrap_smart_seed0_b030.json | 16 | facility-location seed=0 |

### 4. 脚本（scripts/）
| 脚本 | 用途 |
|------|------|
| run_extrap.sh | 远程跑批 3 个实验 |
| deploy_extrap.sh | 部署文件到远程并启动 |
| analyze_gap.py | 分析 interp-extrap gap |
| retry_deploy.sh | SSH 自动重试部署 |

### 5. 文档（reports/）
| 文件 | 内容 |
|------|------|
| gap_analysis_report.md | 报告模板 |
| next_iteration_plan.md | 下一轮迭代规划 |

---

## ⏳ 等待中（远程）

### SSH 连接状态
- 服务器：`REMOTE_HOST:REMOTE_PORT`
- 状态：**完全不可达**（ICMP 100% loss, 22 与目标端口超时）
- 持续时间：>12 分钟
- 自动重试：11/30 次（retry_deploy.sh）
- 监控：Monitor 挂载 30 分钟

### 待执行（SSH 恢复后）
1. `bash deploy_extrap.sh` — 部署文件
2. 等待 3 个训练完成（~1.5h）
3. `python3 analyze_gap.py` — 生成 gap 分析
4. 填充最终报告

---

## 📊 当前已知数据

### Interp 臂（已有）
| Method | PSNR |
|--------|------|
| full | 38.36 |
| uniform 30% | 35.35 |
| smart 30% | 35.55 |

### Extrap 臂（待跑）
| Method | PSNR | 状态 |
|--------|------|------|
| full | *pending* | 等待 SSH |
| uniform 30% | *pending* | 等待 SSH |
| smart 30% | *pending* | 等待 SSH |
