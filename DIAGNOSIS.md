# DIAGNOSIS.md — scene_b 诊断

## 0. 结论

| 场景 | 相机 | 焦距离散（初→终） | 判定 |
|---|---|---|---|
| scene_a | 2 | 4.59% → 0.07% | 收敛 68 倍，健康 |
| scene_c | 3 | — → 1.35% | 收敛，健康 |
| scene_b | 7 | 4.20% → 7.62% | 发散 1.8 倍，异常 |

同一台相机的 7 张图真实焦距必然相同，优化器却把它们拉散到
566.73–611.70 px（极差 44.97），细损失同时由 scene_a 的 0.30670
升到 0.88553。说明优化器在扭曲内参以吸收残差。

## 1. 根因（精确到行）

配置链路本身是通的，问题出在最后一跳接错了目标：

| 层 | 位置 | 行为 |
|---|---|---|
| 配置 | configs/base.yaml:16 | matching_conf_thr: 0.0 |
| 适配 | src/reconlab/backends/mast3r.py:149 | 放进 upstream_kwargs 的 settings |
| 透传 | sparse_ga.py:190-191 | 以 **kw 传给 sparse_scene_optimizer |
| 形参 | sparse_ga.py:206 | matching_conf_thr=5. 成功接住 |
| 唯一使用点 | sparse_ga.py:343 | matching_check(x) = x.max() > matching_conf_thr |

matching_check 只用于把每条边分派给两个损失之一（sparse_ga.py:347-348），
它一个对应点都不删。真正删低置信对应的是另一个参数 min_conf_thr：

    # sparse_ga.py:766-768  load_corres()
    valid = confs > min_conf_thr if min_conf_thr else slice(None)

但 prepare_canonical_data 在 sparse_ga.py:139 被调用时没有传它
（签名默认 min_conf_thr=0，sparse_ga.py:683），而 0 是 falsy，
于是 :768 恒走 slice(None) —— 全部对应点无条件保留。

连带后果：matching_conf_thr=0.0 使 matching_check 恒真，所有边全走
loss_3d，loss_dust3r 回退路径一次都没被使用；且配置项名称与实际语义
（损失分支选择阈值）不一致，任何调参者都会被误导。

## 2. 修复

约束：vendor 字节不可改。sparse_io.py:16 与 mast3r.py:25 硬编码了
SPARSE_SOURCE_SHA256 / VENDOR_MANIFEST_SHA256，改 vendor 会让
inspect_vendor_sources() 直接抛 BackendError。

方案：新增 src/reconlab/backends/sparse_conf.py，复用既有
SparsePixelCapture（sparse_pixels.py:37-42）的同一机制 —— 按调用复制
alignment 的 __globals__，只在副本中替换 prepare_canonical_data 的
查找目标，把配置值注入为 min_conf_thr。
vendor 文件字节、vendor 模块及其模块级 globals 均不变。

改动两处（均在 src/reconlab/backends/mast3r.py）：
1. 第 24 行后新增 from .sparse_conf import ConfThresholdInjection
2. reconstruct() 中在 SparsePixelCapture 之后构造注入器，
   用 injection.alignment 替代 capture.alignment

## 3. 证明已修复

| 证据 | 实验 | 结果 |
|---|---|---|
| 注入发生 | 优化器日志 | 出现 [reconlab] prepare_canonical_data(min_conf_thr=…) |
| 非零阈值改变行为 | E3b thr=1.5 修复后 | 点数 354,140→34,442（1/10.28），细损失 0.88553→0.41881 |
| 零阈值行为不变 | E4 scene_a 修复后 | 14,734 点、0.00932/0.30670、extent 与基线逐位一致 |

修复前 E3 与 baseline 逐位相同（点数、损失、焦距离散、extent 全同，
仅 0.12 s 计时噪声），这是"配置未接线"的独特指纹。
修复后同一命令点数差 10.28 倍，说明注入真正生效。

代价必须说明：E3b 的 extent z 由 3.1996 塌到 2.1685（−32.2%），
thr=1.5 过滤过猛。修复生效不等于 1.5 是最优值。

## 4. 回归：scene_a 是否仍与基线一致

