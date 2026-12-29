import subprocess,sys,tempfile,shutil
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    def run(a,*args,fail=False):
        r=subprocess.run([sys.executable,'vmax.py',a,d,*args],capture_output=True,text=True,encoding='utf-8')
        assert r.returncode==int(fail),(r.stdout,r.stderr)
        return r.stdout+r.stderr
    assert run('install').count('已驗證')==11
    t=p/'.agents/skills'
    for n in ('v1','v11'):
        shutil.copyfile('baseline/vmax-review/'+n+'.txt',t/'vmax-review/SKILL.md')
        assert '已驗證' in run('install')
    shutil.copytree(t/'vmax-review',t/'copy')
    assert '重複' in run('health')
    assert 'review → vmax-ledger' in run('route','檢查試題並記住錯誤原因')
    row='E01｜錯誤｜地理｜-｜圖例｜重排｜待驗'
    run('add',row)
    assert not run('list')
    run('add',row,'--apply')
    f=p/'exports/handoff.txt'
    run('export','E01','--output',f)
    assert '略過' in run('receive',f,'--apply')
    f.write_text(row.replace('01','02')+'\n'+row+'衝突',encoding='utf8')
    assert '衝突' in run('receive',f,'--apply',fail=True)
    assert run('list').strip()==row
    f.write_text(row.replace('01','02'),encoding='utf8')
    run('receive',f,'--apply')
    assert 'E02' in run('list')
    (p/'vmax-notes/ledger.md').write_text('X｜短期｜地理｜2000-01-01｜草稿｜-｜-',encoding='utf8')
    assert not run('list')
    assert '過期' in run('export','X','--output',p/'expired',fail=True)
    print('OK')
with tempfile.TemporaryDirectory() as d:
    from datetime import date
    p=Path(d)
    run('install')
    router=p/'.agents/skills/vmax-router/SKILL.md'
    old=Path('baseline/vmax-router/v12.txt').read_bytes()
    router.write_bytes(old)
    run('install')
    b=next(p.glob('vmax-backup-*'))
    run('restore',b)
    assert router.read_bytes()!=old
    run('restore',b,'--apply')
    assert router.read_bytes()==old
    router.write_text('custom')
    assert '取消' in run('restore',b,'--apply',fail=True)
    n=p/'vmax-notes'
    n.mkdir()
    today=date.today()
    (n/'ledger.md').write_text(''.join(f'{today:%Y%m%d}-E{i}｜錯誤｜地理｜-｜圖例裁切｜留白｜待驗\n' for i in range(2)),encoding='utf8')
    m=n/'methods.md'
    m.write_text(''.join(f'{today}｜示範 · {name}｜T{i}｜簡報｜先試排一頁｜匯出檢查｜{"成功" if i<w else "失敗"}｜調整{i%2}\n' for name,w,total in [('圖例檢查',5,5),('講義排版',3,4),('試題校對',5,7)] for i in range(total)),encoding='utf8')
    assert '75.0%' in run('score')
    run('draft','示範 · 試題校對','--output',p/'blocked',fail=True)
    run('draft','示範 · 圖例檢查','--output',p/'draft')
    with m.open('a',encoding='utf8') as out:
        out.write('未知｜檢查｜T99｜簡報｜試排｜核對｜成功｜無\n')
    run('weekly','--output',p/'reports/week')
    assert '共計 1 筆日期未知' in (p/'reports/week').read_text(encoding='utf8')
    run('weekly','--output',p/'reports/week',fail=True)
    assert '重複 2 次' in (p/'reports/week').read_text(encoding='utf8')
    run('dashboard','--output',p/'demo.html')
    assert '暫停推薦' in (p/'demo.html').read_text(encoding='utf8')
    if '--demo' in sys.argv:
        shutil.copyfile(p/'demo.html','../VMAX-demo.html')
