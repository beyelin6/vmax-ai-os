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
    plan = social_plan(goal,skills)
    if plan:
        if plan['intent'] == 'audit':
            return [goal],[]
        return [],production(goal,skills,platform)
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


SOCIAL_SKILLS = ('vmax-social-teaching', 'vmax-social-slides')
BOOK = r'(?:[三四五六3456](?:年級)?[上下](?:學期|冊)?|第[一二三四五六七八1-8]冊)'
UNIT = r'第[一二三四五六七八九十0-9]+單元'
TITLE = r'家鄉(?:的|好味道|探索|生活|產業|地圖)|我的家鄉|生產與消費|消費與生產|居民與環境|臺灣的歷史|地方自治'
NEG = r'沒有要|不更動|不要動|不動|不修改|不改|不處理|不變更|不碰|勿動|別動|不要|不用|不做|不必|無須|不需(?:要)?|請勿|禁止|排除|不含|不產出|不製作|不生成|勿做|不修'
ONLY = r'只(?:要|做|需|製作|產出|生成|給|修|改)|僅(?:需|做|製作|產出|修|改)'
PRODUCT = re.compile(r'(?P<lyrics>(?:複習歌|歌曲|教學歌)?(?:的)?歌詞)|'
                     r'(?P<mv>(?:歌曲|複習歌|教學歌)?\s*MV|音樂錄影帶|歌曲影片)|'
                     r'(?P<song>歌曲|複習歌|教學歌|音檔|作曲)|'
                     r'(?P<worksheet>學習單)|(?P<knowledge>知識(?:庫|母體)?)|'
                     r'(?P<slides>簡報|投影片|逐頁稿|PPTX?|Slides|轉圖)', re.I)
PAGE = re.compile(r'(?<![a-z0-9])P\s*(\d+)(?![a-z0-9])|第\s*(\d+)\s*頁', re.I)


def natural_subject(text):
    # Natural science is frequently abbreviated to 自然 before a book/unit/product.
    # Do not mistake descriptions of a social-studies natural environment for a subject.
    return bool(re.search(r'自然科|自然\s*(?=' + BOOK + r'|' + UNIT +
                          r'|課(?:本|程)|教材|簡報|投影片|學習單)', text))


def social_subject(text):
    if natural_subject(text) or re.search('國語|國文|高中|國中|社會科學(?!習)|社會情緒|數學|英語', text):
        return False
    return bool(re.search('社會|歷史|地理|公民|'+TITLE, text) or
                (re.search(BOOK,text) and re.search(UNIT,text)))


