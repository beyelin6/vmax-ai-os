#!/usr/bin/env python3
"""Independent Phase 5.2 reproduction runner (UTF-8, separated stdout/stderr)."""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
RAW.mkdir(parents=True, exist_ok=True)
AI_OS_ROOT = HERE.parents[3]
TEACHING_ROOT = Path(os.getenv("VMAX_TEACHING_ROOT", AI_OS_ROOT.parent / "vmax-teaching-skills")).resolve()
VENV_PY = AI_OS_ROOT.parent / ".venv" / "Scripts" / "python.exe"
PY = str(VENV_PY) if VENV_PY.is_file() else sys.executable


def run_step(name: str, cmd: list[str], cwd: Path, jsonl: bool = False) -> dict:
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
    out_path = RAW / f"{name}.stdout.{'jsonl' if jsonl else 'txt'}"
    err_path = RAW / f"{name}.stderr.txt"
    out_path.write_text(proc.stdout, encoding="utf-8")
    err_path.write_text(proc.stderr, encoding="utf-8")
    summary = {"name": name, "cmd": cmd, "exit_code": proc.returncode}
    if jsonl:
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        parsed = [json.loads(ln) for ln in lines]
        passed = sum(1 for row in parsed if row.get("status") == "PASS")
        summary["total"] = len(parsed)
        summary["passed"] = passed
        print(f"[{name}] exit={proc.returncode} pass={passed}/{len(parsed)}")
    else:
        print(f"[{name}] exit={proc.returncode}")
    return summary


def main() -> int:
    meta = {
        "python": sys.version.split()[0],
        "platform": f"{platform.platform()} {platform.machine()}",
        "os_head": subprocess.check_output(["git", "-C", str(AI_OS_ROOT), "rev-parse", "HEAD"], text=True).strip(),
        "teaching_head": subprocess.check_output(["git", "-C", str(TEACHING_ROOT), "rev-parse", "HEAD"], text=True).strip(),
        "os_status": subprocess.check_output(["git", "-C", str(AI_OS_ROOT), "status", "--short"], text=True).splitlines(),
        "teaching_status": subprocess.check_output(["git", "-C", str(TEACHING_ROOT), "status", "--short"], text=True).splitlines(),
        "runs": [],
    }
    with tempfile.TemporaryDirectory() as vp_tmp:
        steps = [
            ("ai_os_core", [PY, "test.py"], AI_OS_ROOT, False),
            ("phase4_adv", [PY, "docs/reliability-2027/phase4-independent/adversarial_phase4.py", "-v"], AI_OS_ROOT, False),
            ("benchmark_1_0", [PY, "benchmarks/reliability/benchmark.py"], AI_OS_ROOT, True),
            ("benchmark_1_1_codex", [PY, "benchmarks/reliability/benchmark_1_1.py"], AI_OS_ROOT, True),
            ("benchmark_1_1_ag", [PY, "benchmarks/reliability/benchmark_v1_1.py"], AI_OS_ROOT, True),
            ("benchmark_1_2", [PY, "benchmarks/reliability/benchmark_1_2.py"], AI_OS_ROOT, True),
            ("visual_benchmark", [PY, "benchmarks/reliability/visual_benchmark.py", str(Path(vp_tmp) / "vp")], AI_OS_ROOT, True),
            ("teaching_validate", [PY, "scripts/validate_repository.py"], TEACHING_ROOT, False),
            ("teaching_unittest", [PY, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"], TEACHING_ROOT, False),
            ("teaching_sync", [PY, "-m", "unittest", "tests/sync_isolated.py", "-v"], TEACHING_ROOT, False),
        ]
        for name, cmd, cwd, is_jsonl in steps:
            meta["runs"].append(run_step(name, cmd, cwd, is_jsonl))

    (RAW / "repro_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
