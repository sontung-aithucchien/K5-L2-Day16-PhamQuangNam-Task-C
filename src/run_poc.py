"""Run Day 16 Task C PoC: Diverse Sampling Under a Labeling Budget (K=15).

Compares:
  - baseline: Uncertainty-only (Top-K images with highest YOLOv8n uncertainty)
  - proposed: Uncertainty-guided DINOv2 k-Center-Greedy (Sener & Savarese, ICLR 2018)

Outputs:
  - outputs/baseline_grid.png
  - outputs/proposed_grid.png
  - outputs/coverage_pca.png
  - outputs/pairs_review_baseline.png
  - outputs/pairs_review_proposed.png
  - outputs/poc_results.json
  - evidence/selected.csv (draft with independent GT hard-sample flags for visual verification)
  - evidence/pairs.csv (top-15 most similar pairs per method for visual verification)
"""

from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import timm
import torch
from PIL import Image, ImageOps
from sklearn.decomposition import PCA
from tqdm import tqdm
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "data_manifest.csv"
IMG_DIR = ROOT / "data" / "pool_images"
GT_META_PATH = ROOT / "data" / "pool_ground_truth.json"
OUT_DIR = ROOT / "outputs"
EVIDENCE_DIR = ROOT / "evidence"

K = 15
CANDIDATE_TOP_FRAC = 0.50  # Top 50% most uncertain images before k-Center-Greedy
PAIRS_PER_METHOD = 15      # Top-15 most similar pairs reviewed for each method
DEVICE = "cpu"


def extract_dinov2_embeddings(sample_ids: list[str]) -> np.ndarray:
    print("Loading DINOv2 (vit_small_patch14_dinov2.lvd142m) via timm ...")
    model = timm.create_model("vit_small_patch14_dinov2.lvd142m", pretrained=True, num_classes=0)
    model.eval().to(DEVICE)
    data_cfg = timm.data.resolve_model_data_config(model)
    transform = timm.data.create_transform(**data_cfg, is_training=False)

    embeddings = []
    with torch.no_grad():
        for sid in tqdm(sample_ids, desc="DINOv2 embeddings"):
            img = Image.open(IMG_DIR / f"{sid}.jpg").convert("RGB")
            tensor = transform(img).unsqueeze(0).to(DEVICE)
            feat = model(tensor).cpu().numpy()[0]
            norm = np.linalg.norm(feat)
            if norm > 0:
                feat = feat / norm
            embeddings.append(feat)
    return np.stack(embeddings, axis=0)


def compute_yolo_uncertainty(sample_ids: list[str]) -> tuple[np.ndarray, dict[str, dict]]:
    print("Loading YOLOv8n for uncertainty scoring ...")
    yolo = YOLO("yolov8n.pt")
    scores = []
    details: dict[str, dict] = {}

    for sid in tqdm(sample_ids, desc="YOLOv8n uncertainty"):
        res = yolo.predict(str(IMG_DIR / f"{sid}.jpg"), conf=0.15, verbose=False)[0]
        confs = res.boxes.conf.cpu().numpy() if res.boxes is not None and len(res.boxes) > 0 else np.array([])
        if len(confs) == 0:
            # No confident detection at all -> high uncertainty
            unc = 0.90
            mean_conf = 0.0
            low_conf_ratio = 1.0
        else:
            mean_conf = float(np.mean(confs))
            low_conf_ratio = float(np.mean(confs < 0.55))
            # Combine low average confidence and proportion of ambiguous detections
            unc = 0.5 * (1.0 - mean_conf) + 0.5 * low_conf_ratio

        scores.append(float(unc))
        details[sid] = {
            "uncertainty": round(float(unc), 4),
            "num_dets": int(len(confs)),
            "mean_conf": round(mean_conf, 4),
            "low_conf_ratio": round(low_conf_ratio, 4),
        }

    return np.array(scores, dtype=np.float64), details


def select_baseline_uncertainty(unc_scores: np.ndarray, k: int) -> list[int]:
    """Deterministic Top-K by highest uncertainty score."""
    order = np.argsort(-unc_scores, kind="mergesort")
    return [int(i) for i in order[:k]]


