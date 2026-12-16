"""Read legacy method rows and explicitly import verified retrospective results."""
from datetime import datetime
import re
import core

MARKER = '# vmax-retro '

def read(path):
    core.check_output(path,path.parent.parent)
    original = path.read_bytes() if path.exists() else b''
    groups, sources = {}, {}
    source = None
    for i,line in enumerate(original.decode('utf-8-sig').splitlines(),1):
        if line.startswith(MARKER):
            source = line[len(MARKER):].strip()
            continue
        if not line.strip() or line.startswith('#'):
            continue
        row = [v.strip() for v in line.split('｜')]
        if len(row)!=8 or not all(row[:7]) or row[6] not in ('成功','失敗'):
            print('忽略格式錯誤，需八欄，請核對全形 ｜，行號',i)
            source = None
            continue
        inline = re.fullmatch(r'\[vmax-retro:([A-Za-z0-9_-]+)\] (.+)',row[5])
        if inline:
            if source and source!=inline[1]:
                raise SystemExit(f'來源標記衝突，請核對第 {i} 行')
            source,row[5] = inline.groups()
        if source:
            if source in sources:
                if sources[source]!=row:
                    raise SystemExit(f'同一復盤對應不同紀錄，請核對第 {i} 行')
                source = None
                continue
            sources[source] = row
            source = None
        tasks = groups.setdefault(row[1],{})
        tasks.pop(row[2],None)
        tasks[row[2]] = row
    return groups,sources,original

def chronological(row):
    try:
        return datetime.strptime(row[0],'%Y-%m-%d')
    except ValueError:
        return datetime.min

def metrics(data):
    # Stable sorting keeps the file order for ties. Undated rows cannot lift a dated stop.
    data = sorted(data,key=chronological)
    good = [r for r in data if r[6]=='成功']
    changes = {r[7] for r in good}-{'','無','-','無改進'}
    stop = len(data)>=2 and all(r[6]=='失敗' for r in data[-2:])
    return good,changes,stop,not stop and len(good)>=5 and len(changes)>=2

def learn(notes,args):
    parts = [v.strip() for v in args.keyword.split('｜')]
    if len(parts)!=5 or not all(parts) or args.keyword.splitlines()!=[args.keyword]:
        raise SystemExit('請提供復盤代號｜方法｜任務代號｜可重現步驟｜改進（沒有填 -）')
    key,method,task,steps,change = parts
    ledger = notes/'ledger.md'
    core.check_output(ledger,notes.parent)
    records = core.read(ledger) if ledger.is_file() else {}
    if key not in records or not re.fullmatch(r'\d{8}-[A-Za-z0-9_-]+',key):
        raise SystemExit('請指定有日期的復盤代號')
    try:
        stamp = datetime.strptime(key[:8],'%Y%m%d').date().isoformat()
    except ValueError:
        raise SystemExit('復盤日期無效')
    _,kind,scope,_,title,_,result = records[key][0].split('｜')
    status,_,proof = result.partition(':')
    if (kind!='歷史' or not title.startswith('復盤:') or not title[3:].strip()
            or status not in ('成功','失敗') or not proof.strip()):
        raise SystemExit('限有驗證證據的成功或失敗復盤')
    row = [stamp,method,task,scope.strip(),steps,proof.strip(),status,change]
    path = notes/'methods.md'
    groups,sources,original = read(path)
    if key in sources:
        if sources[key]!=row:
            raise SystemExit('此復盤已匯入，內容不同，取消寫入')
        print('此復盤已匯入，略過重複')
        return
    current = groups.get(method,{}).get(task)
    if current:
        if current==row:
            print('已有相同方法紀錄，略過重複')
            return
        if not args.retest:
            raise SystemExit('同方法同任務已有紀錄，確認重測後加 --retest')
        try:
            previous = datetime.strptime(current[0],'%Y-%m-%d').date()
        except ValueError:
            raise SystemExit('原任務日期無效，請先核對')
        if stamp < previous.isoformat():
            raise SystemExit('不可用較早的復盤取代新結果')
    stored = row.copy()
    stored[5] = f'[vmax-retro:{key}] '+proof.strip()
    entry = '｜'.join(stored)
    print('重測候選' if current else '方法候選',core.preview(entry,args))
    if args.apply:
        prefix = b'\n' if original and not original.endswith(b'\n') else b''
        core.replace_bytes(path,original+prefix+(entry+'\n').encode('utf8'))
        print('已保存方法紀錄')
