# PREDICTIONS.md — scene_b 诊断预期（执行前写定）

> **本文件 §1–§6 在运行 `scene_b` 之前写定，之后不修改**（时间线见 §8）；§7 对账表是执行后填写的。
> 如需事后修正，另起 `## 附：事后补充（时间戳）`。
> 写定依据：commit `2ec74dd`（分支 `submission/董志豪`）+ 已完成的 scene_a 基线
> `outputs/scene_a/20261128T024536Z_16f7b9aa38ae`（14734 点 / 2 相机 / 3.167 GiB / 33.132 s）。
> 口径：本文的数值是**量级先验**，不是硬指标。判定以“方向性变化 + 是否越过阈值”为准，
> 单个数落在区间外只算“偏差”，不算“反证”；只有越过第 5 节判定树里的阈值才记为反证。

---

## 1. 诊断对象

`scene_b`：7 张静物图（`handheld_capture_7_views`），配置为链式显式配对 + subsample 4。
`configs/scenes/scene_b.yaml`：

    1: schema_version: 1
    2: extends: [../base.yaml, ../t4.yaml]
    5: scene: {id: scene_b, manifest: ../../data/scene_b/manifest.json}
    8: pairing:
    9:   strategy: explicit          ← 与 scene_a 不同点 1
    10: backend:
    11:  subsample: 4               ← 与 scene_a 不同点 2

`data/scene_b/manifest.json` 的 `pairing.explicit_edges` 是 6 条链
（01-02, 02-03, 03-04, 04-05, 05-06, 06-07），无 `order_semantics`。

### 1.1 与 scene_a 的四处差异

| 维度 | scene_a（基线） | scene_b | 受影响的代码 |
|---|---|---|---|
| 图数 | 2 | 7 | pairing / sparse_ga MST / normalize |
| 配对策略 | complete（1 条边） | explicit（6 条链式边） | `pairing.py:192-233`、`pairing.py:126-134` |
| subsample | 8 | 4 | `sparse_ga.py` 锚点密度、`mast3r.py:292-347` |
| 图像内容 | 2 张 AI 生成 | 7 张 AI 变体（视差极小） | 匹配质量本身 |

### 1.2 执行前已算出的确定值（纯 CPU，已在本机核对）

| 量 | explicit（B0 预期值） | complete（E2/E3 预期值） |
|---|---|---|
| 逻辑边 | **6** | **21** |
| 有向项（=2×边） | **12** | **42** |
| `pair_graph.json:graph_hash` | `0a68c05b0ff5a3e1e06110f7e86d3c39fd77f70fda4afba017d5ad6d910697c8` | `c13a3689d58e3cab53a450a2ca071c02e6f3fa8aa1bb0514454d30f18adb0362` |
| `preflight.json:expected_directed_pair_count` | 12 | 42 |

> 方法可靠性已验证：用同一段代码对 `data/scene_a/manifest.json` + complete 算出的哈希是
> `67284398e1288bf4c8bddef4f489a3ad16c12c434850ff3d38c10c5681c2227f`，
> 与 BASELINE 那次 run 的 `pair_graph.json:graph_hash` **完全一致**。
> 因此上表两个哈希是 B0/E2/E3 必须对上的硬预测值。

**另一条硬结论**：`sequential_window` 在 scene_b 上不可用 —— manifest 没有
`order_semantics: capture_sequence`，`pairing.py:219-220` 会直接
`raise PairingError('sequential_window requires manifest capture_sequence; no order is inferred')`。
且 manifest 的 sha256 受保护不能改。**所以“修复”只有两条路：改成 complete（仅改配置），或改代码。**

### 1.3 起作用的代码路径（后续定位的落点清单）

- `pairing.py:192-233` `build_pair_graph`：`i>j` 生成边，explicit 只保留 `explicit_edges` 里的组合。
- `pairing.py:126-134` `directed_items`：每条边先给「大 index → 小 index」，再接整块反向 ⇒ 12/42 个有向项。
- `entry.py:151-152`：preflight 写入 `expected_directed_pair_count = 2*edges` 与 `expected_pair_graph_hash`。
- `mast3r.py:292-347` `reconstruct`：必须正好抓到 2 条 `>> final loss`，否则
  `BackendError('Optimizer loss check failed; inspect reconstruction_optimizer.log')`。
