# scene_a 基线记录

## 选定 run

按本任务约定，只将第二次运行 `20261127T072420Z_0a8f54e9edc3` 作为基线。第一次运行不纳入比较，也不恢复。

证据目录：`outputs/scene_a/20261127T072420Z_0a8f54e9edc3/`

| 项目 | 观测 | 证据来源 |
|---|---:|---|
| 状态 | `succeeded` | `run_manifest.json`、`run_status.json` |
| 输入图像 | 2 张：`01.png`、`02.png` | `standard_result.json` |
| 导出点数 / observation rows | 14,734 | `artifacts/artifacts.json`、`standard_result.json`、`backend_result.json` |
| 相机数 | 2 | `artifacts/artifacts.json`、`standard_result.json` |
| 配对图 | 1 条逻辑无向边、2 条有向项；图结构连通 | `pair_graph.json` |
| 端到端耗时 | 32.398250 秒 | `run_manifest.json` 的 run phases / 时间戳 |
| 后端重建耗时 | 4.370008 秒（不含模型加载；不含提取/导出） | `backend_result.json` |
| PyTorch allocator 峰值 | 3.168217 GiB（模型加载后重置峰值；不是 GPU 总显存） | `backend_result.json` |
| 最终损失快照 | `0.0093158800`、`0.3066957891` | `backend_result.json` |
| 几何质量验收 | 未通过 / 未验收（`false`） | `run_manifest.json`、`standard_result.json` |

## 实际配置与来源

`resolved_config.yaml` 记录：`backend.subsample=8`、`backend.matching_conf_thr=0.0`、coarse/refine 各 100 iterations、learning rate 分别为 0.07 / 0.01，运行设备为 CUDA、精度为 FP32。逐字段来源以该 run 的 `config_sources.json` 为准；公共 `subsample` 和阈值来自 `configs/base.yaml`。

## 产物与解释

- `artifacts/scene.ply`、`artifacts/cameras.json`、`artifacts/point_sources.npz` 均列在 `artifacts/artifacts.json` 中。
- `standard_result.json` 的 `scale_status` 为 `unverified`，因此不能据此宣称物理尺度已验证。
- `point_sources.npz` 中的 `source_observation_index` 是每张原始稀疏视图内从零开始的 observation 行索引，不是像素坐标。像素坐标如有记录，是单独的 `source_pixels_xy` 字段。
- `availability.point_confidence.status` 为 `unavailable`；该阶段没有提供经过验证的逐 observation 重建置信度。
- 14,734 是产物/观测计数，不代表 14,734 个互不重复的物理表面点，也不单独证明几何质量。

## 对照边界

该基线来自真实归档 run。修正配置后的 scene_a 回归 run `20261127T130613Z_8cb334c2711f` 已有本地归档，证据目录为 `outputs/scene_a/20261127T130613Z_8cb334c2711f/`。

## 修正版本回归记录

| 项目 | 基线 `20261127T072420Z_0a8f54e9edc3` | 回归 `20261127T130613Z_8cb334c2711f` | 对照说明 |
|---|---:|---:|---|
| 状态 | `succeeded` | `succeeded` | 两个 run 的 `run_status.json` / `run_manifest.json` |
| 配置语义哈希 | `31791d5e5d03b9d442b92551f6c5f9ba30f6f96ce145e56604c2a74a2a56fd60` | 同左 | 配置语义一致 |
| 实际 `subsample` / `matching_conf_thr` | `8` / `0.0` | `8` / `0.0` | 回归 run 的 resolved config、preflight、config sources 均确认；来源为 `configs/base.yaml` |
| 运行实现来源哈希 | 一致 | 一致 | 两个 `run_manifest.json` 中列出的实现源码哈希相同 |
| 输入 / 导出 | 2 张图；2 台相机；14,734 行 | 2 张图；2 台相机；14,734 行 | 回归 run 的输入清单与产物索引有对应记录 |
| 端到端耗时 | 32.398250 秒 | 31.901832 秒 | manifest 起止时间戳差值；单次观测，不代表稳定性能提升 |
| 后端耗时 | 4.370008 秒 | 4.191436 秒 | 不含模型加载、提取/导出；单次观测 |
| PyTorch allocator 峰值 | 3.168217 GiB | 3.168217 GiB | 不是 GPU 总显存 |
| 最终损失快照 | `0.0093158800`、`0.3066957891` | `0.0093158800`、`0.3066957891` | 数值一致不等价于几何质量一致 |
| 几何验收 / 尺度 | `false` / 未验证 | `false` / 未验证 | 没有通过几何质量或物理尺度验收 |

回归 run 的 `run_manifest.json` 仍标记 `real_gpu_pipeline_verified=false`、`M2_complete=false`、`geometry_quality_accepted=false`；后端指纹观察到模型设备为 `cuda:0`、设备名称为 Tesla T4，但这不能覆盖独立验收标记。点云及其他产物列于 `outputs/scene_a/20261127T130613Z_8cb334c2711f/artifacts/artifacts.json`，包括 `scene.ply`、`cameras.json`、`point_sources.npz`。这些读回/产物检查也不构成几何质量或尺度验收。

因此可以记录配置及运行流程在该次 run 中执行成功、计数与基线相同；不能据此宣称完整回归、GPU/M2 验收、几何质量或物理尺度通过。运行前预测是否曾在云端另行保存，当前提供的本地材料无法确认，详见 `PREDICTIONS.md`。
