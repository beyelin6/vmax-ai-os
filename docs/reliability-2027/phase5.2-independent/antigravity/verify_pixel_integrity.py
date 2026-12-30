#!/usr/bin/env python3
"""Independent pixel-level verification of Phase 5.2 synthetic patch samples.

Computes independent pixel statistics without relying on Codex's summary numbers.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
AI_OS_ROOT = HERE.parents[3]
SAMPLES = AI_OS_ROOT / "docs" / "reliability-2027" / "phase5.2" / "run" / "samples"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    src_path = SAMPLES / "synthetic.png"
    patched_path = SAMPLES / "patch" / "patched.png"
    mask_path = SAMPLES / "patch" / "mask.png"
    diff_path = SAMPLES / "patch" / "diff.png"
    compare_path = SAMPLES / "patch" / "compare.png"
    patch_json_path = SAMPLES / "patch" / "patch.json"
    req_json_path = SAMPLES / "patch.json"

    patch_meta = json.loads(patch_json_path.read_text(encoding="utf-8"))
    req_meta = json.loads(req_json_path.read_text(encoding="utf-8"))

    src_sha = sha256_file(src_path)
    patched_sha = sha256_file(patched_path)

    with Image.open(src_path) as im:
        im.load()
        src_mode, src_size = im.mode, im.size
        src_px = list(im.convert("RGBA").getdata())
    with Image.open(patched_path) as im:
        im.load()
        pat_mode, pat_size = im.mode, im.size
        pat_px = list(im.convert("RGBA").getdata())
    with Image.open(mask_path) as im:
        im.load()
        mask_mode, mask_size = im.mode, im.size
        mask_px = list(im.getdata())
    with Image.open(diff_path) as im:
        im.load()
        diff_mode, diff_size = im.mode, im.size
        diff_px = list(im.getdata())
    with Image.open(compare_path) as im:
        im.load()
        cmp_mode, cmp_size = im.mode, im.size

    w, h = src_size
    total_pixels = w * h
    bx0, by0, bx1, by1 = req_meta["box"]
    box_area = (bx1 - bx0) * (by1 - by0)

    mask_nonzero = 0
    mask_nonbinary = 0
    outside_box_changed = 0
    outside_mask_changed = 0
    inside_mask_changed = 0
    inside_box_outside_mask_total = 0
    inside_box_outside_mask_changed = 0
    total_changed = 0
    diff_mismatch = 0

    for idx in range(total_pixels):
        x = idx % w
        y = idx // w
        in_box = (bx0 <= x < bx1) and (by0 <= y < by1)
        mv = mask_px[idx]
        if mv not in (0, 255):
            mask_nonbinary += 1
        in_mask = mv > 0
        if in_mask:
            mask_nonzero += 1
        if in_box and not in_mask:
            inside_box_outside_mask_total += 1

        sp = src_px[idx]
        pp = pat_px[idx]
        changed = sp != pp
        if changed:
            total_changed += 1
            if not in_box:
                outside_box_changed += 1
            if not in_mask:
                outside_mask_changed += 1
            else:
                inside_mask_changed += 1
            if in_box and not in_mask:
                inside_box_outside_mask_changed += 1

        expected_diff = max(abs(sp[0] - pp[0]), abs(sp[1] - pp[1]), abs(sp[2] - pp[2]), abs(sp[3] - pp[3]))
        if diff_px[idx] != expected_diff:
            diff_mismatch += 1

    mask_bbox = None
    with Image.open(mask_path) as m:
        mask_bbox = list(m.getbbox()) if m.getbbox() else None

    report = {
        "source_sha256": src_sha,
        "source_sha256_matches_request": src_sha == req_meta["source_sha256"],
        "patched_sha256": patched_sha,
        "patched_sha256_matches_patch_json": patched_sha == patch_meta["output"]["asset_sha256"],
        "dimensions": {"src": list(src_size), "patched": list(pat_size), "mask": list(mask_size), "diff": list(diff_size), "compare": list(cmp_size)},
        "modes": {"src": src_mode, "patched": pat_mode, "mask": mask_mode, "diff": diff_mode, "compare": cmp_mode},
        "total_pixels": total_pixels,
        "authorized_box": req_meta["box"],
        "authorized_box_dims": [bx1 - bx0, by1 - by0],
        "authorized_box_pixels": box_area,
        "outside_box_pixels": total_pixels - box_area,
        "mask_bbox": mask_bbox,
        "mask_bbox_equals_box": mask_bbox == req_meta["box"],
        "mask_nonzero_pixels": mask_nonzero,
        "mask_nonbinary_pixels": mask_nonbinary,
        "outside_box_changed": outside_box_changed,
        "outside_mask_changed": outside_mask_changed,
        "inside_box_outside_mask_total": inside_box_outside_mask_total,
        "inside_box_outside_mask_changed": inside_box_outside_mask_changed,
        "inside_mask_changed": inside_mask_changed,
        "total_changed": total_changed,
        "diff_image_pixel_mismatches": diff_mismatch,
        "compare_expected_size": [(bx1 - bx0) * 2 + 12, by1 - by0],
        "compare_size_matches": list(cmp_size) == [(bx1 - bx0) * 2 + 12, by1 - by0],
    }
    out_file = HERE / "raw" / "pixel_integrity.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