def requested(query):
    """Restrictions apply to coordinated lists, with an explicit verb resetting scope."""
    def expand(match):
        lo, hi = map(int,match.groups())
        if not 1 <= lo <= hi <= lo+500:
            raise NoAuthorization
        return '、'.join('P'+str(i) for i in range(lo,hi+1))
    # Keep a trailing refusal with its object before splitting adjacent directives.
    query = re.sub(r'(?:先)?(?:不用|不要|不做|不修|不改|不動|不更動|不修改|不處理|不碰|不變更)(?=\s*(?:[，,。；;！!？?\n]|$))',
                   '不列入',query)
    query = re.sub(r'(?:P|第)\s*(\d{1,5})\s*頁?\s*[-~～至到–]\s*(?:P|第)?\s*(\d{1,5})頁?',
                   expand,query,flags=re.I)
    items, excluded, pages, omit = set(), set(), [], set()
    limited = negative = False
    repair_scope = False
    preserve_page = r'(?:請|其他|並)?保留\s*(?:P\s*\d+|第\s*\d+\s*頁)'
    for part in re.split(r'[，,。；;！!？?\n]|但(?:是)?|改為|改成|同時|並且|(?='+NEG+'|'+ONLY+'|'+preserve_page+r')',query,flags=re.I):
        if not part.strip():
            continue
        # A specifically preserved page is an exclusion, even if an earlier
        # range or repair list included it. It never grants a repair.
        if re.match(preserve_page, part.strip(), re.I):
            omit.update((m[1] or m[2]).lstrip('0') for m in PAGE.finditer(part))
            continue
        only = re.match(ONLY,part.strip())
        if only and not limited:
            limited = True
            items.clear()
            if PAGE.search(part):
                pages.clear()
        if re.match(NEG,part.strip()):
            negative = True
        elif only or re.match(r'(?:請|再|另|並)?(?:做|修|改|製作|提供|產出|生成|保留)',part.strip()):
            negative = False
        if limited and not only and not negative and re.match(r'(?:還有|以及|另外|再|另|並)',part.strip()):
            continue
        found = {m.lastgroup for m in PRODUCT.finditer(part)}
        denied = negative or bool(re.search(r'不列入|保持原樣|維持原樣|保持不變|維持不變|原樣保留',part))
        # An earlier batch range is context only. Narrow repairs to the action clause.
        if not denied and not repair_scope:
            action = re.search(r'局部修|局修|只修|只改|修正|修復|修改|修補|改第|修第|修 *P|改 *P',part,re.I)
            if action:
                repair_scope = True
                if PAGE.search(part,action.start()):
                    pages.clear()
                    part = part[action.start():]
        (excluded if denied else items).update(found)
        if re.search('保留|核准(?:範圍|批次)|範圍為|已核准|已授權',part) and not denied:
            continue
        for m in PAGE.finditer(part):
            value = (m[1] or m[2]).lstrip('0')
            if value and denied:
                omit.add(value)
            elif value and value not in pages:
                pages.append(value)
    return items-excluded, [p for p in pages if p not in omit], excluded


def social_plan(query, skills, *, subject=None):
    """Product requests are suggestions. Only RC1 can verify an existing approval."""
    if subject != 'social' and (not isinstance(skills, dict) or not any(
            n in skills and SOCIAL_MARK in skills[n][1] for n in SOCIAL_SKILLS)):
        return None
    if subject != 'social' and not social_subject(query):
        return None
    wanted, pages, excluded = requested(query)
    review = AUDIT.search(query) and (not CREATE.search(query) or
                                      re.search('只(?:檢查|審查|校對|驗收)',query))
    repair = re.search('局部修|局修|修正|只修|只改|修復|修改|修補|改第|修第|修 *P|改 *P|修圖',query,re.I)
    ppt = 'slides' in wanted and re.search('ppt|slides|既有簡報', query, re.I)
    approved = re.search('已核准|已確認',query) and not re.search('未核准|未確認|尚未',query)
    stage = ('audit' if review else 'repair' if repair else
             'resume' if context_only(query) or re.search('續作|接續|繼續',query) else
             'approved-plan' if approved and (ppt or '逐頁稿' in query) else
             'PPT-source' if ppt else 'new')
    if stage == 'repair' and not pages:
        raise NoAuthorization
    if stage == 'audit':
        wanted.clear()
    elif stage == 'repair' and not wanted and pages:
        wanted.add('slides')
    elif stage == 'new' and not wanted and not excluded and not re.search(NEG+'|'+ONLY,query):
        wanted.add('knowledge')
    if not wanted and stage not in ('resume','audit','repair'):
        raise NoAuthorization
    needs = dict(slides=['selection','slide-script','representatives'],
                 worksheet=['selection'], knowledge=['source'], lyrics=['selection'],
                 song=['selection','lyrics'], mv=['selection','lyrics','audio','PENDING_SOURCE'])
    return dict(subject='social', intent=stage, source_state='PPT' if ppt else
                'script' if '逐頁稿' in query else 'source-required',
                approvals='VERIFY_CHECKPOINT', approval_granted=False,
                requested_pages=pages, dependencies={k:v for k,v in needs.items() if k in wanted},
                direct_conversion_requested=bool(ppt and 'slides' in wanted and
                    re.search('授權|直接轉圖',query) and not re.search('未授權|不授權',query)))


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
        output = plan['intent'] in ('repair', 'approved-plan') and 'slides' in plan['dependencies']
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


