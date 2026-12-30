"""Run on synthetic assets only. Usage: python benchmarks/reliability/visual_benchmark.py NEW_DIR"""
import json
import sys
import traceback
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw
from benchmark_1_2 import Lab

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import visual_precision as v

D = Path(sys.argv[1]).resolve()
D.mkdir(parents=True, exist_ok=False)
style = dict(size=192, color='#165569', common='#be542d', locale='zh-TW', gap=56)
data = dict(style, text='趾址扯', readings=['ㄓˇ', 'ㄓˇ', 'ㄔㄜˇ'])
paper = '#fff8e9'
outputs = {}
checks = []


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def deny(fn, reason):
    try:
        fn()
    except v.Invalid as exc:
        need(str(exc) == reason, str(exc))
        return
    raise AssertionError('allowed '+reason)


def digest(name):
    return v.sha((D/name).read_bytes())


def render(q, name):
    tile, boxes = v.render(q)
    tile.save(D/(name+'.png'))
    v.save_json(D/(name+'.json'), dict(spec=q, boxes=boxes))
    return tile, boxes


def fixture():
    # Same offset as third annotated glyph. The wrong tone is intentional.
    sheet = Image.new('RGB', (2560, 1440), paper)
    layer, _ = v.render(dict(data, readings=['ㄓˇ', 'ㄓˇ', 'ㄔㄜˋ']))
    sheet.paste(layer, (780, 620), layer)
    sheet.save(D/'synthetic.png')
    box = [1468, 620, 1756, 812]
    mask = Image.new('L', sheet.size)
    mask.paste(255, box)
    mask.save(D/'allowed.png')
    Image.new('RGB', (288, 192), paper).save(D/'plate.png')
    q = dict(style, lesson_id='SYNTHETIC-L08', page_id='P32', version='sample-1',
             new_version='sample-2', reason='synthetic tone regression', mode='replace',
             source='synthetic.png', source_sha256=digest('synthetic.png'), box=box,
             plate='plate.png', plate_sha256=digest('plate.png'), mask='allowed.png',
             mask_sha256=digest('allowed.png'), old='扯 ㄔㄜˋ', text='扯', readings=['ㄔㄜˇ'])
    m = v.parse((v.TEACH/'core/schemas/vmax/examples/output-manifest.example.json').read_bytes())
    m.update(lesson_id=q['lesson_id'], version=q['version'], status='DRAFT',
             teacher_confirmation_status='NOT_REVIEWED')
    m['outputs'][0].update(output_id='P32', affected_slides=['P32'], format='PNG',
                           asset_ref=q['source'], sha256=q['source_sha256'], status='BLOCKED', platform='LOCAL')
    v.save_json(D/'source-manifest.json', m)
    q.update(manifest='source-manifest.json', manifest_sha256=digest('source-manifest.json'))
    return q


def run(q, name, authorize=True):
    request = name+'.json'
    auth = name+'-scope.json'
    v.save_json(D/request, q)
    v.save_json(D/auth, dict(fixture=True, operation='LOCAL_PAGE_PATCH', scope=q,
                             request_sha256=digest(request), result='APPROVED' if authorize else 'PENDING'))
    return v.patch(D, request, auth, D/name)


def case(fn):
    checks.append(fn)
    return fn


@case
def VP01():
    a, b = render(data, 'phonetics')
    need(''.join(x['char'] for x in b) == '趾ㄓˇ址ㄓˇ扯ㄔㄜˇ', 'order')
    for item in b:
        x, y, r, bottom = item['box']
        if item['role'] == 'text':
            edge = r
        else:
            need(x >= edge, 'not on right')
        if item['role'] == 'sound':
            last = item['box']
        if item['role'] == 'tone':
            need(x >= last[2] and y < last[1]+(last[3]-last[1])/2, 'tone anchor')
    return dict(ink_boxes=len(b))


