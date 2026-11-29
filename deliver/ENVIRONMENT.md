# ENVIRONMENT.md — 环境配置记录

## 1. 目标与结论

目标：让入口命令在 `scene_a` 上成功执行（dry-run 与完整运行各一次），并产出 `artifacts/scene.ply`。

结论：两者均通过；使用dry-run的测试 run ID 为`20261128T020745Z_53b4bb859894`
完整运行 run ID 为 `20261128T021226Z_d30e72c57633`，
产物 `outputs/scene_a/20261128T021226Z_d30e72c57633/artifacts/scene.ply`。

## 2. 硬件与系统

| 项目 | 实测值 | 采集命令 |
|---|---|---|
| GPU | NVIDIA Tesla T4，15360 MiB | `nvidia-smi` |
| 驱动 / 驱动侧 CUDA | 580.178.04 / 13.0 | `nvidia-smi` |
| CPU | 8 核 | `nproc` |
| 内存 | 30 GiB（可用 27 GiB） | `free -h` |
| 磁盘 | `/`（overlay）256 GiB，已用 11 GiB，可用 244 GiB（5%） | `df -h .` |
| 操作系统 | Ubuntu 24.04.3 LTS | `cat /etc/os-release` |

## 3. Python 与依赖

| 项目 | 实测值 |
|---|---|
| Python | 3.11.1（`/root/.pyenv/shims/python`，pyenv 管理，非 venv） |
| pip | 26.0.1 |
| PyTorch | 2.4.1+cu121，`torch.version.cuda=12.1`，`torch.cuda.is_available()=True` |
| CUDA 设备 | `Tesla T4`，`total_memory=14.6 GiB` |

> 说明：本次直接用 pyenv 的 Python（未建 venv）跑通；换成 venv 不改变任何数值，
> 唯一必须一致的是 **torch 的 CUDA 版本组合**（§8 给的是 venv 版本的做法）。


自检（两组均通过）：

    python -c "import torch;print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), round(torch.cuda.get_device_properties(0).total_memory/2**30,1))"
    # 2.4.1+cu121 12.1 True Tesla T4 14.6

    python -c "import yaml,numpy,PIL,scipy,cv2,einops,roma,tqdm,packaging,huggingface_hub;print('deps ok')"
    # deps ok

## 4. 资源准备：权重与路径

- 下载：`checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth`
  - 大小：**2754910614 字节**（约 2.57 GiB，`ls -l` 实测）
  - SHA256 实测：`e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2`
  - 期望值（`assets/weights.json`）：`e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2`（逐字一致）
- 修改 `assets/weights.json` 的 `file` 字段：由历史机器的绝对路径改为
  `"../checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth"`

理由：`entry.py:_asset_path` 只接受相对路径，且 base 是 `assets/` 目录
（`entry.py:128-130` 为 `_asset_path(weights_path.parent, weights.get("file"), root)`）；
`entry.py:51` 对绝对路径直接判不合格（`Path(raw).is_absolute()`），触发
`EntryError: Asset path must be a nonempty relative path`。
`sha256` 字段未改动，权重完整性仍由启动时的实际文件哈希校验保证。

> 补充（实测结论）：`考生须知` 第 3 步给的示例看起来像「你机器上的绝对路径」，
> 但按当前代码 **填绝对路径一定失败**，必须写成相对 `assets/` 的路径。
> 本次就是按 `../checkpoints/…` 写的，dry-run 与完整 run 均通过（§7）。

## 5. 仓库完整性与自检

    git rev-parse --abbrev-ref HEAD   # submission/董志豪
    git rev-parse HEAD                # 2ec74dd…
    git status --porcelain            # 仅 assets/weights.json 修改 + 未跟踪的 outputs/

    sha256sum vendor/manifest.json vendor/mast3r/mast3r/cloud_opt/sparse_ga.py
    # 140d7489…0579 与 mast3r.py:VENDOR_MANIFEST_SHA256 一致
    # 195cc751…ad74 与 sparse_io.py:SPARSE_SOURCE_SHA256 一致

说明：`vendor/` 文件哈希与代码中 pin 的常量一致，说明仓库文件是 LF 原样，
未被 Windows 端 CRLF 转换污染（若不一致，`backend_prepare` 会抛
`Vendor manifest SHA256 differs from the inspected snapshot`）。

## 6. 遇到的问题与处理

### 问题 1：torch 2.10.0+cu128 在本机 T4 上触发 cuBLAS 初始化失败

| 项 | 内容 |
|---|---|
| 触发命令 | `python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml`（首次安装 2.10.0+cu128 时） |
| 报错原文 | `CUDA error: CUBLAS_STATUS_NOT_INITIALIZED`（出现在模型已加载、首次进入后端重建/大矩阵算子的阶段；完整 traceback 当时未落盘，仅保留错误文本） |
| 定位层级 | 不在本工程的业务代码：`torch.cuda.is_available()` 为 `True`，`<All keys matched successfully>` 说明权重与模型都正常加载，错误发生在 cuBLAS 算子初始化/首个大矩阵计算处；未单独写最小复现脚本，也未下钻到 cuBLAS 内部 |
| 处理 | 固定使用 CUDA 12.1 轮子：`pip install torch==2.4.1 --index-url https://download.pytorch.org/whl/cu121`；`requirements.txt` 未改（它只写 `torch>=2.1`，不锁版本，版本选择记录在本文件） |
| 验证 | 同一条入口命令在 2.4.1+cu121 下 exit=0，产出 `artifacts/scene.ply`（run `20261128T021226Z_d30e72c57633`）；失败侧的证据是真实入口命令在 2.10.0+cu128 下抛出的上述错误原文，不是合成脚本 |

