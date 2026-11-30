"""Validate Day 16 Track C submission files against README.md requirements."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    errors: list[str] = []

    # 1. submission.json
    sub_path = ROOT / "submission.json"
    with open(sub_path, "r", encoding="utf-8") as f:
        sub = json.load(f)

    if sub.get("schema") != "day16-codex-v1":
        errors.append(f"submission.json: invalid schema {sub.get('schema')}")
    if sub.get("track") != "C":
        errors.append(f"submission.json: invalid track {sub.get('track')}")
    if not str(sub.get("group_id", "")).strip():
        errors.append("submission.json: group_id is empty")
    if sub.get("status") not in {"completed", "partial"}:
        errors.append(f"submission.json: status should be completed/partial, got {sub.get('status')}")

    proto = sub.get("protocol", {})
    k = proto.get("k")
    if not isinstance(k, int) or not (15 <= k <= 25):
        errors.append(f"submission.json: protocol.k must be int in [15, 25], got {k}")

    # 2. data_manifest.csv
    manifest = pd.read_csv(ROOT / "data_manifest.csv", dtype=str)
    expected_manifest_cols = [
        "sample_id", "source_name", "source_url", "source_version", "source_item_id",
        "access_date", "license_ref", "rights_status", "approved_use",
        "rights_checked_on", "rights_checked_by", "share_allowed",
        "transformations", "checksum", "role", "group_id",
    ]
    if list(manifest.columns) != expected_manifest_cols:
        errors.append(f"data_manifest.csv: columns mismatch: {list(manifest.columns)}")
    if manifest["sample_id"].duplicated().any():
        errors.append("data_manifest.csv: duplicate sample_id found")
    pool_ids = set(manifest.loc[manifest["role"] == "pool", "sample_id"])
    if len(pool_ids) < 60:
        errors.append(f"data_manifest.csv: pool has only {len(pool_ids)} samples (< 60)")

    # 3. evidence/selected.csv
    sel = pd.read_csv(ROOT / "evidence" / "selected.csv", dtype=str)
    expected_sel_cols = ["method", "rank", "sample_id", "verified", "reference", "scene_id"]
    if list(sel.columns) != expected_sel_cols:
        errors.append(f"selected.csv: columns mismatch: {list(sel.columns)}")

    sel_by_method: dict[str, set[str]] = {}
    for method in ["baseline", "proposed"]:
        sub_sel = sel[sel["method"] == method]
        if len(sub_sel) != k:
            errors.append(f"selected.csv: method={method} has {len(sub_sel)} rows, expected {k}")
        ranks = sorted(int(r) for r in sub_sel["rank"])
        if ranks != list(range(1, k + 1)):
            errors.append(f"selected.csv: method={method} ranks are not 1..{k}")
        sids = set(sub_sel["sample_id"])
        if len(sids) != len(sub_sel):
            errors.append(f"selected.csv: method={method} has duplicate sample_id")
        missing = sids - pool_ids
        if missing:
            errors.append(f"selected.csv: method={method} has sample_id not in pool: {missing}")
        bad_ver = set(sub_sel["verified"]) - {"true", "false"}
        if bad_ver:
            errors.append(f"selected.csv: method={method} invalid verified values: {bad_ver}")
        sel_by_method[method] = sids

    # 4. evidence/pairs.csv
    pairs = pd.read_csv(ROOT / "evidence" / "pairs.csv", dtype=str)
    expected_pair_cols = ["method", "left_id", "right_id", "near_duplicate", "reference"]
    if list(pairs.columns) != expected_pair_cols:
        errors.append(f"pairs.csv: columns mismatch: {list(pairs.columns)}")

    for method in ["baseline", "proposed"]:
        sub_p = pairs[pairs["method"] == method]
        if len(sub_p) == 0:
            errors.append(f"pairs.csv: method={method} has 0 pairs")
        seen = set()
        for _, row in sub_p.iterrows():
            l_id, r_id = row["left_id"], row["right_id"]
            if l_id == r_id:
                errors.append(f"pairs.csv: self-pair {l_id} in {method}")
            if l_id not in sel_by_method.get(method, set()) or r_id not in sel_by_method.get(method, set()):
                errors.append(f"pairs.csv: ({l_id}, {r_id}) not in selected.csv for {method}")
            key = tuple(sorted([l_id, r_id]))
            if key in seen:
                errors.append(f"pairs.csv: duplicate pair {key} in {method}")
            seen.add(key)
        bad_nd = set(sub_p["near_duplicate"]) - {"true", "false"}
        if bad_nd:
            errors.append(f"pairs.csv: method={method} invalid near_duplicate values: {bad_nd}")

    if errors:
        print("VALIDATION FAILED:")
        for e in errors:
            print(f"  - {e}")
        raise SystemExit(1)

    print("VALIDATION PASSED! All schema, manifest, selected, and pairs checks succeeded.")
    print(f"  Pool size      : {len(pool_ids)}")
    print(f"  K per method   : {k}")
    for method in ["baseline", "proposed"]:
        sub_sel = sel[sel["method"] == method]
        sub_p = pairs[pairs["method"] == method]
        n_scenes = sub_sel["scene_id"].nunique()
        n_hard = (sub_sel["verified"] == "true").sum()
        n_nd = (sub_p["near_duplicate"] == "true").sum()
        print(
            f"  {method:10s} : scenes={n_scenes}, hard={n_hard}/{k} ({n_hard/k*100:.1f}%), "
            f"near_dup={n_nd}/{len(sub_p)} ({n_nd/len(sub_p)*100:.1f}%)"
        )


if __name__ == "__main__":
    main()