def select_proposed_coreset_uncertainty(
    embeddings: np.ndarray, unc_scores: np.ndarray, k: int, top_frac: float
) -> list[int]:
    """Uncertainty-guided k-Center-Greedy (Sener & Savarese, ICLR 2018).

    1. Filter to top `top_frac` most uncertain images in the pool.
    2. Initialize with the single most uncertain image (deterministic).
    3. Greedily pick the candidate maximizing minimum cosine distance to selected set.
    """
    n_candidates = max(k, int(round(len(unc_scores) * top_frac)))
    cand_indices = [int(i) for i in np.argsort(-unc_scores, kind="mergesort")[:n_candidates]]

    # Cosine distance matrix among candidates (embeddings are L2-normalized)
    cand_emb = embeddings[cand_indices]
    sim_mat = np.clip(cand_emb @ cand_emb.T, -1.0, 1.0)
    dist_mat = 1.0 - sim_mat

    selected_local = [0]  # highest-uncertainty image first
    min_dists = dist_mat[:, 0].copy()
    min_dists[0] = -1.0

    for _ in range(1, k):
        next_local = int(np.argmax(min_dists))
        selected_local.append(next_local)
        min_dists = np.minimum(min_dists, dist_mat[:, next_local])
        for s in selected_local:
            min_dists[s] = -1.0

    return [cand_indices[i] for i in selected_local]


def is_hard_sample_gt(gt: dict) -> bool:
    """Independent hard-sample rule based on COCO ground truth (not used by algorithms):
    Hard if image has >= 6 objects, OR >= 2 small objects (area < 32x32), OR crowd annotation.
    """
    return (
        gt["num_objects"] >= 6
        or gt["num_small_objects"] >= 2
        or bool(gt["has_crowd"])
    )


def save_contact_sheet(
    sample_ids: list[str],
    selected_idx: list[int],
    gt_meta: dict[str, dict],
    yolo_details: dict[str, dict],
    title: str,
    out_path: Path,
) -> None:
    fig, axes = plt.subplots(3, 5, figsize=(16, 10))
    fig.suptitle(title, fontsize=15, fontweight="bold")
    for rank, (ax, idx) in enumerate(zip(axes.flat, selected_idx), start=1):
        sid = sample_ids[idx]
        img = Image.open(IMG_DIR / f"{sid}.jpg").convert("RGB")
        img = ImageOps.fit(img, (320, 240))
        ax.imshow(img)
        gt = gt_meta[sid]
        hard_tag = "HARD" if is_hard_sample_gt(gt) else "normal"
        unc = yolo_details[sid]["uncertainty"]
        ax.set_title(
            f"#{rank} {sid} | {gt['scene_group']}\nunc={unc:.2f} | {hard_tag} (obj={gt['num_objects']}, sm={gt['num_small_objects']})",
            fontsize=8.5,
            color="#b91c1c" if hard_tag == "HARD" else "#1f2937",
        )
        ax.axis("off")
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_path, dpi=140)
    plt.close(fig)


def save_coverage_pca(
    embeddings: np.ndarray,
    baseline_idx: list[int],
    proposed_idx: list[int],
    scenes: list[str],
    out_path: Path,
) -> None:
    pca = PCA(n_components=2, random_state=16)
    coords = pca.fit_transform(embeddings)

    unique_scenes = sorted(set(scenes))
    cmap = plt.get_cmap("tab10")
    scene_colors = {s: cmap(i % 10) for i, s in enumerate(unique_scenes)}

    fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharex=True, sharey=True)
    for ax, sel_idx, label in [
        (axes[0], baseline_idx, "Baseline: Uncertainty-Only (Top-15)"),
        (axes[1], proposed_idx, "Proposed: Uncertainty-Guided DINOv2 k-Center-Greedy (K=15)"),
    ]:
        for s in unique_scenes:
            mask = [i for i, sc in enumerate(scenes) if sc == s]
            ax.scatter(
                coords[mask, 0],
                coords[mask, 1],
                c=[scene_colors[s]],
                alpha=0.35,
                s=45,
                label=s,
            )
        ax.scatter(
            coords[sel_idx, 0],
            coords[sel_idx, 1],
            facecolors="none",
            edgecolors="black",
            linewidths=2.0,
            s=150,
            label="Selected (K=15)",
        )
        ax.set_title(label, fontsize=11, fontweight="bold")
        ax.set_xlabel(f"PC1 ({pca.explained_variance_ratio_[0]*100:.1f}%)")
        ax.grid(alpha=0.25)

    axes[0].set_ylabel(f"PC2 ({pca.explained_variance_ratio_[1]*100:.1f}%)")
    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=9, frameon=True)
    plt.tight_layout(rect=[0, 0.09, 1, 1])
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def get_top_similar_pairs(
    embeddings: np.ndarray, sample_ids: list[str], selected_idx: list[int], top_n: int
) -> list[dict]:
    pairs = []
    for i, j in combinations(selected_idx, 2):
        sim = float(np.dot(embeddings[i], embeddings[j]))
        left_id, right_id = sorted([sample_ids[i], sample_ids[j]])
        pairs.append({"left_id": left_id, "right_id": right_id, "cosine_sim": sim})
    pairs.sort(key=lambda x: (-x["cosine_sim"], x["left_id"], x["right_id"]))
    return pairs[:top_n]


