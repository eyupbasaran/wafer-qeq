"""Offline runtime scope and closed-provenance tests. Never starts SDK or SSH."""
import ast
from contextlib import ExitStack
import copy
import gzip
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('runtime_transport_test',HERE/'launch_once.py')
launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)
r=launch.remote


def synthetic():
    build={f'build/bin/out_{i}.elf':str(i).encode() for i in range(1500)}
    candidate=dict(params=r.PARAMS,selected_owners=None,real_owner_count=1500,stub_count=0,
                   files={'input/arrays.npz':r.item(b'chi/B fixture')})
    candidate_raw=json.dumps(candidate).encode();candidate_sha=r.item(candidate_raw)['sha256']
    receipt=dict(job=r.PRIOR_JOB,returncode=0,files={n:r.item(raw) for n,raw in build.items()})
    receipt_raw=json.dumps(receipt).encode();receipt_sha=r.item(receipt_raw)['sha256']
    audit=dict(status='PASS_CLOCKFIX_FULLGRID1500_LINKED_STATIC_ONLY',all_owners_reserve_pass=True,
        full_grid_static_layout_proven=True,max_static_end=46000,timing_qualified=False,
        source_lineage=dict(relation=dict(candidate_manifest=dict(sha256=candidate_sha))),
        producer=dict(sha256='6c937e47351d142fdb24bb98907d72e2fd372d6d8f6f2712a5902d4a3219d0d7'),
        custody=dict(receipt_sha256=receipt_sha,candidate_manifest=dict(sha256=candidate_sha)),
        images=[dict(owner=i,file=f'bin/out_{i}.elf',sha256=r.item(build[f'build/bin/out_{i}.elf'])['sha256'],
                     reserve_pass=True,static_end=46000) for i in range(1500)])
    audit_raw=json.dumps(audit).encode()
    files=dict(build,**{'provenance/compile-receipt.json':receipt_raw,
        'provenance/full-static-audit.json.gz':gzip.compress(audit_raw,mtime=0),
        'provenance/full-candidate-manifest.json':candidate_raw,'provenance/preruntime-memory.json':b'{}',
        'input/arrays.npz':b'chi/B fixture','simulator_driver.py':b'driver','process_support.py':b'process',
        'elf_gate.py':b'elf','remote_once.py':b'remote'})
    pins=dict(COMPILE_RECEIPT_SHA=receipt_sha,STATIC_AUDIT_SHA=r.item(audit_raw)['sha256'],
        CANDIDATE_SHA=candidate_sha,DRIVER_SHA=r.item(b'driver')['sha256'],
        SUPPORT_SHA=r.item(b'process')['sha256'],ELF_GATE_SHA=r.item(b'elf')['sha256'])
    return files,pins,audit


class ProvenanceTests(unittest.TestCase):
    def setUp(self):self.files,self.pins,self.audit=synthetic()

    def validate(self):
        with ExitStack() as stack:
            for name,value in self.pins.items():stack.enter_context(patch.object(r,name,value))
            return r.validate_provenance(self.files)

    def changed_audit(self):
        raw=json.dumps(self.audit).encode()
        self.files['provenance/full-static-audit.json.gz']=gzip.compress(raw,mtime=0)
        self.pins['STATIC_AUDIT_SHA']=r.item(raw)['sha256']

    def test_complete_synthetic_provenance(self):
        self.assertEqual(self.validate()['build_files'],1500)

    def test_unknown_pins_fail_before_payload_access(self):
        with patch.object(r,'COMPILE_RECEIPT_SHA',''):
            with self.assertRaisesRegex(ValueError,'Reviewed pin required'):r.validate_provenance({})

    def test_changed_build_rejected(self):
        self.files['build/bin/out_1499.elf']=b'tampered'
        with self.assertRaisesRegex(ValueError,'compiled build'):self.validate()

    def test_missing_owner_or_reserve_failure_rejected(self):
        self.audit['images']=self.audit['images'][:-1];self.changed_audit()
        with self.assertRaisesRegex(ValueError,'Every real owner'):self.validate()
        self.files,self.pins,self.audit=synthetic()
        self.audit['images'][40]['static_end']=48129;self.changed_audit()
        with self.assertRaisesRegex(ValueError,'audited compute'):self.validate()

    def test_archive_and_oracle_rejected(self):
        self.files['oracle.npz']=b'never send expected answers'
        with self.assertRaisesRegex(ValueError,'no oracle'):self.validate()
        del self.files['oracle.npz'];self.files['input/arrays.npz']=b'changed'
        with self.assertRaisesRegex(ValueError,'chi/B'):self.validate()

    def test_decompressed_audit_hash_required(self):
        self.files['provenance/full-static-audit.json.gz']=gzip.compress(b'{}',mtime=0)
        with self.assertRaisesRegex(ValueError,'decompressed'):self.validate()


    def test_wrong_clock_source_or_producer_rejected(self):
        self.audit['custody']['candidate_manifest']['sha256']='0'*64;self.changed_audit()
        with self.assertRaisesRegex(ValueError,'Clock-fixed'):self.validate()
        self.files,self.pins,self.audit=synthetic()
        self.audit['producer']['sha256']='0'*64;self.changed_audit()
        with self.assertRaisesRegex(ValueError,'static auditor'):self.validate()

    def test_static_audit_cannot_claim_timing_pass(self):
        self.audit['timing_qualified']=True;self.changed_audit()
        with self.assertRaisesRegex(ValueError,'Clock-fixed'):self.validate()


