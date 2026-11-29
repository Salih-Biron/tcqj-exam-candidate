# BASELINE.md — scene_a 基线观测

## 1. 本次基线 run

| 项目 | 值 | 来源 |
|---|---|---|
| run ID | `20261128T024536Z_16f7b9aa38ae` | 输出目录名 / `run_manifest.json:run_id` |
| run 模式 | `reconstruction`（非 dry-run） | `run_manifest.json:mode` |
| run 状态 | `succeeded`；10 个阶段全部 `succeeded` | `run_manifest.json:status`、`phases[].status` |
| 时间范围（UTC） | `2026-11-28T02:45:36.581655Z` → `2026-11-28T02:46:09.837651Z`（首尾差 33.255996 s） | `run_manifest.json:started_at_utc/ended_at_utc` |
| 硬件/软件 | Tesla T4 16GB、torch 2.4.1+cu121、Python 3.11.1、fp32 | 见 ENVIRONMENT.md |

## 2. 基线数值

| 项目 | 值 | 来源字段 |
|---|---|---|
| 点数 | 14734 | `artifacts/artifacts.json:point_count`（与 `standard_result.json:point_count` 一致） |
| 相机数 | 2 | `artifacts/artifacts.json:camera_count` |
| 每图观测数 | `[7367, 7367]` | `reconstruction.json:per_image_observation_counts` |
| 峰值显存 | 3.167 GiB（原始值 3.1672401428222656） | `reconstruction.json:peak_allocated_gib`；统计范围为 `backend_reconstruct` 阶段，不含权重加载 |
| 后端重建耗时（不含模型加载） | 4.2320 s（原始值 4.231953441165388） | `reconstruction.json:reconstruction_seconds_excluding_model_load` |
| 端到端耗时 | **33.132421 s**（10 个 phase 耗时之和；manifest 首尾时间差为 33.255996 s） | `run_manifest.json:phases[].started_at_utc/ended_at_utc` |
| 最终 loss | `[0.00931589212268591, 0.30670562386512756]`（coarse / fine 两次 `>> final loss`） | `reconstruction.json:final_losses` |
| 配对边（逻辑边 / 有向项） | 1 / 2 | `pair_graph.json:pair_graph.logical_edge_count`、`pair_graph.directed_item_count`（顶层还有 `run_id`、`config_semantic_hash`、`manifest_sha256`） |
| 配对图哈希 | `67284398e1288bf4c8bddef4f489a3ad16c12c434850ff3d38c10c5681c2227f` | `pair_graph.json:pair_graph.graph_hash` |

阶段耗时明细（`ended_at_utc - started_at_utc`）：

| 阶段 | 状态 | 耗时 (s) |
|---|---|---|
| configuration | succeeded | 0.041 |
| asset_validation | succeeded | 7.734 |
| image_loading | succeeded | 1.268 |
| pairing | succeeded | 0.035 |
| backend_prepare | succeeded | 19.523 |
| backend_reconstruct | succeeded | 4.254 |
| backend_close | succeeded | 0.145 |
| normalize | succeeded | 0.024 |
| export | succeeded | 0.081 |
| report | succeeded | 0.027 |
| **合计** | — | **33.132** |

> 口径说明：`run_manifest.json` 不存 duration，上表由每个 phase 的起止时间戳求得；
> 端到端耗时取 10 个阶段之和 33.132421 s，与 manifest 首尾时间差
> （33.255996 s，含进程启动、落盘与收尾开销）相差 0.124 s。
> 耗时的两个大头是 `asset_validation` 7.734 s（校验 2.57 GB 权重与图片 sha256）
> 和 `backend_prepare` 19.523 s（加载权重 + 初始化模型）；真正的优化只有 4.254 s。

## 3. 本次实际生效的配置

完整值见同目录 `resolved_config.yaml`：

    schema_version: 1
    preprocess:
      long_edge: 512
      square_ok: false
    pairing:
      strategy: complete
    backend:
      name: mast3r_sparse_ga
      weights_manifest: /workspace/assets/weights.json   # 解析后的绝对路径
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

## 4. 每个配置字段的来源

`config_sources.json` 记录三个配置文件的叠加顺序与逐字段来源：

- `load_order`：`configs/base.yaml` → `configs/t4.yaml` → `configs/scenes/scene_a.yaml`（后者覆盖前者）
- `semantic_hash`：`31791d5e5d03b9d442b92551f6c5f9ba30f6f96ce145e56604c2a74a2a56fd60`
  （对解析后的语义配置做规范化 JSON 哈希，与文件路径/机器无关；本值直接取自该 run 的
  `config_sources.json:semantic_hash`，可原文核对）

