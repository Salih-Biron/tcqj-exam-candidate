# BASELINE.md — scene_a 基线观测记录

> 全部数字来自本次真实运行，逐项标注来源文件与字段。

## 1. 核心字段

| 项目 | 值 | 来源 |
|---|---|---|
| run ID | `20261128T025214Z_fbdc0de56d56` | 运行目录名 / `run_manifest.json: run_id` |
| 场景 / 状态 | `scene_a` / `succeeded` | `run_manifest.json` |
| 点数 | 14,734 | `standard_result.json: point_count` |
| 相机数 | 2 | `standard_result.json: camera_count` |
| 端到端耗时（阶段合计） | 35.89 s | `run_manifest.json: phases` |
| 峰值显存 | 3.1682167053222656 GiB | `reconstruction.json: peak_allocated_gib` |
| 后端耗时（不含模型加载） | 6.74 s | `reconstruction.json: reconstruction_seconds_excluding_model_load` |
| 配对边 | 1 条逻辑边 / 2 个有向项 | `pair_graph.json: pair_graph` |
| 实际生效配置 | 见第 3 节 | `resolved_config.yaml` |
| 字段来源 | 见第 4 节 | `config_sources.json: fields` |

补充：

| 项目 | 值 | 来源 |
|---|---|---|
| 最终损失（粗/细） | 0.00931588001549244, 0.3066957890987396 | `reconstruction.json: final_losses` |
| 每图观测数 | [7367, 7367] | `reconstruction.json: per_image_observation_counts` |
| 相机间距（相对尺度） | [0.3577] | `artifacts/cameras.json` 计算 |
| PLY 读回 | 14734 点，非有限值 0，包围盒 [2.4493, 1.2422, 1.6878] | `artifacts/scene.ply` |
| 过滤 | input=14734 retained=14734 fraction=1.0 removed_nonfinite=0 | `standard_result.json: filtering` |

## 2. 阶段耗时明细

| phase | 状态 | 耗时 (s) |
|---|---|---|
| `configuration` | succeeded | 0.05 |
| `asset_validation` | succeeded | 7.96 |
| `image_loading` | succeeded | 1.65 |
| `pairing` | succeeded | 0.04 |
| `backend_prepare` | succeeded | 19.08 |
| `backend_reconstruct` | succeeded | 6.79 |
| `backend_close` | succeeded | 0.15 |
| `normalize` | succeeded | 0.03 |
| `export` | succeeded | 0.12 |
| `report` | succeeded | 0.03 |
| **合计** | | **35.89** |

## 3. 本次实际生效配置

```yaml
schema_version: 1
preprocess:
  long_edge: 512
  square_ok: false
pairing:
  strategy: complete
backend:
  name: mast3r_sparse_ga
  weights_manifest: /root/tcqj-exam-candidate/assets/weights.json
  shared_intrinsics: false
  subsample: 8
  coarse_iterations: 100
  refine_iterations: 100
  coarse_lr: 0.07
  refine_lr: 0.01
  matching_conf_thr: 0.0
runtime:
  device: cuda
  precision: fp32
scene:
  id: scene_a
  manifest: /root/tcqj-exam-candidate/data/scene_a/manifest.json
output:
  root: /root/tcqj-exam-candidate/outputs
```

本次运行未使用任何 `--set` 覆盖，配置来自 `configs/base.yaml` → `configs/t4.yaml` → `configs/scenes/scene_a.yaml`。

## 4. 每个配置字段的来源

