import core
"""VMAX 1.9.2 — offline project tools."""
import argparse,os,re
import sys

for stream in (sys.stdout,sys.stderr):
    if hasattr(stream,'reconfigure'):
        stream.reconfigure(encoding='utf-8')
from pathlib import Path
import shutil
import tempfile
import learning

source = Path(__file__).resolve().parent / 'skills'
parser = argparse.ArgumentParser(description=f'VMAX {core.TOOL_VERSION} 離線管理')
parser.add_argument('action', choices=['version','verify-delivery','unlock','check','install','find','stats','learn','health','route','list','add','export','receive','dashboard','weekly','draft','restore','score','index','search','profile','conflicts','sync','panel','rank','journal','workflows','portrait','recommend','flow','retro','use','plan','done','resume','graph','maintain','discover','doctor','interview','recall','backup','recover'])
parser.add_argument('project', type=Path)
parser.add_argument('keyword', nargs='?', default='')
parser.add_argument('--checkpoint',help='專案內的 checkpoint JSON 或單一課程版本目錄')
parser.add_argument('--skills-dir', type=Path, help='指定已有的技能目錄，例如 Muse')
parser.add_argument('--apply',action='store_true')
parser.add_argument('--confirm-contact',action='store_true',help='確認以明文保存電話或 Email')
parser.add_argument('--output')
parser.add_argument('--reveal',action='store_true',help='顯示查詢中的敏感原文')
parser.add_argument('--slug',help='草稿英文短名，例如 map-legend')
parser.add_argument('--mode',choices=['quick','deep','auto'],default='auto')
def platform_name(value):
    name=value.strip().lower()
    if name=='vmax-teaching-skills':
        return 'generic'
    return name.removeprefix('vmax-teaching-skills-')

parser.add_argument('--platform',type=platform_name,default=os.environ.get('VMAX_PLATFORM') or 'auto',
                    choices=['auto','generic','vmax-chinese-teaching','chatgpt','chatgpt-work','codex','gemini','antigravity','claude'])
parser.add_argument('--strict',action='store_true',help='route 輸出 JSON 與必要技能驗證結果')
parser.add_argument('--allow-custom',action='append',default=[],metavar='NAME=SHA256')
parser.add_argument('--require-version',action='append',default=[],metavar='NAME=VERSION')
parser.add_argument('--retest',action='store_true',help='確認 learn 追加同任務的新結果')
parser.add_argument('--json',action='store_true',help='以 JSON 輸出結構化檢查或路由結果')
args = parser.parse_args()
if args.strict and args.action not in ('route','health'):
    parser.error('--strict 僅供 route 或 health 使用')
args.explicit_strict=args.strict
if args.json and args.action!='route':
    parser.error('--json 僅供 route 使用')
if args.json:
    args.strict=True
if any(not re.fullmatch(r'[a-z0-9-]+=[0-9a-fA-F]{64}',x) for x in args.allow_custom):
    parser.error('客製版本格式 NAME=SHA256')
for pins in (args.allow_custom,args.require_version):
    if len({x.partition('=')[0] for x in pins})!=len(pins):
        parser.error('同一技能不得重複指定版本條件')
if (args.require_version or args.allow_custom) and (not args.strict or args.action!='route'):
    parser.error('--require-version 需要 --strict')
if any(not re.fullmatch(r'[a-z0-9-]+=[^=]+',x) for x in args.require_version):
    parser.error('版本格式 NAME=VERSION')
if args.slug is not None and args.action!='draft':
    parser.error('--slug 僅供 draft 使用')
if args.retest and args.action!='learn':
    parser.error('--retest 僅供 learn 使用')
if args.action in ('add','receive','export','route','verify-delivery','resume') and not args.keyword:
    parser.error('請指定資料')
if args.action=='export' and not args.output:
    parser.error('請指定 --output')
root = args.project.resolve(strict=True)
if not root.is_dir():
    parser.error('請指定專案資料夾')

if args.checkpoint and args.action not in ('resume','route','plan'):
    parser.error('--checkpoint 僅供 plan、resume 或狀態查詢')
