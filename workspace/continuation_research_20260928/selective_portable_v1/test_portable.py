"""Offline ABI30 tests; SDK calls are a labelled fake, never native execution."""
import ast
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import contract as c
import driver as d

HERE = Path(__file__).resolve().parent
FROZEN = json.loads((HERE/'FREEZE.json').read_text())
CANDIDATES = {int(k):Path(v) for k,v in FROZEN['candidate_paths'].items()}


class FakeTypes:
    MEMCPY_16BIT = 16
    MEMCPY_32BIT = 32


class FakeOrder:
    COL_MAJOR = 'F'


class PortableTests(unittest.TestCase):
    policy = 1
    def setUp(self):
        self.candidate = CANDIDATES[self.policy]
        self.tmp = tempfile.TemporaryDirectory(prefix='SYNTHETIC-PORTABLE-', dir=HERE)
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.assertTrue(self.folder.resolve().is_relative_to(HERE.resolve()))
        for target in ('subprocess.Popen', 'subprocess.run', 'subprocess.check_output', 'socket.socket'):
            block = patch(target, side_effect=AssertionError('NATIVE/NETWORK FORBIDDEN'))
            block.start(); self.addCleanup(block.stop)
        self.fixture = self.folder/'fixture'; self.fixture.mkdir()
        for name in ('manifest.json','inputs.npz','matrix-arrays.npz'):
            with (self.fixture/name).open('xb') as out:
                out.write((self.candidate/name).read_bytes())
        self.inputs, self.matrix, self.manifest = c.load_inputs(self.fixture, self.policy)

    def fake_loader(self, *, fail_read=None, dirty_cold=False, corrupt_matrix=False, fail_stop=False):
        parent = self
        class FakeSDK:
            def __init__(self, path, **kwargs):
                parent.assertEqual(kwargs, dict(suppress_simfab_trace=True, simfab_numthreads=5))
                self.memory = c.static_arrays(parent.matrix)
                self.memory.update({name: np.zeros((c.H,c.W,n), dtype='<'+kind) for name,(n,kind) in c.DYNAMIC.items()})
                if dirty_cold:
                    self.memory['pilot_status'][0,0,0] = 1
                self.reads = self.starts = self.writes = 0
                parent.fake = self
            def load(self): pass
            def run(self): pass
            def get_id(self, symbol):
                parent.assertIn(symbol, self.memory); return symbol
            def memcpy_d2h(self, wire, symbol, x, y, w, h, extent, **kwargs):
                self.reads += 1
                parent.assertEqual((x,y,w,h), (0,0,5,7))
                parent.assertEqual(kwargs['order'], 'F')
                parent.assertFalse(kwargs['nonblock']); parent.assertFalse(kwargs['streaming'])
                if self.reads == fail_read:
                    wire[0] = 0x1234
                    raise RuntimeError('SYNTHETIC interrupted D2H')
                value = self.memory[symbol]
                parent.assertEqual(value.shape[-1], extent)
                encoded = value.astype('<u4').ravel(order='F')
                if kwargs['data_type'] == 16:
                    encoded |= np.uint32(0xbeef0000)
                wire[:] = encoded
            def memcpy_h2d(self, symbol, wire, x, y, w, h, extent, **kwargs):
                self.writes += 1
                parent.assertEqual(symbol, 'pilot_input_bits')
                parent.assertEqual((x,y,w,h,extent), (0,0,5,7,6))
                parent.assertEqual(kwargs['data_type'], 32)
                self.memory[symbol] = wire.reshape(c.H,c.W,extent,order='F').copy()
            def launch(self, symbol, **kwargs):
                self.starts += 1
                parent.assertEqual(self.starts, 1); parent.assertEqual(symbol, 'start')
                parent.assertEqual(kwargs, {'nonblock':False})
                # A deliberately unsolved cap-shaped outcome must remain just
                # captured data. The driver has no numerical acceptance path.
                self.memory['pilot_status'][:,:,6] = 2
                self.memory['pilot_status'][:,:,23] = 30
                if corrupt_matrix:
                    self.memory['mat_vals_buf'][0,0,0] ^= 1
            def stop(self):
                if fail_stop:
                    raise RuntimeError('SYNTHETIC stop failure')
        return lambda: (FakeSDK, FakeTypes, FakeOrder)

    def run_fake(self, **options):
        out = self.folder/'SYNTHETIC-capture'; out.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            result = d.run_session('SYNTHETIC-no-build', self.inputs, self.matrix, out,
                                   {'schema':'SYNTHETIC-NONADMITTED-TEST'}, self.policy, sdk_loader=self.fake_loader(**options))
        return out, result

    def test_01_every_actual_source_export_and_type_is_read(self):
        code = (self.candidate/'source/layout.csl').read_text()
        exports = dict(re.findall(r'@export_name\("(\w+)", \[\*\](u16|u32|f32), true\);', code))
        self.assertEqual(set(exports), set(c.MATRIX)|set(c.DYNAMIC))
        self.assertEqual(len(exports), 42)
        for name, (_, kind) in {**c.MATRIX, **c.DYNAMIC}.items():
            self.assertEqual(kind, 'u2' if exports[name] == 'u16' else 'u4')
        rows = c.plan()
        self.assertEqual(len(rows), 85)
        self.assertEqual(len({r['key'] for r in rows}), 85)
        for stage in ('initial','final'):
            self.assertEqual({r['symbol'] for r in rows if r['key'].startswith(stage+'_')}, set(exports))
        self.assertEqual(sum(35*r['extent'] for r in rows), 66080)

    def test_02_exact_inputs_and_no_reference_extra(self):
        with self.assertRaisesRegex(ValueError, 'Exact candidate manifest'):
            c.load_inputs(self.fixture, 1-self.policy)
        self.assertEqual(set(self.inputs), {'pilot_input_bits'})
        self.assertEqual(self.inputs['pilot_input_bits'].shape, (7,5,6))
        with (self.fixture/'reference.npz').open('xb') as out:
            out.write(b'forbidden-extra')
        with self.assertRaisesRegex(ValueError, 'Closed method fixture'):
            c.load_inputs(self.fixture, self.policy)

    def test_03_one_session_capture_is_not_solve_acceptance(self):
        out, result = self.run_fake()
        self.assertEqual(result['status'], c.STATUS)
        self.assertEqual(result['counters'], dict(constructors=1,loads=1,runs=1,h2d=1,launches=1,d2h=85,stops=1))
        self.assertEqual(self.fake.starts,1); self.assertEqual(self.fake.writes,1)
        self.assertFalse(result['full_solver_qualified']); self.assertFalse(result['numerical_acceptance'])
        self.assertFalse(result['native_execution_proven'])
        self.assertTrue(result['full_runtime_matrix_persistence_verified'])
        with np.load(out/'capture.npz') as z:
            self.assertTrue(np.all(z['final_pilot_status'][:,:,6] == 2))
            self.assertEqual(set(z.files), {r['key'] for r in c.plan()})
        details = json.loads((out/'capture.json').read_text())
        self.assertEqual(len(details['records']),85)
        self.assertTrue(all(r['complete'] for r in details['records']))
        self.assertEqual(len(details['operations']),91)
        self.assertEqual(len(details['events']),182)

    def test_04_raw_u16_upper_words_preserved(self):
        out, result = self.run_fake()
        with np.load(out/'raw/initial_mat_rows_buf.npz') as z:
            self.assertTrue(np.all((z['wire_u32'] >> 16) == 0xbeef))
            self.assertTrue(np.array_equal(z['values'], self.matrix['mat_rows_buf']))
        with np.load(out/'raw/final_pilot_time.npz') as z:
            self.assertEqual(z['wire_u32'].shape, (35*6,))
            self.assertTrue(np.all((z['wire_u32'] >> 16) == 0xbeef))

    def test_05_dirty_initial_state_never_launches(self):
        out, result = self.run_fake(dirty_cold=True)
        self.assertEqual(result['status'], 'FAIL_CHO105_SELECTIVE_SESSION_ABI30')
        self.assertEqual(result['counters']['h2d'],0)
        self.assertEqual(result['counters']['launches'],0)
        self.assertEqual(result['counters']['stops'],1)

    def test_06_partial_wire_survives_read_failure_and_no_retry(self):
        out, result = self.run_fake(fail_read=3)
        self.assertEqual(result['status'], 'FAIL_CHO105_SELECTIVE_SESSION_ABI30')
        self.assertEqual(result['counters']['d2h'],3)
        self.assertEqual(result['counters']['launches'],0)
        details = json.loads((out/'capture.json').read_text())
        self.assertFalse(details['records'][-1]['complete'])
        path = out/details['records'][-1]['path']
        with np.load(path) as z:
            self.assertEqual(int(z['wire_u32'][0]), 0x1234)
            self.assertTrue(np.all(z['wire_u32'][1:] == 0xa5a5a5a5))

    def test_07_changed_full_matrix_or_failed_stop_is_failure(self):
        out, result = self.run_fake(corrupt_matrix=True)
        self.assertEqual(result['status'], 'FAIL_CHO105_SELECTIVE_SESSION_ABI30')
        self.assertTrue(result['readback_complete'])
        self.assertFalse(result['full_runtime_matrix_persistence_verified'])
        self.assertIn('Exact full all-owner final matrix', result['error'])

    def test_08_stopping_failure_prevents_readback_pass(self):
        out, result = self.run_fake(fail_stop=True)
        self.assertEqual(result['status'], 'FAIL_CHO105_SELECTIVE_SESSION_ABI30')
        self.assertEqual(result['counters']['stops'],1)
        self.assertFalse(result['sdk_stop_returned'])

    def test_09_admission_is_required_and_not_minted(self):
        with self.assertRaises((KeyError,ValueError)):
            c.check_admission({'schema':'SYNTHETIC-NONADMITTED-TEST'}, self.policy)
        self.assertFalse((HERE/'admission.json').exists())
        with self.assertRaises(ValueError):
            d.preflight(self.folder/'missing-build', self.folder/'missing-admission', '0'*64, 'sdk', self.policy)
        self.assertNotIn('fake', (HERE/'driver.py').read_text().lower())

    def test_10_duplicate_and_nonfinite_json_rejected(self):
        with self.assertRaisesRegex(ValueError,'Duplicate JSON'):
            c.closed_json(b'{"x":1,"x":2}')
        with self.assertRaisesRegex(ValueError,'Nonfinite JSON'):
            c.closed_json(b'{"x":NaN}')
        for unsafe in ('../evidence.json','/absolute','a\\b','a/../b','C:foo'):
            with self.assertRaises(ValueError): c.safe_name(unsafe)

    def test_11_driver_contains_one_launch_and_one_H2D(self):
        tree = ast.parse((HERE/'driver.py').read_text())
        calls = [n.func.attr for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)]
        self.assertEqual(calls.count('launch'),1)
        self.assertEqual(calls.count('memcpy_h2d'),1)
        self.assertEqual(calls.count('stop'),0)  # runner.stop is passed once to call, not invoked directly.
        self.assertEqual((HERE/'driver.py').read_text().count("call('stop', runner.stop)"),1)




