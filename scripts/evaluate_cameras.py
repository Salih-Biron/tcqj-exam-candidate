"""Measure consistency between exported cameras and independently matched image features."""
import hashlib
import json
from itertools import combinations
from pathlib import Path
import sys
import cv2
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def sampson_distance(xy1, xy2, fundamental):
    """Square root of Sampson error in processed-image pixels."""
    fundamental = np.asarray(fundamental, dtype=float)
    normal = np.linalg.norm(fundamental)
    if normal < 1e-14:
        return np.empty(0)
    fundamental = fundamental / normal
    line2, line1 = xy1 @ fundamental.T, xy2 @ fundamental
    denom = np.sqrt((line2[:, :2]**2 + line1[:, :2]**2).sum(1))
    valid = denom > 1e-12
    return np.abs((xy2 * line2).sum(1)[valid]) / denom[valid]

def evaluate(run):
    camera_list = read(run / "artifacts/cameras.json")["cameras"]
    scene = read(run / "run_manifest.json")["scene_id"]
    preprocessing = read(run / "image_preprocessing.json")["records"]
    sift = cv2.SIFT_create(nfeatures=1600)
    features = []
    for cam, record in zip(camera_list, preprocessing, strict=True):
        assert cam["image_id"] == record["image_id"]
        image_path = ROOT / "data" / scene / record["relative_path"]
        if hashlib.sha256(image_path.read_bytes()).hexdigest() != record["file_sha256"]:
            raise ValueError("Run input hash differs from current image: " + str(image_path))
        with Image.open(image_path) as f:
            gray = ImageOps.exif_transpose(f).convert("L")
            gray = gray.resize(tuple(reversed(record["resize_hw"])), Image.Resampling.LANCZOS)
            gray = gray.crop(record["crop_xyxy"])
        keypoints, descriptors = sift.detectAndCompute(np.asarray(gray), None)
        features.append((keypoints, descriptors))
    matcher = cv2.BFMatcher()
    summaries = []
    for i, j in combinations(range(len(camera_list)), 2):
        ki, di = features[i]
        kj, dj = features[j]
        if min(len(ki), len(kj)) < 8 or di is None or dj is None:
            continue
        pairs = [(row[0].queryIdx, row[0].trainIdx)
                 for row in matcher.knnMatch(di, dj, k=2)
                 if len(row) == 2 and row[0].distance < 0.72 * row[1].distance]
        if len(pairs) < 12:
            continue
        x1 = np.array([ki[a].pt for a,b in pairs])
        x2 = np.array([kj[b].pt for a,b in pairs])
        cv2.setRNGSeed(42)
        _, hmask = cv2.findHomography(x1, x2, cv2.RANSAC, 1.0)
        homography_ratio = float(hmask.mean()) if hmask is not None else None
        cv2.setRNGSeed(42)
        _, mask = cv2.findFundamentalMat(x1,x2,cv2.FM_RANSAC,1.0,0.99)
        if mask is None or mask.sum() < 12:
            continue
        mask = mask.reshape(-1).astype(bool)
        xy1 = np.column_stack((x1[mask],np.ones(mask.sum())))
        xy2 = np.column_stack((x2[mask],np.ones(mask.sum())))
        a,b = camera_list[i],camera_list[j]
        relative = np.array(b["T_camera_from_world"]) @ np.array(a["T_world_from_camera"])
        x,y,z = relative[:3,3]
        skew = np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
        fund = np.linalg.inv(b["K_processed"]).T @ skew @ relative[:3,:3] @ np.linalg.inv(a["K_processed"])
        distances = sampson_distance(xy1, xy2, fund)
        if len(distances) == 0:
            continue
        summaries.append(dict(pair=[a["image_id"],b["image_id"]],count=len(distances),
                              ratio_test_matches=len(pairs), homography_inlier_fraction=homography_ratio,
                              median_sampson_px=float(np.median(distances))))
    return {"run_id":run.name, "opencv_version":cv2.__version__,
            "scope":"Independent SIFT ratio-0.72 matches, F-RANSAC 1px inliers; exported-camera epipolar consistency, not ground-truth 3D accuracy. Homography dominance can indicate planar/pure-rotation/low-parallax degeneracy.",
            "pairwise":summaries,"median_of_pair_medians_px":float(np.median(
        [p["median_sampson_px"] for p in summaries])) if summaries else None}
if __name__=="__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])),indent=2,allow_nan=False))