if args.action=='version':
    import json,evidence
    def first(path):
        return path.read_text(encoding='utf8').splitlines()[0] if path.is_file() else None
    print(json.dumps(dict(tools=core.TOOL_VERSION,lock=core.LOCK_VERSION,router=core.ROUTER_VERSION,
                          teaching=first(evidence.TEACH/'VERSION'),manifest=first(evidence.TEACH/'V-MAX_MANIFEST.md'))))
    sys.exit(0)
if args.action=='verify-delivery' or (args.action=='resume' and args.checkpoint):
    import evidence
    evidence.run(root,args)

def update():
    target = (args.skills_dir.resolve(strict=True) if args.skills_dir
              else root / '.agents' / 'skills')
    backup = None
    for src in sorted(source.glob('vmax-*/SKILL.md')):
        dest = target / src.relative_to(source)
        if any(p.is_symlink() for p in [dest, dest.parent, target, target.parent]):
            print('跳過連結',dest)
            continue
        if dest.exists():
            if core.same_text(dest.read_bytes(),src.read_bytes()):
                print('一致',dest)
                continue
            if not any(core.same_text(dest.read_bytes(),b.read_bytes()) for b in (source.parent/'baseline'/src.parent.name).glob('*.txt')):
                print('保留自訂或未知版本',dest)
                continue
            print('可升級至目前隨附版本',dest)
            if args.action == 'install':
                if not backup:
                    backup = Path(tempfile.mkdtemp(prefix='vmax-backup-',dir=root))
                    print('備份',backup)
                shutil.copyfile(dest,backup/(src.parent.name+'.txt'))
                core.replace_bytes(dest,src.read_bytes())
        else:
            print('可新增',dest)
            if args.action == 'install':
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as f:
                    f.write(src.read_bytes())
        if args.action == 'install':
            if dest.read_bytes()!=src.read_bytes():
                raise IOError(dest)
            print('已驗證',dest)

def notes():
    if args.action=='learn':
        return learning.learn(root/'vmax-notes',args)
    if args.action=='find':
        count = 0
        for name in ['methods','preferences']:
            path = root/'vmax-notes'/(name+'.md')
            if path.is_symlink() or path.parent.is_symlink() or not path.is_file():
                continue
            for i,line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1):
                if args.keyword.casefold() in line.casefold():
                    print(path.name,i,core.display(line,args))
                    count += 1
        if not count:
            print('查無紀錄')
        return
    groups,_,_ = learning.read(root/'vmax-notes'/'methods.md')
    for method,tasks in groups.items():
        good,changes,stop,eligible = learning.metrics(list(tasks.values()))
        method=core.display(method,args)
        if stop:
            print(method,'暫停推薦')
            continue
        print(method,'成功',len(good),'改進',len(changes),
              '可提案' if eligible else '繼續累積')
    if not groups:
        print('尚無有效方法紀錄')

with core.memory_access(root,args):
    if args.action=='unlock':
        core.unlock(root,args)
    elif args.action in ('discover','doctor','interview','recall','backup','recover','route'):
        import support
        support.run(root,args,source)
    elif args.action in ('plan','done','resume','graph','maintain'):
        import project
        project.run(root,args)
    elif args.action in ('panel','rank','journal','workflows','portrait','recommend','flow','retro','use'):
        import evolve
        evolve.run(root,args,source)
    elif args.action in ('index','search','profile','conflicts','sync'):
        import bridge
        bridge.run(root,args)
    elif args.action in ('dashboard','weekly','draft','restore','score'):
        import insights
        insights.run(root,args,source)
    elif args.action=='health':
        core.health(args.skills_dir or root/'.agents'/'skills',source,strict=args.strict)
        update()
    elif args.action in ('list','add','export','receive'):
        core.ledger(root,args)
    elif args.action in ('check','install'):
        update()
    elif args.action=='find' and not args.keyword.strip():
        parser.error('請提供搜尋詞')
    else:
        notes()
