"""从一次 run 的产物中提取可核对指标。不加载模型、不需要 GPU。"""
import argparse, hashlib, json
from datetime import datetime
from pathlib import Path
import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="outputs/<scene>/<run_id>")
    a = ap.parse_args()
    run = Path(a.run)
    if not run.is_dir():
        raise SystemExit("run 目录不存在: %s" % run)
    print("=" * 70)
    print("RUN:", run)
    print("=" * 70)

    m = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    print("\n[1] run ID / 状态 / 端到端耗时  (source: run_manifest.json)")
    print("  run_id:", m.get("run_id"))
    print("  scene_id:", m.get("scene_id"))
    print("  status:", m.get("status"))
    total = 0.0
    for ph in m.get("phases", []):
        if ph.get("started_at_utc") and ph.get("ended_at_utc"):
            sec = (datetime.fromisoformat(ph["ended_at_utc"])
                   - datetime.fromisoformat(ph["started_at_utc"])).total_seconds()
            total += sec
            print("    %-24s %-10s %8.2fs" % (ph["name"], ph["status"], sec))
    print("    %-24s %-10s %8.2fs" % ("(各阶段合计)", "", total))

    sr = json.loads((run / "standard_result.json").read_text(encoding="utf-8"))
    print("\n[2] 点数 / 相机数  (source: standard_result.json)")
    print("  point_count:", sr.get("point_count"))
    print("  camera_count:", sr.get("camera_count"))
    print("  scale_status:", sr.get("scale_status"))
    print("  availability.point_confidence:",
          json.dumps(sr.get("availability", {}).get("point_confidence"), ensure_ascii=False))
    print("  availability.source_pixels_xy:",
          json.dumps(sr.get("availability", {}).get("source_pixels_xy"), ensure_ascii=False))
    f = sr.get("filtering", {})
    print("  filtering: input=%s retained=%s fraction=%s removed_nonfinite=%s"
          % (f.get("input_count"), f.get("retained_count"),
             f.get("retained_fraction"), f.get("removed_nonfinite")))
    print("  source_observation_index_meaning:",
          sr.get("source_observation_index_meaning"))

    rc = json.loads((run / "reconstruction.json").read_text(encoding="utf-8"))
    print("\n[3] 峰值显存 / 后端耗时  (source: reconstruction.json)")
    print("  peak_allocated_gib:", rc.get("peak_allocated_gib"))
    print("  backend_seconds_excluding_model_load:",
          rc.get("reconstruction_seconds_excluding_model_load"))
    print("  final_losses:", rc.get("final_losses"))
    print("  logical_edge_count:", rc.get("logical_edge_count"))
    print("  directed_pair_count:", rc.get("directed_pair_count"))
    print("  per_image_observation_counts:", rc.get("per_image_observation_counts"))
    print("  weight_sha256:", rc.get("weight_sha256"))
    print("  manifest_sha256:", rc.get("manifest_sha256"))

    pg = json.loads((run / "pair_graph.json").read_text(encoding="utf-8"))["pair_graph"]
    print("\n[4] 配对图  (source: pair_graph.json)")
    print("  strategy_parameters:", pg.get("strategy_parameters"))
    print("  logical_edge_count:", pg.get("logical_edge_count"))
    print("  directed_item_count:", pg.get("directed_item_count"))
    print("  connected_components:", pg.get("connected_components"))
    for e in pg.get("edges", []):
        print("    edge:", e["id_a"], "<->", e["id_b"])

    print("\n[5] 实际生效配置  (source: resolved_config.yaml)")
    print((run / "resolved_config.yaml").read_text(encoding="utf-8"))
    cs = json.loads((run / "config_sources.json").read_text(encoding="utf-8"))
    print("  --- 每个字段的来源 (config_sources.json) ---")
    for k, v in cs.get("fields", {}).items():
        srcs = [x.get("source") for x in v]
        vals = [x.get("raw_value") for x in v]
        print("    %-32s <- %s  %s" % (k, srcs, vals))

    cam_path = run / "artifacts" / "cameras.json"
    if cam_path.exists():
        cam = json.loads(cam_path.read_text(encoding="utf-8"))
        print("\n[6] 相机  (source: artifacts/cameras.json)")
        print("  reference_image_id:", cam.get("reference_image_id"))
        print("  scale_status:", cam.get("scale_status"))
        centers = []
        for c in cam.get("cameras", []):
            K = c["K_processed"]
            T = np.array(c["T_world_from_camera"])
            centers.append(T[:3, 3])
            print("    %-10s hw=%s focal=%.2f center=%s"
                  % (c["image_id"], c.get("processed_hw"), K[0][0],
                     [round(x, 4) for x in T[:3, 3]]))
        if len(centers) > 1:
            d = [float(np.linalg.norm(centers[i] - centers[j]))
                 for i in range(len(centers)) for j in range(i)]
            print("  camera_center_gaps:", [round(x, 4) for x in d])

    npz = run / "artifacts" / "point_sources.npz"
    if npz.exists():
        with np.load(npz, allow_pickle=False) as z:
            print("\n[7] 点来源  (source: artifacts/point_sources.npz)")
            print("  keys:", sorted(z.files))
            si = z["source_image_index"]
            print("  observations_per_image:",
                  {int(i): int((si == i).sum()) for i in np.unique(si)})
            soi = z["source_observation_index"]
            print("  source_observation_index range: %d ~ %d" % (soi.min(), soi.max()))
            if "source_pixels_xy" in z.files:
                xy = z["source_pixels_xy"]
                print("  source_pixels_xy shape=%s dtype=%s range=[%s, %s]"
                      % (xy.shape, xy.dtype, xy.min(), xy.max()))
                for i in np.unique(si):
                    r = xy[si == i]
                    u = len(np.unique(r, axis=0))
                    print("    img%d rows=%d unique_xy=%d dup_ratio=%.2f%%"
                          % (i, len(r), u, 100 * (1 - u / max(len(r), 1))))

    ply = run / "artifacts" / "scene.ply"
    if ply.exists():
        data = ply.read_bytes()
        e = data.find(b"end_header\n") + len(b"end_header\n")
        n = None
        for line in data[:e].decode("ascii", "replace").splitlines():
            if line.startswith("element vertex "):
                n = int(line.split()[-1])
        dt = np.dtype([("x", "<f8"), ("y", "<f8"), ("z", "<f8"),
                       ("r", "u1"), ("g", "u1"), ("b", "u1")])
        rows = np.frombuffer(data[e:], dtype=dt, count=n)
        pts = np.column_stack([rows["x"], rows["y"], rows["z"]])
        print("\n[8] PLY  (source: artifacts/scene.ply)")
        print("  bytes=%d  points=%d  nonfinite=%d"
              % (len(data), n, int((~np.isfinite(pts)).sum())))
        print("  bbox_min:", [round(float(v), 4) for v in pts.min(0)])
        print("  bbox_max:", [round(float(v), 4) for v in pts.max(0)])
        print("  extent  :", [round(float(v), 4) for v in (pts.max(0) - pts.min(0))])

    lg = run / "reconstruction_optimizer.log"
    if lg.exists():
        import re
        body = lg.read_text(encoding="utf-8", errors="replace")
        print("\n[9] 优化日志  (source: reconstruction_optimizer.log)")
        print("  >> final loss:", re.findall(r">> final loss = (\S+)", body))
        print("  init focals  :", re.findall(r"init focals =\s*\[([^\]]+)\]", body))
        print("  Final focals :", re.findall(r"Final focals =\s*\[([^\]]+)\]", body))


if __name__ == "__main__":
    main()
