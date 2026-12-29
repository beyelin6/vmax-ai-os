#!/usr/bin/env python3
"""Independent reliability probe for V-MAX AI OS (24e9db3) and V-MAX Teaching Skills (745ffac).

Runs in isolated temporary directories only; never mutates repo core files or user home.
Outputs structured JSONL to raw_probe.jsonl and human-readable log to raw_probe.log.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
AI_OS_ROOT = HERE.parents[2]  # vmax-ai-os repo root
TEACHING_ROOT = AI_OS_ROOT.parent / "vmax-teaching-skills"

RESULTS: list[dict] = []


def run_cmd(cmd: list[str], cwd: Path, timeout: int = 30) -> tuple[int, str, str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )
    return proc.returncode, proc.stdout, proc.stderr


def record(test_id: str, category: str, status: str, summary: str, details: dict | None = None) -> None:
    entry = {
        "test_id": test_id,
        "category": category,
        "status": status,  # PASS | DEFECT_REPRODUCED | RISK_OBSERVED | FAIL
        "summary": summary,
        "details": details or {},
    }
    RESULTS.append(entry)
    print(f"[{status}] {test_id}: {summary}")


def t01_ai_os_install_health_restore() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t01_") as tmp:
        proj = Path(tmp) / "proj"
        proj.mkdir()
        rc1, out1, err1 = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "check", str(proj)], AI_OS_ROOT)
        rc2, out2, err2 = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "install", str(proj)], AI_OS_ROOT)
        rc3, out3, err3 = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "health", str(proj)], AI_OS_ROOT)
        rc4, out4, err4 = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "discover", str(proj)], AI_OS_ROOT)
        rc5, out5, err5 = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "doctor", str(proj)], AI_OS_ROOT)

        # Modify one skill to verify custom preservation
        review_skill = proj / ".agents" / "skills" / "vmax-review" / "SKILL.md"
        orig_bytes = review_skill.read_bytes()
        review_skill.write_text(orig_bytes.decode("utf-8") + "\n# custom edit\n", encoding="utf-8")
        rc6, out6, _ = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "check", str(proj)], AI_OS_ROOT)

        # Test baseline upgrade + backup + restore
        baseline_11 = AI_OS_ROOT / "baseline" / "vmax-review" / "v11.txt"
        if baseline_11.is_file():
            review_skill.write_bytes(baseline_11.read_bytes())
        rc7, out7, _ = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "install", str(proj)], AI_OS_ROOT)
        backups = list(proj.glob("vmax-backup-*"))
        rc8, out8, _ = (0, "", "")
        if backups:
            rc8, out8, _ = run_cmd(
                [sys.executable, str(AI_OS_ROOT / "vmax.py"), "restore", str(proj), str(backups[0]), "--apply"],
                AI_OS_ROOT,
            )

        ok = (rc1 == 0 and rc2 == 0 and rc3 == 0 and rc4 == 0 and rc5 == 0
              and "保留自訂或未知版本" in out6 and bool(backups) and rc8 == 0)
        record(
            "T01_ai_os_install_health_restore",
            "skill_lifecycle",
            "PASS" if ok else "FAIL",
            "check/install/health/discover/doctor/custom-preserve/restore executed",
            {
                "rcs": [rc1, rc2, rc3, rc4, rc5, rc6, rc7, rc8],
                "custom_preserved": "保留自訂或未知版本" in out6,
                "backup_created": len(backups),
                "upgrade_line": [ln for ln in out7.splitlines() if "可升級至" in ln],
            },
        )


def t02_ai_os_version_string_drift() -> None:
    vmax_py = (AI_OS_ROOT / "vmax.py").read_text(encoding="utf-8")
    core_py = (AI_OS_ROOT / "core.py").read_text(encoding="utf-8")
    readme = (AI_OS_ROOT / "README.md").read_text(encoding="utf-8")
    has_18_msg = "可升級至 1.8（現行技能版）" in vmax_py
    has_192_lock = "VMAX-1.9.2" in core_py
    has_192_readme = "VMAX 1.9.2" in readme
    record(
        "T02_ai_os_version_string_drift",
        "versioning",
        "RISK_OBSERVED" if has_18_msg else "PASS",
        "vmax.py reports skill upgrade target as 1.8 while OS/lock/README are 1.9.2 (intentional per README but no skill-level VERSION file)",
        {"vmax_py_18_msg": has_18_msg, "core_py_192": has_192_lock, "readme_192": has_192_readme},
    )


def t03_ai_os_health_on_teaching_skills() -> None:
    if not TEACHING_ROOT.is_dir():
        record("T03_ai_os_health_on_teaching_skills", "skill_loading", "FAIL", "vmax-teaching-skills repo not found")
        return
    with tempfile.TemporaryDirectory(prefix="vmax_t03_") as tmp:
        proj = Path(tmp) / "proj"
        skills_dir = proj / ".agents" / "skills"
        skills_dir.mkdir(parents=True)
        copied = []
        for s in sorted((TEACHING_ROOT / "skills").iterdir()):
            if s.is_dir() and (s / "SKILL.md").is_file():
                shutil.copytree(s, skills_dir / s.name)
                copied.append(s.name)
        launcher = TEACHING_ROOT / "launchers" / "vmax-teaching-skills-antigravity"
        if launcher.is_dir():
            shutil.copytree(launcher, skills_dir / launcher.name)
            copied.append(launcher.name)

        rc_h, out_h, err_h = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "health", str(proj)], AI_OS_ROOT)
        rc_d, out_d, err_d = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "discover", str(proj)], AI_OS_ROOT)

        missing_fields = [ln for ln in out_h.splitlines() if ln.startswith(("缺欄", "名稱不符", "重複", "缺件"))]
        discovered_count = 0
        m = re.search(r"可辨識\s+(\d+)", out_d)
        if m:
            discovered_count = int(m.group(1))

        status = "PASS" if (not missing_fields and discovered_count == len(copied)) else "DEFECT_REPRODUCED"
        record(
            "T03_ai_os_health_on_teaching_skills",
            "skill_loading",
            status,
            f"Copied {len(copied)} teaching skills+launcher; discover={discovered_count}, health issues={len(missing_fields)}",
            {"copied": len(copied), "discovered": discovered_count, "health_issues": missing_fields[:10]},
        )


def t04_routing_platform_hardcode() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t04_") as tmp:
        proj = Path(tmp) / "proj"
        skills_dir = proj / ".agents" / "skills"
        skills_dir.mkdir(parents=True)
        shutil.copytree(
            TEACHING_ROOT / "launchers" / "vmax-teaching-skills-antigravity",
            skills_dir / "vmax-teaching-skills-antigravity",
        )
        run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "install", str(proj)], AI_OS_ROOT)
        rc, out, err = run_cmd(
            [sys.executable, str(AI_OS_ROOT / "vmax.py"), "route", str(proj), "製作國小國語第三課簡報"],
            AI_OS_ROOT,
        )
        reproduced = "vmax-teaching-skills-chatgpt-work" in out and "未偵測到 vmax-teaching-skills-chatgpt-work" in out
        record(
            "T04_routing_platform_hardcode",
            "routing",
            "DEFECT_REPRODUCED" if reproduced else "PASS",
            "routing.py hardcodes vmax-teaching-skills-chatgpt-work for 國語 even when vmax-teaching-skills-antigravity is installed",
            {"rc": rc, "stdout": out.strip()},
        )


def t05_routing_clauses_and_audit_override() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t05_") as tmp:
        proj = Path(tmp) / "proj"
        proj.mkdir()
        run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "install", str(proj)], AI_OS_ROOT)

        cases = {}
        for label, query in [
            ("interview_override", "不要訪談，製作國語簡報，但是先挑戰假設"),
            ("audit_only_quick", "VMAX 快速，只檢查這份高中地理簡報"),
            ("mixed_audit_and_produce", "只檢查這份高中地理簡報，同時製作學習單"),
        ]:
            rc, out, _ = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "route", str(proj), query], AI_OS_ROOT)
            cases[label] = {"rc": rc, "out": out.strip()}

        mixed_dropped_produce = "助手" not in cases["mixed_audit_and_produce"]["out"] and "high-school-review-notes" not in cases["mixed_audit_and_produce"]["out"]
        record(
            "T05_routing_clauses_and_audit_override",
            "routing",
            "DEFECT_REPRODUCED" if mixed_dropped_produce else "PASS",
            "audit_only() regex ('只檢查...') suppresses production() even when query also asks '同時製作學習單'",
            cases,
        )


def t06_teaching_skills_bundle_build_verify() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t06_") as tmp:
        out_dir = Path(tmp) / "bundles"
        rc_ba, out_ba, err_ba = run_cmd(
            [sys.executable, str(TEACHING_ROOT / "scripts" / "build_portable_bundle.py"), "--target", "antigravity", "--output", str(out_dir)],
            TEACHING_ROOT,
            timeout=60,
        )
        rc_bg, out_bg, err_bg = run_cmd(
            [sys.executable, str(TEACHING_ROOT / "scripts" / "build_portable_bundle.py"), "--target", "gemini", "--output", str(out_dir)],
            TEACHING_ROOT,
            timeout=60,
        )
        rc_b = 0 if (rc_ba == 0 and rc_bg == 0) else 1
        rc_va, out_va, err_va = run_cmd(
            [sys.executable, str(TEACHING_ROOT / "scripts" / "verify_portable_bundle.py"), str(out_dir / "antigravity" / "vmax-chinese-teaching")],
            TEACHING_ROOT,
        )
        rc_vg, out_vg, err_vg = run_cmd(
            [sys.executable, str(TEACHING_ROOT / "scripts" / "verify_portable_bundle.py"), str(out_dir / "gemini" / "vmax-chinese-teaching")],
            TEACHING_ROOT,
        )
        ok = (rc_b == 0 and rc_va == 0 and rc_vg == 0)
        record(
            "T06_teaching_skills_bundle_build_verify",
            "skill_packaging",
            "PASS" if ok else "FAIL",
            "build_portable_bundle + verify_portable_bundle passed for antigravity and gemini targets" if ok else f"verify failed: va={rc_va} vg={rc_vg}",
            {"rc_build": rc_b, "rc_verify_antigravity": rc_va, "rc_verify_gemini": rc_vg, "out_va": out_va.strip(), "err_va": err_va.strip(), "out_vg": out_vg.strip(), "err_vg": err_vg.strip()},
        )


def t07_stale_lock_and_unlock_recovery() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t07_") as tmp:
        proj = Path(tmp) / "proj"
        notes = proj / "vmax-notes"
        notes.mkdir(parents=True)
        (notes / ".write.guard").write_bytes(b"")
        (notes / ".write.lock").write_text("VMAX-1.9.2 999999\n", encoding="ascii")

        rc_blocked, out_b, err_b = run_cmd(
            [sys.executable, str(AI_OS_ROOT / "vmax.py"), "add", str(proj), "E01｜錯誤｜地理｜-｜圖例裁切｜縮小圖框｜通過", "--apply"],
            AI_OS_ROOT,
        )
        rc_prev, out_p, _ = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "unlock", str(proj)], AI_OS_ROOT)
        still_locked = (notes / ".write.lock").exists()
        rc_un, out_u, _ = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "unlock", str(proj), "--apply"], AI_OS_ROOT)
        rc_ok, out_ok, _ = run_cmd(
            [sys.executable, str(AI_OS_ROOT / "vmax.py"), "add", str(proj), "E01｜錯誤｜地理｜-｜圖例裁切｜縮小圖框｜通過", "--apply"],
            AI_OS_ROOT,
        )
        ok = (rc_blocked != 0 and rc_prev == 0 and still_locked and rc_un == 0 and not (notes / ".write.lock").exists() and rc_ok == 0)
        record(
            "T07_stale_lock_and_unlock_recovery",
            "interruption_recovery",
            "PASS" if ok else "FAIL",
            "Stale VMAX-1.9.2 lock blocked writes, preview kept lock, unlock --apply cleared lock and unblocked writes",
            {"rc_blocked": rc_blocked, "err_blocked": err_b.strip(), "unlock_out": out_u.strip(), "rc_after": rc_ok},
        )


def t08_unknown_or_empty_lock_rejected() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t08_") as tmp:
        proj = Path(tmp) / "proj"
        notes = proj / "vmax-notes"
        notes.mkdir(parents=True)
        (notes / ".write.guard").write_bytes(b"")
        (notes / ".write.lock").write_bytes(b"")
        rc_empty, _, err_empty = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "unlock", str(proj), "--apply"], AI_OS_ROOT)
        (notes / ".write.lock").write_text("UNKNOWN-LOCK\n", encoding="ascii")
        rc_unk, _, err_unk = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "unlock", str(proj), "--apply"], AI_OS_ROOT)
        ok = (rc_empty != 0 and rc_unk != 0 and (notes / ".write.lock").exists())
        record(
            "T08_unknown_or_empty_lock_rejected",
            "interruption_recovery",
            "PASS" if ok else "FAIL",
            "unlock --apply safely refuses empty or unknown-format lock files",
            {"rc_empty": rc_empty, "err_empty": err_empty.strip(), "rc_unk": rc_unk, "err_unk": err_unk.strip()},
        )


def t09_live_lock_blocks_unlock_and_serializes_write() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t09_") as tmp:
        proj = Path(tmp) / "proj"
        notes = proj / "vmax-notes"
        notes.mkdir(parents=True)
        guard = notes / ".write.guard"
        guard.write_bytes(b"")

        holder_code = (
            "import os, time; from pathlib import Path; "
            f"p = Path(r'{guard}'); "
            "f = p.open('a+b'); f.seek(0); "
            "import msvcrt; msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1) if os.name=='nt' else __import__('fcntl').flock(f, __import__('fcntl').LOCK_EX|__import__('fcntl').LOCK_NB); "
            "print('LOCKED', flush=True); time.sleep(1.5)"
        )
        holder = subprocess.Popen([sys.executable, "-c", holder_code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        line = holder.stdout.readline().strip()
        (notes / ".write.lock").write_text(f"VMAX-1.9.2 {holder.pid}\n", encoding="ascii")

        rc_unlock, _, err_unlock = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "unlock", str(proj), "--apply"], AI_OS_ROOT)
        # Remove marker so concurrent add can proceed once holder exits
        (notes / ".write.lock").unlink(missing_ok=True)
        t0 = time.monotonic()
        rc_add, out_add, err_add = run_cmd(
            [sys.executable, str(AI_OS_ROOT / "vmax.py"), "add", str(proj), "E02｜錯誤｜地理｜-｜圖例｜修正｜通過", "--apply"],
            AI_OS_ROOT,
        )
        elapsed = round(time.monotonic() - t0, 2)
        holder.wait(timeout=5)
        ok = (line == "LOCKED" and rc_unlock != 0 and rc_add == 0 and elapsed >= 1.0)
        record(
            "T09_live_lock_blocks_unlock_and_serializes_write",
            "interruption_recovery",
            "PASS" if ok else "FAIL",
            f"Live guard blocked unlock --apply immediately and serialized add --apply ({elapsed}s wait)",
            {"holder_line": line, "rc_unlock": rc_unlock, "err_unlock": err_unlock.strip(), "rc_add": rc_add, "elapsed_s": elapsed},
        )


def t10_concurrent_done_duplicate_step() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t10_") as tmp:
        proj = Path(tmp) / "proj"
        proj.mkdir()
        run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "plan", str(proj), "P01｜高中地理簡報", "--apply"], AI_OS_ROOT)

        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        p1 = subprocess.Popen(
            [sys.executable, str(AI_OS_ROOT / "vmax.py"), "done", str(proj), "P01｜1｜proofA", "--apply"],
            cwd=str(AI_OS_ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env
        )
        p2 = subprocess.Popen(
            [sys.executable, str(AI_OS_ROOT / "vmax.py"), "done", str(proj), "P01｜1｜proofB", "--apply"],
            cwd=str(AI_OS_ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env
        )
        o1, e1 = p1.communicate(timeout=15)
        o2, e2 = p2.communicate(timeout=15)
        rcs = sorted([p1.returncode, p2.returncode])
        ok = (rcs[0] == 0 and rcs[1] != 0)
        record(
            "T10_concurrent_done_duplicate_step",
            "cross_agent_handoff",
            "PASS" if ok else "FAIL",
            "Concurrent done for same step P01|1 serialized: 1 succeeded, 1 rejected",
            {"rc1": p1.returncode, "rc2": p2.returncode, "e1": e1.strip(), "e2": e2.strip()},
        )


def t11_backup_recover_and_traversal_block() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t11_") as tmp:
        proj = Path(tmp) / "proj"
        proj.mkdir()
        run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "add", str(proj), "E01｜錯誤｜地理｜-｜圖例｜縮框｜通過", "--apply"], AI_OS_ROOT)
        bzip = Path(tmp) / "backup.zip"
        rc_b, _, _ = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "backup", str(proj), "--output", str(bzip)], AI_OS_ROOT)
        restored = Path(tmp) / "restored"
        rc_r, _, _ = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "recover", str(proj), str(bzip), "--output", str(restored)], AI_OS_ROOT)
        rc_dup, _, err_dup = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "recover", str(proj), str(bzip), "--output", str(restored)], AI_OS_ROOT)

        evil_zip = Path(tmp) / "evil.zip"
        with zipfile.ZipFile(evil_zip, "w") as z:
            z.writestr("../evil.md", "bad")
        rc_evil, _, err_evil = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "recover", str(proj), str(evil_zip), "--output", str(Path(tmp) / "evil_out")], AI_OS_ROOT)
        ok = (rc_b == 0 and rc_r == 0 and (restored / "ledger.md").is_file() and rc_dup != 0 and rc_evil != 0)
        record(
            "T11_backup_recover_and_traversal_block",
            "interruption_recovery",
            "PASS" if ok else "FAIL",
            "backup/recover succeeded, existing target blocked, path traversal zip blocked",
            {"rc_b": rc_b, "rc_r": rc_r, "rc_dup": rc_dup, "rc_evil": rc_evil, "err_evil": err_evil.strip()},
        )


def t12_evidence_chain_and_pii_gate() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t12_") as tmp:
        proj = Path(tmp) / "proj"
        proj.mkdir()
        run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "plan", str(proj), "P02｜地理簡報", "--apply"], AI_OS_ROOT)
        rc_pii, _, err_pii = run_cmd(
            [sys.executable, str(AI_OS_ROOT / "vmax.py"), "done", str(proj), "P02｜1｜學號: 12345 測試通過", "--apply"],
            AI_OS_ROOT,
        )
        rc_empty, _, err_empty = run_cmd(
            [sys.executable, str(AI_OS_ROOT / "vmax.py"), "done", str(proj), "P02｜1｜   ", "--apply"],
            AI_OS_ROOT,
        )
        rc_order, _, err_order = run_cmd(
            [sys.executable, str(AI_OS_ROOT / "vmax.py"), "done", str(proj), "P02｜2｜跳步", "--apply"],
            AI_OS_ROOT,
        )
        ok = (rc_pii != 0 and rc_empty != 0 and rc_order != 0)
        record(
            "T12_evidence_chain_and_pii_gate",
            "artifact_verification",
            "PASS" if ok else "FAIL",
            "done --apply rejected student PII, empty proof, and out-of-order step",
            {"rc_pii": rc_pii, "err_pii": err_pii.strip(), "rc_empty": rc_empty, "rc_order": rc_order},
        )


def t13_output_manifest_physical_existence_gap() -> None:
    # Check whether output-manifest schema allows RENDER_VERIFIED with non-existent asset_ref
    schema_path = TEACHING_ROOT / "core" / "schemas" / "vmax" / "output-manifest.schema.json"
    example_path = TEACHING_ROOT / "core" / "schemas" / "vmax" / "examples" / "output-manifest.example.json"
    venv_py = AI_OS_ROOT.parent / ".venv" / "Scripts" / "python.exe"
    py = str(venv_py) if venv_py.is_file() else sys.executable

    code = (
        "import json; from pathlib import Path; from jsonschema import Draft202012Validator; "
        f"s = json.loads(Path(r'{schema_path}').read_text(encoding='utf-8')); "
        f"e = json.loads(Path(r'{example_path}').read_text(encoding='utf-8')); "
        "e['status'] = 'APPROVED'; e['teacher_confirmation_status'] = 'CONFIRMED'; "
        "e['outputs'][0]['status'] = 'RENDER_VERIFIED'; "
        "e['outputs'][0]['asset_ref'] = 'nonexistent/phantom.png'; "
        "e['outputs'][0]['verification_report_ref'] = 'nonexistent/phantom-qa.json'; "
        "Draft202012Validator(s).validate(e); print('SCHEMA_PASSED')"
    )
    rc, out, err = run_cmd([py, "-c", code], TEACHING_ROOT)
    record(
        "T13_output_manifest_physical_existence_gap",
        "artifact_verification",
        "RISK_OBSERVED" if "SCHEMA_PASSED" in out else "FAIL",
        "output-manifest.schema.json validates string minLength for RENDER_VERIFIED but no CLI tool checks physical asset_ref/verification_report_ref existence on disk",
        {"rc": rc, "out": out.strip(), "err": err.strip()},
    )


def t14_cross_agent_sync_and_rule_conflict() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t14_") as tmp:
        proj_a = Path(tmp) / "proj_a"
        proj_b = Path(tmp) / "proj_b"
        proj_a.mkdir()
        proj_b.mkdir()
        skills_b = proj_b / ".agents" / "skills" / "custom-rule"
        skills_b.mkdir(parents=True)
        (skills_b / "SKILL.md").write_text("---\nname: custom-rule\ndescription: test\n---\nVMAX-RULE 全域｜語言=繁體中文\n", encoding="utf-8")

        run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "add", str(proj_a), "20261229-P01｜永久｜全域｜-｜偏好:語言=英文｜-｜-", "--apply"], AI_OS_ROOT)
        handoff = Path(tmp) / "handoff.txt"
        rc_exp, _, _ = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "export", str(proj_a), "20261229-P01", "--output", str(handoff)], AI_OS_ROOT)
        rc_sync, out_sync, err_sync = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "sync", str(proj_b), str(handoff), "--apply"], AI_OS_ROOT)
        aborted = (rc_sync != 0 and not (proj_b / "vmax-notes" / "ledger.md").exists())
        record(
            "T14_cross_agent_sync_and_rule_conflict",
            "cross_agent_handoff",
            "PASS" if (rc_exp == 0 and aborted) else "FAIL",
            "sync detected VMAX-RULE conflict between incoming preference and target SKILL.md and aborted with zero partial write",
            {"rc_exp": rc_exp, "rc_sync": rc_sync, "out_sync": out_sync.strip(), "err_sync": err_sync.strip()},
        )


def t15_cross_agent_duplicate_launcher_registration() -> None:
    with tempfile.TemporaryDirectory(prefix="vmax_t15_") as tmp:
        proj = Path(tmp) / "proj"
        skills_dir = proj / ".agents" / "skills"
        skills_dir.mkdir(parents=True)
        for name in ("vmax-teaching-skills-antigravity", "vmax-teaching-skills-codex"):
            shutil.copytree(TEACHING_ROOT / "launchers" / name, skills_dir / name)
        rc_h, out_h, _ = run_cmd([sys.executable, str(AI_OS_ROOT / "vmax.py"), "health", str(proj)], AI_OS_ROOT)
        no_warning = ("重複" not in out_h and "衝突" not in out_h)
        record(
            "T15_cross_agent_duplicate_launcher_registration",
            "cross_agent_handoff",
            "RISK_OBSERVED" if no_warning else "PASS",
            "health() does not warn when multiple platform launchers (antigravity + codex) coexist in the same skills dir",
            {"rc_h": rc_h, "out_h": out_h.strip()},
        )


def main() -> int:
    tests = [
        t01_ai_os_install_health_restore,
        t02_ai_os_version_string_drift,
        t03_ai_os_health_on_teaching_skills,
        t04_routing_platform_hardcode,
        t05_routing_clauses_and_audit_override,
        t06_teaching_skills_bundle_build_verify,
        t07_stale_lock_and_unlock_recovery,
        t08_unknown_or_empty_lock_rejected,
        t09_live_lock_blocks_unlock_and_serializes_write,
        t10_concurrent_done_duplicate_step,
        t11_backup_recover_and_traversal_block,
        t12_evidence_chain_and_pii_gate,
        t13_output_manifest_physical_existence_gap,
        t14_cross_agent_sync_and_rule_conflict,
        t15_cross_agent_duplicate_launcher_registration,
    ]
    for fn in tests:
        try:
            fn()
        except Exception as exc:
            record(fn.__name__, "probe_error", "FAIL", f"Unhandled exception: {exc}")

    (HERE / "raw_probe.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in RESULTS) + "\n",
        encoding="utf-8",
    )
    summary_lines = [f"{r['status']:18s} | {r['test_id']:48s} | {r['summary']}" for r in RESULTS]
    (HERE / "raw_probe.log").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    print(f"\nCompleted {len(RESULTS)} probes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