def trial_check(target, receipts, names):
    """Trust pins come from the operator, never from project or checkpoint data."""
    import hashlib
    import os
    from pathlib import Path
    import subprocess

    def digest(data):
        return hashlib.sha256(data.replace(b'\r\n',b'\n')).hexdigest()

    def git(root,*args):
        return subprocess.check_output(['git','--no-replace-objects','-C',str(root),*args],stderr=subprocess.DEVNULL)

    import stat

    def linked(path):
        info = path.lstat()
        return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)

    def check_file(path, mode, blob):
        if linked(path) or not path.is_file():
            return False
        if os.name != "nt" and bool(path.stat().st_mode & 0o111) != (mode == "100755"):
            return False
        raw = path.read_bytes()
        if raw == blob:
            return True
        # Only allow checkout LF -> CRLF on text. Binary bytes must match.
        return b"\0" not in blob and b"\r" not in blob and raw == blob.replace(b"\n", b"\r\n")

    def inspect(root, pin, key, changes):
        flags = git(root, "ls-files", "-v", "-z").decode().split("\0")
        hidden = [f[2:] for f in flags if f and f[0] != "H"]
        if hidden:
            changes["index_flags"] = hidden
        if git(root, "config", "--bool", "--get", "--default=false", "core.sparseCheckout").strip() == b"true":
            changes["sparse"] = [str(root)]
        entries = git(root, "ls-tree", "-rz", pin).decode().split("\0")[:-1]
        objects = {}
        for row in entries:
            meta, rel = row.split("\t", 1)
            mode, kind, oid = meta.split()
            if kind != "blob" or mode not in ("100644", "100755"):
                changes.setdefault("mode", []).append(rel)
                continue
            objects[rel] = mode, oid
        raw = subprocess.check_output(["git", "--no-replace-objects", "cat-file", "--batch"],
              cwd=root, input="".join(oid+"\n" for _, oid in objects.values()).encode())
        pos = 0
        for rel, (mode, oid) in objects.items():
            end = raw.index(b"\n", pos)
            size = int(raw[pos:end].split()[2])
            blob = raw[end+1:end+1+size]
            pos = end+size+2
            path = root/rel
            try:
                if (not path.resolve().is_relative_to(root) or
                        any(linked(d) for d in path.parents if d.is_relative_to(root)) or
                        not check_file(path, mode, blob)):
                    changes.setdefault("physical", []).append(rel)
            except OSError:
                changes.setdefault("missing", []).append(rel)
            if rel.startswith("skills/") or (key == "teaching" and rel.startswith("core/")):
                overlay[rel] = mode, blob
        report[key+"_tracked"] = len(entries)

    overlay = {}
    teaching = '7b4c4dc09027d01c9638fe3fa7a29f92090aae60'
    workflow = 'core/governance/social-studies-workflow.md'
    expected = '220d9d144fd86d87c4eb7cc3a414033a294a62af5811f28cd6eaa0d499c1e0c9'
    report = dict(version='2027.3.1', expected_workflow_sha256=expected)
    try:
        base = Path(__file__).resolve().parent
        teach = Path(os.getenv('VMAX_TEACHING_ROOT',base.parent/'teaching')).resolve()
        for key,root in [('os',base),('teaching',teach)]:
            pin = os.getenv('VMAX_SOCIAL_'+key.upper()+'_SHA','')
            actual = git(root,'rev-parse','HEAD').decode().strip()
            report[key+'_sha'] = actual
            if not re.fullmatch('[0-9a-f]{40}',pin):
                return 'VERSION_UNKNOWN',report
            if actual != pin or (key=='teaching' and pin!=teaching):
                return 'VERSION_MISMATCH',report
            tree = git(root,'rev-parse',pin+'^{tree}').decode().strip()
            report[key+'_tree'] = tree
            tree_pin = os.getenv('VMAX_SOCIAL_'+key.upper()+'_TREE')
            if not tree_pin:
                return 'VERSION_UNKNOWN',report
            if tree != tree_pin or Path(git(root,'rev-parse','--show-toplevel').decode().strip()).resolve()!=root:
                return 'VERSION_MISMATCH',report
            # No .gitignore exemption for executable sources. Read-only, including staged changes.
            ignored_cache={'.pytest_cache/v/cache/nodeids','.pytest_cache/v/cache/lastfailed',
                           '.pytest_cache/CACHEDIR.TAG','.pytest_cache/README.md','.pytest_cache/.gitignore'}
            changes={}
            for kind,cmd in [('staged',('diff','--cached','--name-only','-z',pin)),
                             ('unstaged',('diff','--name-only','-z')),
                             ('untracked',('ls-files','--others','-z'))]:
                paths=set(git(root,*cmd).decode().split('\0'))-{''}
                if kind=='untracked':
                    report[key+'_ignored_cache']=sorted(paths & ignored_cache)
                    paths-=ignored_cache
                if paths:
                    changes[kind]=sorted(paths)
            inspect(root, pin, key, changes)
            if changes:
                report['dirty']={key:changes}
                return 'VERSION_MISMATCH',report
        # Only a complete, pinned Teaching + OS skill mirror may stand in for the checkout.
        if target.absolute() != teach/"skills":
            folder = target.absolute().parent
            bad = []
            if target.name != "skills" or folder.resolve() != folder or linked(folder):
                bad.append(str(target))
            seen = set()
            for sub in ("skills", "core"):
                top = folder/sub
                if linked(top):
                    bad.append(sub)
                    continue
                for directory, dirs, files in os.walk(top, onerror=lambda e: bad.append(str(e))):
                    for name in dirs + files:
                        path = Path(directory)/name
                        rel = path.relative_to(folder).as_posix()
                        if linked(path):
                            bad.append(rel)
                            if name in dirs:
                                dirs.remove(name)
                        elif name in files:
                            seen.add(rel)
                            if rel not in overlay or not check_file(path, *overlay[rel]):
                                bad.append(rel)
            bad.extend(sorted(set(overlay)-seen))
            if bad:
                report["dirty"] = {"target": bad}
                if any(not receipts.get(name, {}).get("version") for name in names):
                    return "VERSION_UNKNOWN", report
                return "VERSION_MISMATCH", report
        for filename in ('routing.py','support.py','evidence.py','vmax.py'):
            if digest((base/filename).read_bytes()) != digest(git(base,'show','HEAD:'+filename)):
                return 'VERSION_MISMATCH',report
        data = (target.parent/workflow).read_bytes()
        report['workflow_sha256'] = digest(data)
        if report['workflow_sha256'] != expected or digest(git(teach,'show',teaching+':'+workflow)) != expected:
            return 'VERSION_MISMATCH',report
        for name in names:
            item = receipts.get(name,{})
            ref = digest(git(teach,'show',teaching+':skills/'+name+'/SKILL.md'))
            if not item.get('version'):
                return 'VERSION_UNKNOWN',report
            if item['version'] != report['version'] or item.get('normalized_sha256') != ref:
                return 'VERSION_MISMATCH',report
        return 'MATCH',report
    except (OSError,UnicodeError,subprocess.SubprocessError):
        return 'VERSION_UNKNOWN',report


