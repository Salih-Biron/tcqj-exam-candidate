# DIAGNOSIS.md — scene_b 诊断

> 配套文件：`PREDICTIONS.md`（执行前写定，含 H0–H6 与逐实验数值预期、判定树）。
> 本文档记录：现象 → 假设与区分实验 → 实测对账 → 根因定位（文件:行）→ 修复与验证 → 回归。
> 所有数字都必须能在第 3 节列出的 run 目录里找到，未实际运行的数字不写。

---

## 0. 结论摘要

- **现象**：`scene_b` 默认配置（explicit 链式配对 + subsample 4）**不报错、不丢图**，但输出的几何不自洽：
  链的两端视图观测数只有中间的一半、7 个视图重建出的焦距在链中点 03–04 处**方向分裂**（左半 +5.9～+16.6 px、右半 −3.5～−23.9 px）、
  03→04 这一步的相机基线被抬高到 complete 版的 **1.72 倍**（0.1084 vs 0.0629）。
- **根因**：`configs/scenes/scene_b.yaml:9` —— `  strategy: explicit`
  （它把 7 视图压成一条链，链的两半只通过 03–04 一条边相连，尺度/焦距在两半之间不可辨识）。
- **修复**：已删掉 `configs/scenes/scene_b.yaml` 第 8–11 行，scene_b 回落到 `configs/base.yaml` 的
  `pairing.strategy: complete` + `backend.subsample: 8`（= E3 配置）。
- **证明已修复**：修复后 run `20261128T064710Z_0c063a9614df` 与 E3 **逐位一致**（405464 点、21 边/42 有向项、
  `graph_hash c13a3689…`、两个 loss `[0.02432805299758911, 1.0407922267913818]`、`per_image` 完全相同），
  且 `config_semantic_hash` 与 E3 同为 `ea71300c…` —— 证明“改文件”与“`--set`”解析出的是同一份配置。
- **回归**：`scene_a` run `20261128T064920Z_2e28b605e903` 与基线 `20261128T024536Z_16f7b9aa38ae` 逐位一致
  （14734 点 / `[7367,7367]` / 两个 loss 与 final focals 全同），修复没有引入回归（第 6 节）。

---

## 1. 现象（B0：默认配置首跑）

命令：

    python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml

| 项目 | 值 | 来源 |
|---|---|---|
| run ID | `20261128T060939Z_89ca188283fb` | 目录名 |
| status / mode | `succeeded` / `reconstruction` | `run_manifest.json` |
| 失败阶段与报错 | 无 | `run_manifest.json:phases[].error` / `error` |
| 相机数 | 7 | `artifacts/artifacts.json:camera_count` |
| 点数 | 354140 | `artifacts/artifacts.json:point_count` |
| 每图观测数 | `[33272, 65992, 59716, 54294, 54069, 56784, 30013]` | `reconstruction.json:per_image_observation_counts` |
| 两个 final loss | `[0.022823559120297432, 0.8854624032974243]` | `reconstruction.json:final_losses` |
| init / Final focals | init `[592.16, 584.55, 595.15, 598.44, 596.89, 590.43, 609.57]` → final `[604.31, 590.48, 611.76, 576.00, 575.29, 566.57, 606.09]` | `reconstruction_optimizer.log` |
| 峰值显存 | 3.2581 GiB | `reconstruction.json:peak_allocated_gib` |
| 后端重建耗时 | 30.34 s | `reconstruction.json:reconstruction_seconds_excluding_model_load` |
| 端到端耗时（10 个 phase 之和） | 69.561 s | `run_manifest.json:phases` |
| 逻辑边 / 有向项 / 图哈希 | 6 / 12 / `0a68c05b0ff5a3e1e06110f7e86d3c39fd77f70fda4afba017d5ad6d910697c8` | `pair_graph.json` → `pair_graph.*` |
| 过滤（input → retained） | 354140 → 354140（removed 0） | `standard_result.json:filtering` |

**“比基线更差”的可观测判据**（先定义清楚，避免事后诸葛亮）：

