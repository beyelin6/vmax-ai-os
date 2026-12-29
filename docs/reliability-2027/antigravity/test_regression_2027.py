#!/usr/bin/env python3
"""Automated regression test suite for V-MAX Reliability Lab 2027.

Covers:
1. Skill discovery, routing, and cross-platform launcher detection
2. Stale lock recovery, unknown lock rejection, and live lock protection
3. Concurrent step completion serialization (preventing duplicate step execution)
4. Cross-agent handoff sync conflict detection and atomic rollback
5. Completion evidence & PII gate on project steps

Run from vmax-ai-os root:
    python -m unittest docs/reliability-2027/antigravity/test_regression_2027.py -v
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

AI_OS_ROOT = Path(__file__).resolve().parents[3]
TEACHING_ROOT = AI_OS_ROOT.parent / "vmax-teaching-skills"


def run_vmax(args: list[str], cwd: Path = AI_OS_ROOT, timeout: int = 20) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(AI_OS_ROOT / "vmax.py"), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )


class VMaxReliabilityRegressionTests(unittest.TestCase):
    def test_stale_lock_recovery_and_unknown_lock_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            notes = proj / "vmax-notes"
            notes.mkdir(parents=True)
            (notes / ".write.guard").write_bytes(b"")

            # Unknown lock must be rejected
            (notes / ".write.lock").write_text("UNKNOWN\n", encoding="ascii")
            res_unk = run_vmax(["unlock", str(proj), "--apply"])
            self.assertNotEqual(res_unk.returncode, 0)
            self.assertTrue((notes / ".write.lock").exists())

            # Valid stale VMAX-1.9.2 lock must block writes, preview safely, and unlock with --apply
            (notes / ".write.lock").write_text("VMAX-1.9.2 999999\n", encoding="ascii")
            res_blocked = run_vmax(["add", str(proj), "E01｜錯誤｜地理｜-｜圖例｜縮框｜通過", "--apply"])
            self.assertNotEqual(res_blocked.returncode, 0)

            res_preview = run_vmax(["unlock", str(proj)])
            self.assertEqual(res_preview.returncode, 0)
            self.assertTrue((notes / ".write.lock").exists())

            res_unlock = run_vmax(["unlock", str(proj), "--apply"])
            self.assertEqual(res_unlock.returncode, 0)
            self.assertFalse((notes / ".write.lock").exists())

            res_ok = run_vmax(["add", str(proj), "E01｜錯誤｜地理｜-｜圖例｜縮框｜通過", "--apply"])
            self.assertEqual(res_ok.returncode, 0)

    def test_live_write_guard_blocks_unlock(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            notes = proj / "vmax-notes"
            notes.mkdir(parents=True)
            guard = notes / ".write.guard"
            guard.write_bytes(b"")
            holder_code = (
                "import os, time; from pathlib import Path; "
                f"f = Path(r'{guard}').open('a+b'); f.seek(0); "
                "import msvcrt; msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1) "
                "if os.name=='nt' else __import__('fcntl').flock(f, __import__('fcntl').LOCK_EX|__import__('fcntl').LOCK_NB); "
                "print('LOCKED', flush=True); time.sleep(1.2)"
            )
            holder = subprocess.Popen([sys.executable, "-c", holder_code], stdout=subprocess.PIPE, text=True)
            try:
                self.assertEqual(holder.stdout.readline().strip(), "LOCKED")
                (notes / ".write.lock").write_text(f"VMAX-1.9.2 {holder.pid}\n", encoding="ascii")
                res = run_vmax(["unlock", str(proj), "--apply"])
                self.assertNotEqual(res.returncode, 0)
                self.assertTrue((notes / ".write.lock").exists())
            finally:
                if holder.stdout:
                    holder.stdout.close()
                holder.wait(timeout=5)

    def test_concurrent_done_prevents_duplicate_step_completion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            proj.mkdir()
            self.assertEqual(run_vmax(["plan", str(proj), "P01｜高中地理簡報", "--apply"]).returncode, 0)
            env = os.environ.copy()
            env["PYTHONUTF8"] = "1"
            p1 = subprocess.Popen(
                [sys.executable, str(AI_OS_ROOT / "vmax.py"), "done", str(proj), "P01｜1｜proofA", "--apply"],
                cwd=str(AI_OS_ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env,
            )
            p2 = subprocess.Popen(
                [sys.executable, str(AI_OS_ROOT / "vmax.py"), "done", str(proj), "P01｜1｜proofB", "--apply"],
                cwd=str(AI_OS_ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env,
            )
            p1.communicate(timeout=15)
            p2.communicate(timeout=15)
            self.assertEqual(sorted([p1.returncode, p2.returncode]), [0, 1])

    def test_done_rejects_student_pii_and_empty_proof(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            proj.mkdir()
            self.assertEqual(run_vmax(["plan", str(proj), "P02｜地理簡報", "--apply"]).returncode, 0)
            self.assertNotEqual(run_vmax(["done", str(proj), "P02｜1｜學號: 12345 完成", "--apply"]).returncode, 0)
            self.assertNotEqual(run_vmax(["done", str(proj), "P02｜1｜   ", "--apply"]).returncode, 0)

    def test_sync_aborts_atomically_on_skill_rule_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj_a = Path(tmp) / "proj_a"
            proj_b = Path(tmp) / "proj_b"
            proj_a.mkdir()
            skills_b = proj_b / ".agents" / "skills" / "rule-holder"
            skills_b.mkdir(parents=True)
            (skills_b / "SKILL.md").write_text(
                "---\nname: rule-holder\ndescription: test\n---\nVMAX-RULE 全域｜語言=繁體中文\n",
                encoding="utf-8",
            )
            self.assertEqual(
                run_vmax(["add", str(proj_a), "20261229-P01｜永久｜全域｜-｜偏好:語言=英文｜-｜-", "--apply"]).returncode,
                0,
            )
            handoff = Path(tmp) / "handoff.txt"
            self.assertEqual(run_vmax(["export", str(proj_a), "20261229-P01", "--output", str(handoff)]).returncode, 0)
            res_sync = run_vmax(["sync", str(proj_b), str(handoff), "--apply"])
            self.assertNotEqual(res_sync.returncode, 0)
            self.assertFalse((proj_b / "vmax-notes" / "ledger.md").exists())

    @unittest.expectedFailure
    def test_routing_chinese_prefers_installed_platform_launcher(self) -> None:
        """Defect T04: routing.py hardcodes vmax-teaching-skills-chatgpt-work for 國語."""
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            skills_dir = proj / ".agents" / "skills"
            (skills_dir / "vmax-teaching-skills-antigravity").mkdir(parents=True)
            (skills_dir / "vmax-teaching-skills-antigravity" / "SKILL.md").write_text(
                "---\nname: vmax-teaching-skills-antigravity\ndescription: antigravity launcher\n---\n",
                encoding="utf-8",
            )
            self.assertEqual(run_vmax(["install", str(proj)]).returncode, 0)
            res = run_vmax(["route", str(proj), "製作國小國語第三課簡報"])
            self.assertIn("vmax-teaching-skills-antigravity", res.stdout)
            self.assertNotIn("未偵測到", res.stdout)

    @unittest.expectedFailure
    def test_routing_mixed_audit_and_production_not_dropped(self) -> None:
        """Defect T05: audit_only() regex suppresses production() even when query asks to produce."""
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            proj.mkdir()
            self.assertEqual(run_vmax(["install", str(proj)]).returncode, 0)
            res = run_vmax(["route", str(proj), "只檢查這份高中地理簡報，同時製作學習單"])
            self.assertIn("high-school-review-notes", res.stdout)


if __name__ == "__main__":
    unittest.main()
