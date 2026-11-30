"""Prepare a 100-image pool from COCO 2017 validation with open licenses and scene clusters.

Downloads only annotations_trainval2017.zip (extracts instances_val2017.json)
and downloads the selected 100 images directly from official COCO URLs.
Generates `data_manifest.csv` and `data/pool_ground_truth.json` (used ONLY for
independent post-hoc verification, never fed into the sampling algorithms).
"""

from __future__ import annotations

import hashlib
import json
import random
import zipfile
from collections import defaultdict
from pathlib import Path

import pandas as pd
import requests
from tqdm import tqdm

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
IMG_DIR = ROOT / "data" / "pool_images"
ANNOT_ZIP_URL = "http://images.cocodataset.org/annotations/annotations_trainval2017.zip"
ANNOT_ZIP_PATH = RAW_DIR / "annotations_trainval2017.zip"
INSTANCES_JSON_PATH = RAW_DIR / "instances_val2017.json"
MANIFEST_PATH = ROOT / "data_manifest.csv"
GT_META_PATH = ROOT / "data" / "pool_ground_truth.json"

SEED = 16
RIGHTS_CHECKED_ON = "2026-11-30"
RIGHTS_CHECKED_BY = "PhamQuangNam"

# Open Creative Commons licenses in COCO 2017 that allow sharing with attribution:
# 4: Attribution License (CC BY 2.0)
# 5: Attribution-ShareAlike License (CC BY-SA 2.0)
OPEN_LICENSE_IDS = {4, 5}

# Scene buckets representing a realistic imbalanced pool with repeated scenes
# (total = 100 images). Each bucket is defined by mutually exclusive priority rules
# on COCO object categories, purely to assemble an imbalanced pool from real COCO val2017.
SCENE_QUOTAS = [
    ("street-traffic", 30),      # urban street / vehicles + pedestrians
    ("ski-snow", 22),            # snowy ski/snowboard slopes (many visually similar shots)
    ("surf-ocean", 18),          # ocean surfing scenes (many similar wave shots)
    ("tennis-court", 12),        # tennis court matches
    ("baseball-field", 8),       # baseball field games
    ("train-railway", 5),        # trains / railway stations
    ("kitchen-dining", 5),       # indoor kitchen / dining scenes
]


def download_file(url: str, dest: Path, retries: int = 5) -> None:
    import time
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, stream=True, timeout=60) as resp:
                resp.raise_for_status()
                total = int(resp.headers.get("content-length", 0))
                with open(tmp_path, "wb") as f, tqdm(
                    total=total, unit="B", unit_scale=True, desc=dest.name, leave=False
                ) as pbar:
                    for chunk in resp.iter_content(chunk_size=1024 * 256):
                        if chunk:
                            f.write(chunk)
                            pbar.update(len(chunk))
            tmp_path.replace(dest)
            return
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            if attempt == retries:
                raise
            time.sleep(1.5 * attempt)


def ensure_instances_json() -> Path:
    if INSTANCES_JSON_PATH.exists():
        return INSTANCES_JSON_PATH
    if not ANNOT_ZIP_PATH.exists():
        print(f"Downloading COCO 2017 annotations from {ANNOT_ZIP_URL} ...")
        download_file(ANNOT_ZIP_URL, ANNOT_ZIP_PATH)
    print("Extracting annotations/instances_val2017.json ...")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ANNOT_ZIP_PATH, "r") as zf:
        with zf.open("annotations/instances_val2017.json") as src, open(
            INSTANCES_JSON_PATH, "wb"
        ) as dst:
            dst.write(src.read())
    return INSTANCES_JSON_PATH