print('1.3 OK')
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    run('install')
    t=p/'.agents/skills/vmax-router/SKILL.md'
    t.write_bytes(Path('baseline/vmax-router/v13.txt').read_bytes())
    assert '已驗證' in run('install')
    hand=p/'handoff.txt'
    item='P1｜永久｜全域｜-｜偏好:語言=中文｜-｜-'
    hand.write_text(item+'\nE2｜短期｜地理｜2001-01-01｜圖例｜-｜-',encoding='utf8')
    run('sync',hand)
    assert not run('profile')
    run('sync',hand,'--apply')
    assert '相同' in run('sync',hand,'--apply')
    assert '中文' in run('profile')
    assert '圖例' not in run('search','圖例')
    assert '2 ledger' in run('search','語言 中文')
    hand.write_text(item.replace('P1','P2').replace('中文','英文'),encoding='utf8')
    assert '衝突' in run('sync',hand,'--apply',fail=True)
    assert '英文' not in run('profile')
    t.write_text('VMAX-RULE 全域｜語言=日文',encoding='utf8')
    assert '衝突' in run('conflicts')
print('1.4 OK')
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    run('install')
    router=p/'.agents/skills/vmax-router/SKILL.md'
    old=Path('baseline/vmax-router/v14.txt').read_bytes()
    router.write_bytes(old)
    run('install')
    assert router.read_bytes()!=old
    run('restore',next(p.glob('vmax-backup-*')),'--apply')
    assert router.read_bytes()==old
    run('install')
    run('add','P01｜永久｜全域｜-｜偏好:教學理念=先舉例再定義｜-｜-','--apply')
    assert '教學理念' in run('portrait')
    flow='地理｜地圖講義｜選圖→補圖例→試印｜圖例完整'
    run('flow',flow)
    assert '地圖講義' not in run('workflows')
    run('flow',flow,'--apply')
    for problem in ['圖例太小，改滿版','底色偏暗，調亮','字型過細，改粗體']:
        run('retro','地理｜地圖講義｜'+problem+'｜成功:試印可讀','--apply')
    assert '推薦整理' in run('recommend')
    for i in range(5):
        run('use','P01','--apply')
    assert '100 P01' in run('rank')
    run('panel','--output',p/'panel.html')
    html=(p/'panel.html').read_text(encoding='utf8')
    assert '推薦整理' in html and '1.8 相容' in html
    if '--demo' in sys.argv:
        Path('../VMAX-1.5-demo.html').write_text(html.replace('教學工作回顧','教學工作回顧（示範資料）'),encoding='utf8')
    run('retro','地理｜地圖講義｜<script>｜失敗:裁切','--apply')
    assert '先複驗' in run('recommend')
    run('panel','--output',p/'safe.html')
    assert '&lt;script&gt;' in (p/'safe.html').read_text(encoding='utf8')
print('1.5 OK')
with tempfile.TemporaryDirectory() as d:
    from datetime import date,timedelta
    import json
    p=Path(d)
    run('install')
    router=p/'.agents/skills/vmax-router/SKILL.md'
    old=Path('baseline/vmax-router/v15.txt').read_bytes()
    router.write_bytes(old)
    run('install')
    assert router.read_bytes()!=old
    run('restore',next(p.glob('vmax-backup-*')),'--apply')
    assert router.read_bytes()==old
    run('install')
    run('add','E01｜錯誤｜地理｜-｜圖例偏小｜調整｜待驗','--apply')
    goal='G01｜示範 · 高中地理講義與簡報｜E01'
    run('plan',goal)
    run('resume','G01',fail=True)
    run('plan',goal,'--apply')
    run('plan',goal,'--apply',fail=True)
    run('done','G01｜2｜跳步','--apply',fail=True)
    run('done','G01｜1｜高一，已核對等高線地形圖學習目標','--apply')
    text=run('resume','G01')
    assert '下一步：整理內容' in text and 'high-school-review-notes' in text and '圖例偏小' in text
    file=p/'vmax-notes/projects/G01.json'
    data=json.loads(file.read_text(encoding='utf8'))
    data['updated']=(date.today()-timedelta(days=7)).isoformat()
    file.write_text(json.dumps(data),encoding='utf8')
    assert '需追蹤' in run('maintain')
    run('graph','G01','--output',p/'map.html')
    assert 'vmax-social-slides' in (p/'map.html').read_text(encoding='utf8')
    if '--map' in sys.argv:
        shutil.copyfile(p/'map.html','../VMAX-1.6-map.html')