补充说明（避免过度归因）：

- 仓库自带的历史参考 run 的 `backend_result.json` 记录 `torch_version: 2.10.0+cu128`、
  `cuda_device_name: Tesla T4`，说明该组合在**另一台 T4 机器**上可正常工作。
  因此本问题的适用范围限定为「本容器：Ubuntu 24.04 + 驱动 580.178.04 + pyenv Python 3.11.1」，
  不能推广为「T4 不支持该版本」。
- 未进一步定位 cuBLAS 内部原因（疑似驱动/wheel 组合），工程上的处理是固定到已验证可用的版本组合。
- 影响：与历史参考 run 的耗时、峰值显存不可直接横比（torch 版本、数据版本均不同）。

## 7. 验收证据

### 7.1 dry-run

    命令：
    python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run

    输出：
    本次输出目录：/workspace/outputs/scene_a/20261128T020745Z_53b4bb859894
    校验实际权重文件 SHA256……
    资源与参数校验通过；未加载模型、未处理图像。
    最终清单：/workspace/outputs/scene_a/20261128T020745Z_53b4bb859894/run_manifest.json

说明：dry-run 仅执行 `configuration` + `asset_validation` 两个阶段，
不加载权重、不处理像素，验证的是配置合法性、图片与权重 sha256、配对图结构。

### 7.2 完整运行

    命令：
    python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml

    输出：
    ... loading model from /workspace/checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth
    <All keys matched successfully>
    init focals = [449.1779 429.00583]
    >> final loss = 0.0093158921268591
    >> final loss = 0.30670562386512756
    Final focals = [443.68198 443.98312]
    标准导出：2 台相机 / 14734 个观测点
    点云文件：/workspace/outputs/scene_a/20261128T021226Z_d30e72c57633/artifacts/scene.ply
    入口执行与文件读回通过；真实 GPU pipeline 验收、M2 和几何质量仍待完成。
    最终清单： /workspace/outputs/scene_a/20261128T021226Z_d30e72c57633/run_manifest.json

阶段状态（全部 `succeeded`）与耗时（由 `started_at_utc/ended_at_utc` 求得）：

| 阶段 | 耗时 (s) |
|---|---|
| configuration | 0.041 |
| asset_validation | 7.654 |
| image_loading | 2.359 |
| pairing | 0.039 |
| backend_prepare | 20.079 |
| backend_reconstruct | 8.207 |
| backend_close | 0.146 |
| normalize | 0.024 |
| export | 0.081 |
| report | 0.026 |
| **合计** | **38.657** |

run 首尾时间差为 38.780 s（`02:12:26.365170Z` → `02:13:05.145614Z`）。

产物清单（`artifacts/`，共约 464 KB）：

    scene.ply            398032 bytes   # 14734 点 × 27 bytes + 头
    cameras.json           3856 bytes
    point_sources.npz     62019 bytes
    artifacts.json         3492 bytes

> 说明：本次是"换到 2.4.1+cu121 后"的**第一次**完整运行，`backend_prepare` 20.08 s、
> `backend_reconstruct` 8.21 s 里含首次 CUDA 上下文初始化与 RoPE2D 的 PyTorch 回退（§9 第一条告警）。
> 同配置再跑一次（`20261128T024536Z_16f7b9aa38ae`，即 BASELINE 用的那次）后端降到 4.25 s，
> 点数与两个 loss **完全相同** ⇒ 首次多出来的时间只是初始化摊销，不是结果差异。

## 8. 从干净环境复现

    # 1) 代码（保持 LF，不要用 zip 上传 Windows 工作区）
    git clone <repo> && cd tcqj-exam-candidate
    git checkout submission/董志豪
    # 2) Python 3.11 + 依赖
    pip install --upgrade pip
    pip install -r requirements.txt
    # torch 必须用 CUDA 轮子（requirements.txt 故意不写 index，默认会装成 CPU 版）
    pip install "torch==2.4.1+cu121" "torchvision==0.19.1+cu121" --index-url https://download.pytorch.org/whl/cu121
    python -c "import torch;print(torch.__version__, torch.cuda.is_available())"   # 2.4.1+cu121 True
    # 3) 权重
    wget -O checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth <download_url>
    sha256sum checkpoints/*.pth   # e28f91b4…
    # 4) 改 assets/weights.json 的 file 为 ../checkpoints/MASt3R_…pth（sha256 不动）
    # 5) 验收
    python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run
    python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml

## 9. 已知限制与告警（不影响本轮验收）

- `Warning: cannot find cuda-compiled version of RoPE2D, using a slow pytorch version instead`
  → RoPE 旋转位置编码走 PyTorch 回退实现，前向更慢，会拉长后端耗时。
- `FutureWarning: torch.cuda.amp.autocast(...) is deprecated`（vendor 代码内部调用）→ 仅告警。
- `FutureWarning: torch.load with weights_only=False`（vendor 加载缓存/权重）→ 仅告警；
  仅在加载本项目自带文件时触发。
- `outputs/` 目录未被 `.gitignore` 覆盖，提交时需显式排除，避免把 ply/npz 纳入版本库。