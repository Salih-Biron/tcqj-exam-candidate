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

## 方案边界

- 修正版本的 `scene_a` 回归 run `20261127T130613Z_8cb334c2711f` 已提供并记录于 `BASELINE.md`：配置语义与运行实现指纹和基线一致，成功导出 14,734 行；但 `geometry_quality_accepted=false`、`real_gpu_pipeline_verified=false`、`M2_complete=false`。
- `scene_b` / `scene_c` 输出均没有证明物理尺度；现有 run 的质量验收标记为 false。