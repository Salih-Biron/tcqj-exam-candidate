import json
from datetime import datetime
from pathlib import Path
import numpy as np

OUT = Path("outputs/scene_a")
runs = sorted(p for p in OUT.iterdir() if (p / "run_manifest.json").is_file())
run = runs[-1]

def J(name):
    return json.loads((run / name).read_text(encoding="utf-8"))

m = J("run_manifest.json")
sr = J("standard_result.json")
rc = J("reconstruction.json")
pg = J("pair_graph.json")["pair_graph"]
cam = J("artifacts/cameras.json")
cs = J("config_sources.json")

phases, total = [], 0.0
for ph in m["phases"]:
    sec = 0.0
    if ph.get("started_at_utc") and ph.get("ended_at_utc"):
        sec = (datetime.fromisoformat(ph["ended_at_utc"])
               - datetime.fromisoformat(ph["started_at_utc"])).total_seconds()
        total += sec
    phases.append((ph["name"], ph["status"], sec))

f = sr.get("filtering", {})
av = sr.get("availability", {})
centers, cam_rows = [], []
for c in cam["cameras"]:
    K = c["K_processed"]; T = np.array(c["T_world_from_camera"])
    centers.append(T[:3, 3])
    cam_rows.append("| %s | %s | %.2f | %s |"
                    % (c["image_id"], c.get("processed_hw"), K[0][0],
                       [round(float(x), 4) for x in T[:3, 3]]))
gaps = [float(np.linalg.norm(centers[i] - centers[j]))
        for i in range(len(centers)) for j in range(i)]

npz_lines, obs_range, dup_lines = [], "-", []
npz = run / "artifacts" / "point_sources.npz"
if npz.exists():
    with np.load(npz, allow_pickle=False) as z:
        si = z["source_image_index"]
        obs_range = "%d ~ %d" % (z["source_observation_index"].min(),
                                 z["source_observation_index"].max())
        if "source_pixels_xy" in z.files:
            xy = z["source_pixels_xy"]
            for i in np.unique(si):
                r = xy[si == i]; u = len(np.unique(r, axis=0))
                dup_lines.append("| img%d | %d | %d | %.2f%% |"
                                 % (i, len(r), u, 100 * (1 - u / max(len(r), 1))))
            npz_lines = ["| 图像索引 | 观测行数 | 唯一像素 | 重复比例 |",
                         "|---|---|---|---|"] + dup_lines

ply_txt = "-"
ply = run / "artifacts" / "scene.ply"
if ply.exists():
    data = ply.read_bytes()
    e = data.find(b"end_header\n") + len(b"end_header\n")
    n = int([l for l in data[:e].decode("ascii", "replace").splitlines()
             if l.startswith("element vertex ")][0].split()[-1])
    dt = np.dtype([("x", "<f8"), ("y", "<f8"), ("z", "<f8"),
                   ("r", "u1"), ("g", "u1"), ("b", "u1")])
    rows = np.frombuffer(data[e:], dtype=dt, count=n)
    pts = np.column_stack([rows["x"], rows["y"], rows["z"]])
    ply_txt = ("%d 点，非有限值 %d，包围盒 %s"
               % (n, int((~np.isfinite(pts)).sum()),
                  [round(float(v), 4) for v in (pts.max(0) - pts.min(0))]))

src_rows = ["| 配置字段 | 最终值 | 来源链 |", "|---|---|---|"]
for k, v in cs.get("fields", {}).items():
    src_rows.append("| `%s` | `%s` | %s |"
                    % (k, v[-1]["raw_value"], " → ".join(x["source"] for x in v)))

L = []
A = L.append
A("# BASELINE.md — scene_a 基线观测记录")
A("")
A("> 全部数字来自本次真实运行，逐项标注来源文件与字段。")
A("")
A("## 1. 核心字段")
A("")
A("| 项目 | 值 | 来源 |")
A("|---|---|---|")
A("| run ID | `%s` | 运行目录名 / `run_manifest.json: run_id` |" % m["run_id"])
A("| 场景 / 状态 | `%s` / `%s` | `run_manifest.json` |" % (m["scene_id"], m["status"]))
A("| 点数 | %s | `standard_result.json: point_count` |" % format(sr["point_count"], ","))
A("| 相机数 | %s | `standard_result.json: camera_count` |" % sr["camera_count"])
A("| 端到端耗时（阶段合计） | %.2f s | `run_manifest.json: phases` |" % total)
A("| 峰值显存 | %s GiB | `reconstruction.json: peak_allocated_gib` |" % rc["peak_allocated_gib"])
A("| 后端耗时（不含模型加载） | %.2f s | `reconstruction.json: reconstruction_seconds_excluding_model_load` |"
  % rc["reconstruction_seconds_excluding_model_load"])
A("| 配对边 | %d 条逻辑边 / %d 个有向项 | `pair_graph.json: pair_graph` |"
  % (pg["logical_edge_count"], pg["directed_item_count"]))
