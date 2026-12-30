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
    ('社會科複習歌', [entry,'edu-song-mv-studio']),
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


import tempfile
import shutil

sandbox = tempfile.TemporaryDirectory()
base = Path(sandbox.name)
for folder in (root/"skills", Path(__file__).resolve().parent/"skills"):
    shutil.copytree(folder,base/"skills",dirs_exist_ok=True)
shutil.copytree(root/"core/governance",base/"core/governance")


def cli(query, *args):
    cmd = [sys.executable, str(Path(__file__).with_name("vmax.py")), "route",
           str(base), query, "--skills-dir", str(base/"skills"), "--json", *args]
    run = subprocess.run(cmd, capture_output=True, encoding="utf8")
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
sandbox.cleanup()
