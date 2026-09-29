"""Bounded source/toy adapter checks; no real fixture, controls, or SDK."""
import ast
import importlib.util
import json
from pathlib import Path
import unittest
from unittest import mock
import derive as d


class Tests(unittest.TestCase):
    def test_exact_generated_source_inventory(self):
        out=d.outputs()
        for n,raw in out.items():self.assertEqual((d.HERE/n).read_bytes(),raw,n)
        self.assertEqual(set(out),set(d.PINS)|{'audit.py','test_audit.py'})

    def test_terminal_math_and_sdk_schedule_preserved(self):
        out=d.outputs()
        audit=d.pinned(d.BASE/'full_audit_v1/audit.py',d.AUDIT_SHA)
        for n in ('status_audit','audit_terminal','load_problem','helpers','normalize','clock'):
            self.assertEqual(d.function(out['audit.py'].decode(),n),d.function(audit,n))
        self.assertEqual(out['check_session.py'].decode(),d.pinned(d.PARENT/'check_session.py',d.PINS['check_session.py']))
        self.assertEqual(out['finalize.py'].decode(),d.pinned(d.PARENT/'finalize.py',d.PINS['finalize.py']))

    def test_actual_candidate_source_and_audit_pins(self):
        candidate=d.BASE/'selective_exact_full_source_v1/candidate-v1'
        meta=json.loads((candidate/'manifest.json').read_bytes())
        self.assertEqual(d.identity((candidate/'manifest.json').read_bytes())['sha256'],d.CANDIDATE_SHA)
        self.assertEqual(meta['sources']['kernel.csl']['sha256'],d.KERNEL_SHA)
        self.assertEqual(meta['online_relative_residual'],5e-7)
        self.assertEqual(meta['search_projection_passes'],2)
        out=d.outputs();scope={};exec(out['contract.py'],scope)
        self.assertEqual(scope['CANDIDATE_SHA'],d.CANDIDATE_SHA)
        self.assertEqual(scope['AUDITOR_SHA'],d.identity(out['audit.py'])['sha256'])
        self.assertEqual((len(scope['PLAN']),scope['H2D_WIRE_BYTES'],scope['D2H_WIRE_BYTES']),(27,24000,968000))

    def test_exact_compile_and_deferred_control_names(self):
        import prepare_outer as p
        self.assertEqual(p.COMPILE_BASE.name,'selective_exact_full_compile_v1')
        self.assertEqual(p.OUT.name,'selective_exact_full_runtime_control_v1')
        self.assertEqual(p.COMPILE_JOB,'qeq-row-owned1d-selective-exact-full-compile-v1-20260923')
        self.assertEqual(p.driver.COMPILE_STATUS,'PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER')
        self.assertFalse((d.HERE/'fixture-v1').exists())
        self.assertFalse(p.OUT.exists())
        with mock.patch.object(p,'compile_gate',side_effect=ValueError('Absent actual compile ACK')):
            with self.assertRaisesRegex(ValueError,'Absent actual compile ACK'):p.prepare('a'*64,5400,'b'*64)
        self.assertFalse(p.OUT.exists())

    def test_5400_is_explicit_bound_not_compile_receipt(self):
        import prepare_outer as p
        b=p.bounds(5400)
        self.assertEqual((b['runtime_seconds'],b['runner_seconds'],b['outer_seconds'],b['transport_seconds']), (5400,5580,5640,5880))
        with self.assertRaises(ValueError):p.bounds(None)
        out=p.sources('a'*64,40000,{},5400)
        self.assertIn(b'selective_exact_full_compile_v1',out['launch_once.py'])
        self.assertNotIn(b"row_owned_1d_baseline_v1/full_compile_v1",out['launch_once.py'])
        self.assertIn(b'simfab_numthreads=SIMFAB_THREADS',d.outputs()['driver.py'])

    def test_manifest_size_bound_accepts_actual_candidate_before_receipt(self):
        import driver
        import tempfile
        candidate=d.BASE/'selective_exact_full_source_v1/candidate-v1/manifest.json'
        self.assertLess(candidate.stat().st_size,512*1024)
        with tempfile.TemporaryDirectory() as t:
            receipt=Path(t)/'receipt';raw=b'{"returncode":0,"files":{}}';receipt.write_bytes(raw)
            with self.assertRaisesRegex(KeyError,'candidate-manifest.json'):
                driver.preflight('unused',candidate,receipt,d.identity(raw)['sha256'])
            huge=Path(t)/'huge';huge.write_bytes(b'X'*(512*1024+1))
            with self.assertRaisesRegex(ValueError,'Bounded regular'):
                driver.preflight('unused',huge,receipt,d.identity(raw)['sha256'])


if __name__=='__main__':unittest.main(verbosity=2)
