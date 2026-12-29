import re

TOOL_VERSION='1.9.2'
LOCK_VERSION='1.9.2'
ROUTER_VERSION='1.9.2'
import os
import errno
import tempfile
import time
from contextlib import contextmanager
from datetime import date
from pathlib import Path

# Patterns are deliberately limited to common formats. Never echo a matched record.
BLOCKED = re.compile(
    r'(?<![a-z0-9])[a-z][12]\d{8}(?!\d)|'
    r'(?<![a-z0-9])(?:sk-|gh[pousr]_|github_pat_|AIza|AKIA|xox[baprs]-)[a-z0-9_-]{12,}|'
    r'(?:api[_ -]?key|access[_ -]?token|bearer|金鑰)\s*[:=：]?\s*["\x27]?[a-z0-9._/-]{8,}', re.I)
CONTACT = re.compile(
    r'[\w.+-]{1,128}@[\w.-]+\.[a-z]{2,}|(?<!\d)(?:0|\+?886[ -]?)9(?:[ -]?\d){8}(?!\d)', re.I)
STUDENT = re.compile(r'學\s*號|學\s*生\s*(?:姓\s*名|名\s*字|代\s*號|編\s*號|ID|[：:=])|姓\s*名\s*[：:=]|座號|[一二三四五六七八九十0-9]+年[一二三四五六七八九十甲乙丙丁0-9]+班|班級\s*[：:]',re.I)

def safe_key(key):
    return '[已遮罩]' if BLOCKED.search(key) or CONTACT.search(key) else key

def preview(text, args):
    if BLOCKED.search(text):
        if args.apply:
            raise SystemExit('疑似身分證字號或金鑰，已阻止寫入。請先移除或遮罩。')
        return '[已遮罩，疑似身分證字號或金鑰，不可寫入]'
    if STUDENT.search(text):
        if args.apply:
            raise SystemExit('疑似學生資料，已阻止寫入。請先去識別化。')
        return '[已遮罩，疑似學生資料，不可寫入]'
    if CONTACT.search(text):
        if args.apply and not args.confirm_contact:
            raise SystemExit('疑似電話或 Email，請去識別化。確需明文保存請加 --confirm-contact。')
        return '[已遮罩，含聯絡資訊，明文保存需 --confirm-contact]'
    return text

def display(text,args):
    if not args.reveal and (BLOCKED.search(text) or STUDENT.search(text) or CONTACT.search(text)):
        return '[已遮罩，含敏感資訊]'
    return text

def append_text(path,text):
    original = path.read_bytes() if path.exists() else b''
    prefix = b'\n' if original and not original.endswith(b'\n') else b''
    replace_bytes(path,original+prefix+text.encode('utf8'))

@contextmanager
def memory_access(root,args):
    notes = root/'vmax-notes'
    writes = {'learn','add','receive','sync','flow','retro','use','plan','done','interview'}
    if args.action not in ('install','check','health','restore'):
        check_output(notes,root)
    if not ((args.apply and args.action in writes) or args.action=='index'):
        yield
        return
    notes.mkdir(exist_ok=True)
    with write_guard(notes,8):
        marker = notes/'.write.lock'
        check_output(marker,root)
        try:
            with marker.open('x',encoding='ascii') as out:
                out.write(f'VMAX-{LOCK_VERSION} {os.getpid()}\n')
        except FileExistsError:
            raise SystemExit('有殘留或舊版鎖檔，請先執行 unlock 檢查')
        try:
            yield
        finally:
            marker.unlink(missing_ok=True)

@contextmanager
def write_guard(notes,timeout):
    # The OS releases this byte lock even after a forced termination.
    path = notes/'.write.guard'
    check_output(path,notes.parent)
    deadline = time.monotonic()+timeout
    with path.open('a+b') as handle:
        if os.fstat(handle.fileno()).st_nlink!=1:
            raise SystemExit('拒絕使用硬連結鎖檔')
        handle.seek(0)
        while True:
            try:
                if os.name=='nt':
                    import msvcrt
                    msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    import fcntl
                    fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES,errno.EAGAIN,errno.EDEADLK):
                    raise
                if time.monotonic()>=deadline:
                    raise SystemExit('記憶目錄使用中，請稍後再試')
                time.sleep(0.05)
        yield

def unlock(root,args):
    notes = root/'vmax-notes'
    marker = notes/'.write.lock'
    check_output(marker,root)
    if not marker.exists():
        print('沒有殘留鎖檔')
        return
    if not (notes/'.write.guard').is_file():
        raise SystemExit('無法驗證舊版鎖檔，請人工核對，未移除')
    with write_guard(notes,0):
        if not marker.exists():
            print('沒有殘留鎖檔')
            return
        if (not marker.is_file() or marker.stat().st_nlink!=1 or marker.stat().st_size>64
                or not re.fullmatch(rb'VMAX-1\.9\.2 [0-9]+\r?\n',marker.read_bytes())):
            raise SystemExit('無法驗證舊版或未知鎖檔，未移除')
        if args.apply:
            marker.unlink()
            print('已移除殘留鎖檔')
        else:
            print('確認殘留鎖檔，加 --apply 復原')

def same_text(a,b):
    return a.replace(b'\r\n',b'\n') == b.replace(b'\r\n',b'\n')

