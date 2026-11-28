# scene_a 正式基线

本次基线为 CloudStudio T4 / Python 3.11.1 / torch 2.5.1+cu121 的真实重建。仓库自带的 `20261010T205345Z_230967b3a998` 是另一组输入、另一版本源码的历史产物，不作本次基线。

| 项目 | 本次观测 | 证据 |
|---|---:|---|
| run ID | `20261128T073517Z_b17bb252282a` | `outputs/scene_a/20261128T073517Z_b17bb252282a/run_manifest.json` |
| 执行状态 | succeeded，10 个阶段全部成功 | run_manifest.json |
| 观测点数 | 14734 | standard_result.json、artifacts/artifacts.json |
| 相机数 | 2 | standard_result.json、artifacts/cameras.json |
| 逐图观测数 | [7367, 7367] | reconstruction.json |
| 流水线端到端耗时 | 34.063199 s | run_manifest 的 ended-started |
| 上游重建核心耗时 | 5.200089 s | reconstruction.json |
| 峰值 PyTorch 分配显存 | 3.167240 GiB | reconstruction.json |
| 无向边 / 有向配对条目 | 1 / 2 | pair_graph.json |
| 配置语义摘要 | `31791d5e5d03b9d442b92551f6c5f9ba30f6f96ce145e56604c2a74a2a56fd60` | config_sources.json |

这里的流水线端到端时间包括资源摘要校验、模型加载和导出，不包括创建运行目录前的 Python 启动、配置解析及 CUDA 设备检查。核心耗时不含模型加载和导出。峰值是模型加载后重置的 PyTorch allocator 峰值，仍包含当时常驻模型的分配量；不是显卡全部占用，也不是 nvidia-smi 的设备峰值。

## 阶段耗时

| 阶段 | 秒 |
|---|---:|
| configuration | 0.026660 |
| asset_validation | 7.846343 |
| image_loading | 1.605479 |
| pairing | 0.019158 |
| backend_prepare | 19.110774 |
| backend_reconstruct | 5.215247 |
| backend_close | 0.135181 |
| normalize | 0.009734 |
| export | 0.046567 |
| report | 0.010263 |

阶段间写清单和生命周期操作占用少量时间，因此阶段耗时之和与端到端区间有微小差别。

## 实际配置与字段来源

加载顺序：`configs/base.yaml` → `configs/t4.yaml` → `configs/scenes/scene_a.yaml`，本次无 CLI 覆盖。完整覆盖链保留在本 run 的 `config_sources.json`，另有汇总副本 `evidence/baseline-evidence.json`。

```yaml
schema_version: 1
preprocess:
  long_edge: 512
  square_ok: false
pairing:
  strategy: complete
backend:
  name: mast3r_sparse_ga
  weights_manifest: /workspace/assets/weights.json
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
  manifest: /workspace/data/scene_a/manifest.json
output:
  root: /workspace/outputs
```

| 字段 | 最终来源 |
|---|---|
| `schema_version` | `configs/scenes/scene_a.yaml` |
| `preprocess.long_edge` | `configs/base.yaml` |
| `preprocess.square_ok` | `configs/base.yaml` |
| `pairing.strategy` | `configs/base.yaml` |
| `backend.name` | `configs/base.yaml` |
| `backend.weights_manifest` | `configs/base.yaml` |
| `backend.shared_intrinsics` | `configs/base.yaml` |
| `backend.subsample` | `configs/base.yaml` |
| `backend.coarse_iterations` | `configs/base.yaml` |
| `backend.refine_iterations` | `configs/base.yaml` |
| `backend.coarse_lr` | `configs/base.yaml` |
| `backend.refine_lr` | `configs/base.yaml` |
| `backend.matching_conf_thr` | `configs/base.yaml` |
| `runtime.device` | `configs/t4.yaml` |
| `runtime.precision` | `configs/t4.yaml` |
| `scene.id` | `configs/scenes/scene_a.yaml` |
| `scene.manifest` | `configs/scenes/scene_a.yaml` |
| `output.root` | `configs/scenes/scene_a.yaml` |

资源路径先相对于声明它的配置文件解析，再写为 `/workspace` 下的绝对路径；不能把解析后路径误认作原始配置值。

## 必答解释

- `source_observation_index` 是每幅图原始稀疏观测数组的**零起始行号**，不是像素坐标，也不是全局唯一三维地标 ID。它与 `source_image_index` 一起定位来源；真正的像素坐标另存为可用的 `source_pixels_xy`，属于预处理后的图像坐标。
- `scale_status` 为 **`unverified`**。没有已验证的物理尺寸或标定尺度，模型文件名中的 metric 不能替代独立尺度验证；不能把坐标单位直接解释为米。
- `availability.point_confidence.status` 为 **`unavailable`**，因为当前适配层没有经过验证的逐重建观测置信度提取。不能把匹配描述子置信度或 `matching_conf_thr` 当作导出点云的逐点置信度。

导出文件的点坐标、RGB 行对应、相机矩阵、来源行号和像素界限均通过工程自身的读回检查。`geometry_quality_accepted` 仍为 false：这些检查保证文件与接口契约，不提供真实几何精度或物理尺度的验收。