print('1.6 OK')
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    run('install')
    target=p/'.agents/skills'
    router=target/'vmax-router/SKILL.md'
    old=Path('baseline/vmax-router/v16.txt').read_bytes()
    router.write_bytes(old)
    run('install')
    assert router.read_bytes()!=old
    run('restore',next(p.glob('vmax-backup-*')),'--apply')
    assert router.read_bytes()==old
    run('install')
    assert '可辨識 11' in run('discover')
    assert run('route','需求訪談 簡報').strip()=='vmax-grill'
    (target/'grill-me').mkdir()
    (target/'grill-me/SKILL.md').write_text('---\nname: grill-me\ndescription: interview\n---\nCall the Skill tool with "grilling".',encoding='utf8')
    assert '缺少依賴 grill-me grilling' in run('doctor')
    run('interview','G01｜預覽')
    run('recall','G01',fail=True)
    for value in ['高一','50 分鐘']:
        run('interview','G01｜'+value,'--apply')
    text=run('recall','G01')
    assert '高一' in text and '50 分鐘' in text and '預覽' not in text
    run('backup','--output',p/'archives/notes.zip')
    run('recover',p/'archives/notes.zip','--output',p/'restored/copy')
    assert (p/'restored/copy/interviews/G01.md').read_text(encoding='utf8').strip()==text.strip()
print('1.7 OK')
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    run('install')
    router=p/'.agents/skills/vmax-router/SKILL.md'
    old=Path('baseline/vmax-router/v17.txt').read_bytes()
    router.write_bytes(old)
    run('install')
    assert router.read_bytes()!=old
    run('restore',next(p.glob('vmax-backup-*')),'--apply')
    assert router.read_bytes()==old
    run('install')
    assert '快速 ｜ vmax-review' in run('route','只檢查高中地理簡報')
    output=run('route','製作高中地理講義與簡報，不要訪談','--mode','deep')
    assert 'vmax-project → vmax-social-teaching → high-school-review-notes → vmax-social-slides → vmax-review' in output
    assert '未偵測到' in output and 'grill' not in output
    for q in ('只檢查國語簡報','檢查國語簡報，不要製作','請勿製作，請校對國語簡報'):
        assert run('route',q).strip()=='快速 ｜ vmax-review'
        plan=run('plan','NEG｜'+q)
        assert '只檢查指定內容' in plan and '製作國語教材' not in plan
    assert '製作國語教材' in run('plan','YES｜檢查國語簡報，請製作修正版')
    mixed=run('plan','MIX｜不要製作簡報，請製作學習單')
    assert '製作講義與答案' in mixed and '製作簡報' not in mixed.split('更新日')[-1]
    assert '未偵測到 vmax-teaching-skills' in run('route','接續上次國語簡報',fail=True)
    assert '未偵測到 vmax-teaching-skills-chatgpt-work' in run('route','接續上次國語簡報','--platform','chatgpt',fail=True)
    assert '未偵測到 vmax-education-document-design' in run('route','請美化親師手冊',fail=True)
    assert 'vmax-design' in run('route','品牌設計')
    assert 'vmax-social-slides' not in run('plan','A01｜只檢查地理簡報')
    assert 'vmax-grill'==run('route','請訪談我，設計一份簡報').strip()
    for skip in ('不要再進行任何訪談','無需訪談', '無須先訪談', '請勿找盲點', '不用挑戰假設'):
        assert '快速 ｜ vmax-review' in run('route',skip+'，只檢查簡報')
    assert run('route','不用簡報，請訪談我').strip()=='vmax-grill'
with tempfile.TemporaryDirectory() as d:
    run('plan','P01｜製作簡報','--apply')
    assert '製作簡報' in run('resume','P01')
print('1.8 OK')

