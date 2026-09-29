"""Source and in-memory custody tests only; no operational controls or source cases."""
import copy
import json
from pathlib import Path
import types
import unittest
from unittest import mock
import derive as d

RECEIPT = 'a' * 64  # Synthetic in-memory witness; never written to controls.


def scopes(outputs):
    remote = types.ModuleType('synthetic_chunked_remote')
    remote.__file__ = str(d.HERE/'remote.py')
    exec(compile(outputs['remote.py'], 'in-memory-remote', 'exec'), remote.__dict__)
    control = dict(__name__='synthetic_control', __file__=str(d.HERE/'control.py'), SUPPLIED_REMOTE=remote)
    text = d.once(outputs['control.py'].decode(), "r=load(HERE/'remote.py','micro_remote')", 'r=SUPPLIED_REMOTE')
    exec(compile(text, 'in-memory-control', 'exec'), control)
    return remote, control


def synthetic_prior(status=d.PRIOR_STATUS, mutation=None):
    """Exercise complete predecessor admission using only a synthetic byte map."""
    sessions = 0 if status == 'FAIL_PREFLIGHT' else 1
    rc = 0 if status == d.PRIOR_STATUS else 2
    op = dict(status=status, compile_invocations=0, runtime_sessions_requested=sessions,
              automatic_retry=False, cleanup=False)
    command = dict(status='FAIL_COMMAND' if status == 'FAIL_RUNTIME' else 'PASS_COMMAND',
        known_terminated=True, returncode=2 if status == 'FAIL_RUNTIME' else 0, termination=None,
        timeout=False, trace_limit_exceeded=False, simlog_limit_exceeded=False,
        hostlog_limit_exceeded=False, monitor_error=None, spawn_error=None, descendants_after_leader_exit=[])
    prepared = dict(outputs={}, local_qualification={}, package_sources={})
    record = dict(job=d.PRIOR_JOB)
    intent = dict(manifest=dict(remote_namespace=d.PRIOR_NAMESPACE, schema=d.PRIOR_SCHEMA, files={}))
    result = dict(status='PASS_COMPLETE_RETRIEVAL', job=d.PRIOR_JOB, returncode=0,
                  operation_returncode=rc, receipt_sha256=RECEIPT)
    ack = dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED', job=d.PRIOR_JOB, receipt_sha256=RECEIPT,
        remote_completion_confirmed=True, returncode=0, ssh_known_terminated=True, all_jobs_received=True,
        exact_received_transition_only=True, shutdown_timer_cancelled=True, final_shutdown_requested=False,
        final_deadline_uptime=None, live_compiler_linker_container_simulator=[],
        acknowledged_operation_status=status, acknowledged_operation_returncode=rc,
        acknowledged_runtime_sessions=sessions, scientific_success_required=False)
    records=dict(result=result, ack=ack, intent=intent, receipt=record, preparation=prepared, command=command, operation=op)
    if mutation:
        mutation(records)
    paths={'result':d.PRIOR/'runtime-v1/result.json','ack':d.PRIOR/'acknowledgement-v1/result.json',
           'intent':d.PRIOR/'runtime-v1/intent.json','receipt':d.PRIOR/'runtime-v1/retrieved/retrieval-manifest.json',
           'preparation':d.PRIOR/'preparation.json','command':d.PRIOR/'runtime-v1/retrieved/logs/runtime.status.json'}
    raw={str(path):json.dumps(records[key]).encode() for key,path in paths.items()}
    for name in d.PRIOR_PINS:
        raw[str(d.PRIOR/name)]=name.encode()
    def sha(value):
        if value==raw[str(paths['receipt'])]:return RECEIPT
        if value==raw[str(paths['preparation'])]:return d.PRIOR_PREPARATION_SHA
        if value.decode(errors='ignore') in d.PRIOR_PINS:return d.PRIOR_PINS[value.decode()]
        return d.item(value)['sha256']
    transport=types.SimpleNamespace(regular_bytes=lambda path:raw[str(path)],sha=sha,item=d.item)
    verifier=types.SimpleNamespace(verify_return=lambda *args:dict(receipt_sha256=RECEIPT,operation=op,
        operation_returncode=rc))
    scope=dict(need=d.need,t=transport,json=json,Path=Path,PRIOR=d.PRIOR,PRIOR_PINS=d.PRIOR_PINS,
        PRIOR_JOB=d.PRIOR_JOB,PRIOR_NAMESPACE=d.PRIOR_NAMESPACE,PRIOR_EXPECTED_RECEIPT=RECEIPT,
        PRIOR_PREPARATION_SHA=d.PRIOR_PREPARATION_SHA,TRANSPORT=d.TRANSPORT,load=lambda *args:verifier)
    exec(compile(d.prior_function(),'synthetic-current-runtime-admission','exec'),scope)
    with mock.patch.object(Path,'exists',return_value=bool(sessions)):
        return scope['prior'](RECEIPT)


