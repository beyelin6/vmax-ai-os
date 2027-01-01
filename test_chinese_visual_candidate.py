import copy, json, tempfile, unittest
from pathlib import Path
from PIL import Image
from chinese_visual_candidate import verify, sha

class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.size=(6,6)
        self.b=Image.new('RGB',self.size,'white')
        self.empty=Image.new('RGBA',self.size)
        self.answer=self.empty.copy(); self.answer.putpixel((2,2),(0,0,0,255))
        self.mask=Image.new('L',self.size);self.mask.putpixel((2,2),255)
        self.assets={}
        self.put('base',self.b); self.put('student_layer',self.empty);self.put('teacher_layer',self.answer)
        self.put('student',self.b);self.put('teacher',Image.alpha_composite(self.b.convert('RGBA'),self.answer).convert('RGB'))
        self.put('mask',self.mask);self.put('answer_mask',self.mask)
        self.r=dict(mode='pair',lesson_id='test',page_id='P01/P02',version='v1',size=list(self.size),assets=self.assets)
        self.auth()
    def put(self,k,im):
        p=self.root/(k+'.png');im.save(p);self.assets[k]=dict(ref=p.name,sha256=sha(p))
    def auth(self):
        p=self.root/'auth.json'
        d={k:self.r[k] for k in ('lesson_id','page_id','version','mode','size')}
        roles=('mask','answer_mask','base') if self.r['mode']=='pair' else ('mask','overlay_mask','before')
        d['locked_assets']={k:self.assets[k]['sha256'] for k in roles}
        p.write_text(json.dumps(d));self.r['authorization']=dict(ref=p.name,sha256=sha(p))
    def check(self):return verify(self.r,self.root)
    def test_pair(self):self.assertEqual(self.check()['outside_pixels'],0)
    def test_stale_hash(self):
        self.assets['teacher']['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'SHA mismatch'):self.check()
    def test_wrong_version(self):
        self.r['version']='v2'
        with self.assertRaisesRegex(ValueError,'authorization scope'):self.check()
    def test_tampered_mask(self):
        m=Image.new('L',self.size,255);self.put('mask',m)
        with self.assertRaisesRegex(ValueError,'authorization asset'):self.check()
    def test_nonbinary_mask(self):
        m=self.mask.copy();m.putpixel((3,3),128);self.put('mask',m);self.auth()
        with self.assertRaisesRegex(ValueError,'nonbinary'):self.check()
    def test_student_leak(self):
        self.put('student_layer',self.answer)
        with self.assertRaisesRegex(ValueError,'student ink'):self.check()
    def test_wrong_replay(self):
        self.put('teacher',self.b)
        with self.assertRaisesRegex(ValueError,'pair replay'):self.check()
    def test_layer_scope(self):
        l=self.answer.copy();l.putpixel((5,5),(0,0,0,255));self.put('teacher_layer',l)
        with self.assertRaisesRegex(ValueError,'outside authorization'):self.check()
    def test_missing(self):
        del self.assets['student']
        with self.assertRaisesRegex(ValueError,'asset roles'):self.check()
    def test_path_escape(self):
        self.assets['teacher']['ref']='../outside.png'
        with self.assertRaisesRegex(ValueError,'unsafe path'):self.check()
    def test_native(self):
        self.r['mode']='native';self.r['assets']={'output':self.assets['student']}
        self.assertEqual(self.check()['status'],'EVIDENCE_MATCH_REVIEW_ONLY')
    def test_patch(self):
        a=self.assets.copy();self.assets.clear()
        self.assets.update(base=a['base'],before=a['student'],common=a['student_layer'],overlay=a['teacher_layer'],output=a['teacher'],mask=a['mask'],overlay_mask=a['answer_mask'])
        self.r['mode']='patch';self.auth()
        self.assertEqual(self.check()['changed_pixels'],1)
        self.put('common',self.answer)
        with self.assertRaisesRegex(ValueError,'overlapping'):self.check()
    def test_layer(self):
        self.r['mode']='layer';self.r['assets']={'base':self.assets['base'],'layer':self.assets['teacher_layer'],'output':self.assets['teacher']}
        self.assertEqual(self.check()['status'],'EVIDENCE_MATCH_REVIEW_ONLY')

if __name__=='__main__': unittest.main()