with tempfile.TemporaryDirectory() as d:
    import core
    from unittest.mock import patch
    p=Path(d)
    run('install')
    assert run('route','不用找盲點，但請訪談我').strip()=='vmax-grill'
    assert 'vmax-review' in run('route','請訪談我，改成不用訪談，只檢查簡報')
    assert 'vmax-grill' in run('route','不要訪談但請找盲點')
    ledger=p/'vmax-notes/ledger.md'
    token='sk-'+'x'*24
    identity='A'+'123456789'
    contact='demo@example.invalid'
    row='X｜專案｜地理｜-｜{}｜整理｜待驗'
    for value in (token,identity,contact,'0912-345-678'):
        output=run('add',row.format(value))
        assert value not in output and '遮罩' in output
        assert value not in run('add',row.format(value),'--apply',fail=True)
    assert '全形' in run('add',row.format('兩｜欄'),'--apply',fail=True)
    assert '學生資料' in run('add',row.format('三年二班 座號 10'))
    batch=p/'incoming.txt'
    batch.write_text('Y｜專案｜地理｜-｜圖例｜調整｜完成\n'+row.format(token),encoding='utf8')
    for action in ('sync','receive'):
        assert token not in run(action,batch)
        assert '阻止' in run(action,batch,'--apply','--confirm-contact',fail=True)
    assert '阻止' in run('retro','地理｜測試｜'+token+'｜成功:完成','--apply',fail=True)
    assert not ledger.exists()
    assert '阻止' in run('interview','G01｜'+identity,'--apply',fail=True)
    assert not (p/'vmax-notes/interviews/G01.md').exists()
    assert contact not in run('interview','G01｜'+contact,'--apply',fail=True)
    assert contact not in run('add',row.format(contact),'--apply','--confirm-contact')
    assert contact in ledger.read_text(encoding='utf8')
    dest=p/'original'
    dest.write_bytes(b'old')
    before=set(p.iterdir())
    with patch.object(Path,'replace',side_effect=OSError('test')):
        try:
            core.replace_bytes(dest,b'new')
        except OSError:
            pass
        else:
            raise AssertionError('expected replacement failure')
    assert dest.read_bytes()==b'old' and set(p.iterdir())==before
    link=p/'linked'
    try:
        link.symlink_to(p/'vmax-notes',target_is_directory=True)
    except OSError as error:
        if getattr(error,'winerror',None)!=1314:
            raise
        print('Symlink creation unavailable, testing simulated link')
        with patch.object(Path,'is_symlink',lambda self:self==link):
            try:
                core.check_output(link/'nested/file')
            except SystemExit:
                pass
            else:
                raise AssertionError('link accepted')
    else:
        assert '連結' in run('export','X','--reveal','--output',link/'nested/file',fail=True)
        assert not (p/'vmax-notes/nested').exists()
    assert core.same_text(b'first\r\nsecond',b'first\nsecond')
    assert not core.same_text(b'custom\r\n',b'original\n')
print('1.8.1 OK')

with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    n=p/'vmax-notes'
    n.mkdir()
    ledger=n/'ledger.md'
    methods=n/'methods.md'
    day=date.today()
    stamp=day.strftime('%Y%m%d')
    old=(day-timedelta(days=1)).strftime('%Y%m%d')
    legacy=('\ufeff# 舊資料\r\n'+f'{day}｜圖例｜T0｜地理｜試排｜清晰｜成功｜留白').encode()
    methods.write_bytes(legacy)
    records=[f'{stamp}-R{i}｜歷史｜地理｜-｜復盤:地圖｜改版｜{status}:試印{i}'
             for i,status in enumerate(['成功']*5+['失敗','失敗','待驗'])]
    records.append(records[0].replace(stamp,old))
    ledger.write_bytes(('\n'.join(records)+'\n').encode())
    original=ledger.read_bytes()
    def spec(i,t):
        return f'{stamp}-R{i}｜圖例｜T{t}｜試排｜加粗'
    assert '候選' in run('learn',spec(1,1))
    assert '驗證' in run('learn',spec(7,7),'--apply',fail=True)
    assert '阻止' in run('learn',spec(1,1)+token,'--apply',fail=True)
    assert '遮罩' in run('learn',spec(1,1)+contact)
    assert '請提供復盤代號' in run('learn',spec(1,1)+'｜錯欄','--apply',fail=True)
    assert methods.read_bytes()==legacy
    for i in range(1,5):
        run('learn',spec(i,i),'--apply')
    saved=methods.read_bytes()
    assert saved.startswith(legacy+b'\n')
    assert '略過' in run('learn',spec(1,1),'--apply')
    assert '內容不同' in run('learn',spec(1,9),'--apply',fail=True)
    assert '重測' in run('learn',spec(0,1),'--apply',fail=True)
    assert methods.read_bytes()==saved
    assert '可提案' in run('stats')
    assert '5/5 100.0% 2 可擬草稿' in run('score')
    run('draft','圖例','--output',p/'method.md')
    assert '試印4' in (p/'method.md').read_text(encoding='utf8')
    run('learn',spec(0,1),'--retest','--apply')
    assert '5/5' in run('score')
    assert '較早' in run('learn',spec(0,1).replace(stamp,old),'--retest','--apply',fail=True)
    for i in (5,6):
        run('learn',spec(i,i),'--apply')
    assert '暫停推薦' in run('stats')
    assert '5/7 71.4% 2 暫停推薦' in run('score')
    run('weekly','--output',p/'weekly.md')
    assert '本週成功 5/7' in (p/'weekly.md').read_text(encoding='utf8')
    run('draft','圖例','--output',p/'blocked.md',fail=True)
    assert not (p/'blocked.md').exists() and ledger.read_bytes()==original