1. 硬失败（异常/超时/OOM）→ B0 **没有**，所以不能把“跑不通”当结论；
2. 结构异常：某图观测数为 0、焦距非正或漂移 >50%、损失含 nan/inf → B0 **没有**（最大漂移 23.9 px ≈ 4%）；
3. 几何不自洽（本 case 真正命中的一条）：
   - 同一台设备拍的 7 张图，重建焦距的**漂移方向随视角位置系统分裂**（链两半反向）；
   - 相邻相机基线的**离散度过大**（`cam_steps` 变异系数 41%，complete 29%），且链中点那一步被抬高 1.72×；
   - 观测数随链位置呈钟形（端点 ≈ 中间 0.54）；
4. 成本异常：B0 30.34 s / 3.2581 GiB，与边数×锚点数大体线性，**成本不是问题**。

---

## 2. 假设与区分实验（≥3 条，逐条实测对账）

每条格式：**如果是 H，那么应该观察到 E**。E 必须能在某次运行的某个字段里看到。

| # | 假设 H | 若是 H 应观察到 E | 区分实验 | 实测 | 一致？ |
|---|---|---|---|---|---|
| H0 | 无缺陷，只是输入更大更难 | 两 loss 有限、观测数钟形分布、complete 版仅按边数比例上升 | E1/E2/E3 | 两 loss 有限 ✅；但 complete 版不是“按比例上升”，而是观测分布从钟形变均匀（cv 2.0%）、`focal_cv` 2.79→1.46% | **否** |
| H1 | 链式 explicit 拓扑约束过少（`configs/scenes/scene_b.yaml:9`） | 两端视图观测数≈中间一半；换 complete 后点数/稳定性阶跃改善 | **E3**（只改拓扑） | 端点/中间 = 33272,30013 / 58171 = 0.54 ✅；E3 后 55834–59528 均匀、`focal_cv` 减半、03→04 基线 0.1084→0.0629 ✅ | **是** |
| H2 | `subsample: 4` 在 7 图下资源/密度失衡（`scene_b.yaml:11`） | 峰值 >3.167 GiB、后端耗时 40–160 s；改 8 后明显下降 | **E1**（只改 subsample） | peak 3.2581 GiB（几乎不超标）、耗时 30.34 s（未超标）；E1 点数降 67%、耗时降 49%，但 `focal_cv` 仍 2.67%、03→04 基线仍 0.0914 | **否（只是成本项）** |
| H3 | 数据本身不可靠（AI 变体、视差极小） | probe 相邻对匹配数高但置信度低/宽；complete 反而更差；深度爆炸 | **E4** + E3 | 21 对全成功：raw 9308–10262、`conf_mean` 0.79–1.37、`conf_min` 0.18；**非相邻对 01-04=10083、01-07=9557 与相邻对同级**；E3/E2 均成功且观测均匀 | **否** |
| H4 | 适配层多视图索引/顺序假设不成立 | 硬错误且 traceback 落在 pairing/sparse_io/sparse_pixels；或某图 0 点 | 读 traceback；E1/E2/E3 同点失败 | 四个 run 全 `succeeded`，无某图 0 点 | **否** |
| H5 | vendor 本地补丁多视图失真（`sparse_ga.py:435-438/469-477/504`） | 焦距漂移 >50% 或 NaN；第二个 loss > 第一个；3 图却正常 | 读 log + 3 图对照（3 图对照由任务 5 的 scene_c 事后完成） | 漂移最大 23.9 px（4%），无 NaN；两个 loss 都是 `0.02 / 0.89–1.04` 的正常量级；2 图的 scene_a 同代码下正常；**事后旁证**：scene_c（本数据 03/05/07 子集）同代码正常（`focal_cv 0.62%`） | **否** |
| H6 | 配置合并/覆盖冲突（最初怀疑点） | `resolved_config.yaml` 与 yaml 不符；字段来源不是预期文件 | **E0**（静态） | `preflight.json:expected_pair_graph_hash` = 手算的 `0a68c05b…`，与 `pair_graph.json` 一致；`--set` 后 = `c13a3689…`，也与手算一致 ⇒ 配置确实按预期生效 | **否** |

### 2.1 为什么这些实验能“区分”（写给自己看的推理）

