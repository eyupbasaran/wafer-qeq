"""Synthetic recovery ACK/audit tests; no SSH, audit execution or output mutation."""
import ast
import contextlib
import copy
import io
import json
from pathlib import Path
import types
import unittest
from unittest import mock
import recovered_evidence as e
import acknowledge_recovered as a
import finalize_recovered as f

RECEIPT='a'*64


def records():
    original=dict(original_failure=dict(bytes=10,sha256=e.r.FAILURE_SHA))
    intent=dict(manifest=dict(deadline_epoch=1790143500),command=['synthetic-ssh'])
    recovery=dict(action='read_only_existing_receipt_recovery',manifest=intent['manifest'],command=intent['command'],
        original=original,ssh_processes_requested=1,automatic_retry=False,remote_writes=0,new_runtime_sessions=0,
        acknowledge_guard=False,publication_deadline_epoch=1790143500,wait_seconds=100,transfer_seconds=600)
    result=dict(status='PASS_RECOVERED_COMPLETE_RETRIEVAL',receipt_sha256=RECEIPT,job=e.r.JOB,returncode=0,
        ssh_known_terminated=True,original=original,ssh_processes_requested=1,automatic_retry=False,remote_writes=0,
        new_runtime_sessions=0,acknowledge_guard=False,original_transport_status='FAIL_TRANSPORT',arm_shutdown=False,
        scientific_acceptance_claimed=False)
    return intent,original,recovery,result


def proof(status=e.r.PASS_STATUS):
    return dict(operation=dict(status=status,runtime_sessions_requested=0 if status=='FAIL_PREFLIGHT' else 1),
        operation_returncode=0 if status==e.r.PASS_STATUS else 2,recovery_provenance={'original_transport_status':'FAIL_TRANSPORT'})


def ack(proof):
    return dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=e.r.JOB,receipt_sha256=RECEIPT,
        returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,
        other_jobs_unchanged=True,exact_received_transition_only=True,shutdown_timer_cancelled=True,
        final_shutdown_requested=False,final_deadline_uptime=None,scientific_success_required=False,
        acknowledged_operation_status=proof['operation']['status'],acknowledged_operation_returncode=proof['operation_returncode'],
        acknowledged_runtime_sessions=proof['operation']['runtime_sessions_requested'],compile_invocations=0,
        runtime_sessions=0,explicit_poweroff_invocations=0,live_compiler_linker_container_simulator=[])


