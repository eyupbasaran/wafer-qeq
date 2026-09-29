import ast,json,unittest
import derive as d

class Tests(unittest.TestCase):
    def test_all_five_sources_compile_in_memory(self):
        made=d.outputs();self.assertEqual(len(made),5)
        for n,raw in made.items():compile(raw,n,'exec')
        remote=made['remote.py'].decode()
        self.assertIn("memory['stored_compute_images']==1000",remote)
        self.assertIn("memory['max_low_memory_end']<=48128",remote)
        self.assertIn('compile_seconds=1200',remote)
        self.assertIn('--max-parallelism=2',remote)
        self.assertIn("data.inspect_build(ROOT/'build',initializer)",remote)
        self.assertIn('operator_static_fit_proven=True',remote)
        self.assertNotIn('resident_static_fit_proven=True',remote)

    def test_exact_real_candidate_contract_and_reject_mutations(self):
        c=json.loads((d.CANDIDATE/'candidate-v1/manifest.json').read_text())
        im=json.loads((d.CANDIDATE/'candidate-v1/initializer-manifest.json').read_text())
        scope=dict(need=d.need,INITIALIZER_SHA=d.INITIALIZER_SHA)
        exec(d.source_contract(),scope);f=scope['verify_sources_contract'];f(c,im)
        for key,value in [('old_neumaier_output_hash_applicable',True),('observed_first_native_Hp_replayed',True),('declared_profile_state_bytes',0)]:
            x=dict(c);x[key]=value
            with self.assertRaises(ValueError):f(x,im)

    def test_deferred_predecessor_and_bounded_detachment(self):
        for receipt in (None,'','placeholder'):
            with self.assertRaises(ValueError):d.predecessor(receipt)
        source,contract=d.bootstrap_source()
        self.assertIn('os.fork()',source)
        self.assertIn('child.wait(timeout=1440)',source)
        self.assertIn('Preserved predecessor receipt',source)
        self.assertNotIn('Closed failed predecessor exit retained',source)
        made=d.outputs();self.assertIn(d.PRIOR_JOB,made['control.py'].decode())
        self.assertNotIn('prior_preserved=',made['lifecycle.py'].decode())
        self.assertFalse((d.HERE/'control.py').exists())

if __name__=='__main__':unittest.main(verbosity=2)
