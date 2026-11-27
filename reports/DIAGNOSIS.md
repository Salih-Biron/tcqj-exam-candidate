# scene_b 诊断记录

## 证据范围

使用当前归档的三个 run：

- 修正后设置：`20261127T123857Z_d58f7fe018a0`
- `subsample=4` 对照：`20261127T124200Z_37a110d59563`
- 阈值对照：`20261127T124329Z_00e999719f6d`

这三次均为 `succeeded`，但三者的 `geometry_quality_accepted` 均为 `false`。下列诊断区分配置事实、可观察结果和未验证的质量判断。

## 假设与检验

### H1：有效 `subsample` 与预期基线不一致，可能解释此前参数对照为何无效

- **若成立，应观察到：** 旧 run 的 resolved config / preflight 记录 `subsample=4`；正确配置的 run 应从 `configs/base.yaml` 继承 `subsample=8`，且同一对照中只改变该字段。
- **观察：** `20261127T124200Z_37a110d59563` 的 `resolved_config.yaml` 和 `config_sources.json` 记录值为 4；校正 run `20261127T123857Z_d58f7fe018a0` 的 `resolved_config.yaml`、`preflight.json` 与 `config_sources.json` 均记录值为 8，来源是 `configs/base.yaml`。两者 `matching_conf_thr=0.0`，图像/实现来源一致；点数分别为 354,140 与 117,830。
- **结论：** 配置生效值差异已由证据确认；它使此前宣称为 `subsample=8` 的旧记录不能代表该配置。当前两次记录构成 subsample 单字段对照。点数变化不等于几何质量变化，不能把它直接称为根因已修复或质量提升。

### H2：图像配对结构或实际视觉重叠不足，可能限制重建

- **若成立，应观察到：** 配对图断开、边/节点缺失，或实际视觉重叠/匹配证据不足。
- **观察：** 校正 run 的 `pair_graph.json` 记录 7 个节点、6 条逻辑无向边、12 条有向项，结构上为一个连通分量；但 `visual_overlap.status` 是 `unverified`，实际模型 forward 调用次数及完整场景 pair matching metrics 未提供。
- **结论：** 结构连通只排除了“归档配对图明显断开”这一种情况；不能证明图像真实重叠充分，也不能据此确认或排除该假设。没有单独改变配对策略的对照 run。

### H3：提高 `matching_conf_thr` 会改变有效匹配并改善几何

- **若成立，应观察到：** 同一 `subsample` 下，只改变阈值后出现可复核的匹配指标或独立几何质量指标变化。
- **观察：** `20261127T123857Z_d58f7fe018a0` 为 `subsample=8 / matching_conf_thr=0.0`；`20261127T124329Z_00e999719f6d` 为 `subsample=8 / matching_conf_thr=0.1`。两次 `resolved_config.yaml` 与 preflight 的其他参数相同；两次均导出 117,830 点，后端最终损失快照均为 0.0236700699 / 0.9719859362。完整场景 pair metrics 和经验证的逐点置信度均 unavailable，质量验收仍为 false。
- **结论：** 该单变量运行对照已执行，但现有输出不能证明阈值提高或降低了几何质量；点数和损失相同也不能证明两种参数几何等价。

## 诊断结论

已确认的直接问题是配置生效值：校正 run 的 `subsample=8` 已在解析配置和 preflight 中得到双重核对。现有证据尚不能给出 scene_b 几何质量问题的根因，也不能宣称尺度、质量或完整 GPU/M2 验收通过。需要在质量指标和人工/独立几何检查有记录后再作结论。

## 未完成的验证

- 修正版本的 `scene_a` 回归 run `20261127T130613Z_8cb334c2711f` 已归档；配置语义哈希及运行实现来源哈希与基线一致，状态为 `succeeded`。但 run 的几何质量、真实 GPU pipeline 与 M2 验收标记均为 `false`，尺度为 `unverified`，因此不能写成完整质量回归通过。
- 本次 scene_a run 的运行前预测记录未随当前材料提供，无法核实是否曾在云端预先保存；不补造预测，详见 `PREDICTIONS.md`。
- 当前本地/云端证据显示运行分支为 `main`；个人 `submission/<名字>` 分支及最终提交仍需单独核实。
