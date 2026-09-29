"""Corrected platform-independent test fixture; never writes a candidate."""
import json,unittest
from pathlib import Path
from unittest import mock
import derive as d
import freeze_reviewed as f

class Tests(unittest.TestCase):
    def prepared(self,variant):
        settings=d.VARIANTS[variant];preview=d.CHO/settings['directory']/'review-v1/manifest.json'
        pin=d.identity(d.read(preview))['sha256'];real=f.read
        def reading(path):
            if Path(path)==f.HERE/f.CORRECTED_TEST:
                return json.dumps(dict(passed=True,known_terminated=True,returncode=0,failure=None)).encode()
            return real(path)
        with mock.patch.object(f,'read',side_effect=reading):return f.contents(variant,pin)

    def test_both_complete_variants_preserve_all_sources_and_inputs(self):
        parent,original,carried=d.source()
        for variant,settings in d.VARIANTS.items():
            result,files,artifacts=self.prepared(variant)
            self.assertEqual(len(files),39);self.assertEqual(artifacts,carried)
            self.assertEqual({n:b for n,b in files.items() if n!='kernel.csl'},
                             {n:b for n,b in original.items() if n!='kernel.csl'})
            self.assertEqual(files['kernel.csl'],d.transform(original['kernel.csl'],variant))
            for key in ('abi_version','abi','params','carried_parent_files'):
                self.assertEqual(result[key],parent[key])
            self.assertEqual(result['immediate_parent_candidate']['manifest_sha256'],d.PARENT_SHA)
            self.assertEqual(result['outlined_scalar_helpers'],list(settings['functions']))
            self.assertEqual(result['maximum_compute_text_saving_target_bytes'],6144)
            self.assertEqual(result['rhs_policy'],'centered first-projection cached chi')
            self.assertEqual(result['maximum_variant_count'],2)
            self.assertFalse(result['native_qualified'])
            self.assertFalse((d.CHO/settings['directory']/'candidate-v1').exists())

    def test_failed_capture_is_history_not_admission(self):
        for variant in d.VARIANTS:
            result,_,_=self.prepared(variant)
            prefix='../'+f.HERE.name+'/'
            self.assertNotIn(prefix+'freezer-tests-v1/result.json',result['local_qualification_files'])
            self.assertIn(prefix+f.CORRECTED_TEST,result['local_qualification_files'])
            self.assertEqual(result['freezer_admission_test'],f.CORRECTED_TEST)
            failed=result['preserved_failed_freezer_test']
            self.assertFalse(failed['admission_evidence'])
            self.assertEqual({k:failed[k] for k in ('bytes','sha256')},
                             d.identity(d.read(f.HERE/'freezer-tests-v1/result.json')))

    def test_explicit_review_pin_required(self):
        for variant in d.VARIANTS:
            with self.assertRaises(ValueError):f.contents(variant,'0'*64)

    def test_freeze_rejects_failed_admission_before_creation(self):
        with mock.patch.object(d,'passed',side_effect=ValueError('no successful tests')):
            with self.assertRaises(ValueError):f.freeze('A','0'*64)
        self.assertFalse((d.CHO/d.VARIANTS['A']['directory']/'candidate-v1').exists())

if __name__=='__main__':unittest.main(verbosity=2)
