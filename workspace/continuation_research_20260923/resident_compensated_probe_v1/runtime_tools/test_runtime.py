"""Synthetic source/provenance tests, with no preparation, network or SDK use."""
import ast
import copy
import json
import unittest
from unittest.mock import patch
import prepare_runtime as p

def example():
    raw=(p.CANDIDATE/'manifest.json').read_bytes();candidate=json.loads(raw)
    operation=dict(status=p.COMPILE_STATUS,compile_invocations=1,runtime_sessions_requested=0,
        scientific_entrypoints=0,stored_compute_images=1000,static_memory_end=40000,
        candidate_manifest_sha256=p.CANDIDATE_SHA,
        input_arrays_sha256='9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1')
    status=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,timeout=False,
        trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
        monitor_error=None,spawn_error=None,descendants_after_leader_exit=[],termination=None)
    memory=dict(stored_compute_images=1000,max_low_memory_end=40000)
    initialized=dict(status='PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS',compute_images=1000,
        logical_elements_checked=3108000,matrix_bytes_checked=8976000)
    files={'build/'+str(i):b'SYNTHETIC_NONELF' for i in range(1000)}
    records={'candidate-manifest.json':'candidate-manifest.json','provenance/compile-operation.json':'operation.json',
        'provenance/compile-status.json':'logs/compile.status.json','provenance/compile-memory.json':'memory.json',
        'provenance/initialized-memory.json':'initialized-memory.json'}
    files.update({'candidate-manifest.json':raw,'provenance/compile-operation.json':json.dumps(operation).encode(),
        'provenance/compile-status.json':json.dumps(status).encode(),'provenance/compile-memory.json':json.dumps(memory).encode(),
        'provenance/initialized-memory.json':json.dumps(initialized).encode(),'simulator_driver.py':b'FAKE',
        'fixture/native-manifest.json':b'FAKE'})
    inventory={n:p.identity(raw) for n,raw in files.items() if n.startswith('build/')}
    inventory.update({source:p.identity(files[dest]) for dest,source in records.items()})
    inventory.update({'source/'+n:pin for n,pin in candidate['sources'].items()})
    receipt=dict(job=p.COMPILE_JOB,returncode=0,files=inventory)
    files['provenance/compile-receipt.json']=json.dumps(receipt).encode();sha=p.sha(files['provenance/compile-receipt.json'])
    pins=dict(resident_abi=4,H_applications_max=3,geometry=[40,25],compile_records=records,
        nonbuild_files={n:p.identity(raw) for n,raw in files.items() if not n.startswith('build/')},
        driver_cli=p.driver_cli(sha),driver_contract=p.driver_contract())
    sources=p.sources(sha,40000,pins);files['remote_once.py']=sources['remote_once.py']
    scope=dict(__file__='FAKE/remote_once.py',__name__='synthetic_resident')
    exec(compile(sources['remote_once.py'],'synthetic','exec'),scope)
    package=dict(remote_namespace=p.COMPILE_NAMESPACE,candidate_manifest_sha256=p.CANDIDATE_SHA)
    result=dict(status='PASS_COMPLETE_RETRIEVAL',receipt_sha256=sha,operation_returncode=0)
    ack=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=sha,job=p.COMPILE_JOB,returncode=0,
        ssh_known_terminated=True,remote_completion_confirmed=True,acknowledged_operation_status=p.COMPILE_STATUS,
        acknowledged_operation_returncode=0,all_jobs_received=True,shutdown_timer_cancelled=True,
        final_shutdown_requested=False,final_deadline_uptime=None)
    return dict(sources=sources,files=files,scope=scope,sha=sha,
        gate=[sha,receipt,operation,status,memory,initialized,package,candidate,result,ack])

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.e=example()
    def test_future_compile_and_ACK_fail_closed(self):
        gate=p.compile_gate();r=gate.validate(*self.e['gate']);self.assertEqual(r['candidate_manifest_sha256'],p.CANDIDATE_SHA)
        for index,name,value in [(2,'runtime_sessions_requested',1),(2,'candidate_manifest_sha256','0'*64),
            (3,'known_terminated',False),(4,'max_low_memory_end',48129),(9,'receipt_sha256','0'*64),
            (9,'shutdown_timer_cancelled',False),(9,'final_shutdown_requested',True)]:
            bad=copy.deepcopy(self.e['gate']);bad[index][name]=value
            with self.subTest(name=name),self.assertRaises(ValueError):gate.validate(*bad)
    def test_no_default_or_actual_preparation(self):
        gate=p.compile_gate()
        with patch.object(gate,'identity',side_effect=AssertionError('No reads before hash check')):
            for sha in ('','a'*63,'A'*64):
                with self.assertRaises(ValueError):gate.require_completed_compile(sha)
        self.assertFalse(p.OUT.exists())
    def test_closed_bound_source_and_provenance(self):
        v=self.e['scope']['validate_provenance'];r=v(self.e['files'])
        self.assertEqual(r['resident_abi'],4);self.assertEqual(r['H_applications_max'],3)
        for name in ('candidate-manifest.json','build/999','provenance/compile-operation.json'):
            bad=dict(self.e['files']);bad[name]+=b' '
            with self.assertRaises(ValueError):v(bad)
        bad=dict(self.e['files']);bad['unexpected']=b''
        with self.assertRaises(ValueError):v(bad)
    def test_exact_one_external_start_and_28_reads(self):
        v=self.e['scope']['verify_driver_result'];good=p.driver_contract()
        good.update(primary_error=None,stop_error=None,root=dict(owner=999,x=39,y=24),
            counters=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,
                start_launch_calls=1,d2h_calls=28,stop_calls=1))
        v(good)
        for n,value in [('start_launch_calls',3),('h2d_calls',2),('d2h_calls',27),('stop_calls',2)]:
            bad=copy.deepcopy(good);bad['counters'][n]=value
            with self.assertRaises(ValueError):v(bad)
        bad=dict(good,primary_error='failure')
        with self.assertRaises(ValueError):v(bad)
    def test_fixed_bounds_CLI_and_no_retries(self):
        self.assertEqual(self.e['scope']['BOUNDS'],p.BOUNDS)
        self.assertEqual(p.driver_cli(self.e['sha'])[::2],['--build','--input','--output','--candidate-manifest',
            '--expected-candidate-sha256','--compile-receipt','--expected-receipt-sha256'])
        launch=self.e['sources']['launch_once.py'].decode()
        for s in ('deadline_epoch=time.time()+6300','child.wait(timeout=5640)','time.time()+5700<deadline_epoch',
            'start_entrypoints_max=1,H_applications_max=3',"schema='resident-compensated-probe-runtime-v1'"):
            self.assertIn(s,launch)
        self.assertEqual(launch.count('subprocess.run(SSH,'),1)
        self.assertEqual(self.e['sources']['remote_once.py'].decode().count("support.command('runtime'"),1)
    def test_bootstrap_syntax_and_VM_on(self):
        tree=ast.parse(self.e['sources']['launch_once.py'])
        funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('bootstrap','replace_once')]
        t=p.load(p.ROOT/'continuation_research_20260912/full3000_operator_v1/runtime_once.py','resident_test_transport',
            'dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335')
        scope={'t':t};exec(compile(ast.Module(body=funcs,type_ignores=[]),'synthetic','exec'),scope)
        code=scope['bootstrap']();compile(code,'bootstrap','exec')
        for s in ('Exact acknowledged full compile','Runtime job disarms shutdown','child.wait(timeout=5640)'):self.assertIn(s,code)
    def test_ACK_embedded_source_and_status(self):
        source=self.e['sources']['acknowledge_once.py'];tree=ast.parse(source)
        remote=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
            and any(isinstance(t,ast.Name) and t.id=='REMOTE' for t in n.targets))
        compile(remote,'ack','exec');self.assertIn(p.RUNTIME_STATUS,remote)
        self.assertNotIn('PASS_PARALLEL_CHECKPOINT_READBACK_ONLY',source.decode())
        self.assertIn("cmd+['cancel']",remote);self.assertIn("cancelled['state']['requested'] is False",remote)

if __name__=='__main__':unittest.main(verbosity=2)
