import copy,unittest
from pathlib import Path
import numpy as np
import prepare as p

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Read-only metadata and raw q selection; no force evaluation or H product.
        cls.plan=p.prospective()
        cls.audit=p.read(p.CHO/'centering_screen_v1/auditv2/result-v1.json')
        cls.result=p.read(p.CHO/'centering_screen_v1/case-v1/result.json')

    def test_exact_population_and_failures(self):
        rows=self.plan['cases'];self.assertEqual(len(rows),8)
        self.assertEqual([(r['frame'],r['round']) for r in rows],[(f,r) for f in p.FRAMES for r in (0,1)])
        self.assertEqual([r['original_online_accepted'] for r in rows],[False,True]*4)

    def test_paid_counts_and_complete_schedule_prefix(self):
        expected={0:((73,161,38,88),(97,218,51,121)),1:((72,159,37,86),(94,212,50,119)),
            7:((73,161,38,88),(97,218,51,121)),15:((72,159,38,88),(97,218,51,121))}
        for row in self.plan['cases']:
            w=row['work'];self.assertEqual(tuple(w[k] for k in ('total_H','logical_SUM_lanes','prospective_paired_H_traversals','prospective_paired_SUM_phases')),expected[row['frame']][row['round']])

    def test_duplicate_or_missing_H_rejected(self):
        s=copy.deepcopy(self.audit['schedule']);s['H_traversals'][0]['lanes'][0]['source_H_call']=2
        with self.assertRaises(ValueError):p.prefix_work(self.result['events'][3],s)

    def test_future_H_in_prefix_rejected(self):
        s=copy.deepcopy(self.audit['schedule']);s['H_traversals'][0]['lanes'][0]['event']=9
        with self.assertRaises(ValueError):p.prefix_work(self.result['events'][3],s)

    def test_sum_count_or_check_tail_mutation_rejected(self):
        event=copy.deepcopy(self.result['events'][3]);event['metadata']['counts_after']['extra']['centering_logical_SUM']=0
        with self.assertRaises(ValueError):p.prefix_work(event,self.audit['schedule'])
        s=copy.deepcopy(self.audit['schedule']);s['scalar_phases'][87]['stage']='check0:incomplete'
        with self.assertRaises(ValueError):p.prefix_work(self.result['events'][3],s)

    def test_no_new_acceptance_and_bounded_guides(self):
        self.assertFalse(self.plan['new_acceptance_claims']);self.assertFalse(self.plan['force_levels_are_acceptance_thresholds'])
        self.assertLessEqual(len(p.LEVELS),5);self.assertEqual(self.plan['reference_factorizations'],0)

    def test_all_final_charge_bits_equal_endpoint(self):
        prior=p.load('prepare.py');old=prior.verify(p.PARENT_PLAN)
        for row in self.plan['cases']:
            if row['round']==1:
                endpoint=next(c for c in old['cases'] if c['frame']==row['frame'] and c['kind']=='host-centered')
                np.testing.assert_array_equal(p.checked_q(row['q_archive']).view('u4'),prior.read_q(endpoint).view('u4'))

if __name__=='__main__':unittest.main()
