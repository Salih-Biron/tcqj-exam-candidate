# SUBMISSION.md — 任务 5：迁移到 scene_c 与提交说明

> 提交分支：`submission/董志豪`
> 本文三部分：①干净环境下的完整命令序列；②本次改动及原因；③失效条件。
> 结论都对应实际跑过的 run（第 2.3 节有 run 索引）。

---

## 1. 干净环境命令序列

前提：Linux（考核环境是 Ubuntu + Tesla T4 16GB + CUDA 可用 + 系统 `python3` 为 3.11）。

```bash
# 1) 取代码。必须 git clone，不要用 zip/拖拽上传（换行符会变，见 §4 第 1 条）
git clone <repo-url> tcqj-exam-candidate
cd tcqj-exam-candidate
git checkout submission/董志豪

# 2) Python 环境（仓库里自带的 .venv/ 是别的机器的，不要复用）
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -U pip

# 3) torch 必须是 CUDA 版：requirements.txt 故意不写 --index-url，
#    直接 pip install -r 会装成 PyPI 的 CPU 版，之后 config 的 cuda 检查会直接报错
pip install "torch==2.4.1+cu121" "torchvision==0.19.1+cu121" \
    --index-url https://download.pytorch.org/whl/cu121
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
# 期望：2.4.1+cu121 12.1 True

# 4) 其余依赖（装完再验一次 torch 版本，防止被覆盖）
pip install -r requirements.txt
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"

# 5) 权重（仓库不跟踪，必须自己下）
mkdir -p checkpoints
curl -L -o checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth \
  https://download.europe.naverlabs.com/ComputerVision/MASt3R/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth
sha256sum checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth
# 期望：e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2
# 字节数：2754910614

# 6) 把 assets/weights.json 的 "file" 指向本机权重（相对 assets/ 的路径）
#    "file": "../checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth"
#    sha256 字段保持原值不动。不要写绝对路径（entry.py:50-58 会拒绝）
#    本提交分支里这一行**已经改好**；换机器时只需确认权重落在仓库根的 checkpoints/ 下

# 7) 冒烟：dry-run 只做 configuration + asset_validation，不加载模型
python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run

# 8) 三个场景正式跑
python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml
python scripts/run_reconstruction.py --config configs/scenes/scene_c.yaml
```

产物落在 `outputs/<scene_id>/<UTC>_<12hex>/`，其中 `run_manifest.json` 是总清单，
`artifacts/scene.ply` 是点云。每次运行都会打印「本次输出目录」。

> 关于路径：下面各 md 里出现的 `/workspace/...` 是本次验收机器上的**仓库根**（IDE 直接把工作区
> 放在 `/workspace`）。复现时目录名任意，只要命令在仓库根执行即可；
> `run_manifest.json` 里的路径会随机器变化，不影响结论。

---

## 2. 改动及原因

### 2.1 改动清单（只有两个文件，均不含代码）

| # | 文件 | 改动 | 原因 |
|---|---|---|---|
| 1 | `assets/weights.json` | `"file"` 由 `/workspace/OLD-INSTANCE/checkpoints/…` 改为 `../checkpoints/…` | 原值是**别的机器**的绝对路径；`entry._asset_path`（`src/reconlab/entry.py:50-58`）要求非空**相对**路径且 resolve 后仍在项目内，绝对路径直接 `EntryError`。`sha256` 字段不动 —— 它参与权重校验，改了会 `Checkpoint SHA256 mismatch` |
| 2 | `configs/scenes/scene_b.yaml` | 删掉第 8–11 行（`pairing.strategy: explicit` 与 `backend.subsample: 4`） | 任务 3 的诊断结论：explicit 链式拓扑让 7 视图在没有冗余约束的情况下分裂。详见 `DIAGNOSIS.md` §4 |

删除后 `scene_b.yaml` 回到只声明 `schema_version / extends / scene / output`，
于是从 `base.yaml` 继承 `pairing.strategy: complete` 与 `backend.subsample: 8`。

