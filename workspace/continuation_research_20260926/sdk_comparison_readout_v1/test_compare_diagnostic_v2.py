"""In-memory synthetic secondary failures only; no synthetic native SDK files."""
import copy
from types import SimpleNamespace
import unittest
import compare_diagnostic_v2 as v
from test_compare import synthetic_release_in_memory
c=v.c

def consistent(q):
    for row in q['cases']:
        row.update(v.classify(row))
        row['margins']=dict(endpoint_residual=c.THRESHOLDS['endpoint_residual']-row['true_projected_relative_residual'],
          endpoint_charge=c.THRESHOLDS['endpoint_charge_max_abs']-row['charge_max_abs_error'],
          neutrality=c.THRESHOLDS['endpoint_scaled_neutrality']-row['scaled_neutrality'],
          proxy_online=c.THRESHOLDS['online_residual']-row['host_fp64_proxy_residual'],
          projected_product_budget=c.THRESHOLDS['projected_product_screen_budget']-row['projected_product_error_relative'])
    q['all_cases_pass_screen']=all(r['decision']==v.PASS for r in q['cases'])
    return q

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        e={};cls.q=c.doc(c.read(c.W/'qeq_operator_quality_v1/dense-v1.json',c.PINS['qeq_operator_quality_v1/dense-v1.json'],e))

    def check(self,q):
        return v.validate_quality(q,q['arm'],self.q['receipt'],self.q['capture'],self.q['producer'],self.q['coordinate_oracle'])

    def test_01_actual_secondary_passes(self):
        for arm in ('dense','sparse'):
            q=c.doc(c.read(c.W/'qeq_operator_quality_v1'/(arm+'-v1.json'),c.PINS['qeq_operator_quality_v1/'+arm+'-v1.json'],{}))
            self.assertTrue(v.validate_quality(q,arm,q['receipt'],q['capture'],q['producer'],q['coordinate_oracle']))

    def test_02_legitimate_failed_secondary_retains_unqualified_ratios(self):
        q=copy.deepcopy(self.q);q['arm']='sdk'
        q['cases'][0]['projected_product_error_relative']=7e-7
        consistent(q)
        self.assertEqual(q['cases'][0]['decision'],'INDETERMINATE_HOST_FP64_PROXY_ERROR_BUDGET')
        self.assertFalse(self.check(q))
        records={arm:{'common_root_cycles':cycles} for arm,cycles in [('dense',200),('sparse',300),('sdk',100)]}
        quality={arm:{'all_cases_pass_screen':arm!='sdk'} for arm in records}
        comparison=v.descriptive_comparisons(records,quality)
        for arm in ('dense','sparse'):
            r=comparison[arm]['common_root_cycles']
            self.assertEqual(r['sdk_cycles'],100)
            self.assertFalse(r['quality_comparable_under_secondary_screen'])
            self.assertFalse(r['quality_qualified_ratio'])
            self.assertFalse(r['accepted_solve_speedup'])
            self.assertIn('DESCRIPTIVE RAW-CYCLE RATIO ONLY',r['interpretation'])

    def test_03_exact_fail_and_indeterminate_branches_are_preserved(self):
        cases=[({'true_projected_relative_residual':2e-6,'host_fp64_proxy_residual':1e-7},'FAIL_HOST_FP64_PROXY_UNSAFE_ENDPOINT_ACCEPTANCE_RISK'),
               ({'host_fp64_proxy_residual':7e-7},'INDETERMINATE_HOST_FP64_PROXY_FALSE_REJECTION_RISK'),
               ({'true_projected_relative_residual':2e-6,'host_fp64_proxy_residual':2e-6},'INDETERMINATE_FIXED_INPUT_OUTSIDE_ENDPOINT_GATES')]
        for changes,decision in cases:
            q=copy.deepcopy(self.q);q['cases'][0].update(changes);consistent(q)
            with self.subTest(decision=decision):
                self.assertEqual(q['cases'][0]['decision'],decision)
                self.assertFalse(self.check(q))

    def test_04_inconsistent_flags_decisions_thresholds_and_margins_fail(self):
        mutations=[]
        for key,value in [('all_cases_pass_screen',False),('all_cases_pass_screen',1),('thresholds',{}),('numerical_helper',{'sha256':'0'*64})]:
            q=copy.deepcopy(self.q);q[key]=value;mutations.append(q)
        for key,value in [('decision','FAIL_INVENTED'),('endpoint_joint_pass',False),('host_fp64_proxy_online_gate',False),
                          ('margins',{}),('projected_product_error_relative',float('nan'))]:
            q=copy.deepcopy(self.q);q['cases'][0][key]=value;mutations.append(q)
        q=copy.deepcopy(self.q);q['cases'][0]['projected_product_error_relative']=7e-7;consistent(q);q['all_cases_pass_screen']=True;mutations.append(q)
        for q in mutations:
            with self.assertRaises(ValueError):self.check(q)

    def test_05_missing_native_release_still_no_output(self):
        output=c.HERE/'MUST-NOT-EXIST-v2-missing-native.json';self.assertFalse(output.exists())
        args=SimpleNamespace(output=output,sdk_release=c.HERE/'MISSING-ACTUAL-RELEASE-v2.json',sdk_release_sha256='0'*64,
          sdk_runtime_root=c.HERE/'MISSING-ACTUAL-RUNTIME-v2',sdk_quality=c.HERE/'MISSING-ACTUAL-QUALITY-v2.json',sdk_quality_sha256='0'*64)
        with self.assertRaises(ValueError):v.run(args)
        self.assertFalse(output.exists())
        release=synthetic_release_in_memory();release['actual_ACK_required']=True
        with self.assertRaises(ValueError):c.validate_release(release,release['audit_source'])
        release=synthetic_release_in_memory();release['local_raw_audit']['all6000_exact_gamma117_accepted']=False
        with self.assertRaises(ValueError):c.validate_release(release,release['audit_source'])

    def test_06_pass_is_still_no_accepted_solve_speedup(self):
        records={arm:{'common_root_cycles':100} for arm in ('dense','sparse','sdk')}
        quality={arm:{'all_cases_pass_screen':True} for arm in records}
        for ratios in v.descriptive_comparisons(records,quality).values():
            r=ratios['common_root_cycles'];self.assertTrue(r['quality_qualified_ratio']);self.assertFalse(r['accepted_solve_speedup'])

if __name__=='__main__':unittest.main(verbosity=2)
