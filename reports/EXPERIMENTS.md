# 参数实验记录

## 测量口径

- 后端耗时取 `backend_result.json` 的 `reconstruction_seconds_excluding_model_load`：包括 sparse global alignment、像素捕获和设备同步，不含模型加载、提取和导出。
- 端到端时长由对应 `run_manifest.json` 的 `started_at_utc` 到 `ended_at_utc` 计算，表中标注为时间戳差值。
- allocator 峰值是模型加载后重置的 PyTorch allocator 峰值，不是显卡总显存。
- 所有运行的 `run_status.json` 为 `succeeded`，但所有质量验收标记均为 `false`。导出点数、loss、成功状态均不能单独证明几何质量或物理尺度。

## `backend.subsample` 单变量对照

两次解析配置的 `matching_conf_thr=0.0`，其余已核对的 backend 参数、运行代码指纹、数据/配对图一致；仅 `subsample` 不同。

| Run ID | 实际 `subsample` | `matching_conf_thr` | 后端秒 | 端到端秒* | allocator 峰值 GiB | 导出点数 | 状态 / 几何验收 | 主要产物 |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `20261127T124200Z_37a110d59563` | 4 | 0.0 | 26.043382 | 55.307047 | 3.259099 | 354,140 | succeeded / false | `outputs/scene_b/20261127T124200Z_37a110d59563/artifacts/scene.ply`、`cameras.json`、`point_sources.npz` |
| `20261127T123857Z_d58f7fe018a0` | 8 | 0.0 | 16.141949 | 54.498558 | 3.258511 | 117,830 | succeeded / false | `outputs/scene_b/20261127T123857Z_d58f7fe018a0/artifacts/scene.ply`、`cameras.json`、`point_sources.npz` |

## `backend.matching_conf_thr` 单变量对照

两次解析配置的 `subsample=8`，其余已核对的参数、实现来源、数据/配对图一致；仅阈值不同。

| Run ID | 实际 `subsample` | 实际 `matching_conf_thr` | 后端秒 | 端到端秒* | allocator 峰值 GiB | 导出点数 | 最终损失快照（coarse / refine） | 状态 / 几何验收 | 主要产物 |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| `20261127T123857Z_d58f7fe018a0` | 8 | 0.0 | 16.141949 | 54.498558 | 3.258511 | 117,830 | 0.0236700699 / 0.9719859362 | succeeded / false | `outputs/scene_b/20261127T123857Z_d58f7fe018a0/artifacts/scene.ply`、`cameras.json`、`point_sources.npz` |
| `20261127T124329Z_00e999719f6d` | 8 | 0.1 | 15.640334 | 46.281407 | 3.258511 | 117,830 | 0.0236700699 / 0.9719859362 | succeeded / false | `outputs/scene_b/20261127T124329Z_00e999719f6d/artifacts/scene.ply`、`cameras.json`、`point_sources.npz` |

\* 端到端秒数为 manifest 起止时间戳的差值，并非独立的性能基准。

## 解释和限制

- corrected `subsample=8` run 的 resolved config、preflight、config source 均确认 `subsample=8`，来源为 `configs/base.yaml`；同时 `matching_conf_thr=0.0`。对应配置语义哈希为 `7a269be976482bc55dc8d1e68c0f891a50088a393553436f9461b200d8c50053`。
- `subsample=4` 对照 run 的 config source 记录值来自该次云端 `configs/base.yaml`；不得误当作 `subsample=8` 基线。
- 阈值实验的相同点数/损失快照不是质量等价证明。输出记录没有完整场景匹配质量指标，point confidence unavailable，`geometry_quality_accepted=false`。
- 点数是产物中的 observation/点记录数，不一定是唯一表面点数。不要将点数更多描述为几何更好。
- 运行前预测原文缺失，详见 `PREDICTIONS.md`；不能事后补写为预先预测。

## 当前有效结论

`subsample` 从 4 改为 8 的配置对照和 `matching_conf_thr` 从 0.0 改为 0.1 的配置对照均已在真实 run 中完成，解析配置是实际取值的依据。现有指标足以报告运行成本与导出计数，尚不足以选定“几何质量更优”的参数方案。
