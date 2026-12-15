from datetime import date,timedelta,datetime
from html import escape
from collections import defaultdict,Counter
from pathlib import Path
import tempfile,hashlib,core

def restore(root,target,src,a):
    folder=Path(a.keyword).resolve()
    if folder.parent!=root or not folder.name.startswith('vmax-backup-') or folder.is_symlink():
        raise SystemExit('請指定專案下的備份資料夾完整路徑')
    plan=[]
    for f in folder.glob('*.txt'):
        dest=target/f.stem/'SKILL.md'
        original=src/f.stem/'SKILL.md'
        if not original.is_file() or not dest.is_file() or any(x.is_symlink() for x in (target.parent,target,dest.parent,dest,f)):
            raise SystemExit('無法驗證 '+f.name)
        known=[original.read_bytes()]+[b.read_bytes() for b in (src.parent/'baseline'/f.stem).glob('*.txt')]
        old,new=dest.read_bytes(),f.read_bytes()
        if old not in known or new not in known:
            raise SystemExit('自訂或未知版本，取消還原 '+f.name)
        if old!=new:
            plan.append((dest,old,new))
            print('還原候選',dest)
    if not plan:
        print('沒有可還原差異')
    elif a.apply:
        backup=Path(tempfile.mkdtemp(prefix='vmax-backup-',dir=root))
        print('還原前備份',backup)
        for dest,old,new in plan:
            (backup/(dest.parent.name+'.txt')).write_bytes(old)
        for dest,old,new in plan:
            with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as tmp:
                tmp.write(new)
            Path(tmp.name).replace(dest)
            if dest.read_bytes()!=new:
                raise SystemExit('讀回失敗 '+str(dest))
            print('已還原',dest)

def run(root,a,src):
    target=a.skills_dir or root/'.agents/skills'
    if a.action=='restore':
        return restore(root,target,src,a)
    notes=root/'vmax-notes'
    m,l=notes/'methods.md',notes/'ledger.md'
    if any(x.is_symlink() for x in (notes,m,l)):
        raise SystemExit('不讀取連結')
    today=date.today()
    start=today-timedelta(days=6)
    groups=defaultdict(dict)
    for i,line in enumerate(m.read_text(encoding='utf-8-sig').splitlines() if m.exists() else [],1):
        if not line.strip() or line.startswith('#'):
            continue
        r=[v.strip() for v in line.split('｜')]
        if len(r)!=8 or not all(r[:7]) or r[6] not in ('成功','失敗'):
            print('忽略格式錯誤',i)
            continue
        g=groups[r[1]]
        g.pop(r[2],None)
        g[r[2]]=r
    ledger=core.read(l) if l.exists() else {}
    active=[s.split('｜') for s,ok in ledger.values() if ok]
    weekly=[]
    unknown=0
    for key,(line,ok) in ledger.items():
        try:
            stamp=datetime.strptime(key.split('-')[0],'%Y%m%d').date()
        except ValueError:
            unknown+=1
            continue
        if start<=stamp<=today:
            weekly.append(line.split('｜'))
    errors=Counter(r[4] for r in weekly if r[1]=='錯誤')
    details=[]
    for cause,num in errors.items():
        if num>=2:
            details.append(f'- 重複 {num} 次｜{cause}。下次先用一份副本重測。')
    rows=[]
    draft=None
    for name,g in groups.items():
        data=list(g.values())
        good=[r for r in data if r[6]=='成功']
        changes={r[7] for r in good}-{'','無','-','無改進'}
        stop=len(data)>=2 and all(r[6]=='失敗' for r in data[-2:])
        eligible=not stop and len(good)>=5 and len(changes)>=2
        status='暫停推薦' if stop else '可擬草稿' if eligible else '繼續累積'
        rate=100*len(good)/len(data)
        rows.append((name,f'{len(good)}/{len(data)}',f'{rate:.1f}%',len(changes),status))
        recent=[]
        for r in data:
            try:
                if start<=date.fromisoformat(r[0])<=today:
                    recent.append(r)
            except ValueError:
                unknown+=1
                details.append(f'- {name} 有任務日期未知，未計入本週。')
        if recent:
            wins=sum(r[6]=='成功' for r in recent)
            action='複驗最近失敗項目' if wins<len(recent) else '保留驗收證據'
            details.append(f'- {name} 本週成功 {wins}/{len(recent)}。建議{action}。')
        if eligible and name==a.keyword:
            r=good[-1]
            slug=hashlib.sha256(name.encode()).hexdigest()[:10]
            draft=f"""---
name: vmax-{slug}
description: 在指定情境複用已驗收方法「{name}」，使用前核對適用條件。
---
# {name}（待審）
適用情境：{r[3]}
1. 在副本執行：{r[4]}
2. 核對歷次改進：{'、'.join(sorted(changes))}
3. 驗收依據：{r[5]}
限制與反例：若輸入不符合上述情境或無法取得驗收證據，停止套用並標示待驗。
"""
    report=[f'# VMAX 週報　{start} 至 {today}',f'經驗簿新增 {len(weekly)} 筆，錯誤 {sum(errors.values())} 筆，經驗簿與方法紀錄共計 {unknown} 筆日期未知。',*details]
    if a.action=='score':
        for row in rows:
            print(*row)
        if not rows:
            print('尚無方法紀錄')
        return
    if a.action=='draft' and not draft:
        raise SystemExit('找不到方法或未達門檻')
    if not a.output:
        raise SystemExit('請指定 --output 新檔路徑')
    counts=[('技能檔',len(list(target.glob('*/SKILL.md')))),('有效經驗',len(active)),('其中錯誤',sum(r[1]=='錯誤' for r in active)),('可擬草稿',sum(r[-1]=='可擬草稿' for r in rows))]
    cards=''.join(f'<article>{label}<b>{value}</b></article>' for label,value in counts)
    body=''.join('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)
    html=f"""<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>VMAX 成效總覽</title>
<style>body{{max-width:950px;margin:6vh auto;padding:20px;background:#f0f5f5;color:#123646;font:16px/1.8 sans-serif}}section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:14px}}article,table{{background:white;border-radius:14px;padding:20px}}article:first-child{{background:#124a50;color:white}}b{{display:block;font-size:36px}}table{{width:100%;text-align:left}}td,th{{padding:10px;border-bottom:1px solid #def}}div{{overflow:auto}}small{{letter-spacing:2px}}</style>
<small>VMAX　/　1.8　　{today}</small><h1>教學工作總覽</h1><section>{cards}</section>
<h2>方法成效</h2><div><table><tr><th>方法<th>成功／任務<th>成功率<th>改進<th>建議</tr>{body or '<tr><td colspan="5">尚無方法紀錄</td></tr>'}</table></div>
<p>同方法、同任務只計最後一次結果。近七日新增 {len(weekly)} 筆經驗。</p></html>"""
    with core.open_output(a.output) as out:
        out.write({'dashboard':html,'weekly':'\n'.join(report),'draft':draft}[a.action])
    print(a.output)
