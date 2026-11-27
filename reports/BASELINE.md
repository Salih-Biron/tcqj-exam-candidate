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

该基线来自真实归档 run。修正配置后的 scene_a 回归 run 尚未出现在当前证据中，因此没有填写回归一致性结论。
