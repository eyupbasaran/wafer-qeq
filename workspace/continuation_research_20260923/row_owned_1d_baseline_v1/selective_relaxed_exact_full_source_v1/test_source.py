"""Tiny source/identity checks only; no numerical solve or native execution."""
import difflib
import unittest
from unittest import mock
import derive as d


class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent,cls.old,cls.new,cls.layout,cls.diff,cls.comparison,cls.pair_diff=d.derive()

    def test_one_statement_and_reversible_full_kernel(self):
        self.assertEqual(self.new.decode().replace(d.NEW_POLICY,d.OLD_POLICY),self.old.decode())
        self.assertEqual(self.old.decode().count(d.OLD_POLICY),1)
        self.assertEqual(self.new.decode().count(d.NEW_POLICY),1)
        self.assertNotIn(d.OLD_POLICY,self.new.decode())
        actual=[line for line in difflib.ndiff(self.old.decode().splitlines(),self.new.decode().splitlines())
                if line.startswith(('- ','+ '))]
        self.assertEqual(actual,['- '+d.OLD_POLICY,'+ '+d.NEW_POLICY])

    def test_no_array_export_abi_or_layout_change(self):
        self.assertEqual(len(self.old),len(self.new))
        self.assertEqual(self.layout,d.read(d.PARENT/'source/layout.csl'))
        self.assertEqual(len(self.parent['sources']),1004)
        for prefix in ('var ','const ','@export_symbol','param '):
            old=[line for line in self.old.decode().splitlines() if line.lstrip().startswith(prefix) and 'PILOT_ONLINE_TOL:' not in line]
            new=[line for line in self.new.decode().splitlines() if line.lstrip().startswith(prefix) and 'PILOT_ONLINE_TOL:' not in line]
            self.assertEqual(old,new,prefix)

    def test_recurrence_operator_and_counters_unchanged(self):
        for name in ('complete_rows_neumaier','complete_rows_naive','complete_rows','start_operator',
                     'finish_gather','validate_input_matrix','fp_add','fp_mul','fp_sub','checked'):
            self.assertEqual(d.function(self.old.decode(),name),d.function(self.new.decode(),name),name)
        self.assertEqual(self.new.decode().count('PILOT_ONLINE_TOL'),self.old.decode().count('PILOT_ONLINE_TOL'))
        self.assertEqual(self.new.decode().count('PILOT_ONLINE_TOL'),3)

    def test_exact_gather_and_full_math_match_except_tolerance(self):
        old=self.old.decode();new=self.new.decode()
        begin='// EXACT-COPY-GATHER-PROTOTYPE-BEGIN';end='// EXACT-COPY-GATHER-PROTOTYPE-END'
        self.assertEqual(old.split(begin)[1].split(end)[0],new.split(begin)[1].split(end)[0])
        marker='// RESIDENT-PCG-MATH-FRAGMENT-BEGIN'
        self.assertEqual(old.split(marker)[1].replace(d.OLD_POLICY,d.NEW_POLICY),new.split(marker)[1])
        for word in ('PILOT_MAX_UPDATES: u32 = 200','PILOT_MAX_H: u32 = 400',
                     'PILOT_NEUTRAL_TOL: f32 = 0.000000059604644775390625'):
            self.assertIn(word,new)

    def test_pairwise_normalization_identifies_only_expected_changes(self):
        self.assertEqual(self.comparison['both_online_relative_residual'],1e-6)
        self.assertTrue(self.comparison['recurrence_and_exact_gather_byte_identical'])
        self.assertEqual(self.comparison['identical_other_source_files'],1003)
        self.assertEqual(self.comparison['declared_pairwise_payload_increment_bytes'],2048)
        self.assertNotIn(b'PILOT_ONLINE_TOL',self.pair_diff)
        self.assertIn(b'pairwise_scratch',self.pair_diff)
        self.assertIn(b'complete_rows_neumaier',self.pair_diff)
        self.assertIn(b'complete_rows_pairwise',self.pair_diff)

    def test_parent_tampering_rejected(self):
        with self.assertRaises(ValueError):d.transform(self.old+b'\n')
        self.assertEqual(d.read(d.PARENT/'source/kernel.csl'),self.old)

    def test_current_memory_numbers_are_historical_not_new_fit(self):
        memory=d.compiled_parent_memory()
        self.assertEqual(memory['strict_parent_max_low_memory_end'],45360)
        self.assertEqual(memory['strict_parent_headroom_bytes'],48128-45360)
        self.assertEqual(memory['pairwise_headroom_if_code_alignment_stack_unchanged_bytes'],720)
        self.assertFalse(memory['equal_emitted_layout_or_actual_preview_fit_proven'])
        self.assertEqual(memory['neumaier_declared_payload_increment_bytes'],0)

    def test_preview_cannot_overwrite_or_become_candidate(self):
        with self.assertRaises(ValueError):d.preview(d.HERE/'candidate-v1')
        with mock.patch.object(d.Path,'exists',return_value=True):
            with self.assertRaises(ValueError):d.preview(d.HERE/'review-v1')
        self.assertFalse((d.HERE/'candidate-v1').exists())
        self.assertFalse((d.HERE/'control.py').exists())


if __name__=='__main__':unittest.main(verbosity=2)