| 字段 | 来源文件 | raw_value |
|---|---|---|
| `preprocess.long_edge` | configs/base.yaml | 512 |
| `preprocess.square_ok` | configs/base.yaml | false |
| `pairing.strategy` | configs/base.yaml | complete |
| `backend.name` | configs/base.yaml | mast3r_sparse_ga |
| `backend.weights_manifest` | configs/base.yaml | `../assets/weights.json` |
| `backend.shared_intrinsics` | configs/base.yaml | false |
| `backend.subsample` | configs/base.yaml | 8 |
| `backend.coarse_iterations` | configs/base.yaml | 100 |
| `backend.refine_iterations` | configs/base.yaml | 100 |
| `backend.coarse_lr` | configs/base.yaml | 0.07 |
| `backend.refine_lr` | configs/base.yaml | 0.01 |
| `backend.matching_conf_thr` | configs/base.yaml | 0.0 |
| `runtime.device` | configs/t4.yaml | cuda |
| `runtime.precision` | configs/t4.yaml | fp32 |
| `scene.id` | configs/scenes/scene_a.yaml | scene_a |
| `scene.manifest` | configs/scenes/scene_a.yaml | `../../data/scene_a/manifest.json` |
| `output.root` | configs/scenes/scene_a.yaml | `../../outputs` |

> 说明：`resolved_config.yaml` 里的绝对路径是**解析结果**，`config_sources.json` 里的
> `raw_value` 是**配置文件原文**，两者不矛盾（例如 `weights_manifest` 原文
> `../assets/weights.json` 相对 `configs/base.yaml` 解析后为 `/workspace/assets/weights.json`）。
> 完整 JSON 见 `outputs/scene_a/20261128T024536Z_16f7b9aa38ae/config_sources.json`。

## 5. 三个必答问题

### 5.1 `point_sources.npz` 的 `source_observation_index` 是什么？是否为像素坐标？

**不是像素坐标**，它是「该点在原始 sparse view 中的 0-based 行号」：
`source_image_index`（第几张图）+ `source_observation_index`（该图内第几行）
可以定位回 `SparseGA` 返回的逐图点数组中的具体一行。
`standard_result.json` 的 `source_observation_index_meaning` 字段原话为
`zero-based row in each original sparse view; not a pixel coordinate`。

像素坐标是另一个字段 `source_pixels_xy`（`float64` 存储的整数坐标，
位于处理后的 384×512 图像坐标系；`availability.source_pixels_xy.status = available`，
其 basis 是 `SparseGA` 构造时的真实 anchor 像素，而非上游双线性采样点）。
过滤时只删行、不重新编号，因此该行号始终指向原始点；
npz 里的 `view_mask_000` / `view_mask_001` 标出哪些点属于哪张图。

### 5.2 `cameras.json` 的 `scale_status` 是什么值？意味着什么？

值：**`unverified`**。

含义：单目多视重建只恢复出相对尺度，没有真实长度基准，也没有外部标定/度量信息参与，
因此输出坐标只有“相对比例”的意义 —— 不能用米/厘米解释，也不能做绝对尺寸测量。
工程上如实标注为未验证，而不是伪造单位。

### 5.3 `standard_result.json` 的 `availability.point_confidence` 是什么状态？为什么？

状态：**`unavailable`**，原因为
`No validated per-observation reconstruction confidence was supplied`。

原因：当前后端（`mast3r_sparse_ga`）不输出可校验的**逐观测点置信度**，
规范化阶段也就拿不到某个命名的置信度字段，过滤策略因此为 `confidence_strategy: disabled`：
只按非有限值过滤，不按置信度阈值删点。该限制同时记入 `reconstruction.json:limitations`。

## 6. 结论与口径

- 默认配置（complete 配对 / subsample 8 / matching_conf_thr 0.0 / fp32 / cuda）下，
  scene_a 稳定产出 2 相机、14734 点，全程 33.13 s，峰值显存 3.167 GiB（优化占 4.25 s）。
- **可重复性**：同配置第二次完整运行同样得到 14734 点、两个 final loss 完全一致
  （`0.00931589212268591` / `0.30670562386512756`），说明该链路在固定环境下是确定性的，
  可作为后续实验的对照基线。
- 本次 run 的 `verification` 三项均为 `false`
  （`real_gpu_pipeline_verified` / `M2_complete` / `geometry_quality_accepted`），
  `quality_review: not_yet_reviewed`。这些是工程自述的验收里程碑状态，不代表 run 失败；
  但也意味着**不能声称几何精度已通过验收**，后续对比只用同类可观测指标
  （点数、耗时、显存、loss、过滤比例）。
- 与仓库自带的历史参考 run（`20261010T205345Z_230967b3a998`：16328 点 / 3.168 GiB / 40.85 s）
  点数不同，原因是两次运行的 **scene_a 输入图片 sha256 不同**（历史 run 来自另一份数据），
  因此不与历史 run 横向比较，只与本文件第 2 节和第 6 节的本次基线对比。

## 7. 证据路径

    outputs/scene_a/20261128T024536Z_16f7b9aa38ae/
      run_manifest.json          # run 状态、阶段时间戳、产物清单、provenance
      reconstruction.json        # 峰值显存、后端耗时、final loss、配对统计、verification
      resolved_config.yaml       # 本次生效配置
      config_sources.json        # 字段来源与叠加顺序
      pair_graph.json            # 配对边与图哈希
      standard_result.json       # 规范化结果、availability、filtering
      artifacts/
        scene.ply                # 二进制小端 PLY（double xyz + uint8 rgb）
        cameras.json             # K_processed、T_world_from_camera、scale_status
        point_sources.npz        # 观测来源索引与像素、逐图 view_mask
        artifacts.json           # 点数/相机数/读回校验结果