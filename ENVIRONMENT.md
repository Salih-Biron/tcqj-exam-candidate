# 运行环境（CloudStudio GPU T4）

本报告全部数字来自 CloudStudio Tesla T4 实跑，run_id 可溯源。

## 工作空间

- 平台：CloudStudio 新版（cloudstudio.net），工作空间 ID `40052853653131264`，Pytorch 模板
- 区域：ap-shanghai2（IDE 容器接入点）
- 登录 shell：zsh；工作目录 `/workspace`；仓库 `/workspace/tcqj-exam-candidate`

## nvidia-smi 实况（原样保留）

```
Sun Nov 29 15:01:31 2026
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 580.178.04             Driver Version: 580.178.04    CUDA Version: 13.0     |
|-----------------------------------------+------------------------+----------------------|
| GPU  Name                 Persistence-M | Bus-Id          Disp.A | Volatile Uncorr. ECC |
| Fan  Temp   Perf          Pwr:Usage/Cap |           Memory-Usage | GPU-Util  Compute M. |
|                                         |                        |               MIG M. |
|=========================================+========================+======================|
|   0  Tesla T4                       On  |   00000000:00:09.0 Off |                    0 |
| N/A   34C    P8             13W /   70W |       0MiB /  15360MiB |      0%      Default |
|                                         |                        |                  N/A |
+-----------------------------------------+------------------------+----------------------|
```

- GPU：Tesla T4，显存 15360MiB（16GB），Compute Capability sm_75
- 驱动：580.178.04；CUDA Version 13.0

## 软件版本

| 组件 | 版本 | 获取方式 |
|---|---|---|
| Python | 3.11.1 | `python3 --version`（pyenv 3.11.1） |
| torch | 2.7.0+cu126 | `torch.__version__`（模板预装，保留） |
| CUDA available | True | `torch.cuda.is_available()` |
| device name | Tesla T4 | `torch.cuda.get_device_name(0)` |
| numpy | 2.3.5 | `pip list` |
| 精度 | fp32 | 全程未改 precision 配置 |

说明：计划中“torch 2.1.2+cu121”来自本机预演时代的约束，已由用户明确作废；T4（sm_75）在 cu126 支持列表内，且实测 CUDA=True / Tesla T4，故保留模板自带的 2.7.0+cu126，不降级。

## 显存实测方式

- 每个 run 的 `run_manifest.json` / `reconstruction.json` 记录峰值显存；实测口径为 `torch.cuda.max_memory_allocated()`（单位换算为 GiB），在报告中统一标注来源字段。
- nvidia-smi 仅用于确认型号与总显存；实验 peak 以 run 内记录为准。

## 安装步骤（实际发生）

1. 工作空间模板已带 Python 3.11.1 与 torch 2.7.0+cu126，`nvidia-smi` 与 `torch.cuda.is_available()` 均验证通过。
2. `git clone https://github.com/Salih-Biron/tcqj-exam-candidate.git`，切分支 `submission/kezeyu`，配置 git 身份（201162757@qq.com / Vae-Scrooge）。
3. 补装依赖：`grep -v '^torch' requirements.txt > /tmp/req.txt` → `pip install -r /tmp/req.txt PyYAML`（requirements.txt 未声明 PyYAML，config.py 要 `import yaml`，属已知坑位）。
4. **真实踩坑**：pip 解析 roma 依赖时拉入 CUDA 12.8/12.9 系列 nvidia-* 包，与模板 torch 2.7.0+cu126 的 CUDA 库不匹配，导致 `import torch` 报 `ImportError: libcusparseLt.so.0: cannot open shared object file`。
5. **修复**：`pip install --force-reinstall torch==2.7.0 torchvision==0.22.0`，重新安装配套 CUDA 依赖；复验 `import torch` → `2.7.0+cu126 True Tesla T4`，恢复正常。
6. 权重：`assets/weights.json` 的 `file` 字段改为相对路径 `../checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth`，`sha256` 字段保持原值不动；下载后必须先校验 SHA256 = `e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2`。
7. dry-run：`python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run`（权重就位后执行）。

## 与计划的偏差记录

- torch 版本：2.7.0+cu126（非计划的 2.1.2+cu121），理由见上，用户已确认。
- 环境搭建通过 Web IDE 终端完成（浏览器 canvas 终端），命令输出以文件落盘 + 编辑器读取方式核对；所有版本/型号数字均来自容器实测。
