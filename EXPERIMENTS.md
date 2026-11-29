# 对照实验 E1–E4 + 拓扑实验

本报告全部数字来自 CloudStudio Tesla T4 实跑，run_id 可溯源。

## 实验矩阵（全部 status=succeeded，十阶段完成）

| 组 | 参数（--set） | run_id | losses (coarse, refine) | 点数 | per_image_observation_counts |
|---|---|---|---|---|---|
| scene_a 基线 | 默认 | `20261129T103853Z_3dabbfb83f40` | [0.0093159, 0.3066751] | 14734 | [7367, 7367] |
| scene_b 原参数 | 默认 | `20261129T103933Z_77dbe1d84d6e` | [0.0228236, 0.8856386] | 354140 | [33272, 65992, 59716, 54294, 54069, 56784, 30013] |
| E1 基准复跑 | `backend.subsample=8` | `20261129T104034Z_605d4987a502` | [0.0236701, 0.9719868] | 117830 | [9924, 20064, 19682, 19281, 19047, 19570, 10262] |
| E2 加密锚点 | `backend.subsample=4` | `20261129T104125Z_7878df372075` | [0.0228236, 0.8856386] | 354140 | [33272, 65992, 59716, 54294, 54069, 56784, 30013] |
| E3 阈值 0.5 | `backend.subsample=8` + `backend.matching_conf_thr=0.5` | `20261129T104226Z_6865f0b3b00f` | [0.0236701, 0.9719868] | 117830 | [9924, 20064, 19682, 19281, 19047, 19570, 10262] |
| E4 高阈值 2.0 | `backend.subsample=8` + `backend.matching_conf_thr=2.0` | `20261129T104317Z_1e643facf9ed` | [0.0236585, 0.8449715] | 117830 | [9924, 20064, 19682, 19281, 19047, 19570, 10262] |
| 拓扑 complete | `pairing.strategy=complete` + `backend.subsample=8` | `20261129T104409Z_5ba0d3ecc9bd` | [0.0243281, 1.0407772] | 405464 | [57543, 58235, 57875, 59528, 55834, 58847, 57602] |
| scene_c 迁移 | 默认（不单独调参） | `20261129T104529Z_6427247f53ca` | [0.0208735, 1.2770823] | 55580 | [18428, 18731, 18421] |

> 注：`--set` 一次只接受一个 `FIELD=VALUE`，多参数拆成多个 `--set`。peak 显存：本次工程产物的 run_manifest.json 未记录 peak 数值字段（resources 仅含 backend 资源项），如实留空，不作数值断言；全程无 OOM。

## 对照分析

- **默认值发现**：E2（`subsample=4`）与 scene_b 原参数**逐位相同**（losses、观测、点数全一致）→ 工程默认 `backend.subsample=4`，不是 8。E1 的 `subsample=8` 实际是"变稀疏"组。
- **E2 vs E1（密度）**：subsample 从 8 降到 4，点数 117830 → 354140（约 3 倍），观测数同比上升；refine loss 从 0.97199 降到 0.88564。即**更密锚点反而 loss 更低**，与"过密引噪"的直觉相反——在本工程数据下，更密锚点提供更多观测、优化下降更充分。注意：这只说明优化目标下降，**不能证明几何质量更好**（无真值评估，scale_status=unverified）。
- **E3 vs E1（阈值 0.5）**：逐位相同 → 0.5 未过滤任何 pair。结合 `availability.point_confidence=unavailable` 与 descriptor confidence 未校准（可能 >1），低阈值不产生可观测影响。
- **E4 vs E1（阈值 2.0）**：点数/观测与 E1 完全相同，但 refine loss 从 0.97199 变为 0.84497 → 高阈值未改变观测集合，但改变了 refine 阶段的加权/筛选行为。结论：阈值影响需分档描述，不能笼统说"无效"。
- **complete vs E1（拓扑）**：首尾观测从 9924/10262（E1，subsample=8）或 33272/30013（原参数，subsample=4）升至 57543/57602，与中间图（55834–59528）同量级；点数从 354140 升至 405464。根因锁定在 `data/scene_b/manifest.json` 的链式 `explicit_edges`（未改文件，用 `--set` 实验区分）。
- **scene_c 迁移**：3 图默认参数直接跑通，四件产物齐全，点数 55580，观测数三图接近（18428/18731/18421）。

## 数字来源

每个 run_id 对应 `outputs/<scene>/<run_id>/` 下的 run_status.json / reconstruction.json / run_manifest.json / artifacts/artifacts.json；汇总见 `/workspace/experiments_summary.log` 与 `compact.log`。
