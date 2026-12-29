"""Capture clean-checkout acceptance evidence to a new directory outside both repos."""
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import time

OS=Path(__file__).resolve().parents[2]
TEACH=Path(os.environ.get('VMAX_TEACHING_ROOT',OS.parent/'lab27-skills')).resolve()
OUT=Path(sys.argv[1]).resolve()
if any(OUT.is_relative_to(r) for r in (OS,TEACH)):
    raise SystemExit('Use an external evidence directory')
OUT.mkdir(parents=True,exist_ok=False)
env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',VMAX_PLATFORM='auto',VMAX_TEACHING_ROOT=str(TEACH))
jobs=[
 ('teaching',TEACH,['-m','unittest','discover','-s','tests','-p','test_*.py','-v']),
 ('structure',TEACH,['scripts/validate_repository.py']),
 ('sync',TEACH,['tests/sync_isolated.py']),
 ('core',OS,['test.py']),
 ('antigravity',OS,['docs/reliability-2027/antigravity/test_regression_2027.py','-v']),
 ('phase3',OS,['docs/reliability-2027/phase3/test_phase3_reliability.py','-v']),
 ('routing',OS,['benchmarks/reliability/test_phase3.py']),
 ('phase31',OS,['benchmarks/reliability/test_phase31.py']),
 ('phase31_parallel',OS,['docs/reliability-2027/phase3.1/test_phase3_1_reliability.py','-v']),
 ('v11_parallel',OS,['benchmarks/reliability/benchmark_v1_1.py']),
 ('v12',OS,['benchmarks/reliability/benchmark_1_2.py']),
 ('v1',OS,['benchmarks/reliability/benchmark.py']),
 ('v11',OS,['benchmarks/reliability/benchmark_1_1.py'])]

def command(*args):
    return sp.check_output(args,encoding='utf8').strip()

def snapshot():
    return {name:dict(sha=command('git','-C',str(root),'rev-parse','HEAD'),
                      branch=command('git','-C',str(root),'branch','--show-current'),
                      porcelain=command('git','-C',str(root),'status','--porcelain'))
            for name,root in [('os',OS),('teaching',TEACH)]}

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def save():
    (OUT/'manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')

meta=dict(platform=platform.platform(),machine=platform.machine(),python=sys.version,git=command('git','--version'),
          pwsh=command('pwsh','-NoProfile','-Command','$PSVersionTable.PSVersion.ToString()'),
          dependencies={k:version(k) for k in ['jsonschema','referencing','fonttools','Pillow','PyYAML','pypdf','python-pptx']},
          collector=digest(Path(__file__)),before=snapshot(),runs=[])
if any(x['porcelain'] for x in meta['before'].values()):
    raise SystemExit('Use clean checkouts')
save()
def execute(job):
    label,root,args=job
    paths=sorted((root/'tests').glob('test_*.py')) if label=='teaching' else [root/args[0]]
    if label in ('v11','v11_parallel'):
        paths.append(root/'benchmarks/reliability/benchmark.py')
    scripts={p.relative_to(root).as_posix():digest(p) for p in paths}
    started=time.time()
    result=sp.run([sys.executable,*args],env=env,cwd=root,capture_output=True,timeout=600)
    files={}
    for stream,raw in [('stdout',result.stdout),('stderr',result.stderr)]:
        suffix='jsonl' if stream=='stdout' and label in ('v1','v11','v11_parallel','v12') else 'txt'
        name=f'{label}.{stream}.{suffix}'
        text=raw.decode('utf-8-sig').replace('\r\n','\n')
        if suffix=='jsonl':
            for line in text.splitlines():
                json.loads(line)
        if text:
            (OUT/name).write_bytes(text.encode('utf8'))
        files[stream]=dict(file=name if text else None,bytes=len(text.encode('utf8')),
                           sha256=hashlib.sha256(text.encode('utf8')).hexdigest())
    return dict(label=label,repo='os' if root==OS else 'teaching',
                             argv=['python',*args],scripts=scripts,exit=result.returncode,
                             started_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(started)),
                             seconds=round(time.time()-started,3),streams=files)

from concurrent.futures import ThreadPoolExecutor,as_completed
with ThreadPoolExecutor(max_workers=2) as pool:
    for future in as_completed([pool.submit(execute,j) for j in jobs]):
        record=future.result()
        meta['runs'].append(record)
        save()
        print(record['label'],record['exit'],flush=True)
meta['after']=snapshot()
save()
sys.exit(int(meta['after']!=meta['before'] or any(r['exit'] for r in meta['runs'])))
