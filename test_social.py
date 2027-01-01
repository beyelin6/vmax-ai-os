"""Run with python test_social.py [teaching repository]."""
import sys
from pathlib import Path
from routing import select
from support import inventory

root = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'teaching'
skills = {n:(d,b) for n,d,b in inventory(root/"skills")}
entry = 'vmax-social-teaching'
assert entry in skills
for query, expected in [
    ('國小社會簡報', [entry,'vmax-social-slides']),
    ('社會科學習單', [entry]),
    ('社會科複習歌', [entry]),
    ('只檢查社會科簡報', ['vmax-review']),
    ('國語簡報', ['vmax-teaching-skills']),
]:
    names = select(query,'quick',skills,'generic')[1]
    assert names == expected, (query,names)
    print(query, names)
for old in [{}, {entry: ('legacy','old')}]:
    assert select('社會簡報','quick',old)[1] == ['vmax-social-slides']
print('RC1 fallback OK')

from routing import social_plan, context_only
for query, expected in [
    ('社會課本開始','new'), ('社會科已核准逐頁稿轉圖','approved-plan'),
    ('社會科未核准 PPT 授權直接轉圖','PPT-source'), ('繼續社會科','resume'),
    ('社會科只修第3頁','repair'), ('只檢查社會科簡報','audit')]:
    plan = social_plan(query,skills)
    assert plan['intent'] == expected and not plan['approval_granted'], plan
    print(query,plan['intent'])
assert context_only('確認')
assert social_plan('社會科只修第3頁',skills)['requested_pages'] == ['3']
deps = social_plan('社會科知識庫、簡報、學習單、MV',skills)['dependencies']
assert set(deps) == {'knowledge','slides','worksheet','mv'}
assert 'PENDING_SOURCE' in deps['mv']

import subprocess
import json


import os
os.environ["VMAX_TEACHING_ROOT"] = str(root.resolve())
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
# Accept independently supplied release pins only, even in the positive fixture.
assert os.environ.get("VMAX_SOCIAL_TEACHING_SHA") == "2f045474d9a3eaf98c18f997627ac1168269b18b"
assert os.environ.get("VMAX_SOCIAL_OS_SHA") == subprocess.check_output(
    ["git","-C",str(Path(__file__).resolve().parent),"rev-parse","HEAD"],text=True).strip()
import tempfile
import shutil

sandbox = tempfile.TemporaryDirectory()
base = Path(sandbox.name)
for folder in (root/"skills", Path(__file__).resolve().parent/"skills"):
    shutil.copytree(folder,base/"skills",dirs_exist_ok=True)
shutil.copytree(root/"core",base/"core")


def cli(query, *args, pins=None):
    cmd = [sys.executable, str(Path(__file__).with_name("vmax.py")), "route",
           str(base), query, "--skills-dir", str(base/"skills"), "--json", *args]
    run = subprocess.run(cmd, capture_output=True, encoding="utf8", env={**os.environ, **(pins or {})})
    assert not run.stderr, run.stderr
    data = json.loads(run.stdout)
    assert data["exit"] == run.returncode
    print(query, run.returncode, data["status"])
    return data


assert cli("確認")["exit"] == 8
assert cli("社會科簡報","--require-version",entry+"=wrong")["exit"] == 4
assert cli("社會科已核准逐頁稿轉圖")["external_dependencies"] == []
assert cli("社會科知識庫與簡報、MV")["missing"] == ["edu-song-mv-studio"]
assert cli("只檢查社會科簡報，不要製作學習單")["skills"] == ["vmax-review"]
assert "mv" not in cli("製作社會科簡報，不要製作歌曲")["social"]["dependencies"]
from routing import NoAuthorization

for query, products in [
    ("家鄉好味道只做歌詞，不做歌曲、MV", {"lyrics"}),
    ("四下第二單元只做複習歌，不用 MV", {"song"}),
    ("第六冊第3單元只做 MV，不要歌曲", {"mv"}),
    ("三年級上學期第一單元，只做學習單，不用簡報", {"worksheet"}),
    ("家鄉的產業，學習單和簡報，只做歌詞", {"lyrics"}),
    ("社會科只做歌曲，不要歌詞、MV", {"song"}),
    ("社會科不要簡報、學習單，只做知識庫", {"knowledge"}),
    ("社會科只做複習歌歌詞，不要歌曲影片", {"lyrics"}),
    ("家鄉好味道只做複習歌，MV 先不用", {"song"}),
    ("社會科只做歌詞，沒有要做MV", {"lyrics"}),
    ("社會科歌詞、歌曲與 MV", {"lyrics","song","mv"}),
]:
    plan = social_plan(query,skills)
    assert set(plan["dependencies"]) == products, (query,plan)
    actions = select(query,"quick",skills)[1]
    assert ("edu-song-mv-studio" in actions) == ("mv" in products), actions
    print(query,sorted(products))