另外两类**不属于“改动”**的东西也在这个提交里：`deliver/` 下新增的 6 个 md（交付物），
以及 `outputs/scene_c/20261128T074622Z_d4f61711e8ee/`（任务 5 要求交付的场景产物）。
scene_a / scene_b 的 run 目录不提交（体积大、可由 §1 的命令复现，run_id 已列在 §2.3）。

### 2.2 为什么没有改代码

- 根因在**配置**：任务 3 的四个控制实验（E1 只改 subsample、E2/E3 只改拓扑）把"密度"与"拓扑"分开了，
  几何改善只跟着拓扑走（`DIAGNOSIS.md` §3.1、§4.1）。
- 改 `pairing.py` 或 vendor 的 `sparse_ga.py` 会改变**公共语义**（所有场景共用），
  且 vendor 文件带 sha256 常量（`sparse_io.py:16`、`mast3r.py:25`、`vendor/manifest.json`），
  改一个字节就要同步三处哈希，风险远大于收益。
- `data/` 的 manifest 与图像一个字没动（`git diff --stat data/` 为空），符合考核规则。

### 2.3 最终结果（三个场景，实际跑过的 run）

| 场景 | run_id | 相机/点数 | 后端 s | 10 phase 和 s | 峰值 GiB | 两个 loss |
|---|---|---|---|---|---|---|
| scene_a | `20261128T024536Z_16f7b9aa38ae` | 2 / 14734 | 4.232 | 33.132 | 3.1672 | `0.00931589212268591`, `0.30670562386512756` |
| scene_b | `20261128T064710Z_0c063a9614df` | 7 / 405464 | 43.341 | 74.063 | 3.2603 | `0.02432805299758911`, `1.0407922267913818` |
| scene_c | `20261128T074622Z_d4f61711e8ee` | 3 / 55580 | 8.622 | 37.833 | 3.2547 | `0.0208735354244709`, `1.2770334482192993` |

其它一致性证据：

- scene_a 回归 run `20261128T064920Z_2e28b605e903` 与基线**逐位一致**（点数、`per_image [7367,7367]`、两个 loss、focals 全同），
  `pair_graph.graph_hash` 都是 `67284398…227f`；
- scene_b 修复后 run 与 E3（`20261128T061354Z_458f18cc7efb`）**逐位一致**，
  `config_semantic_hash` 同为 `ea71300c…`；
- scene_c 的 `pair_graph.graph_hash = 02220ee5…`，与 `preflight.json:expected_pair_graph_hash` 逐字相同
  （3 图 complete = 3 条逻辑边 / 6 个有向项），说明 3 图场景的拓扑没有走样。

---

## 3. 迁移到 scene_c 的结果与解读（不调参）

`configs/scenes/scene_c.yaml` **一个字没改**：3 图、`complete`、`subsample 8`、`matching_conf_thr 0.0`。

| 指标 | scene_b（7 图） | scene_c（3 图） | 读法 |
|---|---|---|---|
| 相机 / 点 | 7 / 405464 | 3 / 55580 | 每图观测 `[18428, 18731, 18421]`，分布均匀 |
| 后端 s | 43.341 | 8.622 | 计费项按"有向对数 + 点数"缩放 |
| 峰值 GiB | 3.2603 | 3.2547 | 仍然与规模无关 |
| `focal_cv` | 1.46% | **0.62%** | 3 个视图的内参一致性更好 |
| 点云 `singular`（2nd, 3rd） | 0.730, 0.239 | **0.712, 0.322** | scene_c 的点云"更立体" |
| `cam_steps` | `[0.0698, 0.0629, 0.0629, 0.0532, 0.0221, 0.0494]` | `[0.0727, 0.0212]` | 3 图只有 2 步，第二步明显更短 |

