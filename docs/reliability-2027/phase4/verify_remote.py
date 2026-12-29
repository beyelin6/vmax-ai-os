"""Fetch both branch heads into fresh bare repositories and audit Phase 4 evidence."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

branch = 'dev/reliability-2027'
prefix = 'docs/reliability-2027/phase4/'
repos = {'os':'vmax-ai-os', 'teaching':'vmax-teaching-skills'}


def git(repo, *args):
    return subprocess.check_output(['git', '-C', repo, *args])


def check(value, name):
    if not value:
        raise ValueError(name)


def digest(data):
    return hashlib.sha256(data).hexdigest()


with tempfile.TemporaryDirectory() as tmp:
    roots = {}
    for key, repo in repos.items():
        path = Path(tmp)/key
        path.mkdir()
        roots[key] = path
        git(path, 'init', '--bare', '-q')
        git(path, 'fetch', '-q', '--depth=6', 'https://github.com/beyelin6/'+repo+'.git',
            'refs/heads/'+branch)
        print(repo, git(path,'rev-parse','FETCH_HEAD').decode().strip())
    os = roots['os']
    files = {}
    for name in git(os,'ls-tree','-r','--name-only','FETCH_HEAD',prefix).decode().splitlines():
        raw = git(os,'show','FETCH_HEAD:'+name)
        check(raw.decode('utf8').strip() and not raw.startswith(b'\xef\xbb\xbf'),name)
        files[name[len(prefix):]] = raw
        if name.endswith('.jsonl'):
            for line in raw.splitlines():
                check(isinstance(json.loads(line),dict),name)
        elif name.endswith('.json'):
            json.loads(raw)
    m = json.loads(files['run/manifest.json'])
    check(m['before']==m['after'] and len(m['runs'])==13,'snapshot')
    versions = {}
    for key, data in m['before'].items():
        check(data['branch']==branch and not data['porcelain'],key)
        versions[key] = data['sha']
        repo = roots[key]
        git(repo,'merge-base','--is-ancestor',data['sha'],'FETCH_HEAD')
        changes = git(repo,'diff','--name-only',data['sha'],'FETCH_HEAD').decode().splitlines()
        check(all(x.startswith(prefix) and key=='os' for x in changes),'code drift')
        check(data['sha'].encode() in files['README.md'],key)
    def script(key, name, expected):
        buf = git(roots[key],'show',versions[key]+':'+name)
        lf = buf.replace(b'\r\n',b'\n')
        check(expected in [digest(buf),digest(lf),digest(lf.replace(b'\n',b'\r\n'))],name)
    script('os','benchmarks/reliability/capture4.py',m['collector'])
    counts = {'v1':12,'v11':16,'v11_parallel':12,'v12':17}
    for job in m['runs']:
        label = job['label']
        check(job['exit']==0,label)
        for name, sha in job['scripts'].items():
            script(job['repo'],name,sha)
        for item in job['streams'].values():
            buf = files['run/'+item['file']] if item['file'] else b''
            check(len(buf)==item['bytes'] and digest(buf)==item['sha256'],label)
        if label in counts:
            rows = list(map(json.loads,files['run/'+label+'.stdout.jsonl'].splitlines()))
            check(len(rows)==len({r['case'] for r in rows})==counts.pop(label), label)
            for row in rows:
                check(row['status']=='PASS' and row['versions']==versions and
                      row['runner'] in job['scripts'].values(),row['case'])
    check(not counts,'missing suites')
    print('Verified',len(files),'files and',len(m['runs']),'runs')
