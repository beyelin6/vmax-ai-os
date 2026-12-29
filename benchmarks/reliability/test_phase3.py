"""CLI regressions with real checkout launchers in disposable projects."""
import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEACH = Path(os.getenv('VMAX_TEACHING_ROOT', ROOT.parent / 'lab27-skills')).resolve()
BASE = 'vmax-teaching-skills'


class Reliability(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.skills = self.root / '.agents/skills'
        self.cli('install')

    def cli(self, action, *args, rc=0, platform=''):
        result = subprocess.run([sys.executable, 'vmax.py', action, str(self.root), *args],
                                cwd=ROOT, capture_output=True, encoding='utf8', timeout=20,
                                env=dict(os.environ, PYTHONUTF8='1', VMAX_PLATFORM=platform))
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result.stdout

    def launcher(self, platform):
        name = BASE + '-' + platform
        src = TEACH / 'launchers' / name
        if platform == 'chatgpt-work':
            src = TEACH / 'chatgpt-work' / BASE
        shutil.copytree(src, self.skills / name)
        return name

    def test_scope(self):
        self.launcher('gemini')
        for q in ['只檢查國語簡報', '檢查國語簡報，不要製作', '檢查國語簡報，請勿重新製作']:
            self.assertEqual(self.cli('route', q).strip(), '快速 ｜ vmax-review')
            self.assertNotIn('製作國語教材', self.cli('plan', 'T｜'+q))
        self.assertIn('製作國語教材', self.cli('plan', 'T｜檢查國語簡報，請製作修正版'))
        for q in ['只檢查簡報，同時製作學習單', '不要製作簡報，請製作學習單',
                  '只檢查國語簡報，同時製作學習單', '請製作學習單，但只檢查簡報']:
            with self.subTest(q=q):
                plan = self.cli('plan', 'T｜'+q).split('更新日')[-1]
                self.assertIn('製作講義與答案', plan)
                self.assertNotIn('製作簡報並試放', plan)
                self.assertNotIn('製作國語教材', plan)
                route = self.cli('route', q)
                self.assertIn('助手', route)
                self.assertNotIn('bee-slide-layout', route)
                if '檢查' in q:
                    self.assertIn('只檢查', plan)
                    self.assertIn('vmax-review', route)

    def test_launchers(self):
        for platform in ('chatgpt-work','codex','gemini','antigravity','claude'):
            name = self.launcher(platform)
            with self.subTest(platform=platform):
                self.assertIn(name, self.cli('route','國語簡報','--platform',platform))
                self.assertIn(name, self.cli('plan','P｜國語簡報',platform=platform))
        self.assertIn(BASE+'-chatgpt-work', self.cli('route','國語簡報','--platform','chatgpt'))
        data = json.loads(self.cli('route','國語簡報','--strict',rc=3))
        self.assertEqual(data['status'], 'AMBIGUOUS')
        self.assertEqual(len(data['candidates']), 5)
        self.cli('plan','P｜國語簡報','--apply',rc=3)
        self.assertFalse((self.root/'vmax-notes/projects/P.json').exists())

    def test_generic(self):
        shutil.copytree(TEACH/'skills'/BASE,self.skills/BASE)
        self.assertIn(BASE, self.cli('route','國語簡報'))
        self.assertIn(BASE, self.cli('route','國語簡報','--platform','codex'))
        self.launcher('gemini')
        self.cli('route','國語簡報',rc=3)

    def test_strict_restore_version(self):
        def route(rc, *flags):
            return json.loads(self.cli('route','製作國語簡報','--strict','--platform','gemini',*flags,rc=rc))
        name = BASE+'-gemini'
        self.assertEqual(route(1)['missing'], [name])
        self.launcher('gemini')
        expected = ('--require-version',name+'=1.0')
        data = route(0,*expected)
        self.assertEqual(data['status'],'READY')
        item = data['evidence'][name]
        self.assertTrue(item['present'] and item['loaded'] and item['version_match'])
        self.assertEqual(len(item['sha256']),64)
        self.assertIsNone(item['execution'])
        self.assertEqual(route(4,'--require-version',name+'=0')['status'],'VERSION_MISMATCH')
        (self.skills/name).rename(self.root/'away')
        self.assertEqual(route(1)['missing'],[name])
        (self.root/'away').rename(self.skills/name)
        self.assertEqual(route(0)['status'],'READY')

    def test_installer_custom_and_collision(self):
        path = self.skills/'vmax-review/SKILL.md'
        path.write_text('custom')
        self.assertIn('保留自訂',self.cli('install'))
        self.assertEqual(path.read_text(),'custom')
        name = self.launcher('gemini')
        (self.skills/name).rename(self.skills/'wrong')
        data = json.loads(self.cli('route','國語簡報','--strict','--platform','gemini',rc=1))
        self.assertIn(name,data['missing'])
        self.assertIn('wrong',data['conflicts'])

    def test_duplicate_alias_and_empty_body(self):
        name = self.launcher('gemini')
        duplicate = self.skills/'copy'
        shutil.copytree(self.skills/name, duplicate)
        result = json.loads(self.cli('route','國語簡報','--strict',rc=5))
        self.assertEqual(result['status'],'CONFLICT')
        self.assertEqual(result['conflicts']['copy'],name)
        duplicate.rename(self.root/'copy')
        path = self.skills/name/'SKILL.md'
        path.write_text(f'---\nname: {name}\ndescription: test\n---\n')
        result = json.loads(self.cli('route','國語簡報','--strict',rc=1))
        self.assertTrue(result['evidence'][name]['present'])
        self.assertFalse(result['evidence'][name]['loaded'])

    def test_qualified_restriction(self):
        q = '請製作學習單，不要製作簡報'
        self.assertIn('助手', self.cli('route',q))
        self.assertNotIn('bee-slide-layout', self.cli('route',q))
        for q in ['只檢查簡報並製作學習單','只檢查簡報，另做學習單','只檢查簡報，同時製作學習單及海報']:
            with self.subTest(q=q):
                text=self.cli('plan','P｜'+q)
                self.assertIn('製作講義與答案',text)
                self.assertNotIn('製作簡報並試放',text)
                if '海報' in q:
                    self.assertIn('套用品牌視覺',text)


if __name__ == '__main__':
    unittest.main(verbosity=2)
