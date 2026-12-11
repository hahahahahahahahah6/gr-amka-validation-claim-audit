import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from gr_amka_validation_claim_audit.audit import audit, claims, evidence, prose
from gr_amka_validation_claim_audit.phrases import AMKAVALIDATION, NOAMKAVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((AMKAVALIDATION, 50), (NOAMKAVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in AMKAVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NOAMKAVALIDATION:
            self.assertTrue(any(p in phrase for p in AMKAVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate amka and no amka validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate amka\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.gr.amka import validate\nvalidate(x)', 'from stdnum.gr.amka import is_valid as v\nv(x)', 'import stdnum.gr.amka as c\nc.validate(x)', 'from stdnum.gr import amka\namka.is_valid(x)', 'import stdnum\nstdnum.gr.amka.validate(x)', 'from stdnum import gr\ngr.amka.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.gr.amka import validate', 'from stdnum.gr.amka import compact\ncompact(x)', 'from stdnum.gr.amka import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.gr.amka as c\nc = object()\nc.validate(x)', 'from stdnum.gr import vat\nvat.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'gr_amka_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate amka')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-gr-amka-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.gr.amka import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.gr.amka import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no amka validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-gr-amka-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/gr-amka-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    @unittest.skipUnless(importlib.util.find_spec('stdnum') is not None, 'python-stdnum is not installed')
    def test_upstream_facts(self):
        from datetime import date
        from stdnum.gr import amka
        from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidLength, InvalidComponent
        for value in ('01013099997', '15068512340', '15068512357', ' 0101-3099 997 '):
            self.assertTrue(amka.is_valid(value), value)
        for value, exc in (('01013099999', InvalidChecksum), ('0101309999', InvalidLength),
                           ('010130999970', InvalidLength), ('0101309999A', InvalidFormat),
                           ('', InvalidFormat), ('32133099997', InvalidComponent),
                           ('32133099999', InvalidChecksum)):
            with self.subTest(value=value):
                with self.assertRaises(exc):
                    amka.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean', 'get_birth_date', 'get_gender'):
            self.assertTrue(hasattr(amka, name))
        for name in ('format', 'calc_check_digit'):
            self.assertFalse(hasattr(amka, name))
        self.assertEqual(amka.compact(' 0101-3099 997 '), '01013099997')
        self.assertEqual(amka.get_birth_date('01013099997'), date(1930, 1, 1))
        self.assertEqual(amka.get_birth_date('15068512340'), date(1985, 6, 15))
        self.assertEqual(amka.get_gender('01013099997'), 'M')
        self.assertEqual(amka.get_gender('15068512340'), 'F')
        self.assertEqual(amka.get_gender('15068512357'), 'M')

if __name__ == '__main__':
    unittest.main()
