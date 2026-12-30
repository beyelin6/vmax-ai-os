"""Offline suggestions. No skill execution."""
import json,re

# External production helpers can fall back to the assistant. Course entry
# points and the bundled workflow skills must be discoverable before use.
OPTIONAL = {'助手', 'vmax-social-teaching', 'parents-day-architect', 'high-school-review-notes',
            'vmax-design', 'vmax-social-slides', 'bee-slide-layout', 'compress-teaching-pdf'}
EXTERNAL={'vmax-social-teaching','vmax-social-slides','bee-slide-layout','edu-song-mv-studio',
          'bee-writing-class','high-school-review-notes'}
PRODUCTS = (
    ('預習單|課前預習學習單|課前任務','準備預習單','prestudy-worksheet'),
    ('課後短文(?:學習)?單|短文學習單|童詩仿作單|微寫作單','準備課後短文單','postlesson-short-writing-worksheet'),
    ('形近字|多音字|字義比較|字群比較','準備字群比較頁','character-group-visual-comparison'),
    ('複習歌|教學歌曲|歌曲影片|歌曲.?MV|教學.?MV','規劃複習歌曲 MV','edu-song-mv-studio'),
    ('作文教學|寫作課設計|作文分鏡','準備作文教學','bee-writing-class'),
    ('高中.*(?:重點|複習|手寫)筆記|學測.*筆記','整理高中重點筆記','high-school-review-notes'),
    ('親師手冊|班級手冊|教育文件','整理手冊版面','vmax-education-document-design'),
)
ENTRY = 'vmax-teaching-skills'


def context_only(query):
    return bool(re.fullmatch(r'(?:V-?MAX\s*)?(?:確認|下一步|繼續這一課|繼續本課|做這一課|繼續)[。！! ]*',query.strip(),re.I))


PLATFORMS = ('chatgpt-work','gemini','codex','antigravity','claude')
AUDIT = re.compile('檢查|審查|校對|驗收|審核|品管')
CREATE = re.compile('製作|重製|產出|建立|設計|美編|美化|排版|重排|另做|加做|做一份')
NO_CREATE = re.compile(r'(?:不要|不用|不必|不需(?:要)?|無需|無須|請勿|禁止|勿|不)\s*(?:再|重新)?(?:'+CREATE.pattern+'|做|修改|改動|更改|覆寫|生成|重做|重畫|更動|重製|修正|啟動|產生|做成|寫|編輯)')
CLAUSE = re.compile(r'[，。！？,!?；;\n]|但是|但|改為|改成|同時|並且|並(?=請?製作)')


class NoAuthorization(Exception):
    pass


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
        if not review:
            raise NoAuthorization
        return review,[]
    else:
        work='，'.join(make)
        # A revision without an object inherits the reviewed object.
        if '修正版' in work and not re.search('簡報|學習單|講義|海報',work):
            work+='，'+'，'.join(review)
        if '高中' in goal and '學習單' in work and '國小' not in work:
            work='高中'+work
    return review,production(work,skills,platform)


def has_slide(text):
    return bool(re.search('簡報|投影片|PPT',text,re.I))


SOCIAL_MARK = '<!-- social-integration-2027 -->'


def social_plan(query, skills):
    """Describe dependencies, never infer a teacher event from a prompt."""
    if not isinstance(skills, dict) or not any(
            n in skills and SOCIAL_MARK in skills[n][1]
            for n in ('vmax-social-teaching', 'vmax-social-slides')):
        return None
    if not re.search('社會|歷史|地理|公民', query) or re.search(
            '國語|高中|國中|社會科學(?!習)|社會情緒', query):
        return None
    review = AUDIT.search(query) and not CREATE.search(query)
    if NO_CREATE.search(query):
        query = '，'.join(c for c in CLAUSE.split(query) if not NO_CREATE.search(c))
        if not query:
            return None
    repair = re.search(r'(?:局修|修正|只修|修復|修改)', query)
    pages = re.findall(r'第 *([0-9]+) *頁', query)
    ppt = re.search('ppt|slides|既有簡報', query, re.I)
    approved = re.search('已核准|已確認', query) and not re.search('未核准|未確認|尚未', query)
    stage = ('audit' if review else 'repair' if repair else
             'resume' if re.search('續作|接續|繼續', query) else
             'approved-plan' if approved and (ppt or '逐頁稿' in query) else
             'PPT-source' if ppt else 'new')
    products = {}
    if stage != 'audit':
        if has_slide(query) or ppt or repair or '逐頁稿' in query:
            products['slides'] = ['selection', 'slide-script', 'representatives']
        if '學習單' in query:
            products['worksheet'] = ['selection']
        if re.search('歌曲|複習歌|MV', query, re.I):
            products['mv'] = ['selection', 'lyrics', 'audio', 'PENDING_SOURCE']
        if '知識' in query or not products:
            products['knowledge'] = ['source']
    return dict(subject='social', intent=stage, source_state='PPT' if ppt else
                'script' if '逐頁稿' in query else 'source-required',
                approvals='VERIFY_CHECKPOINT', approval_granted=False,
                requested_pages=pages, dependencies=products,
                direct_conversion_requested=bool(ppt and re.search('授權|直接轉圖',query)))