| 指标 | 基线 fbdc0de56d56 | 修复后 | 一致 |
|---|---|---|---|
| point_count | 14,734 | 14,734 | 是 |
| camera_count | 2 | 2 | 是 |
| 最终损失 | 0.00932/0.30670 | 0.00932/0.30670 | 是 |
| 最终焦距 | 443.79/444.09 | 443.79/444.09 | 是 |
| extent | 2.4493,1.2422,1.6878 | 2.4493,1.2422,1.6878 | 是 |

原因：thr=0.0 时 load_corres 仍走 slice(None)，修复在该取值下行为中性。
这正是选择注入而非改写逻辑的理由 —— 只补缺失通路，不改既有语义。

## 5. 三条假设与区分实验

H1 链式配对缺少闭环冗余。若成立，扩成 complete 的 21 条边后焦距离散应
显著下降进入 <3%。实验 E1（--set pairing.strategy=complete）：
边 6→21、点 354,140→1,221,896、耗时 26.15→79.75 s、峰值 3.259→3.262 GiB
（仅 +3 MiB）、焦距离散 7.62%→5.14%。判定：部分成立，非根因。

H2 subsample=4 匹配过密引入噪声。若成立，降到 8 后质量应改善。
实验 E2（--set backend.subsample=8）：点 354,140→117,830（1/3.006）、
焦距离散 7.62%→8.51%、细损失 0.88553→0.97199、三轴 extent 全缩小。
判定：排除。

H3 matching_conf_thr=0.0 实际不过滤。若成立，改成 1.5 应逐位不变；
一旦接入过滤路径则应变化。实验 E3/E3b 见第 3 节。判定：命中，为根因。

## 6. 运行清单

| run | 配置 | 点数 | 后端s | 峰值GiB | 粗/细损失 | 焦距离散 | extent |
|---|---|---|---|---|---|---|---|
| beb7047c | b 原配置 sub4/thr0 | 354,140 | 26.15 | 3.259 | 0.02282/0.88553 | 7.62% | 2.5432,1.6018,3.1996 |
| E1 | complete 21 边 | 1,221,896 | 79.75 | 3.262 | 0.02296/0.92755 | 5.14% | 2.5966,1.5830,3.0696 |
| E3 | 修复前 thr1.5 | 354,140 | 26.27 | 3.259 | 0.02282/0.88553 | 7.62% | 2.5432,1.6018,3.1996 |
| E3b | 修复后 thr1.5 | 34,442 | 26.00 | 未抽取 | 0.01927/0.41881 | 8.86% | 2.1445,1.5868,2.1685 |
| E2 | subsample 8 | 117,830 | 15.94 | 未抽取 | 0.02367/0.97199 | 8.51% | 2.3960,1.5301,2.8743 |
| E4 | scene_a 回归 | 14,734 | 4.26 | 未抽取 | 0.00932/0.30670 | 0.07% | 2.4493,1.2422,1.6878 |

E3b 与 E2 的峰值显存未单独抽取；该列已被 E1 证明不具区分力
（边数 3.5 倍仅 +3 MiB），不影响任何结论。

## 7. 边界

1. scene_b 几何质量仍未达标：全部配置中焦距离散最低 5.14%（E1），
   未见 <3% 的组合。本报告不宣称 scene_b 已修复到可用，
   只宣称配置失效这一缺陷已被定位、修复并验证。
2. 细损失不可跨配置比较：loss_2d 在 sparse_ga.py:425 以 loss/npix 归一化，
   npix 随配置改变（E1 约为基线 3.45 倍），故 PREDICTIONS 中
   "细损失 <0.5" 判据本身不成立，只能同配置纵向比较。此属预测设计失误。
3. 唯一可跨配置比较的代理是焦距离散度，但它只证明内参自洽性，
   不证明几何正确性。若设 shared_intrinsics: true，7 机共用单一焦距，
   该指标按定义变成 0%，与几何精度无关 —— 那是把尺子弄坏，故拒绝采用。
4. 单场景、单次运行、无真值（scale_status=unverified、
   point_confidence=unavailable），不做绝对精度结论与显著性声称。
5. 跨场景差异不可单独归因：a/c/b 同时改变了相机数、环数与 subsample，
   焦距离散虽随相机数单调上升（0.07%→1.35%→7.62%），但这是相关性。