- `sparse_ga.py:431-477` `optimize_loop`（含本地补丁的 Adam 去重 / 终端快照）；
  `sparse_ga.py:343` `matching_conf_thr` 只决定某条边是否参与 `loss_3d`。
- `sparse_io.py:157-207` `extract_sparse_scene`：逐视图 `0 <= x < W, 0 <= y < H` 的界检查。
- `results.py:109` `transform = inv(poses[0])`：以 manifest 第一张图为标准世界原点。
- `image_loader.py:70-103`：1448×1086 → 384×512（`half_height = 3*half_width//4`）。

---

## 2. 假设（H → 预期观测 E）

> 每条都写成「如果是 H，那么应该观察到 E」，并给出**能把它与其它假设分开**的实验。

### H0 — 无缺陷，scene_b 只是“更大更难”

- 机理：pipeline 行为正确，差异全部来自输入规模与参数密度。
- **若是 H0，则应观察到 E**：B0 `status: succeeded`；两个 loss 有限且 fine 与 coarse 同量级；
  `per_image_observation_counts` 呈“两端少、中间多”的钟形；complete 版点数按边数比例上升
  （约 3–4 倍）而不是“从不能用变成能用”；focal 漂移 <15%；无 NaN。
- 区分实验：E1/E2/E3 全跑，观察改善是否只是配置预期内的量级变化。
- 反证：出现 NaN / 非正焦距 / 某图观测数 0 / complete 版相对 explicit 出现阶跃式质量改善。

### H1 — 链式 explicit 拓扑让优化约束过少（`configs/scenes/scene_b.yaml:9`）

- 机理：链上每个视图只有 1–2 个邻居，MST 只能在链上选边；`loss_2d` 的 2D 重投影只覆盖相邻对，
  长程一致性没有约束；两端视图只有一条边，位姿/深度尺度最容易漂。
- **若是 H1，则应观察到 E**：B0 点数 ≈ 6 对 × 2 视图 × 单对锚点数，
  subsample 4 口径下 **2.5e5–4.0e5**；`per_image_observation_counts` 明显不均
  （两端约中间的一半）；换 complete（E3）后点数升到 **2e5–4e5@8 / 8e5–1.5e6@4** 量级、
  焦距漂移与 loss 稳定性改善、`graph_hash` 变成 `c13a3689…`。
- 区分实验：**E3**（只改拓扑，subsample 保持 8，与 scene_a 基线同参数可比）。
- 反证：complete 版点数不升、或质量更差（发散/更差的过滤）、或 B0 与 E3 的点云几何无差别。

### H2 — subsample=4 在 7 图下资源/密度失衡（`configs/scenes/scene_b.yaml:11`）

- 机理：锚点密度 ∝ 1/subsample²，4 比 8 多约 4 倍约束；迭代代价随之上升，
  也可能因为“约束更密但都落在近重复视图上”而放大几何不一致。
- **若是 H2，则应观察到 E**：B0 的 `peak_allocated_gib` 高于基线 3.167 GiB（预测 3.5–6 GiB），
  `backend_reconstruct` 耗时是基线 4.23 s 的 6–40 倍（预测 **40–160 s**）；
  E1（subsample 8）后峰值与耗时下降、点数降到约 1/4。
- 区分实验：**E1**（只改 subsample）。
- 反证：E1 的峰值/耗时与 B0 基本相同（说明规模不是主因），或 E1 质量明显变差。

### H3 — 数据本身不可靠（AI 变体、视差极小、细节互相矛盾）

- 机理：7 张是同一静物的 AI 变体，贴纸位置/文字细节在几张之间不一致；小基线 + 近重复视角
  会让三角化深度不稳定，或把“同名物体”匹配到一起。