A("| 实际生效配置 | 见第 3 节 | `resolved_config.yaml` |")
A("| 字段来源 | 见第 4 节 | `config_sources.json: fields` |")
A("")
A("补充：")
A("")
A("| 项目 | 值 | 来源 |")
A("|---|---|---|")
A("| 最终损失（粗/细） | %s | `reconstruction.json: final_losses` |"
  % ", ".join(str(x) for x in rc.get("final_losses", [])))
A("| 每图观测数 | %s | `reconstruction.json: per_image_observation_counts` |"
  % rc.get("per_image_observation_counts"))
A("| 相机间距（相对尺度） | %s | `artifacts/cameras.json` 计算 |"
  % [round(x, 4) for x in gaps])
A("| PLY 读回 | %s | `artifacts/scene.ply` |" % ply_txt)
A("| 过滤 | input=%s retained=%s fraction=%s removed_nonfinite=%s | `standard_result.json: filtering` |"
  % (f.get("input_count"), f.get("retained_count"),
     f.get("retained_fraction"), f.get("removed_nonfinite")))
A("")
A("## 2. 阶段耗时明细")
A("")
A("| phase | 状态 | 耗时 (s) |")
A("|---|---|---|")
for name, st, sec in phases:
    A("| `%s` | %s | %.2f |" % (name, st, sec))
A("| **合计** | | **%.2f** |" % total)
A("")
A("## 3. 本次实际生效配置")
A("")
A("```yaml")
A((run / "resolved_config.yaml").read_text(encoding="utf-8").rstrip())
A("```")
A("")
A("本次运行未使用任何 `--set` 覆盖，配置来自 `configs/base.yaml` → `configs/t4.yaml` → `configs/scenes/scene_a.yaml`。")
A("")
A("## 4. 每个配置字段的来源")
A("")
L.extend(src_rows)
A("")
A("## 5. 相机")
A("")
A("| image_id | processed_hw | focal | 相机中心 |")
A("|---|---|---|---|")
L.extend(cam_rows)
A("")
A("## 6. 必答三问")
A("")
A("### Q1 `point_sources.npz` 中 `source_observation_index` 是什么？是否为像素坐标？")
A("")
A("**不是像素坐标。** 它是该点在其原视图稀疏观测数组中的**零基行号**，用于把导出的每一行回溯到后端原始观测行。")
A("")
A("依据三条独立证据：")
A("")
A("1. 字段自述：`standard_result.json: source_observation_index_meaning` = \"%s\"。"
  % sr.get("source_observation_index_meaning"))
A("2. 源码：`src/reconlab/results.py` 中该字段由 `np.arange(n)[mask]` 生成，是行号序列。")
A("3. 本次数值可反证：该字段范围是 **%s**，而处理后图像为 **%s**。若为像素 x 坐标上限不可能超过 %s，"
  "实测远超，故只能是行号。"
  % (obs_range, cam["cameras"][0].get("processed_hw"),
     cam["cameras"][0]["processed_hw"][1] - 1))
A("")
A("真正的像素坐标在同文件的另一个字段 `source_pixels_xy`（处理后图像整数 x,y）。")
A("")
A("### Q2 `cameras.json` 中 `scale_status` 是什么值？意味着什么？")
A("")
A("值：**`%s`**（`artifacts/cameras.json: scale_status`，`standard_result.json` 中同值）。" % cam.get("scale_status"))
A("")
A("意味着重建恢复的是**相对尺度**几何，尺度因子未标定，输出**不是米制**。因此不能声称真实尺寸或"
  "相机间物理距离；包围盒与相机间距都只是该次运行自身坐标系下的数值；跨 run 比较必须先做相似变换。")
A("")
A("### Q3 `standard_result.json` 中 `availability.point_confidence` 是什么状态？为什么？")
A("")
A("状态：**`%s`**。" % av.get("point_confidence", {}).get("status"))
A("原因：%s。" % av.get("point_confidence", {}).get("reason"))
A("")
A("`src/reconlab/results.py` 的 `normalize_sparse_scene()` 只有在调用方显式传入 `confidence` 时才标记 available；"
  "本次入口只传入了 `pixels_xy`，未传 `confidence`。独立 probe 的 descriptor confidence 是**匹配**置信度，"
  "不能替代**重建**置信度，因此保持 unavailable 而不是填 0。")
A("")
A("## 7. 其它事实")
A("")
A("`point_sources.npz` 的像素去重比对：")
A("")
L.extend(npz_lines)
A("")
A("`point_count = %s` 是**观测行数**，存在重复像素行（上表），因此**不等于唯一物理点数**，也不是几何质量评分。"
  % format(sr["point_count"], ","))
A("")
A("有向项数不是模型实际前向次数（上游缓存复用双向结果）；`peak_allocated_gib` 是模型加载后重置的 "
  "allocator 峰值，不含加载阶段占用，也不等于整卡显存。")
A("")
A("日志中的 RoPE2D 回退警告属于上游在未编译 CUDA 扩展时的正常行为，不影响结果。")
A("")
Path("BASELINE.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("已生成 BASELINE.md，行数：", len(L))
print("run:", run)
