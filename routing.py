"""Offline suggestions. No skill execution."""
import os
import re

# External production helpers can fall back to the assistant. Course entry
# points and the bundled workflow skills must be discoverable before use.
OPTIONAL = {'助手', 'vmax-social-teaching', 'parents-day-architect', 'high-school-review-notes',
            'vmax-design', 'vmax-social-slides', 'bee-slide-layout', 'compress-teaching-pdf'}
NO_CREATE = re.compile(r'(?:不要|不用|不必|不需(?:要)?|無需|無須|請勿|禁止|勿)\s*(?:再|重新)?(?:製作|重製|產出|建立|設計|修改|更動|改寫)')
AUDIT_ONLY_CLAUSE = re.compile(r'只(?:要|需)?(?:檢查|審查|校對|驗收|審核)|不重製')
CREATE = re.compile('製作|重製|產出|建立|設計|修改|更動|改寫')

PLATFORM_ENTRIES = {
    'antigravity': 'vmax-teaching-skills-antigravity',
    'codex': 'vmax-teaching-skills-codex',
    'gemini': 'vmax-teaching-skills-gemini',
    'claude': 'vmax-teaching-skills-claude',
    'chatgpt': 'vmax-teaching-skills-chatgpt-work',
    'chatgpt-work': 'vmax-teaching-skills-chatgpt-work',
}

def resolve_chinese_entry(skills, platform=None):
    plat = (platform or os.getenv('VMAX_PLATFORM') or '').strip().lower()
    if plat:
        if plat in PLATFORM_ENTRIES:
            return PLATFORM_ENTRIES[plat], []
        if plat.startswith('vmax-teaching-skills') or plat == 'vmax-chinese-teaching':
            return plat, []
    launchers = [v for v in dict.fromkeys(PLATFORM_ENTRIES.values()) if v in skills]
    if len(launchers) == 1:
        return launchers[0], []
    if len(launchers) > 1:
        return None, launchers
    for fallback in ('vmax-teaching-skills', 'vmax-chinese-teaching'):
        if fallback in skills:
            return fallback, []
    return 'vmax-teaching-skills', []

def allowed_work(goal):
    if not NO_CREATE.search(goal) and not AUDIT_ONLY_CLAUSE.search(goal):
        return goal
    # Prohibitions or audit-only clauses must not erase separately requested deliverables.
    clauses = re.split(r'[，。！？,!?；;\n]|但是|但|改為|改成', goal)
    return '，'.join(
        c for c in clauses
        if CREATE.search(c) and not NO_CREATE.search(c) and not AUDIT_ONLY_CLAUSE.search(c)
    )

def audit_only(goal):
    if NO_CREATE.search(goal) or AUDIT_ONLY_CLAUSE.search(goal):
        return not allowed_work(goal)
    return False

def production(goal, skills=None, platform=None):
    if audit_only(goal):
        return []
    goal = allowed_work(goal)
    def has(pattern):
        return re.search(pattern, goal, re.I)
    if has('親師手冊|班級手冊') and has('美化|美編|重排|排版'):
        return [('整理手冊版面', 'vmax-education-document-design')]
    social = has('社會|歷史|地理|公民')
    actions = []
    if has('國語'):
        entry, ambiguous = resolve_chinese_entry(skills or {}, platform)
        actions.append(('製作國語教材', entry if entry else ('AMBIGUOUS', ambiguous)))
    elif social:
        actions.append(('整理內容與出處', 'vmax-social-teaching'))
    if has('家長日'):
        actions.append(('規劃家長日', 'parents-day-architect'))
    if has('講義|複習|學習單'):
        actions.append(('製作講義與答案', 'high-school-review-notes' if has('高中') else '助手'))
    if has('品牌|視覺設計|海報'):
        actions.append(('套用品牌視覺', 'vmax-design'))
    if has('簡報|投影片|PPT') and not has('國語'):
        actions.append(('製作簡報並試放', 'vmax-social-slides' if social else 'bee-slide-layout'))
    if has('壓縮'):
        actions.append(('壓縮並核對檔案', 'compress-teaching-pdf'))
    return actions