class AllCompPortableTests(PortableTests):
    policy = 0


class PolicyIdentityTests(unittest.TestCase):
    def admission(self, policy):
        manifest=json.loads((CANDIDATES[policy]/'manifest.json').read_bytes())
        hashes=dict(compile_receipt_sha256='1'*64,compile_ack_sha256='2'*64,
                    static_audit_sha256='3'*64,source_review_sha256='4'*64)
        return dict(schema='cho105-sdk-selective-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',
                    arm='sdk',abi=30,accumulation_policy=policy,compiler_params=c.params(policy),
                    source_manifest_sha256=c.source_sha(policy),input_archive_sha256=c.INPUT_SHA,
                    matrix_archive_sha256=c.MATRIX_SHA,stored_compute_images=35,initialized_matrix_objects=315,
                    all_initializers_verified=True,all_transpose_plans_verified=True,
                    transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',
                    full_runtime_matrix_persistence_verified=False,compile_ack_verified=True,
                    max_low_memory_end=42032,max_low_load_end=42032,**hashes,
                    source_inventory=manifest['sources'],
                    build_inventory={'bin/SYNTHETIC_%02d.elf'%i:dict(bytes=1,sha256='5'*64) for i in range(35)},
                    evidence_files={'SYNTHETIC/'+k+'.json':dict(bytes=1,sha256=v) for k,v in hashes.items()})

    def test_cross_policy_admission_rejected(self):
        for policy in (0,1):
            value=self.admission(policy)
            self.assertIs(c.check_admission(value,policy),value)
            with self.assertRaises(ValueError):c.check_admission(value,1-policy)
            for key,change in (('accumulation_policy',bool(policy)),
                               ('source_manifest_sha256',c.source_sha(1-policy))):
                bad=copy.deepcopy(value);bad[key]=change
                with self.assertRaises(ValueError):c.check_admission(bad,policy)
            bad=copy.deepcopy(value);bad['compiler_params']['accumulation_policy']=bool(policy)
            with self.assertRaises(ValueError):c.check_admission(bad,policy)

    def test_expected_policy_cannot_be_inferred_or_boolean(self):
        for value in (True,False,None,'0',2,-1):
            with self.assertRaises(ValueError):c.source_sha(value)
        with self.assertRaises(TypeError):c.check_admission(self.admission(0))
        with self.assertRaises(TypeError):c.verify_session({})

    def test_source_bytes_same_but_exact_manifest_identities_differ(self):
        manifests=[json.loads((CANDIDATES[p]/'manifest.json').read_bytes()) for p in (0,1)]
        self.assertEqual(manifests[0]['sources'],manifests[1]['sources'])
        self.assertNotEqual(c.source_sha(0),c.source_sha(1))
        self.assertEqual(manifests[0]['compiler_params'],c.params(0))
        self.assertEqual(manifests[1]['compiler_params'],c.params(1))

    def test_cold_arithmetic_status_is_observed(self):
        capture={'initial_'+n:np.zeros((c.H,c.W,size),dtype='<'+kind) for n,(size,kind) in c.DYNAMIC.items()}
        c.check_cold(capture)
        capture['initial_arith_status'][2,3,7]=1
        with self.assertRaisesRegex(ValueError,'arith_status'):c.check_cold(capture)

    def test_no_policy_runtime_H2D_or_extra_entry(self):
        source=(HERE/'driver.py').read_text()
        self.assertEqual(source.count("name = 'pilot_input_bits'"),1)
        self.assertIn('args.accumulation_policy',source)
        self.assertNotIn("name = 'arith_status'",source)
        self.assertEqual(source.count("runner.launch('start'"),1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
