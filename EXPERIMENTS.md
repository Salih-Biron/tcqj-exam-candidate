# 参数对照

每次只相对 B0 改一项影响结果的设置。B3 的配对策略和它要求的窗口大小作为一次配对方案切换。各成功运行的完整生效配置和字段来源保存在同目录的 resolved_config.yaml 与 config_sources.json。

| 实验 | 运行 | subsample / matching_conf_thr / 配对策略 | 无向边 | 耗时（秒） | 峰值显存（GiB） | 点数 | 最近邻距离指标 |
|---|---|---|---:|---:|---:|---:|---:|
| B0 | [20261127T081944Z_d9406144cc3b](outputs/scene_b/20261127T081944Z_d9406144cc3b/run_manifest.json) | 4 / 0.0 / explicit | 6 | 61.43 | 3.258 | 354,140 | 0.865% |
| B1 | [20261127T082049Z_15463b4afb30](outputs/scene_b/20261127T082049Z_15463b4afb30/run_manifest.json) | 8 / 0.0 / explicit | 6 | 51.49 | 3.258 | 117,830 | 1.252% |
| B2 | [20261127T082143Z_1ef84f79eeac](outputs/scene_b/20261127T082143Z_1ef84f79eeac/run_manifest.json) | 4 / 1.0 / explicit | 6 | 62.38 | 3.258 | 354,140 | 0.865% |
| B3 | [20261127T082248Z_e96b0e03e606](outputs/scene_b/20261127T082248Z_e96b0e03e606/run_manifest.json) | 4 / 0.0 / sequential_window（窗口 2） | — | 0.11 | — | — | — |
| B4 | [20261127T082322Z_ea81cbf25810](outputs/scene_b/20261127T082322Z_ea81cbf25810/run_manifest.json) | 4 / 0.0 / complete | 21 | 134.68 | 3.262 | 1,221,896 | 0.980% |
| B5 | [20261127T082540Z_9ca3c0390a2d](outputs/scene_b/20261127T082540Z_9ca3c0390a2d/run_manifest.json) | 4 / 5.0 / explicit | 6 | 70.40 | 3.258 | 354,140 | 0.695% |

B3 在资源预检失败，表中耗时仅为失败前经过的时间。其他端到端耗时从 run_manifest.json 的 started_at_utc 到 ended_at_utc，峰值为 reconstruction.json 的 peak_allocated_gib。

## 三档阈值的逐对证据

每个数值都是双向最近邻距离的分位数，占所在运行的 P5–P95 场景包围盒对角线的百分比。按源图分组，每侧按观测顺序均匀取最多 3,000 点，到对方全体点查询最近邻。清单顺序只用于构造可重复的比较组。距离受可见范围、遮挡、点密度和归一化尺度影响，适合解释这里的相对一致性。

| 视图对 | 最大匹配置信度 | P50 @0.0 | P50 @1.913 | P50 @5.0 | P90 @0.0 | P90 @5.0 |
|---|---:|---:|---:|---:|---:|---:|
| 01–02 | 3.820469 | 0.3198% | 0.3199% | 0.7749% | 1.1204% | 3.7042% |
| 02–03 | 2.456300 | 1.1477% | 1.1157% | 0.4446% | 3.5869% | 3.4025% |
| 03–04 | 1.966650 | 1.1273% | 1.1060% | 1.0144% | 3.0101% | 2.1448% |
| 04–05 | 1.919606 | 0.5245% | 0.4580% | 1.3401% | 1.8353% | 4.5339% |
| 05–06 | 1.907241 | 1.3964% | 1.7523% | 0.5983% | 4.6741% | 2.1544% |
| 06–07 | 2.825896 | 0.6035% | 0.4767% | 0.6147% | 2.1987% | 1.3819% |

![scene_b 逐对 P50 相对基线的变化](docs/validation/scene_b_pair_consistency.png)

图中横轴为相对 B0 的百分点变化。左侧距离下降，右侧距离上升。

| 追踪实验 | 运行 | 回归的有向项 | 耗时（秒） | 峰值显存（GiB） | 点数 | 相邻视图 P50 的中位数 |
|---|---|---:|---:|---:|---:|---:|
| D0 | [20261127T103847Z_aab21f7e1cf6](outputs/scene_b/20261127T103847Z_aab21f7e1cf6/run_manifest.json) | 0/12 | 85.19 | 3.261 | 354,140 | 0.8654% |
| Dmid | [20261127T104133Z_52da83cd1e91](outputs/scene_b/20261127T104133Z_52da83cd1e91/run_manifest.json) | 2/12 | 68.04 | 3.261 | 354,140 | 0.7913% |
| D5 | [20261127T104016Z_2f8e2c4d2146](outputs/scene_b/20261127T104016Z_2f8e2c4d2146/run_manifest.json) | 12/12 | 71.70 | 3.261 | 354,140 | 0.6948% |

追踪包含 GPU 标量同步与 Python 调用开销，计时只描述对应诊断运行。普通入口的 B0/B5 单次端到端耗时分别为 61.43 和 70.40 秒。若优先整场一致性，采用 5.0，同时接受表中局部退化和这次的成本。04–05 的 P50 从 0.5245% 升到 1.3401%，在局部优先的场景要单独复核。三组的观测指标与追踪分支用于解释策略，绝对几何准确度需要独立真值。

### 从已有产物复算

~~~bash
python scripts/compare_view_consistency.py \
  outputs/scene_b/20261127T081944Z_d9406144cc3b \
  outputs/scene_b/20261127T104133Z_52da83cd1e91 \
  outputs/scene_b/20261127T082540Z_9ca3c0390a2d
~~~

[逐对指标数据](docs/validation/view_consistency_scene_b.json)包含每对 P50 和 P90、各视图点数、各运行归一化尺度与整体汇总。对照实验的原始预测见 [PREDICTIONS.md](PREDICTIONS.md)。关键补充预测在对应结果产生前单独提交到本分支。

### 复现门控追踪

使用同一个 cu124 环境，在题目仓库根目录运行。原始 D0、D5、Dmid 在恢复两处临时代码改动前完成，分别对应运行清单中的代码状态。下列命令用当前版对同样的设置重新观测。三个 JSON 文件会写入新的临时目录，重建仍按原入口写入 outputs。

~~~bash
trace_dir=$(mktemp -d)
for threshold in 0.0 1.913 5.0; do
  python scripts/inspect_matching_branches.py \
    --config configs/scenes/scene_b.yaml \
    --set backend.subsample=4 \
    --set "backend.matching_conf_thr=$threshold" \
    --out "$trace_dir/threshold-$threshold.json"
done
~~~
