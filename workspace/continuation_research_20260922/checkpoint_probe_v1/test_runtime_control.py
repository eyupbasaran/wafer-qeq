"""Offline tests only: mocked compiled bytes are never simulator inputs."""
import ast
import gzip
import json
from pathlib import Path
import unittest
import runtime_builder as b


def encoded(value): return json.dumps(value, sort_keys=True).encode()


def fixture(audit_change=None, candidate_change=None):
    candidate = json.loads((b.BASE/'candidate-full-v1/manifest.json').read_text())
    if candidate_change: candidate_change(candidate)
    candidate_raw = encoded(candidate) if candidate_change else (b.BASE/'candidate-full-v1/manifest.json').read_bytes()
    files = {'build/bin/out_%d.elf' % i: ('MOCK '+str(i)).encode() for i in range(1500)}
    receipt = dict(job=b.PRIOR_JOB, candidate_manifest_sha256=b.CANDIDATE_SHA,
                   files={name:b.ident(raw) for name,raw in files.items()})
    receipt_raw = encoded(receipt)
    audit = dict(status='PASS_FULL_CHECKPOINT_PROBE_STATIC_MEMORY_ONLY',
        all_required_reserve_pass=True, full_grid_static_layout_proven=True, max_static_end=47760,
        compile_receipt_sha256=b.ident(receipt_raw)['sha256'], compiled_file_custody_rechecked=True,
        candidate_manifest=dict(sha256=b.CANDIDATE_SHA), native_execution=False, selected_owners=None,
        stub_count=0, producer=dict(sha256=b.INSPECTOR_SHA),
        images=[dict(owner=i,file='out_%d.elf'%i,sha256=b.ident(files['build/bin/out_%d.elf'%i])['sha256'],
                     reserve_pass=True,static_end=47760) for i in range(1500)])
    if audit_change: audit_change(audit)
    audit_raw=encoded(audit)
    support=b.support_source()
    source=b.remote_source(b.ident(receipt_raw)['sha256'],b.ident(audit_raw)['sha256'],b.ident(support)['sha256'])
    files.update({'provenance/compile-receipt.json':receipt_raw,
        'provenance/full-candidate-manifest.json':candidate_raw,
        'provenance/full-static-audit.json.gz':gzip.compress(audit_raw,mtime=0),
        'provenance/preruntime-memory.json':b'{}', 'remote_once.py':source,
        'simulator_driver.py':(b.BASE/'probe_driver.py').read_bytes(), 'process_support.py':support,
        'elf_gate.py':(b.WORKSPACE/'continuation_research_20260912/full3000_operator_v1/compile-v3/retrieved/elf_gate.py').read_bytes(),
        'input/arrays.npz':(b.BASE/'candidate-full-v1/input/arrays.npz').read_bytes()})
    scope={'__name__':'offline_runtime_control','__file__':'remote_once.py'}
    exec(compile(source,'offline_remote','exec'),scope)
    return scope,files


class Tests(unittest.TestCase):
    def test_generated_helpers_parse(self):
        for source in (b.support_source(),b.remote_source('a'*64,'b'*64,'c'*64),b.ack_source(),b.launch_source()):
            ast.parse(source)

    def test_positive_complete_provenance(self):
        remote,files=fixture()
        result=remote['validate_provenance'](files)
        self.assertEqual(result['build_files'],1500)

    def test_missing_owner(self):
        remote,files=fixture(lambda a:a['images'].pop())
        with self.assertRaisesRegex(ValueError,'Every owner'): remote['validate_provenance'](files)

    def test_duplicate_owner(self):
        remote,files=fixture(lambda a:a['images'][-1].update(owner=0))
        with self.assertRaisesRegex(ValueError,'Every owner'): remote['validate_provenance'](files)

    def test_failed_reserve(self):
        remote,files=fixture(lambda a:a['images'][1].update(reserve_pass=False))
        with self.assertRaisesRegex(ValueError,'audited compute'): remote['validate_provenance'](files)

    def test_altered_compiled_bytes(self):
        remote,files=fixture();files['build/bin/out_0.elf']+=b'changed'
        with self.assertRaisesRegex(ValueError,'exact compiled'): remote['validate_provenance'](files)

    def test_unlisted_source_file(self):
        remote,files=fixture();files['extra.csl']=b'not allowed'
        with self.assertRaisesRegex(ValueError,'Closed build'): remote['validate_provenance'](files)

    def test_altered_candidate(self):
        remote,files=fixture(candidate_change=lambda c:c.update(stub_count=1492))
        with self.assertRaisesRegex(ValueError,'reviewed identity'): remote['validate_provenance'](files)

    def test_reserve_does_not_prove_runtime(self):
        remote,files=fixture(lambda a:a.update(native_execution=True))
        with self.assertRaisesRegex(ValueError,'full probe audit'): remote['validate_provenance'](files)

    def test_driver_contract(self):
        remote,_=fixture()
        value=dict(status='PASS_TERMINAL_READBACK_ONLY',runtime_sessions_requested=1,entrypoint_calls=1,
            sdk_stop_returned=True,readback_complete=True,input_terminal_echo_exact=True,matrix_h2d_operations=0,
            compiler_invocations=0,kahan_entrypoint_calls=0,automatic_retry=False,host_roundtrips_between_updates=0,
            independent_protocol_timing_audit_required=True,independent_numerical_audit_required=True,
            numerical_correctness_proven=False,full_solver_qualified=False,device_timing_qualified=False,
            simfab_numthreads=5,exported_entrypoint='start',primary_error=None,stop_error=None,
            counters=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,
                          start_launch_calls=1,d2h_calls=5,stop_calls=1))
        remote['verify_driver_result'](value)
        value['counters']['d2h_calls']=6
        with self.assertRaises(ValueError): remote['verify_driver_result'](value)
        value['counters']['d2h_calls']=5;value['full_solver_qualified']=True
        with self.assertRaises(ValueError): remote['verify_driver_result'](value)

    def test_deadlines_and_scope(self):
        remote,_=fixture()
        self.assertEqual(remote['BOUNDS']['runtime_seconds'],7200)
        self.assertLess(remote['BOUNDS']['runtime_seconds']+30,remote['BOUNDS']['runner_seconds'])
        self.assertLess(remote['BOUNDS']['outer_seconds']+300,remote['BOUNDS']['transport_seconds'])
        source=b.launch_source().decode()
        self.assertIn('H_applications_max=3',source)
        self.assertIn('time.time()+8100',source)
        self.assertIn("'child.wait(timeout=7440)'",source)
        self.assertIn("'ConnectionAttempts=1'",source)
        self.assertNotIn('ubuntu@16.171.5.14',source)
        self.assertIn('no overwrite or retry',source)

    def test_owned_group_and_log_bounds(self):
        source=b.support_source().decode()
        self.assertEqual(source.count('subprocess.Popen('),1)
        self.assertIn('start_new_session=True',source)
        self.assertIn('terminate_group(p.pid, p)',source)
        self.assertIn("'hostlog_limit_exceeded', 'monitor_error'",source)
        self.assertIn('RUNTIME_PROGRESS',source)
        self.assertNotIn('pkill',source)

    def test_ack_preserves_failure(self):
        source=b.ack_source().decode()
        self.assertIn('scientific_success_required=False',source)
        self.assertIn('PASS_CHECKPOINT_PROBE_READBACK_ONLY',source)
        self.assertIn('ubuntu@13.60.34.91',source)
        self.assertIn(b.NAMESPACE,source)
        self.assertNotIn('PASS_COMPACT_RUNTIME_READBACK_ONLY',source)


if __name__=='__main__': unittest.main(verbosity=2)