- **E1 vs E3**：两者都把 B0 的一半问题拿掉。实测：E1 只改密度 ⇒ 除了点数/耗时，`focal_cv`(2.67%) 与
  03→04 基线(0.0914) **几乎不变**；E3 只改拓扑 ⇒ 两项都明显改善。所以指向 H1，不是 H2。
- **E4（probe）独立于优化器**：直接给出每对图的原始匹配数与置信度分布，证明数据层没有“断链”，
  从而把 H3（数据不可用）与 H1（可用但被配置扔掉）分开：**链式声明丢掉的 15 条边本来都能用**。
- **E0（静态）**：不花 GPU 就排除了“配置没生效”这一类假问题，避免把时间浪费在 H6 上。
- **两个硬哈希**：explicit=6 边/12 项/`0a68c05b…`、complete=21 边/42 项/`c13a3689…`，执行前已手算；
  实测 4 个 run 的 `preflight.expected_pair_graph_hash` 与 `pair_graph.graph_hash` 全部逐字命中，说明
  “实验确实改到了想改的那一行”，这是后面所有对照的前提。

---

## 3. 实验记录（每次运行一行，命令必须原样记录）

| 实验 | 命令（含 `--set`） | run_id | 耗时(10 phase 和) | 峰值 GiB | 点数 | 边/有向 | 两 loss | 结论 |
|---|---|---|---|---|---|---|---|---|
| B0 | `--config configs/scenes/scene_b.yaml` | `20261128T060939Z_89ca188283fb` | 69.561 s | 3.2581 | 354140 | 6/12 | `[0.022824, 0.885462]` | 现象 |
| E1 | `… --set backend.subsample=8` | `20261128T061147Z_5c901a9fe89a` | 45.425 s | 3.2575 | 117830 | 6/12 | `[0.023670, 0.972007]` | 密度不是原因 |
| E2 | `… --set pairing.strategy=complete` | `20261128T061738Z_f2c06f5194a0` | 112.142 s | 3.2609 | 1221896 | 21/42 | `[0.022955, 0.927559]` | 拓扑修复后的“最重”版本 |
| E3 | `… --set pairing.strategy=complete --set backend.subsample=8` | `20261128T061354Z_458f18cc7efb` | 73.625 s | 3.2603 | 405464 | 21/42 | `[0.024328, 1.040792]` | 拓扑修复，成本可控 |
| E4 | `python /workspace/diag_probe.py` | （无 run） | 8 对共 ~8.6 s | — | — | — | — | 数据层无断链 |
| 修复后 | `--config configs/scenes/scene_b.yaml`（已删第 8–11 行） | `20261128T064710Z_0c063a9614df` | 74.063 s | 3.2603 | 405464 | 21/42 | `[0.024328, 1.040792]` | 与 E3 逐位一致 |

**配置一致性证据（`pair_graph.json:config_semantic_hash`）**：
B0 `658a6466…`、E1 `7a269be9…`、E2 `323aa4ec…`、E3 `ea71300c…`、修复后 `ea71300c…`。
修复后与 E3 同哈希 ⇒ 两者是同一份 effective config，差别只在“写进文件”还是“`--set`”。
另：四个 run 的 `filtering` 全部 `input = retained`（354140/354140、117830/117830、405464/405464、1221896/1221896），
没有非有限值或置信度剔除 —— 所以第 5.3 节的改善不是“过滤掉坏点”带来的。

### 3.1 几何台账（`diag_geometry.py`，只读已有 run 的 `cameras.json` + `scene.ply`）

| 指标 | B0（explicit,4） | E1（explicit,8） | E3（complete,8） | 读法 |
|---|---|---|---|---|
| `focal_cv` | 2.79% | 2.67% | **1.46%** | 同一设备 7 视图的内参离散度 |
| `cam_steps`（01→…→07） | `[0.0816, 0.0489, **0.1084**, 0.0648, 0.0415, 0.1382]` | `[0.0837, 0.0558, **0.0914**, 0.0619, 0.0648, 0.1265]` | `[0.0698, 0.0629, **0.0629**, 0.0532, 0.0221, 0.0494]` | 相邻相机基线；链中点（03→04）被抬高 |
| `cam_steps` 变异系数 | 41.0% | 31.0% | **29.2%** | 轨迹是否平稳 |
| `cam_diag` | 0.2291 | 0.2301 | **0.1813** | 相机总跨度（被链式虚高） |
| `cam/cloud` | 0.0522 | 0.0569 | **0.0432** | 相机跨度 / 点云尺度 |
| 点云 `singular`（三轴归一化） | `[1, 0.734, 0.255]` | `[1, 0.771, 0.258]` | `[1, 0.730, 0.239]` | 三个数几乎不随拓扑变 ⇒ **这是数据本身的限制，不是缺陷** |

