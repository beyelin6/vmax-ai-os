"""Local candidate patches only. Never approve, install fonts, or write to a source."""
import argparse
import io
import json
import os
import sys
from functools import lru_cache, reduce
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

from evidence import TEACH, Invalid, require, read, parse, sha, schema

sys.path.insert(0, str(TEACH/'skills/traditional-chinese-font-safety/scripts'))
from font_policy import BOPOMOFO, font_metadata

KAI = 'd5cb3539cd9cab3d38fccc5e04c42b6adc11d7dcf87bea624f1b269c6c360c6d'
TONES = 'ˊˇˋ˙'
INK = '#163646'


@lru_cache(maxsize=2)
def face(path, locale):
    require(locale == 'zh-TW' and path.is_file(), 'TW_FONT_REQUIRED')
    data = path.read_bytes()
    require(sha(data) == KAI, 'FONT_NOT_REVIEWED')
    return data, font_metadata(path)[2]


def font():
    return Path(os.getenv('VMAX_TW_FONT', 'C:/Windows/Fonts/kaiu.ttf'))


def glyph(c, size, locale='zh-TW'):
    data, coverage = face(font(), locale)
    require(ord(c) in coverage, 'MISSING_GLYPH')
    f = ImageFont.truetype(io.BytesIO(data), size)
    a = Image.new('L', (size*3, size*3))
    ImageDraw.Draw(a).text((size, size), c, anchor='ls', font=f, fill=255)
    require(a.getbbox(), 'EMPTY_GLYPH')
    return a.crop(a.getbbox())