- **若是 H3，则应观察到 E**：probe（E4）相邻对 `raw_unique_reciprocal_count` 很高（>5e3）
  但置信度分布宽/低；complete 版（E2/E3）**更差**（更多低质量对进入优化）；
  点云出现深度爆炸（PLY 的 z 跨度超过中位数 1e3 倍），或 `filtering` 大量丢弃。
- 区分实验：**E4**（probe 观测，不跑优化器）+ 比较 E3 与 3 图子集。
- 反证：probe 匹配数量与置信度都健康，且 complete 版明显更好。

### H4 — 适配层在多视图下的顺序/索引假设不成立

- 机理：`directed_items` 的“大→小 + 整块反向”顺序、`SparsePixelCapture` 对 anchors 的假设
  （`sparse_pixels.py:44-86`）、`extract_sparse_scene` 的 `true_shape` 界检查
  （`sparse_io.py:157-207`）都隐含不变量；>2 图时若有一处索引错位就是硬错误或某图 0 点。
- **若是 H4，则应观察到 E**：hard fail，traceback 落在上述文件；或
  `per_image_observation_counts` 里出现 0；或 `SparsePixelCapture` 报颜色/shape 不符。
- 区分实验：读 B0 的完整 traceback 与 `run_manifest.json:error`；若 E1/E2/E3 **同在那一行失败** ⇒ H4。
- 反证：B0 成功且每图点数 >0。

### H5 — vendor 本地补丁在多视图/多迭代下失真（`sparse_ga.py:435-438/469-477/504`）

- 机理：补丁改了 Adam 参数按 `id()` 去重、no_grad 后的终端几何快照、以及
  `K = (res_fine or res_coarse)['intrinsics']`；视图变多时若去重误合并了仍需更新的参数，
  或快照与优化器状态不一致，就会出现焦距漂移、loss 抖动甚至 NaN。
- **若是 H5，则应观察到 E**：`reconstruction_optimizer.log` 里 `Final focals` 相对
  `init focals` 漂移 >50% 或出现非正/NaN；第二个 `>> final loss` 明显大于第一个；
  或直接触发 `Optimizer loss check failed`；同样参数跑 3 图（scene_c 数据）却正常。
- 区分实验：读 log；用同参数跑 3 图对比。
- 反证：焦距漂移 <10%、loss 单调下降、3 图与 7 图行为一致。

### H6 — 配置合并/覆盖冲突（我原先的第一怀疑）

- 机理：`extends` 链把 base 的 `subsample: 8` 覆盖成 4 时，其它字段可能也被意外覆盖；
  或 `--set` 未生效；或 `weights_manifest` 仍指向旧机器路径。
- **若是 H6，则应观察到 E**：B0 的 `resolved_config.yaml` 与 `scene_b.yaml` 预期不符
  （如 `subsample` 仍是 8、`strategy` 仍是 complete）；`config_sources.json` 里某字段
  的最终来源不是预期文件。
- 区分实验：**E0**（纯静态，读产物，不占 GPU）。
- 反证：`resolved_config.yaml` 与 `scene_b.yaml` 完全对应 ⇒ H6 排除。

---

## 3. 实验矩阵

| 编号 | 目的 | 命令（在 `/workspace`，用 `--set` 不改仓库文件） | 变的是 |
|---|---|---|---|
| **B0** | 默认现场 | `python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml` | — |
| **E0** | 静态台账 | 读 B0 目录里的 `resolved_config.yaml` / `config_sources.json` / `pair_graph.json` / `preflight.json` | 无 |
| **E1** | 只改 subsample | 上面命令加 `--set backend.subsample=8` | subsample |
| **E3** | 只改拓扑（再叠 subsample） | 上面命令加 `--set pairing.strategy=complete --set backend.subsample=8` | strategy |
| **E2** | complete + 4（最重，最后跑） | 上面命令加 `--set pairing.strategy=complete` | strategy |
| **E4** | 匹配质量观测（不跑优化器） | `python /workspace/diag_probe.py` | 无 |

顺序：**B0 → E0 → E1 → E3 → E4 → E2**（E2 最可能超时/显存吃紧，放最后）。
每次运行前先 `git status --short` 确认工作树只有预期的 `assets/weights.json` 改动。

---

