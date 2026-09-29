"""Tiny source/in-memory tests; no candidate or operational control generation."""
import ast
import copy
import json
from pathlib import Path
import types
import unittest
from unittest import mock
import derive as d
RECEIPT='a'*64
CANDIDATE_SHA='b'*64
FINAL_SHA='c'*64
PRIOR_PINS={n:'d'*64 for n in ('launch_once.py','remote_once.py','acknowledge_once.py')}


def candidate():
    p=json.loads(d.read(d.SOURCE_PARENT/'manifest.json'));c=copy.deepcopy(p)
    c.update(schema=d.SOURCE_SCHEMA,source_parent_manifest_sha256=d.PARENT_CANDIDATE_SHA,
        source_review_manifest_sha256=d.REVIEW_SHA,changed_source_files=['kernel.csl'],unchanged_source_file_count=1003,
        source_parent_sources=p['sources'],logical_Hp_mode=0,logical_Hq_mode=1,physical_transport_mode=0,
        declared_selective_mode_snapshot_bytes=4,exact_gather_engine_byte_identical_to_review=True,
        source_math_byte_identical_except_one_truthful_comment=True,compiled_transport_qualified=False,
        complete_replica_native_proof=False,sdk_resource_reservations_qualified=False)
    c['sources']['kernel.csl']=dict(d.KERNEL)
    return c,json.loads(d.read(d.SOURCE_PARENT/'initializer-manifest.json'))


def scopes(outputs):
    remote=types.ModuleType('synthetic_selective_remote');remote.__file__=str(d.HERE/'remote.py')
    exec(compile(outputs['remote.py'],'in-memory-remote','exec'),remote.__dict__)
    control=dict(__name__='synthetic_control',__file__=str(d.HERE/'control.py'),SUPPLIED_REMOTE=remote)
    text=d.once(outputs['control.py'].decode(),"r=load(HERE/'remote.py','micro_remote')",'r=SUPPLIED_REMOTE')
    exec(compile(text,'in-memory-control','exec'),control)
    return remote,control


