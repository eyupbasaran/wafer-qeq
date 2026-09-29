import ast,copy,unittest
import derive as d
class Tests(unittest.TestCase):
    def test_source_contract_exact_params(self):
        scope=dict(need=d.need);exec(d.contract(),scope);cm=d.read(d.CANDIDATE/'manifest.json');scope['verify_sources_contract'](cm)
        for key,value in [('abi_version',1),('params',dict(cases=14,capacity=1276)),('compile_qualified',True)]:
            with self.assertRaises(ValueError):scope['verify_sources_contract'](cm|{key:value})
    def test_generated_sources_and_bootstrap(self):
        made=d.outputs();r=dict(__file__=str(d.HERE/'remote.py'),__name__='synthetic_remote');exec(made['remote.py'],r)
        self.assertEqual(r['PARAMS'],d.PARAMS);self.assertIn(d.STATUS,made['remote.py'].decode())
        self.assertEqual(r['BOUNDS']['compile_seconds'],600)
        self.assertIn("memory['stored_compute_images']==1",made['remote.py'].decode())
        self.assertIn('48128',made['remote.py'].decode())
        raw,contract=d.bootstrap_source();self.assertEqual(contract['outer_seconds'],840);compile(raw,'not executed','exec')
        for n,b in made.items():compile(b,n,'exec')
    def test_actual_complete_scalar_custody(self):
        p=d.predecessor(d.PRIOR_RECEIPT);self.assertEqual(p['complete_scalar_cases'],14);self.assertEqual(p['operation_returncode'],0)
        with self.assertRaises(ValueError):d.predecessor('0'*64)
if __name__=='__main__':unittest.main()