def classify_scene(cat_names: set[str]) -> str | None:
    if {"skis", "snowboard"} & cat_names:
        return "ski-snow"
    if "surfboard" in cat_names:
        return "surf-ocean"
    if "tennis racket" in cat_names:
        return "tennis-court"
    if {"baseball bat", "baseball glove"} & cat_names:
        return "baseball-field"
    if "train" in cat_names:
        return "train-railway"
    if ({"car", "bus", "truck", "motorcycle"} & cat_names) and (
        {"person", "traffic light", "bicycle"} & cat_names
    ):
        return "street-traffic"
    if ({"oven", "refrigerator", "sink", "microwave"} & cat_names) and (
        {"bowl", "cup", "bottle", "chair", "dining table"} & cat_names
    ):
        return "kitchen-dining"
    return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    rng = random.Random(SEED)
    json_path = ensure_instances_json()
    with open(json_path, "r", encoding="utf-8") as f:
        coco = json.load(f)

    cat_id_to_name = {c["id"]: c["name"] for c in coco["categories"]}
    lic_id_to_info = {l["id"]: l for l in coco["licenses"]}

    anns_by_img: dict[int, list[dict]] = defaultdict(list)
    for ann in coco["annotations"]:
        anns_by_img[ann["image_id"]].append(ann)

    buckets: dict[str, list[dict]] = defaultdict(list)
    for img in coco["images"]:
        if img["license"] not in OPEN_LICENSE_IDS:
            continue
        anns = anns_by_img.get(img["id"], [])
        if not anns:
            continue
        cat_names = {cat_id_to_name[a["category_id"]] for a in anns}
        scene = classify_scene(cat_names)
        if scene is not None:
            buckets[scene].append(img)

    print("Available open-license COCO val2017 candidates per scene:")
    for scene, quota in SCENE_QUOTAS:
        print(f"  {scene:16s}: {len(buckets[scene]):4d} available (quota {quota})")

    selected_items: list[tuple[str, dict]] = []
    for scene, quota in SCENE_QUOTAS:
        candidates = sorted(buckets[scene], key=lambda x: x["id"])
        assert len(candidates) >= quota, f"Not enough candidates for {scene}"
        chosen = rng.sample(candidates, quota)
        for img in chosen:
            selected_items.append((scene, img))

    # Deterministic shuffle of the 100 pool items
    rng.shuffle(selected_items)

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    manifest_rows = []
    gt_records = {}

    for idx, (scene, img) in enumerate(tqdm(selected_items, desc="Downloading 100 COCO images"), start=1):
        sample_id = f"coco-{idx:03d}"
        file_path = IMG_DIR / f"{sample_id}.jpg"
        coco_url = img["coco_url"]
        if not file_path.exists():
            download_file(coco_url, file_path)

        checksum = sha256_file(file_path)
        lic = lic_id_to_info[img["license"]]
        lic_ref = f"{lic['name']} ({lic['url']})"

        anns = anns_by_img[img["id"]]
        areas = [float(a["area"]) for a in anns]
        small_count = sum(1 for a in areas if a < 32 * 32)
        has_crowd = any(int(a.get("iscrowd", 0)) == 1 for a in anns)
        cat_counts: dict[str, int] = defaultdict(int)
        for a in anns:
            cat_counts[cat_id_to_name[a["category_id"]]] += 1

        manifest_rows.append(
            {
                "sample_id": sample_id,
                "source_name": "COCO-2017-val",
                "source_url": coco_url,
                "source_version": "2017-val",
                "source_item_id": str(img["id"]),
                "access_date": RIGHTS_CHECKED_ON,
                "license_ref": lic_ref,
                "rights_status": "allowed",
                "approved_use": "lab",
                "rights_checked_on": RIGHTS_CHECKED_ON,
                "rights_checked_by": RIGHTS_CHECKED_BY,
                "share_allowed": "yes",
                "transformations": "none",
                "checksum": checksum,
                "role": "pool",
                "group_id": scene,
            }
        )

        gt_records[sample_id] = {
            "coco_id": img["id"],
            "file_name": img["file_name"],
            "width": img["width"],
            "height": img["height"],
            "scene_group": scene,
            "num_objects": len(anns),
            "num_small_objects": small_count,
            "min_area": round(min(areas), 1) if areas else 0.0,
            "has_crowd": has_crowd,
            "categories": dict(sorted(cat_counts.items())),
        }

    df = pd.DataFrame(manifest_rows)
    df.to_csv(MANIFEST_PATH, index=False, encoding="utf-8")

    GT_META_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(GT_META_PATH, "w", encoding="utf-8") as f:
        json.dump(gt_records, f, indent=2, ensure_ascii=False)

    print(f"\nSaved {len(df)} pool samples to {MANIFEST_PATH}")
    print(f"Saved independent GT verification metadata to {GT_META_PATH}")


if __name__ == "__main__":
    main()