def islands(alpha):
    m = alpha.point(lambda v: 255 if v else 0)
    parts = []
    for _ in range(2):
        require(m.getbbox(), 'JOINED_COMPONENTS')
        index = m.tobytes().index(255)
        ImageDraw.floodfill(m, (index % m.width, index // m.width), 128)
        parts.append(m.point(lambda v: 255 if v == 128 else 0))
        m = m.point(lambda v: 255 if v == 255 else 0)
    require(not m.getbbox(), 'DISCONNECTED_COMPONENTS')
    return parts


@lru_cache(maxsize=3)
def reference(c):
    # Reviewed connected ink islands in scan order at 192 px, specific to KAI.
    index = {'趾': 0, '址': 0, '扯': 1}
    require(c in index, 'COMPONENT_UNAVAILABLE')
    return islands(glyph(c, 192))[index[c]]


def component(c, alpha):
    ref = reference(c)
    def matches(part):
        test = part.resize(ref.size, Image.Resampling.NEAREST)
        intersection = ImageChops.darker(test, ref).histogram()[255]
        union = ImageChops.lighter(test, ref).histogram()[255]
        return intersection / union >= .80
    result = [part for part in islands(alpha) if matches(part)]
    require(len(result) == 1, 'COMPONENT_UNVERIFIED')
    return result[0]


def split_sound(sound):
    require(isinstance(sound, str) and sound, 'CONFIRM_READING')
    tone = sound[-1] if sound[-1] in TONES else ''
    body = sound[:-1] if tone else sound
    require(1 <= len(body) <= 3 and all(c in BOPOMOFO[:-5] for c in body), 'INVALID_BOPOMOFO')
    return body, tone


def render(spec):
    n = spec['size']
    gap, lead = spec.get('gap', 8), spec.get('leading', 12)
    require(type(n) is int and 36 <= n <= 1024 and 0 <= gap <= n and 0 <= lead <= n, 'SIZE')
    text = spec['text']
    readings = spec.get('readings')
    lines = text.split('\n')
    count = len(text.replace('\n', ''))
    require(count and (readings is None or len(readings) == count), 'READING_COUNT')
    step = n + (n//2 if readings is not None else 0)
    w = max(map(len, lines))*(step+gap)-gap
    h = len(lines)*(n+lead)-lead
    require(w*h <= 16000000, 'LAYER_SIZE')
    out = Image.new('RGBA', (w, h))
    boxes = []
    color = spec.get('color', INK)
    locale = spec.get('locale', 'zh-TW')

    def put(c, size, x, y, role, fill, limit, parts=False):
        a = glyph(c, size, locale)
        a.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        x, y = round(x-a.width/2), round(y-a.height/2)
        box = [x, y, x+a.width, y+a.height]
        require(x >= 0 and y >= 0 and box[2] <= w and box[3] <= h, 'CLIP')
        require(not out.crop(box).getchannel('A').getbbox(), 'COLLISION')
        tile = Image.new('RGBA', a.size, fill)
        if parts:
            tile.paste(spec['common'], (0, 0, *a.size), component(c, a))
        tile.putalpha(a)
        out.paste(tile, (x, y))
        boxes.append(dict(char=c, role=role, box=box))

    k = 0
    for line, row in enumerate(lines):
        y = line*(n+lead)
        for col, c in enumerate(row):
            x = col*(step+gap)
            if c != ' ':
                put(c, n, x+n/2, y+n/2, 'text', color, n, bool(spec.get('common')))
            if readings is not None:
                if c not in '趾址扯' or c in spec.get('polyphonic', []):
                    require(spec.get('context', '').strip() and spec.get('confirmed') is True, 'CONFIRM_READING')
                body, tone = split_sound(readings[k])
                pitch = n*.30
                cx = x+n*1.16
                cy = y+n*.5-(len(body)-1)*pitch/2 + (n*.055 if tone == '˙' else 0)
                for i, symbol in enumerate(body):
                    put(symbol, round(n*.30), cx, cy+i*pitch, 'sound', color, int(n*.265))
                if tone == '˙':
                    put(tone, round(n*.24), cx, cy-n*.195, 'neutral', color, int(n*.09))
                elif tone:
                    put(tone, round(n*.30), x+n*1.405, cy+(len(body)-1)*pitch-n*.082,
                        'tone', color, int(n*.155))
            k += 1
    out.paste((0,0,0,0), (0,0,w,h), out.getchannel('A').point(lambda v: 0 if v else 255))
    return out, boxes


def delta(a, b):
    return reduce(ImageChops.lighter, ImageChops.difference(a, b).split())


def png(data):
    im = Image.open(io.BytesIO(data))
    require(im.format == 'PNG' and im.mode in ('RGB', 'RGBA', 'L') and data[24] == 8
            and im.n_frames == 1 and im.getexif().get(274, 1) == 1, 'PNG8_REQUIRED')
    im.load()
    return im


def save_json(path, data):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')


def patch(root, request, approval, dest):
    root = root.resolve()
    raw = read(root, request, 'REQUEST')
    q = parse(raw)
    auth = read(root, approval, 'APPROVAL')
    event = parse(auth)
    require(event.get('result') == 'APPROVED' and event.get('operation') == 'LOCAL_PAGE_PATCH'
            and event.get('scope') == q and event.get('scope') is not None
            and event.get('request_sha256') == sha(raw), 'SCOPE_MISMATCH')
    for key in ('page_id', 'lesson_id', 'version', 'new_version', 'reason', 'old', 'text'):
        require(isinstance(q.get(key), str) and q[key].strip(), 'MISSING_'+key)
    require(q['version'] != q['new_version'], 'STALE_VERSION')
    def asset(key):
        data = read(root, q[key])
        require(sha(data) == q[key+'_sha256'], 'HASH_'+key)
        return png(data)
    src, mask = asset('source'), asset('mask')
    require(src.mode in ('RGB', 'RGBA') and mask.mode == 'L' and mask.size == src.size, 'MASK_FORMAT')
    box = q['box']
    require(mask.getbbox() and list(mask.getbbox()) == box and sum(mask.histogram()[1:255]) == 0,
            'MASK_BOUNDS')
    x, y, x1, y1 = box
    require((x1-x)*(y1-y)*4 <= src.width*src.height, 'NOT_LOCAL')
    manifest = None
    if q.get('manifest'):
        data = read(root, q['manifest'], 'MANIFEST')
        require(sha(data) == q['manifest_sha256'], 'STALE_MANIFEST')
        manifest = parse(data)
        schema(manifest, 'output-manifest')
        require(manifest['lesson_id'] == q['lesson_id'] and manifest['version'] == q['version']
                and dest.parent.resolve() == root, 'MANIFEST_SCOPE')
        items = [row for row in manifest['outputs'] if q['page_id'] in row['affected_slides']]
        require(len(items) == 1 and items[0]['affected_slides'] == [q['page_id']]
                and items[0]['format'] == 'PNG' and items[0].get('asset_ref') == q['source']
                and items[0].get('sha256') == q['source_sha256'], 'MANIFEST_BINDING')
        require(src.size == tuple(manifest['canvas_lock'][k] for k in ('width_px','height_px')),
                'CANVAS_MISMATCH')
    before = src.crop(box).convert('RGBA')
    region = mask.crop(box)
    boxes = []
    if q['mode'] == 'highlight':
        require(q['old'] == q['text'] and q.get('ink_mask'), 'INK_REQUIRED')
        ink = asset('ink_mask')
        require(ink.mode == 'L' and ink.size == src.size and ink.crop(box).getbbox()
                and not ImageChops.multiply(ink, mask).getbbox(), 'INK_OVERLAP')
        require(before.getchannel('A').getextrema()[0] == 255, 'BACKGROUND_UNKNOWN')
        candidate = Image.blend(before, Image.new('RGBA', before.size, '#ffdc49'), .28)
    else:
        require(q['mode'] == 'replace' and q.get('plate'), 'CLEAN_PLATE_REQUIRED')
        candidate = asset('plate').convert('RGBA')
        require(candidate.size == before.size, 'PLATE_SIZE')
        layer, boxes = render(q)
        dx, dy = q.get('offset', [0, 0])
        require(dx >= 0 and dy >= 0 and dx+layer.width <= candidate.width
                and dy+layer.height <= candidate.height, 'OVERFLOW')
        require(not ImageChops.subtract(layer.getchannel('A'),
                region.crop((dx, dy, dx+layer.width, dy+layer.height))).getbbox(), 'MASK_CLIPS_TEXT')
        candidate.alpha_composite(layer, (dx, dy))
    require(src.mode == 'RGBA' or candidate.getchannel('A').getextrema()[0] == 255, 'ALPHA_LOSS')
    result = src.copy()
    result.paste(candidate.convert(src.mode), (x, y), region)
    dest.mkdir(parents=True, exist_ok=False)
    out = dest/'patched.png'
    result.save(out)
    actual = png(out.read_bytes())
    diff = delta(src, actual)
    require(diff.getbbox() and not ImageChops.subtract(diff, mask).getbbox(), 'DELTA_INVALID')
    if q['mode'] == 'highlight':
        require(not ImageChops.multiply(diff, ink).getbbox(), 'INK_CHANGED')
    require(sha(read(root, q['source'])) == q['source_sha256'], 'SOURCE_CHANGED')
    mask.save(dest/'mask.png')
    diff.save(dest/'diff.png')
    both = Image.new('RGBA', (before.width*2+12, before.height), '#ded7c8')
    both.paste(before, (0, 0))
    both.paste(actual.crop(box), (before.width+12, 0))
    both.save(dest/'compare.png')
    digest = sha(out.read_bytes())
    qa = dict(lesson_id=q['lesson_id'], output_id=q['page_id'], version=q['new_version'],
              asset_ref=out.name, asset_sha256=digest, result='PENDING',
              content='NOT_RUN', visual='NOT_RUN', teacher='NOT_RUN')
    if manifest:
        ref = dest.name + '/'
        qa.update(asset_ref=ref+out.name, slide_script_version=manifest['slide_script_version'],
                  output_id=items[0]['output_id'])
        items[0].update(asset_ref=qa['asset_ref'], sha256=digest, status='BLOCKED',
                        verification_report_ref=ref+'qa.json', teacher_confirmation_ref=None)
        manifest.update(version=q['new_version'], status='OUTPUT_QA',
                        teacher_confirmation_status='NOT_REVIEWED')
        schema(manifest, 'output-manifest')
        save_json(dest/'manifest.json', manifest)
    save_json(dest/'qa.json', qa)
    rev = dict(object_type='REVISION_EVENT', revision_id=q['new_version'], lesson_id=q['lesson_id'],
               trigger='LOCAL_PAGE_PATCH', changed_object=q['page_id'], changed_version=q['new_version'],
               affected_downstream=[qa], unchanged_objects=[], recommended_return_phase='PHASE_3',
               teacher_decision_required='Review candidate only', status='OPEN')
    schema(rev, 'revision-event')
    save_json(dest/'revision.json', rev)
    record = dict(request=q, approval_ref=approval, approval_sha256=sha(auth),
                  font_sha256=KAI if boxes else None, glyphs=boxes, outside_changed=0,
                  changed=src.width*src.height-diff.histogram()[0], output=qa, status='CANDIDATE')
    save_json(dest/'patch.json', record)
    return record


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('root', type=Path)
    ap.add_argument('request')
    ap.add_argument('approval')
    ap.add_argument('dest', type=Path)
    a = ap.parse_args()
    try:
        print(json.dumps(patch(a.root, a.request, a.approval, a.dest), ensure_ascii=False))
    except (Invalid, ValueError, KeyError, TypeError, OSError, ImportError) as e:
        print(json.dumps(dict(status='BLOCKED', reason=str(e)), ensure_ascii=False))
        sys.exit(1)