class ScopeTests(unittest.TestCase):
    def test_driver_contract_one_session_no_numerical_claim(self):
        value=dict(status='PASS_COMPACT_DEVELOPMENT_READBACK_ONLY',capture_schema='development-compact-v1',full_capture_qualification_possible=False,runtime_sessions_requested=1,entrypoint_calls=1,
            sdk_stop_returned=True,readback_complete=True,input_terminal_echo_exact=True,matrix_h2d_operations=0,
            compiler_invocations=0,kahan_entrypoint_calls=0,automatic_retry=False,host_roundtrips_between_updates=0,
            independent_protocol_timing_audit_required=True,independent_numerical_audit_required=True,
            numerical_correctness_proven=False,full_solver_qualified=False,primary_error=None,stop_error=None,
            counters=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,
                          start_launch_calls=1,d2h_calls=6,stop_calls=1))
        r.verify_driver_result(value)
        for key,new in [('runtime_sessions_requested',2),('entrypoint_calls',2),('numerical_correctness_proven',True)]:
            with self.assertRaises(ValueError):r.verify_driver_result(dict(value,**{key:new}))

    def test_one_command_runtime_only_and_one_ssh(self):
        for filename,owner,method in [('remote_once.py','support','command'),('launch_once.py','subprocess','run')]:
            tree=ast.parse((HERE/filename).read_text())
            calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
                   and isinstance(n.func.value,ast.Name) and n.func.value.id==owner and n.func.attr==method]
            self.assertEqual(len(calls),1)
            if owner=='support':self.assertEqual(calls[0].args[0].value,'runtime')
        self.assertEqual(launch.SSH[-2],'ubuntu@16.171.5.14')
        self.assertIn('ConnectionAttempts=1',launch.SSH)

    def test_bounds_deadline_and_no_automatic_receipt(self):
        self.assertEqual(r.BOUNDS,dict(runtime_seconds=3600,runner_seconds=3780,outer_seconds=3840,
            transport_seconds=4080,trace_limit_bytes=16*1024*1024,simlog_limit_bytes=1024*1024))
        self.assertIn('time.time()+4800',(HERE/'launch_once.py').read_text())
        code=launch.bootstrap()
        self.assertIn('child.wait(timeout=3840)',code)
        self.assertIn("operation['compile_invocations']==0",code)
        self.assertIn("'ld.lld'",code)
        self.assertNotIn("guard+['received'",code)
        self.assertNotIn("guard+['cancel'",code)
        self.assertIn('len(members)<=2048',code)
        self.assertIn('len(files)<=4096',code)

    def test_generic_elf_module_registered_without_sdk(self):
        elf=launch.module(launch.ELF_GATE,'offline_grid_materialization_test')
        self.assertIs(sys.modules[elf.__name__],elf)
        self.assertEqual(elf.EXTRAS,frozenset(('generated/coord.elf','generated/default.elf','generated/MEMCPY_XY_ROUTES.elf')))
        self.assertEqual(launch.t.sha(launch.t.regular_bytes(launch.ELF_GATE)),r.ELF_GATE_SHA)

    def test_no_unpinned_launch_or_capture(self):
        with patch.object(r,'COMPILE_RECEIPT_SHA',''),patch.object(launch.subprocess,'run',side_effect=AssertionError('No network')):
            with self.assertRaisesRegex(ValueError,'Reviewed pin required'):launch.prior()
        self.assertFalse((HERE/'runtime-v1').exists())


if __name__=='__main__':unittest.main()


