"""Offline tests of native screen bindings; no network or scientific runtime."""
import copy
import json
import unittest
from unittest.mock import patch
import prepare_runtime as p


def encoded(value):
    return json.dumps(value, sort_keys=True).encode()


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.job = 'qeq-matched-ordinary-spmv-compile-v1-20260923'
        cls.namespace = '/home/ubuntu/qeq-matched-ordinary-spmv-20260923-compile-v1'
        cls.operation = 'PASS_COMPILED_MATCHED_ORDINARY_OPERATOR'
        cls.compiled = {f'build/bin/test_{i:04d}.elf': str(i).encode() for i in range(1000)}
        cls.records = {
            'provenance/compile-operation.json': encoded(dict(status=cls.operation, compile_invocations=1,
                runtime_sessions_requested=0, scientific_entrypoints=0, stored_compute_images=1000,
                input_arrays_sha256='9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1')),
            'provenance/compile-status.json': encoded(dict(known_terminated=True, returncode=0)),
            'provenance/compile-memory.json': encoded(dict(stored_compute_images=1000, max_low_memory_end=45000)),
            'provenance/initialized-memory.json': encoded(dict(status='PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS',
                compute_images=1000, logical_elements_checked=3108000, matrix_bytes_checked=8976000))}
        mappings = {n: n.split('/')[-1] for n in cls.records}
        receipt = encoded(dict(job=cls.job, returncode=0, files={
            **{n: p.d.identity(v) for n,v in cls.compiled.items()},
            **{mappings[n]: p.d.identity(v) for n,v in cls.records.items()}}))
        cls.receipt_sha = p.d.sha(receipt)
        cls.files = {**cls.compiled, **cls.records, 'provenance/compile-receipt.json': receipt,
                     'simulator_driver.py': b'fixed-driver', 'checkpoint/native-manifest.json': b'fixed-input'}
        cls.pins = dict(checkpoint_update=55, geometry=[40,25], compile_records=mappings,
                        nonbuild_files={n: p.d.identity(v) for n,v in cls.files.items() if not n.startswith('build/')},
                        driver_contract={'status':'PASS_CHECKPOINT_SCREEN_PROTOCOL_ONLY', 'checkpoint_update':55,
                            'runtime_sessions_requested':1, 'full_solver_executed':False, 'performance_claim':False,
                            'current_50x30_qualified':False}, driver_cli=[])
        cls.outputs = p.sources(cls.receipt_sha, cls.job, cls.namespace, cls.operation, 45000, cls.pins)
        cls.files['remote_once.py'] = cls.outputs['remote_once.py']

    def setUp(self):
        self.scope = {'__name__':'offline_runtime_test', '__file__':str(p.OUT/'remote_once.py')}
        exec(compile(self.outputs['remote_once.py'], 'remote_once.py', 'exec'), self.scope)

    def test_valid_package(self):
        result = self.scope['validate_provenance'](self.files)
        self.assertEqual(result['build_files'], 1000)
        self.assertEqual(result['compile_receipt_sha256'], self.receipt_sha)

    def test_modified_package_members_fail(self):
        for name in ('simulator_driver.py','checkpoint/native-manifest.json','build/bin/test_0000.elf'):
            files = dict(self.files); files[name] += b'changed'
            with self.assertRaises(ValueError):
                self.scope['validate_provenance'](files)

    def test_missing_or_extra_build_fails(self):
        files = dict(self.files); del files['build/bin/test_0000.elf']
        with self.assertRaises(ValueError): self.scope['validate_provenance'](files)
        files = dict(self.files); files['build/extra'] = b'extra'
        with self.assertRaises(ValueError): self.scope['validate_provenance'](files)

    def test_geometry_and_case_fixed(self):
        for key, value in [('geometry',[50,30]),('checkpoint_update',54)]:
            pins = copy.deepcopy(self.pins); pins[key] = value
            with patch.dict(self.scope, {'PINS':pins}), self.assertRaises(ValueError):
                self.scope['validate_provenance'](self.files)

    def test_one_session_contract(self):
        value = dict(self.pins['driver_contract'], protocol=dict(runtime_sessions=1, entrypoint_calls=1,
                     matrix_h2d_operations=0, kahan_entrypoint_calls=0, full_solver_executed=False))
        self.scope['verify_driver_result'](value)
        for key in ('entrypoint_calls','runtime_sessions','matrix_h2d_operations','kahan_entrypoint_calls'):
            changed = copy.deepcopy(value); changed['protocol'][key] += 1
            with self.assertRaises(ValueError): self.scope['verify_driver_result'](changed)

    def test_prospective_runtime_bounds(self):
        self.assertEqual(self.scope['BOUNDS']['runtime_seconds'], 5400)
        self.assertEqual(self.scope['BOUNDS']['runner_seconds'], 5580)
        self.assertEqual(self.scope['BOUNDS']['transport_seconds'], 5880)
        text = self.outputs['launch_once.py'].decode()
        self.assertIn('child.wait(timeout=5640)', text)
        self.assertIn('time.time()+5700<deadline_epoch', text)
        self.assertIn('deadline_epoch=time.time()+6300', text)
        self.assertEqual(text.count('subprocess.run(SSH,'),1)

    def test_unchanged_custody_labels(self):
        text = self.outputs['remote_once.py'].decode()
        self.assertIn("manifest['schema'] == 'parallel-checkpoint55-screen-v1'", text)
        self.assertIn("status='PASS_PARALLEL_CHECKPOINT_READBACK_ONLY'", text)

    def test_ack_keeps_vm_on_and_binds_new_job(self):
        text = self.outputs['acknowledge_once.py'].decode()
        self.assertIn(p.d.JOB, text)
        self.assertIn(p.d.NAMESPACE, text)
        self.assertIn('shutdown_timer_cancelled=True', text)
        self.assertIn('final_shutdown_requested=False', text)
        self.assertNotIn('qeq-parallel-checkpoint55-runtime-v1-20260923', text)

    def test_static_reserve_guard_present(self):
        self.assertIn("memory['max_low_memory_end'] == 45000 <= 48128", self.outputs['remote_once.py'].decode())


if __name__ == '__main__':
    unittest.main()