for q in ("國語四下第二單元", "國語家鄉好味道", "四上第三課國語簡報", "數學三上第一單元", "自然四下第二單元", "自然第三單元簡報", "自然科學習單"):
    assert social_plan(q,skills) is None
assert social_plan("社會科自然環境四下第二單元",skills)["subject"] == "social"
for query in ("社會科先修P3、P4，保留P4", "社會科修P03至P05並保留P04",
              "社會科修第3頁、第4頁，請保留第4頁", "社會科保留P4，修P3、P4"):
    result = social_plan(query,skills)
    assert result["requested_pages"] == (["3", "5"] if "P05" in query else ["3"]), result
for page in ("P3","P03","第3頁","p03"):
    assert social_plan("家鄉好味道只修"+page,skills)["requested_pages"]==["3"]
for text in ("已核准P01-P10，請局修P03", "只修P3，不動P4",
             "只修P03，P04保持原樣", "只改第3頁，保留P2", "只修P03，其他P04不更動"):
    assert social_plan("社會科"+text,skills)["requested_pages"] == ["3"], text
    print(text, "P3 only")
assert social_plan("社會只修P03至P5，不修P4",skills)["requested_pages"]==["3","5"]
for q in ("社會科先修P3、P4，保留P3、P4", "社會科修P03並保留第3頁", "社會科不要做簡報","社會科只修P03，不修第3頁","社會科只修P0","社會科只修"):
    try:
        select(q,"quick",skills)
        raise AssertionError(q)
    except NoAuthorization:
        pass

assert cli("家鄉好味道只做複習歌")["status"]=="OK"
for var in ("VMAX_SOCIAL_OS_SHA","VMAX_SOCIAL_TEACHING_SHA","VMAX_SOCIAL_OS_TREE","VMAX_SOCIAL_TEACHING_TREE"):
    for value,code in [("",7),("0"*40,4)]:
        assert cli("家鄉好味道只做歌詞",pins={var:value})["exit"]==code
for path in (base/"skills/vmax-image-renderer/SKILL.md",base/"core/governance/social-studies-workflow.md",base/"skills"/entry/"SKILL.md"):
    original = path.read_bytes()
    path.write_bytes(original+b"changed")
    assert cli("社會科學習單")["exit"] == 4
    path.write_bytes(original)
module=base/"skills"/entry/"SKILL.md"
original=module.read_bytes()
for version,code in [(b"",7),(b"version: 2027.2.9",4)]:
    module.write_bytes(original.replace(b"version: 2027.3.1",version))
    assert cli("社會科學習單")["exit"] == code
module.write_bytes(original)

sys.path.insert(0,str(Path(__file__).resolve().parent/"benchmarks/reliability"))
from benchmark_1_2 import Lab
lab=Lab()
lab.root,lab.log=base,[]
cp=lab.checkpoint()
cp["subject"]="social"
lab.write("cp.json",cp)
args=("--checkpoint","cp.json")
assert cli("自然四下第二單元只修P02",*args)["status"]=="BLOCKED"
assert cli("只修P01、P02，保留P01",*args)["requested_page_ids"]==["P2"]
result=cli("只修P02",*args)
assert result["requested_page_ids"]==["P2"] and result["verified"]==["P2"]
assert cli("只修P03",*args)["status"]=="BLOCKED"
assert cli("確認",*args)["status"]=="CONFIRMATION_SCOPE_REQUIRED"
assert cli("繼續",*args)["social"]["subject"]=="social"
cp["subject"]="國語"
lab.write("cp.json",cp)
assert cli("只修P02",*args)["status"]=="BLOCKED"
cp["subject"]="社會科"
cp["status"]="PENDING_SYNC"
lab.write("cp.json",cp)
assert cli("只修P02",*args)["status"]=="BLOCKED"
# P409: new page identifiers in the same isolated RC1 fixture.
cp["status"]="VERIFIED"
ids=["P3","P4"]
run=cp["continuous_run"]
cp["page_ids"]=cp["export_page_ids"]=run["authorized_page_ids"]=ids
approval=json.loads((base/"approval.json").read_bytes())
approval["authorized_page_ids"]=ids
lab.write("approval.json",approval)
for old,new in zip(["P1","P2"],ids):
    page=run["pages"].pop(old)
    run["pages"][new]=page
    qa=json.loads((base/page["qa_ref"]).read_bytes())
    qa["output_id"]=new
    lab.write(page["qa_ref"],qa)
lab.write("cp.json",cp)
result=cli("先修P3、P4，保留P4",*args)
assert result["requested_page_ids"]==["P3"] and result["verified"]==["P3"], result
print("P409",json.dumps(result,ensure_ascii=False))
assert cli("修P3、P4，保留P3、P4",*args)["status"]=="BLOCKED"
sandbox.cleanup()
print("Phase 4 social PASS")
