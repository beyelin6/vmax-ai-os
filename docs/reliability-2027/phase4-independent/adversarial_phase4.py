#!/usr/bin/env python3
"""Phase 4 independent adversarial acceptance tests for REL-005..REL-008.

Read-only against core repos; runs in isolated temporary directories only.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
AI_OS_ROOT = HERE.parents[2]
TEACHING_ROOT = Path(os.getenv("VMAX_TEACHING_ROOT", AI_OS_ROOT.parent / "vmax-teaching-skills")).resolve()
VENV_PY = AI_OS_ROOT.parent / ".venv" / "Scripts" / "python.exe"
PY = str(VENV_PY) if VENV_PY.is_file() else sys.executable


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_valid_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (240, 240, 240)).save(buf, format="PNG")
    return buf.getvalue()


def run_vmax(args: list[str], env_extra: dict[str, str] | None = None, timeout: int = 30) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["VMAX_TEACHING_ROOT"] = str(TEACHING_ROOT)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [PY, str(AI_OS_ROOT / "vmax.py"), *args],
        cwd=str(AI_OS_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )


def write_delivery_bundle(root: Path, asset_bytes: bytes | None = None, asset_name: str = "outputs/P01.png",
                          qa_result: str = "PASS", teacher_result: str = "APPROVED",
                          override_sha: str | None = None, qa_lesson: str = "L01",
                          manifest_status: str = "APPROVED", output_status: str = "RENDER_VERIFIED") -> Path:
    if asset_bytes is not None and not asset_name.startswith(("http", "drive:", "../")):
        p = root / asset_name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(asset_bytes)
    digest = override_sha or (sha256_bytes(asset_bytes) if asset_bytes is not None else "0" * 64)

    qa_path = root / "qa/P01-qa.json"
    qa_path.parent.mkdir(parents=True, exist_ok=True)
    qa_path.write_text(json.dumps({
        "lesson_id": qa_lesson,
        "output_id": "OUT-01",
        "version": "1.0",
        "slide_script_version": "1.0",
        "asset_ref": asset_name,
        "asset_sha256": digest,
        "result": qa_result,
    }), encoding="utf-8")

    t_path = root / "teacher/P01-teacher.json"
    t_path.parent.mkdir(parents=True, exist_ok=True)
    t_path.write_text(json.dumps({
        "lesson_id": "L01",
        "output_id": "OUT-01",
        "version": "1.0",
        "slide_script_version": "1.0",
        "asset_ref": asset_name,
        "asset_sha256": digest,
        "result": teacher_result,
    }), encoding="utf-8")

    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps({
        "object_type": "OUTPUT_MANIFEST",
        "lesson_id": "L01",
        "slide_script_version": "1.0",
        "version": "1.0",
        "status": manifest_status,
        "teacher_confirmation_status": "CONFIRMED",
        "canvas_lock": {
            "profile": "lesson_presentation_16_9_v1",
            "ratio": "16:9",
            "width_px": 1920,
            "height_px": 1080,
            "orientation": "LANDSCAPE",
            "safe_area": "locked_reference",
            "fit_mode": "PRESERVE_ASPECT_CONTAIN_OR_APPROVED_CROP",
            "output_formats": ["PNG"],
            "teacher_decision_ref": "TD-01",
        },
        "outputs": [{
            "output_id": "OUT-01",
            "format": "PNG",
            "status": output_status,
            "asset_ref": asset_name,
            "sha256": digest,
            "verification_report_ref": "qa/P01-qa.json",
            "teacher_confirmation_ref": "teacher/P01-teacher.json",
            "derived_from": {"direct_parent": "SLIDE_SCRIPT:1.0", "lineage": ["SLIDE_SCRIPT:1.0"]},
            "affected_slides": ["P01"],
        }],
        "derived_from": {"direct_parent": "SLIDE_SCRIPT:1.0", "lineage": ["SLIDE_SCRIPT:1.0"]},
    }), encoding="utf-8")
    return manifest_path


class Phase4AdversarialTests(unittest.TestCase):
    # === REL-005 ===
    def test_rel005_missing_empty_corrupt_and_wrong_format(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Missing
            m1 = write_delivery_bundle(root, asset_bytes=None)
            self.assertNotEqual(run_vmax(["verify-delivery", str(root), str(m1)]).returncode, 0)
            # Empty 0-byte
            m2 = write_delivery_bundle(root, asset_bytes=b"")
            self.assertNotEqual(run_vmax(["verify-delivery", str(root), str(m2)]).returncode, 0)
            # Corrupt PNG
            m3 = write_delivery_bundle(root, asset_bytes=b"NOT_A_PNG_BYTES")
            self.assertNotEqual(run_vmax(["verify-delivery", str(root), str(m3)]).returncode, 0)
            # Valid PNG passes
            m4 = write_delivery_bundle(root, asset_bytes=make_valid_png())
            r4 = run_vmax(["verify-delivery", str(root), "manifest.json"])
            self.assertEqual(r4.returncode, 0, r4.stdout + r4.stderr)
            self.assertIn("VERIFIED", r4.stdout)

    def test_rel005_hash_and_receipt_mismatches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            png = make_valid_png()
            # Hash mismatch
            m1 = write_delivery_bundle(root, asset_bytes=png, override_sha="f" * 64)
            self.assertNotEqual(run_vmax(["verify-delivery", str(root), str(m1)]).returncode, 0)
            # QA receipt FAIL
            m2 = write_delivery_bundle(root, asset_bytes=png, qa_result="FAIL")
            self.assertNotEqual(run_vmax(["verify-delivery", str(root), str(m2)]).returncode, 0)
            # QA lesson_id mismatch
            m3 = write_delivery_bundle(root, asset_bytes=png, qa_lesson="L99")
            self.assertNotEqual(run_vmax(["verify-delivery", str(root), str(m3)]).returncode, 0)
            # Teacher receipt not APPROVED
            m4 = write_delivery_bundle(root, asset_bytes=png, teacher_result="WAITING_TEACHER")
            self.assertNotEqual(run_vmax(["verify-delivery", str(root), str(m4)]).returncode, 0)
            # HANDOFF_READY cannot pass verify-delivery as VERIFIED
            m5 = write_delivery_bundle(root, asset_bytes=png, output_status="HANDOFF_READY")
            r5 = run_vmax(["verify-delivery", str(root), str(m5)])
            self.assertNotEqual(r5.returncode, 0)
            self.assertNotIn("VERIFIED", r5.stdout)

    def test_rel005_external_cloud_and_path_traversal_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            png = make_valid_png()
            for bad_ref in ("drive:12345", "https://example.com/P01.png", "../outside.png"):
                with self.subTest(bad_ref=bad_ref):
                    m = write_delivery_bundle(root, asset_bytes=png, asset_name=bad_ref)
                    self.assertNotEqual(run_vmax(["verify-delivery", str(root), str(m)]).returncode, 0)

    # === REL-006 ===
    def test_rel006_resume_stale_approval_idempotency_and_context_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lkb = root / "LKB.md"
            lkb.write_text("approved content", encoding="utf-8")
            cp_path = root / "cp.json"
            t1_path = root / "t1.json"
            t1_path.write_text(json.dumps({
                "lesson_id": "L01",
                "revision": "r1",
                "artifact_ref": "LKB.md",
                "sha256": sha256_bytes(lkb.read_bytes()),
                "result": "APPROVED",
            }), encoding="utf-8")
            cp = {
                "lesson_id": "L01",
                "revision": "r2",
                "previous_revision": "r1",
                "backend": "LOCAL",
                "status": "VERIFIED",
                "readback_evidence": "local:r2",
                "state": {"current_stage": "STEP 1", "next_allowed_stage": ["STEP 2"]},
                "approval_scope": [{"artifact_ref": "LKB.md", "revision": "r1", "teacher_event_ref": "t1.json"}],
                "artifacts": [{"ref": "LKB.md", "revision": "r1", "sha256": sha256_bytes(lkb.read_bytes())}],
            }
            cp_path.write_text(json.dumps(cp), encoding="utf-8")
            self.assertEqual(run_vmax(["plan", str(root), "L01｜國語簡報", "--apply"]).returncode, 0)

            # 1. Valid resume twice (idempotent)
            r1 = run_vmax(["resume", str(root), "L01", "--checkpoint", "cp.json"])
            r2 = run_vmax(["resume", str(root), "L01", "--checkpoint", "cp.json"])
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
            self.assertEqual(r1.stdout, r2.stdout)

            # 2. Mutate approved artifact -> stale approval must block both resume and route "確認"
            lkb.write_text("tampered content", encoding="utf-8")
            r_stale = run_vmax(["resume", str(root), "L01", "--checkpoint", "cp.json"])
            self.assertNotEqual(r_stale.returncode, 0)
            r_conf_stale = run_vmax(["route", str(root), "確認", "--checkpoint", "cp.json", "--strict"])
            self.assertNotEqual(r_conf_stale.returncode, 0)
            self.assertIn("APPROVED_ASSET_CHANGED", r_conf_stale.stdout)

            # 3. Restore valid artifact -> context short command "確認" with checkpoint must NOT auto-approve batch
            lkb.write_text("approved content", encoding="utf-8")
            r_conf = run_vmax(["route", str(root), "確認", "--checkpoint", "cp.json", "--strict"])
            self.assertNotEqual(r_conf.returncode, 0)
            conf_data = json.loads(r_conf.stdout)
            self.assertFalse(conf_data["approval_granted"])
            self.assertEqual(conf_data["status"], "CONFIRMATION_SCOPE_REQUIRED")

    # === REL-007 ===
    def test_rel007_gemini_12_prompts_and_context_short_commands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skills = root / ".agents" / "skills"
            skills.mkdir(parents=True)
            for s in (AI_OS_ROOT / "skills").glob("vmax-*/SKILL.md"):
                d = skills / s.parent.name
                d.mkdir(parents=True, exist_ok=True)
                d.write_text("", encoding="utf-8") if False else (d / "SKILL.md").write_bytes(s.read_bytes())
            for name in ("vmax-teaching-skills", "prestudy-worksheet", "postlesson-short-writing-worksheet"):
                src = TEACHING_ROOT / "skills" / name / "SKILL.md"
                d = skills / name
                d.mkdir(parents=True, exist_ok=True)
                (d / "SKILL.md").write_bytes(src.read_bytes())
            d_soc = skills / "vmax-social-teaching"
            d_soc.mkdir(parents=True, exist_ok=True)
            (d_soc / "SKILL.md").write_text("---\nname: vmax-social-teaching\ndescription: social\n---\n" + ("# vmax-social-teaching\n" * 20), encoding="utf-8")

            cases = [
                ("做四年級國語第三課簡報", 0, "vmax-teaching-skills"),
                ("幫我做國語預習單", 0, "prestudy-worksheet"),
                ("做一課課後短文單", 0, "postlesson-short-writing-worksheet"),
                ("做社會三上第一單元簡報", 1, "vmax-social-slides"),
                ("幫我做社會複習歌曲 MV", 1, "edu-song-mv-studio"),
                ("製作國語複習歌", 1, "edu-song-mv-studio"),
                ("繼續這一課", 8, "CONTEXT_REQUIRED"),
                ("下一步", 8, "CONTEXT_REQUIRED"),
                ("確認", 8, "CONTEXT_REQUIRED"),
                ("只檢查國語簡報", 0, "vmax-review"),
                ("做一份三年級數學簡報", 1, "bee-slide-layout"),
                ("V-MAX 做這一課", 8, "CONTEXT_REQUIRED"),
            ]
            for prompt, expected_rc, expected_token in cases:
                with self.subTest(prompt=prompt):
                    r = run_vmax(["route", str(root), prompt, "--strict"])
                    self.assertEqual(r.returncode, expected_rc, f"{prompt}: {r.stdout} {r.stderr}")
                    self.assertIn(expected_token, r.stdout + r.stderr)

    # === REL-008 ===
    def test_rel008_readonly_search_with_stale_lock_no_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_vmax(["add", str(root), "E01｜錯誤｜地理｜-｜圖例裁切｜縮小圖框｜通過", "--apply"]).returncode,
                0,
            )
            notes = root / "vmax-notes"
            lock = notes / ".write.lock"
            lock.write_text("VMAX-1.9.2 999999\n", encoding="ascii")
            before_files = sorted(p.name for p in notes.iterdir())
            r = run_vmax(["search", str(root), "地理"])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("E01", r.stdout)
            after_files = sorted(p.name for p in notes.iterdir())
            self.assertEqual(before_files, after_files)
            self.assertTrue(lock.exists())


if __name__ == "__main__":
    unittest.main()
