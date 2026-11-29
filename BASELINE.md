# scene_a 基线（2 图）

本报告全部数字来自 CloudStudio Tesla T4 实跑，run_id 可溯源。

## 运行环境

- GPU：Tesla T4 15360MiB（nvidia-smi 实测，见 ENVIRONMENT.md）
- torch：2.7.0+cu126，CUDA=True；Python 3.11.1；精度 fp32；device=cuda

## 主要数字（run_id: `20261129T103853Z_3dabbfb83f40`，status: succeeded）

| 指标 | 值 | 来源 |
|---|---|---|
| run_id | `20261129T103853Z_3dabbfb83f40` | outputs/scene_a/ 目录名 |
| 十阶段状态 | 全部完成（succeeded） | run_status.json / run_manifest.json |
| final_losses | [0.009315903298556805, 0.30667513608932495] | run_manifest.json |
| 每图观测数 | [7367, 7367] | reconstruction.json / per_image_observation_counts |
| 点数 / 相机数 | 14734 / 2 | artifacts/artifacts.json、standard_result.json |
| 峰值显存 | 本次 run 产物未记录 peak 显存数值字段（run_manifest.json 的 resources 仅含 backend 资源项）；全程 nvidia-smi 显存远低于 16GB，无 OOM | run_manifest.json |
| 墙钟时间 | 约 40 秒（10:38:51 → 10:39:31） | experiments_summary.log |
| 实际生效配置 / 字段来源 / 配对边 | 见 `outputs/scene_a/<run_id>/resolved_config.yaml` / `config_sources.json` / `pair_graph.json` | 对应产物 |

## README 三问答题（已用源码语义 + 本次产物核对）

1. **`point_sources.npz` 中的 `source_observation_index` 是什么？是否为像素坐标？**
   - 答案：**每个原始稀疏视图中零基（zero-based）的行索引**，标识每个输出点来自哪张视图的哪一行观测；**不是像素坐标**。
   - 源码依据：`results.py:55` 明示 `"zero-based row in each original sparse view; not a pixel coordinate"`；`exporter.py:70` 写为 `'source row indices'`。
   - 像素坐标另存于可选字段 `source_pixels_xy`；本工程 sparse backend 未提供（`availability.source_pixels_xy.status = unavailable`）。
   - T4 产物核对：与源码语义一致 ✓

2. **`cameras.json` 中的 `scale_status` 是什么值？意味着什么？**
   - 答案：**`unverified`（未验证）**。
   - 含义：重建的尺度未经真实世界尺度（已知距离/标定物/深度真值）验证，结果是**相对尺度**下的点云与相机位姿；可用于几何结构/拓扑分析，不能直接当作绝对米制深度或距离。
   - 源码依据：`results.py:45`、`exporter.py:200` 均写死 `'scale_status': 'unverified'`。
   - T4 产物核对：与源码语义一致 ✓

3. **`standard_result.json` 中 `availability.point_confidence` 是什么状态？为什么？**
   - 答案：**`unavailable`**。
   - 原因：本流程没有提供经过验证的逐观测（per-observation）重建置信度；源码理由 `"No validated per-observation reconstruction confidence was supplied"`。sparse backend 声明 `point_confidence_supported = False`（`backends/mast3r.py:90`）。
   - 注意：`matching_conf_thr` 使用的是配准阶段的 **pair 级 descriptor confidence**，不等同于逐点重建置信度——这解释了后面 E3 阈值不生效的现象。
   - T4 产物核对：与源码语义一致 ✓

## 结论

scene_a 在 T4 上 40 秒完成十阶段，2 图、14734 点、losses 收敛到 [0.0093, 0.3067]，作为后续 scene_b 诊断与参数实验的基线。尺度未验证、逐点置信度缺失两个限制在报告中如实保留。
