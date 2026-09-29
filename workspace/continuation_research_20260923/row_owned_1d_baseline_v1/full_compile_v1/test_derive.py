"""Synthetic compile-generator, custody and ELF tests; no actual control preparation or network."""
import ast
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import derive as d

RAW=d.outputs('a'*64)  # Synthetic source strings only; never written as controls or used for a connection.
TRANSPORT=d.load(d.TRANSPORT,'full_compile_test_transport')

def function(raw,name,scope):
    tree=ast.parse(raw.decode());nodes=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name==name]
    d.need(len(nodes)==1,'One generated function '+name)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'<synthetic generated source>','exec'),scope)
    return scope[name]

def custody():
    tree=ast.parse(RAW['control.py'].decode())
    value=[node.value for node in tree.body if isinstance(node,ast.Assign)
        and any(isinstance(n,ast.Name) and n.id=='CUSTODY_SOURCE' for n in node.targets)]
    d.need(len(value)==1,'One generated custody contract');scope={'need':d.need}
    exec(ast.literal_eval(value[0]),scope);return scope['validate_custody']

def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as stream:json.dump(value,stream)

def synthetic_prior(root,stage='PASS_ROW_OWNED1D_READBACK_ONLY',mutate=None):
    for name in ('launch_once.py','remote_once.py','acknowledge_once.py'):
        with (root/name).open('xb') as stream:stream.write(d.read(d.PRIOR/name))
    sessions=int(stage!='FAIL_PREFLIGHT');rc=0 if stage.startswith('PASS_') else 2
    op=dict(status=stage,compile_invocations=0,runtime_sessions_requested=sessions,automatic_retry=False,cleanup=False)
    status=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None,timeout=False,
        trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
        monitor_error=None,spawn_error=None,descendants_after_leader_exit=[])
    if stage=='FAIL_RUNTIME':status.update(status='FAIL_COMMAND',returncode=-15,timeout=True,termination=dict(known_terminated=True))
    if mutate:mutate(op,status)
    manifest=dict(files={},remote_namespace=d.PRIOR_NAMESPACE,schema='row-owned1d-checkpoint55-runtime-v1')
    contents={'operation.json':op,'package-manifest.json':manifest}
    if sessions:contents['logs/runtime.status.json']=status
    returned=root/'runtime-v1/retrieved'
    for name,value in contents.items():write(returned/name,value)
    receipt=dict(job=d.PRIOR_JOB,returncode=rc,guard_phase='awaiting_results',shutdown_armed=False,
        files={name:d.item((returned/name).read_bytes()) for name in contents},excluded_temporary_files={})
    write(returned/'retrieval-manifest.json',receipt);digest=d.sha((returned/'retrieval-manifest.json').read_bytes())
    write(root/'runtime-v1/intent.json',dict(manifest=manifest))
    write(root/'runtime-v1/result.json',dict(status='PASS_COMPLETE_RETRIEVAL',job=d.PRIOR_JOB,returncode=0,operation_returncode=rc,receipt_sha256=digest))
    write(root/'acknowledgement-v1/result.json',dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=d.PRIOR_JOB,
        receipt_sha256=digest,remote_completion_confirmed=True,returncode=0,ssh_known_terminated=True,
        all_jobs_received=True,exact_received_transition_only=True,shutdown_timer_cancelled=True,
        final_shutdown_requested=False,final_deadline_uptime=None,live_compiler_linker_container_simulator=[],
        acknowledged_operation_status=stage,acknowledged_operation_returncode=rc,acknowledged_runtime_sessions=sessions,
        scientific_success_required=False))
    scope=dict(need=d.need,t=TRANSPORT,json=json,load=d.load,TRANSPORT=d.TRANSPORT,PRIOR=root,
        PRIOR_EXPECTED_RECEIPT=digest,PRIOR_JOB=d.PRIOR_JOB,PRIOR_NAMESPACE=d.PRIOR_NAMESPACE)
    exec(compile(d.PRIOR_SOURCE,'<synthetic q55 admission>','exec'),scope)
    return digest,scope['prior']