## 4. 逐实验的数值预期

| 量 | B0（explicit,4） | E1（explicit,8） | E3（complete,8） | E2（complete,4） |
|---|---|---|---|---|
| `status` | succeeded（H0/H1/H2/H3/H5），或 failed（H4） | succeeded | succeeded | succeeded 但可能很慢 |
| camera_count | 7 | 7 | 7 | 7 |
| 逻辑边 / 有向项 | 6 / 12 | 6 / 12 | 21 / 42 | 21 / 42 |
| `graph_hash` | `0a68c05b…`（硬预测） | `0a68c05b…` | `c13a3689…`（硬预测） | `c13a3689…` |
| 总点数 | 2.5e5–4.0e5 | 6e4–9e4 | 2e5–4e5 | 8e5–1.5e6 |
| 每图观测 | 钟形，端点≈中间的一半 | 同结构，约 1/4 | 接近均匀 | 接近均匀 |
| 峰值显存 | 3.5–6 GiB | 3.2–5 GiB | 3.5–6 GiB | 4–8 GiB（OOM 概率低） |
| `backend_reconstruct` | 40–160 s | 10–50 s | 40–150 s | 150–600 s |
| 端到端 | 60–190 s | 30–80 s | 60–180 s | 180–650 s |
| 两个 final loss | 有限，量级 1e-2 与 1e-1 | 同 | 同 | 同 |
| `filtering.removed_*` | 0 | 0 | 0 | 0 |

**越界即判定**（这些才是我认可的“反证”）：

- 任一 loss 为 nan/inf 或触发 `Optimizer loss check failed` ⇒ 指向 H5/H4。
- 任一图观测数 = 0 ⇒ H4。
- `graph_hash` ≠ 上表值 ⇒ 配对没按预期走（H4/H6，且必须查 preflight 的 expected 值是否一致）。
- `peak_allocated_gib` 达到 15+ GiB 或 OOM ⇒ H2 升级为“资源不可行”。
- 焦距 `Final focals` 相对 `init focals` 漂移 >50% ⇒ H5。

---

## 5. 判定树（结果组合 → 结论指向）

1. **E3 明显好于 B0，E1/E2 只有一个也变好** ⇒ 差异来自被改的那个单变量，
   按 E1/E2 归因到 subsample 或 topology，根因行 = `scene_b.yaml:11` 或 `:9`。
2. **E3 与 B0 同样失败、且失败行相同** ⇒ 配置无关，去 H3/H4/H5
   （再用 E4 的匹配分布区分“数据不行”与“代码用错数据”）。
3. **B0 成功且 E3 与 B0 只有量级差异** ⇒ H0，结论写“scene_b 配置可跑通，
   差异是规模效应”，并把“变差”量化为具体指标而不是“看起来更糊”。
4. **`resolved_config.yaml` 与 yaml 不符** ⇒ H6，且在 E0 就能定案。
5. **probe 里某几对 raw <500 且对应视图点数为 0/极低** ⇒ H3 具体到“哪一对”数据，
   此时根因不是某行代码，而是**输入本身**，结论要老实写“不可修复只能规避”。

---

## 6. 执行前的先验排序（我押什么）

1. **H1 + H2 之一或组合（约 45%）**：scene_b 与 scene_a 的差别全部写在 `scene_b.yaml:9` 与 `:11`，
   而这两行的取值又直接决定约束数量与优化难度；如果 B0 只是“点更多、更慢、
   位姿更飘”，那就是这两行的组合效应。
2. **H0（约 20%）**：7 张近重复视图本来就能匹配得很好，pipeline 没坏，只是“看起来差不多”。
3. **H3（约 20%）**：AI 变体的细节矛盾会让“点数很多但几何很平”，
   这种情形下 complete 反而更糟 —— 这是最容易把人带偏的陷阱。
4. **H4（约 10%）**、**H5（约 5%）**：只有出现硬错误/NaN 才成立。
5. **H6（<5%）**：配置链路我自己核过（1.2 节的哈希是按实际代码算的），
   但“你原先怀疑配置文件”的方向**不算错**：差异确实全在 `scene_b.yaml:9` 与 `:11`，
   错的是把它理解成“冲突”而不是“取值本身”。

