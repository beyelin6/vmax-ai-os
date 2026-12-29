"""Verify Phase 3.1 from files fetched into bare Git repos. No checkout or installation."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

BRANCH='dev/reliability-2027'
DOC='docs/reliability-2027/'
LAB=DOC+'phase3.1/'
BENCH='benchmarks/reliability/'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args])


def verify(root):
    repos={}
    for name,repo in [('os','vmax-ai-os'),('teaching','vmax-teaching-skills')]:
        d=root/name
        d.mkdir()
        git(d,'init','--bare','-q')
        git(d,'fetch','-q','--depth=8',f'https://github.com/beyelin6/{repo}.git','refs/heads/'+BRANCH)
        print(name,git(d,'rev-parse','FETCH_HEAD').decode().strip())
        repos[name]=d

    def blob(path,repo='os',commit='FETCH_HEAD'):
        return git(repos[repo],'show',commit+':'+path)

    files=git(repos['os'],'ls-tree','-r','--name-only','FETCH_HEAD','--',DOC).decode().splitlines()
    docs={}
    for path in files:
        if path.endswith(('.txt','.log','.json','.jsonl','.md','.py')):
            raw=blob(path)
            assert raw and not raw.startswith(b'\xef\xbb\xbf') and b'\0' not in raw,path
            text=raw.decode('utf8')
            if path.endswith('.jsonl'):
                assert all(isinstance(json.loads(x),dict) for x in text.splitlines()),path
            elif path.endswith('.json'):
                json.loads(text)
            docs[path]=raw
    print('UTF-8 files',len(docs),'JSONL',sum(k.endswith('.jsonl') for k in docs))
    assert LAB+'README.md' in docs
    manifest=json.loads(docs[LAB+'manifest.json'])
    assert manifest['before']==manifest['after']
    versions={k:v['sha'] for k,v in manifest['before'].items()}
    for k,v in manifest['before'].items():
        assert not v['porcelain'] and v['branch']==BRANCH
        git(repos[k],'merge-base','--is-ancestor',v['sha'],'FETCH_HEAD')
    assert digest(blob(BENCH+'capture31.py'))==manifest['collector']
    expected={'teaching':87,'structure':0,'sync':9,'core':0,'antigravity':7,
              'phase3':8,'routing':7,'phase31':7,'v1':12,'v11':16}
    assert {r['label'] for r in manifest['runs']}==set(expected)
    for r in manifest['runs']:
        label=r['label']
        assert r['exit']==0,label
        for script,sha in r['scripts'].items():
            assert digest(blob(script,r['repo'],versions[r['repo']]))==sha,script
            assert digest(blob(script,r['repo']))==sha,script
        logs={}
        for stream,info in r['streams'].items():
            data=docs[LAB+info['file']] if info['file'] else b''
            assert len(data)==info['bytes'] and digest(data)==info['sha256'],label
            logs[stream]=data.decode('utf8')
        if label in ['v1','v11']:
            rows=[json.loads(l) for l in logs['stdout'].splitlines()]
            assert not logs['stderr']
            assert len(rows)==len({row['case'] for row in rows})==expected[label]
            for row in rows:
                assert row['versions']==versions and row['status']=='PASS'
                assert row['runner']==r['scripts'][r['argv'][1]]
                if label=='v11':
                    assert row['base_runner']==r['scripts'][BENCH+'benchmark.py']
        elif label=='core':
            assert '1.9.2 OK' in logs['stdout']
        elif label=='structure':
            assert 'Repository validation passed' in logs['stdout']
        else:
            assert f"Ran {expected[label]} tests" in logs['stderr'] and logs['stderr'].rstrip().endswith('OK')
        print(label,'verified')
    old=json.loads(docs[LAB+'original.json'])
    raw=docs[LAB+'original.stdout.jsonl']
    assert old['exit']==0 and old['before']==old['after'] and old['stdout_sha256']==digest(raw)
    assert digest(docs[LAB+'original/benchmark.py'])==old['runner']
    old_rows=[json.loads(l) for l in raw.splitlines()]
    assert len(old_rows)==12 and all(x['status']=='PASS' and x['runner']==old['runner'] and x['versions']==versions for x in old_rows)
    convert=json.loads(docs[LAB+'conversion.json'])
    for rec in convert['records']:
        path=DOC+'phase3/'+rec['file']
        assert digest(docs[path])==rec['utf8_sha256']
        assert digest(blob(path,'os',convert['original_commit']))==rec['original_sha256']
    examples=[json.loads(l) for l in docs[LAB+'receipts.jsonl'].splitlines()]
    assert len(examples)==5 and all(x['runner']==digest(docs[LAB+'receipts.py']) and x['os_sha']==versions['os'] for x in examples)
    assert [x['output']['exit'] for x in examples]==[0,4,7,0,1]
    print('original runner, results, receipts and conversions verified')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions must be enabled')
    with tempfile.TemporaryDirectory() as d:
        verify(Path(d))
