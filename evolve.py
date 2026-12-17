from collections import Counter,defaultdict
from html import escape
from pathlib import Path
from datetime import date
import uuid
import core,bridge,learning

def run(root,a,source):
    f=root/'vmax-notes'/'ledger.md'
    if f.is_symlink() or f.parent.is_symlink():
        raise SystemExit('不讀取連結')
    local=core.read(f) if f.exists() else {}
    rows=[line.split('｜') for line,live in local.values() if live]
    if a.action in ('flow','retro','use'):
        values=[x.strip() for x in a.keyword.split('｜')]
        if len(values)!=(1 if a.action=='use' else 4) or not all(values):
            raise SystemExit('請核對欄位，欄內不可含全形 ｜')
        if a.action=='use':
            key=values[0]
            if key not in local or not local[key][1] or local[key][0].split('｜')[4].startswith('引用:'):
                raise SystemExit('找不到有效項目')
            scope=local[key][0].split('｜')[2]
            title,detail,result='引用:'+key,'-','-'
        else:
            scope,name,detail,result=values
            if a.action=='flow':
                if not all(s.strip() for s in detail.split('→')) or '→' not in detail:
                    raise SystemExit('請用 → 分隔至少兩步')
                title='流程:'+name
            else:
                if not result.startswith(('成功:','失敗:','待驗:')) or not result[3:].strip():
                    raise SystemExit('請填驗證結果與證據')
                title='復盤:'+name
        key=date.today().strftime('%Y%m%d-')+uuid.uuid4().hex[:10]
        a.keyword='｜'.join([key,'歷史',scope,'-',title,detail,result])
        a.action='add'
        return core.ledger(root,a)
    counts=Counter(r[4][3:] for r in rows if r[4].startswith('引用:'))
    weights=dict(永久=60,專案=45,錯誤=40,短期=30,歷史=20)
    rank=[]
    logs=[]
    flows=[]
    history=defaultdict(list)
    for r in rows:
        key,kind,scope,_,title,detail,result=r
        if title.startswith('引用:'):
            continue
        rank.append((weights[kind]+min(counts[key],4)*10,key,scope,title,counts[key]))
        if title.startswith('流程:'):
            flows.append((scope,title[3:],detail,result,key))
        if title.startswith('復盤:'):
            logs.append((key,scope,title[3:],detail,result))
            history[scope,title[3:]].append((key[:8],result))
    suggestions=[]
    for scope,name in sorted(set(r[:2] for r in flows)):
        events=sorted(history[scope,name],key=lambda x:x[0])
        wins=sum(v.startswith('成功:') for _,v in events)
        tip='繼續累積'
        if events and not events[-1][1].startswith('成功:'):
            tip='先複驗'
        elif wins>=3:
            tip='初步推薦整理，須核對不同任務，草稿資格另看方法統計'
        suggestions.append((scope,name,wins,tip))
    if a.action in ('recommend','panel'):
        groups,_,_=learning.read(root/'vmax-notes'/'methods.md')
        for method,tasks in groups.items():
            good,_,stop,eligible=learning.metrics(list(tasks.values()))
            status='暫停推薦' if stop else '可擬草稿' if eligible else '繼續累積'
            suggestions.append(('方法統計',method,len(good),status))
    inventory=[]
    target=a.skills_dir or root/'.agents/skills'
    for src in sorted(source.glob('*/SKILL.md')):
        dest=target/src.relative_to(source)
        status='未安裝'
        if dest.is_file() and not dest.is_symlink() and not dest.parent.is_symlink():
            data=dest.read_bytes()
            status='1.8 相容' if core.same_text(data,src.read_bytes()) else '自訂或未知'
            if status=='自訂或未知' and any(core.same_text(data,p.read_bytes()) for p in (source.parent/'baseline'/src.parent.name).glob('*.txt')):
                status='可更新'
        inventory.append((src.parent.name,status))
    sections={
        'portrait':('偏好摘要','範圍 偏好 來源',list(bridge.extract(local))),
        'workflows':('工作流程','範圍 名稱 步驟 驗收 代號',flows),
        'recommend':('技能推薦','範圍或來源 流程或方法 成功紀錄 建議',suggestions),
        'journal':('改善日誌','代號 範圍 流程 問題與修改 驗證',sorted(logs,key=lambda r:r[0][:8],reverse=True)),
        'rank':('記憶排序','分數 代號 範圍 內容 引用',sorted(rank,reverse=True)),
        'versions':('核心技能','技能 檔案狀態',inventory)}
    if a.action!='panel':
        label,cols,items=sections[a.action]
        print(label,cols)
        for item in items:
            print(core.display(" ".join(map(str,item)),a))
        if a.action=='portrait':
            bridge.conflicts(items)
        return
    if not a.output:
        raise SystemExit('請指定 --output 新檔名')
    html="""<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>VMAX 工作回顧</title>
<style>body{font:16px/1.85 system-ui;color:#183749;background:#f2f5f4;margin:auto;padding:4vw;max-width:1050px}
header{background:#123d42;color:white;padding:28px;border-radius:18px}h1{margin:5px 0}a{display:inline-block;color:#12605b;padding:12px}section{overflow:auto;background:white;border-radius:16px;padding:18px;margin:16px 0}h2{font-size:20px;margin:0 0 12px}table{width:100%;border-collapse:collapse;text-align:left}th,td{padding:10px;border-bottom:1px solid #e2ecea;min-width:70px;overflow-wrap:anywhere}th{background:#edf7f5}input{font:inherit;padding:10px;width:90%;border:1px solid #a4bab7;border-radius:8px}</style>"""
    html+=f'<header>VMAX　/　1.9.2　 ·　{date.today()}<h1>教學工作回顧</h1>{len(flows)} 個流程　 {len(logs)} 筆復盤　 {len(rank)} 筆有效記憶</header>'
    html+=''.join(f'<a href="#{k}">{v[0]}</a>' for k,v in sections.items())
    html+='<input type="search" aria-label="搜尋" placeholder="搜尋流程、偏好或技能">'
    for k,(label,cols,items) in sections.items():
        html+=f'<section id="{k}"><h2>{label}</h2><table><thead><tr>'+''.join(f'<th>{c}</th>' for c in cols.split())+'</tr></thead><tbody>'
        for row in items:
            html+='<tr>'+''.join('<td>'+escape(core.display(str(x),a))+'</td>' for x in row)+'</tr>'
        html+='</tbody></table>'+('' if items else '尚無紀錄')+'</section>'
    html+="""
<script>document.querySelector('input').oninput=function(){for(const r of document.querySelectorAll('tbody tr'))r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())}</script></html>"""
    with core.open_output(a.output,root) as out:
        out.write(html)
    print(a.output)
