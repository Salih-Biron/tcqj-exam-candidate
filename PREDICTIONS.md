# PREDICTIONS.md — scene_b 首次执行前的预测

> **本文件在任何 scene_b 运行之前写定**,并由 git commit 固定时间戳。
> 固定证据:`git log -1 --format='%H %cI' -- PREDICTIONS.md`
> 将被执行的命令:`python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml`
> 对账结果见 `DIAGNOSIS.md` 第 1 节。

## 0. 已知前提（来自 scene_a 基线与离线检查，不属于预测）

| 事实 | 来源 |
|---|---|
| scene_a:2 图、`subsample=8`、14,734 观测点（每图 7,367）、峰值 3.17 GiB、后端 6.74 s | `outputs/scene_a/20261128T025214Z_fbdc0de56d56/` |
| scene_b:7 图，`scene_b.yaml` 覆盖 `pairing.strategy=explicit`、`backend.subsample=4` | `configs/scenes/scene_b.yaml`、`config_sources.json` |
| 离线配对：6 条逻辑边 / 12 个有向项 / 1 个连通分量，图哈希前缀 `0a68c05b` | CPU 桥接实验（不加载模型） |
| 离线特征匹配：21 对 ORB+RANSAC 可解，inlier 650–1267，相邻帧 906–1122 | CPU 实验，`data/scene_b/` |
| 推论：scene_b 的困难**不是**"图像间重叠不足" | 上两行 |

## 1. 预测（每条都可被证伪）

| # | 预测 | 判定字段 | 命中判据 |
|---|---|---|---|
| P1 | 配对图为 6 条逻辑边、12 个有向项、1 个连通分量，图哈希前缀 `0a68c05b` | `pair_graph.json` | 四项全对 |
| P2 | 每图观测数 25,000–35,000，总点数 150,000–250,000 | `reconstruction.json: per_image_observation_counts`、`standard_result.json: point_count` | 落在区间内 |
| P3 | 峰值显存 6–10 GiB，不 OOM | `reconstruction.json: peak_allocated_gib` | 落在区间内且无 CUDA OOM |
| P4 | 后端耗时 40–90 s（不含加载），端到端 90–180 s | `reconstruction.json: reconstruction_seconds_excluding_model_load` | 落在区间内 |
| P5 | 7 台相机焦距相对离散度 < 3%（极差 / 均值） | `reconstruction_optimizer.log: Final focals` | < 3% 视为健康；> 5% 视为链式漂移 |
| P6 | 最终损失与 scene_a 同量级，不出现 NaN | `reconstruction.json: final_losses`、`reconstruction_optimizer.log` | 非 NaN 且同量级 |
| P7 | `scale_status = unverified`、`point_confidence = unavailable` 保持不变 | `standard_result.json` | 两字段同 scene_a |
| P8 | 过滤不剔除任何点：`removed_nonfinite = 0`、`retained_fraction = 1.0` | `standard_result.json: filtering` | 两项都对 |
| P9 | 7 个相机中心大致共线（链式扫描），相邻间距同量级；若某间距 > 中位数 5 倍，判该边退化 | `artifacts/cameras.json` | 目视/数值检查 |

### P2 的推导依据（写明假设，便于事后判断是否错在假设上）

scene_a `subsample=8` 时每图 7,367 个观测。若观测密度随 `1/subsample²` 放大，
`subsample` 8→4 应放大约 4 倍 → 每图约 29,500，7 图合计约 206,000。

**该推演本身是可错的**：若上游把 `subsample` 作用在别的环节（而非像素步长），
倍数就不是 4。**若实际值远离区间，先怀疑这条推导，而不是先怀疑代码。**

## 2. 若失败，按此顺序怀疑（预测的概率排序）

| 顺序 | 位置 | 预期症状 |
|---|---|---|
| 1 | `vendor/mast3r/mast3r/cloud_opt/sparse_ga.py` → `canonical_view` 断言 | `AssertionError`，某图从未以 img1 身份出现 |
| 2 | `src/reconlab/exporter.py` → `_validate` | `view_masks` 与 `source_image_index` 不一致的导出错误 |
| 3 | `src/reconlab/results.py` → `normalize_sparse_scene` | 拼接后长度不匹配 / 广播错误 |
| 4 | `src/reconlab/pairing.py` → `directed_items` | 边序或去重导致的有向项数异常 |

**共同特征**：2 图时不受影响，≥3 图才暴露。

## 3. 本文件的使用方式

- 执行后逐条对账：**命中写"命中"，未命中写"未命中 + 实际值 + 该差异说明什么"**
- 未命中不是失败；**未命中但没解释才是失败**
- 若出现预测之外的新现象，单独记入 `DIAGNOSIS.md` 的"计划外观测"

---

# 追加预测 —— scene_b 三条区分实验（执行前写定）

## 参照点（scene_b 首次运行，run 20261128T035549Z_beb7047c2b8e）

| 指标 | 值 |
|---|---|
| 点数 / 相机数 | 354,140 / 7 |
| 焦距离散度（极差/均值） | 初 4.20% → 终 **7.62%** |
| 最终 loss（粗/细） | 0.02282 / **0.88553** |
| 峰值显存 / 后端耗时 | 3.259 GiB / 26.15 s |

**修复判定标准（执行前定死）**：焦距离散度 **< 3%** 且 细损失 **< 0.5** → 视为该假设成立且修复有效。

## E1 — H1：链式配对缺少闭环约束

- 命令：`--set pairing.strategy=complete`（其余全部不变）
- 预期：逻辑边 6 → **21**，有向项 12 → **42**，连通分量仍为 1
- 预期：焦距离散度显著下降（**< 3%**），细损失下降（**< 0.5**）
- 预期：点数上升（每个图邻居数由 1~2 增至 6），耗时与显存上升但仍远低于 16 GiB
- **若未改善** → 排除 H1，漂移不是冗余度不足导致

## E2 — H2：subsample=4 引入过量匹配噪声

- 命令：`--set backend.subsample=8`（`explicit` 配对与其余不变）
- 预期：每图观测数约为 subsample=4 时的 **1/4**（总点数约 88k），显存与耗时略降
- 预期：细损失与焦距离散度**小幅变化，但不会低于 3% 判定线**（因为 H2 只影响匹配密度，不改变图的冗余度）
- **若显著改善** → H2 成立，且说明 4 比 8 更差（与"更密更准"直觉相反）

## E3 — H3：matching_conf_thr=0.0 实际不过滤

- 命令：`--set backend.matching_conf_thr=1.5`（`explicit` + subsample=4 不变）
- 预期：低置信对应被剔除，参与优化的点数下降
- 预期：细损失与焦距离散度**下降**；若 H3 是主因，应达到 < 3% / < 0.5
- 依据：`sparse_ga.py:768` 的 `if min_conf_thr` 对 0.0 走 falsy 分支 → `slice(None)`
- **若未改善** → 排除 H3，低置信匹配不是主要污染源

## E4 — 回归：修复后 scene_a 是否仍与基线一致

- 判定：以最终选定的修复配置重跑 scene_a，`point_count` 必须仍为 **14,734**、
  `camera_count` = 2、`scale_status` = `unverified`、`point_confidence` = `unavailable`、
  最终焦距仍约 `443.79 / 444.09`
- 若点数变化 → 说明修复影响了 2 图路径，需要在 DIAGNOSIS 中解释而非隐藏