print('1.9 OK')

with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    run('retro','地理｜圖例｜線條太細｜成功:試印清晰','--apply')
    ledger=p/'vmax-notes/ledger.md'
    key=ledger.read_text(encoding='utf8').split('｜')[0]
    assert key in run('journal')
    args=key+'｜線條檢查｜T01｜試印｜加粗'
    run('learn',args)
    assert not (p/'vmax-notes/methods.md').exists()
    run('learn',args,'--apply')
    assert '1/1 100.0%' in run('score')
    run('dashboard','--output',p/'report.html')
    assert '線條檢查' in (p/'report.html').read_text(encoding='utf8')
print('1.9 retro to dashboard OK')

with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    n=p/'vmax-notes'
    student='學生姓名測試座號5號'
    assert '阻止' in run('interview','G00｜三年二班','--apply',fail=True)
    run('plan','G01｜製作講義','--apply')
    project=n/'projects/G01.json'
    previous=project.read_bytes()
    hand=p/'incoming.txt'
    sensitive='E02｜錯誤｜地理｜-｜'+student+'｜整理｜待驗'
    hand.write_text('E01｜錯誤｜地理｜-｜測試｜整理｜待驗\n'+sensitive,encoding='utf8')
    for action,value in [('add',sensitive),('interview','G01｜'+student),
                         ('plan','G02｜'+student),('done','G01｜1｜'+student),
                         ('sync',hand),('receive',hand)]:
        preview=run(action,value)
        assert student not in preview and '遮罩' in preview
        result=run(action,value,'--apply','--confirm-contact',fail=True)
        assert '阻止' in result and student not in result
    assert project.read_bytes()==previous and not (n/'projects/G02.json').exists()
    assert not (n/'ledger.md').exists() and not (n/'interviews').exists()
    run('add','P01｜永久｜地理｜-｜'+contact+'｜整理｜待驗','--apply','--confirm-contact')
    for command in [('list',),('search','demo')]:
        assert contact not in run(*command)
        assert contact in run(*command,'--reveal')
    assert not (n/'.write.lock').exists()
    # The project root may be mounted, but links below it must still be rejected.
    with patch.object(Path,'is_junction',lambda self:self==p,create=True):
        core.check_output(n/'ledger.md',p)
    with patch.object(Path,'is_junction',lambda self:self==n,create=True):
        try:
            core.check_output(n/'ledger.md',p)
        except SystemExit:
            pass
        else:
            raise AssertionError('nested junction accepted')