def checkpoint_route(a,skills,target,receipts):
    import evidence
    root = a.project.resolve()
    try:
        cp = evidence.latest(root,a.checkpoint,None)
        metadata = [cp,cp['state']]
        metadata.extend(d for d in (cp.get('course'),cp.get('metadata')) if isinstance(d,dict))
        subjects = {str(d['subject']).lower() for d in metadata if d.get('subject')}
        social = {'social','social_studies','social-studies','social studies','社會科','社會'}
        title = ' '.join(str(d.get(k,'')) for d in metadata for k in
                         ('lesson_id','lesson_title','course_title','course_name','book','unit'))
        if not subjects and (natural_subject(title) or re.search('國語|國文|數學|英語',title)):
            subjects.add('other')
        if not (subjects & social or (not subjects and (social_subject(title) or social_subject(a.keyword)))):
            if context_only(a.keyword) and not subjects & social:
                evidence.run(root,a)
            raise evidence.Invalid('WRONG_SUBJECT')
        evidence.require(not subjects-social and not natural_subject(a.keyword) and not re.search('國語|國文|數學|英語',a.keyword),'WRONG_SUBJECT')
        plan = social_plan(a.keyword,skills,subject='social')
        result = evidence.resume(root,a.checkpoint,cp['lesson_id'])
        evidence.require(result['revision']==cp['revision'],'CHECKPOINT_CONFLICT')
        result.update(social=plan,skills=['vmax-project'],approval_granted=False)
        if a.strict:
            state,receipt = trial_check(target,receipts,SOCIAL_SKILLS)
            result['trial']=receipt
            if state != 'MATCH':
                result['status']=state
        if plan['intent'] != 'resume' and plan['intent'] != 'repair':
            for key in ('pending','repair','recover','verified','blocked'):
                result.pop(key,None)
        if context_only(a.keyword) and '確認' in a.keyword and result['status'] in ('READY','NEW','REPAIR','COMPLETE'):
            result['status']='CONFIRMATION_SCOPE_REQUIRED'
        if plan['intent']=='repair':
            ids = cp.get('continuous_run',{}).get('authorized_page_ids',[])
            requested_ids = []
            for number in plan['requested_pages']:
                matches = [pid for pid in ids if re.fullmatch('P0*'+number,pid,re.I)]
                evidence.require(len(matches)==1,'SCOPE_MISMATCH')
                requested_ids.extend(matches)
            evidence.require(requested_ids and 'slides' in plan['dependencies'],'SCOPE_REQUIRED')
            for key in ('pending','repair','recover','verified','blocked'):
                result[key] = [v for v in result.get(key,[]) if v in requested_ids]
            result['requested_page_ids']=requested_ids
            if result.get('scope') == 'authorized_pages':
                result['scope']='requested_pages'
    except (NoAuthorization,evidence.Invalid,KeyError,ValueError,TypeError,AttributeError,OSError,RuntimeError,ImportError):
        result=dict(status='BLOCKED',approval_granted=False,skills=[])
    code = 0 if result['status'] in ('READY','REPAIR','COMPLETE','NEW') else 1
    result['exit']=code
    print(json.dumps(result,ensure_ascii=False))
    raise SystemExit(code)


