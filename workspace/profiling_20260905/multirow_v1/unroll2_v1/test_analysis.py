"""Offline arithmetic and evidence-boundary tests; no SDK or solver import."""
import copy
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

import analyze as a


def timing(cycles):
    return {'status': 'validated', 'physical_pes': 35, 'whole_cycles': cycles,
            'whole_start_common_origin_cycles': [0, 1],
            'whole_end_common_origin_cycles': [cycles, cycles - 1],
            'per_pe_gather_intervals_cycles': [[12, 13], [12, 13]]}


def captures(control=988488, unroll=900000):
    return {name: timing(control if name.endswith('control') else unroll) for name in a.RUNS}


class ComparisonTests(unittest.TestCase):
    def compare(self, c):
        return a.compare_arms(c, [988488, 988488])

    def test_speed_denominators_and_signs(self):
        result = self.compare(captures(1000000, 800000))['paired_comparison']
        self.assertEqual(result['unroll2_minus_control_cycles'], -200000)
        self.assertEqual(result['latency_reduction_percent'], 20.0)
        self.assertEqual(result['unroll2_minus_control_percent'], -20.0)
        self.assertEqual(result['speedup_control_over_unroll2'], 1.25)
        self.assertEqual(result['direction'], 'faster')

    def test_slowdown_and_equality_remain_valid_results(self):
        slow = self.compare(captures(800000, 1000000))['paired_comparison']
        self.assertEqual(slow['direction'], 'slower')
        self.assertEqual(slow['latency_reduction_percent'], -25.0)
        self.assertEqual(slow['speedup_control_over_unroll2'], 0.8)
        same = self.compare(captures(988488, 988488))['paired_comparison']
        self.assertEqual(same['direction'], 'equal')
        self.assertEqual(same['latency_reduction_percent'], 0.0)
        self.assertEqual(same['speedup_control_over_unroll2'], 1.0)

    def test_single_cycle_improvement_has_no_arbitrary_minimum(self):
        result = self.compare(captures(988488, 988487))['paired_comparison']
        self.assertEqual(result['direction'], 'faster')
        self.assertGreater(result['latency_reduction_percent'], 0)

    def test_one_percent_integer_threshold_edges(self):
        for delta, passed in ((9884, True), (9885, False), (-9884, True), (-9885, False), (0, True)):
            with self.subTest(delta=delta):
                gate = self.compare(captures(988488 + delta))['control_original_gate']
                self.assertEqual(gate['passed'], passed)

    def test_drift_limits_original_without_rejecting_pair(self):
        result = self.compare(captures(1000000, 800000))
        self.assertEqual(result['status'], 'validated')
        self.assertFalse(result['control_original_gate']['passed'])
        self.assertEqual(result['control_original_gate']['interpretation'], 'original-baseline-interpretation-limited')
        self.assertEqual(result['paired_comparison']['latency_reduction_percent'], 20)

    def test_whole_and_relative_repeat_mismatches_rejected(self):
        for key, value in (('whole_cycles', 988487), ('whole_start_common_origin_cycles', [1, 1]),
                           ('per_pe_gather_intervals_cycles', [[12, 14], [12, 13]])):
            c = captures()
            c['3-r3-control'][key] = value
            with self.subTest(key=key), self.assertRaises(AssertionError):
                self.compare(c)

    def test_unroll_repeat_mismatch_rejected(self):
        c = captures()
        c['2-r3-unroll2']['whole_cycles'] += 1
        with self.assertRaises(AssertionError):
            self.compare(c)

    def test_invalid_cycles_rejected(self):
        for value in (True, False, 0, -1, 2**31, 988488.0, '988488', None):
            c = captures()
            c['0-r3-control']['whole_cycles'] = value
            with self.subTest(value=value), self.assertRaises(AssertionError):
                self.compare(c)

    def test_parent_bindings_rejected(self):
        for parents in ([988499, 988499], [988488], [988488, 988487], [True, True], [988488.0, 988488.0]):
            with self.subTest(parents=parents), self.assertRaises(AssertionError):
                a.compare_arms(captures(), parents)

    def test_wrong_runs_geometry_status_rejected(self):
        for key, value in (('physical_pes', 105), ('physical_pes', True), ('status', 'failed')):
            c = captures()
            c['1-r3-unroll2'][key] = value
            with self.subTest(key=key), self.assertRaises(AssertionError):
                self.compare(c)
        c = captures()
        c['4-r3-control'] = c.pop('3-r3-control')
        with self.assertRaises(AssertionError):
            self.compare(c)

    def test_comparison_does_not_mutate_inputs_and_serializes(self):
        c = captures()
        before = copy.deepcopy(c)
        result = self.compare(c)
        self.assertEqual(c, before)
        json.dumps(result, allow_nan=False)
        self.assertEqual(result['run_order'], list(a.RUNS))

    def test_commands_two_images_four_runs_no_profile(self):
        for arm, value in zip(a.ARMS, (0, 1)):
            cmd = a.expected_command('compile-' + arm, '/fresh')
            self.assertIn('UNROLL2:' + str(value), next(x for x in cmd if x.startswith('--params=')))
            self.assertIn('./layout_unroll2.csl', cmd)
            self.assertFalse(any('PROFILE' in x for x in cmd))
        for name in a.RUNS:
            cmd = a.expected_command('capture-' + name, '/fresh')
            self.assertIn('/fresh/run_unroll2.py', cmd)
            self.assertEqual(cmd[-2:], ['--variant', name.split('-')[-1]])
        with self.assertRaises(AssertionError):
            a.expected_command('capture-4-r3-unroll2', '/fresh')


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'evidence-v1'
        self.root.mkdir()
        (self.root / 'payload.txt').write_bytes(b'authenticated bytes')
        self.entry = {'path': 'payload.txt', 'bytes': 19, 'sha256': a.sha(self.root / 'payload.txt')}
        self.manifest([self.entry])
        self.archive()

    def manifest(self, entries):
        (self.root / 'retrieval_manifest.json').write_text(json.dumps({'files': entries}))

    def archive(self, duplicate=False, corrupt=False):
        with tarfile.open(self.root.with_suffix('.tar.gz'), 'w:gz') as tar:
            for name in ('payload.txt', 'retrieval_manifest.json'):
                data = (self.root / name).read_bytes()
                if corrupt and name == 'payload.txt':
                    data = b'X' + data[1:]
                item = tarfile.TarInfo(name)
                item.size = len(data)
                tar.addfile(item, io.BytesIO(data))
                if duplicate and name == 'payload.txt':
                    tar.addfile(item, io.BytesIO(data))

    def test_exact_archive_and_disk_pass(self):
        record = a.verify_retrieval(self.root)
        self.assertEqual(record['files_verified'], 1)
        self.assertEqual(record['archive_sha256'], a.sha(self.root.with_suffix('.tar.gz')))

    def test_invalid_member_names_and_duplicate_manifest_rejected(self):
        for name in ('../payload.txt', '/payload.txt', 'a\\payload.txt', 'C:payload.txt', './payload.txt', 'retrieval_manifest.json'):
            self.manifest([dict(self.entry, path=name)])
            with self.subTest(name=name), self.assertRaises(AssertionError):
                a.verify_retrieval(self.root)
        self.manifest([self.entry, self.entry])
        with self.assertRaises(AssertionError):
            a.verify_retrieval(self.root)

    def test_extra_disk_file_rejected(self):
        (self.root / 'unexpected.txt').write_text('extra')
        with self.assertRaises(AssertionError):
            a.verify_retrieval(self.root)

    def test_corrupt_retrieved_bytes_rejected(self):
        (self.root / 'payload.txt').write_bytes(b'changed same length')
        with self.assertRaises(AssertionError):
            a.verify_retrieval(self.root)

    def test_duplicate_or_corrupt_archive_rejected(self):
        for mode in ('duplicate', 'corrupt'):
            self.archive(**{mode: True})
            with self.subTest(mode=mode), self.assertRaises(AssertionError):
                a.verify_retrieval(self.root)


if __name__ == '__main__':
    unittest.main()
