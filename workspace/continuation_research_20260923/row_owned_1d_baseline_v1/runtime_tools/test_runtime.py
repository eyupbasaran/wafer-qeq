import unittest
import ast
import prepare_runtime as p
import driver

class Tests(unittest.TestCase):
    def scope(self):
        pins=dict(checkpoint_update=55,geometry=[40,25],compile_records=p.RECORDS,nonbuild_files={},driver_cli=p.driver_cli(p.COMPILE_RECEIPT),driver_contract=p.driver_contract())
        out=p.sources(p.COMPILE_RECEIPT,35952,pins)
        s=dict(__name__='source_test',__file__='remote_once.py');exec(out['remote_once.py'],s)
        return out,s
    def test_source_scope_and_bounds(self):
        out,s=self.scope();self.assertEqual(s['PARAMS'],driver.PARAMS);self.assertEqual(s['BOUNDS'],p.BOUNDS)
        self.assertEqual(s['JOB'],p.JOB);self.assertEqual(s['COMPILE_RECEIPT_SHA'],p.COMPILE_RECEIPT)
        for n,raw in out.items():compile(raw,n,'exec')
        self.assertIn(b'compile_control_v2',out['launch_once.py']);self.assertIn(b'row-owned1d-checkpoint55-runtime-v1',out['remote_once.py'])
    def test_no_wrong_receipt_or_memory(self):
        for receipt,memory in [('a'*64,35952),(p.COMPILE_RECEIPT,35953)]:
            with self.assertRaises(ValueError):p.sources(receipt,memory,{})
    def test_driver_contract(self):
        _,s=self.scope();r=dict(p.driver_contract(),primary_error=None,stop_error=None,
            counters=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=3,start_launch_calls=1,d2h_calls=26,stop_calls=1))
        s['verify_driver_result'](r)
        r['counters']['start_launch_calls']=2
        with self.assertRaises(ValueError):s['verify_driver_result'](r)
    def test_cli_scope(self):
        cli=p.driver_cli(p.COMPILE_RECEIPT);self.assertEqual(cli.count('--compile-receipt-sha256'),1)
        self.assertNotIn('--matrix-fixture',cli);self.assertIn('--prefixes',cli);self.assertEqual(cli[-1],p.COMPILE_RECEIPT)
    def test_actual_readonly_driver_preflight(self):
        proof=driver.preflight(p.COMPILED/'build',p.COMPILED/'candidate-manifest.json',p.COMPILED/'retrieval-manifest.json',p.COMPILE_RECEIPT)
        self.assertTrue(proof['exact_compiled_inventory']);self.assertEqual(proof['initializer_images'],1000)

if __name__=='__main__':unittest.main()
