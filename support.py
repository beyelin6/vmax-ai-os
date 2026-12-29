import json,re,sqlite3,zipfile,tempfile
from datetime import datetime
from pathlib import Path
import core

def inventory(target, receipts=None, conflicts=None):
    for path in sorted(target.glob('*/SKILL.md')):
        if path.is_symlink() or path.parent.is_symlink() or not path.is_file():
            continue
        try:
            raw=path.read_bytes()
            text=raw.decode('utf-8-sig')
        except (OSError,UnicodeError):
            if conflicts is not None:
                conflicts[path.parent.name]='unreadable'
            continue
        text=text.replace('\r\n','\n')
        parts=text.split('---',2)
        if len(parts)!=3 or parts[0].strip():
            continue
        meta=dict(re.findall(r'^(name|description):[ \t]*(.+)$',parts[1],re.M))
        if (meta.get('name')==path.parent.name and meta.get('description','').strip()
                and len(re.findall('^name:',parts[1],re.M))==1):
            if receipts is not None:
                import hashlib
                version=re.search(r'^(?:版本：|version:)[ \t]*([^\n]+)',text,re.M)
                body=parts[2].strip().encode('utf8')
                receipts[path.parent.name]=dict(present=True,discovered=True,exists=True,
                    loaded=bool(body),executed=False,body_bytes=len(body),
                    body_sha256=hashlib.sha256(body).hexdigest() if body else None,
                    version=version[1].strip().strip('"\'') if version else None,
                    sha256=hashlib.sha256(raw).hexdigest(),execution=None,
                    normalized_sha256=hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest())
            yield path.parent.name,meta['description'],parts[2]
        elif conflicts is not None:
            conflicts[path.parent.name]=meta.get('name','invalid')

def snapshot(notes,a):
    if not a.output:
        raise SystemExit('請指定 --output 新檔或新目錄')
    dest=Path(a.output)
    core.check_output(dest.absolute(),notes.parent if '..' not in dest.parts else None)
    if a.action=='backup':
        if not notes.is_dir() or notes in dest.resolve().parents:
            raise SystemExit('請確認記憶目錄並將備份存到目錄外')
        files=[p for p in notes.rglob('*') if p.is_file() and p.suffix in ('.md','.json','.txt')]
        if not files or any(p.is_symlink() for p in notes.rglob('*')):
            raise SystemExit('沒有資料或含連結')
        dest.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
            for p in files:
                z.write(p,p.relative_to(notes).as_posix())
        with zipfile.ZipFile(dest) as z:
            if z.testzip():
                raise SystemExit('備份檢查失敗')
    else:
        with zipfile.ZipFile(a.keyword) as z:
            names=z.namelist()
            if not names or sum(x.file_size for x in z.infolist())>100_000_000:
                raise SystemExit('空檔或超過 100 MB')
            for n in names:
                if any(x in ('','.','..') for x in n.split('/')) or ':' in n or chr(92) in n or Path(n).suffix not in ('.md','.json','.txt'):
                    raise SystemExit('不支援的路徑')
            if z.testzip():
                raise SystemExit('損壞的備份')
            dest.mkdir(parents=True)
            for n in names:
                path=dest/n
                path.parent.mkdir(exist_ok=True,parents=True)
                with path.open('xb') as out:
                    out.write(z.read(n))
    print(dest)

def run(root,a,source):
    notes=root/'vmax-notes'
    if notes.is_symlink():
        raise SystemExit('不處理連結')
    if a.action in ('backup','recover'):
        return snapshot(notes,a)
    if a.action in ('interview','recall'):
        key,_,body=a.keyword.partition('｜')
        folder=notes/'interviews'
        if not re.fullmatch('[A-Za-z0-9_-]{1,60}',key) or folder.is_symlink():
            raise SystemExit('請確認訪談代號或目錄')
        file=folder/(key+'.md')
        core.check_output(file,root)
        if a.action=='recall':
            if not file.is_file():
                raise SystemExit('無此訪談')
            print(core.display(file.read_text(encoding='utf8'),a))
            return
        if not body.strip():
            raise SystemExit('請提供交接摘要')
        core.preview(key,a)
        print('本次摘要',core.preview(body,a))
        if a.apply:
            folder.mkdir(parents=True,exist_ok=True)
            core.append_text(file,'\n## '+datetime.now().isoformat(timespec='seconds')+'\n'+body+'\n')
            print('已追加',file)
        return
    target=a.skills_dir or root/'.agents/skills'
    receipts,conflicts={},{}
    skills={n:(d,b) for n,d,b in inventory(target,receipts if a.strict else None,conflicts)}
    if a.action=='route':
        import routing
        return routing.show(a,skills,receipts,conflicts,target,source)
    print('技能目錄',target,'可辨識',len(skills))
    if a.action=='discover':
        for n,(d,_) in skills.items():
            print(n,d)
        return
    print('SQLite',sqlite3.sqlite_version)
    for p in sorted(source.glob('*/SKILL.md')):
        n=p.parent.name
        if n not in skills:
            print('缺少或標頭不符',n)
        elif p.read_bytes()!=(target/n/'SKILL.md').read_bytes():
            print('版本有差異，請先 check',n)
    for n,(_,b) in skills.items():
        for dep in re.findall(r'Call the Skill tool with "([^"]+)"',b):
            if dep not in skills:
                print('缺少依賴',n,dep)
    ledger=notes/'ledger.md'
    if ledger.is_file() and not ledger.is_symlink():
        records=core.read(ledger)
        print('經驗總數',len(records))
        for k,(line,live) in records.items():
            r=line.split('｜')
            if live and r[1]=='錯誤':
                print('修正參考',core.display(' '.join([k,*r[4:]]),a))
    else:
        print('未讀到經驗簿')
    if target.is_dir():
        core.health(target,source)
