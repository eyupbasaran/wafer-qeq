"""Small synthetic source-ledger and saved-checkpoint fault tests; no solve."""
import collections,copy,unittest
import numpy as np
from scipy import sparse
import audit_saved as a

def toy(case):
    prefix=[['projection_initial'],['projection_initial'],['recursive_denominator'],['constraint_setup']]
    prec=[['constraint'],['rho']] if case=='strict_p2' else [['constraint'],['rho','recentered_norm']]
    body=[[x] for x in ('projection_search','projection_search','pHp','projection_operator','pPHp','projection_residual','projection_residual','recursive_norm')] if case=='strict_p2' else [['pHp']]+prec
    phases=prefix+prec+body+[[x] for x in ('projection_charge_checkpoint','projection_charge_checkpoint','projection_replacement','projection_replacement','online_norm','online_charge','online_abs_charge')]
    totals=collections.Counter(x for p in phases for x in p);lanes=sum(totals.values())
    counts=dict(completed_updates=1,restarts=0,residual_replacements=0,global_scalar_reductions_fp32=lanes,
        prospective_SUM_phases=len(phases),source_associated_scalar_lanes=lanes,source_associated_local_FP32_additions=70*lanes,
        source_associated_global_FP32_additions=34*lanes,fullrow_model_calls_requested=2,fullrow_model_calls_completed=2,
        H32_krylov=1,H32_checkpoint=1,coefficient_multiplications_krylov=4239,coefficient_multiplications_checkpoint=4239)
    counts.update({'sum32_'+k:v for k,v in totals.items()})
    counts.update({'prospective_SUM_phases_width_'+str(w):sum(len(p)==w for p in phases) for w in (1,2,3)})
    r=dict(status='ONLINE_CANDIDATE_RETURNED',counts=counts,
        steps=[dict(step=1,completed=True,transition='RETURN_ONLINE_CANDIDATE')],
        checkpoints=[dict(step=1,restart=False,reasons=['RECURSIVE_CANDIDATE'],recursive_eta=0.,online_candidate=True)],
        preconditioners=[dict(origin='INITIAL',step=0)],
        prospective_reduction_phases=[dict(index=i+1,purposes=p,width=len(p),values=[0.]*len(p)) for i,p in enumerate(phases)],
        fullrow_model_calls=[dict(index=i+1,purpose=p,arm=arm,completed=True,rows_completed=105,coefficient_terms=4239,
            owner_merge=False,accumulation_order='increasing_column') for i,(p,arm) in enumerate((('krylov','naive'),('checkpoint','neumaier')))])
    return r

def checkpoints():
    chi=np.linspace(-2,3,105,dtype='f4');q=np.zeros(105,dtype='f4');hq=-chi
    fresh=-a.p2(np.add(hq,chi,dtype='f4'));den=a.norm32(-a.p2(chi))
    eta=np.divide(a.norm32(fresh),den,dtype='f4');s=a.sum32(q);l1=a.sum32(abs(q));xi=np.float32(0)
    cp=dict(eta_online=float(eta),charge_sum_online=float(s),charge_l1_online=float(l1),xi_online=float(xi),online_candidate=True)
    arrays=dict(denominator=np.asarray(den),checkpoint_q_before=q[None,:],checkpoint_q_after=a.p2(q)[None,:],
        checkpoint_Hq32=hq[None,:],checkpoint_g32=(hq+chi)[None,:],checkpoint_r_fresh32=fresh[None,:],
        checkpoint_eta32=np.asarray([eta]),checkpoint_charge_sum32=np.asarray([s]),checkpoint_charge_l1_32=np.asarray([l1]),checkpoint_xi32=np.asarray([xi]))
    return arrays,dict(checkpoints=[cp]),chi

class Tests(unittest.TestCase):
    def test_two_independent_ledgers(self):
        p=a.ledger(toy('strict_p2'),'strict_p2');r=a.ledger(toy('residual_update'),'residual_update')
        self.assertEqual(p['logical_SUM_lanes'],21);self.assertEqual(r['logical_SUM_lanes'],18)
        self.assertEqual(p['H'],r['H']);self.assertEqual(r['prospective_SUM_phases'],16)
    def test_purpose_order_hidden_H_wrong_geometry_rejected(self):
        for case in a.CASES:
            r=toy(case);r['prospective_reduction_phases'][0]['purposes']=['constraint']
            with self.assertRaises(ValueError):a.ledger(r,case)
            r=toy(case);r['counts']['global_scalar_reductions_fp32']+=1
            with self.assertRaises(ValueError):a.ledger(r,case)
            r=toy(case);r['fullrow_model_calls'][0]['rows_completed']=3000
            with self.assertRaises(ValueError):a.ledger(r,case)
    def test_checkpoint_replay_and_mutations(self):
        arrays,result,chi=checkpoints();proof=a.checkpoint_replay(arrays,result,chi)
        self.assertEqual(proof['checkpoints_replayed'],1);self.assertFalse(proof['H_products_independently_replayed'])
        for key in ('checkpoint_g32','checkpoint_r_fresh32','checkpoint_q_after','checkpoint_eta32'):
            bad={n:v.copy() for n,v in arrays.items()};bad[key].reshape(-1)[0]=np.float32(1.)
            with self.assertRaises(ValueError):a.checkpoint_replay(bad,result,chi)
        wrong=copy.deepcopy(result);wrong['checkpoints'][0]['online_candidate']=False
        with self.assertRaises(ValueError):a.checkpoint_replay(arrays,wrong,chi)
    def test_sum_geometry_source_association(self):
        v=np.resize(np.asarray([2**25,1.,-2**25,2**-10,5.,-4.],dtype='f4'),105)
        grid=np.asarray([np.float32(np.float32(v[i]+v[i+1])+v[i+2]) for i in range(0,105,3)]).reshape(5,7)
        rows=[]
        for y in range(5):
            total=grid[y,6]
            for x in range(6):total=np.float32(total+grid[y,x])
            rows.append(total)
        total=rows[4]
        for y in range(4):total=np.float32(total+rows[y])
        self.assertEqual(a.sum32(v).view('u4'),total.view('u4'))
        with self.assertRaises(ValueError):a.sum32(v[:-1])
        with self.assertRaises(ValueError):a.sum32(v.astype('f8'))
    def test_endpoint_charge_is_independent_gate(self):
        h=sparse.eye(105,dtype='f8',format='csr');chi=np.linspace(-1,1,105);ref=-a.project(chi)
        self.assertTrue(a.quality(h,chi,ref,ref)['offline_joint_pass'])
        q=ref.copy();q[0]+=2e-6;q[1]-=2e-6
        self.assertFalse(a.quality(h,chi,q,ref)['charge_pass'])
    def test_incomplete_ledger_cannot_qualify(self):
        r=toy('strict_p2');r['steps'][0]['completed']=False
        with self.assertRaises(ValueError):a.ledger(r,'strict_p2')
        r=toy('residual_update');r['counts']['projection32_search']=1
        with self.assertRaises(ValueError):a.ledger(r,'residual_update')
    def test_no_factorization_or_solver_import_in_auditor(self):
        text=(a.HERE/'audit_saved.py').read_text()
        self.assertNotIn('compute_reference(',text);self.assertNotIn('splu(',text);self.assertNotIn('core.iterate(',text)
        self.assertIn("plan['audit_inputs_identity']",text)
        self.assertIn("result.get('error')",text)

if __name__=='__main__':unittest.main(verbosity=2)
