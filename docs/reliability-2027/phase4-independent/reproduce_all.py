#!/usr/bin/env python3
"""Independent Phase 4 reproduction runner (read-only against core code)."""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AI_OS_ROOT = HERE.parents[2]
TEACHING_ROOT = Path(os.getenv("VMAX_TEACHING_ROOT", AI_OS_ROOT.parent / "vmax-teaching-skills")).resolve()
VENV_PY = AI_OS_ROOT.parent / ".venv" / "Scripts" / "python.exe"
PY = str(VENV_PY) if VENV_PY.is_file() else sys.executable


def run_step(name: str, cmd: list[str], cwd: Path, out_name: str, err_name: str | None = None, jsonl: bool = False) -> int:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["VMAX_TEACHING_ROOT"] = str(TEACHING_ROOT)
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        env=env,
    )
    (HERE / out_name).write_text(proc.stdout, encoding="utf-8")
    if err_name:
        (HERE / err_name).write_text(proc.stderr, encoding="utf-8")
    elif proc.stderr:
        (HERE / out_name).write_text(proc.stdout + "\n--- STDERR ---\n" + proc.stderr, encoding="utf-8")
    if jsonl:
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        for ln in lines:
            json.loads(ln)
        passed = sum(1 for ln in lines if json.loads(ln).get("status") == "PASS")
        print(f"[{name}] exit={proc.returncode} pass={passed}/{len(lines)}")
    else:
        print(f"[{name}] exit={proc.returncode}")
    return proc.returncode


def main() -> int:
    meta = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "os_head": subprocess.check_output(["git", "-C", str(AI_OS_ROOT), "rev-parse", "HEAD"], text=True).strip(),
        "teaching_head": subprocess.check_output(["git", "-C", str(TEACHING_ROOT), "rev-parse", "HEAD"], text=True).strip(),
        "exit_codes": {},
    }
    steps = [
        ("ai_os_core", [PY, "test.py"], AI_OS_ROOT, "repro_os_core.txt", None, False),
        ("antigravity_reg", [PY, "-m", "unittest", "docs/reliability-2027/antigravity/test_regression_2027.py", "-v"], AI_OS_ROOT, "repro_ag_reg.txt", "repro_ag_reg.stderr.txt", False),
        ("phase3_tdd", [PY, "-m", "unittest", "docs/reliability-2027/phase3/test_phase3_reliability.py", "-v"], AI_OS_ROOT, "repro_phase3_tdd.txt", "repro_phase3_tdd.stderr.txt", False),
        ("phase3_bench", [PY, "benchmarks/reliability/test_phase3.py", "-v"], AI_OS_ROOT, "repro_phase3_bench.txt", "repro_phase3_bench.stderr.txt", False),
        ("phase3_1_tdd", [PY, "docs/reliability-2027/phase3.1/test_phase3_1_reliability.py", "-v"], AI_OS_ROOT, "repro_phase3_1_tdd.txt", "repro_phase3_1_tdd.stderr.txt", False),
        ("phase3_1_bench", [PY, "benchmarks/reliability/test_phase31.py", "-v"], AI_OS_ROOT, "repro_phase3_1_bench.txt", "repro_phase3_1_bench.stderr.txt", False),
        ("benchmark_1_0", [PY, "benchmarks/reliability/benchmark.py"], AI_OS_ROOT, "repro_b1_0.jsonl", "repro_b1_0.stderr.txt", True),
        ("benchmark_1_1_codex", [PY, "benchmarks/reliability/benchmark_1_1.py"], AI_OS_ROOT, "repro_b1_1_codex.jsonl", "repro_b1_1_codex.stderr.txt", True),
        ("benchmark_1_1_ag", [PY, "benchmarks/reliability/benchmark_v1_1.py"], AI_OS_ROOT, "repro_b1_1_ag.jsonl", "repro_b1_1_ag.stderr.txt", True),
        ("benchmark_1_2", [PY, "benchmarks/reliability/benchmark_1_2.py"], AI_OS_ROOT, "repro_b1_2.jsonl", "repro_b1_2.stderr.txt", True),
        ("teaching_validate", [PY, "scripts/validate_repository.py"], TEACHING_ROOT, "repro_teaching_validate.txt", None, False),
        ("teaching_unittest", [PY, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"], TEACHING_ROOT, "repro_teaching_unittest.txt", "repro_teaching_unittest.stderr.txt", False),
        ("teaching_sync", [PY, "-m", "unittest", "tests/sync_isolated.py", "-v"], TEACHING_ROOT, "repro_teaching_sync.txt", "repro_teaching_sync.stderr.txt", False),
        ("phase4_verify_remote", [PY, "docs/reliability-2027/phase4/verify_remote.py"], AI_OS_ROOT, "repro_phase4_verify_remote.txt", "repro_phase4_verify_remote.stderr.txt", False),
    ]
    for name, cmd, cwd, out_f, err_f, is_jsonl in steps:
        meta["exit_codes"][name] = run_step(name, cmd, cwd, out_f, err_f, is_jsonl)

    (HERE / "repro_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
