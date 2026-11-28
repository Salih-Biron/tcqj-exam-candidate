# 环境配置与故障记录

正式评测环境为 CloudStudio 应用 `tcqj-reconstruction`，工程目录 `/workspace`，Tesla T4（15360 MiB），Python 3.11.1，驱动 580.178.04。本地 Windows/Python 3.12 的 dry-run 只用于资源校验，不计作正式 T4 重建。

## 资源与依赖

- 源码基于上游 `2ec74dd`。
- 权重文件名为 `MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth`，大小 2754910614 字节；SHA256 为 `e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2`。云端拼接完成后重新校验通过，未改动权重内容。
- `assets/weights.json` 的 `file` 使用相对该清单的 `../checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth`。须知中的绝对路径示例与当前入口 `_asset_path` 的校验规则不一致；当前源码拒绝绝对路径。
- `requirements.txt` 补充实际被配置解析器导入的 `PyYAML`。
- 原始图片和 manifest/SHA256 不变；本地三个场景共 12 个图片条目的摘要已验证。

## 原预装 CUDA 栈的故障

预装版本为 `torch 2.10.0+cu128`，CUDA runtime 12.8；`nvidia-cublas-cu12 12.8.4.1`。小矩阵乘法和反向传播测试（4、256、1024）通过；8192×24 与 24×8192 等常规尺寸也通过。

首次正式 scene_a：`20261128T065245Z_83073c6cf617`，模型加载成功，匹配时失败。直接调用流水线取得完整栈的复现 run 为 `20261128T065754Z_7b6bdae2be6e`。进一步记录失败算子的诊断 run 为 `20261128T070010Z_7c4fb6faacf7`。

调用栈：`sparse_ga.py:605` → `fast_nn.py:157` → `fast_nn.py:40` → `fast_nn.py:31` 的 `A @ B.T`。捕获的输入为 FP32 CUDA 张量，形状 `[8,24] @ [24,196608]`；当时空闲显存为 11830820864 字节。PyTorch 记录的峰值分配约 3244 MiB，OOM 和分配重试均为 0，不能把这次失败归因为显存不足。

把该尺寸从模型中取出后，保存的特征张量、同尺寸随机张量以及转置存储布局均能独立触发 `CUBLAS_STATUS_NOT_INITIALIZED`。因此图片内容和权重数据不能解释这次错误。原始诊断见 `evidence/cuda/`，云端同时保留完整 smoke/trace 日志。

## 兼容性验证结果

保持 torch 2.10.0 不变，仅用 `LD_PRELOAD` 加载解压的 cuBLAS 12.1.3.1 后，原张量、同尺寸随机张量、转置布局三个最小测试全部通过，完整 scene_a/scene_b 也通过。对应临时诊断 run 为 `20261128T072525Z_caf9f2e9035b` 和 `20261128T072603Z_0de21e1b9865`。该组仅用于隔离环境原因，不能与下述正式环境混算参数成本。缓存兼容还使用了 `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1`，因为新 torch 默认的 `weights_only=True` 不兼容上游含 NumPy 数据的私有缓存。

最终创建独立环境 `/tmp/tcqj-stable311`，安装 `torch 2.5.1+cu121`、`torchvision 0.20.1+cu121` 及配套 CUDA 12.1 依赖，关闭 `include-system-site-packages`，补齐全部项目依赖。`pip check` 输出 `No broken requirements found.`；同样三个最小矩阵测试全部通过。正式运行无需 `LD_PRELOAD` 或 `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD`。`requirements.txt` 已固定 torch/torchvision 版本，完整冻结版本保存为 `evidence/stable-freeze.txt`。

正式环境 scene_a run `20261128T073517Z_b17bb252282a` 已完整导出 14734 个观测点、2 台相机。后续正式参数矩阵均在该环境中执行。

官方大文件源在云端的速度逐渐下降，因此通过本地代理下载同一官方 torch wheel，再上传云端，依赖包使用阿里云 PyPI 镜像。没有替换或改写模型权重。cuBLAS 临时替换测试说明故障存在于原软件栈的特定算子路径，不能据此宣称所有 CUDA 12.8/T4 组合均有问题。

缺少编译版 RoPE2D 时使用上游 PyTorch 实现，速度受影响；未安装可选 trimesh 仅影响上游可视化，不影响当前工程自己的 PLY 导出与读回。两类警告均与本次已隔离的 GEMM 故障不同。
