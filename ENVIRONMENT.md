# ENVIRONMENT.md

## 1. 平台与硬件

| 项 | 值 |
|---|---|
| 平台 | 腾讯云 Cloud Studio，Tesla T4 PyTorch GPU 环境模板 |
| GPU | NVIDIA Tesla T4，15360 MiB |
| 驱动 / CUDA | 580.178.04 / CUDA 13.0 |
| 操作系统 | Ubuntu 24.04 |
| Python | 3.11.1 |
| PyTorch | 2.10.0+cu128，torch.cuda.is_available() == True |
| 磁盘 | overlay 25G，可用约 23G |

## 2. 虚拟环境

    python3 -m venv --system-site-packages .venv-reconlab
    source .venv-reconlab/bin/activate
    pip install -r requirements.txt

用 --system-site-packages 复用模板预装的 torch，避免重装破坏 CUDA 匹配。
所有命令执行前必须先 source .venv-reconlab/bin/activate。

## 3. 权重校验

| 项 | 值 |
|---|---|
| 文件 | checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth |
| 大小 | 2,754,910,614 字节 |
| SHA256 | e28f91b4…（与 assets/weights.json 一致） |

assets/weights.json 的 "file" 改为 ../checkpoints/MASt3R_…pth，"sha256" 未动。

## 4. 环境问题与解决

1. 官方权重源不可用：download.europe.naverlabs.com 实测约 32 KB/s，
   2.75 GB 需数小时。改用 hf-mirror 的 camenduru/mast3r 镜像，
   实测 110–135 MB/s，SHA256 与官方一致。
2. 未激活虚拟环境时报 No module named 'roma'。每条命令前先 activate。
3. 权重路径不能是绝对路径：assets/weights.json 的 file 写绝对路径会抛
   EntryError；必须写相对 assets/ 的路径。
4. torch >= 2.6 的 torch.load 默认 weights_only=True。vendor 内 17 处
   torch.load 均未显式传入，加载含 numpy 载荷的缓存会 UnpicklingError。
   本次未触发（缓存路径与格式一致），换版本或换缓存目录时需注意。
5. CODEBUDDY 面板是非交互环境，需要输入凭据的命令（git push）在其中
   必然失败，报 could not read Username for 'https://github.com'。
   推送类命令必须在「终端」执行。
6. 多行命令一次性粘贴会被压成一行，出现 command not found。
   故本文档每条命令单独成块。

## 5. 冒烟测试

    python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run

不加载模型、不读图，打印运行计划后正常退出，通过后才正式运行。
