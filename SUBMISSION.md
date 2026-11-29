# 提交说明

在 CloudStudio Tesla T4 上完成环境修复、scene_b 对照及 scene_c 迁移。最终使用独立的 PyTorch 2.6.0＋CUDA 12.4 环境。scene_b 选定 subsample=4、matching_conf_thr=5.0，scene_c 原样采用，配对沿用场景声明。

| 审阅项 | 结果与可复核证据 |
|---|---|
| 环境修复 | 原组合的 CUDA 点积可独立触发 SIGFPE，cu124 复测通过。见 [原始出错记录](docs/validation/cuda_sigfpe_original.txt) 与 [新旧环境对照](docs/validation/cuda_dot_recheck.txt)。 |
| scene_a 回归 | A3 [20261127T104543Z_82eb961b5e7a](outputs/scene_a/20261127T104543Z_82eb961b5e7a/run_manifest.json) 的 14,734 个点和 2 台相机，PLY 与基线逐字节一致。见 [BASELINE.md](BASELINE.md)。 |
| scene_b 取舍 | X5b [20261127T104437Z_50bc6378e47c](outputs/scene_b/20261127T104437Z_50bc6378e47c/run_manifest.json) 导出 7 台相机和 354,140 个点。0.0 → 5.0 让 12 个有向项均切到回归，整体一致性指标下降约 19.7%，同时三对视图变差。见 [逐对结果](EXPERIMENTS.md) 与 [诊断](DIAGNOSIS.md)。 |
| scene_c 迁移 | C2 [20261127T104634Z_879b41ff1b91](outputs/scene_c/20261127T104634Z_879b41ff1b91/run_manifest.json) 导出 3 条无向配对边、3 台相机、155,106 个观测点。见 [最终 PLY](outputs/scene_c/20261127T104634Z_879b41ff1b91/artifacts/scene.ply)。 |

## 快速核验已提交的产物

在检出的考核分支根目录运行下列命令。Python 3.11 会对照每个运行的产物索引检查点云、相机参数和点来源文件的字节数与 SHA-256，读盘校验无需安装模型或 GPU 依赖。

~~~bash
python scripts/verify_artifacts.py \
  outputs/scene_a/20261127T104543Z_82eb961b5e7a \
  outputs/scene_b/20261127T104437Z_50bc6378e47c \
  outputs/scene_c/20261127T104634Z_879b41ff1b91
~~~

运行输出与输入清单按仓库中的原始字节检出，避免跨平台换行转换改变文件校验值。

## 从干净环境复现

在 CloudStudio T4 的 Bash 中操作。以下假定提交分支已经推送到考核仓库。

~~~bash
set -euo pipefail
git clone https://github.com/Salih-Biron/tcqj-exam-candidate.git
cd tcqj-exam-candidate
git switch --track origin/submission/chongbiaoying

python3 -c 'import sys; assert sys.version_info[:2] == (3, 11), sys.version'
venv_dir=$(mktemp -d "${TMPDIR:-/tmp}/tcqj-exam-venv.XXXXXX")
python3 -m venv "$venv_dir"
source "$venv_dir/bin/activate"
python -m pip install --index-url https://download.pytorch.org/whl/cu124 \
  --extra-index-url https://pypi.org/simple torch==2.6.0+cu124 torchvision==0.21.0+cu124
python -m pip install numpy==2.3.5 scipy==1.17.0 Pillow==12.1.0 \
  opencv-python-headless==4.13.0.92 einops==0.8.2 roma==1.8.0 tqdm==4.67.3 \
  packaging==25.0 huggingface-hub==1.4.0 PyYAML==6.0.3
python -m pip check
python -c 'import torch; assert torch.cuda.is_available(); print(torch.__version__, torch.cuda.get_device_name())'

name=MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth
download="$HOME/$name"
wget -c -O "$download" "https://download.europe.naverlabs.com/ComputerVision/MASt3R/$name"
printf '%s  %s\n' e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2 "$download" | sha256sum -c - &&
  mkdir -p checkpoints &&
  mv "$download" "checkpoints/$name"
test -f "checkpoints/$name" || exit 1

python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run
python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml \
  --set backend.subsample=4 --set backend.matching_conf_thr=5.0
python scripts/run_reconstruction.py --config configs/scenes/scene_c.yaml \
  --set backend.subsample=4 --set backend.matching_conf_thr=5.0
~~~

环境的原始故障和干净环境复验见 [ENVIRONMENT.md](ENVIRONMENT.md)。参数对照、逐对指标和原始产物入口见 [EXPERIMENTS.md](EXPERIMENTS.md)。

## 干净检出复验

11 月 29 日在 CloudStudio T4 上另行检出 `abfa435` 并创建全新虚拟环境。依照上面的版本安装依赖，`pip check` 通过。复用已下载的原版权重，复制后再次校验 SHA-256。A 预检通过，A、B、C 各自的再次重建均成功，三份 PLY 分别与上表的提交产物逐字节一致。复测汇总、哈希和原始运行清单见 [干净检出复验记录](docs/validation/clean_checkout/comparison.txt)。

题目入口的 `M2_complete` 与 `geometry_quality_accepted` 标记沿用题目的默认值。T4 运行可查对应 run 的 `backend_fingerprint.json`，其中记录实际模型设备 `cuda:0`。几何精度的验证边界见下文。

## 改动与证据范围

- assets/weights.json 的权重位置使用相对路径，以便从任意仓库位置运行。SHA256 保持题目给定值。
- scripts/inspect_matching_branches.py 运行原入口并观察实际损失门控，输出逐对置信度、匹配数和分支。该追踪含同步开销。
- scripts/compare_view_consistency.py 复用项目的 PLY 读回代码，从已有产物重算逐对指标。无需重新加载 GPU 模型。
- 通过 A1/A2 和 X5a/X5b 两个控制前后对照后，最终入口及匹配实现使用题目版本。预测、控制实验、现场崩溃记录和复验产物随分支提供。

## scene_c 最终产物

运行 [20261127T104634Z_879b41ff1b91](outputs/scene_c/20261127T104634Z_879b41ff1b91/run_manifest.json) 耗时 49.500 秒，峰值已分配显存 3.255 GiB。清理临时改动前的 C1 与 C2 PLY SHA256 一致。

[点云](outputs/scene_c/20261127T104634Z_879b41ff1b91/artifacts/scene.ply) · [相机](outputs/scene_c/20261127T104634Z_879b41ff1b91/artifacts/cameras.json) · [点来源](outputs/scene_c/20261127T104634Z_879b41ff1b91/artifacts/point_sources.npz) · [产物索引](outputs/scene_c/20261127T104634Z_879b41ff1b91/artifacts/artifacts.json) · [实际配置](outputs/scene_c/20261127T104634Z_879b41ff1b91/resolved_config.yaml)

## 方案边界

- 置信阈值作用于配对级损失分支。阈值 5.0 对 scene_b 这批数据表现为全部回归，而新数据的最大置信度分布可能不同。少纹理、强反光、重复纹理、动态物体和弱重叠都会改变相同阈值的效果。
- 整体一致性优先时，本次选择允许 04–05 这样的局部退化。要求最差视图对稳定时，应按逐对指标和场景目标明确设置阈值接受条件。
- 顺序窗口需要 manifest 声明拍摄顺序。显式配对保留人工指定边，完整配对成本随输入图像数增长，此次 scene_b 的额外全配对明显更慢。
- 这两个场景的几何缺少标定真值。点云内部一致性只能描述当前输出的相对行为，绝对尺寸和定位误差需要另行标定验证。
