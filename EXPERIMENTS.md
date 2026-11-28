# 参数、质量与成本实验

正式实验使用同一 CloudStudio T4、Python 3.11.1、torch 2.5.1+cu121；顺序执行，每次重新加载模型、新建缓存，未复用跨 run 缓存。原先 torch2.10 + 临时 cuBLAS 的定位实验不计入下表。

## 事前预测与控制变量

预测在云端 `PREDICTIONS.md` 中先于运行追加。原 B 的完整实际配置为 explicit、subsample4、matching_conf_thr0、100/100次迭代、lr0.07/0.01、shared_intrinsics=false、fp32、long_edge512。所有对照保留7张原图。

- 以原 B 为锚点，完整图实验仅改变 `pairing.strategy`；采样实验仅改变 `backend.subsample`；阈值实验仅改变 `backend.matching_conf_thr`。
- 组合 complete+s8 相对于 complete+s4 只改 subsample。组合相对于原 B 有两个变化，不能把收益单独归因于其中一个参数。
- 下表每行的完整配置均保存在相应 `outputs/<scene>/<run>/resolved_config.yaml`，来源覆盖链保存在 `config_sources.json`，而不是只记录变化项。

## 实测结果

时间与显存口径沿用 BASELINE.md；单次测量、无重复计时统计，不把小时间差解释为稳定加速。

| 实验 | run ID | 边数 | 观测点 | 端到端s | 核心s | 峰值分配GiB | 独立残差px |
|---|---|---:|---:|---:|---:|---:|---:|
| A基线 | `20261128T073517Z_b17bb252282a` | 1 | 14734 | 34.063 | 5.200 | 3.167240 | 0.080225 |
| A回归 | `20261128T074535Z_acf3ac97814b` | 1 | 14734 | 32.537 | 4.229 | 3.167240 | 0.080225 |
| B原始链 s4 t0 | `20261128T073553Z_5041f7e12b4b` | 6 | 354140 | 57.032 | 26.366 | 3.258123 | 0.771286 |
| B完整图 s4 t0 | `20261128T073653Z_e1e4d76cba11` | 21 | 1221896 | 115.049 | 80.393 | 3.260912 | 0.385671 |
| B原始链 s8 t0 | `20261128T073851Z_209d0d781ce5` | 6 | 117830 | 46.702 | 16.618 | 3.257534 | 0.941827 |
| B原始链 s4 t5 | `20261128T073940Z_82acb9416334` | 6 | 354140 | 62.909 | 29.802 | 3.258123 | 3.418562 |
| B完整图 s8 t0 | `20261128T074046Z_4bd1da00f047` | 21 | 405464 | 75.031 | 44.604 | 3.260326 | 0.426552 |
| B配置修复复现 | `20261128T074611Z_fbc42d0078df` | 21 | 405464 | 74.147 | 43.850 | 3.260326 | 0.426552 |
| C迁移 | `20261128T074727Z_906af428337f` | 3 | 55580 | 37.085 | 8.691 | 3.254714 | 0.541052 |

## 如何判断变化

`scripts/evaluate_cameras.py` 对原图按记录的 EXIF、resize、crop 处理；SIFT最多1600特征，0.72 ratio筛选，F-RANSAC 1px/0.99置信度、OpenCV随机种子42建立一组与重建算法独立的对应。使用导出相机推导 `F=K₂⁻ᵀ[t]×RK₁⁻¹`，计算每对图的 sqrt(Sampson error) 中位数，再取这些中位数的中位数。所有正式结果使用 OpenCV 5.1.0，各对匹配数和残差见每个 run 的 `independent_quality.json`。公式通过无噪声合成两相机投影和2px竖向扰动的解析检查。

该指标衡量已选择对应下的相机极线一致性，数值低表示这项自洽性好。它不是地面真值3D误差，不检验深度、绝对尺度、完整覆盖、匹配全部正确或真实表面形状。RANSAC筛选可能偏向可解释的子集；平面/低视差/纯旋转可使指标具有歧义。`homography_inlier_fraction` 提供退化迹象，不独自证明退化或不退化。观测点数不是独立物理点数；更多观测也会包含同一表面的重复来源。

## 对账与选择

1. 完整图只改配对策略：边数6→21，残差0.771286→0.385671px，点数354140→1221896，时间57.032→115.049s。符合“额外跨视角约束改善链式漂移”的预测，同时代价显著增加，不能从低残差直接推断整体形状已正确。
2. 原图链只改subsample4→8：点数减少约67%，端到端57.032→46.702s，核心26.366→16.618s；残差升至0.941827px。采样稀疏更省代价的预测成立，几何一致性有所下降，峰值显存几乎没降，因为模型/推理占主导，不能承诺点数减少会等比例省显存。
3. 原图链只改阈值0→5：点数完全相同，残差升至3.418562px。与“如果所有配对最大置信度高于5，则近似不变”的条件预测不符；该前提未被观测支持，不能声称已实际测量各对置信度最大值。源码 `sparse_ga.py:343` 是配对级 `x.max()>matching_conf_thr` 分支，影响匹配约束/DUSt3R回归分支，不是逐点剪枝。阈值实验两个优化loss降至约0.000431/0.000252，独立残差却变差：目标/有效约束发生变化时，loss小不能证明质量好。保留阈值0。
4. 完整图中只改subsample4→8：观测数1221896→405464，时间115.049→75.031s，残差0.385671→0.426552px。最终选择complete+s8+t0：相对原链，残差约改善45%；相对complete+s4，时间约少35%、观测数约少67%，接受残差约增11%。这是本数据与该指标下的折中，未建立普适最优性。

最终方案已写入scene_b配置并另行复现，A/C原配置已经继承相同的complete+s8+t0，没有为C单独调整。源配置复现的B与CLI组合对照的点坐标、内参、位姿最大绝对差均为0；A回归与A基线的这些差也为0，见 `evidence/regression-check.json`。

## 配置存档索引

- A基线：`outputs/scene_a/20261128T073517Z_b17bb252282a/resolved_config.yaml`；pairing=complete，subsample=8，thr=0.0。
- A回归：`outputs/scene_a/20261128T074535Z_acf3ac97814b/resolved_config.yaml`；pairing=complete，subsample=8，thr=0.0。
- B原始链 s4 t0：`outputs/scene_b/20261128T073553Z_5041f7e12b4b/resolved_config.yaml`；pairing=explicit，subsample=4，thr=0.0。
- B完整图 s4 t0：`outputs/scene_b/20261128T073653Z_e1e4d76cba11/resolved_config.yaml`；pairing=complete，subsample=4，thr=0.0。
- B原始链 s8 t0：`outputs/scene_b/20261128T073851Z_209d0d781ce5/resolved_config.yaml`；pairing=explicit，subsample=8，thr=0.0。
- B原始链 s4 t5：`outputs/scene_b/20261128T073940Z_82acb9416334/resolved_config.yaml`；pairing=explicit，subsample=4，thr=5.0。
- B完整图 s8 t0：`outputs/scene_b/20261128T074046Z_4bd1da00f047/resolved_config.yaml`；pairing=complete，subsample=8，thr=0.0。
- B配置修复复现：`outputs/scene_b/20261128T074611Z_fbc42d0078df/resolved_config.yaml`；pairing=complete，subsample=8，thr=0.0。
- C迁移：`outputs/scene_c/20261128T074727Z_906af428337f/resolved_config.yaml`；pairing=complete，subsample=8，thr=0.0。