为什么 scene_c 反而更自洽：`03/05/07` 是那 7 张里**相隔较远**的三张（`data/scene_c/manifest.json` 与
`scene_b` 里同名文件逐字节相同），基线更大、视差更足；而 scene_b 的 7 张里相邻两张几乎只差一点点视角，
点云本来就薄（第三奇异值 0.24，scene_a 是 0.52）。

**失效条件的直接体现**：`EXPERIMENTS.md` §4 那条成本模型（27 s + 4.19 s/10 万点，按 42 个有向项标定）
在 scene_c 上给 6.2 s，实测 8.62 s（+39%）。原因写在 §4.1：固定项里混了"每对匹配"和"每图 canonical 准备"两类成本，
3 图时后者占比被放大。所以**不要把这两个常数外推到不同图数**。

---

## 4. 失效条件

1. **换行符**：`vendor/` 与 `assets/weights.json` 的哈希是**按 LF** 声明的。
   在 Windows 上 `git clone`（`core.autocrlf=true`）会把文本文件转成 CRLF，`inspect_vendor_sources` 立即抛
   `Vendor manifest SHA256 differs from the inspected snapshot`。正确做法：只在 Linux 上 clone，
   或 `git config core.autocrlf false` 后重新 checkout。**不要为了"让哈希对上"去改代码里的常量。**
2. **权重路径**：`assets/weights.json:file` 必须是从 `assets/` 出发的相对路径且在项目内；
   绝对路径会被 `entry._asset_path`（`entry.py:50-58`）拒绝，指向项目外同样拒绝。
3. **拓扑前提**：把 scene_b 的 explicit 链改成 complete，前提是"这 7 张之间 21 对都能匹配上"
   （probe 实测 raw 9308–10262，跨链对与相邻对同级）。若换成图数更多、且存在**真正无重叠**的采集，
   complete 会让弱对污染整体，此时应退回 `explicit` / `sequential_window`，而不是硬套本方案。
4. **成本常数**：`≈27 s（42 个有向项）+ 4.19 s/10 万点` 只在"7 图 / 42 对"这一族里可信（残差 ≤2.3%）；
   6 对时实测偏高 39%（§3）。显存那一条（3.25–3.26 GiB 与规模无关）在 7 个 run 上成立，但也只到 1.22M 点为止。
5. **几何判据**：`focal_cv`、`cam_steps`、`singular` 都是**无真值可算的代用指标**，
   且 `focal_cv` 的前提是"同一相机、同一焦段"；混合相机/变焦数据下失效。
   全部结论只能到"自洽性"，不能外推成精度（manifest 明确写 `No calibrated geometry ground truth`）。
6. **模型/权重相关**：`matching_conf_thr` 的语义是"每对最大描述子置信度"，量纲由权重决定；
   换模型或换权重后阈值需重新标定。本数据上 `thr=5.0`（上游默认）明确更差（`EXPERIMENTS.md` §7），不要照搬上游默认。
7. **CUDA 硬依赖**：`runtime.device: cuda` 在无 CUDA 机器上直接失败，**没有 CPU 回退**
   （`mast3r.py`：`CUDA is unavailable; no CPU fallback`）。

---

## 5. 提交前自检

- [ ] `git diff --stat data/ checkpoints/` 为空（图像、manifest、权重一个字节都没动）
- [ ] `deliver/` 下 6 个文件齐全：`ENVIRONMENT.md`、`BASELINE.md`、`PREDICTIONS.md`、`DIAGNOSIS.md`、`EXPERIMENTS.md`、`SUBMISSION.md`
- [ ] 三个场景各至少一个 `succeeded` 的 run，run_id 与 §2.3 一致
- [ ] `outputs/scene_c/20261128T074622Z_d4f61711e8ee/` 已加入提交（任务 5 要求交付 scene_c 产物）
- [ ] `git status --short` 只剩可解释的未跟踪项（scene_a / scene_b 的 run 目录、工作区备份）
- [ ] 提交记录按任务分开（task1/2、task3、task4、task5），便于逐项核对

