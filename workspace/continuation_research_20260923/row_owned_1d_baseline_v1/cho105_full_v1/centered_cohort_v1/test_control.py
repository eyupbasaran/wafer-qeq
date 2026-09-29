"""Small source/input/schedule tests; no scientific trajectory or factorization."""
import copy,json,unittest
import numpy as np
import prepare as p
import audit_saved as a
class Tests(unittest.TestCase):
    def test_complete_prospective_plan_and_no_reference_inputs(self):
        plan,refs=p.prospective()
        self.assertEqual([r['frame'] for r in plan['cases']],[1,7,15])
        self.assertEqual([plan['frames'][str(f)]['nnz'] for f in p.FRAMES],[4239,4241,4241])
        self.assertEqual(plan['policy']['online_tolerance'],5e-7);self.assertEqual(plan['policy']['offline_charge_tolerance'],1e-6)
        for f in plan['frames'].values():self.assertEqual(set(f['inputs']),{'h32_csr.npz','solver-inputs.npz','permutation.npz'})
        self.assertFalse(plan['held_out']);self.assertFalse(plan['references_read_by_solver']);self.assertFalse(refs['solver_may_read'])
    def test_exact_preserved_centered_kernel(self):
        center=p.load(p.PINS['centering_screen'][0],'toy_center_derivation')
        self.assertEqual(p.centered_kernel(),center.kernel())
        source=p.centered_kernel().decode()
        self.assertIn("projected_rhs = op.neg(op.project(chi,'initial',2),'initial')",source)
        self.assertIn('hp,raw,fresh,eta,charge_sum,l1,xi = op.online(q,den)',source)
        self.assertEqual(source.count("extra['centering_logical_SUM'] += 1"),1)
    def test_independent_centering_replay_and_original_quality(self):
        c=a.centered_helper();old,m,calls,source=c.helpers()
        self.assertIn("audit_check(H,z['chi']",source);self.assertIn("center_sum=sum32(z['chi'])",source);self.assertEqual(calls,[])
        ledger=m.Ledger(105,4241);ledger.prediction();self.assertEqual(ledger.result()['extra']['centering_subtractions'],105)
    def test_nonconstant_frame_schedule_accounts_all_products(self):
        c=a.centered_helper();v=np.arange(105,dtype='f4');zero=np.zeros(105,dtype='f4');events=[];calls=[]
        for i,rhs in enumerate(('s','t')):
            arrays=dict(x0=zero,Hx0=zero,d=np.array([v]),Hd=np.array([v]))
            events.append((arrays,dict(kind='solve',round=0,rhs=rhs,updates=1,budget=400)))
            calls.append(dict(index=i+1,purpose='krylov_H_products',arm='naive',completed=True,rows_completed=105,
                coefficient_terms=4241,owner_merge=False,accumulation_order='increasing_column',
                input_bits_sha256=c.hashlib.sha256(v.tobytes()).hexdigest(),output_bits_sha256=c.hashlib.sha256(v.tobytes()).hexdigest()))
        events.append((dict(q=v,Hq=v),dict(kind='check',round=0,accepted=True)))
        calls.append(dict(calls[-1],index=3,purpose='checkpoint',arm='neumaier'))
        centered=a.schedule(c,events,calls,4241,True);base=a.schedule(c,events,calls,4241,False)
        self.assertEqual(centered['counts']['useful_H_products'],3)
        self.assertEqual(centered['counts']['true_two_RHS_matrix_traversals'],2)
        self.assertEqual(centered['counts']['useful_scalar_SUM_lanes'],base['counts']['useful_scalar_SUM_lanes']+1)
        self.assertEqual(centered['counts']['paired_mathematical_SUM_phases'],base['counts']['paired_mathematical_SUM_phases']+1)
        with self.assertRaises(ValueError):a.schedule(c,events,calls,4239,True)
    def test_reference_helpers_are_audit_only_and_closed(self):
        old=a.old_problem_helpers();self.assertEqual(old.HERE,p.OLD);self.assertEqual(old.prepare.FRAMES,(1,7,15))
        runner=(p.HERE/'run_case.py').read_text();self.assertNotIn('audit-inputs',runner);self.assertNotIn('reference.npz',runner)
        audit=(p.HERE/'audit_saved.py').read_text();self.assertNotIn('run_frame(',audit);self.assertNotIn('np.linalg.solve',audit)
    def test_late_failure_does_not_retain_pass(self):
        source=(p.HERE/'run_case.py').read_text()
        self.assertIn("except BaseException as exc:r.update(status='FAIL_CENTERED_DEVELOPMENT_CASE'",source)
        self.assertIn("return 0 if r['status']=='FIRST_ACCEPTED' and not r.get('error') else 2",source)
if __name__=='__main__':unittest.main(verbosity=2)