def production(goal,skills,platform):
    def has(pattern):
        return re.search(pattern,goal,re.I)
    products=[(label,name) for pattern,label,name in PRODUCTS if has(pattern)]
    plan = social_plan(goal, skills)
    if plan:
        if plan['intent'] == 'audit':
            return [('檢查社會科教材','vmax-review')]
        if plan['intent'] == 'resume':
            return [('核對接續證據','vmax-project')]
        output = plan['intent'] in ('repair', 'approved-plan')
        actions = [] if output else [('社會科來源核對','vmax-social-teaching')]
        if 'slides' in plan['dependencies']:
            actions.append(('社會科簡報','vmax-social-slides'))
        if 'mv' in plan['dependencies']:
            actions.append(('歌曲交接','edu-song-mv-studio'))
        return actions
    if products:
        # Do not expand a standalone worksheet into a whole course.
        extra=[]
        for clause in re.split(r'[，,；;]|同時|以及|和|與|並且',goal):
            if has_slide(clause) and not any(re.search(p,clause,re.I) for p,_,_ in PRODUCTS):
                extra.extend(production(clause,skills,platform))
        return list(dict.fromkeys(products+extra))
    social=has('社會|歷史|地理|公民')
    actions=[]
    if has('社會') and has_slide(goal) and not has('講義|學習單|複習筆記'):
        return [('製作社會科簡報','vmax-social-slides')]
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
    if explicit and not only and not NO_CREATE.search(query):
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

def verify_skill(name, receipt, target, source, expected, approved):
    """Classify the exact bytes read by inventory; never infer model execution."""
    from hashlib import sha256
    local=target/name/'SKILL.md'
    item=dict(receipt or dict(present=False,discovered=False,exists=local.is_file(),
                              loaded=False,executed=False,execution=None,version=None,sha256=None))
    state='UNKNOWN'
    bundled=source/name/'SKILL.md'
    if item['loaded']:
        if approved and item['sha256']!=approved.lower():
            state='MISMATCH'
        elif expected and not item['version']:
            state='UNKNOWN'
        elif expected and item['version']!=expected:
            state='MISMATCH'
        elif approved:
            state='APPROVED_CUSTOM'
        elif bundled.is_file():
            # Compare a normalized digest of the same snapshot, not a second local read.
            def matches(path):
                return sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==item['normalized_sha256']
            if matches(bundled):
                state='BUNDLED'
            elif any(matches(path) for path in (source.parent/'baseline'/name).glob('*.txt')):
                state='MISMATCH'
        elif expected:
            state='MATCH'
    ok=None if state=='UNKNOWN' else state!='MISMATCH'
    item.update(version_state={'APPROVED_CUSTOM':'custom','BUNDLED':'match'}.get(state,state.lower()),version_status=state,version_ok=ok,version_match=ok,
                expected_version=expected,requires_verification=bool(expected or approved or bundled.is_file()))
    return item


