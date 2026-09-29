"""Offline scope, derivation and tamper tests; no network or SDK imports."""
import ast
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import prepare
import remote_template as remote


def encoded(value):
    return json.dumps(value, sort_keys=True).encode()


def synthetic():
    build = {'build/bin/test_%04d.elf' % i: b'compiled-'+str(i).encode() for i in range(1000)}
    records = {
        'provenance/compile-operation.json': encoded(dict(status='PASS_COMPILED_PERMUTED_OPERATOR',
            compile_invocations=1, runtime_sessions_requested=0, scientific_entrypoints=0,
            stored_compute_images=1000, input_arrays_sha256='9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1')),
        'provenance/compile-status.json': encoded(dict(known_terminated=True, returncode=0)),
        'provenance/compile-memory.json': encoded(dict(stored_compute_images=1000, max_low_memory_end=43616)),
        'provenance/initialized-memory.json': encoded(dict(status='PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS',
            compute_images=1000, logical_elements_checked=3108000, matrix_bytes_checked=8976000)),
    }
    mappings = {name: name.split('/')[-1] for name in records}
    receipt = dict(job=remote.COMPILE_JOB, returncode=0,
        files={**{n:remote.item(raw) for n,raw in build.items()},
               **{mappings[n]:remote.item(raw) for n,raw in records.items()}})
    raw = encoded(receipt)
    files = {**build, **records, 'provenance/compile-receipt.json':raw,
             'simulator_driver.py':b'one-driver', 'checkpoint/native-manifest.json':b'one-input',
             'remote_once.py':b'remote'}
    pins = dict(checkpoint_update=55, geometry=[40,25], compile_records=mappings,
        nonbuild_files={n:remote.item(v) for n,v in files.items() if not n.startswith('build/') and n!='remote_once.py'},
        driver_contract={'status':'PASS_CHECKPOINT_SCREEN_PROTOCOL_ONLY', 'checkpoint_update':55,
                         'runtime_sessions_requested':1, 'full_solver_executed':False,
                         'performance_claim':False, 'current_50x30_qualified':False})
    return files, pins, remote.item(raw)['sha256']


class Controls(unittest.TestCase):
    def setUp(self):
        self.files, self.pins, self.receipt = synthetic()
        self.addCleanup(patch.stopall)
        patch.object(remote, 'PINS', self.pins).start()
        patch.object(remote, 'COMPILE_RECEIPT_SHA', self.receipt).start()

    def test_exact_synthetic_provenance(self):
        result = remote.validate_provenance(self.files)
        self.assertEqual(result['checkpoint_update'],55)
        self.assertFalse(result['full_solver'])
        self.assertEqual(result['build_files'],1000)

    def test_changed_build_rejected(self):
        self.files['build/bin/test_0000.elf'] += b'change'
        with self.assertRaises(ValueError): remote.validate_provenance(self.files)

    def test_missing_build_rejected(self):
        del self.files['build/bin/test_0000.elf']
        with self.assertRaises(ValueError): remote.validate_provenance(self.files)

    def test_changed_driver_rejected(self):
        self.files['simulator_driver.py'] += b'change'
        with self.assertRaises(ValueError): remote.validate_provenance(self.files)

    def test_unknown_package_file_rejected(self):
        self.files['another_driver.py'] = b'pass'
        with self.assertRaises(ValueError): remote.validate_provenance(self.files)

    def test_changed_checkpoint_manifest_rejected(self):
        self.files['checkpoint/native-manifest.json'] += b'change'
        with self.assertRaises(ValueError): remote.validate_provenance(self.files)

    def test_wrong_case_or_geometry_rejected(self):
        for name,value in [('checkpoint_update',54),('geometry',[50,30])]:
            pins=copy.deepcopy(self.pins);pins[name]=value
            with patch.object(remote,'PINS',pins),self.assertRaises(ValueError):
                remote.validate_provenance(self.files)

    def test_driver_contract_exact_and_typed(self):
        value = dict(self.pins['driver_contract'],protocol=dict(runtime_sessions=1,entrypoint_calls=1,
                     matrix_h2d_operations=0,kahan_entrypoint_calls=0,full_solver_executed=False))
        remote.verify_driver_result(value)
        value['runtime_sessions_requested']=True
        with self.assertRaises(ValueError): remote.verify_driver_result(value)

    def test_kahan_or_repeated_call_refused(self):
        for name,value in [('entrypoint_calls',2),('kahan_entrypoint_calls',1),('matrix_h2d_operations',1)]:
            result = dict(self.pins['driver_contract'],protocol=dict(runtime_sessions=1,entrypoint_calls=1,
                          matrix_h2d_operations=0,kahan_entrypoint_calls=0,full_solver_executed=False))
            result['protocol'][name]=value
            with self.assertRaises(ValueError): remote.verify_driver_result(result)

    def test_frozen_source_derivation_syntax(self):
        for label,raw in [('launch',prepare.launch_source()),('ack',prepare.ack_source()),('support',prepare.support_source())]:
            compile(raw,label,'exec')

    def test_bootstrap_bounded_and_exact_prior(self):
        text=prepare.launch_source().decode()
        tree=ast.parse(text)
        selected=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in ('replace_once','bootstrap')]
        transport=prepare.load(prepare.WORKSPACE/'continuation_research_20260912/full3000_operator_v1/runtime_once.py','offline_transport_test')
        scope={'t':transport}
        exec(compile(ast.Module(body=selected,type_ignores=[]),'bootstrap_only','exec'),scope)
        code=scope['bootstrap']()
        compile(code,'remote_bootstrap','exec')
        self.assertIn('child.wait(timeout=2040)',code)
        self.assertIn('time.time()+2100<deadline_epoch',code)
        self.assertIn("state['state']['jobs'][prior_job]['receipt_sha256']==prior_receipt",code)
        self.assertIn("started['would_request_poweroff'] is False",code)
        self.assertIn("'ld.lld'",code)
        self.assertIn("'prior_receipt='+repr(PRIOR_RECEIPT_SHA)",text)

    def test_launch_limits_and_no_retry(self):
        text=prepare.launch_source().decode()
        self.assertIn('deadline_epoch=time.time()+2700',text)
        self.assertIn('H_applications_max=1',text)
        self.assertEqual(text.count('subprocess.run(SSH,'),1)
        self.assertIn("'-o','ConnectionAttempts=1'",text)
        self.assertEqual(remote.BOUNDS['runtime_seconds'],1800)

    def test_ack_preserves_failure_verdict_and_keeps_vm_on(self):
        text=prepare.ack_source().decode()
        self.assertIn('PASS_PARALLEL_CHECKPOINT_READBACK_ONLY',text)
        self.assertIn("'FAIL_RUNTIME'",text)
        self.assertIn('qeq-parallel-checkpoint55-runtime-v1-20260923',text)
        self.assertIn('final_shutdown_requested=False',text)
        self.assertNotIn('qeq-checkpoint-trace2-runtime-v1-20260922',text)

    def test_local_template_import_has_no_resource_or_sdk_import(self):
        tree=ast.parse((prepare.HERE/'remote_template.py').read_text())
        modules=[]
        for node in tree.body:
            if isinstance(node,ast.Import): modules.extend(alias.name for alias in node.names)
            if isinstance(node,ast.ImportFrom): modules.append(node.module)
        self.assertNotIn('resource',modules)
        self.assertFalse(any('cerebras' in name for name in modules))


if __name__=='__main__':
    unittest.main(verbosity=2)