with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    n=p/'vmax-notes'
    n.mkdir()
    ledger=n/'ledger.md'
    methods=n/'methods.md'
    ledger.write_text('20261201-R01｜歷史｜地理｜-｜復盤:地圖｜修正｜成功:清晰\n',encoding='utf8')
    assert '阻止' in run('learn','20261201-R01｜地圖｜A｜試排｜'+student,'--apply',fail=True)
    assert not methods.exists()
    rows=[f'2026-12-10｜地圖｜T{i}｜地理｜試印｜清晰｜成功｜調整{i%2}' for i in range(5)]
    methods.write_text('\n'.join(rows),encoding='utf8')
    run('draft','地圖','--slug','map-legend','--output',p/'draft.md')
    draft=(p/'draft.md').read_text(encoding='utf8')
    assert 'name: vmax-map-legend' in draft and '## 測試案例' in draft
    run('draft','地圖','--slug','bad name','--output',p/'bad.md',fail=True)
    with methods.open('a',encoding='utf8') as out:
        for i in (5,6):
            out.write(f'\n2026-12-15｜地圖｜T{i}｜地理｜試印｜裁切｜失敗｜無')
    run('learn','20261201-R01｜地圖｜T7｜試排｜留白','--apply')
    data=methods.read_text(encoding='utf8')
    assert '[vmax-retro:20261201-R01]' in data and '# vmax-retro' not in data
    for action in ('stats','score','recommend'):
        assert '暫停推薦' in run(action)
    run('draft','地圖','--output',p/'blocked.md',fail=True)
    assert '內容不同' in run('learn','20261201-R01｜地圖｜T8｜試排｜留白','--apply',fail=True)
    methods.write_text(data.replace('2026-12-01｜','# vmax-retro 20261201-R01\n2026-12-01｜').replace('[vmax-retro:20261201-R01] ',''),encoding='utf8')
    assert '略過' in run('learn','20261201-R01｜地圖｜T7｜試排｜留白','--apply')
    assert '6/8' in run('score')

with tempfile.TemporaryDirectory() as d:
    def parallel(commands):
        children=[subprocess.Popen([sys.executable,'vmax.py',action,d,value,'--apply'],
                  stdout=subprocess.PIPE,stderr=subprocess.PIPE) for action,value in commands]
        for child in children:
            output=child.communicate(timeout=25)
            assert child.returncode==0,output
    parallel([('add',f'20261215-R{i}｜歷史｜地理｜-｜復盤:地圖｜調整｜成功:清晰') for i in range(8)])
    parallel([('learn',f'20261215-R{i}｜地圖｜T{i}｜試印｜加粗') for i in range(8)])
    assert len(run('list').splitlines())==8 and '8/8' in run('score')
    assert not (Path(d)/'vmax-notes/.write.lock').exists()
print('1.9.1 OK')

with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for field in ('學生：測試甲','學號：S00001','學生代號 S01','學生 ID: S02','學 生 姓 名=甲'):
        assert '阻止' in run('interview','G01｜'+field,'--apply','--confirm-contact',fail=True)
    assert '學生討論' in run('interview','G01｜學生討論教學活動')
    n=p/'vmax-notes'
    assert not (n/'interviews').exists()
    key=date.today().strftime('%Y%m%d')
    for i in (1,2):
        run('add',f'{key}-X{i}｜錯誤｜地理｜-｜{contact}｜調整｜待驗','--apply','--confirm-contact')
    assert '--reveal' in run('export',key+'-X1','--output',p/'blocked.txt',fail=True)
    assert not (p/'blocked.txt').exists()
    run('plan','G01｜試印 '+contact,'--confirm-contact','--apply')
    (n/'methods.md').write_text(''.join(f'{date.today()}｜{contact}｜T{i}｜地理｜試印｜{contact}｜成功｜修改{i}\n' for i in range(5)),encoding='utf8')
    for command in [('panel',),('weekly',),('dashboard',),('graph','G01'),('resume','G01'),('draft',contact)]:
        for reveal in (False,True):
            dest=p/(command[0]+str(reveal)+'.txt')
            run(*command,'--output',dest,*(['--reveal'] if reveal else []))
            result=dest.read_text(encoding='utf8')
            assert (contact in result)==reveal,command
            assert reveal or '遮罩' in result,command
    child=subprocess.Popen([sys.executable,'-c',"""
import core,sys,time
from types import SimpleNamespace
from pathlib import Path
with core.memory_access(Path(sys.argv[1]),SimpleNamespace(action='add',apply=True)):
    print('ready',flush=True)
    time.sleep(60)
""",d],stdout=subprocess.PIPE)
    try:
        assert child.stdout.readline().strip()==b'ready'
        assert '使用中' in run('unlock','--apply',fail=True)
    finally:
        child.kill()
        child.wait(timeout=10)
    marker=n/'.write.lock'
    assert '殘留鎖檔' in run('unlock') and marker.exists()
    assert '已移除' in run('unlock','--apply') and not marker.exists()
    run('interview','G01｜復原測試','--apply')
    marker.write_bytes(b'')
    assert '未移除' in run('unlock','--apply',fail=True) and marker.exists()
print('1.9.2 OK')