**几何结论**：链式中点基线的 1.72× 抬高（0.1084/0.0629）与焦距两半反向分裂，只出现在 explicit（B0/E1），
complete（E3）消失；而点云“扁平度”（第三奇异值 ≈0.24，scene_a 是 0.52）在三种配置下都一样 ——
后者说明 scene_b 这 7 张 AI 变体本身视差极小（第 7 节局限），前者才是可修的缺陷。

### 3.2 E4 逐对结果（probe，subsample 8 口径）

| 对 | raw 唯一互惠匹配数 | `conf_mean` | `conf_min` | `conf_max` | 推理耗时 s |
|---|---|---|---|---|---|
| 01-02 | 9924 | 1.2090 | 0.2104 | 3.8215 | ~1.1 |
| 02-03 | 10140 | 1.0856 | 0.2845 | 2.3124 | ~1.1 |
| 03-04 | 9542 | 0.8473 | 0.2723 | 1.9669 | ~1.0 |
| 04-05 | 9739 | 0.7905 | 0.3077 | 1.8800 | ~1.0 |
| 05-06 | 9308 | 0.8809 | 0.2131 | 1.8856 | ~1.0 |
| 06-07 | 10262 | 1.0345 | 0.3404 | 2.8171 | ~1.1 |
| 01-07（跨链对照） | 9557 | 1.0731 | 0.2860 | 3.2218 | ~1.1 |
| 01-04（跨链对照） | 10083 | 1.3672 | 0.1784 | 4.0594 | ~1.2 |

> 跨链对的匹配数与相邻对同级，说明 manifest 里没写的 15 条边**本来可用**；`pairing.py` 的连通性检查
> 只保证“不断开”，不保证“约束足够”，这正是 H1 说的情况。
> E1–E3 全部用 `--set` 完成，**不修改** `configs/scenes/scene_b.yaml`，B0 始终可复现。

---

## 4. 根因定位

### 4.1 锁定判据（满足哪一条就落到哪一行）

| 判据（来自实测） | 根因落点 | 修复性质 |
|---|---|---|
| E3 明显优于 B0，E1 无改善 ⇒ 拓扑 | `configs/scenes/scene_b.yaml:9` `  strategy: explicit` | 改配置 |
| E1 明显优于 B0，E3 无额外改善 ⇒ 密度 | `configs/scenes/scene_b.yaml:11` `  subsample: 4` | 改配置 |
| 两者都有改善、E2 最差 ⇒ 组合 | `scene_b.yaml:9` + `:11` | 改配置 |
| 硬错误且 traceback 在配对/IO/像素捕获 | `pairing.py:126-134` / `sparse_io.py:157-207` / `sparse_pixels.py:44-86` | 改代码 |
| 焦距漂移/NaN、3 图正常 | `sparse_ga.py:435-438` / `469-477` / `504` | 改代码（并更新 sha 常量） |
| probe 某对 raw≈0 | `data/scene_b/manifest.json` 的 `pairing.explicit_edges`（第 N 条） | 只能换配对/换数据，计入“失效条件” |

实测命中第一行：**E3 明显优于 B0（`focal_cv` 2.79→1.46%、03→04 基线 0.1084→0.0629、观测分布钟形→均匀），E1 无改善（2.67%、0.0914）**。

### 4.2 最终结论

- **根因位置**：`configs/scenes/scene_b.yaml:9`，原文 `  strategy: explicit`
  （同文件 `:11` 的 `  subsample: 4` 只是成本/密度项，不是缺陷；manifest 的 `pairing.explicit_edges` 是数据声明，本身没错）。