def save_pairs_review_sheet(
    pairs: list[dict], gt_meta: dict[str, dict], title: str, out_path: Path
) -> None:
    rows = len(pairs)
    fig, axes = plt.subplots(rows, 2, figsize=(8, rows * 2.1))
    fig.suptitle(title, fontsize=13, fontweight="bold")
    for r, p in enumerate(pairs):
        for c, sid in enumerate([p["left_id"], p["right_id"]]):
            img = ImageOps.fit(Image.open(IMG_DIR / f"{sid}.jpg").convert("RGB"), (280, 180))
            axes[r, c].imshow(img)
            axes[r, c].axis("off")
            sc = gt_meta[sid]["scene_group"]
            if c == 0:
                axes[r, c].set_title(
                    f"Pair #{r+1}: {sid} ({sc})  |  cos={p['cosine_sim']:.3f}",
                    fontsize=8.5,
                    loc="left",
                )
            else:
                axes[r, c].set_title(f"{sid} ({sc})", fontsize=8.5, loc="left")
    plt.tight_layout(rect=[0, 0, 1, 0.97])
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    manifest = pd.read_csv(MANIFEST_PATH)
    pool_df = manifest[manifest["role"] == "pool"].reset_index(drop=True)
    sample_ids = pool_df["sample_id"].tolist()

    with open(GT_META_PATH, "r", encoding="utf-8") as f:
        gt_meta = json.load(f)

    embeddings = extract_dinov2_embeddings(sample_ids)
    unc_scores, yolo_details = compute_yolo_uncertainty(sample_ids)

    baseline_idx = select_baseline_uncertainty(unc_scores, K)
    proposed_idx = select_proposed_coreset_uncertainty(
        embeddings, unc_scores, K, CANDIDATE_TOP_FRAC
    )

    scenes = [gt_meta[sid]["scene_group"] for sid in sample_ids]

    save_contact_sheet(
        sample_ids,
        baseline_idx,
        gt_meta,
        yolo_details,
        "Baseline: Uncertainty-Only (YOLOv8n Top-15)",
        OUT_DIR / "baseline_grid.png",
    )
    save_contact_sheet(
        sample_ids,
        proposed_idx,
        gt_meta,
        yolo_details,
        "Proposed: Uncertainty-Guided DINOv2 k-Center-Greedy (K=15)",
        OUT_DIR / "proposed_grid.png",
    )
    save_coverage_pca(
        embeddings, baseline_idx, proposed_idx, scenes, OUT_DIR / "coverage_pca.png"
    )

    baseline_pairs = get_top_similar_pairs(embeddings, sample_ids, baseline_idx, PAIRS_PER_METHOD)
    proposed_pairs = get_top_similar_pairs(embeddings, sample_ids, proposed_idx, PAIRS_PER_METHOD)

    save_pairs_review_sheet(
        baseline_pairs,
        gt_meta,
        "Top-15 Most Similar Pairs - Baseline",
        OUT_DIR / "pairs_review_baseline.png",
    )
    save_pairs_review_sheet(
        proposed_pairs,
        gt_meta,
        "Top-15 Most Similar Pairs - Proposed",
        OUT_DIR / "pairs_review_proposed.png",
    )

    # Write evidence/selected.csv
    selected_rows = []
    for method_name, sel_idx, ref_img in [
        ("baseline", baseline_idx, "outputs/baseline_grid.png"),
        ("proposed", proposed_idx, "outputs/proposed_grid.png"),
    ]:
        for rank, idx in enumerate(sel_idx, start=1):
            sid = sample_ids[idx]
            gt = gt_meta[sid]
            selected_rows.append(
                {
                    "method": method_name,
                    "rank": rank,
                    "sample_id": sid,
                    "verified": str(is_hard_sample_gt(gt)).lower(),
                    "reference": ref_img,
                    "scene_id": gt["scene_group"],
                }
            )
    pd.DataFrame(selected_rows).to_csv(EVIDENCE_DIR / "selected.csv", index=False, encoding="utf-8")

    # Write draft evidence/pairs.csv (initial near_duplicate flag based on cosine >= 0.55 AND same scene, to be visually audited)
    pair_rows = []
    for method_name, pairs, ref_img in [
        ("baseline", baseline_pairs, "outputs/pairs_review_baseline.png"),
        ("proposed", proposed_pairs, "outputs/pairs_review_proposed.png"),
    ]:
        for p in pairs:
            same_scene = gt_meta[p["left_id"]]["scene_group"] == gt_meta[p["right_id"]]["scene_group"]
            near_dup = bool(same_scene and p["cosine_sim"] >= 0.55)
            pair_rows.append(
                {
                    "method": method_name,
                    "left_id": p["left_id"],
                    "right_id": p["right_id"],
                    "near_duplicate": str(near_dup).lower(),
                    "reference": ref_img,
                }
            )
    pd.DataFrame(pair_rows).to_csv(EVIDENCE_DIR / "pairs.csv", index=False, encoding="utf-8")

    # Compute summary metrics
    def summarize(sel_idx: list[int], pairs: list[dict]) -> dict:
        sids = [sample_ids[i] for i in sel_idx]
        unique_sc = sorted({gt_meta[s]["scene_group"] for s in sids})
        hard_cnt = sum(1 for s in sids if is_hard_sample_gt(gt_meta[s]))
        mean_cos = float(
            np.mean([float(np.dot(embeddings[i], embeddings[j])) for i, j in combinations(sel_idx, 2)])
        )
        max_cos = float(max(p["cosine_sim"] for p in pairs))
        same_scene_pairs = sum(
            1
            for p in pairs
            if gt_meta[p["left_id"]]["scene_group"] == gt_meta[p["right_id"]]["scene_group"]
        )
        near_dup_est = sum(
            1
            for p in pairs
            if gt_meta[p["left_id"]]["scene_group"] == gt_meta[p["right_id"]]["scene_group"]
            and p["cosine_sim"] >= 0.55
        )
        return {
            "k": len(sel_idx),
            "unique_scenes": len(unique_sc),
            "scene_list": unique_sc,
            "hard_verified": hard_cnt,
            "hard_rate": round(hard_cnt / len(sel_idx), 4),
            "mean_pairwise_cosine": round(mean_cos, 4),
            "max_pairwise_cosine": round(max_cos, 4),
            "top15_same_scene_pairs": same_scene_pairs,
            "top15_near_duplicate_est": near_dup_est,
            "top_pairs": pairs,
        }

    summary = {
        "pool_size": len(sample_ids),
        "k": K,
        "baseline": summarize(baseline_idx, baseline_pairs),
        "proposed": summarize(proposed_idx, proposed_pairs),
        "yolo_details": yolo_details,
    }
    with open(OUT_DIR / "poc_results.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print("\n=== PoC SUMMARY ===")
    for m in ["baseline", "proposed"]:
        s = summary[m]
        print(
            f"{m:10s} | scenes={s['unique_scenes']}/7 | hard={s['hard_verified']}/{s['k']} ({s['hard_rate']*100:.1f}%) "
            f"| mean_cos={s['mean_pairwise_cosine']:.3f} | max_cos={s['max_pairwise_cosine']:.3f} "
            f"| top15_same_scene={s['top15_same_scene_pairs']}/15 | near_dup_est={s['top15_near_duplicate_est']}/15"
        )


if __name__ == "__main__":
    main()
