"""Offline suggestions. No skill execution."""
import json,re

# External production helpers can fall back to the assistant. Course entry
# points and the bundled workflow skills must be discoverable before use.
OPTIONAL = {'助手', 'vmax-social-teaching', 'parents-day-architect', 'high-school-review-notes',
            'vmax-design', 'vmax-social-slides', 'bee-slide-layout', 'compress-teaching-pdf'}
ENTRY = 'vmax-teaching-skills'
PLATFORMS = ('chatgpt-work','gemini','codex','antigravity','claude')
AUDIT = re.compile('檢查|審查|校對|驗收|審核|品管')
CREATE = re.compile('製作|重製|產出|建立|設計|美編|美化|排版|重排|另做|加做|做一份|修改|更動|改寫')
NO_CREATE = re.compile(r'(?:不要|不用|不必|不需(?:要)?|無需|無須|請勿|禁止|勿|不)\s*(?:再|重新)?(?:'+CREATE.pattern+'|做)')
CLAUSE = re.compile(r'[，。！？,!?；;\n]|但是|但|改為|改成|同時|並且|並(?=請?製作)')


class Ambiguous(Exception):
    pass


def entry_for(skills, platform):
    entries = [n for n in [ENTRY,'vmax-chinese-teaching']+[ENTRY+'-'+p for p in PLATFORMS] if n in skills]
    if platform == 'auto':
        if len(entries)>1:
            raise Ambiguous(entries)
        return entries[0] if entries else ENTRY
    if platform=='vmax-chinese-teaching':
        return platform
    if platform=='generic':
        return ENTRY
    name=ENTRY+'-'+('chatgpt-work' if platform=='chatgpt' else platform)
    # Full Codex sync installs the repository front door, without a launcher.
    if platform=='codex' and name not in skills and ENTRY in skills:
        return ENTRY
    return name


def intent(goal,skills,platform):
    """Return explicitly reviewed objects and authorized production steps."""
    review=[]
    make=[]
    for clause in CLAUSE.split(goal):
        if AUDIT.search(clause):
            review.append(clause.strip())
        if NO_CREATE.search(clause):
            continue
        if CREATE.search(clause):
            make.append(clause)
    if not review and not NO_CREATE.search(goal):
        work=goal
    elif not make:
        return review,[]
    else:
        work='，'.join(make)
        # A revision without an object inherits the reviewed object.
        if '修正版' in work and not re.search('簡報|學習單|講義|海報',work):
            work+='，'+'，'.join(review)
        if '高中' in goal and '學習單' in work and '國小' not in work:
            work='高中'+work
    return review,production(work,skills,platform)


def production(goal,skills,platform):
    def has(pattern):
        return re.search(pattern,goal,re.I)
    if has('親師手冊|班級手冊') and has('美化|美編|重排|排版'):
        return [('整理手冊版面','vmax-education-document-design')]
    social=has('社會|歷史|地理|公民')
    actions=[]
    if has('國語'):
        actions.append(('製作國語教材',entry_for(skills,platform)))
    elif social:
        actions.append(('整理內容與出處','vmax-social-teaching'))
    if has('家長日'):
        actions.append(('規劃家長日','parents-day-architect'))
    if has('講義|複習|學習單'):
        actions.append(('製作講義與答案','high-school-review-notes' if has('高中') else '助手'))
    if has('品牌|視覺設計|海報'):
        actions.append(('套用品牌視覺','vmax-design'))
    if has('簡報|投影片|PPT') and not has('國語'):
        actions.append(('製作簡報並試放','vmax-social-slides' if social else 'bee-slide-layout'))
    if has('壓縮'):
        actions.append(('壓縮並核對檔案','compress-teaching-pdf'))
    return actions

def select(query,mode,skills,platform='auto'):
    def has(pattern):
        return re.search(pattern,query,re.I)
    interview = r'(?:grill|訪談|挑戰假設|找盲點)'
    opt_out = r'不要|不需|無需|無須|不須|免|跳過|不用|不必|請勿'
    # Only a clause mentioning an interview changes the previous decision.
    requested = False
    for clause in re.split(r'[，。！？、,!?；;\n]|但是|但|不過|改為|改成',query):
        match = re.search(interview,clause,re.I)
        if match:
            requested = not re.search(opt_out,clause[:match.start()])
    if requested:
        return '訪談',['vmax-grill']
    review,actions=intent(query,skills,platform)
    audit=bool(review)
    only=not actions and (audit or NO_CREATE.search(query))
    if mode=='auto':
        mode='deep' if has('深度|專案|接續') or (len(actions)>1 and not has('快速')) else 'quick'
    names=[]
    if mode=='deep' and actions or has('專案|接續|繼續|關聯圖|維護|任務規劃'):
        names.append('vmax-project')
    if audit and actions:
        names.append('vmax-review')
    names.extend(n for _,n in actions)
    explicit=[n for n in re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)+',query)
              if n in skills and n not in ('vmax-router','vmax-grill')]
    if explicit and not only:
        names=explicit+[n for n in names if n=='vmax-project']
    for n,pattern in [('health','健檢|技能衝突|版本|盤點|依賴'),('review','試題|品管|審查|校對|驗收|審核'),
        ('bridge','交接比對|關聯搜尋|偏好衝突|同步'),('memory','記憶整理|整理記憶|去重'),
        ('ledger','記住|錯誤原因|分層|保存|移轉'),('learning','改善方法|主動學習|累積方法'),
        ('insights','週報|儀表板|還原|成功率|技能草稿'),('evolve','復盤|工作流程|記憶評分|改善日誌|控制面板|技能推薦|偏好摘要')]:
        if has(pattern) or (n=='review' and ((audit and 'vmax-health' not in names) or (mode=='deep' and actions))):
            names.append('vmax-'+n)
    if not names:
        for n,(desc,_) in skills.items():
            if not n.startswith('vmax-') and any(t in desc for t in re.findall('[一-鿿]{3}',query)):
                names.append(n)
                break
    return ('深度' if mode=='deep' else '快速'),list(dict.fromkeys(names or ['vmax-router']))

