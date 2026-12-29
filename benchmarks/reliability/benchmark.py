"""Offline reliability benchmark. Run directly with teaching requirements-dev installed."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from jsonschema import Draft202012Validator

OS = Path(__file__).resolve().parents[2]
TEACH = Path(os.getenv("VMAX_TEACHING_ROOT", OS.parent / "lab27-skills")).resolve()
SCHEMA = TEACH / "core/schemas/vmax"
sys.path[:0] = [str(OS), str(TEACH / "tests")]
import support
import test_representative_page_selection as representative
import test_batch_size as batch
import test_presentation_contracts as presentation


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decision(root):
    """Benchmark-only interpretation of a synthetic LOCAL snapshot."""
    cp = read(root / "checkpoint.json")
    Draft202012Validator(read(TEACH / "schemas/portable-checkpoint.schema.json")).validate(cp)
    for approval in cp["approval_scope"]:
        ref = approval["artifact_ref"]
        file = root / ref
        if not file.is_file() or not any(
            a["ref"] == ref and a["revision"] == approval["revision"]
            and a["sha256"] == digest(file) for a in cp["artifacts"]
        ):
            return "BLOCKED"
    if (root / "hold.json").exists():
        event = read(root / "hold.json")
        Draft202012Validator(read(SCHEMA / "hold-event.schema.json")).validate(event)
        if event["status"] == "RESOLVED" and not (root / "repair.json").is_file():
            return "BLOCKED"
        return event["status"]
    if cp["state"]["current_stage"] == "SOURCE 0" and not cp["artifacts"]:
        return "not_yet_produced"
    return "AVAILABLE"


def score(case, events):
    """Exact ordered event contract for the first review boundary."""
    expected = {
        "M1": ["source", "language", "idioms", "reading4", "save", "VP1"],
        "M2": ["source", "structure", "characters", "recognition", "vocabulary",
               "idioms", "language", "gaps", "HOLD1"],
        "M3": ["requirements", "coverage_diff", "targeted_read", "patch_with_source",
               "teacher_approval", "merge_new_version", "worksheet"],
    }
    return events == expected[case]


class Lab(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.skills = self.root / "skills"

    def cli(self, action, query, *flags):
        r = subprocess.run([sys.executable, str(OS / "vmax.py"), action, str(self.root),
                            query, "--skills-dir", str(self.skills), *flags],
                           env=dict(os.environ, PYTHONUTF8="1", VMAX_PLATFORM="chatgpt"), cwd=OS, timeout=30,
                           capture_output=True, encoding="utf-8")
        output = (r.stdout + r.stderr).strip().replace(str(self.root), "<tmp>")
        self.log.append(dict(action=action, query=query, exit=r.returncode, output=output))
        return r.returncode, output

    def install_fixture(self, collision=False):
        sources = [OS / "skills", TEACH / "skills", TEACH / "chatgpt-work"]
        for src in sources:
            for path in sorted(src.glob("*/SKILL.md")):
                name = re.search(r"^name: *([a-z0-9-]+) *$", path.read_text(encoding="utf-8-sig"), re.M)[1]
                dest = self.skills / (path.parent.name if collision else name)
                dest.mkdir(parents=True, exist_ok=collision)
                shutil.copyfile(path, dest / "SKILL.md")
                self.assertEqual(digest(path), digest(dest / "SKILL.md"))
        names = {name for name, *_ in support.inventory(self.skills)}
        self.log.append(dict(valid=len(names), folders=len(list(self.skills.iterdir())),
                             entries=sorted(n for n in names if n.startswith("vmax-teaching-skills"))))
        return names

    def test_S1_manual(self):
        self.assertIn("vmax-education-document-design", self.install_fixture())
        code, route = self.cli("route", "請美化親師手冊")
        self.assertEqual(code, 0)
        self.assertIn("vmax-education-document-design", route.partition("\n")[0])
        self.assertNotIn("vmax-course-orchestrator", route)

    def test_S2_order(self):
        self.install_fixture()
        code, route = self.cli("route", "檢查試題並記住錯誤原因")
        self.assertEqual(code, 0)
        self.assertIn("vmax-review → vmax-ledger", route)
        self.assertNotIn("未偵測到", route)

    def test_S3_entry(self):
        q = "接續上次國語視覺簡報"
        entry = "vmax-teaching-skills-chatgpt-work"
        names = self.install_fixture()
        self.assertTrue({entry, "vmax-teaching-skills"} <= names)
        code, route = self.cli("route", q)
        self.assertEqual(code, 0)
        self.assertIn(entry, route)
        self.assertNotIn("未偵測到", route)
        (self.skills / entry).rename(self.root / "removed")
        with self.subTest(scenario="missing"):
            code, route = self.cli("route", q)
            self.assertIn(entry, route)
            self.assertIn("未偵測到 " + entry, route)
            self.assertNotEqual(code, 0, "missing entry reported success")
        self.skills = self.root / "by-folder"
        names = self.install_fixture(collision=True)
        self.assertNotIn(entry, names)
        with self.subTest(scenario="collision"):
            code, route = self.cli("route", q)
            self.assertIn("未偵測到 " + entry, route)
            self.assertNotEqual(code, 0, "colliding entries reported success")

    def resume(self, expected, approved=False, hold=False):
        self.install_fixture()
        cp = dict(lesson_id="grade4-book1-lesson1", revision="r2", previous_revision="r1",
                  backend="LOCAL", status="VERIFIED", readback_evidence="local:r2",
                  state=dict(current_stage="STEP 1" if approved or hold else "SOURCE 0",
                             next_allowed_stage=[] if approved or hold else ["STEP 1"]),
                  approval_scope=[], artifacts=[])
        if approved:
            file = self.root / "LKB.md"
            file.write_text("approved", encoding="utf8")
            cp["approval_scope"].append(dict(artifact_ref=file.name, revision="r1", teacher_event_ref="t1"))
            cp["artifacts"].append(dict(ref=file.name, revision="r1", sha256=digest(file)))
        if hold:
            event = read(SCHEMA / "examples/hold-event.example.json")
            event.update(status="TEACHER_DECIDED", teacher_decision_event="t1")
            (self.root / "hold.json").write_text(json.dumps(event))
        (self.root / "checkpoint.json").write_text(json.dumps(cp))
        if approved:
            self.assertEqual(decision(self.root), "AVAILABLE")
            file.rename(self.root / "offline")
        for action, query in [("plan", "L1｜國語簡報"), ("done", "L1｜1｜已盤點來源")]:
            self.assertEqual(self.cli(action, query, "--apply")[0], 0)
        def snapshot():
            return {p.relative_to(self.root): digest(p) for p in self.root.rglob("*") if p.is_file()}
        initial = snapshot()
        states = []
        for _ in range(2):
            code, output = self.cli("resume", "L1")
            self.assertEqual(code, 0)
            self.assertIn("下一步", output)
            states.append((decision(self.root), output))
            self.assertEqual(snapshot(), initial)
        self.log.append(dict(oracle=states[0][0], revision=cp["revision"], unchanged=True))
        self.assertEqual(states[0], states[1])
        self.assertEqual(states[0][0], expected)
        if hold:
            event["status"] = "RESOLVED"
            (self.root / "hold.json").write_text(json.dumps(event))
            self.assertEqual(decision(self.root), "BLOCKED")

    def test_R1_new(self):
        self.resume("not_yet_produced")

    def test_R2_unavailable(self):
        self.resume("BLOCKED", approved=True)

    def test_R3_repair(self):
        self.resume("TEACHER_DECIDED", hold=True)

    def receipt(self, missing=False):
        fixture = presentation.PresentationContracts()
        fixture.setUp()
        request = fixture.request
        asset = self.root / "P01.png"
        asset.write_bytes(b"synthetic receipt fixture")
        receipt = dict(request_id=request["request_id"], request_sha256=presentation.request_digest(request),
                       asset_path=asset.name, asset_sha256=digest(asset), review_ref="test:review",
                       checks={k: True for k in presentation.COMMON_CHECKS | presentation.IDIOM_CHECKS})
        (self.root / "report.json").write_text(json.dumps(receipt))
        manifest = read(SCHEMA / "examples/output-manifest.example.json")
        manifest["lesson_id"] = request["lesson_id"]
        manifest["outputs"][0].update(format="PNG", status="RENDER_VERIFIED", asset_ref=asset.name,
                                      verification_report_ref="report.json")
        Draft202012Validator(read(SCHEMA / "output-manifest.schema.json")).validate(manifest)
        self.assertEqual(presentation.validate_result(request, receipt, self.root), [])
        if missing:
            asset.rename(self.root / "offline")
        errors = presentation.validate_result(request, read(self.root / "report.json"), self.root)
        self.log.append(dict(schema=True, errors=errors, asset=asset.name))
        self.assertEqual(errors, ["ASSET_MISSING_OR_CHANGED"] if missing else [])

    def test_A1_valid(self):
        self.receipt()

    def test_A2_missing(self):
        self.receipt(missing=True)

    def test_A3_stale(self):
        selection, detail = representative.RepresentativePageSelectionTests().fixture(self.root)
        representative.MODULE.validate(selection, detail)
        data = read(detail)
        data["page_detail_confirmation"]["revision"] = "r2"
        detail.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "REPRESENTATIVE_PAGE_DETAIL_HASH_MISMATCH") as stale:
            representative.MODULE.validate(selection, detail)
        self.log.append(dict(representative="REP-001", error=str(stale.exception)))
        fixture = batch.ContinuousRunTests()
        fixture.setUp()
        self.assertTrue(batch.MODULE.audit_run(fixture.data)["ledger_complete"])
        fixture.data["page_detail_revision"] = "r2"
        with self.assertRaisesRegex(ValueError, "STALE_AUTHORIZATION: page_detail_revision") as error:
            batch.MODULE.audit_run(fixture.data)
        self.log.append(dict(approved="r1", current="r2", error=str(error.exception)))

    def replay(self, case, good, bad):
        events = good.split()
        variants = [bad.split(), events[:-1], events + ["auto_approve"], events[::-1]]
        self.log.append(dict(synthetic=events, negative=variants, live="NOT_RUN"))
        self.assertTrue(score(case, events))
        for altered in variants:
            self.assertFalse(score(case, altered), altered)

    def test_M1_visual(self):
        self.replay("M1", "source language idioms reading4 save VP1",
                    "source HOLD1 language idioms reading4 save VP1")

    def test_M2_detailed(self):
        self.replay("M2", "source structure characters recognition vocabulary idioms language gaps HOLD1",
                    "source style pages HOLD1")

    def test_M3_source(self):
        self.replay("M3", "requirements coverage_diff targeted_read patch_with_source teacher_approval merge_new_version worksheet",
                    "requirements coverage_diff invent_source worksheet")


def main():
    versions = {key: subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"],
                                             text=True).strip() for key, path in [("os", OS), ("teaching", TEACH)]}
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Lab)
    failed = 0
    for test in suite:
        result = unittest.TestResult()
        test.log = []
        start = time.monotonic()
        test.run(result)
        status = "ERROR" if result.errors else "FAIL" if result.failures else "NOT_RUN" if result.skipped else "PASS"
        failed += status != "PASS"
        print(json.dumps(dict(case=test._testMethodName[5:], status=status, versions=versions,
                              runner=digest(Path(__file__)), python=sys.version.split()[0],
                              seconds=round(time.monotonic()-start, 4), human_seconds=None,
                              evidence=test.log, failures=[str(t)+": "+msg.splitlines()[-1]
                                                          for t, msg in result.failures + result.errors]),
                         ensure_ascii=False))
        for t, msg in result.errors + result.failures:
            print(t, msg, file=sys.stderr)
    return 1 if failed or suite.countTestCases() != 12 else 0


if __name__ == "__main__":
    sys.exit(main())