def show(a,skills,receipts,conflicts,target,source):
    if a.checkpoint:
        checkpoint_route(a,skills,target,receipts)
    if context_only(a.keyword):
        print(json.dumps(dict(status='CONTEXT_REQUIRED',skills=[],approval_granted=False,exit=8))
              if a.strict else '需要有效課程 checkpoint，未核准或啟動任何工作')
        raise SystemExit(8)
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
        trial = {}
        plan = social_plan(a.keyword,skills) if any(n.startswith('vmax-social-') or
                    n in ('vmax-review','vmax-project') for n in names) else None
        modules = [n for n in names if n in SOCIAL_SKILLS]
        if plan and not modules:
            modules = ['vmax-social-teaching']
        if modules and not missing:
            trust,trial = trial_check(target,receipts,modules)
            if trust == 'VERSION_MISMATCH':
                mismatches.extend(n for n in modules if n not in mismatches)
            elif trust == 'VERSION_UNKNOWN':
                unknown.extend(modules)
            else:
                for n in modules:
                    if n not in evidence:
                        continue
                    evidence[n].update(version_status='MATCH',version_state='match',
                                       version_ok=True,version_match=True)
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
        print(json.dumps(dict(**({'trial':trial} if trial else {}),**({'social':plan} if plan else {}),status=status,mode=mode,skills=names,missing=missing,ambiguous=[],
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
