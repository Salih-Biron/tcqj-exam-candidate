# SUBMISSION.md — 最终方案与复现

## 1. 交付物

| 文件 | 内容 |
|---|---|
| ENVIRONMENT.md | 机器、驱动、Python、torch、权重校验、环境问题记录 |
| BASELINE.md | scene_a 基线 run 与三个必答问 |
| PREDICTIONS.md | 执行前写定的 P1–P9 与 E1–E4 预测（含 commit 时间戳） |
| DIAGNOSIS.md | scene_b 三条假设、根因到行号、修复证明与回归 |
| EXPERIMENTS.md | subsample / matching_conf_thr 单变量对照与判据边界 |
| SUBMISSION.md | 本文件 |
| notes/ | 全部运行日志（含 dry-run 与一次失败运行） |
| outputs/scene_a,b,c/ | 各 run 的 metrics / artifacts / resolved_config / 点云 |

另附：改动过的代码 src/reconlab/backends/sparse_conf.py（新增）与
src/reconlab/backends/mast3r.py（两行），以及 scene_c 的完整产物。

## 2. 最终方案

配置层：不调任何超参数，全部沿用仓库默认。

| 字段 | 取值 | 出处 |
|---|---|---|
| preprocess.long_edge | 512 | base.yaml:3 |
| pairing.strategy | complete（a、c）/ explicit（b） | base.yaml:6、scene_b.yaml:8 |
| backend.subsample | 8（a、c）/ 4（scene_b.yaml:11 题设值） | 未改动 |
| backend.matching_conf_thr | 0.0 | base.yaml:16，未改动 |
| coarse_iterations / refine_iterations | 100 / 100 | base.yaml:12-13 |
| coarse_lr / refine_lr | 0.07 / 0.01 | base.yaml:14-15 |
| backend.shared_intrinsics | false | base.yaml:10 |

代码层：一处新增，不触碰 vendor。

- 新增 src/reconlab/backends/sparse_conf.py（ConfThresholdInjection）
- 修改 src/reconlab/backends/mast3r.py 两行：引入该类，并在
  reconstruct() 中用 injection.alignment 替换 capture.alignment

作用：把 backend.matching_conf_thr 真正注入为上游 prepare_canonical_data
的 min_conf_thr，使该配置项从"被接受但完全失效"变为"可用"。

默认取值下该修复行为中性（thr=0.0 仍走 slice(None)，见 DIAGNOSIS 第 4 节）。
最终方案不启用非零阈值，因为 E3b 显示 1.5 会砍掉 90.3% 的点并使
包围盒 z 轴塌缩 32.2%。

## 3. 三个场景的最终结果

| 场景 | 相机 | 点数 | 后端s | 峰值GiB | 粗/细损失 | 焦距离散（初→终） | 判定 |
|---|---|---|---|---|---|---|---|
| scene_a | 2 | 14,734 | 4.26 | 3.17 | 0.00932/0.30670 | 4.59%→0.07% | 收敛，健康 |
| scene_c | 3 | 55,580 | 8.68 | 3.256 | 0.02087/1.27713 | —→1.35% | 收敛，健康 |
| scene_b | 7 | 354,140 | 26.15 | 3.259 | 0.02282/0.88553 | 4.20%→7.62% | 发散，异常 |

scene_c 三相机焦距 [603.07, 603.60, 611.23]，极差 8.16 px；
每图观测 [18428, 18731, 18421]（极均匀）；包围盒 [2.2283, 1.4488, 2.7508]。
scene_c 未单独调参，沿用最终方案。

跨场景观察：焦距离散随相机数单调上升（2→0.07%，3→1.35%，7→7.62%）。
但三场景同时改变了相机数、环数与 subsample，因此这只是相关性，不是因果归因。

## 4. 干净环境复现

### 4.1 取代码

    cd ~
    git clone https://github.com/Salih-Biron/tcqj-exam-candidate.git
    cd tcqj-exam-candidate
    git checkout submission/wbin0698-bit

### 4.2 取权重并校验

    cd ~/tcqj-exam-candidate
    mkdir -p checkpoints
    wget -O checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth \
      "https://hf-mirror.com/camenduru/mast3r/resolve/main/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth"
    sha256sum checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth
    stat -c '%s' checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth

期望：大小 2754910614 字节，SHA256 以 e28f91b4 开头。
官方源实测约 32 KB/s 不可用；上述镜像实测 110–135 MB/s，SHA256 与官方一致。

### 4.3 指向权重

把 assets/weights.json 的 "file" 改为本地相对路径，"sha256" 不要动：

    "file": "../checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth"

file 必须相对 assets/ 解析且不能是绝对路径，否则入口抛 EntryError。

### 4.4 建虚拟环境

    cd ~/tcqj-exam-candidate
    python3 -m venv --system-site-packages .venv-reconlab
    source .venv-reconlab/bin/activate
    pip install -r requirements.txt

