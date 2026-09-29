"""Synthetic/mock audit controls only; do not inspect actual device evidence."""
import copy
import importlib.util
import io
import json
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('rowscratch_actual_review',HERE/'audit_actual.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
OUT=HERE/'actual-auditor-tests-v1'

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.common,_=audit.helpers()
        with np.load(audit.ROOT/'host/evidence-v1/arrays.npz',allow_pickle=False) as z:cls.arrays=dict(z)
        cls.output=OUT/'mock-capture'
        shutil.copytree(HERE/'independent-driver-tests-v1/success',cls.output)
        cap=cls.common.small_json(cls.output/'capture.json')
        report=dict(status='PASS_NATIVE_SDK_PRINCIPAL192_S_T_S_T',scalar_calls=4,output_scalars=768,raw_record_count=31,calls=cap['calls'])
        with (cls.output/'result.json').open('x') as f:json.dump(report,f)

    def test_mock_complete_capture(self):
        report=audit.check_capture(self.output,self.arrays,self.common)
        self.assertEqual((report['raw_records'],report['operations'],report['output_scalars']),(31,50,768))
        self.assertEqual(report['repeat_bit_differences'],dict(s=0,t=0))

    def test_failed_incomplete_and_wrong_order_rejected(self):
        original=self.common.small_json(self.output/'capture.json')
        for variant in ('error','stop','order','partial','missing'):
            changed=copy.deepcopy(original)
            if variant=='error':changed['error']='injected'
            elif variant=='stop':changed['stop_error']='injected'
            elif variant=='order':changed['operations'][0],changed['operations'][1]=changed['operations'][1],changed['operations'][0]
            elif variant=='partial':changed['records'][0]['complete']=False
            else:changed['records'].pop()
            read=self.common.small_json
            with patch.object(self.common,'small_json',side_effect=lambda p:changed if Path(p).name=='capture.json' else read(p)):
                with self.assertRaises(ValueError):audit.check_capture(self.output,self.arrays,self.common)

    def test_exact_boundary_and_nonfinite(self):
        arrays=dict(self.arrays)
        arrays['exact_sum_numerators']=np.full((192,2),'0')
        arrays['abs_sum_numerators']=np.full((192,2),'16777182')
        arrays['product_grid_exponents']=np.zeros((192,2),dtype='i4')
        a=np.full((8,8,3),34,dtype='f4')
        self.assertEqual(audit.numerical(a,arrays,0)['max_error_over_bound'],1)
        a.flat[0]=np.nextafter(np.float32(34),np.float32(np.inf))
        with self.assertRaisesRegex(ValueError,'bound'):audit.numerical(a,arrays,0)
        for bits in (1,0x7f800000,0xff800000,0x7fc00000):
            a.view('u4').flat[0]=bits
            with self.assertRaisesRegex(ValueError,'Nonfinite/subnormal'):audit.numerical(a,arrays,0)

    def test_native_low16_and_value_corruptions(self):
        arrays=dict(self.arrays)
        for key in ('input_mat_rows_buf','input_mat_vals_buf','input_x_s'):
            arrays=dict(self.arrays);arrays[key]=arrays[key].copy()
            arrays[key].view('u2' if arrays[key].dtype==np.dtype('u2') else 'u4').flat[0]^=1
            with self.assertRaisesRegex(ValueError,'echo'):audit.check_capture(self.output,arrays,self.common)

    def test_stage_inventory_and_duplication(self):
        ops,_=audit.protocol()
        expected=[(n,None) for n in ('constructor_begin','constructor_end','load_begin','load_end','run_begin','run_end')]
        for item in ops:
            prefix='entrypoint' if item['operation']=='launch' else item['operation'];field=item.get('label',item['symbol'])
            expected.extend([(prefix+'_begin',field),(prefix+'_end',field)])
        expected.extend([('stop_begin',None),('stop_end',None)])
        def encoded(events):return '\n'.join(json.dumps(dict(host_stage=n,field=f,scope='orchestration progress only')) for n,f in events)
        with patch.object(Path,'read_text',return_value=encoded(expected)):
            self.assertEqual(audit.stages(Path('never-read')),108)
        with patch.object(Path,'read_text',return_value=encoded(expected+expected[-1:])):
            with self.assertRaises(ValueError):audit.stages(Path('never-read'))

if __name__=='__main__':
    OUT.mkdir(exist_ok=False);log=io.StringIO()
    r=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    result=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,errors=len(r.errors),failures=len(r.failures),audit_sha256=audit.sha(HERE/'audit_actual.py'),test_sha256=audit.sha(Path(__file__)),scope='Synthetic/local-mock controls; actual device capture not accessed')
    with (OUT/'result.json').open('x') as f:json.dump(result,f,indent=2)
    with (OUT/'tests.txt').open('x') as f:f.write(log.getvalue())
    print(log.getvalue());print(json.dumps(result,indent=2))
    raise SystemExit(0 if r.wasSuccessful() else 2)
