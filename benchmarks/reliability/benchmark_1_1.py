"""1.1 retains all 12 inherited cases and exercises four distinct routing policies."""
import json
import sys
import time
import unittest
import subprocess
from pathlib import Path
import benchmark as v1

ENTRY = 'vmax-teaching-skills'
CHAT = ENTRY+'-chatgpt-work'


class Lab11(v1.Lab):
    def route_platform(self, platform, rc):
        code, raw = self.cli('route','接續上次國語視覺簡報','--platform',platform,'--strict')
        self.assertEqual(code,rc,raw)
        result=json.loads(raw)
        self.assertEqual(result['exit'],rc)
        return result

    def test_P1_pinned_missing(self):
        self.install_fixture()
        (self.skills/CHAT).rename(self.root/'removed')
        self.assertTrue((self.skills/ENTRY/'SKILL.md').is_file())
        result=self.route_platform('chatgpt',1)
        self.assertEqual(result['missing'],[CHAT])
        self.assertFalse(result['evidence'][CHAT]['loaded'])

    def test_P2_canonical(self):
        self.install_fixture()
        (self.skills/CHAT).rename(self.root/'removed')
        for platform in ['auto','codex']:
            result=self.route_platform(platform,0)
            self.assertEqual(result['status'],'READY')
            self.assertEqual(result['missing'],[])
            self.assertIn(ENTRY,result['skills'])
            self.assertTrue(result['evidence'][ENTRY]['loaded'])
            self.assertFalse(result['evidence'][ENTRY]['executed'])

    def test_P3_no_entry(self):
        self.install_fixture()
        for name in [CHAT,ENTRY]:
            (self.skills/name).rename(self.root/name)
        result=self.route_platform('auto',1)
        self.assertEqual(result['missing'],[ENTRY])
        self.assertFalse(result['evidence'][ENTRY]['discovered'])

    def test_P4_collision(self):
        self.install_fixture(collision=True)
        result=self.route_platform('chatgpt',1)
        self.assertEqual(result['conflicts'][ENTRY],CHAT)
        self.assertIn(CHAT,result['missing'])
        self.assertNotEqual(result['status'],'READY')


def main():
    versions={k:subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()
              for k,p in [('os',v1.OS),('teaching',v1.TEACH)]}
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Lab11)
    failed=suite.countTestCases()!=16
    for case in suite:
        result=unittest.TestResult()
        case.log=[]
        start=time.monotonic()
        case.run(result)
        status='ERROR' if result.errors else 'FAIL' if result.failures else 'NOT_RUN' if result.skipped else 'PASS'
        failed |= status!='PASS'
        print(json.dumps(dict(benchmark='1.1',case=case._testMethodName[5:],status=status,
                              versions=versions,runner=v1.digest(Path(__file__)),base_runner=v1.digest(Path(v1.__file__)),
                              seconds=round(time.monotonic()-start,4),human_seconds=None,evidence=case.log),
                         ensure_ascii=False))
        for test,msg in result.failures+result.errors:
            print(test,msg,file=sys.stderr)
    return int(failed)


if __name__=='__main__':
    sys.exit(main())
