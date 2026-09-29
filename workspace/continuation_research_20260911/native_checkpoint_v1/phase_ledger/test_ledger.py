"""Integer/event fixtures and readonly saved-JSON integration; no science rerun."""
import ast
from collections import Counter
import copy
from pathlib import Path
import unittest
import ledger


def record_fixture(updates=1):
    checkpoints=1 if updates==0 else 2
    prec=0 if updates==0 else 1
    counts=ledger.expected_sum_counts(updates,checkpoints,prec)
    counts.update(global_scalar_reductions_fp32=sum(counts.values()),
                  H32_checkpoint=checkpoints,H32_krylov=updates,
                  constrained_inverse_actions=prec,completed_updates=updates)
    before=Counter(sum32_projection_initial=2,sum32_recursive_denominator=1,sum32_constraint_setup=1,
                   global_scalar_reductions_fp32=4)
    delta=Counter(sum32_projection_charge_checkpoint=2,sum32_projection_replacement=2,
                  sum32_online_norm=1,sum32_online_charge=1,sum32_online_abs_charge=1,
                  global_scalar_reductions_fp32=7)
    after=before+delta
    initial=dict(step=0,reasons=['INITIAL_PAID_CHECKPOINT'],online_candidate=updates==0,restart=False,
                  counts_before=dict(before),counts_after_online=dict(after))
    cps=[initial]
    if updates:
        terminal_before=Counter(counts)-delta
        cps.append(dict(step=1,reasons=['RECURSIVE_CANDIDATE'],online_candidate=True,restart=False,
                        counts_before=dict(terminal_before),counts_after_online=counts.copy()))
    return dict(status='ONLINE_CANDIDATE_RETURNED',counts=counts,checkpoints=cps,
        steps=[] if not updates else [dict(step=1,completed=True,transition='RETURN_ONLINE_CANDIDATE')],
        preconditioner_events=[] if not updates else [dict(origin='INITIAL',step=0)])


class LedgerTests(unittest.TestCase):
    def test_catalog_dependency_depths(self):
        expected={'projected_setup':(4,3),'projected_checkpoint':(7,5),
                  'projected_update_before_branch':(8,7),'constrained_preconditioner':(2,2),
                  'auxiliary_initialization':(2,1),'auxiliary_update':(2,2),'charge_reconstruction':(2,1)}
        for name,(logical,phases) in expected.items():
            self.assertEqual(ledger.logical_count(name),logical)
            self.assertEqual(len(ledger.CATALOG[name]),phases)
        self.assertEqual(len(ledger.CATALOG['projected_update_before_branch'])+len(ledger.CATALOG['constrained_preconditioner']),9)

    def test_terminal_one_update_no_postreturn_preconditioner(self):
        result=ledger.projected(record_fixture())
        self.assertEqual(result['logical_scalar_sums'],28)
        self.assertEqual(result['prospective_sum_phases'],22)
        self.assertEqual(result['preconditioners'],1)

    def test_zero_update_initial_acceptance_still_pays_setup_checkpoint(self):
        result=ledger.projected(record_fixture(0))
        self.assertEqual(result['logical_scalar_sums'],11)
        self.assertEqual(result['prospective_sum_phases'],8)
        self.assertEqual(result['preconditioners'],0)

    def test_missing_pphp_guard_or_merged_projection_fails(self):
        for key in ('sum32_pPHp','sum32_pHp','sum32_projection_search'):
            record=record_fixture()
            record['counts'][key]-=1
            record['counts']['global_scalar_reductions_fp32']-=1
            with self.assertRaisesRegex(ValueError,'named scalar'):
                ledger.projected(record)

    def test_checkpoint_delta_tamper_fails_even_aggregate_unchanged(self):
        record=record_fixture()
        record['checkpoints'][0]['counts_after_online']['sum32_online_norm']=0
        with self.assertRaisesRegex(ValueError,'Each checkpoint'):
            ledger.projected(record)

    def test_algorithmic_branch_tamper_fails(self):
        for mutation in ('transition','completion','initial_reason','accepted_early'):
            record=record_fixture()
            if mutation=='transition':record['steps'][0]['transition']='BETA'
            if mutation=='completion':record['steps'][0]['completed']=False
            if mutation=='initial_reason':record['checkpoints'][0]['reasons']=[]
            if mutation=='accepted_early':record['checkpoints'][0]['online_candidate']=True
            with self.assertRaises(ValueError,msg=mutation):ledger.projected(record)

    def test_speculative_preconditioner_is_rejected(self):
        record=record_fixture()
        record['preconditioner_events'].append(dict(origin='RECURRENCE',step=1))
        with self.assertRaises(ValueError):ledger.projected(record)

    def test_auxiliary_nonpackable_updated_rho_kept_separate(self):
        record=dict(status='SOURCE_TARGET',updates=3,counts=dict(completed_updates=3,
             logical_sum_reductions=8,initial_H_products=1,krylov_H_products=3))
        result=ledger.auxiliary(record)
        self.assertEqual(result['prospective_sum_phases'],7)
        record['counts']['logical_sum_reductions']=5
        with self.assertRaises(ValueError):ledger.auxiliary(record)

    def test_unknown_sum_extra_work_and_boolean_counter_rejected(self):
        for key,value in [('sum32_unreviewed',1),('sum32_pHp',True)]:
            record=record_fixture();record['counts'][key]=value
            with self.assertRaises(ValueError):ledger.projected(record)

    def test_reader_blocks_npz_without_opening_it(self):
        with self.assertRaisesRegex(ValueError,'Only bounded'):
            ledger.Reader(ledger.BASE).raw('never-opened.npz')

    def test_source_does_not_import_scientific_or_process_modules(self):
        tree=ast.parse(Path(ledger.__file__).read_text())
        allowed={'argparse','ast','collections','hashlib','json','pathlib','time'}
        for node in ast.walk(tree):
            if isinstance(node,ast.Import):
                for name in node.names:self.assertIn(name.name,allowed)
            if isinstance(node,ast.ImportFrom):self.assertIn(node.module,allowed)

    def test_all_saved_controls_reconcile_and_cohorts_are_disjoint(self):
        result=ledger.build()
        self.assertEqual(result['status'],'PASS_SOURCE_CONDITIONED_PHASE_LEDGER')
        groups=result['groups']
        expected={'bootstrap':(1974,1743,1414,1290),
                  'evaluation':(7226,6369,4133,3653),'all':(9200,8112,5547,4943)}
        for name,values in expected.items():
            g=groups[name];l=g['linear_q_v1'];a=g['aux_seeded_projection_v1']
            self.assertEqual((l['logical_scalar_sums'],l['prospective_sum_phases'],
                              a['logical_scalar_sums'],a['prospective_sum_phases']),values)
        self.assertEqual(groups['bootstrap']['steps']+groups['evaluation']['steps'],groups['all']['steps'])
        self.assertEqual(len(result['frames']),20)
        for control in ('linear_q_v1','aux_seeded_projection_v1'):
            for key in ('logical_scalar_sums','prospective_sum_phases','H_products'):
                self.assertEqual(groups['bootstrap'][control][key]+groups['evaluation'][control][key],groups['all'][control][key])
        self.assertIsNone(result['native_allreduce_calls_observed'])
        self.assertEqual(result['scientific_array_reads'],0)


if __name__=='__main__':unittest.main()
