"""Record CLI examples in a disposable project. No live skill installation."""
from pathlib import Path
import hashlib,json,sys,subprocess,tempfile,os

def sha(b):
    return hashlib.sha256(b).hexdigest()

with tempfile.TemporaryDirectory() as tmp:
    def cli(*args):
        r=subprocess.run([sys.executable,'vmax.py',args[0],tmp,*args[1:]],capture_output=True,
                         encoding='utf8',env=dict(os.environ,VMAX_PLATFORM='auto',PYTHONUTF8='1'))
        if r.stderr:
            print(r.stderr,file=sys.stderr)
        return r
    if cli('install').returncode:
        raise RuntimeError('install failed')
    path=Path(tmp)/'.agents/skills/vmax-review/SKILL.md'
    original=path.read_bytes()
    script_sha=sha(Path(__file__).read_bytes())
    for label,raw,expected in [('bundled',original,0),
        ('old',Path('baseline/vmax-review/v1.txt').read_bytes(),4),
        ('unknown',original+b'\n# custom\n',7),
        ('approved',original+b'\n# custom\n',0),
        ('malformed',b'invalid',1)]:
        path.write_bytes(raw)
        flags=['--allow-custom','vmax-review='+sha(raw)] if label=='approved' else []
        result=cli('route','只檢查簡報','--json',*flags)
        payload=json.loads(result.stdout)
        assert result.returncode==expected==payload['exit']
        assert path.read_bytes()==raw and not payload['verification']['vmax-review']['executed']
        print(json.dumps(dict(case=label,runner=script_sha,command=['route','<tmp>','只檢查簡報','--json',*flags],
                              os_sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                              output=payload),ensure_ascii=False))
