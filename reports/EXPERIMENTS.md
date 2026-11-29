# 参数实验记录

**最终保留 `subsample=8 / matching_conf_thr=0.0`。** `subsample=8` 在这组单次对照中后端耗时更短，代价是导出观测更少；阈值提高到 `0.1` 未改变本组导出文件，因此保留默认阈值。这是运行成本与输出一致性上的选择，不是几何最优结论。

## 测量口径

- 后端耗时取 `backend_result.json` 的 `reconstruction_seconds_excluding_model_load`：包括 sparse global alignment、像素捕获和设备同步，不含模型加载、提取和导出。
- 端到端时长由对应 `run_manifest.json` 的 `started_at_utc` 到 `ended_at_utc` 计算，表中标注为时间戳差值。
- allocator 峰值是模型加载后重置的 PyTorch allocator 峰值，不是显卡总显存。
- 所有运行的 `run_status.json` 为 `succeeded`，但所有质量验收标记均为 `false`。导出点数、loss、成功状态均不能单独证明几何质量或物理尺度。

## `backend.subsample` 单变量对照

两次解析配置的 `matching_conf_thr=0.0`，其余已核对的 backend 参数、运行代码指纹、数据/配对图一致；仅 `subsample` 不同。

| Run ID | 实际 `subsample` | `matching_conf_thr` | 后端秒 | 端到端秒 | allocator 峰值 GiB | 导出点数 | 状态 / 几何验收 | 产物索引 |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `20261127T124200Z_37a110d59563` | 4 | 0.0 | 26.043382 | 55.307047 | 3.259099 | 354,140 | `succeeded / false` | [索引](../outputs/scene_b/20261127T124200Z_37a110d59563/artifacts/artifacts.json) |
| `20261127T123857Z_d58f7fe018a0` | 8 | 0.0 | 16.141949 | 54.498558 | 3.258511 | 117,830 | `succeeded / false` | [索引](../outputs/scene_b/20261127T123857Z_d58f7fe018a0/artifacts/artifacts.json) |

## `backend.matching_conf_thr` 单变量对照

两次解析配置的 `subsample=8`，其余已核对的参数、实现来源、数据/配对图一致；仅阈值不同。

| Run ID | 实际 `subsample` | 实际 `matching_conf_thr` | 后端秒 | 端到端秒 | allocator 峰值 GiB | 导出点数 | 最终损失快照（coarse / refine） | 状态 / 几何验收 | 产物索引 |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| `20261127T123857Z_d58f7fe018a0` | 8 | 0.0 | 16.141949 | 54.498558 | 3.258511 | 117,830 | 0.0236700699 / 0.9719859362 | `succeeded / false` | [索引](../outputs/scene_b/20261127T123857Z_d58f7fe018a0/artifacts/artifacts.json) |
| `20261127T124329Z_00e999719f6d` | 8 | 0.1 | 15.640334 | 46.281407 | 3.258511 | 117,830 | 0.0236700699 / 0.9719859362 | `succeeded / false` | [索引](../outputs/scene_b/20261127T124329Z_00e999719f6d/artifacts/artifacts.json) |


## 产物对照与判定边界

- **配置：** 三轮完整配置就在各 run 的 `resolved_config.yaml`，逐字段来源见 `config_sources.json`，实际参数由 `preflight.json` 与 `backend_result.json` 复核。三轮均处理相同 7 张图，预处理像素、配对图、实现来源及权重指纹一致。
- **产物：** 三轮均导出 7 台相机，产物索引中的点数与坐标、RGB 对应、相机矩阵和点来源等读回检查均通过。阈值对照的 `scene.ply`、`cameras.json`、`point_sources.npz` 经 SHA256 复核逐字节一致；采样对照的三件文件均不同，观测数变化不等于几何变好。
- **质量与性能：** 读回验证的是导出完整性，不是几何正确性。缺少完整场景匹配指标、经验证的逐点置信度及独立的跨视图几何检查，不能判定几何更优。各档仅一次计时，不据此承诺稳定加速。