class Tests(unittest.TestCase):
    def test_parents_and_generated_python_syntax(self):
        for name,raw in RAW.items():
            self.assertEqual(raw,d.transform(name,d.read(d.BASE/name),'a'*64));compile(raw,name,'exec')
            with self.assertRaises(ValueError):d.transform(name,d.read(d.BASE/name)+b' ','a'*64)
        self.assertEqual(RAW['elf_initializers.py'],d.read(d.BASE/'elf_initializers.py'))

    def test_closed_full_candidate_contract(self):
        manifest=json.loads(d.read(d.CANDIDATE/'candidate-v1/manifest.json'))
        initializer=json.loads(d.read(d.CANDIDATE/'candidate-v1/initializer-manifest.json'))
        self.assertEqual(d.sha(d.read(d.CANDIDATE/'candidate-v1/manifest.json')),d.CANDIDATE_SHA)
        for name in ('control.py','remote.py'):
            scope=dict(need=d.need,INITIALIZER_SHA='da63064fa76b12dffc4ba43d860da480e9c508ee84fb8b783850fde1d3802aab')
            verify=function(RAW[name],'verify_sources_contract',scope);verify(manifest,initializer)
            for key,value in [('abi_version',4),('maximum_H_calls',401),('maximum_completed_updates',201),('epoch_range',[1,3]),
                ('period',1),('ordinary_mode',1),('external_starts_max',2),('fit_proven',True),('online_relative_residual',1e-6),('search_projection_passes',1)]:
                bad=copy.deepcopy(manifest);bad[key]=value
                with self.subTest(name=name,key=key),self.assertRaises(ValueError):verify(bad,initializer)

    def test_one_compile_and_unchanged_fit_initializer_gates(self):
        raw=RAW['remote.py'].decode();tree=ast.parse(raw)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='support' and n.func.attr=='command']
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].args[0].value,'compile')
        for token in ('compile_seconds=1200','runner_seconds=1380','outer_seconds=1440','transport_seconds=1800',
            'deadline_seconds=2400','--max-parallelism=2',"memory['stored_compute_images']==1000",
            "memory['max_low_memory_end']<=48128","data.inspect_build(ROOT/'build',initializer)",d.NAMESPACE,d.JOB,d.PASS):
            self.assertIn(token,raw)
        for token in ('SdkRuntime','poweroff','simulator_driver'):self.assertNotIn(token,raw)
        self.assertIn('resident_static_fit_proven=True',raw);self.assertIn('full_solver_accepted=False',raw)

    def test_runtime_predecessor_is_explicit_and_required_before_first_write(self):
        with patch.object(d,'read',side_effect=AssertionError('Must reject receipt first')):
            for value in (None,'', '1'*63,'G'*64):
                with self.assertRaises(ValueError):d.admit_actual(value)
        source=Path(d.__file__).read_text()
        self.assertLess(source.index('predecessor=admit_actual(receipt)'),source.index("with (HERE/name).open('xb')"))
        self.assertIn("'--prior-receipt',required=True",source)
        generated=RAW['control.py'].decode()
        self.assertIn('PRIOR_EXPECTED_RECEIPT='+repr('a'*64),generated)
        self.assertIn("runtime_control_v1'",generated);self.assertNotIn('d161e7d86aa1c6834',generated)
        self.assertIn("CANDIDATE/'freeze-tests-v2/result.json'",generated)
        self.assertIn("CANDIDATE/'freeze-capture-v1/result.json'",generated)

    def test_exact_completed_runtime_outcomes_and_ack_are_admitted(self):
        for stage in ('FAIL_PREFLIGHT','FAIL_RUNTIME','FAIL_POSTRUNTIME_CUSTODY','PASS_ROW_OWNED1D_READBACK_ONLY'):
            with tempfile.TemporaryDirectory(dir=d.HERE) as td:
                receipt,prior=synthetic_prior(Path(td),stage)
                answer=prior(receipt);self.assertEqual(answer['operation_status'],stage)
                with self.assertRaises(ValueError):prior('b'*64)

    def test_pending_missing_ack_or_unresolved_custody_cannot_pass(self):
        for mutation in (lambda op,s:op.update(runtime_sessions_requested=2),lambda op,s:op.update(compile_invocations=1),
            lambda op,s:op.update(automatic_retry=True),lambda op,s:s.update(known_terminated=False),
            lambda op,s:s.update(termination=dict(known_terminated=False)),lambda op,s:s.update(returncode=True)):
            with tempfile.TemporaryDirectory(dir=d.HERE) as td:
                receipt,prior=synthetic_prior(Path(td),'FAIL_RUNTIME',mutation)
                with self.assertRaises(ValueError):prior(receipt)
        for key,value in [('remote_completion_confirmed',False),('ssh_known_terminated',False),('returncode',2),
            ('acknowledged_runtime_sessions',0),('live_compiler_linker_container_simulator',[{'pid':1}]),
            ('all_jobs_received',False),('shutdown_timer_cancelled',False),('exact_received_transition_only',False)]:
            with tempfile.TemporaryDirectory(dir=d.HERE) as td:
                root=Path(td);receipt,prior=synthetic_prior(root)
                path=root/'acknowledgement-v1/result.json';v=json.loads(path.read_bytes());v[key]=value;path.write_text(json.dumps(v))
                with self.subTest(key=key),self.assertRaises(ValueError):prior(receipt)
        with tempfile.TemporaryDirectory(dir=d.HERE) as td:
            receipt,prior=synthetic_prior(Path(td));(Path(td)/'acknowledgement-v1/result.json').unlink()
            with self.assertRaises(FileNotFoundError):prior(receipt)

    def test_compile_custody_and_no_runtime_for_any_stage(self):
        validate=custody()
        for stage in ('FAIL_PREFLIGHT','FAIL_COMPILE','FAIL_MEMORY','FAIL_INITIALIZERS','FAIL_POSTCOMPILE',d.PASS):
            op=dict(status=stage,compile_invocations=int(stage!='FAIL_PREFLIGHT'),runtime_sessions_requested=0)
            status=dict(known_terminated=True,returncode=0,status='PASS_COMMAND',termination=None,timeout=False,
                trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,monitor_error=None,
                spawn_error=None,descendants_after_leader_exit=[])
            validate(op,lambda name:status)
            bad=dict(op,runtime_sessions_requested=1)
            with self.assertRaises(ValueError):validate(bad,lambda name:status)
            if op['compile_invocations']:
                with self.assertRaises(ValueError):validate(op,lambda name:dict(status,known_terminated=False))
                if stage!='FAIL_COMPILE':
                    with self.assertRaises(ValueError):validate(op,lambda name:dict(status,returncode=1,status='FAIL_COMMAND'))

    def test_fresh_remote_namespace_and_no_generated_controls_yet(self):
        control=RAW['control.py'].decode();remote=RAW['remote.py'].decode()
        self.assertIn(d.NAMESPACE,remote);self.assertIn(d.PRIOR_NAMESPACE,control)
        self.assertIn("all(v['phase']=='received'",control);self.assertIn('Exact predecessor',control)
        self.assertIn('ld.lld',control)
        self.assertIn("'-o','ConnectionAttempts=1'",control)
        self.assertIn("out=HERE/'attempt-v1';need(not out.exists()",control)
        for name in ('control.py','remote.py','elf_initializers.py','derivation.json','preparation.json'):
            self.assertFalse((d.HERE/name).exists(),'Actual controls must await real current runtime receipt and ACK')

if __name__=='__main__':
    # Reuse the exact synthetic all-1000-ELF initializer tests, with the new candidate's identical CSR archives.
    elf=d.load(d.BASE/'elf_initializers.py','elf_initializers')
    old=d.load(d.BASE/'test_initializers.py','full_compile_parent_initializer_tests')
    old.CANDIDATE=d.CANDIDATE/'candidate-v1';old.HERE=d.HERE
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(Tests),unittest.defaultTestLoader.loadTestsFromModule(old)])
    raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
