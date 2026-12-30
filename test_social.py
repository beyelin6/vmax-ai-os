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
    ('國小社會簡報', [entry]),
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
