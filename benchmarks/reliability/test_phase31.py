"""Phase 3.1 CLI authorization, local read receipts and version policy."""
import hashlib
import json
import unittest
import test_phase3 as previous


class Acceptance(unittest.TestCase):
    setUp = previous.Reliability.setUp
    cli = previous.Reliability.cli
    launcher = previous.Reliability.launcher

    def test_denials_do_not_create_plans(self):
        for q in ['先不要設計簡報','禁止修改原稿','不要重新製作已完成頁面','禁止修改國語簡報']:
            with self.subTest(q=q):
                route=json.loads(self.cli('route',q,'--strict',rc=6))
                self.assertEqual((route['status'],route['skills']),('NO_AUTHORIZED_ACTION',[]))
                self.assertIn('未授權',self.cli('plan','N｜'+q,'--apply',rc=6))
                self.assertFalse((self.root/'vmax-notes/projects/N.json').exists())

    def test_review_only(self):
        for q in ['只檢查學習單作答空間','檢查簡報，不要製作修正版','禁止修改原稿，只檢查簡報']:
            with self.subTest(q=q):
                self.assertEqual(self.cli('route',q).strip(),'快速 ｜ vmax-review')
                tasks=self.cli('plan','R｜'+q).split('更新日')[-1]
                self.assertIn('只檢查指定內容',tasks)
                self.assertNotIn('製作講義',tasks)
                self.assertNotIn('製作簡報並試放',tasks)

    def test_mixed(self):
        q='不要製作簡報，但請製作學習單'
        self.assertIn('助手', self.cli('route',q))
        plan=self.cli('plan','W｜'+q)
        self.assertIn('製作講義與答案',plan)
        self.assertNotIn('製作簡報並試放',plan)
        q='檢查簡報，並製作修正版'
        route=self.cli('route',q)
        plan=self.cli('plan','S｜'+q)
        self.assertIn('vmax-review',route)
        self.assertIn('bee-slide-layout',route)
        self.assertIn('只檢查指定內容',plan)
        self.assertIn('製作簡報並試放',plan)

    def review(self, rc=0, *args):
        return json.loads(self.cli('route','只檢查簡報','--json',*args,rc=rc))

    def test_original_read_not_execution(self):
        path=self.skills/'vmax-review/SKILL.md'
        item=self.review()['verification']['vmax-review']
        self.assertTrue(all(item[k] for k in ('exists','discovered','loaded','version_ok')))
        self.assertFalse(item['executed'])
        self.assertEqual(item['sha256'],hashlib.sha256(path.read_bytes()).hexdigest())
        path.write_text('---\nname: vmax-review\ndescription: test\n---\n')
        empty=self.review(1)['verification']['vmax-review']
        self.assertTrue(empty['discovered'] and empty['exists'])
        self.assertFalse(empty['loaded'])
        path.write_text('not a skill')
        bad=self.review(1)['verification']['vmax-review']
        self.assertTrue(bad['exists'])
        self.assertFalse(bad['loaded'] or bad['discovered'] or bad['executed'])

    def test_old_bundled_version(self):
        path=self.skills/'vmax-review/SKILL.md'
        path.write_bytes((previous.ROOT/'baseline/vmax-review/v1.txt').read_bytes())
        result=self.review(4)
        self.assertEqual(result['status'],'VERSION_MISMATCH')
        self.assertFalse(result['verification']['vmax-review']['version_ok'])
        self.assertEqual(json.loads(self.cli('route','只檢查簡報','--strict',rc=4))['status'],'VERSION_MISMATCH')

    def test_custom_requires_explicit_digest(self):
        path=self.skills/'vmax-review/SKILL.md'
        content=path.read_bytes()+b'\n# local policy\n'
        path.write_bytes(content)
        self.assertEqual(self.review(7)['status'],'VERSION_UNKNOWN')
        pin='vmax-review='+hashlib.sha256(content).hexdigest()
        item=self.review(0,'--allow-custom',pin)['verification']['vmax-review']
        self.assertEqual(item['version_status'],'APPROVED_CUSTOM')
        self.assertTrue(item['version_ok'])
        self.review(4,'--allow-custom','vmax-review='+'a'*64)
        self.assertEqual(path.read_bytes(),content)

    def test_unknown_external_version(self):
        name=self.launcher('gemini')
        path=self.skills/name/'SKILL.md'
        path.write_text(f'---\nname: {name}\ndescription: test\n---\nbody')
        item=json.loads(self.cli('route','國語簡報','--strict'))['evidence'][name]
        self.assertEqual(item['version_status'],'UNKNOWN')
        self.assertIsNone(item['version_ok'])
        self.cli('route','國語簡報','--strict','--require-version',name+'=1.0',rc=7)


if __name__=='__main__':
    unittest.main(verbosity=2)
