# 环境记录

## 云端运行证据

以下仅记录归档 run 明确写入的信息，不把云端状态当作本机环境检测结果：

- 证据来源：`outputs/scene_b/20261127T123857Z_d58f7fe018a0/run_manifest.json` 与 `backend_result.json`。
- 操作系统：Linux，内核标识 `Linux-6.6.117-45.14.1.tl4.x86_64`。
- Python：3.11.1，解释器记录为 `/root/.pyenv/versions/3.11.1/bin/python3`。
- GPU：MASt3R 后端记录 `Tesla T4`、设备 `cuda:0`；该 run 使用 `fp32`。记录未包含可供核实的显卡总显存读数。
- PyTorch：`2.10.0+cu128`；PyTorch CUDA 版本字段为 `12.8`。
- 权重：preflight 记录权重资源 `checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth`，SHA256 为 `e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2`，与 `assets/weights.json` 中声明值一致。
- 依赖声明：见 `requirements.txt`。该文件对多数包未固定版本；仅凭文件不能推断每个实际安装版本。

## 可复现入口

云端 Linux 环境的运行入口为：

```bash
env -u LD_LIBRARY_PATH python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml
```

本次报告整理期间没有在本地启动重建。实际 cloud run 通过配置与产物归档证明成功执行；归档未保存完整 shell transcript，因此上面的命令作为复现命令记录，不单独作为本次已执行 shell 命令的证明。

## 权重与路径注意

- 下载后应先按考核须知校验 SHA256，再放入 `checkpoints/`；不得改动权重文件或 SHA 声明。
- `assets/weights.json` 的 `file` 字段需要按运行机器的工程路径设置。云端 run 的 resolved 配置将 weights manifest 解析到 `/workspace/assets/weights.json`。
- 环境记录不证明本地 Windows 工作区已下载、校验或加载权重；上述云端 preflight 只证明该次 run 的权重校验信息已记录。

## 验收边界

`scene_b` run manifest 的 `real_gpu_pipeline_verified`、`M2_complete`、`geometry_quality_accepted` 均为 `false`。后端 fingerprint 确实记录模型位于 `cuda:0`，但项目的独立验收标记仍是 false；不据此扩大为整套 GPU / M2 / 几何验收通过。allocator 峰值不是显卡总显存。