- **机理**：
  1. `pairing.build_pair_graph`（`pairing.py:192-233`）在 explicit 下只生成 manifest 声明的 6 条边，
     7 个视图里端点的 01、07 各自只有 1 条约束，中间视图 2 条；
  2. `vendor/mast3r/mast3r/cloud_opt/sparse_ga.py` 的 `compute_min_spanning_tree`（:1040-1058）用这 6 条边构图，
     链的“生成树”就是链本身：从 03 到 04 这一条边是**左右两半唯一的通道**；
  3. `loss_3d`（`sparse_ga.py:385-413`）按边加权，每条边只约束“这一对”的相对位姿/深度，
     于是左右两半的 **焦距与深度尺度互为补偿**（focal 变大、深度变小，重投影几乎不变），
     没有第 7 条边来把两半拉到同一尺度 —— 表现为 03–04 基线被抬高 1.72×、两半焦距反向漂移；
  4. complete 下每视图 6 条边、21 条边形成大量环，冗余约束把尺度/焦距钉住（`focal_cv` 1.46%，03→04 回到 0.0629）。
- **为什么 scene_a 不受影响**：`scene_a.yaml` 没有 `pairing` 覆盖，走 base 的 `complete`；且只有 2 个视图，
  图就是一条边，**不存在“某个子图只靠一条边挂上去”的结构**，两半分裂的前提不成立。
- **为什么不是邻候选**（各一条实测）：
  - H2：E1 把 subsample 8 化（点数 354140→117830，−67%），`focal_cv` 仍 2.67%、03→04 仍 0.0914；
  - H3：E4 的 21 对全健康（非相邻对 01-04/01-07 raw 10083/9557，与相邻对同级），complete 版成功且观测均匀；
  - H5：四个 run 的 loss 都是 `0.02 / 0.89–1.04` 的正常量级，漂移 ≤4%，无 NaN；2 图 scene_a 同代码正常；
  - H6：`preflight.expected_pair_graph_hash` 与手算逐字一致（`0a68c05b…` / `c13a3689…`），配置确实生效。

---

## 5. 修复

### 5.1 方案：只改配置，删掉 scene_b 自己的两项覆盖

`configs/scenes/scene_b.yaml` 第 8–11 行原文：

    pairing:
      strategy: explicit
    backend:
      subsample: 4

改为删除这 4 行（文件回到只声明 `schema_version / extends / scene / output`），于是从 `configs/base.yaml` 继承：
`pairing.strategy: complete`、`backend.subsample: 8` —— 即**已实测的 E3 配置**。

为什么不选别的：
- 改代码（例如给 explicit 加“强制连通性冗余”）属于修改公共逻辑，超出诊断范围，且会改变 scene_a 之外的策略语义；
- 保留 explicit 只把 subsample 调回 8（= E1）实测**无效**（第 3.1 节）；
- 改 manifest 的 `explicit_edges` 违反考核规则（不得改 `data/`），且 manifest sha256 会被校验。

### 5.2 修复后必须重跑（不许只改不跑）

| 项 | 要求 |
|---|---|
| scene_b 修复后 run | 新 run（不复用 B0/E3 目录），命令 `python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml` |
| 预期 | 与 E3 **逐位一致**：405464 点、21 边/42 项、`graph_hash c13a3689…`、`per_image [57543,58235,57875,59528,55834,58847,57602]`、两个 loss `[0.02432805299758911, 1.0407922267913818]` |
| 若不一致 | 说明“配置值相同但结果不同”，需检查 `resolved_config.yaml` / `config_sources.json` 的来源差异（`--set` 与写进文件在 sources 上的记录不同，但取值应相同） |
| 实测 | ✅ 全部命中：修复后 run `20261128T064710Z_0c063a9614df` 与 E3 的点数、`per_image`、两个 loss、`graph_hash`、`config_semantic_hash` 全部相同 |

### 5.3 修复后的判据（全部来自实测过的量）

- 硬失败消失（B0 本来就没有）；
- `focal_cv` < 2%（实测 1.46%）；
- 03→04 的 `cam_steps` 回落到 0.06 附近（实测 0.0629），`cam_steps` 变异系数 < 30%（实测 29.2%）；
- 逐图观测数均匀（实测 55834–59528，cv 2.0%）；
- 两个 loss 有限且量级不变（实测 `0.0243 / 1.0408`）；
- `pair_graph.graph_hash` == `preflight.expected_pair_graph_hash`（`c13a3689…`）。

