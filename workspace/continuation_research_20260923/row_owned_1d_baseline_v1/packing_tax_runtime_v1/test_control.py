"""Source, actual saved compile and synthetic provenance tests; no native calls."""
import ast,copy,json,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import prepare as p
import finalize as f
RECEIPT='d8a3f24f7bbbf67db14d68dbf0796c327bba117f88e6464dc9bd73a07e1bcaa8'

def actual_files():
    receipt=p.read(p.COMPILED/'retrieval-manifest.json')
    files={n:(p.COMPILED/n).read_bytes() for n in receipt['files'] if n.startswith('build/')}
    files['provenance/compile-receipt.json']=(p.COMPILED/'retrieval-manifest.json').read_bytes()
    for dst,src in p.RECORDS.items():files[dst]=(p.COMPILED/src).read_bytes()
    for dst,path in {'simulator_driver.py':p.CANDIDATE/'driver.py','contract.py':p.CANDIDATE/'contract.py',
        'fixture/manifest.json':p.FIXTURE/'manifest.json','fixture/inputs.npz':p.FIXTURE/'inputs.npz'}.items():files[dst]=path.read_bytes()
    memory=p.read(p.COMPILED/'memory.json')
    pins=dict(geometry=[1,1],cases=14,entries=350,static_memory_end=memory['max_low_memory_end'],candidate_sha256=p.CANDIDATE_SHA,
        compile_records=p.RECORDS,nonbuild_files={n:p.item(v) for n,v in files.items() if not n.startswith('build/')},
        driver_cli=p.driver_cli(RECEIPT),driver_contract=p.driver_contract())
    made=p.sources(RECEIPT,memory['max_low_memory_end'],pins)
    files['process_support.py']=made['process_support.py'];pins['nonbuild_files']['process_support.py']=p.item(files['process_support.py'])
    made=p.sources(RECEIPT,memory['max_low_memory_end'],pins);files['remote_once.py']=made['remote_once.py']
    scope={'__name__':'packing_test_remote','__file__':str(p.OUT/'remote_once.py')}
    exec(compile(made['remote_once.py'],scope['__file__'],'exec'),scope)
    return made,files,scope

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.made,cls.files,cls.remote=actual_files()
    def test_actual_compiler_ack_and_all_ELFs(self):
        proof=p.compile_gate(RECEIPT)
        self.assertTrue(proof['all_ELFs_replayed'] and proof['all_results_acknowledged'])
        self.assertEqual(proof['candidate_manifest_sha256'],p.CANDIDATE_SHA)
        with self.assertRaises(ValueError):p.compile_gate('0'*64)
    def test_actual_package_and_driver_unchanged(self):
        got=self.remote['validate_provenance'](self.files)
        self.assertEqual((got['cases'],got['entries'],got['geometry']),(14,350,[1,1]))
        self.assertFalse(any('oracle' in n or 'audit' in n or 'DENSE' in n for n in self.files))
        self.assertEqual(self.files['simulator_driver.py'],(p.CANDIDATE/'driver.py').read_bytes())
        self.assertEqual(self.files['contract.py'],(p.CANDIDATE/'contract.py').read_bytes())
    def test_changed_build_input_or_extra_oracle_rejected(self):
        for name in ('fixture/inputs.npz','simulator_driver.py','build/out.json'):
            bad=dict(self.files);bad[name]+=b' '
            with self.assertRaises(ValueError):self.remote['validate_provenance'](bad)
        with self.assertRaises(ValueError):self.remote['validate_provenance'](self.files|{'oracle-local-only.npz':b'bad'})
    def test_fixed_envelope_all_steps_no_numeric_UID_rewrite(self):
        s=self.made['remote_once.py'].decode();life=self.made['lifecycle.py'].decode()
        self.assertEqual(self.remote['BOUNDS'],p.BOUNDS);self.assertEqual(self.remote['PARAMS'],p.PARAMS)
        for x in ('os.getuid() == 1000','start_entrypoints_max=350','cases=14','fabric_width=8'):
            self.assertIn(x,s)
        self.assertIn('start_entrypoints_max=350,H_applications_max=0,cases=14',life)
        self.assertIn('runtime_seconds\']==600',life);self.assertIn('runner_seconds\']==780',life)
        self.assertIn('time.time()+840+180',life)
        launch=self.made['launch_once.py'].decode();self.assertIn('/packing_tax_compile_v1',launch)
        self.assertNotIn('old=WORKSPACE/\'continuation_research_20260923/row_owned_1d_baseline_v1/scalar',launch)
        self.assertIn('child.wait(timeout=840)',launch)
    def test_result_validator_and_error_custody(self):
        good=p.driver_contract()|dict(primary_error=None,stop_error=None)
        self.remote['verify_driver_result'](good)
        for bad in (good|{'completed_calls':349},good|{'completed_cases':13},good|{'sdk_stop_returned':False},good|{'primary_error':'bad'}):
            with self.assertRaises(ValueError):self.remote['verify_driver_result'](bad)
        clean=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None,
            **{k:False for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit')})
        f.clean_runtime(clean)
        for k in ('timeout','monitor_error','descendants_after_leader_exit'):
            with self.assertRaises(ValueError):f.clean_runtime(clean|{k:True})
    def test_frozen_auditor_and_independent_admission(self):
        self.assertEqual(p.item(p.AUDITOR.read_bytes())['sha256'],p.AUDITOR_SHA)
        self.assertEqual(p.item((p.SOURCE/'INDEPENDENT_MICROKERNEL_ADMISSION.md').read_bytes())['sha256'],
            '4e0b13f0c2d370464db6888c70c014520d7de484d83386fa180d6fe003ae7087')
        self.assertNotIn('halo',p.compile_gate.__code__.co_names)

if __name__=='__main__':unittest.main()