def show(a,skills,receipts,conflicts,target,source):
    if context_only(a.keyword):
        if a.checkpoint:
            import evidence
            evidence.run(a.project.resolve(),a)
        print(json.dumps(dict(status='CONTEXT_REQUIRED',skills=[],approval_granted=False,exit=8))
              if a.strict else '需要有效課程 checkpoint，未核准或啟動任何工作')
        raise SystemExit(8)
    if a.checkpoint and social_plan(a.keyword,skills):
        import evidence
        evidence.run(a.project.resolve(),a)
    if a.checkpoint:
        raise SystemExit('--checkpoint 僅供狀態短指令或 resume 使用')
    try:
        mode,names=select(a.keyword,a.mode,skills,a.platform)
    except NoAuthorization:
        if a.json and not a.explicit_strict:
            print(json.dumps(dict(status='NO_AUTHORIZED_ACTION',skills=[],exit=0)))
            return
        if a.strict:
            print(json.dumps(dict(status='NO_AUTHORIZED_ACTION',skills=[],missing=[],exit=6)))
        else:
            print('未授權任何操作')
        raise SystemExit(6)
    except Ambiguous as exc:
        choices=exc.args[0]
        if a.strict:
            print(json.dumps(dict(status='AMBIGUOUS_ENTRY' if a.json else 'AMBIGUOUS',
                                  candidates=choices,ambiguous=choices,skills=[],missing=[],
                                  missing_optional=[],verification={},exit=3)))
        else:
            print('教學入口有歧義，請指定 --platform',*choices)
        raise SystemExit(3)
    if a.strict:
        required=dict(x.split('=',1) for x in a.require_version)
        approved=dict(x.split('=',1) for x in a.allow_custom)
        evidence={}
        missing,optional,mismatches,unknown=[],[],[],[]
        for name in dict.fromkeys(names+list(required)+list(approved)):
            pinned=name in required or name in approved
            if name=='助手' and not pinned:
                continue
            item=verify_skill(name,receipts.get(name),target,source,required.get(name),approved.get(name))
            evidence[name]=item
            if (name in ('vmax-social-slides','vmax-social-teaching') and name in skills
                    and SOCIAL_MARK in skills[name][1]):
                workflow = target.parent/'core/governance/social-studies-workflow.md'
                try:
                    body = workflow.read_text(encoding='utf-8')
                except (OSError, UnicodeError):
                    body = ''
                if body:
                    import hashlib
                    item['workflow_sha256'] = hashlib.sha256(body.encode('utf-8')).hexdigest()
                if not all(k in body for k in ('COURSE_REVIEW','REPRESENTATIVE_REVIEW','BATCH')):
                    item['missing_dependency'] = workflow.name
                    missing.append(name)
                    continue
            if not item['loaded']:
                advisory=(name=='bee-slide-layout' and a.json and not a.explicit_strict)
                (optional if (name in OPTIONAL-EXTERNAL or advisory) and not pinned else missing).append(name)
            elif not re.sub(r'(?m)^#+[^\n]*','',skills[name][1]).strip():
                item['loaded']=False
                if a.explicit_strict or pinned:
                    missing.append(name)
            elif item['version_ok'] is False:
                mismatches.append(name)
            elif item['version_ok'] is None and item['requires_verification']:
                unknown.append(name)
        if missing:
            status,code='MISSING',1
        elif any(n in evidence for n in conflicts.values()):
            status,code='CONFLICT',5
        elif mismatches:
            status,code='VERSION_MISMATCH',4
        elif unknown:
            status,code='VERSION_UNKNOWN',7
        else:
            status,code='READY',0
        if a.json:
            status={'READY':'OK','MISSING':'MISSING_REQUIRED'}.get(status,status)
        integrated = {n for n in names if n in ('vmax-social-teaching','vmax-social-slides')
                      and n in skills and SOCIAL_MARK in skills[n][1]}
        plan = social_plan(a.keyword,skills) if any(n.startswith('vmax-social-') or
                    n in ('vmax-review','vmax-project') for n in names) else None
        print(json.dumps(dict(**({'social':plan} if plan else {}),status=status,mode=mode,skills=names,missing=missing,ambiguous=[],
                              exit=code,external_dependencies=[n for n in names if n in EXTERNAL and n not in integrated],missing_optional=optional,verification=evidence,evidence=evidence,
                              conflicts=conflicts,mismatches=mismatches,unknown=unknown),ensure_ascii=False))
        raise SystemExit(code)
    if mode=='訪談' and names[0] in skills:
        print(names[0])
        return
    print(mode,'｜',' → '.join(names))
    missing=False
    for n in names:
        if n not in skills and n!='助手':
            print('未偵測到',n,'請核對目錄或提供技能原文')
            if n not in OPTIONAL or n in EXTERNAL and len(names)==1 and n!='bee-slide-layout':
                missing=True
    if missing:
        raise SystemExit(1)
