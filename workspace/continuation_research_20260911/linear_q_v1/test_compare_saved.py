"""Tiny JSON-only regression checks; no candidate/source arrays or real evidence."""
from pathlib import Path
import unittest
from unittest.mock import patch
import compare_saved as subject


def record(updates):
    counts = dict(H32_checkpoint=1, global_scalar_reductions_fp32=7)
    if updates:
        counts['H32_krylov'] = updates
    return dict(step=997, counts=counts, trace=dict(updates=updates, checkpoints=1, restarts=0,
        initial_checkpoint_accepted=updates == 0, checkpoint_quality=[{'eta_true': 0.0}],
        endpoint_quality=dict(eta_true=0.0, max_charge_error=0.0, xi_true=0.0,
                              charge_sum=0.0, old_absolute_neutrality_pass=True)))


class ComparisonTests(unittest.TestCase):
    def test_initial_acceptance_has_one_paid_product(self):
        frame = record(0)
        root = Path(__file__).parent/'synthetic-not-created'
        key = (root/'frame-997/result.json').resolve().as_posix()
        audit = dict(frames=[frame], inputs={key: {'sha256': 'synthetic-placeholder'}})
        returned = dict(counts=frame['counts'], checkpoints=[dict(step=0, reasons=['INITIAL_PAID_CHECKPOINT'], eta_online=0.0)])
        with patch.object(subject, 'read', return_value=returned):
            row = subject.frame_rows(audit, root, {})[0]
        self.assertEqual(row['total_h'], 1)
        self.assertIsNone(row['first_recursive_candidate'])
        self.assertIsNone(row['updates_after_first_candidate'])

    def test_group_totals_include_zero_update_frames(self):
        rows = []
        for updates in (0, 3):
            frame = record(updates)
            rows.append(dict(updates=updates, checkpoint_h=1, total_h=updates+1,
                scalar_reductions=7, restarts=0, initial_accepted=updates == 0,
                initial_eta_true=0.0, counts=frame['counts'], endpoint=frame['trace']['endpoint_quality']))
        result = subject.group(rows)
        self.assertEqual((result['updates'], result['checkpoint_h'], result['total_h']), (3, 2, 5))
        self.assertEqual((result['median_updates'], result['immediate_acceptances']), (1.5, 1))
        self.assertEqual(result['core_counts'], dict(H32_checkpoint=2, global_scalar_reductions_fp32=14, H32_krylov=3))


if __name__ == '__main__':
    unittest.main()
