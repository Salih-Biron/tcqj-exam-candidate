"""Verify the delivered official runs without loading model weights or using CUDA."""
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    runs = read(ROOT / "evidence/official-runs.json")
    require(len(runs) == 9, "Expected all nine official runs")
    checked = 0
    for item in runs:
        run = ROOT / "outputs" / item["scene"] / item["run_id"]
        manifest = read(run / "run_manifest.json")
        require(manifest["run_id"] == item["run_id"], str(run))
        require(manifest["status"] == "succeeded", str(run))
        require(len(manifest["phases"]) == 10, "Incomplete phase list: " + str(run))
        require(all(p["status"] == "succeeded" for p in manifest["phases"]), str(run))
        for relative, recorded in manifest["provenance"]["evidence_files"].items():
            path = run / relative
            content = path.read_bytes()
            require(len(content) == recorded["bytes"], "Size mismatch: " + str(path))
            require(hashlib.sha256(content).hexdigest() == recorded["sha256"],
                    "Hash mismatch: " + str(path))
            checked += 1
        index = read(run / "artifacts/artifacts.json")
        require(index["point_count"] == item["points"], "Point count: " + str(run))
        cameras = read(run / "artifacts/cameras.json")["cameras"]
        require(len(cameras) == item["cameras"] == index["camera_count"], str(run))
        with np.load(run / "artifacts/point_sources.npz", allow_pickle=False) as source:
            require(len(source["source_image_index"]) == item["points"], str(run))
            require(len(source["source_observation_index"]) == item["points"], str(run))
        quality = read(run / "independent_quality.json")
        require(quality == item["quality"], "Quality index differs: " + str(run))
    inputs = read(ROOT / "evidence/regression-check.json")["verified_inputs"]
    require(len(inputs) == 12, "Expected twelve input entries")
    for item in inputs:
        require(hashlib.sha256((ROOT / item["file"]).read_bytes()).hexdigest()
                == item["sha256"], "Input hash differs: " + item["file"])
    print(f"PASS: {len(runs)} official runs, {checked} recorded evidence hashes, "
          f"source row counts, quality indexes and {len(inputs)} input hashes")


if __name__ == "__main__":
    main()
