#!/usr/bin/env python3
"""Phase 3 TDD regression tests for REL-001 through REL-004.

Run from vmax-ai-os root:
    python -m unittest docs/reliability-2027/phase3/test_phase3_reliability.py -v
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AI_OS_ROOT = Path(__file__).resolve().parents[3]
TEACHING_ROOT = Path(os.getenv("VMAX_TEACHING_ROOT", AI_OS_ROOT.parent / "vmax-teaching-skills")).resolve()


def run_vmax(args: list[str], env_extra: dict[str, str] | None = None, timeout: int = 20) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, str(AI_OS_ROOT / "vmax.py"), *args],
        cwd=str(AI_OS_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )


def make_skill(skills_dir: Path, folder_name: str, declared_name: str | None = None, desc: str = "test skill") -> None:
    d = skills_dir / folder_name
    d.mkdir(parents=True, exist_ok=True)
    name = declared_name or folder_name
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {desc}\n---\n# {name}\n",
        encoding="utf-8",
    )


class Phase3ReliabilityTests(unittest.TestCase):
    def _setup_base_skills(self, tmp: str, entries: list[str] | None = None) -> tuple[Path, Path]:
        proj = Path(tmp) / "proj"
        skills = proj / ".agents" / "skills"
        skills.mkdir(parents=True)
        for src in (AI_OS_ROOT / "skills").glob("vmax-*/SKILL.md"):
            make_skill(skills, src.parent.name, src.parent.name, "core skill")
            (skills / src.parent.name / "SKILL.md").write_bytes(src.read_bytes())
        for e in (entries or []):
            make_skill(skills, e, e, f"entry {e}")
        return proj, skills

    # --- REL-001: Intent & Authorization ---
    def test_rel001_audit_only_chinese_slides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj, _ = self._setup_base_skills(tmp, ["vmax-teaching-skills-antigravity"])
            r = run_vmax(["route", str(proj), "只檢查國語簡報"])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("vmax-review", r.stdout)
            self.assertNotIn("vmax-teaching-skills", r.stdout)

    def test_rel001_negated_create_chinese_slides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj, _ = self._setup_base_skills(tmp, ["vmax-teaching-skills-antigravity"])
            r = run_vmax(["route", str(proj), "檢查國語簡報，不要製作"])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("vmax-review", r.stdout)
            self.assertNotIn("vmax-teaching-skills", r.stdout)

    def test_rel001_audit_and_create_revised_chinese_slides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj, _ = self._setup_base_skills(tmp, ["vmax-teaching-skills-antigravity"])
            r = run_vmax(["route", str(proj), "檢查國語簡報，請製作修正版"])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("vmax-teaching-skills-antigravity", r.stdout)
            self.assertIn("vmax-review", r.stdout)

    def test_rel001_mixed_audit_only_and_produce_worksheet(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj, _ = self._setup_base_skills(tmp, ["vmax-teaching-skills-antigravity"])
            r = run_vmax(["route", str(proj), "只檢查簡報，同時製作學習單"])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("vmax-review", r.stdout)
            self.assertIn("助手", r.stdout)
            # plan must also share the same intent logic
            p = run_vmax(["plan", str(proj), "M01｜只檢查簡報，同時製作學習單"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("製作講義與答案", p.stdout)

    def test_rel001_negate_slides_and_produce_worksheet(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj, _ = self._setup_base_skills(tmp)
            r = run_vmax(["route", str(proj), "不要製作簡報，請製作學習單"])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("助手", r.stdout)
            self.assertNotIn("bee-slide-layout", r.stdout)

    # --- REL-002: Cross-Platform Skill Routing ---
    def test_rel002_platform_entries_and_ambiguity(self) -> None:
        for entry in (
            "vmax-teaching-skills-antigravity",
            "vmax-teaching-skills-codex",
            "vmax-teaching-skills-gemini",
            "vmax-teaching-skills-claude",
            "vmax-teaching-skills-chatgpt-work",
            "vmax-teaching-skills",
        ):
            with self.subTest(entry=entry):
                with tempfile.TemporaryDirectory() as tmp:
                    proj, _ = self._setup_base_skills(tmp, [entry])
                    r = run_vmax(["route", str(proj), "製作國小國語第三課簡報"])
                    self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                    self.assertIn(entry, r.stdout)
                    self.assertNotIn("未偵測到", r.stdout)

        # Multiple platform entries without disambiguation must report ambiguity and fail
        with tempfile.TemporaryDirectory() as tmp:
            proj, _ = self._setup_base_skills(tmp, ["vmax-teaching-skills-antigravity", "vmax-teaching-skills-codex"])
            r_amb = run_vmax(["route", str(proj), "製作國小國語第三課簡報"])
            self.assertNotEqual(r_amb.returncode, 0, "Ambiguous platform entries must not exit 0")
            self.assertIn("歧義", r_amb.stdout + r_amb.stderr)

            # With --platform disambiguation, it succeeds cleanly
            r_ok = run_vmax(["route", str(proj), "製作國小國語第三課簡報", "--platform", "antigravity"])
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
            self.assertIn("vmax-teaching-skills-antigravity", r_ok.stdout)

    # --- REL-003: Required Skill Loading Verification ---
    def test_rel003_structured_json_and_missing_exit_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj, _ = self._setup_base_skills(tmp)  # no teaching entry installed
            r = run_vmax(["route", str(proj), "製作國小國語第三課簡報", "--json"])
            self.assertNotEqual(r.returncode, 0)
            payload = json.loads(r.stdout)
            self.assertEqual(payload["status"], "MISSING_REQUIRED")
            self.assertTrue(payload["missing"])
            # Must distinguish exists / version_ok / loaded / executed
            v = payload["verification"]
            self.assertTrue(all("exists" in item and "loaded" in item and "executed" in item for item in v.values()))
            self.assertTrue(all(item["executed"] is False for item in v.values()))

    # --- REL-004: Skill Name Collision & Custom Preservation ---
    def test_rel004_name_collision_strict_health_and_custom_preserve(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj, skills = self._setup_base_skills(tmp)
            # Simulate folder/name collision (e.g. chatgpt-work copied by folder name)
            make_skill(skills, "vmax-teaching-skills", declared_name="vmax-teaching-skills-chatgpt-work")
            r_health = run_vmax(["health", str(proj), "--strict"])
            self.assertNotEqual(r_health.returncode, 0, "Strict health must fail on name mismatch")
            self.assertIn("名稱不符", r_health.stdout)

            # Custom user edit must never be silently overwritten by install
            review_md = skills / "vmax-review" / "SKILL.md"
            custom_text = review_md.read_text(encoding="utf-8") + "\n# user custom rule\n"
            review_md.write_text(custom_text, encoding="utf-8")
            r_inst = run_vmax(["install", str(proj)])
            self.assertEqual(r_inst.returncode, 0)
            self.assertIn("保留自訂或未知版本", r_inst.stdout)
            self.assertEqual(review_md.read_text(encoding="utf-8"), custom_text)


if __name__ == "__main__":
    unittest.main()