def _version_state(local, bundled, source, name):
    if not local.is_file():
        return None, 'unknown'
    if bundled.is_file():
        actual = local.read_bytes().replace(b'\r\n', b'\n')
        expected = bundled.read_bytes().replace(b'\r\n', b'\n')
        if actual == expected:
            return True, 'match'
        bdir = source.parent / 'baseline' / name
        baselines = list(bdir.glob('*.txt')) if bdir.is_dir() else []
        if any(actual == b.read_bytes().replace(b'\r\n', b'\n') for b in baselines):
            return False, 'mismatch'
        return None, 'custom'
    return None, 'unknown'

def show(a,skills,receipts,conflicts,target,source):
    try:
        mode,names=select(a.keyword,a.mode,skills,a.platform)
    except Ambiguous as exc:
        choices=exc.args[0]
        if a.strict or a.json:
            print(json.dumps(dict(status='AMBIGUOUS_ENTRY' if a.json else 'AMBIGUOUS',
                                  candidates=choices,ambiguous=choices,skills=[],missing=[],
                                  missing_optional=[],verification={},exit=3)))
        else:
            print('教學入口有歧義，請指定 --platform',*choices)
        raise SystemExit(3)
    if a.strict:
        required=dict(x.split('=',1) for x in a.require_version)
        evidence={}
        missing=[]
        mismatches=[]
        verification={}
        for name in dict.fromkeys(names+list(required)):
            if name=='助手' and name not in required:
                continue
            item=receipts.get(name,dict(present=False,loaded=False,version=None,sha256=None,execution=None))
            expected=required.get(name)
            local=target/name/'SKILL.md'
            bundled=source/name/'SKILL.md'
            v_ok, v_state = _version_state(local, bundled, source, name)
            item['version_match']=v_ok if expected is None else (item['version']==expected)
            if expected is not None and item['version']!=expected:
                v_state = 'mismatch'
            evidence[name]=item
            verification[name]=dict(discovered=name in skills,exists=local.is_file(),
                                    version_ok=item['version_match'],version_state=v_state,
                                    loaded=False,executed=False)
            if not item['loaded']:
                if name not in OPTIONAL or expected is not None:
                    missing.append(name)
            elif item['version_match'] is False:
                if name not in OPTIONAL or expected is not None:
                    mismatches.append(name)
        if missing:
            status,code='MISSING',1
        elif any(n in evidence for n in conflicts.values()):
            status,code='CONFLICT',5
        elif mismatches:
            status,code='VERSION_MISMATCH',4
        else:
            status,code='READY',0
        if a.json:
            print(json.dumps(dict(status={'READY':'OK','MISSING':'MISSING_REQUIRED'}.get(status,status),
                                  mode=mode,skills=names,missing=missing,ambiguous=[],exit=code,
                                  missing_optional=[n for n,v in evidence.items() if not v['loaded'] and n in OPTIONAL],
                                  verification=verification,evidence=evidence,conflicts=conflicts,
                                  mismatches=mismatches),ensure_ascii=False))
            raise SystemExit(code)
        print(json.dumps(dict(status=status,exit=code,skills=names,missing=missing,
                              mismatches=mismatches,conflicts=conflicts,evidence=evidence),ensure_ascii=False))
        raise SystemExit(code)
    if mode=='訪談' and names[0] in skills and not a.json:
        print(names[0])
        return
    missing_required=[]
    missing_optional=[]
    verification={}
    for n in names:
        if n=='助手':
            continue
        local=target/n/'SKILL.md'
        bundled=source/n/'SKILL.md'
        v_ok, v_state = _version_state(local, bundled, source, n)
        discovered = n in skills
        verification[n]=dict(discovered=discovered,exists=local.is_file(),
                             version_ok=v_ok,version_state=v_state,
                             loaded=False,executed=False)
        if not discovered:
            if n in OPTIONAL:
                missing_optional.append(n)
            else:
                missing_required.append(n)
    if a.json:
        status='MISSING_REQUIRED' if missing_required else 'OK'
        print(json.dumps(dict(status=status,mode=mode,skills=names,
                              missing=missing_required,missing_optional=missing_optional,
                              ambiguous=[],verification=verification),ensure_ascii=False))
    else:
        print(mode,'｜',' → '.join(names))
        for n in missing_required+missing_optional:
            print('未偵測到',n,'請核對目錄或提供技能原文')
    if missing_required:
        raise SystemExit(1)
