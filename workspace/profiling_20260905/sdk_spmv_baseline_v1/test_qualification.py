"""End-to-end host packing and exclusive local writer contract."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import qualify_inputs as q


class QualificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.arrays, cls.packed, cls.report = q.qualified_arrays()

    def test_whole_input_contract(self):
        r = self.report
        self.assertEqual(r['matrix']['stored_entries'], 4253)
        self.assertEqual(r['matrix']['explicit_zero_slots'], 14)
        self.assertTrue(r['matrix_validation']['coordinates_and_fp32_values_bitwise_equal'])
        self.assertEqual(len(r['cases']), 3)
        self.assertFalse(r['new_solver_or_device_execution'])
        self.assertIsNone(r['performance_result'])

    def test_ownership_independently(self):
        rows = self.report['ownership']['rows']
        for g, row in enumerate(rows):
            self.assertEqual(row['pcg'], {'rank': g, 'local_index': 0})
            self.assertEqual(row['sdk_x'], {'rank': (g % 7) * 15 + g // 7, 'local_index': 0})
            self.assertEqual(row['sdk_y'], {'rank': g, 'local_index': 0})
        changed = sum(g != (g % 7) * 15 + g // 7 for g in range(105))
        self.assertEqual(self.report['ownership']['different_input_owner_rows'], changed)
        self.assertEqual(self.report['ownership']['different_output_owner_rows'], 0)

    def test_empty_blocks_and_memory_are_not_runtime_pass(self):
        r = self.report
        self.assertEqual(r['empty_matrix_blocks_yx'], [[0,3],[0,6],[0,10],[0,11],[2,1]])
        self.assertEqual(r['source_array_memory_model']['bytes_per_pe_single_rhs_kernel'], 1086)
        self.assertEqual(r['status'], 'host-inputs-qualified-device-gates-open')
        self.assertGreaterEqual(len(r['open_device_gates']), 5)

    def test_serialized_inactive_rhs_positive_zero(self):
        for key in ('event_046_x_rhs0_wire', 'event_046_parent_y_rhs0_wire'):
            self.assertFalse(np.any(self.packed[key].view(np.uint32)))

    def test_existing_namespace_rejected_before_qualification(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(q, 'qualified_arrays') as qualify:
            with self.assertRaises(FileExistsError): q.write_qualification(tmp)
            qualify.assert_not_called()

    def test_qualification_failure_creates_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'fresh'
            with patch.object(q, 'qualified_arrays', side_effect=ValueError('qualification failed')):
                with self.assertRaisesRegex(ValueError, 'qualification failed'):
                    q.write_qualification(out)
            self.assertFalse(out.exists())

    def test_fresh_writer_round_trip_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'fresh'
            q.write_qualification(out)
            report_bytes = (out / 'qualification.json').read_bytes()
            r = json.loads(report_bytes)
            self.assertEqual(set(p.name for p in out.iterdir()),
                             {'fixture.npz', 'sdk_input_payload.npz', 'qualification.json', 'sources'})
            self.assertEqual(set(p.name for p in (out / 'sources').iterdir()), set(q.SOURCE_NAMES))
            for name, expected in r['local_sources'].items():
                data = (out / expected['snapshot']).read_bytes()
                self.assertEqual(data, (q.HERE / name).read_bytes())
                self.assertEqual(q.hashlib.sha256(data).hexdigest(), expected['sha256'])
            for name, expected in r['artifacts'].items():
                data = (out / name).read_bytes()
                self.assertEqual(len(data), expected['bytes'])
                self.assertEqual(q.hashlib.sha256(data).hexdigest(), expected['sha256'])
            with np.load(out / 'sdk_input_payload.npz', allow_pickle=False) as z:
                for name, value in self.packed.items():
                    q.adapter.bits_equal(z[name], value, name)
            with self.assertRaises(FileExistsError): q.write_qualification(out)
            self.assertEqual((out / 'qualification.json').read_bytes(), report_bytes)

    def test_source_change_creates_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'fresh'
            with patch.object(q, 'source_snapshot', side_effect=[{'a': b'before'}, {'a': b'after'}]):
                with self.assertRaisesRegex(ValueError, 'sources changed'):
                    q.write_qualification(out)
            self.assertFalse(out.exists())


if __name__ == '__main__':
    unittest.main()