def select(query, mode, skills, platform=None):
    def has(pattern):
        return re.search(pattern, query, re.I)
    interview = r'(?:grill|訪談|挑戰假設|找盲點)'
    opt_out = r'不要|不需|無需|無須|不須|免|跳過|不用|不必|請勿'
    # Only a clause mentioning an interview changes the previous decision.
    requested = False
    for clause in re.split(r'[，。！？、,!?；;\n]|但是|但|不過|改為|改成', query):
        match = re.search(interview, clause, re.I)
        if match:
            requested = not re.search(opt_out, clause[:match.start()])
    if requested:
        return '訪談', ['vmax-grill']
    only = audit_only(query)
    audit = has('檢查|審查|校對|驗收|審核|品管')
    actions = [] if only or (audit and not CREATE.search(allowed_work(query))) else production(query, skills=skills, platform=platform)
    if mode == 'auto':
        mode = 'deep' if has('深度|專案|接續') or (len(actions) > 1 and not has('快速')) else 'quick'
    names = []
    if mode == 'deep' and actions or has('專案|接續|繼續|關聯圖|維護|任務規劃'):
        names.append('vmax-project')
    ambiguous = []
    for _, target_skill in actions:
        if isinstance(target_skill, tuple) and target_skill[0] == 'AMBIGUOUS':
            ambiguous.extend(target_skill[1])
        else:
            names.append(target_skill)
    explicit = [n for n in re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)+', query)
                if n in skills and n not in ('vmax-router', 'vmax-grill')]
    if explicit and not only:
        names = explicit + [n for n in names if n == 'vmax-project']
    for n, pattern in [('health', '健檢|技能衝突|版本|盤點|依賴'), ('review', '試題|品管|審查|校對|驗收|審核'),
                       ('bridge', '交接比對|關聯搜尋|偏好衝突|同步'), ('memory', '記憶整理|整理記憶|去重'),
                       ('ledger', '記住|錯誤原因|分層|保存|移轉'), ('learning', '改善方法|主動學習|累積方法'),
                       ('insights', '週報|儀表板|還原|成功率|技能草稿'), ('evolve', '復盤|工作流程|記憶評分|改善日誌|控制面板|技能推薦|偏好摘要')]:
        if has(pattern) or (n == 'review' and ((audit and 'vmax-health' not in names) or (mode == 'deep' and actions))):
            names.append('vmax-' + n)
    if not names and not ambiguous:
        for n, (desc, _) in skills.items():
            if not n.startswith('vmax-') and any(t in desc for t in re.findall('[一-鿿]{3}', query)):
                names.append(n)
                break
    ordered = list(dict.fromkeys(names or (['vmax-router'] if not ambiguous else [])))
    if ambiguous:
        ordered.append(('AMBIGUOUS', ambiguous))
    return ('深度' if mode == 'deep' else '快速'), ordered

def show(a, skills, target=None, source=None):
    import json
    platform = getattr(a, 'platform', None)
    use_json = getattr(a, 'json', False)
    mode, raw_names = select(a.keyword, a.mode, skills, platform=platform)
    ambiguous = []
    names = []
    for item in raw_names:
        if isinstance(item, tuple) and item[0] == 'AMBIGUOUS':
            ambiguous.extend(item[1])
        else:
            names.append(item)

    if mode == '訪談' and names == ['vmax-grill'] and names[0] in skills and not use_json:
        print(names[0])
        return

    missing_required = []
    missing_optional = []
    version_mismatches = []
    verification = {}
    strict = getattr(a, 'strict', False)
    for n in names:
        if n == '助手':
            continue
        skill_file = (target / n / 'SKILL.md') if target else None
        exists = bool(skill_file and skill_file.is_file())
        discovered = n in skills
        version_ok = None
        version_state = 'unknown'
        if exists and source and (source / n / 'SKILL.md').is_file():
            actual = skill_file.read_bytes().replace(b'\r\n', b'\n')
            expected = (source / n / 'SKILL.md').read_bytes().replace(b'\r\n', b'\n')
            if actual == expected:
                version_ok = True
                version_state = 'match'
            else:
                baselines = list((source.parent / 'baseline' / n).glob('*.txt')) if (source.parent / 'baseline' / n).is_dir() else []
                if any(actual == b.read_bytes().replace(b'\r\n', b'\n') for b in baselines):
                    version_ok = False
                    version_state = 'mismatch'
                    if n not in OPTIONAL:
                        version_mismatches.append(n)
                else:
                    version_ok = None
                    version_state = 'custom'
        verification[n] = {
            'discovered': discovered,
            'exists': exists,
            'version_ok': version_ok,
            'version_state': version_state,
            'loaded': False,
            'executed': False,
        }
        if not discovered:
            if n in OPTIONAL:
                missing_optional.append(n)
            else:
                missing_required.append(n)

    if ambiguous:
        status = 'AMBIGUOUS_ENTRY'
    elif missing_required:
        status = 'MISSING_REQUIRED'
    elif strict and version_mismatches:
        status = 'VERSION_MISMATCH'
    else:
        status = 'OK'

    if use_json:
        print(json.dumps({
            'status': status,
            'mode': mode,
            'skills': names,
            'missing': missing_required,
            'missing_optional': missing_optional,
            'version_mismatches': version_mismatches,
            'ambiguous': ambiguous,
            'verification': verification,
        }, ensure_ascii=False))
    else:
        if names:
            print(mode, '｜', ' → '.join(names))
        if ambiguous:
            print('存在多個國語教學入口，存在歧義，請指定 --platform：', ', '.join(ambiguous))
        for n in missing_required + missing_optional:
            print('未偵測到', n, '請核對目錄或提供技能原文')
        if strict:
            for n in version_mismatches:
                print('版本不符', n, '請升級至現行版本')

    if ambiguous:
        raise SystemExit(2)
    if missing_required:
        raise SystemExit(1)
    if strict and version_mismatches:
        raise SystemExit(3)
