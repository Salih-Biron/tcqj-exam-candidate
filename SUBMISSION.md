# 提交说明

分支为 submission/chongbiaoying。最终用 PyTorch 2.6.0＋CUDA 12.4 在 Tesla T4 上运行，将在 scene_b 选定的 subsample=4 和 matching_conf_thr=5.0 原样迁移给 scene_c。配对采用各场景配置声明的策略。scene_b 使用显式边，scene_c 继承完整配对。

## 从干净环境复现

在具备可用 NVIDIA 驱动的 CloudStudio T4 中运行以下命令。假定提交分支已经推送到考核仓库。

~~~bash
git clone https://github.com/Salih-Biron/tcqj-exam-candidate.git
cd tcqj-exam-candidate
git switch --track origin/submission/chongbiaoying

python3 -m venv "$HOME/.venvs/tcqj-exam"
source "$HOME/.venvs/tcqj-exam/bin/activate"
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

其余对照实验的运行参数和证据见 [EXPERIMENTS.md](EXPERIMENTS.md)，失败分支及回归见 [DIAGNOSIS.md](DIAGNOSIS.md)。

## 改动说明

- assets/weights.json 的 file 改为相对配置文件的位置，便于在不同的仓库绝对路径下复现，保留考核给定的权重校验值。
- 提交分支保留环境排查阶段已有的 src/reconlab/entry.py 路径兼容处理。路径解析后仍约束在允许目录内。
- 提交分支保留环境排查阶段已有的 vendor/mast3r/mast3r/fast_nn.py 分块检查。只有两侧向量序列分别满足 block_size 才走整块距离矩阵分支，以控制每维尺寸。
- 全局对齐中的本地浮点异常由独立 cu124 环境解决。最终仓库使用原版 sparse_ga.py 并经过原源码哈希校验。数据和场景 manifest 保持考核提供的版本。

## scene_c 产物

- 运行 ID 为 [20261127T082759Z_0908d89c7624](outputs/scene_c/20261127T082759Z_0908d89c7624/run_manifest.json)，端到端耗时 46.724 秒，峰值已分配显存 3.255 GiB。
- 导出 3 台相机和 155,106 个观测点，3 条无向配对边。每视图点数按清单顺序为 51159, 53064, 50883。
- [点云](outputs/scene_c/20261127T082759Z_0908d89c7624/artifacts/scene.ply) · [相机](outputs/scene_c/20261127T082759Z_0908d89c7624/artifacts/cameras.json) · [点来源](outputs/scene_c/20261127T082759Z_0908d89c7624/artifacts/point_sources.npz) · [产物索引](outputs/scene_c/20261127T082759Z_0908d89c7624/artifacts/artifacts.json) · [实际配置](outputs/scene_c/20261127T082759Z_0908d89c7624/resolved_config.yaml)

## 方案边界

- 当图像缺少共同可见的纹理，或出现明显运动物体、强反光、重复纹理时，匹配可退化。阈值 5.0 使用每个配对的最大匹配置信度决定损失分支，弱匹配较多时会更多依赖回归，阈值不能确保场景几何正确。
- 顺序窗口策略依赖 manifest 明确声明 capture_sequence；只有看起来连续的文件名无法替代这个声明。
- 完整配对在图像数增大时需要更多模型匹配；scene_b 的完整配对实测更慢。显存和时间数据只对应此次 T4 和所列运行参数。
- 场景没有标定真值，点云不能用于要求确认绝对尺寸或定位误差的下游任务。相邻视图距离只能评价导出点之间的一致性迹象。
