#!/usr/bin/env python3
"""Run all Phase 3.1 verification suites and write clean UTF-8 logs & JSONL evidence."""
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
PY_DEV = str(VENV_PY) if VENV_PY.is_file() else sys.executable


def run_step(name: str, cmd: list[str], cwd: Path, stdout_file: str, stderr_file: str | None = None, jsonl: bool = False) -> int:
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
    (HERE / stdout_file).write_text(proc.stdout, encoding="utf-8")
    if stderr_file:
        (HERE / stderr_file).write_text(proc.stderr, encoding="utf-8")
    elif proc.stderr:
        (HERE / stdout_file).write_text(proc.stdout + "\n--- STDERR ---\n" + proc.stderr, encoding="utf-8")

    if jsonl:
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        for i, ln in enumerate(lines, 1):
            json.loads(ln)  # Assert every line in JSONL is valid JSON
        print(f"[{name}] exit={proc.returncode}, valid_jsonl_lines={len(lines)}")
    else:
        print(f"[{name}] exit={proc.returncode}")
    return proc.returncode


def main() -> int:
    meta = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "os_head": subprocess.check_output(["git", "-C", str(AI_OS_ROOT), "rev-parse", "HEAD"], text=True).strip(),
        "teaching_head": subprocess.check_output(["git", "-C", str(TEACHING_ROOT), "rev-parse", "HEAD"], text=True).strip(),
        "os_status": subprocess.check_output(["git", "-C", str(AI_OS_ROOT), "status", "--short"], text=True).splitlines(),
        "teaching_status": subprocess.check_output(["git", "-C", str(TEACHING_ROOT), "status", "--short"], text=True).splitlines(),
        "exit_codes": {},
    }

    steps = [
        ("ai_os_core", [sys.executable, "test.py"], AI_OS_ROOT, "os_core.txt", None, False),
        ("phase3_tdd", [sys.executable, "-m", "unittest", "docs/reliability-2027/phase3/test_phase3_reliability.py", "-v"], AI_OS_ROOT, "phase3_tdd.txt", "phase3_tdd.stderr.txt", False),
        ("phase3_1_tdd", [sys.executable, "docs/reliability-2027/phase3.1/test_phase3_1_reliability.py", "-v"], AI_OS_ROOT, "phase3_1_tdd.txt", "phase3_1_tdd.stderr.txt", False),
        ("benchmark_1_0", [PY_DEV, "benchmarks/reliability/benchmark.py"], AI_OS_ROOT, "benchmark_1_0.jsonl", "benchmark_1_0.stderr.txt", True),
        ("benchmark_1_1", [PY_DEV, "benchmarks/reliability/benchmark_v1_1.py"], AI_OS_ROOT, "benchmark_1_1.jsonl", "benchmark_1_1.stderr.txt", True),
        ("teaching_validate", [sys.executable, "scripts/validate_repository.py"], TEACHING_ROOT, "teaching_validate.txt", None, False),
        ("teaching_unittest", [PY_DEV, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"], TEACHING_ROOT, "teaching_unittest.txt", "teaching_unittest.stderr.txt", False),
    ]

    for name, cmd, cwd, out_f, err_f, is_jsonl in steps:
        meta["exit_codes"][name] = run_step(name, cmd, cwd, out_f, err_f, is_jsonl)

    (HERE / "run_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
