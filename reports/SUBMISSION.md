# 复现步骤与交付边界

## 从干净环境开始

以下是在考核云端 Linux 环境的复现顺序；没有在本机运行重建。权重下载 URL 与 SHA256 以 `assets/weights.json` / 考生须知为准。

```bash
git clone https://github.com/Salih-Biron/tcqj-exam-candidate.git
cd tcqj-exam-candidate
git checkout -b submission/<你的名字>
# 创建 Python 3.11 环境并安装与 CUDA 兼容的 PyTorch / torchvision，随后安装 requirements.txt
python -m pip install -r requirements.txt
# 下载权重后先校验 SHA256；校验通过再放到 checkpoints/ 下
sha256sum MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth
# 将 assets/weights.json 的 file 改为该工程内权重文件的实际路径，sha256 不改
python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run
python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml
python scripts/run_reconstruction.py --config configs/scenes/scene_c.yaml
```

考核须知指出默认 PyPI torch wheel 可能为 CPU 版，因此安装时必须确保 PyTorch / torchvision 与 CUDA 环境匹配。参数实验需在 `reports/PREDICTIONS.md` 先记录预测；每轮只改一个字段，并保留该 run 的 `resolved_config.yaml`、`preflight.json`、`config_sources.json`、状态和产物记录。

## 当前证据确认的内容

- 校正后的 `scene_b` 成功 run：`20261127T123857Z_d58f7fe018a0`。resolved config 和 preflight 都确认 `subsample=8`、`matching_conf_thr=0.0`。
- `scene_c` 成功 run：`20261127T104629Z_54da095b8f4b`；3 台相机、55,580 个导出点；端到端时间戳差 37.323372 秒，后端重建耗时 8.733039 秒，allocator 峰值 3.255690 GiB。
- `scene_c` 产物位于 `outputs/scene_c/20261127T104629Z_54da095b8f4b/artifacts/`，包含 `scene.ply`、`cameras.json`、`point_sources.npz`；`scale_status=unverified`，质量验收标记 false。
- `scene_b` 的实验对照和测量边界见 `EXPERIMENTS.md`；当前点数/loss 证据不能作为几何质量结论。

## 改动、分支与待交付

- 工作区当前分支为 `main`；云端 run provenance 也记录运行分支 `main`。目前没有证据证明已在 `submission/<你的名字>` 个人分支提交，因此个人分支与最终提交状态为**未核实**，不能写成已提交。
- 本次只恢复 `reports/` 下的报告文件，没有改动重建代码或配置，也没有在本地运行重建。报告目录中的说明是对现有证据的整理，不构成代码改动声明。
- 项目实现可能依赖 MASt3R / DUSt3R / CroCo 及本仓库 patch；run preflight 记录了来源和哈希。数据图片及 manifest 哈希、权重文件均不应修改。

## 方案边界与未完成验收

- 修正版本的 `scene_a` 回归 run `20261127T130613Z_8cb334c2711f` 已提供并记录于 `BASELINE.md`：配置语义与运行实现指纹和基线一致，成功导出 14,734 行；但 `geometry_quality_accepted=false`、`real_gpu_pipeline_verified=false`、`M2_complete=false` 且尺度未验证，因此不能宣称完整验收或几何质量回归通过。
- `scene_b` / `scene_c` 输出均没有证明物理尺度；现有 run 的质量验收标记为 false。
- 目前未验证独立的几何质量指标、scene_b 的视觉重叠、真实完整 GPU / M2 验收。allocator 峰值不代表 GPU 总显存。
- 运行前预测原文缺失，见 `PREDICTIONS.md`；不能事后伪造预测。
- 按考核须知，不得修改 `data/` 图片或 manifest 中声明的哈希，不得改动 checkpoints 权重，也不得用删图方式让场景运行。