@case
def VP02():
    q = dict(size=156, text='詩茶水\n畫的花', readings=['ㄕ','ㄔㄚˊ','ㄕㄨㄟˇ','ㄏㄨㄚˋ','ㄉㄜ˙','ㄏㄨㄚ'],
             confirmed=True, context='explicit benchmark readings', leading=26, gap=34)
    layer, b = render(q, 'tones')
    bg=Image.new('RGB',layer.size,paper)
    bg.paste(layer,mask=layer)
    bg.save(D/'tone-preview.png')
    need(''.join(i['char'] for i in b) == '詩ㄕ茶ㄔㄚˊ水ㄕㄨㄟˇ畫ㄏㄨㄚˋ的ㄉㄜ˙花ㄏㄨㄚ', 'tone text')
    for i, item in enumerate(b):
        x,y,r,t = item['box']
        for other in b[:i]:
            l,u,h,d = other['box']
            need(x >= h or r <= l or y >= d or t <= u, 'overlap')
        if item['role'] == 'tone':
            need(x >= b[i-1]['box'][2] and y < b[i-1]['box'][1]+15, 'tone position')
        if item['role'] == 'sound' and b[i-1]['role']=='sound':
            need(y >= b[i-1]['box'][3], 'order')
    for bad in ('A', 'ア', 'ㄓˇˇ', 'ㄅㄅㄅㄅ'):
        deny(lambda: v.split_sound(bad), 'INVALID_BOPOMOFO')


@case
def VP03():
    for sound in ('ㄇㄚ˙','ㄗ˙','ㄏㄨㄚ˙'):
        _, b = v.render(dict(text='媽' if sound=='ㄇㄚ˙' else '子' if sound=='ㄗ˙' else '花',
                             readings=[sound], size=168, context='geometry only', confirmed=True))
        need(b[-1]['role']=='neutral' and b[-1]['box'][3] <= b[1]['box'][1], 'neutral')


@case
def VP04():
    q = dict(text='行',size=144,readings=['ㄏㄤˊ'])
    deny(lambda:v.render(q), 'CONFIRM_READING')
    for ctx, sound in [('銀行','ㄏㄤˊ'),('行走','ㄒㄧㄥˊ')]:
        _, b = v.render(dict(q, context=ctx, confirmed=True, readings=[sound]))
        need(''.join(i['char'] for i in b[1:])==sound,'wrong context')


@case
def VP05():
    deny(lambda:v.render(dict(data,locale='ja-JP')), 'TW_FONT_REQUIRED')
    deny(lambda:v.face(D/'missing.ttf','zh-TW'), 'TW_FONT_REQUIRED')
    deny(lambda:v.face(Path(__file__),'zh-TW'), 'FONT_NOT_REVIEWED')
    deny(lambda:v.glyph(chr(0x10ffff),144), 'MISSING_GLYPH')
    return dict(font=v.KAI, locale='zh-TW')


@case
def VP06():
    plain = dict(data)
    del plain['common']
    alpha = v.render(plain)[0].getchannel('A')
    tile = Image.open(D/'phonetics.png')
    need(not v.delta(tile.getchannel('A'),alpha).getbbox(), 'shape changed')
    for i,c in enumerate('趾址扯'):
        a = v.glyph(c,192)
        common = v.component(c,a)
        need(common.getbbox() and common.histogram()[255] < a.width*a.height, 'invalid selection')
        common.save(D/f'component-{i}.png')
    deny(lambda:v.reference('字'), 'COMPONENT_UNAVAILABLE')


@case
def VP07():
    q = fixture()
    outputs['q'] = q
    r = run(q,'patch')
    corrected = Image.open(D/'patch/patched.png')
    a = corrected.crop((750,584,1790,848))
    a.save(D/'sample.png')
    expected = Image.new('RGB', a.size, paper)
    layer = Image.open(D/'phonetics.png')
    expected.paste(layer,(30,36),layer)
    need(not v.delta(expected,a).getbbox(),'not expected correction')
    before = Image.open(D/'synthetic.png')
    difference = v.delta(before,corrected)
    need(difference.crop((1468,620,1718,812)).getbbox() is None, 'non-tone ink changed')
    return dict(changed=r['changed'],sha256=r['output']['asset_sha256'])


@case
def VP08():
    a = Image.open(D/'synthetic.png')
    b = Image.open(D/'patch/patched.png')
    mask = Image.open(D/'allowed.png')
    b.paste(a,(0,0),mask)
    need(a.tobytes()==b.tobytes(),'outside changed')
    return dict(outside_changed=0, outside_pixels=a.width*a.height-mask.histogram()[255])


@case
def VP09():
    need(digest('synthetic.png')==outputs['q']['source_sha256'],'overwritten')
    deny(lambda:run(dict(outputs['q'],source_sha256='0'*64),'bad-hash'),'HASH_source')


@case
def VP10():
    run(outputs['q'],'again')
    need(digest('patch/patched.png')==digest('again/patched.png'),'not stable')


