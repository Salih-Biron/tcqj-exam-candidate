# 环境记录

**归档确认：** Linux / Python 3.11.1 / Tesla T4 环境已完成三个场景的正式重建。后端记录模型在 `cuda:0` 上运行，预检记录的权重 SHA256 与考核声明一致。

## 环境与资源证据

- 代表性证据：`scene_b` 校正 run 的 [`run_manifest.json`](../outputs/scene_b/20261127T123857Z_d58f7fe018a0/run_manifest.json)、[`backend_result.json`](../outputs/scene_b/20261127T123857Z_d58f7fe018a0/backend_result.json) 和 [`preflight.json`](../outputs/scene_b/20261127T123857Z_d58f7fe018a0/preflight.json)。
- 操作系统：Linux，内核标识 `Linux-6.6.117-45.14.1.tl4.x86_64`。
- Python：3.11.1，解释器记录为 `/root/.pyenv/versions/3.11.1/bin/python3`。
- GPU：MASt3R 后端记录 `Tesla T4`、设备 `cuda:0`、模型参数为 `torch.float32`。考核标称显存 16 GB；归档未记录显卡总显存，allocator 峰值不能替代总显存读数。
- PyTorch：`2.10.0+cu128`；PyTorch CUDA 版本字段为 `12.8`。
- 权重：preflight 记录权重资源 `checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth`，SHA256 为 `e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2`，与 `assets/weights.json` 中声明值一致。
- 依赖声明：见 `requirements.txt`。该文件对多数包未固定版本；仅凭文件不能推断每个实际安装版本。

## 环境准备与排查

- 权重下载后先核对 SHA256。当前 `assets/weights.json` 使用相对于该文件的 `../checkpoints/...` 路径；权重放在标准位置时无需写死机器路径。若需改路径，只改 `file`，不改 SHA256。
- 装完依赖先检查 PyTorch 能识别 CUDA；如遇到动态库加载冲突，可尝试对该命令使用 `env -u LD_LIBRARY_PATH`，并复查 CUDA 可用性。

## 验收口径

正式 run 的成功状态、后端设备指纹和导出文件支持「在 CUDA 上完成重建与导出」。项目独立标记 `real_gpu_pipeline_verified`、`M2_complete`、`geometry_quality_accepted` 仍为 `false`，不将运行成功表述为独立验收通过。