def replace_bytes(path,data):
    tmp = tempfile.NamedTemporaryFile(dir=path.parent,delete=False)
    try:
        with tmp:
            tmp.write(data)
        Path(tmp.name).replace(path)
    except BaseException:
        Path(tmp.name).unlink(missing_ok=True)
        raise

def check_output(path,root=None):
    for part in (path,*path.parents):
        if part==root:
            break
        if part.is_symlink() or getattr(part,'is_junction',lambda: False)():
            raise SystemExit('輸出路徑不可經過連結')

def open_output(filename,root=None):
    path=Path(filename).absolute()
    check_output(path,root if '..' not in path.parts else None)
    path.parent.mkdir(parents=True,exist_ok=True)
    return path.open('x',encoding='utf8')

def health(target,source,strict=False):
    seen={}
    issues=0
    if not target.is_dir():
        raise SystemExit('找不到技能目錄')
    for folder in sorted(target.iterdir()):
        f=folder/'SKILL.md'
        if folder.is_symlink() or f.is_symlink():
            print('跳過連結',folder)
            continue
        if not folder.is_dir():
            continue
        if not f.is_file():
            print('缺件',f)
            issues+=1
            continue
        text=f.read_text(encoding='utf-8-sig',errors='replace')
        header=text.split('---',2)
        fields=dict(re.findall(r'^(name|description):[ \t]*(.+)$',header[1],re.M)) if len(header)==3 and not header[0].strip() else {}
        for key in ('name','description'):
            v=fields.get(key,'').strip()
            if not v:
                print('缺欄',key,f)
                issues+=1
                continue
            if key=='name' and v!=folder.name:
                print('名稱不符',folder,v)
                issues+=1
            if (key,v) in seen:
                print('重複',key,seen[key,v],folder)
                issues+=1
            seen[key,v]=folder
        src_skill=source/folder.name/'SKILL.md' if source else None
        if src_skill and src_skill.is_file():
            actual=f.read_bytes().replace(b'\r\n',b'\n')
            expected=src_skill.read_bytes().replace(b'\r\n',b'\n')
            if actual!=expected:
                bdir=source.parent/'baseline'/folder.name
                baselines=list(bdir.glob('*.txt')) if bdir.is_dir() else []
                if any(actual==b.read_bytes().replace(b'\r\n',b'\n') for b in baselines):
                    print('版本不符',folder.name)
                    issues+=1
                else:
                    print('合法客製',folder.name)
        else:
            print('版本未知',folder.name)
        print('已掃描',folder.name)
    if strict and issues:
        raise SystemExit(1)

def parse(line):
    cols=line.split('｜')
    if len(cols)!=7 or any(not v.strip() for v in cols) or not re.fullmatch('[A-Za-z0-9_-]+',cols[0]):
        raise ValueError
    key,kind,scope,end=cols[:4]
    if kind=='短期':
        if date.fromisoformat(end).isoformat()!=end:
            raise ValueError
    elif kind not in ('永久','專案','歷史','錯誤') or end!='-':
        raise ValueError
    return key,end=='-' or end>=date.today().isoformat()

def read(path):
    data={}
    for i,line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1):
        if not line.strip():
            continue
        try:
            key,active=parse(line)
        except ValueError:
            raise SystemExit(f'{path} 第 {i} 行格式錯誤，需七欄，欄內不可含全形 ｜')
        if key in data and data[key][0]!=line:
            raise SystemExit('代號衝突 '+safe_key(key))
        data[key]=(line,active)
    return data

def ledger(root,args):
    file=root/'vmax-notes'/'ledger.md'
    if file.is_symlink() or file.parent.is_symlink():
        raise SystemExit('跳過連結')
    local=read(file) if file.exists() else {}
    if args.action=='export':
        keys=list(dict.fromkeys(args.keyword.split(',')))
        if any(k not in local or not local[k][1] for k in keys):
            raise SystemExit('請指定存在且未過期的代號')
        if any(display(local[k][0],args)!=local[k][0] for k in keys):
            raise SystemExit('交接資料含敏感資訊，請先去識別化。確需原文時加 --reveal')
        with open_output(args.output,root) as out:
            for k in keys:
                print(local[k][0],file=out)
        return
    if args.action=='list':
        for line,active in local.values():
            if active and args.keyword in line:
                print(display(line,args))
        return
    if args.action=='receive':
        rows=read(Path(args.keyword))
    else:
        try:
            if args.keyword.splitlines()!=[args.keyword]:
                raise ValueError
            key,active=parse(args.keyword)
        except ValueError:
            raise SystemExit('請檢查七欄格式，欄內不可含全形 ｜ 或換行')
        rows={key:(args.keyword,active)}
    pending=[]
    for k,(line,active) in rows.items():
        if k in local and local[k][0]!=line:
            raise SystemExit('代號衝突，整批取消 '+safe_key(k))
        if k in local or not active:
            print('略過重複或過期',safe_key(k))
            continue
        pending.append(line)
        print('新增候選',preview(line,args))
    if pending and args.apply:
        file.parent.mkdir(exist_ok=True)
        append_text(file,'\n'.join(pending)+'\n')
        print('寫入後總筆數',len(read(file)))
