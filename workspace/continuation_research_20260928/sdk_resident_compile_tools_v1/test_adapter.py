"""Local compile-only adaptation checks; no network or operation preparation."""
import ast
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import adapter


class AdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c, cls.ack = adapter.dependencies()
        cls.candidate = Path(__file__).resolve().parent.parent/'sdk_resident_candidate_v1/candidate-v1'

    def test_new_window_and_original_identity(self):
        self.assertEqual(self.c.DEADLINE, 1790629200)
        self.assertEqual(self.c.BOOT, 'f8e6ec29-0289-483e-b26e-de0fb325fd54')
        self.assertEqual(self.c.WORKSPACE, Path(__file__).resolve().parents[2])

    def test_exact_candidate_and_no_runtime_payload(self):
        cm, raw, files = adapter.validate_candidate(self.c, self.candidate)
        self.assertEqual(self.c.ident(raw)['sha256'], adapter.CANDIDATE_SHA)
        self.assertEqual(cm['abi'], 28)
        self.assertEqual(len(cm['sources']), 1009)
        self.assertEqual(set(files), {'candidate-manifest.json','remote_compile.py'} |
                         {'source/'+n for n in cm['sources']})
        self.assertNotIn('driver.py', files)
        self.assertFalse(cm['runtime_qualified'])

    def test_candidate_tamper_rejected(self):
        real = self.c.regular
        def changed(path):
            value = real(path)
            return value+b' ' if path == self.candidate/'manifest.json' else value
        with patch.object(self.c, 'regular', side_effect=changed):
            with self.assertRaisesRegex(ValueError, 'Exact independently reviewed'):
                adapter.validate_candidate(self.c, self.candidate)

    def test_source_tamper_rejected(self):
        real = self.c.regular
        def changed(path):
            value = real(path)
            return value+b'\n' if path == self.candidate/'source/kernel.csl' else value
        with patch.object(self.c, 'regular', side_effect=changed):
            with self.assertRaisesRegex(ValueError, 'Exact resident source kernel'):
                adapter.validate_candidate(self.c, self.candidate)

    def test_remote_compiler_remains_bounded_and_runtime_free(self):
        source = adapter.remote_source(self.c).decode()
        ast.parse(source)
        self.assertIn("candidate['compiler_params']==m['params']", source)
        self.assertNotIn("candidate['params']", source)
        self.assertIn("runtime_sessions_requested=0", source)
        self.assertIn("m['compile_seconds']==1200", source)
        self.assertIn("support.command('compile',args,1200", source)
        self.assertIn('max(ends)<=48128', source)
        self.assertNotIn('SdkRuntime', source)

    def test_namespace_and_no_checkpoint_fixture_claim(self):
        code = adapter.adapted_source()
        ast.parse(code)
        self.assertIn('/home/ubuntu/qeq-sdkresident3000-20260928-compile-', code)
        self.assertNotIn('/home/ubuntu/qeq-sdkbridge3000-20260926-compile-', code)
        self.assertIn('runtime_inputs_packaged=False', code)
        self.assertNotIn('fixture_input_sha256=', code)
        self.assertIn('1680+4020', code)


if __name__ == '__main__':
    unittest.main()
