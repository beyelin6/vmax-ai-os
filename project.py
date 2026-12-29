import json,re
from datetime import date
from pathlib import Path
from html import escape
import core

def steps(goal,skills,platform):
    result=[('確認目標、年級與來源','vmax-router')]
    from routing import intent,Ambiguous,NoAuthorization,context_only
    if context_only(goal):
        print("需要已繫結課程，請使用 resume")
        raise SystemExit(8)
    try:
        review,actions=intent(goal,skills,platform)
    except NoAuthorization:
        print('未授權任何操作')
        raise SystemExit(6)
    except Ambiguous as exc:
        print('教學入口有歧義，請指定 --platform',*exc.args[0])
        raise SystemExit(3)
    if review:
        result.append(('只檢查指定內容（'+'，'.join(review)+'）','vmax-review'))
        if not actions:
            return [dict(task=t,skill=s,proof='') for t,s in result]
    result.extend(actions or [('整理內容與出處','助手')])
    result.extend([('檢查內容及交付檔案','vmax-review'),('整理交接與改善建議','vmax-evolve')])
    return [dict(task=t,skill=s,proof='') for t,s in result]

def run(root,a):
    notes=root/'vmax-notes'
    folder=notes/'projects'
    ledger=notes/'ledger.md'
    target=a.skills_dir or root/'.agents/skills'
    if any(p.is_symlink() for p in [notes,folder,ledger]):
        raise SystemExit('不讀取連結')
    records=core.read(ledger) if ledger.exists() else {}
    today=date.today()
    def skill(name):
        if name=='助手':
            return name
        if re.fullmatch('[a-z0-9-]+',name) and (target/name/'SKILL.md').is_file():
            return name+'（檔案可見）'
        return name+'（未找到，需核對依賴）'
    def emit(text):
        if a.output:
            with core.open_output(a.output,root) as out:
                out.write(text if a.action=='graph' else '\n'.join(core.display(line,a) for line in text.split('\n')))
            print(a.output)
        else:
            print(core.display(text,a))
    if a.action=='maintain':
        lines=[f'# VMAX 維護報告　{today}']
        for path in sorted(folder.glob('*.json')):
            if path.is_symlink():
                continue
            p=json.loads(path.read_text(encoding='utf8'))
            todo=[s for s in p['steps'] if not s['proof']]
            age=(today-date.fromisoformat(p['updated'])).days
            flag='需追蹤' if todo and age>=7 else '進行中' if todo else '完成'
            lines.append(f"- {path.stem}｜{flag}｜待辦 {len(todo)}｜"+(todo[0]['task'] if todo else '可封存'))
            lines.extend('  - '+skill(s['skill']) for s in todo if '未找到' in skill(s['skill']))
            for k in p['refs']:
                if k not in records:
                    lines.append('  - 缺少經驗 '+k)
        for k,(line,live) in records.items():
            if not live or line.endswith('｜待驗'):
                lines.append('- '+k+(' 待複驗' if live else ' 已過期'))
        emit('\n'.join(lines) if len(lines)>1 else lines[0]+'\n沒有可列項目')
        return
    parts=a.keyword.split('｜')
    key=parts[0]
    if not re.fullmatch('[A-Za-z0-9_-]{1,60}',key):
        raise SystemExit('請指定英數專案代號')
    path=folder/(key+'.json')
    core.check_output(path,root)
    if path.is_symlink():
        raise SystemExit('不處理連結')
    if a.action=='plan':
        if path.exists() or len(parts) not in (2,3) or not parts[1].strip():
            raise SystemExit('代號已存在或缺少目標')
        refs=parts[2].split(',') if len(parts)==3 else []
        if any(k not in records or not records[k][1] for k in refs):
            raise SystemExit('引用不存在或過期')
        from support import inventory
        names={n for n,_,_ in inventory(target)}
        from routing import NO_CREATE, AUDIT, CREATE, CLAUSE
        if (not a.apply and NO_CREATE.search(parts[1]) and not AUDIT.search(parts[1])
                and not any(CREATE.search(c) and not NO_CREATE.search(c) for c in CLAUSE.split(parts[1]))):
            print('只檢查指定內容的授權範圍：沒有獲准的動作，未建立計畫')
            return
        p=dict(goal=parts[1],steps=steps(parts[1],names,a.platform),refs=refs)
        if a.checkpoint:
            import evidence
            try:
                evidence.latest(root,a.checkpoint,key)
            except (OSError,ValueError,ImportError,TypeError,KeyError):
                raise SystemExit('無法驗證 checkpoint 繫結')
            p['checkpoint']=a.checkpoint
    else:
        if not path.is_file():
            raise SystemExit('找不到專案')
        p=json.loads(path.read_text(encoding='utf8'))
    if a.action=='resume' and p.get('checkpoint'):
        import evidence
        a.checkpoint=p['checkpoint']
        evidence.run(root,a)
    if a.action=='done':
        i=next((i for i,s in enumerate(p['steps'],1) if not s['proof']),None)
        if not i or len(parts)!=3 or parts[1]!=str(i) or not parts[2].strip():
            raise SystemExit('請依序提供目前步驟編號與成果證據')
        p['steps'][i-1]['proof']=parts[2].strip()
    if a.action in ('plan','done'):
        if a.output:
            raise SystemExit('請用 resume 匯出')
        candidate=key+'｜'+json.dumps(p,ensure_ascii=False)
        checked=core.preview(candidate,a)
        if checked!=candidate:
            print(checked)
            if not a.apply:
                return
        p['updated']=today.isoformat()
        if a.apply:
            folder.mkdir(parents=True,exist_ok=True)
            core.replace_bytes(path,json.dumps(p,ensure_ascii=False,indent=2).encode('utf8'))
            print('已保存',path)
        else:
            print('預覽，尚未保存')
    lines=[f"# {key}　{p['goal']}","更新日 "+p['updated']]
    cards=[]
    for i,s in enumerate(p['steps'],1):
        title=f"{i}. {s['task']}"
        owner=skill(s['skill'])
        proof=s['proof'] or '待辦'
        lines.append(f'- {title}｜{owner}｜{proof}')
        cards.append('<article><b>'+escape(core.display(title,a))+'</b> → '+escape(core.display(owner,a))+'<p>'+escape(core.display(proof,a))+'</p></article>')
    lines.append('下一步：'+next((s['task'] for s in p['steps'] if not s['proof']),'全部已回報完成'))
    for k in p['refs']:
        text=records[k][0].split('｜')[4] if k in records and records[k][1] else '已過期或缺少'
        lines.append('相關經驗 '+k+' → '+text)
    if a.action=='graph':
        emit("""<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>VMAX 專案圖</title>
<style>body{max-width:760px;margin:auto;padding:5%;font:16px/1.8 system-ui;background:#eff5f5;color:#13424a}article{background:white;border-left:4px solid #14857b;padding:14px 20px;border-radius:10px}p{margin:6px 0;color:#53636a}footer{background:#153e47;color:white;border-radius:12px;margin-top:20px;padding:18px;white-space:pre-wrap}body{overflow-wrap:anywhere}</style>VMAX　/　"""+core.TOOL_VERSION+"""<h2>"""+escape(core.display(lines[0][2:],a))+'</h2>'+'<center>↓</center>'.join(cards)+'<footer>'+escape('\n'.join(core.display(line,a) for line in lines[2+len(cards):]))+'</footer></html>')
    else:
        emit('\n'.join(lines))