---

## 7. 对账表（执行后填写，不得回改上文）

| 实验 | run_id | 实测关键值 | 与第 4 节预期 | 一致？ | 说明 |
|---|---|---|---|---|---|
| B0 | `20261128T060939Z_89ca188283fb` | 354140 点；per_image `[33272,65992,59716,54294,54069,56784,30013]`；3.2581 GiB；30.34 s；loss `[0.022824, 0.885462]`；6/12 | 点数 ✅ 落在 2.5e5–4.0e5；观测形状 ✅ 端点/中间 0.54；峰值略低于 3.5–6；后端 30.3 s **低于 40–160 的下限** | 部分 | 点数、形状、哈希全中；成本高估约 2× |
| E0 | （无 run） | `preflight.expected_pair_graph_hash` 与手算一致：B0/E1=`0a68c05b…`、E2/E3=`c13a3689…` | 逐字命中 | ✅ | 配置确实生效，H6 排除 |
| E1 | `20261128T061147Z_5c901a9fe89a` | 117830 点；`[9924,20064,19682,19281,19047,19570,10262]`；3.2575 GiB；15.60 s；6/12 | 点数预期 6e4–9e4，实测 1.18e5 **偏高 1.3×**；耗时 15.6 s ✅ | 部分 | 密度变了，缺陷形状没变（`focal_cv` 2.67%、03→04 基线 0.0914）⇒ H2 否 |
| E3 | `20261128T061354Z_458f18cc7efb` | 405464 点；`[57543,58235,57875,59528,55834,58847,57602]`；3.2603 GiB；43.35 s；21/42 | 点数 4.05e5 ✅（区间上限）；观测均匀 ✅；耗时 43.4 s ✅（40–150 内）；`focal_cv` 1.46% | ✅ | 拓扑修复有效 ⇒ H1 成立 |
| E4 | （无 run） | 8 对 raw 9308–10262、`conf_mean` 0.79–1.37、`conf_min` 0.18–0.34；跨链对 01-04=10083、01-07=9557 | 预期“全部有匹配且量级相当” | ✅ | H3 排除：跨链对与相邻对同级 |
| E2 | `20261128T061738Z_f2c06f5194a0` | 1221896 点；`[162503–184396]`；3.2609 GiB；78.81 s；21/42 | 点数 1.2e6 ✅（8e5–1.5e6）；耗时 78.8 s **低于 150–600 的下限** | 部分 | 成本再次高估约 2×；**峰值显存几乎不随点数变**（3.2575→3.2609） |
| 修复后 | `20261128T064710Z_0c063a9614df` | 405464 点；`[57543,58235,57875,59528,55834,58847,57602]`；3.2603 GiB；43.34 s；21/42；`config_semantic_hash ea71300c…` | 与 E3 逐位一致 | ✅ | 证明"写进文件"的修复 = E3 的 effective config |

对账备注（不回改上文，只记录偏差归因）：

- 两处“不一致”都是同一方向：**我把 T4 的吞吐估低了约 2×**（B0 30.3 s、E2 78.8 s 都落在预期下限之外）。
  这与拓扑/数据无关，也不影响结论（结论用的是点数形状、`focal_cv`、`cam_steps` 这些“形状量”，不是阈值量）。
- 峰值显存三档几乎不动（3.2575 / 3.2581 / 3.2603 / 3.2609 GiB）⇒ 显存由模型与激活决定，
  不由边数或点数决定；这条对任务 4 的“成本”部分直接可用。

---

## 8. 时间线（UTC，用于核对“先写预测、后跑实验”）