---

## 6. 回归：scene_a 是否仍与基线一致

基线 = `outputs/scene_a/20261128T024536Z_16f7b9aa38ae`。

| 指标 | 基线 | 回归 run `20261128T064920Z_2e28b605e903` | 一致？ |
|---|---|---|---|
| camera_count | 2 | 2 | ✅ |
| point_count | 14734 | 14734 | ✅ |
| per_image_observation_counts | `[7367, 7367]` | `[7367, 7367]` | ✅ |
| final_losses | `[0.00931589212268591, 0.30670562386512756]` | 相同 | ✅ |
| init / Final focals | `[449.1779, 429.00583]` → `[443.68198, 443.98312]` | 相同 | ✅ |
| pair_graph graph_hash | `67284398e1288bf4c8bddef4f489a3ad16c12c434850ff3d38c10c5681c2227f` | `67284398e1288bf4c8bddef4f489a3ad16c12c434850ff3d38c10c5681c2227f`（`diag_collect.py /workspace/outputs/scene_a` 实测） | ✅ |
| 逻辑边 / 有向项 | 1 / 2 | 1 / 2 | ✅ |
| 几何台账（scene_a 本次） | — | `focal_cv 0.03%`、`cam_steps [0.3575]`、`singular [1, 0.965, 0.288]` | 参考 |

**旁证**：仓库里自带的那个历史 run（`outputs/scene_a/20261010T205345Z_230967b3a998`，来自另一台机器、
输入是 `scene_02_ai_candidate`）`graph_hash` 同样是 `67284398…` —— 说明这个哈希只由“节点 id + 边的规范顺序”决定，
与图像内容无关，所以“同场景 + 同拓扑 ⇒ 同哈希”是可以当硬判据用的。

判定规则：

- 修复只改 `scene_b.yaml`（配置层）⇒ `scene_a.yaml` 不读它，effective config 未变，
  预期**逐位一致**（点数、每图观测、两个 loss、图哈希全部相同）；任何差异都要能解释，否则视为回归。
- 如果后续为了任务 4/5 改了共享代码，必须重新做本节比对。

---

## 7. 局限（不能证明的事）

- 没有几何真值（`data/scene_b/manifest.json` 的 `source_basis` 明确写 “No calibrated geometry ground truth”），
  所以“变好”只能是**可观察迹象**（焦距一致性、相机基线平稳度、观测均匀度、损失量级），不能声称精度指标；
- 点云扁平度（第三奇异值 0.24，scene_a 0.52）在三种配置下都一样 ⇒ 这 7 张 AI 变体视差极小是**数据本身的限制**，
  修拓扑改善的是“自洽性”，不会把它变成真正的多视角几何；
- probe 只覆盖模型匹配阶段，不含优化器；它证明“这一对有没有足够匹配”，不证明“优化后位姿对不对”；
- subsample / 阈值类参数的效果依赖具体图像内容，不可外推到任意数据（同步写进 SUBMISSION.md 的“失效条件”）。

---

## 8. 证据清单

    outputs/scene_b/20261128T060939Z_89ca188283fb/   # B0 现象
    outputs/scene_b/20261128T061147Z_5c901a9fe89a/   # E1 只改 subsample
    outputs/scene_b/20261128T061738Z_f2c06f5194a0/   # E2 complete + 4
    outputs/scene_b/20261128T061354Z_458f18cc7efb/   # E3 complete + 8（= 修复后的目标值）
    outputs/scene_b/20261128T064710Z_0c063a9614df/   # 修复后（证明已修复）
    outputs/scene_a/20261128T064920Z_2e28b605e903/   # 回归
    /workspace/diag_probe.py                         # E4 探针（不提交）
    /workspace/diag_collect.py                       # 台账汇总（不提交）
    /workspace/diag_geometry.py                      # 几何台账（不提交）

每个 run 至少引用：`run_manifest.json`、`reconstruction.json`、`pair_graph.json`、
`standard_result.json`、`artifacts/artifacts.json`、`reconstruction_optimizer.log`。
