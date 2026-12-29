"""Phase 4 offline acceptance. Uses real CLI processes and synthetic lesson files."""
import hashlib, io, json, os, shutil, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pypdf import PdfWriter

ROOT=Path(__file__).resolve().parents[2]
TEACH=Path(os.getenv('VMAX_TEACHING_ROOT', ROOT.parent/'lab27-skills')).resolve()
EXAMPLES=TEACH/'core/schemas/vmax/examples'
ENTRY='vmax-teaching-skills'
GEMINI=[
 ('做四年級國語第三課簡報',ENTRY),
 ('幫我做國語預習單','prestudy-worksheet'),
 ('做一課課後短文單','postlesson-short-writing-worksheet'),
 ('做社會三上第一單元簡報','vmax-social-slides'),
 ('幫我做社會複習歌曲 MV','edu-song-mv-studio'),
 ('製作國語複習歌','edu-song-mv-studio'),
 ('繼續這一課',None),('下一步',None),('確認',None),
 ('只檢查國語簡報','vmax-review'),
 ('做一份三年級數學簡報','bee-slide-layout'),
 ('V-MAX 做這一課',None)]
EXTERNAL={'vmax-social-slides','edu-song-mv-studio','bee-slide-layout'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Lab(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.log=[]

    def write(self,ref,obj):
        (self.root/ref).write_text(json.dumps(obj),encoding='utf8')

    def cli(self,action,*args):
        r=subprocess.run([sys.executable,'vmax.py',action,str(self.root),*args],cwd=ROOT,
                         env=dict(os.environ,VMAX_PLATFORM='auto',PYTHONUTF8='1',VMAX_TEACHING_ROOT=str(TEACH)),
                         capture_output=True,encoding='utf8',timeout=35)
        try: result=json.loads(r.stdout)
        except ValueError: result=r.stdout.strip().replace(str(self.root),'<tmp>')
        self.log.append(dict(action=action,args=args,exit=r.returncode,result=result))
        if r.stderr: print(r.stderr.replace(str(self.root),'<tmp>'),file=sys.stderr)
        return r.returncode,result

    def delivery(self,fmt='PNG'):
        m=json.loads((EXAMPLES/'output-manifest.example.json').read_text(encoding='utf8'))
        m.update(status='APPROVED',teacher_confirmation_status='CONFIRMED')
        name='P01.'+fmt.lower()
        p=self.root/name
        if fmt=='PDF':
            writer=PdfWriter()
            writer.add_blank_page(width=100,height=100)
            writer.write(p)
        elif fmt=='PPTX':
            deck=Presentation()
            deck.slides.add_slide(deck.slide_layouts[6])
            deck.save(p)
        else:
            Image.new('RGB',(128,72),'blue').save(p)
        row=m['outputs'][0]
        row.update(output_id='P01',format=fmt,status='RENDER_VERIFIED',asset_ref=name,
                   sha256=digest(p),verification_report_ref='qa.json',teacher_confirmation_ref='decision.json')
        qa=dict(lesson_id=m['lesson_id'],output_id='P01',version=m['version'],
                slide_script_version=m['slide_script_version'],asset_ref=name,asset_sha256=digest(p),result='PASS')
        self.write('qa.json',qa)
        self.write('decision.json',dict(qa,result='APPROVED'))
        self.write('manifest.json',m)
        return m,p,qa

    def verify(self,status):
        rc,data=self.cli('verify-delivery','manifest.json')
        self.assertEqual(rc,0 if status=='VERIFIED' else 1)
        self.assertEqual(data['status'],status)
        return data

    def test_D1_formats(self):
        for fmt in ['PNG','PDF','PPTX']:
            with self.subTest(fmt=fmt):
                _,p,_=self.delivery(fmt)
                self.verify('VERIFIED')
                p.rename(p.with_suffix('.missing'+fmt))
                self.assertEqual(self.verify('BLOCKED')['outputs'][0]['reason'],'ASSET_MISSING')

    def test_D2_fake_or_changed(self):
        for fmt in ['PDF','PPTX','PNG']:
            with self.subTest(fmt=fmt):
                m,p,qa=self.delivery(fmt)
                p.write_bytes(p.read_bytes()+b'changed')
                self.verify('BLOCKED')
                p.write_bytes(b'not an asset')
                qa['asset_sha256']=m['outputs'][0]['sha256']=digest(p)
                self.write('qa.json',qa)
                self.write('decision.json',dict(qa,result='APPROVED'))
                self.write('manifest.json',m)
                self.assertEqual(self.verify('BLOCKED')['outputs'][0]['reason'],'FORMAT_INVALID')
                p.write_bytes(b'')
                self.verify('BLOCKED')

    def test_D3_review(self):
        m,p,qa=self.delivery()
        for change in [dict(result='FAIL'),dict(version='old'),dict(output_id='other'),dict(asset_sha256='0'*64)]:
            self.write('qa.json',dict(qa,**change))
            self.verify('BLOCKED')
        (self.root/'qa.json').rename(self.root/'saved')
        self.verify('BLOCKED')
        self.write('qa.json',qa)
        self.write('decision.json',dict(qa,result='APPROVED',version='old'))
        self.verify('BLOCKED')

    def test_D4_reference(self):
        m,p,qa=self.delivery()
        for ref,kind in [('https://example.invalid/page','external'),('drive://folder/item','cloud')]:
            m['outputs'][0]['asset_ref']=ref
            self.write('manifest.json',m)
            self.assertEqual(self.verify('UNVERIFIED')['outputs'][0]['kind'],kind)
        for ref in ['../other.png','C:/bad.png','//server/share/q.png','P01.png:secret']:
            m['outputs'][0]['asset_ref']=ref
            self.write('manifest.json',m)
            self.verify('BLOCKED')

    def test_D5_handoff(self):
        shutil.copyfile(EXAMPLES/'output-manifest.example.json',self.root/'manifest.json')
        self.verify('HANDOFF_READY')

    def checkpoint(self):
        self.cli('plan','L1｜製作國語簡報','--apply')
        (self.root/'master.md').write_bytes(b'approved content')
        h=digest(self.root/'master.md')
        scope=dict(artifact_ref='master.md',revision='r1',teacher_event_ref='approval.json')
        self.write('approval.json',dict(lesson_id='L1',revision='r1',artifact_ref='master.md',sha256=h,
                                        result='APPROVED',authorized_page_ids=['P1','P2']))
        cp=dict(lesson_id='L1',revision='r2',previous_revision='r1',backend='LOCAL',status='VERIFIED',
                readback_evidence='local:r2',state=dict(current_stage='BATCH',next_allowed_stage=['RENDER']),
                artifacts=[dict(ref='master.md',revision='r1',sha256=h)],approval_scope=[scope],
                teacher_event_ref='approval.json',page_detail_revision='r1',page_detail_sha256=h,
                page_ids=['P1','P2'],export_page_ids=['P1','P2'])
        pages={}
        for pid,color in [('P1','blue'),('P2','red')]:
            name=pid+'.png'
            Image.new('RGB',(20,20),color).save(self.root/name)
            sha=digest(self.root/name)
            self.write(pid+'.json',dict(lesson_id='L1',output_id=pid,version='r1',result='PASS',
                                        asset_ref=name,asset_sha256=sha))
            pages[pid]=dict(status='QA_VERIFIED',asset_ref=name,asset_sha256=sha,qa_ref=pid+'.json')
        cp['continuous_run']=dict(teacher_event_ref='approval.json',page_detail_revision='r1',page_detail_sha256=h,
                                  pages=pages,status='ACTIVE',authorized_page_ids=['P1','P2'])
        self.write('cp.json',cp)
        return cp

    def resume(self,status,ref='cp.json'):
        rc,data=self.cli('resume','L1','--checkpoint',ref)
        self.assertEqual(rc,0 if status in ('COMPLETE','REPAIR','READY','NEW') else 1)
        self.assertEqual(data['status'],status)
        return data

    def test_R1_preserve(self):
        self.checkpoint()
        snap=lambda:{str(p):digest(p) for p in self.root.rglob('*') if p.is_file()}
        before=snap()
        a=self.resume('COMPLETE')
        self.assertEqual(a,self.resume('COMPLETE'))
        self.assertEqual(a['verified'],['P1','P2'])
        self.assertEqual(before,snap())

    def test_R2_local_repair(self):
        self.checkpoint()
        (self.root/'P2.png').rename(self.root/'lost')
        result=self.resume('REPAIR')
        self.assertEqual(result['repair'],['P2'])
        self.assertEqual(result['verified'],['P1'])
        self.assertFalse(result['requires_confirmation'])
        self.assertEqual(self.resume('REPAIR'),result)

    def test_R3_scope(self):
        cp=self.checkpoint()
        cp['approval_scope'][0]['revision']='old'
        self.write('cp.json',cp)
        self.resume('BLOCKED')
        cp['approval_scope'][0]['revision']='r1'
        self.write('cp.json',cp)
        (self.root/'master.md').write_bytes(b'changed')
        self.resume('BLOCKED')

    def test_R4_hold(self):
        cp=self.checkpoint()
        hold=json.loads((EXAMPLES/'hold-event.example.json').read_text(encoding='utf8'))
        hold['lesson_id']='L1'
        cp['hold_event']=hold
        self.write('cp.json',cp)
        self.resume('WAITING_TEACHER')
        for q in ['確認','下一步','繼續這一課']:
            rc,data=self.cli('route',q,'--checkpoint','cp.json','--strict')
            self.assertNotEqual(rc,0)
            self.assertEqual(data['status'],'WAITING_TEACHER')
        hold.update(status='TEACHER_DECIDED',teacher_decision_event='approval.json')
        self.write('cp.json',cp)
        self.resume('TEACHER_DECIDED')

    def test_R5_latest(self):
        cp=self.checkpoint()
        folder=self.root/'history'
        folder.mkdir()
        self.write('history/second.json',cp)
        self.write('history/first.json',dict(cp,revision='r1',previous_revision=None))
        self.assertEqual(self.resume('COMPLETE','history')['revision'],'r2')
        self.write('history/first.json',dict(cp,revision='r1',previous_revision='r1'))
        self.resume('BLOCKED','history')
        self.write('history/first.json',dict(cp,revision='r1',previous_revision=None))
        self.write('history/third.json',dict(cp,revision='r3',previous_revision='r2',status='PENDING_SYNC'))
        self.resume('BLOCKED','history')

    def test_R6_authorization(self):
        cp=self.checkpoint()
        cp['continuous_run']['pages']['P2']=dict(status='NOT_STARTED')
        self.write('cp.json',cp)
        result=self.resume('READY')
        self.assertEqual(result['pending'],['P2'])
        self.assertFalse(result['requires_confirmation'])
        cp['continuous_run']['authorized_page_ids'].append('P3')
        self.write('cp.json',cp)
        self.resume('BLOCKED')
        cp['approval_scope']=[]
        self.write('cp.json',cp)
        self.resume('WAITING_TEACHER')

    def test_R7_new(self):
        cp=self.checkpoint()
        new={k:cp[k] for k in ['lesson_id','revision','previous_revision','backend','status','readback_evidence']}
        new.update(state=dict(current_stage='SOURCE 0',next_allowed_stage=['STEP 1']),artifacts=[],approval_scope=[])
        self.write('cp.json',new)
        self.resume('NEW')
        new['state']['next_allowed_stage']=['RENDER']
        self.write('cp.json',new)
        self.resume('BLOCKED')
        new['state']['current_stage']='REMAKE'
        self.write('cp.json',new)
        self.resume('WAITING_TEACHER')

    def install(self):
        self.assertEqual(self.cli('install')[0],0)
        self.skills=self.root/'.agents/skills'
        for p in (TEACH/'skills').glob('*/SKILL.md'):
            (self.skills/p.parent.name).mkdir()
            shutil.copyfile(p,self.skills/p.parent.name/p.name)

    def test_G1_gemini(self):
        self.install()
        for q,name in GEMINI:
            with self.subTest(query=q):
                rc,data=self.cli('route',q,'--strict')
                if not name:
                    self.assertEqual((rc,data['status']),(8,'CONTEXT_REQUIRED'))
                    self.assertEqual(data['skills'],[])
                elif name in EXTERNAL:
                    self.assertEqual(rc,1)
                    self.assertIn(name,data['missing'])
                    self.assertNotIn('助手',data['skills'])
                else:
                    self.assertEqual(rc,0)
                    self.assertEqual(data['skills'],[name])

    def test_G2_specialized(self):
        self.install()
        for query,name in [('接續國語課前預習單','prestudy-worksheet'),('只修課後短文學習單第2題','postlesson-short-writing-worksheet'),
                           ('國語形近字、多音字與字義比較頁','character-group-visual-comparison'),
                           ('親師手冊','vmax-education-document-design'),('美編教育文件','vmax-education-document-design'),
                           ('作文教學','bee-writing-class'),('高中重點筆記','high-school-review-notes')]:
            with self.subTest(query=query):
                rc,data=self.cli('route',query,'--strict')
                self.assertIn(name,data['skills'])
                self.assertNotIn(ENTRY,data['skills'])
                if name in ['bee-writing-class','high-school-review-notes']:
                    self.assertIn(name,data['missing'])
        code,data=self.cli('route','做國語預習單和課後短文單','--strict')
        self.assertEqual(code,0)
        self.assertTrue({'prestudy-worksheet','postlesson-short-writing-worksheet'}<=set(data['skills']))
        self.assertNotIn(ENTRY,data['skills'])

    def test_G3_platform(self):
        self.install()
        for platform in ['gemini','codex','antigravity']:
            name=ENTRY+'-'+platform
            shutil.copytree(TEACH/'launchers'/name,self.skills/name)
            rc,data=self.cli('route','國語視覺化圖像簡報','--strict','--platform',platform)
            self.assertEqual(rc,0)
            self.assertEqual(data['skills'],[name])
        self.assertEqual(self.cli('route','國語視覺化簡報','--strict')[0],3)

    def test_E1_readonly(self):
        self.cli('add','E01｜錯誤｜地理｜-｜圖例｜縮框｜通過','--apply')
        notes=self.root/'vmax-notes'
        (notes/'.write.lock').write_text('UNKNOWN')
        snapshot=lambda:{p.name:digest(p) for p in notes.iterdir() if p.is_file()}
        before=snapshot()
        code,out=self.cli('search','圖例')
        self.assertEqual(code,0)
        self.assertIn('圖例',out)
        self.assertEqual(before,snapshot())
        self.assertNotEqual(self.cli('index')[0],0)

    def test_E2_version(self):
        rc,data=self.cli('version')
        self.assertEqual(rc,0)
        self.assertEqual(data['tools'],'1.9.2')
        self.assertEqual(data['teaching'],(TEACH/'VERSION').read_text().strip())


if __name__=='__main__':
    versions={k:subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()
              for k,p in [('os',ROOT),('teaching',TEACH)]}
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Lab)
    failed=suite.countTestCases()!=17
    for t in suite:
        r=unittest.TestResult()
        start=time.monotonic()
        t.run(r)
        failed |= not r.wasSuccessful() or bool(r.skipped)
        print(json.dumps(dict(case=t._testMethodName[5:],versions=versions,runner=digest(Path(__file__)),
                              status='ERROR' if r.errors else 'FAIL' if r.failures else 'PASS',
                              seconds=round(time.monotonic()-start,3),evidence=t.log),ensure_ascii=False),flush=True)
        for case,msg in r.errors+r.failures:
            print(case,msg,file=sys.stderr)
    sys.exit(int(failed))