class Generator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=d.outputs(RECEIPT)
        cls.remote,cls.control=scopes(cls.out)
        cls.candidate=json.loads(d.read(d.CANDIDATE/'candidate-v1/manifest.json'))
        cls.initializer=json.loads(d.read(d.CANDIDATE/'candidate-v1/initializer-manifest.json'))

    def test_parent_identity_and_pure_source_syntax(self):
        for name,raw in self.out.items():
            d.original(name);compile(raw,name,'exec')
        for name in ('elf_initializers.py','test_initializers.py'):
            self.assertEqual(self.out[name],d.original(name))

    def test_fixed_standalone_candidate_and_new_namespace(self):
        self.assertEqual(self.control['CANDIDATE_SHA'],d.CANDIDATE_SHA)
        self.assertEqual(self.control['CANDIDATE'],d.CANDIDATE)
        self.assertEqual(self.control['PRIOR'],d.PRIOR)
        self.assertEqual(self.control['PRIOR_EXPECTED_RECEIPT'],RECEIPT)
        self.assertEqual(self.control['PRIOR_PINS'],d.PRIOR_PINS)
        self.assertEqual(self.remote.JOB,d.JOB);self.assertEqual(self.remote.NAMESPACE,d.NAMESPACE)
        self.assertNotIn('PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL',self.out['remote.py'].decode())

    def test_compile_only_gates_unchanged(self):
        self.assertEqual(self.remote.BOUNDS,dict(compile_seconds=1200,runner_seconds=1380,outer_seconds=1440,
            transport_seconds=1800,deadline_seconds=2400,trace_limit_bytes=1024*1024,hostlog_limit_bytes=16*1024*1024))
        source=self.out['remote.py'].decode()
        for literal in ("'--max-parallelism=2'","memory['stored_compute_images']==1000",
            "memory['max_low_memory_end']<=48128","data.inspect_build(ROOT/'build',initializer)",
            'runtime_sessions_requested=0','full_solver_executed=False',d.STATUS):
            self.assertIn(literal,source)
        self.assertNotIn('SdkRuntime',source)

    def test_both_source_contracts_accept_only_frozen_chunked_scope(self):
        self.remote.verify_sources_contract(self.candidate,self.initializer)
        self.control['verify_sources_contract'](self.candidate,self.initializer)
        for key,value in [('epoch',2),('ordinary_mode',1),('external_starts_max',2),('product_chunk_words',32),
                          ('declared_added_product_payload_bytes',128),('full_solver_implemented',True),
                          ('native_arithmetic_equivalence_proven',True),('accumulation_association_unchanged',False),
                          ('source_review_manifest_sha256','0'*64),('numerical_thresholds_changed',True)]:
            candidate=copy.deepcopy(self.candidate);candidate[key]=value
            for fn in (self.remote.verify_sources_contract,self.control['verify_sources_contract']):
                with self.subTest(key=key),self.assertRaises(ValueError):fn(candidate,self.initializer)
        for name in ('kernel.csl','matrix/pe_0000.csl','layout.csl'):
            candidate=copy.deepcopy(self.candidate);candidate['sources'][name]['sha256']='0'*64
            with self.subTest(name=name),self.assertRaises(ValueError):self.remote.verify_sources_contract(candidate,self.initializer)

    def test_actual_candidate_source_only_admission(self):
        result=d.admit_candidate()
        self.assertEqual(result['candidate_manifest_sha256'],d.CANDIDATE_SHA)
        self.assertEqual(result['source_files'],1004)
        self.assertFalse(result['full_solver_implemented'])
        self.assertFalse(result['native_arithmetic_equivalence_proven'])

    def test_bootstrap_and_ack_remain_parseable(self):
        compile(self.control['bootstrap'](),'synthetic-compile-bootstrap','exec')
        compile(self.control['ack_query']('e'*64),'synthetic-compile-ack','exec')

    def test_predecessor_success_and_classified_failures_are_preserved(self):
        for status in (d.PRIOR_STATUS,'FAIL_PREFLIGHT','FAIL_RUNTIME','FAIL_POSTRUNTIME_CUSTODY'):
            with self.subTest(status=status):
                result=synthetic_prior(status)
                self.assertEqual(result['operation_status'],status)
                self.assertEqual(result['runtime_sessions_requested'],0 if status=='FAIL_PREFLIGHT' else 1)

    def test_incomplete_mismatched_or_live_predecessor_rejected(self):
        faults=[lambda x:x['result'].update(status='FAIL_TRANSPORT'),
                lambda x:x['ack'].update(receipt_sha256='b'*64),
                lambda x:x['ack'].update(all_jobs_received=False),
                lambda x:x['ack'].update(live_compiler_linker_container_simulator=[dict(pid=123,name='simfab')]),
                lambda x:x['ack'].update(shutdown_timer_cancelled=False),
                lambda x:x['ack'].update(acknowledged_operation_status='FAIL_RUNTIME'),
                lambda x:x['operation'].update(compile_invocations=1),
                lambda x:x['command'].update(known_terminated=False),
                lambda x:x['command'].update(termination=dict(known_terminated=False)),
                lambda x:x['intent']['manifest'].update(schema='wrong'),
                lambda x:x['intent']['manifest'].update(files={'invented':dict(bytes=1,sha256='b'*64)})]
        for index,fault in enumerate(faults):
            with self.subTest(index=index),self.assertRaises(ValueError):synthetic_prior(mutation=fault)
        with self.assertRaises(ValueError):synthetic_prior('FAIL_TRANSPORT')

    def test_resolved_failure_does_not_require_scientific_success(self):
        result=synthetic_prior('FAIL_RUNTIME',lambda x:x['command'].update(timeout=True,
            termination=dict(known_terminated=True)))
        self.assertEqual(result['operation_status'],'FAIL_RUNTIME')
        with self.assertRaises(ValueError):
            synthetic_prior('FAIL_RUNTIME',lambda x:x['command'].update(termination=dict(known_terminated=False)))

    def test_qualification_paths_are_source_and_existing_captures(self):
        paths=self.control['qualification_paths']()
        self.assertEqual(paths['candidate-freeze-capture'],d.CANDIDATE/'freeze-capture-v1/result.json')
        self.assertEqual(paths['candidate-manifest'],d.CANDIDATE/'candidate-v1/manifest.json')
        for key,path in paths.items():
            if key not in ('test_initializers.py','tests-v1/result.json'):
                self.assertTrue(path.is_file(),key)

    def test_generation_cannot_write_without_actual_completed_custody(self):
        with mock.patch.object(d,'admit_actual',side_effect=ValueError('Current runtime still incomplete')),mock.patch.object(d,'outputs') as outputs:
            with self.assertRaisesRegex(ValueError,'still incomplete'):d.generate(RECEIPT)
            outputs.assert_not_called()
        for name in (*d.PINS,'changes.diff','derivation.json','preparation.json','attempt-v1'):
            self.assertFalse((d.HERE/name).exists(),name)
        for bad in (None,'a'*63,'A'*64):
            with self.assertRaises(ValueError):d.outputs(bad)


if __name__=='__main__':
    unittest.main(verbosity=2)
