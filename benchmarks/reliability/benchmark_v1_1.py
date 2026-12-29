"""Offline reliability benchmark 1.1 (REL-002 cross-platform routing compatible).

Preserves all Benchmark 1.0 cases (A1..A3, M1..M3, R1..R3, S1..S2) and upgrades
S3_entry to verify:
1. Designated platform missing (--platform chatgpt-work) -> exit != 0
2. Legal canonical fallback (vmax-teaching-skills) -> exit 0
3. All required entries missing -> exit != 0
4. Name collision -> exit != 0
"""
import json
import subprocess
import sys
import time
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import benchmark


class LabV1_1(benchmark.Lab):
    def test_S3_entry(self):
        q = "接續上次國語視覺簡報"
        entry = "vmax-teaching-skills-chatgpt-work"
        canonical = "vmax-teaching-skills"
        names = self.install_fixture()
        self.assertTrue({entry, canonical} <= names)
        code, route = self.cli("route", q)
        self.assertEqual(code, 0)
        self.assertIn(entry, route)
        self.assertNotIn("未偵測到", route)

        # Remove chatgpt-work launcher, leaving canonical vmax-teaching-skills
        (self.skills / entry).rename(self.root / "removed_entry")

        with self.subTest(scenario="designated_platform_missing"):
            code, route = self.cli("route", q, "--platform", "chatgpt-work")
            self.assertIn("未偵測到 " + entry, route)
            self.assertNotEqual(code, 0, "missing designated platform entry reported success")

        with self.subTest(scenario="legal_canonical_fallback"):
            code, route = self.cli("route", q, "--platform", "auto")
            self.assertEqual(code, 0)
            self.assertIn(canonical, route)
            self.assertNotIn("未偵測到", route)

        # Remove canonical entry as well -> all required entries missing
        (self.skills / canonical).rename(self.root / "removed_canonical")
        with self.subTest(scenario="all_required_missing"):
            code, route = self.cli("route", q, "--platform", "auto")
            self.assertIn("未偵測到 " + canonical, route)
            self.assertNotEqual(code, 0, "all missing entries reported success")

        # Collision: folder name != declared frontmatter name
        self.skills = self.root / "by-folder"
        names = self.install_fixture(collision=True)
        self.assertNotIn(entry, names)
        with self.subTest(scenario="collision"):
            code, route = self.cli("route", q, "--platform", "auto")
            self.assertIn("未偵測到 " + canonical, route)
            self.assertNotEqual(code, 0, "colliding entries reported success")


def main():
    versions = {
        key: subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
        for key, path in [("os", benchmark.OS), ("teaching", benchmark.TEACH)]
    }
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(LabV1_1)
    failed = 0
    for test in suite:
        result = unittest.TestResult()
        test.log = []
        start = time.monotonic()
        test.run(result)
        status = "ERROR" if result.errors else "FAIL" if result.failures else "NOT_RUN" if result.skipped else "PASS"
        failed += status != "PASS"
        print(json.dumps(dict(
            benchmark="1.1",
            case=test._testMethodName[5:],
            status=status,
            versions=versions,
            runner=benchmark.digest(Path(__file__)),
            python=sys.version.split()[0],
            seconds=round(time.monotonic() - start, 4),
            human_seconds=None,
            evidence=test.log,
            failures=[str(t) + ": " + msg.splitlines()[-1] for t, msg in result.failures + result.errors],
        ), ensure_ascii=False))
        for t, msg in result.errors + result.failures:
            print(t, msg, file=sys.stderr)
    return 1 if failed or suite.countTestCases() != 12 else 0


if __name__ == "__main__":
    sys.exit(main())
