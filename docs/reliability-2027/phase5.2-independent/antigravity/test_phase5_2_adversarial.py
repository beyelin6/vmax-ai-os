#!/usr/bin/env python3
"""Independent adversarial, QA/version binding, rerun stability, and batch checkpoint tests for Phase 5.2."""
from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
AI_OS_ROOT = HERE.parents[3]
TEACHING_ROOT = Path(os.getenv("VMAX_TEACHING_ROOT", AI_OS_ROOT.parent / "vmax-teaching-skills")).resolve()
SAMPLES = AI_OS_ROOT / "docs" / "reliability-2027" / "phase5.2" / "run" / "samples"
VENV_PY = AI_OS_ROOT.parent / ".venv" / "Scripts" / "python.exe"
PY = str(VENV_PY) if VENV_PY.is_file() else sys.executable


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run_cli(script: str, args: list[str], env_extra: dict[str, str] | None = None, timeout: int = 30) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["VMAX_TEACHING_ROOT"] = str(TEACHING_ROOT)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [PY, str(AI_OS_ROOT / script), *args],
        cwd=str(AI_OS_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )


def clone_samples(dest_root: Path) -> tuple[dict, dict]:
    for rel in ("synthetic.png", "allowed.png", "plate.png", "source-manifest.json", "patch.json", "patch-scope.json"):
        shutil.copy2(SAMPLES / rel, dest_root / rel)
    req = json.loads((dest_root / "patch.json").read_text(encoding="utf-8"))
    auth = json.loads((dest_root / "patch-scope.json").read_text(encoding="utf-8"))
    return req, auth


