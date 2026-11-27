# 参数对照

每次只相对 B0 改一项影响结果的设置。B3 的配对策略和它要求的窗口大小作为一次配对方案切换。各成功运行的完整生效配置和字段来源保存在同目录的 resolved_config.yaml 与 config_sources.json。

| 实验 | 运行 | subsample / matching_conf_thr / 配对策略 | 无向边 | 耗时（秒） | 峰值显存（GiB） | 点数 | 最近邻距离指标 |
|---|---|---|---:|---:|---:|---:|---:|
| B0 | [20261127T081944Z_d9406144cc3b](outputs/scene_b/20261127T081944Z_d9406144cc3b/run_manifest.json) | 4 / 0.0 / explicit | 6 | 61.43 | 3.258 | 354,140 | 0.865% |
| B1 | [20261127T082049Z_15463b4afb30](outputs/scene_b/20261127T082049Z_15463b4afb30/run_manifest.json) | 8 / 0.0 / explicit | 6 | 51.49 | 3.258 | 117,830 | 1.252% |
| B2 | [20261127T082143Z_1ef84f79eeac](outputs/scene_b/20261127T082143Z_1ef84f79eeac/run_manifest.json) | 4 / 1.0 / explicit | 6 | 62.38 | 3.258 | 354,140 | 0.865% |
| B3 | [20261127T082248Z_e96b0e03e606](outputs/scene_b/20261127T082248Z_e96b0e03e606/run_manifest.json) | 4 / 0.0 / sequential_window（窗口 2） | — | 0.11 | — | — | — |
| B4 | [20261127T082322Z_ea81cbf25810](outputs/scene_b/20261127T082322Z_ea81cbf25810/run_manifest.json) | 4 / 0.0 / complete | 21 | 134.68 | 3.262 | 1,221,896 | 0.980% |
| B5 | [20261127T082540Z_9ca3c0390a2d](outputs/scene_b/20261127T082540Z_9ca3c0390a2d/run_manifest.json) | 4 / 5.0 / explicit | 6 | 70.40 | 3.258 | 354,140 | 0.695% |

B3 在资源预检失败，表中耗时仅为失败前经过的时间。其他端到端耗时从 run_manifest.json 的 started_at_utc 到 ended_at_utc，峰值为 reconstruction.json 的 peak_allocated_gib。

## 质量迹象和选择

按 point_sources.npz 的 source_image_index 把点云按原图分组。对清单中相邻两组，各沿原始观测次序均匀抽最多 3000 点，求到对方全体点的双向最近邻距离中位数。距离以全场景坐标各轴 P5–P95 包围盒对角线归一化。表中为相邻视图对指标的中位数。清单顺序只用于对比同一组相邻视图，未当作拍摄时序输入。指标受输出密度、实际重叠、遮挡和场景尺度影响，适合与各视图点数和配对成本一起读。它不能确定绝对尺度或几何精度。各配置只有一次计时，尤其小的时间差不做稳定性能结论。

最终方案来自 B5。选用 subsample=4 和 matching_conf_thr=5.0，沿用场景配置声明的配对策略。B5 保持 7 台相机和原点数，指标比 B0 低，代价是本次端到端耗时增加。迁移时不再调整后端参数。
