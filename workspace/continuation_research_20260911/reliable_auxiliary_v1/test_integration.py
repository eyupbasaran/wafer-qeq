"""Tiny producer/auditor wire compatibility; no actual inputs or reference solves.

The test orchestrator calls the producer and then the separate saved-state audit.
The production audit does not import the producer. All matrices here have 3 rows.
"""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from scipy.sparse import csr_matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'linear_q_v1/candidate'))
import core


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


kernel = module('integration_producer', HERE / 'kernel.py')
audit = module('integration_independent_saved_audit', HERE / 'review/audit.py')
F = np.float32


def fixture(scale):
    H = csr_matrix(np.multiply(F(scale), np.array([[2,.2,.1],[.2,3,.3],[.1,.3,4]], F), dtype=F))
    z = dict(chi=np.array([-1,.4,2], F), B=np.divide(F(1),H.diagonal(),dtype=F))
    z['w'] = z['B'].copy()
    sh = np.zeros((4,3), F)
    th = np.zeros_like(sh)
    events = []
    def emit(kind, label, arrays, metadata):
        # Bit-preserving typed payloads and independent JSON metadata snapshot.
        events.append(({k:v.copy() for k,v in arrays.items()},json.loads(json.dumps(metadata))))
    result = kernel.run_frame(H,z['chi'],z['B'],z['w'],sh,th,core,emit=emit)
    record = {k:copy.deepcopy(result[k]) for k in ('status','reason','updates','refinement_rounds','solves','checks')}
    record['kernel_events'] = copy.deepcopy(result['events'])
    return H,z,sh,th,events,record,result


class IntegrationTests(unittest.TestCase):
    def replay(self, scale):
        H,z,sh,th,events,record,result = fixture(scale)
        report = audit.audit_frame_events(H,z,sh,th,events,record)
        self.assertEqual(report['kernel_counts'],result['counts'])
        self.assertEqual(report['status'],result['status'])
        for name in ('s','t','q'):
            np.testing.assert_array_equal(report['endpoint'][name].view('u4'),result[name].view('u4'))
        self.assertTrue(report['all_events_consumed'])
        return H,z,sh,th,events,record,result

    def test_source_only_serialized_stream(self):
        self.replay(1)

    def test_refinement_serialized_stream(self):
        *_, result = self.replay(1e6)
        self.assertGreater(result['refinement_rounds'],0, 'Synthetic scale must exercise actual refinement')

    def test_mutated_paid_counter_is_rejected(self):
        H,z,sh,th,events,record,_ = fixture(1)
        events[0][1]['counts_after']['charge']['global_scalar_reductions_fp32'] += 1
        with self.assertRaises((ValueError,AssertionError)):
            audit.audit_frame_events(H,z,sh,th,events,record)

    def test_extra_event_after_terminal_is_rejected(self):
        H,z,sh,th,events,record,_ = fixture(1)
        events.append(copy.deepcopy(events[-1]))
        with self.assertRaises((ValueError,AssertionError)):
            audit.audit_frame_events(H,z,sh,th,events,record)


if __name__ == '__main__':
    unittest.main(verbosity=2)
