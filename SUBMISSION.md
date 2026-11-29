# 提交说明

本报告全部数字来自 CloudStudio Tesla T4 实跑，run_id 可溯源。

## 环境

- CloudStudio GPU 工作空间（Tesla T4 16GB，cloudstudio.net，工作空间 ID 40052853653131264），Python 3.11.1，torch 2.7.0+cu126（CUDA=True），fp32。
- 详见 ENVIRONMENT.md；环境决策过程见 environment_decision.md。

## 从干净环境开始的复现命令序列

```bash
# 1. 环境
python3 --version                                  # 3.11.1
nvidia-smi                                         # Tesla T4 16GB
git clone https://github.com/Salih-Biron/tcqj-exam-candidate.git
cd tcqj-exam-candidate
git checkout -b submission/kezeyu
git config user.email "201162757@qq.com"
git config user.name "Vae-Scrooge"

# 2. 依赖（保留模板预装 torch 2.7.0+cu126）
grep -v '^torch' requirements.txt > /tmp/req.txt
python3 -m pip install -r /tmp/req.txt PyYAML
# 若 pip 破坏 CUDA 依赖（ImportError: libcusparseLt.so.0），强制重装修复：
python3 -m pip install --force-reinstall torch==2.7.0 torchvision==0.22.0
python3 -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"

# 3. 权重（SHA256 必须先校验）
mkdir -p checkpoints
sha256sum checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth
# 期望: e28f91b488554653e2b46ddae9c78c1143e0bcb2e27d3e26cdb0b717f1568eb2
# assets/weights.json 只改 file 字段为相对路径，sha256 不动

# 4. dry-run + 基线
python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml --dry-run
python scripts/run_reconstruction.py --config configs/scenes/scene_a.yaml

# 5. scene_b 首跑 + 对照实验（--set 一次一个 FIELD=VALUE）
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml --set backend.subsample=8   # E1
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml --set backend.subsample=4   # E2
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml --set backend.subsample=8 --set backend.matching_conf_thr=0.5  # E3
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml --set backend.subsample=8 --set backend.matching_conf_thr=2.0  # E4
python scripts/run_reconstruction.py --config configs/scenes/scene_b.yaml --set pairing.strategy=complete --set backend.subsample=8  # 拓扑区分

# 6. 场景迁移（不单独调参）
python scripts/run_reconstruction.py --config configs/scenes/scene_c.yaml
```

## 改动说明

| 文件 | 改动 | 原因 |
|---|---|---|
| `assets/weights.json` | 仅 `file` 字段改为 `../checkpoints/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth`；`sha256` 字段未改 | 原值是旧实例的绝对路径，相对路径以 `assets/` 为 base（`entry.py:130` 用 `weights_path.parent`） |
| 其余源码 / `vendor/` / `data/*/manifest.json` | **未改**（git 审计确认） | 遵守红线；诊断采用不改文件的 `--set` 对照实验完成 |
| torch 版本 | 保留模板 2.7.0+cu126，未降级 | T4 sm_75 在 cu126 支持列表内且实测 CUDA=True |
| 依赖 | 额外安装 PyYAML | requirements.txt 漏写，而 `config.py` 需 `import yaml` |

**SO(3) 检查**：本次 T4 实跑所有 run 均 succeeded，`results.py:104` 的 `Camera rotations must be proper rigid rotations`（1e-4 阈值）未触发，故**未加** SVD 极分解投影，**代码零改动**。

## 各场景最终结果摘要（全部 T4 实跑）

| 场景 | run_id | 结果（点数 / losses） |
|---|---|---|
| scene_a 基线 | `20261129T103853Z_3dabbfb83f40` | 14734 / [0.0093159, 0.3066751] |
| scene_b 原参数 | `20261129T103933Z_77dbe1d84d6e` | 354140 / [0.0228236, 0.8856386] |
| E1 | `20261129T104034Z_605d4987a502` | 117830 / [0.0236701, 0.9719868] |
| E2 | `20261129T104125Z_7878df372075` | 354140 / [0.0228236, 0.8856386]（与原参数逐位相同 → 默认 subsample=4） |
| E3 | `20261129T104226Z_6865f0b3b00f` | 117830 / [0.0236701, 0.9719868]（=E1，阈值 0.5 不生效） |
| E4 | `20261129T104317Z_1e643facf9ed` | 117830 / [0.0236585, 0.8449715]（点数同 E1，loss 变） |
| complete | `20261129T104409Z_5ba0d3ecc9bd` | 405464 / [0.0243281, 1.0407772]（首尾观测恢复 → H3 根因） |
| scene_c | `20261129T104529Z_6427247f53ca` | 55580 / [0.0208735, 1.2770823]（3 图迁移，四件产物齐全） |

## 方案边界（在什么条件下会失效）

1. **尺度未验证**：`scale_status=unverified`，结果只有相对尺度；若下游要求绝对米制距离/深度，方案不适用。
2. **逐点置信度缺失**：`availability.point_confidence=unavailable`；若依赖逐点置信度做过滤/加权，方案不适用。
3. **端点观测稀疏**：manifest 的链式 `explicit_edges` 使首尾图缺少直接配对边；对端点精度敏感的场景需改用 `pairing.strategy=complete`（本实验已区分验证）。
4. **阈值行为分档**：`matching_conf_thr=0.5` 不生效（=E1），`=2.0` 不改变点数但改变 loss；若要求严格按阈值过滤 pair，需先做置信度校准。
5. **无 CPU 回退**：`config.py` 硬校验 `runtime.device=cuda`；无 GPU 环境无法运行。
6. **权重来源**：仅接受 SHA256 = `e28f91b4...1568eb2` 的权重；其它权重文件不得混入。
