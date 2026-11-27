# scene_a 基线

在 CloudStudio Tesla T4 上使用原入口与默认场景参数完成。运行 ID 为 [20261127T081705Z_fa469ab03a5a](outputs/scene_a/20261127T081705Z_fa469ab03a5a/run_manifest.json)。

| 项目 | 实际值 | 来源 |
|---|---:|---|
| 点数 | 14,734 | artifacts/artifacts.json |
| 相机数 | 2 | artifacts/artifacts.json |
| 端到端耗时 | 37.639 秒 | run_manifest.json 的 started_at_utc 到 ended_at_utc |
| 各阶段用时合计 | 35.708 秒 | run_manifest.json 的 phases |
| CUDA 峰值已分配显存 | 3.167 GiB | reconstruction.json |
| 无向配对边 | 1 | pair_graph.json |
| 有向配对项 | 2 | pair_graph.json |

## 配置

生效参数的原始快照为 [outputs/scene_a/20261127T081705Z_fa469ab03a5a/resolved_config.yaml](outputs/scene_a/20261127T081705Z_fa469ab03a5a/resolved_config.yaml)。配置合并顺序为 configs/base.yaml, configs/t4.yaml, configs/scenes/scene_a.yaml。各字段按覆盖顺序列出，下列路径值按其配置来源解析。

| 字段 | 声明值及来源 |
|---|---|
| schema_version | 1（configs/base.yaml） → 1（configs/t4.yaml） → 1（configs/scenes/scene_a.yaml） |
| preprocess.long_edge | 512（configs/base.yaml） |
| preprocess.square_ok | false（configs/base.yaml） |
| pairing.strategy | "complete"（configs/base.yaml） |
| backend.name | "mast3r_sparse_ga"（configs/base.yaml） |
| backend.weights_manifest | "../assets/weights.json"（configs/base.yaml） |
| backend.shared_intrinsics | false（configs/base.yaml） |
| backend.subsample | 8（configs/base.yaml） |
| backend.coarse_iterations | 100（configs/base.yaml） |
| backend.refine_iterations | 100（configs/base.yaml） |
| backend.coarse_lr | 0.07（configs/base.yaml） |
| backend.refine_lr | 0.01（configs/base.yaml） |
| backend.matching_conf_thr | 0.0（configs/base.yaml） |
| runtime.device | "cuda"（configs/t4.yaml） |
| runtime.precision | "fp32"（configs/t4.yaml） |
| scene.id | "scene_a"（configs/scenes/scene_a.yaml） |
| scene.manifest | "../../data/scene_a/manifest.json"（configs/scenes/scene_a.yaml） |
| output.root | "../../outputs"（configs/scenes/scene_a.yaml） |

## 输出字段

- source_observation_index 是每张图原始稀疏观测里的零基行号，应与 source_image_index 一起解读。像素位置由独立字段 source_pixels_xy 表示。
- cameras.json 的 scale_status 为 unverified。该次重建的绝对物理尺度未经验证，点云距离不能直接当作经标定的真实米数。
- standard_result.json 的 availability.point_confidence 为 unavailable。后端没有提供经验证的逐观测置信度，优化时的匹配权重与逐点重建置信度含义不同。
- 已验证程序完成和 PLY 导出。场景没有标定真值，几何质量仍需要单独评价。

## 最终提交回归

在完全隔离的 cu124 环境、相对权重路径和题目原版入口及匹配实现下，A3 [20261127T104543Z_82eb961b5e7a](outputs/scene_a/20261127T104543Z_82eb961b5e7a/run_manifest.json) 完成。结果为 14,734 个点、2 台相机、1 条无向边，端到端 38.702 秒，峰值 3.167 GiB。

A0、仅恢复原入口的 A2 [20261127T104244Z_b17750006da3](outputs/scene_a/20261127T104244Z_b17750006da3/run_manifest.json)，以及恢复两处临时修改后的 A3，PLY SHA256 相同。

~~~text
95b514f1639f589acd664e1e9d85a01005f583be7265a8ba6953d40cc517296d
~~~
