#!/usr/bin/env python3
"""Compare scene exports using within-run, scale-normalized cross-view distances."""

import argparse
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from reconlab.exporter import read_scene_ply


def pair_distances(left, right):
    def sample(view):
        rows = np.linspace(0, len(view) - 1, min(3000, len(view)), dtype=int)
        return view[rows]

    return np.concatenate((
        cKDTree(right).query(sample(left))[0],
        cKDTree(left).query(sample(right))[0],
    ))


def summarize(run):
    manifest = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    if manifest["status"] != "succeeded":
        raise ValueError(f"Expected a successful reconstruction: {run}")
    standard = json.loads((run / "standard_result.json").read_text(encoding="utf-8"))
    images = standard["image_ids"]
    points, _ = read_scene_ply(run / "artifacts/scene.ply")
    with np.load(run / "artifacts/point_sources.npz", allow_pickle=False) as sources:
        view_index = sources["source_image_index"]
    if view_index.shape != (len(points),) or view_index.dtype.kind not in "iu":
        raise ValueError(f"Point source indices are invalid: {run}")
    if not (0 <= view_index.min() <= view_index.max() < len(images)):
        raise ValueError(f"Point source indices are out of range: {run}")
    views = [points[view_index == index] for index in range(len(images))]
    lower, upper = np.percentile(points, [5, 95], axis=0)
    diagonal = float(np.linalg.norm(upper - lower))
    if not np.isfinite(diagonal) or diagonal <= 0 or len(views) < 2:
        raise ValueError(f"Cannot normalize a degenerate scene: {run}")
    pairs = []
    for idx, (left, right) in enumerate(zip(views, views[1:])):
        p50 = p90 = None
        if len(left) and len(right):
            p50, p90 = map(float, np.percentile(pair_distances(left, right), [50, 90])
                          * (100 / diagonal))
        pairs.append({
            "pair": images[idx:idx + 2],
            "p50_percent": p50,
            "p90_percent": p90,
        })
    valid = [pair["p50_percent"] for pair in pairs if pair["p50_percent"] is not None]
    return {
        "run_id": manifest["run_id"],
        "images": images,
        "view_counts": [len(view) for view in views],
        "robust_bbox_diagonal": diagonal,
        "pairs": pairs,
        "median_pair_p50_percent": median(valid) if valid else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps([summarize(run) for run in args.runs], ensure_ascii=False,
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
