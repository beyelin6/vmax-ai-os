"""Read-only probes, with writes confined to a synthetic temporary project."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from jsonschema import Draft202012Validator

root = Path(__file__).resolve().parents[3]
teach = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(teach / "tests")]
from support import inventory
import test_presentation_contracts as contract


def emit(label, **data):
    print(json.dumps(dict(label=label, **data), ensure_ascii=False))


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    skills = base / "skills"

    def cli(action, query, *args):
        run = subprocess.run([sys.executable, "vmax.py", action, tmp, query, "--skills-dir",
                              str(skills), *args], cwd=root, capture_output=True,
                             timeout=30, encoding="utf8")
        emit(action, query=query, exit=run.returncode,
             output=(run.stdout + run.stderr).strip().replace(tmp, "<tmp>"))

    for folder in [root / "skills", teach / "skills", teach / "chatgpt-work"]:
        for src in sorted(folder.glob("*/SKILL.md")):
            name = re.search(r"^name: *([a-z0-9-]+) *$", src.read_text(encoding="utf-8-sig"), re.M)[1]
            target = skills / name
            target.mkdir(parents=True)
            shutil.copyfile(src, target / src.name)
    emit("inventory", count=len(list(inventory(skills))))
    for query in ["只檢查簡報", "只審查簡報", "檢查國語簡報，不要製作", "請美化親師手冊",
                  "請用 vmax-education-document-design 美化親師手冊", "接續上次國語簡報"]:
        cli("route", query)
    cli("plan", "T0｜只檢查國語簡報")
    cli("plan", "T3｜檢查國語簡報，請製作修正版")
    cli("plan", "T1｜檢查國語簡報，不要製作")
    cli("plan", "T2｜只檢查簡報", "--apply")
    for i in (1, 2):
        cli("done", f"T2｜{i}｜不存在.pdf", "--apply")
    cli("resume", "T2")
    (skills / "vmax-teaching-skills-chatgpt-work").rename(base / "offline")
    cli("route", "接續上次國語簡報")

    schema = Draft202012Validator(json.loads((teach / "schemas/portable-checkpoint.schema.json").read_text(encoding="utf8")))
    cp = dict(lesson_id="L", revision="r2", previous_revision="r1", backend="HANDOFF",
              status="VERIFIED", state=dict(current_stage="A", next_allowed_stage=["B"]),
              approval_scope=[dict(artifact_ref="A.png", revision="r1", teacher_event_ref="t")],
              artifacts=[dict(ref="A.png", revision="r2", sha256="a"*64)])
    emit("handoff", no_readback=schema.is_valid(cp),
         with_readback_stale_asset=schema.is_valid(dict(cp, readback_evidence="read:r2")),
         asset_exists=(base / "A.png").exists())

    fixture = contract.PresentationContracts()
    fixture.setUp()
    request = fixture.request
    asset = base / "fixture.png"
    asset.write_bytes(b"synthetic receipt fixture")
    receipt = dict(request_id=request["request_id"], request_sha256=contract.request_digest(request),
                   asset_path=asset.name, asset_sha256=hashlib.sha256(asset.read_bytes()).hexdigest(),
                   review_ref="review.md", checks={k: True for k in contract.COMMON_CHECKS | contract.IDIOM_CHECKS})
    for label, data in [("review_ref_only", receipt), ("empty_review", dict(receipt, review_ref=""))]:
        emit(label, review_exists=(base / "review.md").exists(),
             errors=contract.validate_result(request, data, base))
    asset.write_bytes(b"changed")
    emit("asset_changed", errors=contract.validate_result(request, receipt, base))
