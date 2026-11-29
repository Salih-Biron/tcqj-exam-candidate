# scene_a 基线记录

以 [`20261127T072420Z_0a8f54e9edc3`](../outputs/scene_a/20261127T072420Z_0a8f54e9edc3/run_manifest.json) 为唯一基线。该次完整重建成功，导出 **2 台相机和 14,734 条观测**；修正后的回归运行再次成功，三件导出文件均与基线逐字节一致。

## 基线观测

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

## 实际配置与来源

完整取值见基线的 [`resolved_config.yaml`](../outputs/scene_a/20261127T072420Z_0a8f54e9edc3/resolved_config.yaml)，逐字段来源见 [`config_sources.json`](../outputs/scene_a/20261127T072420Z_0a8f54e9edc3/config_sources.json)。`subsample=8`、`matching_conf_thr=0.0`、两阶段各 100 次迭代及学习率 `0.07 / 0.01` 来自 `configs/base.yaml`；`cuda / fp32` 来自 `configs/t4.yaml`。

## 产物与解释

- `artifacts/scene.ply`、`artifacts/cameras.json`、`artifacts/point_sources.npz` 均列在 `artifacts/artifacts.json` 中。
- `artifacts/cameras.json` 与 `standard_result.json` 的 `scale_status` 均为 `unverified`，不能把坐标当作已校准的物理尺度。
- `point_sources.npz` 中的 `source_observation_index` 是每张原始稀疏视图内从零开始的观测行索引，不是像素坐标。处理后图像的像素坐标另存于 `source_pixels_xy` 字段。
- `availability.point_confidence.status` 为 `unavailable`；该阶段没有提供经过验证的逐 observation 重建置信度。
- 14,734 是产物/观测计数，不代表 14,734 个互不重复的物理表面点，也不单独证明几何质量。

## 修正后回归

| 项目 | 基线 `20261127T072420Z_0a8f54e9edc3` | 回归 `20261127T130613Z_8cb334c2711f` | 对照说明 |
|---|---:|---:|---|
| 状态 | `succeeded` | `succeeded` | 两个 run 的 `run_status.json` / `run_manifest.json` |
| 配置语义哈希 | `31791d5e5d03b9d442b92551f6c5f9ba30f6f96ce145e56604c2a74a2a56fd60` | 同左 | 配置语义一致 |
| 实际 `subsample` / `matching_conf_thr` | `8` / `0.0` | `8` / `0.0` | 回归 run 的 resolved config、preflight、config sources 均确认；来源为 `configs/base.yaml` |
| 运行实现来源哈希 | 一致 | 一致 | 两个 `run_manifest.json` 中列出的实现源码哈希相同 |
| 输入 / 导出 | 2 张图；2 台相机；14,734 行 | 2 张图；2 台相机；14,734 行 | 回归 run 的输入清单与产物索引有对应记录 |
| 导出文件 SHA256 | [基线索引](../outputs/scene_a/20261127T072420Z_0a8f54e9edc3/artifacts/artifacts.json) | [回归索引](../outputs/scene_a/20261127T130613Z_8cb334c2711f/artifacts/artifacts.json) | 实际归档中 `scene.ply`、`cameras.json`、`point_sources.npz` 均与各自索引相符，两次导出逐字节一致 |
| 端到端耗时 | 32.398250 秒 | 31.901832 秒 | manifest 起止时间戳差值；单次观测，不代表稳定性能提升 |
| 后端耗时 | 4.370008 秒 | 4.191436 秒 | 不含模型加载、提取/导出；单次观测 |
| PyTorch allocator 峰值 | 3.168217 GiB | 3.168217 GiB | 不是 GPU 总显存 |
| 最终损失快照 | `0.0093158800`、`0.3066957891` | `0.0093158800`、`0.3066957891` | 后端记录一致 |

**回归结论：** 修正后，`scene_a` 保持基线配置与导出结果。两次 `geometry_quality_accepted` 均为 `false`、物理尺度均未验证；文件一致不证明基线本身的几何正确性。
