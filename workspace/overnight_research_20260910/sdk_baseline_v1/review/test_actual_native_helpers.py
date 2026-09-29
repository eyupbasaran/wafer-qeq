"""Local actual-auditor tests using prior mock captures, never device evidence."""
from pathlib import Path
import argparse
import copy
import importlib.util
import io
import json
import unittest
from unittest.mock import patch
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('native_actual_check',HERE/'audit_actual_native.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
OUT=None


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helper=audit.common_helpers()
        with np.load(audit.ROOT/'host/evidence-v1/arrays.npz',allow_pickle=False) as z:
            cls.arrays={name:z[name].copy() for name in z.files}
        cls.capture_path=HERE/'driver-tests-v1/success'

    def test_independent_mock_full_capture_passes(self):
        result,capture=audit.check_capture(self.capture_path,self.arrays,self.helper)
        self.assertEqual((result['raw_records'],result['operations'],result['output_scalars']),(31,50,12000))
        self.assertEqual(result['repeat_bit_differences'],dict(s=0,t=0))
        self.assertTrue(all(x['violations']==0 for x in result['numerical']))

    def test_incomplete_or_misordered_capture_fails(self):
        original=self.helper.small_json(self.capture_path/'capture.json')
        for variant in ('error','stop','order','partial','missing'):
            changed=copy.deepcopy(original)
            if variant=='error':changed['error']='injected'
            elif variant=='stop':changed['stop_error']='injected'
            elif variant=='order':changed['operations'][0],changed['operations'][1]=changed['operations'][1],changed['operations'][0]
            elif variant=='partial':changed['records'][0]['complete']=False
            else:changed['records'].pop()
            read=self.helper.small_json
            with patch.object(self.helper,'small_json',side_effect=lambda path:changed if Path(path).name=='capture.json' else read(path)):
                with self.assertRaises(ValueError):audit.check_capture(self.capture_path,self.arrays,self.helper)

    def test_independent_exact_bound_and_subnormal_rejection(self):
        arrays=dict(self.arrays)
        arrays['exact_sum_numerators']=np.full((3000,2),'0')
        arrays['abs_sum_numerators']=np.full((3000,2),'16777099')
        arrays['product_grid_exponents']=np.zeros((3000,2),dtype=np.int32)
        actual=np.full((25,40,3),117,dtype=np.float32)
        self.assertEqual(audit.check_numerical(actual,arrays,0)['violations'],0)
        actual.flat[0]=np.nextafter(np.float32(117),np.float32(np.inf))
        with self.assertRaisesRegex(ValueError,'bound failed'):audit.check_numerical(actual,arrays,0)
        actual.view(np.uint32).flat[0]=1
        with self.assertRaisesRegex(ValueError,'subnormal'):audit.check_numerical(actual,arrays,0)

    def test_independent_stored_elf_parser_matches_all34_preserved_images(self):
        workspace=audit.ROOT.parents[1]
        build=workspace/'profiling_20260905/sdk_spmv_baseline_v1/stage_c_v2/compiler_diagnostic_v1/evidence/build-source-no-routes'
        report=self.helper.small_json(HERE/'test-evidence-20260909T221742381615Z/preserved-105-images.json')
        self.assertEqual(len(report['images']),34)
        for record in report['images']:
            path=build/record['file'];compute=path.parent==build/'bin'
            self.assertEqual(audit.independent_elf(path,record['file'],compute),record)

    def test_108_host_receipts_and_duplicate_rejection(self):
        operations,_=audit.expected_protocol()
        sequence=[(name,None) for name in ('constructor_begin','constructor_end','load_begin','load_end','run_begin','run_end')]
        for operation in operations:
            name='entrypoint' if operation['operation']=='launch' else operation['operation']
            field=operation.get('label',operation['symbol'])
            sequence += [(name+'_begin',field),(name+'_end',field)]
        sequence += [('stop_begin',None),('stop_end',None)]
        for suffix,entries in (('complete',sequence),('duplicate',sequence+[sequence[-1]])):
            path=OUT/(suffix+'.stderr')
            with path.open('x') as f:
                for stage,field in entries:f.write(json.dumps(dict(host_stage=stage,field=field,scope='orchestration progress only'))+'\n')
            if suffix=='complete':self.assertEqual(audit.check_stages(path,self.helper),108)
            else:
                with self.assertRaisesRegex(ValueError,'receipt'):audit.check_stages(path,self.helper)


def main():
    global OUT
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path)
    OUT=parser.parse_args().output.resolve()
    if not OUT.is_relative_to(HERE.resolve()):raise ValueError('Review namespace')
    OUT.mkdir(exist_ok=False);log=io.StringIO()
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record=dict(status='PASS_LOCAL_NATIVE_ACTUAL_AUDITOR_HELPERS' if result.wasSuccessful() else 'FAIL_LOCAL_NATIVE_ACTUAL_AUDITOR_HELPERS',
                tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                audit_script_sha256=audit.sha(HERE/'audit_actual_native.py'),test_script_sha256=audit.sha(Path(__file__)),
                scope='Local mock-capture tests and preserved34-image ELF comparison; no actual-native audit run.')
    with (OUT/'tests.txt').open('x') as f:f.write(log.getvalue())
    with (OUT/'result.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2));return 0 if result.wasSuccessful() else 1


if __name__=='__main__':raise SystemExit(main())