| 事件 | 时间（UTC） | 证据 |
|---|---|---|
| 本文件 §1–§6 写定 | B0 之前（见下方证据边界） | 内容性证据；**仓库内没有更早的提交** |
| 本文件首次进入仓库 | 与实验同属最终提交 | `deliver/PREDICTIONS.md` 的 mtime `2026-11-28T07:07:41Z` 是上传/复制时间，**不作为写作时间证据** |
| B0 开始 | `2026-11-28T06:09:39` | run `20261128T060939Z_89ca188283fb` 的 `run_manifest.json:started_at_utc` |
| E1 开始 | `2026-11-28T06:11:47` | run `20261128T061147Z_5c901a9fe89a` |
| E3 开始 | `2026-11-28T06:13:54` | run `20261128T061354Z_458f18cc7efb` |
| E4（probe，无 run 目录） | 在 E3 之后、E2 之前 | `diag_probe.py` 的终端输出顺序 |
| E2 开始 | `2026-11-28T06:17:38` | run `20261128T061738Z_f2c06f5194a0` |
| 修复后 scene_b | `2026-11-28T06:47:10` | run `20261128T064710Z_0c063a9614df` |
| 回归 scene_a | `2026-11-28T06:49:20` | run `20261128T064920Z_2e28b605e903` |

> **关于“先写后跑”的证据边界（如实说明）**：
>
> - 仓库里**没有**早于实验的独立提交 —— 本地稿在实验前写好，但入仓与实验同属最终提交；
>   `deliver/PREDICTIONS.md` 的 mtime 是复制/上传时间（07:07:41Z，晚于 B0 的 06:09:39Z），
>   因此**不拿 mtime 当证据**。
> - 可核查的是内容性质：
>   1. §1.2 的两个 `graph_hash`（`0a68c05b…` / `c13a3689…`）是执行前用
>      `pairing.build_pair_graph` 静态算出的常量，只由节点 id、manifest 与策略决定，**与是否跑过无关**；
>      四个 run 的 `preflight.expected_pair_graph_hash` 与 `pair_graph.graph_hash` 全部逐字命中。
>   2. §4 的区间预测**被实测部分否定**：B0 后端 30.3 s、E2 78.8 s 都落在预测下限（40–160 s、150–600 s）之外，
>      §7 如实记为“部分一致 / 成本高估约 2×”。事后补写的预测不会留下这种对自己不利的偏差。
> - §7 对账表在实验后填写，这是文档结构的一部分（表头已写明），不改变 §1–§6 的预测内容；
>   两处偏差的归因写在 §7 备注里，判定树与最终结论未改动。

---

## 9. 任务 4 的关键实验预测（A1–A3，边做边追加）

> 这四条预测在 A1–A3 执行前随任务 4 的实验计划给出（核心是「阈值只换损失项、不动锚点」）；
> 当时只口头确认、没有单独入档，这里按原样补记，结果照实对账。

| # | 预测 | 依据 | 实测 | 一致？ |
|---|---|---|---|---|
| P1 | 改 `matching_conf_thr` 不改变锚点 ⇒ 点数、`per_image`、`graph_hash` 与 fixed **逐项相同** | `sparse_ga.py:343` 的 `matching_check` 只决定该边走 `loss_3d` 还是 `loss_dust3r`，不参与 `condense_data` 的锚点筛选 | A1 / A2 均 **405464 点**、`c13a3689…`、`per_image` 逐项相同 | ✅ |
| P2 | 阈值越高越慢（回退项比匹配项贵） | 回退项要在整幅视图上算深度损失 | 后端 43.348 → 44.861（+3.6%）→ 48.889 s（+12.9%） | ✅ |
| P3 | `thr=5.0`（所有边回退）时两个 loss 会明显下降，但**几何自洽度变差** | 回退项绕过 3D 匹配约束，目标函数换了 | loss 降 25% / 57%；`focal_cv` 1.46%→2.79%；点云第三奇异值 0.239→0.158 | ✅ |
| P4 | `subsample=16` 点数约为 8 的 1/4（10–13 万），耗时降幅明显小于 4× | 锚点 ∝ 1/subsample²；固定匹配成本不随 subsample 变 | 114614 点（≈1/3.54）、32.848 s（−24%） | ✅ |

> P3 是这轮最有价值的预测：只看 loss 会得出「thr=5 更好」的相反结论，而三个几何指标同时反向 ——
> 这也是 `EXPERIMENTS.md` §8 里「loss 不能当质量指标」那条结论的由来。