def resign(dest_root: Path, req: dict, auth: dict) -> None:
    req_bytes = (json.dumps(req, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    (dest_root / "patch.json").write_bytes(req_bytes)
    auth["scope"] = req
    auth["request_sha256"] = sha256_bytes(req_bytes)
    (dest_root / "patch-scope.json").write_text(json.dumps(auth, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class Phase52AdversarialTests(unittest.TestCase):
    # === Section 7A: Original Asset & Version ===
    def test_7a_missing_empty_corrupt_wrong_ext_and_stale_asset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            req, auth = clone_samples(root)
            # 1. Missing source
            (root / "synthetic.png").unlink()
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out1")]).returncode, 0)
            # 2. Empty 0-byte source
            (root / "synthetic.png").write_bytes(b"")
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out2")]).returncode, 0)
            # 3. Corrupt source
            (root / "synthetic.png").write_bytes(b"CORRUPT_PNG")
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out3")]).returncode, 0)
            # 4. Valid JPEG renamed as .png (wrong format)
            buf = io.BytesIO()
            Image.new("RGB", (2560, 1440), (255, 255, 255)).save(buf, format="JPEG")
            jpg_bytes = buf.getvalue()
            (root / "synthetic.png").write_bytes(jpg_bytes)
            req["source_sha256"] = sha256_bytes(jpg_bytes)
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out4")]).returncode, 0)
            # 5. Source modified after request (hash mismatch)
            shutil.copy2(SAMPLES / "synthetic.png", root / "synthetic.png")
            req, auth = clone_samples(root)
            im = Image.open(root / "synthetic.png")
            im.putpixel((0, 0), (0, 0, 0))
            im.save(root / "synthetic.png")
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out5")]).returncode, 0)
            # 6. Page ID mismatch with manifest
            shutil.copy2(SAMPLES / "synthetic.png", root / "synthetic.png")
            req, auth = clone_samples(root)
            req["page_id"] = "P99"
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out6")]).returncode, 0)
            # 7. Stale version (version == new_version)
            req, auth = clone_samples(root)
            req["new_version"] = req["version"]
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out7")]).returncode, 0)

    # === Section 7B: Mask & Scope ===
    def test_7b_mask_bounds_empty_fullimage_overflow_and_no_plate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            req, auth = clone_samples(root)
            # 1. Wrong mask size
            m_small = Image.new("L", (100, 100), 255)
            m_small.save(root / "allowed.png")
            req["mask_sha256"] = sha256_bytes((root / "allowed.png").read_bytes())
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out1")]).returncode, 0)
            # 2. Empty mask
            req, auth = clone_samples(root)
            Image.new("L", (2560, 1440), 0).save(root / "allowed.png")
            req["mask_sha256"] = sha256_bytes((root / "allowed.png").read_bytes())
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out2")]).returncode, 0)
            # 3. Full-image mask (> 1/4 area) -> NOT_LOCAL
            req, auth = clone_samples(root)
            Image.new("L", (2560, 1440), 255).save(root / "allowed.png")
            req["mask_sha256"] = sha256_bytes((root / "allowed.png").read_bytes())
            req["box"] = [0, 0, 2560, 1440]
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out3")]).returncode, 0)
            # 4. Negative box coordinates
            req, auth = clone_samples(root)
            req["box"] = [-10, 0, 100, 100]
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out4")]).returncode, 0)
            # 5. Box too small to fit text -> OVERFLOW / MASK_CLIPS_TEXT
            req, auth = clone_samples(root)
            req["size"] = 512
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out5")]).returncode, 0)
            # 6. Missing plate in replace mode
            req, auth = clone_samples(root)
            req["plate"] = ""
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out6")]).returncode, 0)

    # === Section 7C: Font & Input ===
    def test_7c_font_missing_hash_mismatch_bad_bopomofo_unconfirmed_polyphonic_and_unsupported_common(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1. Missing font
            clone_samples(root)
            r_no_font = run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out1")],
                                env_extra={"VMAX_TW_FONT": str(root / "missing.ttf")})
            self.assertNotEqual(r_no_font.returncode, 0)
            # 2. Unapproved font (wrong hash)
            fake_font = root / "fake.ttf"
            fake_font.write_bytes(b"NOT_KAIU_FONT")
            r_bad_font = run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out2")],
                                 env_extra={"VMAX_TW_FONT": str(fake_font)})
            self.assertNotEqual(r_bad_font.returncode, 0)
            # 3. Illegal bopomofo character
            req, auth = clone_samples(root)
            req["readings"] = ["ㄓˇ", "abc", "ㄔㄜˇ"]
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out3")]).returncode, 0)
            # 4. Unconfirmed polyphonic character
            req, auth = clone_samples(root)
            req["polyphonic"] = ["扯"]
            req["confirmed"] = False
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out4")]).returncode, 0)
            # 5. Unsupported common component coloring
            req, auth = clone_samples(root)
            req["text"] = "甲乙丙"
            req["readings"] = ["ㄐㄧㄚˇ", "ㄧˇ", "ㄅㄧㄥˇ"]
            req["context"] = "test"
            req["confirmed"] = True
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out5")]).returncode, 0)

    # === Section 7D: Path & Output Safety ===
    def test_7d_path_safety_overwrite_and_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            clone_samples(root)
            # 1. Existing dest directory must not be overwritten
            existing = root / "out_exists"
            existing.mkdir()
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(existing)]).returncode, 0)
            # 2. Traversal in source path
            req, auth = clone_samples(root)
            req["source"] = "../synthetic.png"
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out_trav")]).returncode, 0)
            # 3. Absolute path in source
            req, auth = clone_samples(root)
            req["source"] = str(SAMPLES / "synthetic.png")
            resign(root, req, auth)
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out_abs")]).returncode, 0)

    # === Section 8: Authorization, QA & Version Binding ===
    def test_8_auth_and_qa_binding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            req, auth = clone_samples(root)
            # 1. Unapproved (WAITING_TEACHER) -> blocked
            auth["result"] = "WAITING_TEACHER"
            (root / "patch-scope.json").write_text(json.dumps(auth), encoding="utf-8")
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out1")]).returncode, 0)
            # 2. Wrong operation -> blocked
            req, auth = clone_samples(root)
            auth["operation"] = "BATCH_APPROVE"
            (root / "patch-scope.json").write_text(json.dumps(auth), encoding="utf-8")
            self.assertNotEqual(run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "out2")]).returncode, 0)
            # 3. Valid patch produces CANDIDATE + BLOCKED manifest + PENDING QA + OPEN revision
            req, auth = clone_samples(root)
            r = run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "cand")])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            out_data = json.loads(r.stdout)
            self.assertEqual(out_data["status"], "CANDIDATE")
            qa = json.loads((root / "cand" / "qa.json").read_text(encoding="utf-8"))
            self.assertEqual(qa["result"], "PENDING")
            cand_manifest = json.loads((root / "cand" / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(cand_manifest["outputs"][0]["status"], "BLOCKED")
            # 4. Candidate manifest must be rejected by verify-delivery (cannot become final delivery automatically)
            r_deliv = run_cli("vmax.py", ["verify-delivery", str(root), "cand/manifest.json"])
            self.assertNotEqual(r_deliv.returncode, 0)

    # === Section 9 & 11: Rerun Stability & Timing ===
    def test_9_and_11_rerun_determinism_and_timing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            clone_samples(root)
            src_before = sha256_bytes((root / "synthetic.png").read_bytes())

            t0 = time.monotonic()
            r1 = run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "run1")])
            t1 = round(time.monotonic() - t0, 3)

            t2_start = time.monotonic()
            r2 = run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "run2")])
            t2 = round(time.monotonic() - t2_start, 3)

            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            src_after = sha256_bytes((root / "synthetic.png").read_bytes())
            self.assertEqual(src_before, src_after)

            h1 = sha256_bytes((root / "run1" / "patched.png").read_bytes())
            h2 = sha256_bytes((root / "run2" / "patched.png").read_bytes())
            self.assertEqual(h1, h2)
            with Image.open(root / "run1" / "patched.png") as im1, Image.open(root / "run2" / "patched.png") as im2:
                self.assertEqual(im1.tobytes(), im2.tobytes())

            timing = {
                "run1_seconds": t1,
                "run2_seconds": t2,
                "patched_bytes": (root / "run1" / "patched.png").stat().st_size,
                "patched_sha256": h1,
                "source_sha256_preserved": src_before == src_after,
            }
            (HERE / "raw" / "timing_rerun.json").write_text(json.dumps(timing, indent=2) + "\n", encoding="utf-8")

    # === Section 10: Batch & Checkpoint Integration ===
    def test_10_batch_checkpoint_integration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            req, auth = clone_samples(root)
            # P1: approved & verified; P2: patched candidate; P4: missing plate (blocked); P5: old QA mismatch
            p1_png = root / "P1.png"
            Image.new("RGB", (64, 64), (200, 200, 200)).save(p1_png)
            p1_sha = sha256_bytes(p1_png.read_bytes())

            # Run P2 local patch
            r_p2 = run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "p2_cand")])
            self.assertEqual(r_p2.returncode, 0, r_p2.stdout + r_p2.stderr)

            # P4 missing plate -> blocked, must not affect P1 or P2
            req_p4, auth_p4 = clone_samples(root)
            (root / "plate.png").unlink()
            r_p4 = run_cli("visual_precision.py", [str(root), "patch.json", "patch-scope.json", str(root / "p4_fail")])
            self.assertNotEqual(r_p4.returncode, 0)
            self.assertFalse((root / "p4_fail").exists())

            # Checkpoint resume with P1 verified and P2 pending repair/QA
            cp_path = root / "cp.json"
            t1_path = root / "t1.json"
            t1_path.write_text(json.dumps({
                "lesson_id": "SYNTHETIC-L08", "revision": "r1", "artifact_ref": "P1.png",
                "sha256": p1_sha, "result": "APPROVED", "authorized_page_ids": ["P1", "P2", "P3"],
            }), encoding="utf-8")
            cp_path.write_text(json.dumps({
                "lesson_id": "SYNTHETIC-L08", "revision": "r2", "previous_revision": "r1",
                "backend": "LOCAL", "status": "VERIFIED", "readback_evidence": "local:r2",
                "state": {"current_stage": "STEP 1", "next_allowed_stage": ["STEP 2"]},
                "approval_scope": [{"artifact_ref": "P1.png", "revision": "r1", "teacher_event_ref": "t1.json"}],
                "artifacts": [{"ref": "P1.png", "revision": "r1", "sha256": p1_sha}],
            }), encoding="utf-8")
            r_res = run_cli("vmax.py", ["resume", str(root), "SYNTHETIC-L08", "--checkpoint", "cp.json"])
            self.assertEqual(r_res.returncode, 0, r_res.stdout + r_res.stderr)
            # P1 remains verified & untouched
            self.assertEqual(sha256_bytes(p1_png.read_bytes()), p1_sha)


if __name__ == "__main__":
    unittest.main()
