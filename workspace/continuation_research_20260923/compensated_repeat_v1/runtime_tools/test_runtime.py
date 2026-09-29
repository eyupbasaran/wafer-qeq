"""Bounded synthetic controls only; no SDK, network or scientific cases."""
import ast
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import prepare_runtime as p
import finalize as f

def fixture():
    candidate_path=p.BASE/'source_tools/candidate-v1/manifest.json'
    raw=candidate_path.read_bytes();candidate=json.loads(raw)
    initialized=dict(status='PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS',compute_images=1000,
        logical_elements_checked=3108000,matrix_bytes_checked=8976000)
    memory=dict(stored_compute_images=1000,max_low_memory_end=39424)
    operation=dict(status=p.COMPILE_STATUS,compile_invocations=1,runtime_sessions_requested=0,
        scientific_entrypoints=0,stored_compute_images=1000,static_memory_end=39424,
        candidate_manifest_sha256=p.CANDIDATE_SHA,
        input_arrays_sha256='9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1')
    status=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,timeout=False,
        trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
        monitor_error=None,spawn_error=None,descendants_after_leader_exit=[],termination=None)
    files={'build/'+str(i):b'synthetic build member' for i in range(1000)}
    records={'candidate-manifest.json':'candidate-manifest.json',
        'provenance/compile-operation.json':'operation.json','provenance/compile-status.json':'logs/compile.status.json',
        'provenance/compile-memory.json':'memory.json','provenance/initialized-memory.json':'initialized-memory.json'}
    files.update({'candidate-manifest.json':raw,'provenance/compile-operation.json':json.dumps(operation).encode(),
        'provenance/compile-status.json':json.dumps(status).encode(),'provenance/compile-memory.json':json.dumps(memory).encode(),
        'provenance/initialized-memory.json':json.dumps(initialized).encode(),'simulator_driver.py':b'fake',
        'checkpoint/native-manifest.json':b'fake fixture'})
    inventory={n:p.identity(v) for n,v in files.items() if n.startswith('build/')}
    inventory.update({source:p.identity(files[dest]) for dest,source in records.items()})
    inventory.update({'source/'+n:v for n,v in candidate['sources'].items()})
    receipt=dict(job=p.COMPILE_JOB,returncode=0,files=inventory)
    files['provenance/compile-receipt.json']=json.dumps(receipt).encode();sha=p.sha(files['provenance/compile-receipt.json'])
    pins=dict(checkpoint_updates=[55,48,55],geometry=[40,25],compile_records=records,
        nonbuild_files={n:p.identity(v) for n,v in files.items() if not n.startswith('build/')},
        driver_cli=p.driver_cli(sha),driver_contract=dict(status='PASS_REPEAT_CHECKPOINT_PROTOCOL_ONLY',
        runtime_sessions_requested=1,full_solver_executed=False,performance_claim=False))
    sources=p.sources(sha,39424,pins);files['remote_once.py']=sources['remote_once.py']
    scope=dict(__file__='synthetic/remote_once.py',__name__='synthetic_remote')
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
    def setUpClass(cls):cls.example=fixture()

    def test_exact_source_and_future_gate(self):
        e=self.example;g=p.compile_gate();r=g.validate(*e['gate'])
        self.assertEqual(r['candidate_manifest_sha256'],p.CANDIDATE_SHA)
        for index,field,value in [(2,'compile_invocations',2),(2,'runtime_sessions_requested',1),
            (2,'candidate_manifest_sha256','0'*64),(3,'known_terminated',False),(3,'timeout',True),
            (4,'max_low_memory_end',48129),(5,'matrix_bytes_checked',0),(6,'remote_namespace','wrong'),
            (9,'receipt_sha256','0'*64),(9,'shutdown_timer_cancelled',False),(9,'final_shutdown_requested',True)]:
            args=copy.deepcopy(e['gate']);args[index][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):g.validate(*args)

    def test_no_default_receipt_or_preparation(self):
        g=p.compile_gate()
        with patch.object(g,'identity',side_effect=AssertionError('Must validate hash before reading')):
            for value in ('','a'*63,'z'*64,'A'*64):
                with self.assertRaises(ValueError):g.require_completed_compile(value)
        self.assertFalse(p.OUT.exists(),'Tests must not prepare a real runtime')

    def test_closed_runtime_provenance_and_source(self):
        e=self.example;v=e['scope']['validate_provenance'];r=v(e['files'])
        self.assertEqual(r['checkpoint_updates'],[55,48,55]);self.assertEqual(r['build_files'],1000)
        for name in ('candidate-manifest.json','build/999','provenance/compile-operation.json'):
            bad=dict(e['files']);bad[name]+=b' '
            with self.assertRaises(ValueError):v(bad)
        bad=dict(e['files']);bad['extra.py']=b''
        with self.assertRaises(ValueError):v(bad)

    def test_three_call_result_contract(self):
        verify=self.example['scope']['verify_driver_result']
        value=dict(status='PASS_REPEAT_CHECKPOINT_PROTOCOL_ONLY',runtime_sessions_requested=1,
            full_solver_executed=False,performance_claim=False,
            protocol=dict(runtime_sessions=1,entrypoint_calls=3,matrix_h2d_operations=0,kahan_entrypoint_calls=0,full_solver_executed=False))
        verify(value)
        for key,want in [('entrypoint_calls',1),('entrypoint_calls',4),('runtime_sessions',2),('matrix_h2d_operations',1),('kahan_entrypoint_calls',1)]:
            bad=copy.deepcopy(value);bad['protocol'][key]=want
            with self.assertRaises(ValueError):verify(bad)

    def test_bounds_and_exact_cli(self):
        e=self.example;self.assertEqual(e['scope']['BOUNDS'],p.BOUNDS)
        self.assertEqual(p.driver_cli(e['sha'])[::2],['--build','--matrix-fixture','--checkpoint-fixture','--compile-receipt',
            '--candidate-manifest','--output','--fixture-manifest-sha256','--compile-receipt-sha256','--candidate-manifest-sha256'])
        launch=e['sources']['launch_once.py'].decode()
        for snippet in ('deadline_epoch=time.time()+6300','child.wait(timeout=5640)','time.time()+5700<deadline_epoch',
            'start_entrypoints_max=3,H_applications_max=3',"schema='compensated-repeat-screen-v1'"):
            self.assertIn(snippet,launch)
        self.assertEqual(launch.count('subprocess.run(SSH,'),1)
        self.assertEqual(e['sources']['remote_once.py'].decode().count("support.command('runtime'"),1)

    def test_bootstrap_syntax_and_guard(self):
        source=self.example['sources']['launch_once.py'];tree=ast.parse(source)
        funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('bootstrap','replace_once')]
        transport=p.load(p.ROOT/'continuation_research_20260912/full3000_operator_v1/runtime_once.py','repeat_test_transport',
            'dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335')
        scope={'t':transport};exec(compile(ast.Module(body=funcs,type_ignores=[]),'synthetic bootstrap','exec'),scope)
        code=scope['bootstrap']();compile(code,'bootstrap','exec')
        for text in ('Exact acknowledged full compile','Runtime job disarms shutdown','child.wait(timeout=5640)'):
            self.assertIn(text,code)

    def test_ack_syntax_status_and_timer_cancel(self):
        source=self.example['sources']['acknowledge_once.py'];tree=ast.parse(source)
        remote=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
            and any(isinstance(t,ast.Name) and t.id=='REMOTE' for t in n.targets))
        compile(remote,'ack','exec')
        self.assertIn('PASS_REPEAT_CHECKPOINT_READBACK_ONLY',remote)
        self.assertNotIn('PASS_PARALLEL_CHECKPOINT_READBACK_ONLY',source.decode())
        self.assertIn("cmd+['cancel']",remote);self.assertIn("cancelled['state']['requested'] is False",remote)
        self.assertIn("status['known_terminated'] is True",remote)

    def test_numerical_body_unchanged(self):
        raw=p.numeric_source(self.example['sha'])
        self.assertIn(self.example['sha'].encode(),raw)
        self.assertNotIn(b'COMPILED_RECEIPT_SHA = None',raw)

    def test_nonaccepted_epoch_remains_visible(self):
        custody=dict(native_execution_proven=True,protocol_replayed=True,epochs=[1,2,3],ordinary_calls=3,q55_repeat_bits_identical=False)
        values=[dict(epoch=i,screen=dict(cases=[dict(checkpoint_update=s)],all_cases_pass_screen=(i!=2))) for i,s in enumerate([55,48,55],1)]
        result=f.summarize(custody,values,'a'*64,'b'*64)
        self.assertFalse(result['numerical_screens_all_accepted']);self.assertEqual(len(result['cases']),3)
        self.assertFalse(result['q55_repeat_bits_identical']);self.assertFalse(result['performance_claimed'])
        with self.assertRaises(ValueError):f.summarize(custody,values[:2],'a'*64,'b'*64)

    def test_final_ack_fail_closed(self):
        ack=copy.deepcopy(self.example['gate'][-1]);ack.update(job=p.JOB,acknowledged_runtime_sessions=1,
            acknowledged_operation_status='PASS_REPEAT_CHECKPOINT_READBACK_ONLY')
        f.verify_ack(ack,self.example['sha'],'PASS_REPEAT_CHECKPOINT_READBACK_ONLY')
        for key,value in [('remote_completion_confirmed',False),('job','wrong'),('acknowledged_runtime_sessions',2),
            ('final_deadline_uptime',100),('shutdown_timer_cancelled',False)]:
            bad=dict(ack);bad[key]=value
            with self.assertRaises(ValueError):f.verify_ack(bad,self.example['sha'],'PASS_REPEAT_CHECKPOINT_READBACK_ONLY')

if __name__=='__main__':unittest.main()
