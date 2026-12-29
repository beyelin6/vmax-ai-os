#!/usr/bin/env python3
"""Phase 3.1 regression tests: loading evidence, version strictness, legacy sync, and extended intent/auth.

Run from vmax-ai-os root:
    python -m unittest docs/reliability-2027/phase3.1/test_phase3_1_reliability.py -v
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AI_OS_ROOT = Path(__file__).resolve().parents[3]
TEACHING_ROOT = Path(os.getenv("VMAX_TEACHING_ROOT", AI_OS_ROOT.parent / "vmax-teaching-skills")).resolve()


def run_vmax(args: list[str], timeout: int = 20) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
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


def make_skill(skills_dir: Path, folder_name: str, declared_name: str | None = None, desc: str = "test") -> None:
    d = skills_dir / folder_name
    d.mkdir(parents=True, exist_ok=True)
    name = declared_name or folder_name
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {desc}\n---\n# {name}\n",
        encoding="utf-8",
    )


class Phase31ReliabilityTests(unittest.TestCase):
    def _setup_skills(self, tmp: str, entries: list[str] | None = None) -> tuple[Path, Path]:
        proj = Path(tmp) / "proj"
        skills = proj / ".agents" / "skills"
        skills.mkdir(parents=True)
        for src in (AI_OS_ROOT / "skills").glob("vmax-*/SKILL.md"):
            d = skills / src.parent.name
            d.mkdir(parents=True, exist_ok=True)
            (d / "SKILL.md").write_bytes(src.read_bytes())
        for e in (entries or []):
            make_skill(skills, e, e, f"entry {e}")
        return proj, skills

    # --- Section 2: Loading Evidence ---
    def test_loading_evidence_distinguishes_discovered_and_loaded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj, _ = self._setup_skills(tmp, ["vmax-teaching-skills-antigravity"])
            r = run_vmax(["route", str(proj), "製作國小國語簡報", "--json"])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            payload = json.loads(r.stdout)
            self.assertEqual(payload["status"], "OK")
            v = payload["verification"]["vmax-teaching-skills-antigravity"]
            self.assertTrue(v["discovered"])
            self.assertTrue(v["exists"])
            self.assertIsNone(v["version_ok"])
            self.assertEqual(v["version_state"], "unknown")
            # Static route only parses frontmatter; must never claim full text loaded or executed
            self.assertFalse(v["loaded"])
            self.assertFalse(v["executed"])

    # --- Section 3: Version Strictness & Custom Preservation ---
    def test_version_mismatch_fails_strict_while_custom_and_unknown_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj, skills = self._setup_skills(tmp, ["vmax-teaching-skills-antigravity"])
            # 1. Known older baseline (v11.txt) for vmax-review -> strict route & strict health must fail
            baseline_11 = AI_OS_ROOT / "baseline" / "vmax-review" / "v11.txt"
            self.assertTrue(baseline_11.is_file())
            (skills / "vmax-review" / "SKILL.md").write_bytes(baseline_11.read_bytes())

            r_strict = run_vmax(["route", str(proj), "檢查簡報", "--strict", "--json"])
            self.assertNotEqual(r_strict.returncode, 0)
            p_strict = json.loads(r_strict.stdout)
            self.assertEqual(p_strict["status"], "VERSION_MISMATCH")
            self.assertEqual(p_strict["verification"]["vmax-review"]["version_ok"], False)
            self.assertEqual(p_strict["verification"]["vmax-review"]["version_state"], "mismatch")

            r_health_strict = run_vmax(["health", str(proj), "--strict"])
            self.assertNotEqual(r_health_strict.returncode, 0)
            self.assertIn("版本不符 vmax-review", r_health_strict.stdout)

            # 2. Valid user custom skill -> preserved by install, passes strict health & strict route
            custom_text = (AI_OS_ROOT / "skills" / "vmax-review" / "SKILL.md").read_text(encoding="utf-8") + "\n# user custom\n"
            (skills / "vmax-review" / "SKILL.md").write_text(custom_text, encoding="utf-8")

            r_inst = run_vmax(["install", str(proj)])
            self.assertEqual(r_inst.returncode, 0)
            self.assertIn("保留自訂或未知版本", r_inst.stdout)
            self.assertEqual((skills / "vmax-review" / "SKILL.md").read_text(encoding="utf-8"), custom_text)

            r_health_ok = run_vmax(["health", str(proj), "--strict"])
            self.assertEqual(r_health_ok.returncode, 0, r_health_ok.stdout + r_health_ok.stderr)
            self.assertIn("合法客製 vmax-review", r_health_ok.stdout)
            self.assertIn("版本未知 vmax-teaching-skills-antigravity", r_health_ok.stdout)

            # A local edit must be explicitly approved before it is a valid custom version.
            cmd = ["route", str(proj), "檢查簡報", "--strict", "--json"]
            self.assertEqual(run_vmax(cmd).returncode, 7)
            approved = hashlib.sha256((skills / "vmax-review" / "SKILL.md").read_bytes()).hexdigest()
            r_route_ok = run_vmax(cmd + ["--allow-custom", "vmax-review=" + approved])
            self.assertEqual(r_route_ok.returncode, 0, r_route_ok.stdout + r_route_ok.stderr)
            self.assertEqual(json.loads(r_route_ok.stdout)["verification"]["vmax-review"]["version_state"], "custom")

    # --- Section 3: Codex Legacy Upgrade vs Custom Preservation ---
    def test_codex_sync_upgrades_legacy_unmodified_and_skips_custom(self) -> None:
        sync_ps1 = TEACHING_ROOT / "scripts" / "sync_codex_skills.ps1"
        if not sync_ps1.is_file():
            self.skipTest("sync_codex_skills.ps1 not found")
        with tempfile.TemporaryDirectory() as tmp:
            codex_dir = Path(tmp) / "codex-skills"
            codex_dir.mkdir()
            # Legacy manifest without skill_sha256
            (codex_dir / ".vmax-managed-skills.json").write_text(
                json.dumps({
                    "schema": "vmax-codex-skill-sync/1.0",
                    "repository": "https://github.com/beyelin6/vmax-teaching-skills.git",
                    "codex_skills_dir": str(codex_dir),
                    "skills": [
                        {"name": "vmax-teaching-skills", "version": "old"},
                        {"name": "prestudy-worksheet", "version": "old"},
                    ],
                }),
                encoding="utf-8",
            )
            # vmax-teaching-skills: user customized -> must be skipped
            (codex_dir / "vmax-teaching-skills").mkdir()
            (codex_dir / "vmax-teaching-skills" / "SKILL.md").write_text("USER CUSTOMIZED", encoding="utf-8")

            # prestudy-worksheet: historical official version from git HEAD~1 (or HEAD) -> must NOT be skipped as custom
            hist = subprocess.check_output(
                ["git", "-C", str(TEACHING_ROOT), "show", "HEAD~1:skills/prestudy-worksheet/SKILL.md"],
            )
            (codex_dir / "prestudy-worksheet").mkdir()
            (codex_dir / "prestudy-worksheet" / "SKILL.md").write_bytes(hist)

            r = subprocess.run(
                [
                    "powershell" if os.name == "nt" else "pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(sync_ps1),
                    "-CacheDir", str(TEACHING_ROOT),
                    "-CodexSkillsDir", str(codex_dir),
                    "-DryRun",
                ],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("skipped_custom vmax-teaching-skills", r.stdout)
            self.assertIn("update prestudy-worksheet", r.stdout)

    # --- Section 4: Extended Negation & Mixed Intent (route + plan consistency) ---
    def test_extended_negation_and_mixed_intent_route_and_plan(self) -> None:
        cases = [
            ("先不要設計簡報", False, False),
            ("禁止修改原稿", False, False),
            ("只檢查學習單作答空間", True, False),
            ("不要重新製作已完成頁面", False, False),
            ("不要製作簡報，但請製作學習單", False, True),
            ("檢查簡報，不要製作修正版", True, False),
            ("檢查簡報，並製作修正版", True, True),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            proj, _ = self._setup_skills(tmp, ["vmax-teaching-skills-antigravity"])
            for idx, (query, expect_review, expect_produce) in enumerate(cases):
                with self.subTest(query=query):
                    r_route = run_vmax(["route", str(proj), query, "--json"])
                    self.assertEqual(r_route.returncode, 0, r_route.stdout + r_route.stderr)
                    skills_out = json.loads(r_route.stdout)["skills"]
                    if expect_review:
                        self.assertIn("vmax-review", skills_out)
                    if not expect_produce:
                        self.assertNotIn("bee-slide-layout", skills_out)
                        self.assertNotIn("助手", skills_out)
                        self.assertNotIn("vmax-teaching-skills-antigravity", skills_out)
                    elif "學習單" in query:
                        self.assertIn("助手", skills_out)
                        self.assertNotIn("bee-slide-layout", skills_out)
                    elif "簡報" in query:
                        self.assertIn("bee-slide-layout", skills_out)

                    r_plan = run_vmax(["plan", str(proj), f"C{idx}｜{query}"])
                    self.assertEqual(r_plan.returncode, 0, r_plan.stdout + r_plan.stderr)
                    if not expect_produce:
                        self.assertIn("只檢查指定內容", r_plan.stdout)
                        self.assertNotIn("製作講義與答案", r_plan.stdout)
                        self.assertNotIn("bee-slide-layout", r_plan.stdout)
                    elif "學習單" in query:
                        self.assertIn("製作講義與答案", r_plan.stdout)
                        self.assertNotIn("bee-slide-layout", r_plan.stdout)
                    elif "簡報" in query:
                        self.assertIn("bee-slide-layout", r_plan.stdout)


if __name__ == "__main__":
    unittest.main()