class Adapters(unittest.TestCase):
    def test_recovery_producer_and_failed_capture_unchanged(self):
        self.assertEqual(e.item(e.read(Path(e.r.__file__)))['sha256'],e.RECOVER_SHA)
        self.assertEqual(e.r.bindings()[1]['original_failure']['sha256'],e.r.FAILURE_SHA)
        self.assertEqual(e.item(e.read(e.r.ORIGINAL/'acknowledge_once.py'))['sha256'],e.ORIGINAL_ACK_SHA)

    def test_complete_recovered_records_preserve_original_failure(self):
        e.verify_records(RECEIPT,*records())
        for bad in (None,'a'*63,'A'*64):
            with self.assertRaises(ValueError):e.verify_records(bad,*records())

    def test_incomplete_recovery_changed_original_or_new_science_rejected(self):
        changes=[(3,'status','PASS_COMPLETE_RETRIEVAL'),(3,'receipt_sha256','b'*64),
            (3,'original_transport_status','PASS_COMPLETE_RETRIEVAL'),(3,'new_runtime_sessions',1),
            (3,'scientific_acceptance_claimed',True),(3,'ssh_known_terminated',False),
            (2,'publication_deadline_epoch',1790143501),(2,'manifest',{'different':True}),
            (2,'command',['different-host']),(2,'wait_seconds',7201),(2,'remote_writes',1),
            (2,'original',{'different':True})]
        for index,key,value in changes:
            args=list(copy.deepcopy(records()));args[index][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):e.verify_records(RECEIPT,*args)

    def test_ack_remote_query_is_original_exact_bytes(self):
        original,source,adapter=a.adapter_source()
        expected='expected='+repr(RECEIPT)+'\n'+original.REMOTE
        self.assertEqual(original.remote_query(RECEIPT),expected)
        text=e.read(e.r.ORIGINAL/'acknowledge_once.py').decode()
        node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='acknowledge')
        old=ast.get_source_segment(text,node)
        self.assertEqual(source.replace(" recovery_provenance=proof['recovery_provenance'],",''),old)
        self.assertIs(adapter.__globals__['verify_local'],e.admit)
        self.assertEqual(adapter.__globals__['HERE'],e.HERE)
        self.assertEqual(adapter.__globals__['SSH'],e.r.bindings()[0]['command'])

    def test_ack_joins_success_or_classified_failure_without_acceptance(self):
        for status in (e.r.PASS_STATUS,'FAIL_PREFLIGHT','FAIL_RUNTIME','FAIL_POSTRUNTIME_CUSTODY'):
            p=proof(status);e.verify_ack_record(ack(p),RECEIPT,p)
        p=proof('FAIL_RUNTIME')
        for key,value in [('receipt_sha256','b'*64),('acknowledged_operation_status',e.r.PASS_STATUS),
                          ('all_jobs_received',False),('remote_completion_confirmed',False),('returncode',False),
                          ('final_shutdown_requested',True),('scientific_success_required',True),
                          ('live_compiler_linker_container_simulator',[{'pid':1,'name':'simfab'}])]:
            bad=ack(p);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):e.verify_ack_record(bad,RECEIPT,p)

    def test_ack_review_missing_actual_receipt_never_calls_connection(self):
        with mock.patch.object(e,'admit',side_effect=ValueError('Recovery incomplete')),mock.patch.object(a,'adapter_source') as adapter:
            with self.assertRaisesRegex(ValueError,'incomplete'):a.review(RECEIPT)
            adapter.assert_not_called()

    def test_finalizer_derivative_is_local_and_retains_canonical_source_checks(self):
        source=f.adapter_source();compile(source,'synthetic-finalizer','exec')
        self.assertIn('proof=e.admit(receipt)',source)
        self.assertIn('recovery_ack=e.require_ack(receipt,proof)',source)
        self.assertIn("attempt=e.RECOVERY;retrieved=attempt/'retrieved'",source)
        self.assertNotIn('ackmod.verify_local',source)
        self.assertNotIn("attempt=p.OUT/'runtime-v1'",source)
        for required in ('p.compile_gate(', 'launch.prior();packaged,provenance=launch.payload()',
                         'launch.remote.validate_provenance(returned)',"clean_runtime(p.read(retrieved/'logs/runtime.status.json'))"):
            self.assertIn(required,source)
        self.assertNotIn('subprocess',source)

    def test_numerical_tail_is_byte_identical_to_strict_original(self):
        text=e.read(f.TOOLS/'finalize_outer.py').decode()
        node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='finalize')
        old=ast.get_source_segment(text,node);new=f.adapter_source()
        marker="        stage='raw_wire_and_independent_terminal_audit'"
        self.assertEqual(new[new.index(marker):],old[old.index(marker):])

    def test_acknowledged_runtime_failure_is_explicitly_not_accepted(self):
        for status in ('FAIL_PREFLIGHT','FAIL_RUNTIME','FAIL_POSTRUNTIME_CUSTODY'):
            saved={};p=types.SimpleNamespace(RUNTIME_STATUS=e.r.PASS_STATUS,write=lambda path,value:saved.update(value))
            result=dict(native_execution_proven=False,full_solver_qualified=False)
            scope=dict(p=p,proof=proof(status),recovery_ack={'receipt_sha256':RECEIPT},result=result,
                receipt=RECEIPT,prepared={'compile_receipt_sha256':'b'*64},admission={},out=Path('/synthetic'),json=json)
            source='def check():\n'+f.FAILURE_BRANCH
            # The original fragment is indented inside a try block; dedent four spaces for this fixture.
            source='def check():\n'+''.join(line[4:] if line.startswith('    ') else line for line in f.FAILURE_BRANCH.splitlines(True))
            exec(compile(source,'synthetic-failure-branch','exec'),scope)
            with contextlib.redirect_stdout(io.StringIO()):got=scope['check']()
            self.assertEqual(got['status'],'RECOVERED_ORIGINAL_RUNTIME_FAILURE_ACKNOWLEDGED')
            self.assertFalse(got['full_solver_qualified']);self.assertFalse(got['native_execution_proven'])
            self.assertFalse(got['scientific_acceptance_evaluated']);self.assertFalse(got['native_endpoint_accepted'])
            self.assertTrue(got['all_results_acknowledged']);self.assertEqual(got['original_operation_status'],status)

    def test_unchanged_strict_numerical_classifier_loaded_without_running_it(self):
        original=f.load_outer()
        self.assertEqual(e.item(e.read(f.TOOLS/'finalize.py'))['sha256'],f.LOCAL_FINAL_SHA)
        self.assertEqual(original.p.driver.COMPILE_STATUS,'PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER')
        self.assertEqual(original.p.c.CANDIDATE_SHA,'72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34')

    def test_finalizer_requires_recovery_and_ack_before_creating_output(self):
        with mock.patch.object(e,'admit',side_effect=ValueError('Recovery not completed')),mock.patch.object(Path,'mkdir') as mkdir:
            with self.assertRaisesRegex(ValueError,'not completed'):f.finalize(RECEIPT)
            mkdir.assert_not_called()
        with mock.patch.object(e,'admit',return_value=proof()),mock.patch.object(e,'require_ack',side_effect=ValueError('ACK not completed')),mock.patch.object(Path,'mkdir') as mkdir:
            with self.assertRaisesRegex(ValueError,'ACK not completed'):f.finalize(RECEIPT)
            mkdir.assert_not_called()


if __name__=='__main__':unittest.main(verbosity=2)