| 配置字段 | 最终值 | 来源链 |
|---|---|---|
| `schema_version` | `1` | configs/base.yaml → configs/t4.yaml → configs/scenes/scene_a.yaml |
| `preprocess.long_edge` | `512` | configs/base.yaml |
| `preprocess.square_ok` | `False` | configs/base.yaml |
| `pairing.strategy` | `complete` | configs/base.yaml |
| `backend.name` | `mast3r_sparse_ga` | configs/base.yaml |
| `backend.weights_manifest` | `../assets/weights.json` | configs/base.yaml |
| `backend.shared_intrinsics` | `False` | configs/base.yaml |
| `backend.subsample` | `8` | configs/base.yaml |
| `backend.coarse_iterations` | `100` | configs/base.yaml |
| `backend.refine_iterations` | `100` | configs/base.yaml |
| `backend.coarse_lr` | `0.07` | configs/base.yaml |
| `backend.refine_lr` | `0.01` | configs/base.yaml |
| `backend.matching_conf_thr` | `0.0` | configs/base.yaml |
| `runtime.device` | `cuda` | configs/t4.yaml |
| `runtime.precision` | `fp32` | configs/t4.yaml |
| `scene.id` | `scene_a` | configs/scenes/scene_a.yaml |
| `scene.manifest` | `../../data/scene_a/manifest.json` | configs/scenes/scene_a.yaml |
| `output.root` | `../../outputs` | configs/scenes/scene_a.yaml |

## 5. 相机

| image_id | processed_hw | focal | 相机中心 |
|---|---|---|---|
| 01.png | [384, 512] | 443.79 | [-0.0, -0.0, 0.0] |
| 02.png | [384, 512] | 444.09 | [0.3547, -0.0187, 0.0422] |

## 6. 必答三问

### Q1 `point_sources.npz` 中 `source_observation_index` 是什么？是否为像素坐标？

**不是像素坐标。** 它是该点在其原视图稀疏观测数组中的**零基行号**，用于把导出的每一行回溯到后端原始观测行。

依据三条独立证据：

1. 字段自述：`standard_result.json: source_observation_index_meaning` = "zero-based row in each original sparse view; not a pixel coordinate"。
2. 源码：`src/reconlab/results.py` 中该字段由 `np.arange(n)[mask]` 生成，是行号序列。
3. 本次数值可反证：该字段范围是 **0 ~ 7366**，而处理后图像为 **[384, 512]**。若为像素 x 坐标上限不可能超过 511，实测远超，故只能是行号。

真正的像素坐标在同文件的另一个字段 `source_pixels_xy`（处理后图像整数 x,y）。

### Q2 `cameras.json` 中 `scale_status` 是什么值？意味着什么？

值：**`unverified`**（`artifacts/cameras.json: scale_status`，`standard_result.json` 中同值）。

意味着重建恢复的是**相对尺度**几何，尺度因子未标定，输出**不是米制**。因此不能声称真实尺寸或相机间物理距离；包围盒与相机间距都只是该次运行自身坐标系下的数值；跨 run 比较必须先做相似变换。

### Q3 `standard_result.json` 中 `availability.point_confidence` 是什么状态？为什么？

状态：**`unavailable`**。
原因：No validated per-observation reconstruction confidence was supplied。

`src/reconlab/results.py` 的 `normalize_sparse_scene()` 只有在调用方显式传入 `confidence` 时才标记 available；本次入口只传入了 `pixels_xy`，未传 `confidence`。独立 probe 的 descriptor confidence 是**匹配**置信度，不能替代**重建**置信度，因此保持 unavailable 而不是填 0。

## 7. 其它事实

`point_sources.npz` 的像素去重比对：

| 图像索引 | 观测行数 | 唯一像素 | 重复比例 |
|---|---|---|---|
| img0 | 7367 | 6855 | 6.95% |
| img1 | 7367 | 6811 | 7.55% |

`point_count = 14,734` 是**观测行数**，存在重复像素行（上表），因此**不等于唯一物理点数**，也不是几何质量评分。

有向项数不是模型实际前向次数（上游缓存复用双向结果）；`peak_allocated_gib` 是模型加载后重置的 allocator 峰值，不含加载阶段占用，也不等于整卡显存。

日志中的 RoPE2D 回退警告属于上游在未编译 CUDA 扩展时的正常行为，不影响结果。

