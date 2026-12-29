import sqlite3
import hashlib
from collections import defaultdict
from pathlib import Path
import core

def extract(records):
    for key,(line,live) in records.items():
        _,kind,scope,_,text,_,_=line.split('｜')
        if live and kind in ('永久','專案') and text.startswith('偏好:'):
            yield scope,text[3:],key

def conflicts(entries):
    seen=defaultdict(lambda:defaultdict(list))
    for scope,pair,source in entries:
        key,sep,value=pair.partition('=')
        if not sep or not key.strip() or not value.strip():
            raise SystemExit('偏好格式錯誤 '+core.safe_key(source))
        seen[scope.strip(),key.strip()][value.strip()].append(source)
    found=False
    for field,values in seen.items():
        if len(values)>1:
            found=True
            print('偏好衝突，請核對來源紀錄',*[core.safe_key(k) for group in values.values() for k in group])
    return found

def rules(target):
    for path in sorted(target.glob('*/SKILL.md')):
        if path.is_symlink() or path.parent.is_symlink():
            continue
        for i,line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1):
            if line.startswith('VMAX-RULE '):
                scope,_,pair=line[10:].partition('｜')
                yield scope,pair,f'{path}:{i}'

def run(root,a):
    notes=root/'vmax-notes'
    file=notes/'ledger.md'
    db=notes/'vmax-index.sqlite3'
    if notes.is_symlink() or file.is_symlink() or db.is_symlink():
        raise SystemExit('不處理連結')
    local=core.read(file) if file.exists() else {}
    target=a.skills_dir or root/'.agents/skills'
    if a.action=='profile':
        for entry in extract(local):
            print(core.display(" ".join(entry),a))
        conflicts(extract(local))
        return
    if a.action=='conflicts':
        if not target.is_dir():
            raise SystemExit('無技能目錄')
        if not conflicts([*extract(local),*rules(target)]):
            print('結構化規則未發現衝突')
        return
    if a.action=='sync':
        incoming=core.read(Path(a.keyword))
        pending=[]
        blocked=False
        for key in sorted(local.keys() | incoming.keys()):
            if key not in incoming:
                print('僅本地',core.safe_key(key))
            elif key in local and local[key]!=incoming[key]:
                print('代號衝突',core.safe_key(key))
                blocked=True
            elif not incoming[key][1]:
                print('過期',core.safe_key(key))
            elif key in local:
                print('相同',core.safe_key(key))
            else:
                print('僅外部',core.preview(incoming[key][0],a))
                pending.append(incoming[key][0])
        if conflicts([*extract(local),*extract(incoming),*rules(target)]) or blocked:
            raise SystemExit('取消寫入，請核對差異')
        if a.apply and pending:
            notes.mkdir(exist_ok=True)
            core.append_text(file,'\n'.join(pending)+'\n')
            saved=core.read(file)
            if any(saved.get(k)!=v for k,v in incoming.items() if v[1]):
                raise SystemExit('讀回失敗')
            print('已追加',len(pending))
        return
    terms=list(dict.fromkeys(a.keyword.casefold().split()))
    if a.action=='search' and not terms:
        raise SystemExit('請輸入搜尋詞')
    rows=[('ledger',k,s,s.casefold()) for k,(s,live) in local.items() if live]
    for name in ('methods','preferences'):
        path=notes/(name+'.md')
        if path.is_file() and not path.is_symlink():
            for i,line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1):
                if line.strip() and not line.startswith('#'):
                    rows.append((name,str(i),line,line.casefold()))
    if a.action=='search':
        # Only search the already-read snapshot. Do not open or refresh SQLite.
        scored=[(sum(term in folded for term in terms),src,key,body)
                for src,key,body,folded in rows]
        print('索引筆數',len(rows))
        for score,src,key,body in sorted(scored,key=lambda row:(-row[0],row[1],row[2]))[:30]:
            if score:
                print(score,src,core.display(key+' '+body,a))
        return
    notes.mkdir(exist_ok=True)
    if db.exists() and db.stat().st_nlink!=1:
        raise SystemExit('略過硬連結')
    conn=sqlite3.connect(db)
    with conn:
        conn.execute('CREATE TABLE IF NOT EXISTS vmax_memory(src TEXT,id TEXT,body TEXT,folded TEXT,PRIMARY KEY(src,id))')
        conn.execute('CREATE TABLE IF NOT EXISTS vmax_snapshot(digest TEXT)')
        digest=hashlib.sha256(repr(rows).encode('utf8')).hexdigest()
        if a.action=='index' or conn.execute('SELECT digest FROM vmax_snapshot').fetchone()!=(digest,):
            conn.execute('DELETE FROM vmax_memory')
            conn.executemany('INSERT INTO vmax_memory VALUES(?,?,?,?)',rows)
            conn.execute('DELETE FROM vmax_snapshot')
            conn.execute('INSERT INTO vmax_snapshot VALUES(?)',(digest,))
    print('索引筆數',len(rows))
    conn.close()