class Generator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=d.outputs(RECEIPT,CANDIDATE_SHA,FINAL_SHA,PRIOR_PINS)
        cls.remote,cls.control=scopes(cls.out)
        cls.candidate,cls.initializer=candidate()

    def test_exact_parent_pins_and_source_syntax(self):
        for name,raw in self.out.items():d.original(name);compile(raw,name,'exec')
        self.assertEqual(self.out['elf_initializers.py'],d.original('elf_initializers.py'))
        self.assertEqual(self.out['test_initializers.py'],d.original('test_initializers.py'))

    def test_dynamic_receipts_and_fixed_namespace(self):
        self.assertEqual(self.control['CANDIDATE_SHA'],CANDIDATE_SHA)
        self.assertEqual(self.control['PRIOR_EXPECTED_RECEIPT'],RECEIPT)
        self.assertEqual(self.control['EXPECTED_FINAL_AUDIT_SHA'],FINAL_SHA)
        self.assertEqual(self.remote.JOB,d.JOB);self.assertEqual(self.remote.NAMESPACE,d.NAMESPACE)
        self.assertEqual(self.control['PRIOR_JOB'],d.PRIOR_JOB)
        self.assertEqual(self.control['PRIOR_NAMESPACE'],d.PRIOR_NAMESPACE)
        self.assertEqual(self.control['CANDIDATE'],d.CANDIDATE)

    def test_compile_only_bounds_two_workers_and_initializer_gates_preserved(self):
        self.assertEqual(self.remote.BOUNDS,dict(compile_seconds=1200,runner_seconds=1380,outer_seconds=1440,
            transport_seconds=1800,deadline_seconds=2400,trace_limit_bytes=1024*1024,hostlog_limit_bytes=16*1024*1024))
        text=self.out['remote.py'].decode()
        for literal in ["'--max-parallelism=2'","memory['stored_compute_images']==1000",
                        "memory['max_low_memory_end']<=48128","data.inspect_build(ROOT/'build',initializer)",
                        "runtime_sessions_requested=0","resident_static_fit_proven=True,full_solver_accepted=False"]:
            self.assertIn(literal,text)
        self.assertNotIn('SdkRuntime',text)

    def test_both_source_contracts_accept_fixed_selective_schema(self):
        self.remote.verify_sources_contract(self.candidate,self.initializer)
        self.control['verify_sources_contract'](self.candidate,self.initializer)

    def test_source_contract_faults_fail_both_local_and_remote(self):
        for key,value in [('logical_Hp_mode',1),('logical_Hq_mode',0),('physical_transport_mode',1),
            ('maximum_H_calls',401),('maximum_completed_updates',201),('online_relative_residual',1e-6),
            ('search_projection_passes',1),('source_review_manifest_sha256','0'*64),
            ('native_fullsolve_accepted',True),('sdk_resource_reservations_qualified',True)]:
            bad=copy.deepcopy(self.candidate);bad[key]=value
            for fn in (self.remote.verify_sources_contract,self.control['verify_sources_contract']):
                with self.subTest(key=key),self.assertRaises(ValueError):fn(bad,self.initializer)
        bad=copy.deepcopy(self.candidate);bad['sources']['matrix/pe_0000.csl']['sha256']='0'*64
        with self.assertRaises(ValueError):self.remote.verify_sources_contract(bad,self.initializer)
        bad=copy.deepcopy(self.candidate);bad['sources']['kernel.csl']['sha256']='0'*64
        with self.assertRaises(ValueError):self.remote.verify_sources_contract(bad,self.initializer)

    def test_generated_bootstrap_and_ack_parse(self):
        compile(self.control['bootstrap'](),'synthetic-bootstrap','exec')
        compile(self.control['ack_query']('e'*64),'synthetic-ack','exec')

    def test_complete_custody_status_table(self):
        clean=dict(status='PASS_COMMAND',returncode=0,known_terminated=True,timeout=False,trace_limit_exceeded=False,
            simlog_limit_exceeded=False,hostlog_limit_exceeded=False,monitor_error=None,spawn_error=None,
            descendants_after_leader_exit=[],termination=None)
        self.control['validate_custody'](dict(status=d.STATUS,compile_invocations=1,runtime_sessions_requested=0),lambda _:clean)
        for bad in [dict(status=d.STATUS,compile_invocations=2,runtime_sessions_requested=0),
                    dict(status=d.STATUS,compile_invocations=1,runtime_sessions_requested=1)]:
            with self.assertRaises(ValueError):self.control['validate_custody'](bad,lambda _:clean)

    def test_qualification_fields_are_available_or_explicit_future_candidate(self):
        paths=self.control['qualification_paths']()
        self.assertEqual(paths['candidate-source-tests'],d.CANDIDATE/'prepare-tests-v1/result.json')
        self.assertEqual(paths['candidate-inner-tests'],d.CANDIDATE/'tests-v2/result.json')
        self.assertEqual(paths['accepted-prior-final-audit'],d.FINAL)
        self.assertNotIn('candidate-derivation-capture',paths)
        for key,path in paths.items():
            if key not in ('test_initializers.py','tests-v1/result.json','candidate-manifest','accepted-prior-final-audit'):
                self.assertTrue(path.is_file(),key)

    def test_generation_stops_before_outputs_when_prerequisites_missing(self):
        with (mock.patch.object(d,'current_prior_pins',side_effect=ValueError('No completed current operation')),
              mock.patch.object(d,'outputs') as output):
            with self.assertRaisesRegex(ValueError,'No completed'):d.generate(RECEIPT,CANDIDATE_SHA,FINAL_SHA)
            output.assert_not_called()
        for name in (*d.PINS,'derivation.json','preparation.json','attempt-v1'):
            self.assertFalse((d.HERE/name).exists(),name)

    def test_missing_candidate_and_malformed_ids_fail_before_generation(self):
        with self.assertRaises(ValueError):d.admit_candidate(CANDIDATE_SHA)
        for value in (None,'a'*63,'A'*64):
            with self.assertRaises(ValueError):d.outputs(value,CANDIDATE_SHA,FINAL_SHA,PRIOR_PINS)

    def test_final_gate_acceptance_and_output_equality_are_mandatory(self):
        capture=dict(bytes=10,sha256='e'*64)
        final=dict(status='PASS_NATIVE_EXACT_GATHER_Q55_MATCHED_SCREEN',native_execution_proven=True,
            all_results_acknowledged=True,hardware_execution=False,full_solver_qualified=False,
            runtime_receipt_sha256=RECEIPT,compile_receipt_sha256='f'*64,raw_session=dict(capture=capture),
            bitwise=dict(status='PASS_ALL3000_OUTPUT_WORDS_IDENTICAL',all_3000_output_words_bitwise_equal=True,
                output_words=3000,expected_output_bits_sha256='8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60',
                observed_output_bits_sha256='8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60',
                criterion_frozen_before_exact_gather_native_run=True),
            numerical=dict(status='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED',all_cases_pass_screen=True,
                numerical_thresholds_changed=False,output_bits_sha256='8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60'))
        def apply(value):
            raw=json.dumps(value).encode();t=types.SimpleNamespace(regular_bytes=lambda _:raw,sha=lambda b:d.item(b)['sha256'])
            scope=dict(need=d.need,rc=0,op=dict(status='PASS_ROW_OWNED1D_EXACT_GATHER_READBACK_ONLY',runtime_sessions_requested=1),
                t=t,FINAL_AUDIT_PATH=Path('unused'),EXPECTED_FINAL_AUDIT_SHA=d.item(raw)['sha256'],json=json,
                receipt=RECEIPT,record=dict(files={'output/capture.npz':capture,'provenance/compile-receipt.json':dict(sha256='f'*64)}),raw={})
            exec('def check():\n'+d.FINAL_GATE+'    return True\n',scope);return scope['check']()
        self.assertTrue(apply(final))
        for path,value in [(('status',),'FAIL'),(('all_results_acknowledged',),False),
                           (('bitwise','all_3000_output_words_bitwise_equal'),False),
                           (('numerical','all_cases_pass_screen'),False),
                           (('raw_session','capture'),dict(bytes=11,sha256='e'*64))]:
            bad=copy.deepcopy(final);target=bad
            for key in path[:-1]:target=target[key]
            target[path[-1]]=value
            with self.subTest(path=path),self.assertRaises(ValueError):apply(bad)


if __name__=='__main__':unittest.main(verbosity=2)
