# 环境决策说明（最终口径）

本报告全部数字来自 CloudStudio Tesla T4 实跑，run_id 可溯源。

## 结论

最终实验环境 = **CloudStudio GPU 工作空间（Tesla T4 16GB）**，工作空间 ID `40052853653131264`（cloudstudio.net），全部实验数字来自该环境的真实 run_id。

## 决策过程（按时间顺序如实记录）

1. **早期尝试**：T4 曾全地域售罄；新号免费空间实测为 CPU 型（旗舰版 8C16G，无 GPU，`nvidia-smi` 不存在）——此阶段未产出任何计入报告的数字。
2. **群主口径**：新号 50 机时可切换 GPU 工作空间；"本地跑完的结果一律不算数"，必须以云端 GPU 实跑为准。这成为最终决策依据。
3. **中间分支（已作废）**：一度按用户指示解除 T4 铁律、改用 CPU 空间实跑（新建 `tcqj-cpu-run`，8核16G）。该空间的安装/环境探测仅用于排查，未产出计入报告的实验数字；其后用户撤回该决策。
4. **HAI 实例尝试（失败）**：腾讯云 HAI 实例 `hai-d5s244ix`（ap-tokyo）在 CloudStudio 旧版 dashboard 中类型识别失败（`/workspace/hai-d5s244ix/run` 报 `illegal_argument`），Web IDE 无法打开。
5. **最终定案**：改用新版 CloudStudio 工作空间 `40052853653131264`（Pytorch 模板，标注 GPU T4）。进入其 Web IDE 终端实测：
   - `nvidia-smi` → `Tesla T4`，15360MiB，Driver 580.178.04 / CUDA 13.0
   - `torch.cuda.is_available() = True`，`torch.cuda.get_device_name(0) = Tesla T4`
   - `python3 --version = 3.11.1`
   硬验证通过，遂在该环境从头执行阶段 0–6。

## 关于本地预演

本机 WSL（RTX 5060 8GB）曾完成全流程预演，但按群主口径与计划铁律：
- 所有本地预演数字**一律作废**，不写入任何交付报告；
- 仅实验方法、坑位识别、命令序列经验用于指导 T4 实跑；
- PREDICTIONS.md 的预测基于机制推演重新写，不照抄本地结论；实跑后以 T4 数字对账。