@case
def VP11():
    q=outputs['q']
    deny(lambda:run(q,'unauthorized',False),'SCOPE_MISMATCH')
    deny(lambda:run(dict(q,box=[-1,0,3000,1440]),'bounds'),'MASK_BOUNDS')
    deny(lambda:run(dict(q,mask_sha256='0'*64),'wrong-mask'),'HASH_mask')
    deny(lambda:run(dict(q,plate=''),'background'),'CLEAN_PLATE_REQUIRED')
    deny(lambda:run(dict(q,source='../bad.png'),'unsafe'),'UNSAFE_PATH')
    mask=Image.open(D/'allowed.png')
    mask.paste(0,(1500,650,1700,800))
    mask.save(D/'hole.png')
    deny(lambda:run(dict(q,mask='hole.png',mask_sha256=digest('hole.png')),'cut'),'MASK_CLIPS_TEXT')


@case
def VP12():
    qa=v.parse((D/'patch/qa.json').read_bytes())
    from evidence import verify
    need(verify(D,'patch/manifest.json')['status']=='BLOCKED','premature delivery')
    need(qa['result']=='PENDING' and qa['asset_sha256']==digest('patch/patched.png')
         and qa['version']==outputs['q']['new_version'], 'QA copied')
    lab=Lab('test_R1_preserve')
    lab.setUp()
    try:
        m,p,old=lab.delivery()
        lab.verify('VERIFIED')
        p.write_bytes((D/'patch/patched.png').read_bytes())
        m['outputs'][0]['sha256']=v.sha(p.read_bytes())
        lab.write('manifest.json',m)
        need(lab.verify('BLOCKED')['outputs'][0]['reason']=='QA_WRONG_BINDING','old QA accepted')
        return lab.log
    finally:
        lab.doCleanups()


@case
def VP13():
    im=Image.open(D/'patch/patched.png')
    need(im.size==(2560,1440) and Image.open(D/'phonetics.png').mode=='RGBA','resolution')
    for word in ('詞語解釋','守株待兔。','32','，'):
        layer,_=v.render(dict(text=word,size=90))
        need(layer.getbbox(),'empty')


@case
def VP14():
    lab=Lab('test_R1_preserve')
    lab.setUp()
    try:
        cp=lab.checkpoint()
        lab.resume('COMPLETE')
        (lab.root/'P2.png').write_bytes((D/'patch/patched.png').read_bytes())
        a=lab.resume('REPAIR')
        need(a['verified']==['P1'] and a['repair']==['P2'] and a==lab.resume('REPAIR'),'resume')
        return lab.log
    finally:
        lab.doCleanups()


@case
def VP15():
    sheet=Image.new('RGB',(1200,600),paper)
    layer,_=v.render(dict(text='智慧',size=152))
    sheet.paste(layer,(420,210),layer)
    sheet.save(D/'flat.png')
    ink=Image.new('L',sheet.size)
    ink.paste(layer.getchannel('A').point(lambda i:255 if i else 0),(420,210))
    ink.save(D/'ink.png')
    mask=Image.new('L',sheet.size)
    ImageDraw.Draw(mask).polygon([(402,307),(756,294),(749,354),(406,355)],fill=255)
    mask=ImageChops.subtract(mask,ink)
    mask.save(D/'stripe.png')
    q=dict(outputs['q'], mode='highlight', old='智慧',text='智慧',source='flat.png',
           source_sha256=digest('flat.png'),mask='stripe.png',mask_sha256=digest('stripe.png'),
           ink_mask='ink.png',ink_mask_sha256=digest('ink.png'),box=list(mask.getbbox()),
           reason='synthetic marker')
    for key in ['plate','plate_sha256','readings','common','manifest','manifest_sha256']:
        del q[key]
    run(q,'highlight')
    after=Image.open(D/'highlight/patched.png')
    need(not ImageChops.multiply(ink,v.delta(sheet,after)).getbbox(),'ink change')
    after.crop((375,180,790,390)).save(D/'highlight-preview.png')
    return dict(ink_changed=0)


if __name__=='__main__':
    failed = len(checks)!=15
    for fn in checks:
        try:
            result=fn()
            status='PASS'
        except Exception as e:
            failed=True
            traceback.print_exc()
            result=str(e)
            status='FAIL'
        print(json.dumps(dict(case=fn.__name__,status=status,evidence=result,visual='NOT_RUN',
                              teacher='NOT_RUN',fixture='SYNTHETIC'),ensure_ascii=False),flush=True)
    sys.exit(int(failed))
