# scene_b 诊断（7 图首跑）

本报告全部数字来自 CloudStudio Tesla T4 实跑，run_id 可溯源。

## 症状（scene_b 原参数 `20261129T103933Z_77dbe1d84d6e`）

| 症状 | 证据（run_id + 字段） |
|---|---|
| 首尾图观测数约为中间图的一半 | per_image_observation_counts = `[33272, 65992, 59716, 54294, 54069, 56784, 30013]`；首 33272、尾 30013，中间 54069–65992 |
| 链式配对下端点点数偏低 | 点数 354140；complete 对照（同 subsample）点数 405464 |
| 十阶段均成功，无 OOM / 无 SO(3) 检查失败 | status=succeeded，资源正常关闭 |

## 假设与区分实验

| 假设 | 如果是 H，那么应该观察到 E | 区分实验 | 实测证据（run_id） | 成立？ |
|---|---|---|---|---|
| H1：显存不足导致阶段失败 / 观测数异常 | 应出现 OOM、阶段失败、资源关闭异常 | 观察 scene_b 首跑状态与资源关闭记录 | `20261129T103933Z_77dbe1d84d6e`：succeeded，backend 资源 closed 无 error | **不成立** |
| H2：`matching_conf_thr` 阈值过滤掉低置信 pair，导致首尾观测少 | 提高阈值应显著改变观测数/点数 | E3(0.5)、E4(2.0) 与 E1 对照 | E3 `20261129T104226Z_6865f0b3b00f` 与 E1 `20261129T104034Z_605d4987a502` 逐位相同；E4 `20261129T104317Z_1e643facf9ed` 点数/观测同 E1（loss 变） | **不成立**（阈值并非首尾观测低的根因） |
| H3：`data/scene_b/manifest.json` 的链式 `explicit_edges`（01↔07 无直接边）导致端点缺少直接配对 | 改成 `pairing.strategy=complete` 后首尾观测数应升至中间图同量级 | complete 对照 E1 | `20261129T104409Z_5ba0d3ecc9bd`：观测 `[57543,58235,57875,59528,55834,58847,57602]`，首尾 ~57k，与中间同量级；点数 405464 | **成立** |

## 结论

- **根因**：`data/scene_b/manifest.json` 的链式配对声明（`pairing.explicit_edges` 只连相邻图，01↔07 无直接边），使首尾两张图缺少与中间图的直接配对边，观测数约为中间图的一半。
- **证据链**：原参数 scene_b 首尾观测 33272/30013 vs 中间 54069–65992（`20261129T103933Z_77dbe1d84d6e`）；改为 complete 后首尾 57543/57602，与中间 55834–59528 同量级（`20261129T104409Z_5ba0d3ecc9bd`）。该实验未改任何文件，只用 `--set pairing.strategy=complete`。
- **修复方向**：若端点精度敏感，应在 manifest 增加端点边或改用 `pairing.strategy=complete`；本工程红线禁止改 manifest，故交付中**不改文件**，仅给出此结论与区分证据。
- **回归**：scene_a 基线 `20261129T103853Z_3dabbfb83f40` 在所有实验前后均一致，未受对照实验影响。
- **SO(3) 检查**：本次 T4 实跑未出现 `Camera rotations must be proper rigid rotations`（`results.py:104` 的 1e-4 阈值全部通过），因此**未加** SVD 极分解投影，代码零改动。

## 与 S0 预测对账

S0 预测"不 OOM、首尾观测数低、端点漂移"——实测全部相符；预测"peak 数值远小于 16GB"因工程产物未记录 peak 数值字段而无法逐项核对，已如实标注（见 PREDICTIONS.md）。