必须带 --system-site-packages：模板已预装 torch 2.10.0+cu128，
重装 torch 既费时又可能破坏 CUDA 匹配。

### 4.5 冒烟测试与正式运行

    source .venv-reconlab/bin/activate
    python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run
    python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml
    python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml
    python scripts/run_reconstruction.py --config configs/scenes/scene_c.yaml

每个场景生成 outputs/<scene>/<UTC 时间戳>_<哈希>/，内含 metrics.json、
artifacts.json、resolved_config.yaml、config_sources.json、scene.ply、
cameras.json、point_sources.npz 与运行日志。

### 4.6 复核

    python tools/proxies.py --run outputs/scene_c/<run 目录名>

tools/proxies.py 是本次新增的只读抽取脚本，仅转述既有产物，
不参与重建、不修改任何数字。本报告所有数字均可用它复核。

## 5. 改动说明

### 5.1 权重指针（必需）
assets/weights.json 的 "file" 由上游占位路径改为本地相对路径，
"sha256" 保持原值未动。未修改 checkpoints/ 内任何字节。

### 5.2 新增 src/reconlab/backends/sparse_conf.py
动机：backend.matching_conf_thr 透传到上游后只用于 sparse_ga.py:343 的
matching_check，而该判据仅决定每条边走 loss_3d 还是 loss_dust3r，
不删除任何对应点。真正过滤对应点的是 sparse_ga.py:768 的 min_conf_thr，
但 prepare_canonical_data 在 sparse_ga.py:139 被调用时从未传入它，
签名默认值 0 又是 falsy，于是 :768 恒走 slice(None)。
结果：该配置项在最常见的默认值下完全失效。

做法：复用既有 SparsePixelCapture（sparse_pixels.py:37-42）的同一机制 ——
按调用复制 alignment 的 __globals__，只在副本中替换
prepare_canonical_data 的查找目标来注入 min_conf_thr。
vendor 下文件字节、vendor 模块对象及其模块级 globals 全部不变，
故 sparse_io.py:16 与 mast3r.py:25 硬编码的 SPARSE_SOURCE_SHA256 与
VENDOR_MANIFEST_SHA256 校验仍然通过。

中性证明：thr=0.0 时注入值仍为 falsy，slice(None) 分支不变；
scene_a 修复前后逐位一致（DIAGNOSIS 第 4 节）。

### 5.3 新增 tools/proxies.py
只读抽取脚本，把 metrics.json / artifacts.json / resolved_config.yaml
转成一张表与一段可粘贴 JSON。不重算、不插值、不补默认值，
缺字段直接显示"未抽取"。

### 5.4 新增 .gitignore 条目
追加 .venv-reconlab/、work/、*.log，避免把虚拟环境与临时日志提交进仓库。

### 5.5 明确未做的改动
未修改 vendor 任何字节（含 sparse_ga.py）；未修改 data/ 任何图片或
manifest 的 sha256；未删除任何场景的图片，也未删除任何 run 目录；
未修改 checkpoints/ 权重；未调整任何默认超参数。

## 6. 失效条件

下列任一情形下，本方案与报告结论不再成立：

1. 相机内参不同。全部判据建立在"同一台相机拍摄同一场景、真实焦距相同"
   这一物理前提上。换成异构相机数据后焦距离散不再是异常信号，
   本报告的诊断与 matching_conf_thr 分析全部失效。
2. vendor 版本变化。行号（sparse_ga.py:343、768、139）与 globals 劫持
   机制均绑定当前 vendor/manifest.json 校验的版本，升级后需重新定位。
3. 上游修复了 min_conf_thr 的透传。若未来版本在 sparse_ga.py:139 直接
   传入 min_conf_thr，sparse_conf.py 的注入会与之冲突，应改为直接走配置。
4. matching_conf_thr 取非零值。本方案只在 0.0 下验证过中性；非零取值会
   改变点云范围（E3b：点数 −90.3%、包围盒 z −32.2%），不得沿用本报告数字。
5. shared_intrinsics: true。此时所有相机共用单一焦距参数，焦距离散按定义
   恒为 0%，判据彻底失效（不是变好，是尺子坏了）。
6. 规模外推。实验上限为 7 相机 / 354k 点。更多相机或更长链式图，
   漂移是否继续放大未经实测，不做外推。
7. 精度主张。三场景全部 scale_status=unverified、point_confidence=unavailable，
   无真值位姿，不声称任何绝对几何精度或米制尺度。
8. 单次运行。每个配置仅一次，无重复、无方差、无置信区间，秒级差异属噪声。
9. 硬件替换。峰值显存与耗时来自 Tesla T4 15GB + torch 2.10.0+cu128，
   换卡、换 torch、改精度后不可直接沿用。
