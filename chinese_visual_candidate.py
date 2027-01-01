"""Phase 5.4B read-only pixel evidence verifier. Never grants approval.
Usage: python chinese_visual_candidate.py evidence.json
The independent authorization reference and hashes must be trusted externally.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageChops

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify(record, root):
    root = Path(root).resolve()
    require(all(isinstance(record.get(k), str) and record[k].strip()
                for k in ('lesson_id', 'page_id', 'version')), 'identity missing')
    size = record.get('size')
    require(isinstance(size, list) and len(size)==2 and all(type(v) is int and v>0 for v in size), 'bad size')
    size = tuple(size)
    mode = record.get('mode')
    require(mode in ('native', 'layer', 'patch', 'pair'), 'bad mode')
    assets = record['assets']
    def path(desc):
        require(set(desc)=={'ref','sha256'}, 'bad descriptor')
        p = Path(desc['ref'])
        require(not p.is_absolute() and '..' not in p.parts, 'unsafe path')
        p = (root/p).resolve()
        require(p.is_relative_to(root) and p.is_file(), 'missing or unsafe file')
        require(sha(p)==desc['sha256'], 'SHA mismatch: '+p.name)
        return p
    def read(role, pixel_mode):
        p = path(assets[role])
        with Image.open(p) as im:
            require(im.format=='PNG' and im.size==size and im.mode in ((pixel_mode,) if isinstance(pixel_mode,str) else pixel_mode) and getattr(im,'n_frames',1)==1, 'format/size/mode: '+role)
            return im.copy()
    def mask(role):
        im = read(role,'L')
        require(sum(im.histogram()[1:255])==0 and im.getbbox(), 'nonbinary/empty mask: '+role)
        return im
    def delta(a,b):
        d=ImageChops.difference(a,b)
        m=Image.new('L',size)
        for band in d.split():
            m=ImageChops.lighter(m,band)
        return m.point(lambda v:255 if v else 0)
    def outside(d,m):
        return sum(ImageChops.subtract(d,m).histogram()[1:])
    def composite(*layers):
        out=layers[0]
        for l in layers[1:]:
            out=Image.alpha_composite(out,l)
        return out.convert('RGB')
    rules={'native':{'output'},'layer':{'base','layer','output'},
           'patch':{'before','base','common','overlay','output','mask','overlay_mask'},
           'pair':{'base','student_layer','teacher_layer','student','teacher','mask','answer_mask'}}
    require(set(assets)==rules[mode], 'missing or unexpected asset roles')
    result={'mode':mode,'status':'EVIDENCE_MATCH_REVIEW_ONLY','scope':'pixel structure only; no human approval'}
    if mode=='native':
        read('output','RGB')
    elif mode=='layer':
        require(not delta(composite(read('base',('RGB','RGBA')).convert('RGBA'),read('layer','RGBA')),read('output','RGB')).getbbox(),'layer replay mismatch')
    else:
        auth=json.loads(path(record['authorization']).read_text(encoding='utf-8'))
        # Authorization manifest must be independently locked prior to output;
        # this checks binding only, not provenance or authenticity.
        require(all(auth.get(k)==record[k] for k in ('lesson_id','page_id','version','mode','size')), 'authorization scope mismatch')
        protected={'mask','overlay_mask','before'} if mode=='patch' else {'mask','answer_mask','base'}
        require(auth.get('locked_assets')=={k:assets[k]['sha256'] for k in protected}, 'authorization asset mismatch')
        m=mask('mask')
        if mode=='patch':
            before=read('before','RGB'); out=read('output','RGB')
            c=read('common','RGBA'); l=read('overlay','RGBA'); om=mask('overlay_mask')
            require(not outside(om,m), 'overlay mask outside authorization')
            require(not outside(l.getchannel('A'),om),'overlay ink outside mask')
            require(not ImageChops.multiply(c.getchannel('A'),l.getchannel('A')).getbbox(),'overlapping common/overlay ink')
            require(not delta(composite(read('base',('RGB','RGBA')).convert('RGBA'),c,l),out).getbbox(),'patch replay mismatch')
            d=delta(before,out)
        else:
            base=read('base',('RGB','RGBA')).convert('RGBA'); sl=read('student_layer','RGBA');tl=read('teacher_layer','RGBA')
            s=read('student','RGB');t=read('teacher','RGB');am=mask('answer_mask')
            require(not outside(am,m),'answer mask outside authorization')
            require(not ImageChops.multiply(sl.getchannel('A'),am).getbbox(),'student ink in answer region')
            require(not outside(delta(sl,tl),m),'layer difference outside authorization')
            require(not delta(composite(base,sl),s).getbbox() and not delta(composite(base,tl),t).getbbox(),'pair replay mismatch')
            d=delta(s,t)
        require(d.getbbox(),'no actual changed pixels')
        require(not outside(d,m),'unauthorized pixel difference')
        result.update(changed_pixels=d.histogram()[255],outside_pixels=0)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('record',type=Path);a=p.parse_args()
    try:
        print(json.dumps(verify(json.loads(a.record.read_text(encoding='utf-8')),a.record.parent),ensure_ascii=False))
        return 0
    except (ValueError,KeyError,TypeError,OSError) as e:
        print(json.dumps({'status':'BLOCKED','reason':str(e)},ensure_ascii=False));return 2

if __name__=='__main__':
    raise SystemExit(main())
