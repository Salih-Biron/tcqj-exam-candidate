# 提交与复现

完成了 CloudStudio T4 上的环境配置、A基线、B诊断/参数实验、配置修复、A回归和C迁移。原始图像、数据manifest和模型权重内容均不变。所有正式结论指向 `evidence/official-runs.json` 中的9次真实运行；原始产物保存在对应 `outputs/<scene>/<run_id>/`。

## 从干净环境复现

在具备Tesla T4 16GB、可用驱动、Python 3.11的Linux环境执行。随交付包提供的 `tcqj-delivery.bundle` 包含本次最终代码、报告和产物。先从该快照克隆，确保取得新增的锁定依赖和修复配置；只克隆上游main并新建空分支不会取得本次改动。`<你的名字>` 替换为考核要求的姓名或已认可标识。

```bash
# 将路径替换为已下载的交付bundle；该bundle明确包含下列工作分支。
git clone --branch work/t4-preparation /path/to/tcqj-delivery.bundle tcqj-exam-candidate
cd tcqj-exam-candidate
git switch -c submission/<你的名字>
python3 -m venv /tmp/tcqj-repro311
. /tmp/tcqj-repro311/bin/activate
python -m pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121
python -m pip install -r requirements-lock.txt --extra-index-url https://download.pytorch.org/whl/cu121
python -m pip check
nvidia-smi
python -c 'import torch; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name()); assert torch.cuda.is_available()'

mkdir -p checkpoints
wget -c -O checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth https://download.europe.naverlabs.com/ComputerVision/MASt3R/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth
echo 'e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2  checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth' | sha256sum -c -
python -c 'import json; from pathlib import Path; p=Path("assets/weights.json"); a=json.loads(p.read_text()); a["file"]="../checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth"; p.write_text(json.dumps(a,indent=2)+"\n")'

python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run
python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml
```

每次运行打印新目录。把新生成目录用作后续评估输入，不能把本报告历史run ID用于新运行。

仓库上游还跟踪了一份历史 `.venv`，其 `pyvenv.cfg` 指向旧实例路径；不要激活它。上述命令另建 `/tmp/tcqj-repro311`。若该路径已有其他实验环境，请换一个新的空路径，保持依赖隔离。

复现B的原始状态及OFAT对照（最终提交中的B配置已修复，所以明确覆盖回原值）：

```bash
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml --set pairing.strategy=explicit --set backend.subsample=4
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml --set pairing.strategy=complete --set backend.subsample=4
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml --set pairing.strategy=explicit --set backend.subsample=8
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml --set pairing.strategy=explicit --set backend.subsample=4 --set backend.matching_conf_thr=5
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml
python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml
python scripts/run_reconstruction.py --config configs/scenes/scene_c.yaml

# 替换为上面每次实际输出的目录：
python scripts/evaluate_cameras.py outputs/scene_b/<新run_id>
python scripts/evaluate_cameras.py outputs/scene_c/<新run_id>
```

固定包版本见 `requirements-lock.txt`；原环境的实际pip freeze另存 `evidence/stable-freeze.txt`，其中torch本地wheel URL是安装来源记录，不是可移植的安装路径。复现使用前者。上游RoPE2D可选扩展未编译，保留PyTorch回退；无需安装可选trimesh才能导出本工程的PLY。

## 改动与原因

| 文件 | 改动与依据 |
|---|---|
| `assets/weights.json` | 历史机器路径改为清单相对路径，满足当前资源路径校验；权重摘要不变。 |
| `requirements.txt` | 加PyYAML；固定torch2.5.1/torchvision0.20.1。预装cu128栈的特定尺寸GEMM真实失败，配套cu121栈已验证。 |
| `requirements-lock.txt` | 固定完整实测环境；移除freeze中不可移植的本机torch文件URL。 |
| `.gitattributes` | 原始产物和日志按字节保留，避免Windows换行转换破坏记录的SHA256；证据脚本使用LF。 |
| `configs/scenes/scene_b.yaml` | explicit链改complete，并用subsample8折中成本；最终A/B/C均用complete+s8+t0。 |
| `scripts/evaluate_cameras.py` | 独立SIFT/RANSAC对应与导出相机的极线残差；验证输入hash，避免用历史输出配错图片。 |
| 六份报告与 `evidence/` | 保存事前预测、原始日志、指标、逐对结果和回归比较。 |

未修改重建主算法、vendor源码、data或权重。工程已有的 `geometry_quality_accepted=false` 保留，不通过改状态字段来宣称真实几何验收。

## 最终产物与验收范围

- A基线：`outputs/scene_a/20261128T073517Z_b17bb252282a/`；A回归：`20261128T074535Z_acf3ac97814b`。14734点、2相机，点/K/位姿最大绝对差0。
- B最终：`outputs/scene_b/20261128T074611Z_fbc42d0078df/`，405464点、7相机、21边；独立残差0.426552px。与CLI选定方案的点/K/位姿最大绝对差0。
- C迁移：`outputs/scene_c/20261128T074727Z_906af428337f/`，55580点、3相机、3边，37.085313s、峰值分配3.254714GiB，独立残差0.541052px；逐图观测数18428/18731/18421。产物包含 `scene.ply`、`cameras.json`、`point_sources.npz`、完整配置和运行清单。
- 12个图片条目摘要重新验证，文件导出读回通过。数值来自真实run，不用仓库自带历史A输出充当本次结果。

## 具体失效条件与局限

1. 低纹理、重复纹理、强反光、遮挡、动态物体或严重模糊可能导致对应错误；complete图增加错误边时未必改善，需要逐对几何检验。
2. 纯旋转、近似平面、很小视差或同机位重复拍摄会使三维深度不适定，低极线残差仍可能对应错误深度。没有标定真值，不能证明绝对形状、距离或物理单位。
3. complete的边数为N(N−1)/2，N较大时计算/内存不可持续。本次只在2/7/3幅图上验证，不能照搬到数百幅图。
4. subsample8可能遗漏小目标和细节。当前稀疏观测不包含独立物理地标融合，点数、逐点来源和完整表面覆盖不是同一概念。
5. matching_conf_thr不是概率也不是导出逐点阈值，当前提高到5使几何指标显著变差；不能把低优化loss当作跨目标的质量比较。
6. 本次成本每配置仅测一次，未给出稳定加速比或误差条。显存只测PyTorch分配，不覆盖CUDA上下文/其他进程全部占用。
7. scene_c的03/05/07与B相同编号图片的SHA256一致，是B图片子集；本次迁移证明同方案在较少视图上可运行，**不能证明在独立新场景上的泛化**。
8. torch2.10/cu128预装组合存在本机特定形状GEMM故障；使用其他环境时应先跑最小算子与正式A，不假定任意新版本兼容。

最终分支名需使用考生标识。GitHub网络可访问与拥有远程推送凭据是两回事；交付文件和本地Git提交可独立核验，远端提交状态以实际push结果为准。

交付完整性可在仓库根目录运行 `python evidence/verify_delivery.py` 核对；无需GPU或权重，检查9次正式运行的成功状态、证据文件摘要和点来源行数，以及12个原始图片条目的摘要。可视化见 `evidence/scene-b-quality.png` 和 `evidence/scene-c-cloud.png`；绘图脚本另需安装matplotlib，该包不属于重建依赖。
