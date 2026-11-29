# 考核交付与复现

## 交付总览

| 考核项 | 已有成果 | 证据 |
|---|---|---|
| 环境 | Tesla T4 / CUDA、Python 3.11.1 下完成正式重建 | [环境记录](ENVIRONMENT.md) |
| `scene_a` 基线与回归 | 2 台相机、14,734 条观测；修正后回归的三件导出文件与基线逐字节一致 | [基线与回归](BASELINE.md) |
| `scene_b` 诊断与对照 | 修正采样配置偏差；完整使用 7 张原图，导出 7 台相机、117,830 条观测；完成两组单变量对照 | [诊断](DIAGNOSIS.md)、[参数实验](EXPERIMENTS.md)、[事前预测证据状态](PREDICTIONS.md) |
| `scene_c` 迁移 | 沿用 `subsample=8 / matching_conf_thr=0.0` 及其余后端参数，保留场景原有 `complete` 配对；3 台相机、55,580 条观测 | [运行记录](../outputs/scene_c/20261127T104629Z_54da095b8f4b/run_manifest.json)、[产物索引](../outputs/scene_c/20261127T104629Z_54da095b8f4b/artifacts/artifacts.json) |

`scene_c` 的 [`scene.ply`](../outputs/scene_c/20261127T104629Z_54da095b8f4b/artifacts/scene.ply)、[`cameras.json`](../outputs/scene_c/20261127T104629Z_54da095b8f4b/artifacts/cameras.json) 和 [`point_sources.npz`](../outputs/scene_c/20261127T104629Z_54da095b8f4b/artifacts/point_sources.npz) 均已纳入仓库，文件 SHA256 与产物索引一致。该次端到端耗时 37.323372 秒、后端重建耗时 8.733039 秒、PyTorch allocator 峰值 3.255690 GiB。
## 工程改动与合规核对

- `configs/scenes/scene_b.yaml` 移除场景级 `subsample: 4`，让其继承 `configs/base.yaml` 的 `8`。未为 `scene_c` 单独调整后端参数。
- `assets/weights.json` 将历史机器的绝对路径换为相对路径；权重 SHA256 声明未变。与考核上游 `2ec74dd` 相比，重建源码、入口、第三方源码、依赖清单和 `data/` 均无改动。
- 交叉核对覆盖本报告引用的六次正式 run：各 run 的图片 SHA256 与仓库实际图片、manifest 声明一致；权重声明与归档预检、后端指纹一致；点数、相机数和导出文件与产物索引一致。Windows 自动换行转换会改变文本文件的工作区字节；复核相机 JSON 和场景 manifest 时使用 Git 中的原始字节。此次核对没有修改数据、权重或归档产物。

## 从干净的考核环境复现

在 CUDA 可用的考核 Linux 环境执行。将前两行替换为实际可访问的提交仓库与分支；复现应检出包含配置改动和归档产物的版本，而不是从原始 `main` 新建空分支。

```bash
repo='https://github.com/YOUR_ACCOUNT/tcqj-exam-candidate.git'
branch='submission/YOUR_NAME'
git clone -c core.autocrlf=false --branch "$branch" "$repo"
cd tcqj-exam-candidate
python3.11 -m venv ../tcqj-exam-venv
source ../tcqj-exam-venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cu128 'torch==2.10.0+cu128' 'torchvision==0.25.0'
python -m pip install -r requirements.txt
python -c 'import torch; assert torch.cuda.is_available(); print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name(0))'

weight='MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth'
mkdir -p checkpoints
wget -c -O "checkpoints/$weight.download" "https://download.europe.naverlabs.com/ComputerVision/MASt3R/$weight"
printf '%s  %s\n' 'e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2' "checkpoints/$weight.download" \
  | sha256sum -c - && mv "checkpoints/$weight.download" "checkpoints/$weight" || exit 1

python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run
python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml
python scripts/run_reconstruction.py --config configs/scenes/scene_c.yaml
```

```bash
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml --set backend.subsample=4
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml --set backend.matching_conf_thr=0.1
```

## 方案边界

- 输入不完整、图片字节与 manifest 不符、权重校验失败或 CUDA 不可用时，不能按上述方案复现。更大输入规模的显存需求没有通过这些 run 验证。
- 视图间缺少有效视觉重叠、关键配对匹配不足时，配对图连通也不能保证几何可靠。