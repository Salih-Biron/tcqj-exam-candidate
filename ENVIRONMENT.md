# 环境记录

- CloudStudio Tesla T4，驱动 580.178.04，nvidia-smi 报告 15360 MiB。
- 工作目录 /workspace，分支 submission/chongbiaoying，Python 3.11.1。
- 基线使用 /root/.venvs/tcqj-cu124/bin/python。PyTorch 2.6.0+cu124、torchvision 0.21.0+cu124，CUDA 运行时 12.4。
- 权重位置为 checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth；SHA256 为 e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2，预检和正式运行均校验通过。预检 ID 为 20261127T080635Z_52c46664bbc9。

## 浮点异常排查

系统解释器的 PyTorch 2.10.0+cu128 运行到 sparse_ga.py 的三维损失。将该行拆开并在 CUDA 操作后同步后，失败位置落在 CUDA 一维向量点积，探针 run 为 20261127T080403Z_d3a867d8442e。独立 CUDA 测试在长度 1、512、4096 上都以退出状态 136 崩溃。长度 4096 时，CPU 点积和 CUDA 逐元素乘后求和均得到 2048.0，梯度检查通过。另一次临时诊断在保留优化器文件字节的情况下替换该进程内的 FP32 CUDA 点积运算，成功产出 scene_a，run 为 20261127T081535Z_5fa8a106b294，该次用于排除数据和权重问题。

另建 PyTorch 官方 cu124 虚拟环境后，长度 4096 的同一个 CUDA 点积及梯度测试通过。由原入口完成基线 20261127T081705Z_fa469ab03a5a。优化器源文件恢复为分支原版，保留校验。当前验证表明同一 T4 上这两套软件组合表现不同，底层驱动或 CUDA 库内部的单点故障未进一步定位。

已验证环境使用 --system-site-packages 复用 CloudStudio 预装的项目依赖。pip check 对继承的 MoviePy、gTTS、torchaudio 与 pipenv 报告了版本冲突，这些包未参与基线。复现时建议直接使用隔离 venv 安装项目依赖。

### 在当前 CloudStudio 上复用此次环境

~~~bash
python3 -m venv --system-site-packages "$HOME/.venvs/tcqj-cu124"
"$HOME/.venvs/tcqj-cu124/bin/python" -m pip install \
  --index-url https://download.pytorch.org/whl/cu124 \
  torch==2.6.0 torchvision==0.21.0
"$HOME/.venvs/tcqj-cu124/bin/python" scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run
"$HOME/.venvs/tcqj-cu124/bin/python" scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml
~~~

## 干净环境复验

使用完全隔离的 $HOME/.venvs/tcqj-exam，按 SUBMISSION.md 安装项目依赖。pip check 通过。同一 CUDA 点积最小用例通过，预检 ID 为 20261127T082713Z_0eb86cb115df，默认 scene_a 完整回归 ID 为 20261127T082723Z_b29b6ec861b7。权重声明已改为项目内相对路径，SHA256 保持原值。

## 原始日志和独立复测

[原始崩溃日志摘录](docs/validation/cuda_sigfpe_original.txt)对应 run 20261127T080403Z_d3a867d8442e。探针在内存中把原源码第 407 行的距离和加权点积拆开，日志里的第 415 行对应拆开的点积。SIGFPE 终止进程后，程序来不及写出最终状态，该 run 的状态文件保留 running。[独立点积复测](docs/validation/cuda_dot_recheck.txt)记录了原环境退出 136，以及 cu124 环境执行成功和梯度通过。此证据定位到当前机器上的运行组合，CUDA 库内部的具体故障仍未定位。

~~~python
import torch

n = 4096  # 改为 1 可复验极小输入
x = torch.linspace(0, 1, n, device="cuda")
y = torch.ones(n, device="cuda", requires_grad=True)
loss = x @ y
loss.backward()
print(loss.item(), torch.allclose(y.grad, x))
~~~

最终在原版入口和匹配实现上使用独立 cu124 环境完成 A3 [20261127T104543Z_82eb961b5e7a](outputs/scene_a/20261127T104543Z_82eb961b5e7a/run_manifest.json)、X5b [20261127T104437Z_50bc6378e47c](outputs/scene_b/20261127T104437Z_50bc6378e47c/run_manifest.json) 和 C2 [20261127T104634Z_879b41ff1b91](outputs/scene_c/20261127T104634Z_879b41ff1b91/run_manifest.json)。依赖与权重安装顺序见 [SUBMISSION.md](SUBMISSION.md)。
