"""Hand-constructed tiny saved traces; no candidate import or source data."""
import copy
import unittest
import numpy as np
from scipy import sparse
import audit as a

F=np.float32

def correction_fixture():
    H=sparse.eye(2,format='csr',dtype=F);chi=np.asarray([1,-1],F);q=np.asarray([-1,1],F)
    z=dict(chi=chi,B=np.ones(2,F),w=np.ones(2,F));r0=-chi
    den=np.sqrt(F(2),dtype=F);zero=F(0);g=np.zeros(2,F);fresh=-g
    ledger=a.trace.Ledger(H,'kahan_hq');ledger.setup();ledger.inc('initial_paid_checkpoints');before=dict(ledger.c)
    ledger.checkpoint(den,F(2));after=dict(ledger.c)
    cp=dict(step=0,reasons=['INITIAL_PAID_CHECKPOINT'],recursive_eta=None,eta_online=0.,charge_sum_online=0.,
        charge_l1_online=2.,xi_online=0.,online_candidate=True,counts_before=before,counts_after_online=after,restart=False,
        initial_r_before_semantics='negative two-pass projected chi, used only for denominator setup')
    arrays=dict(initial_r=fresh[None,:],initial_projected_rhs=r0[None,:],initial_q_input=q[None,:],
        last_q=q.copy(),denominator=np.asarray(den),d=np.asarray(F(2)))
    for name,v in dict(q_before=q,r_before=r0,q_after=q,Hq32=q,g32=g,r_fresh32=fresh).items():arrays['checkpoint_'+name]=v[None,:]
    for name,v in dict(eta32=zero,charge_sum32=zero,charge_l1_32=F(2),xi32=zero).items():arrays['checkpoint_'+name]=np.asarray([v],F)
    record=dict(status='ONLINE_CANDIDATE_RETURNED',arm='kahan_hq',steps=[],checkpoints=[cp],preconditioner_events=[],counts=after,
        stop=dict(status='ONLINE_CANDIDATE_RETURNED',reason='INITIAL_FP32_ONLINE_GATE'),
        initialization_counts={k:v-before.get(k,0) for k,v in after.items() if v-before.get(k,0)},initialization_counts_scope=a.SCOPE,
        array_inventory={k:dict(shape=list(v.shape),dtype=str(v.dtype)) for k,v in arrays.items()},
        endpoint_online={k:cp[k] for k in ('eta_online','charge_sum_online','charge_l1_online','xi_online')},
        checkpoint_model_setup=dict(coefficient_products_per_call=2,add_sub_operations_per_call=8,
            accumulation_order='canonical CSR row order; zero initial sum and correction',
            persistent_numpy_bytes=2*(np.dtype(np.intp).itemsize+H.indices.dtype.itemsize+4),accumulator_bytes_per_call=16,
            maximum_active_rows=2,maximum_row_entries=1,
            memory_note='CPU model only; array bytes exclude Python objects and transient gather/ufunc arrays; not a per-PE footprint'))
    return H,z,q,arrays,record,q.astype(np.float64)

def one_update_fixture():
    """Analytic H=I neutral solve from zero, one update alpha=1, no beta."""
    H,z,truth,_,base,qref=correction_fixture();zero=np.zeros(2,F);r=truth.copy();den=np.sqrt(F(2),dtype=F)
    ledger=a.trace.Ledger(H,'kahan_hq');ledger.setup();ledger.inc('initial_paid_checkpoints');before0=dict(ledger.c)
    ledger.checkpoint(den,F(0));after0=dict(ledger.c);ledger.prec();ledger.step();before1=dict(ledger.c)
    ledger.checkpoint(den,F(2));after1=dict(ledger.c)
    initial=dict(step=0,reasons=['INITIAL_PAID_CHECKPOINT'],recursive_eta=None,eta_online=1.,charge_sum_online=0.,
        charge_l1_online=0.,xi_online=0.,online_candidate=False,counts_before=before0,counts_after_online=after0,restart=False,
        initial_r_before_semantics='negative two-pass projected chi, used only for denominator setup')
    final=dict(step=1,reasons=['RECURSIVE_CANDIDATE'],recursive_eta=0.,eta_online=0.,charge_sum_online=0.,
        charge_l1_online=2.,xi_online=0.,online_candidate=True,counts_before=before1,counts_after_online=after1,restart=False)
    arrays=dict(initial_q_input=zero[None,:],initial_projected_rhs=r[None,:],initial_r=r[None,:],
        last_q=truth.copy(),denominator=np.asarray(den),d=np.asarray(F(2)),
        prec_r=r[None,:],prec_y=r[None,:],prec_z=r[None,:],prec_rho=np.asarray([2],F))
    for key,v in dict(q_before=zero,r_before=r,p_candidate=r,p=r,Hp=r,PHp=r,q_after=truth,r_after=zero).items():arrays['step_'+key]=v[None,:]
    for key,v in dict(rho=2,pHp=2,pPHp=2,alpha=1,recursive_eta=0).items():arrays['step_'+key]=np.asarray([v],F)
    for key,v in dict(q_before=[zero,truth],r_before=[r,zero],q_after=[zero,truth],Hq32=[zero,truth],
                      g32=[z['chi'],zero],r_fresh32=[r,-zero]).items():arrays['checkpoint_'+key]=np.asarray(v,F)
    for key,v in dict(eta32=[1,0],charge_sum32=[0,0],charge_l1_32=[0,2],xi32=[0,0]).items():arrays['checkpoint_'+key]=np.asarray(v,F)
    base.update(stop=dict(status='ONLINE_CANDIDATE_RETURNED',reason='FP32_ONLINE_GATE'),
        steps=[dict(step=1,completed=True,transition='RETURN_ONLINE_CANDIDATE')],checkpoints=[initial,final],
        preconditioner_events=[dict(origin='INITIAL',step=0,trace_index=0)],counts=after1,
        initialization_counts={k:v-before0.get(k,0) for k,v in after0.items() if v-before0.get(k,0)},
        array_inventory={k:dict(shape=list(v.shape),dtype=str(v.dtype)) for k,v in arrays.items()})
    return H,z,zero,arrays,base,qref

class Tests(unittest.TestCase):
    def test_raw_seed_formula_and_corruptions(self):
        s=np.asarray([1,2,3],F);t=np.asarray([-1,-2,-3],F)
        seed=dict(qraw=np.zeros(3,F),u=np.asarray(F(-1)),sum_s=np.asarray(F(6)),sum_t=np.asarray(F(-6)))
        np.testing.assert_array_equal(a.audit_seed(s,t,seed),np.zeros(3,F))
        for field in seed:
            changed=copy.deepcopy(seed);changed[field].view(np.uint32).flat[0]^=1
            with self.subTest(field=field),self.assertRaises((AssertionError,ValueError)):a.audit_seed(s,t,changed)

    def test_zero_update_correction_still_paid(self):
        out=a.correction_check(*correction_fixture())
        self.assertEqual(out['updates'],0);self.assertEqual(out['checkpoints'],1)
        self.assertEqual(out['audit_only_H_applications'],2)
        self.assertTrue(out['endpoint_quality']['joint_pass'])
        self.assertEqual(out['counts']['initial_paid_checkpoints'],1)

    def test_nonzero_correction_trace(self):
        out=a.correction_check(*one_update_fixture())
        self.assertEqual(out['updates'],1);self.assertEqual(out['checkpoints'],2)
        self.assertEqual(out['audit_only_H_applications'],5)
        self.assertFalse(out['initial_checkpoint_accepted']);self.assertTrue(out['endpoint_quality']['joint_pass'])
        args=list(one_update_fixture());args[3]['step_Hp'][0,0]=F(0)
        with self.assertRaises((AssertionError,ValueError)):a.correction_check(*args)

    def test_handoff_and_duplicate_check_counter_rejected(self):
        args=list(correction_fixture());args[2]=args[2].copy();args[2][0]+=F(.125)
        with self.assertRaises((AssertionError,ValueError)):a.correction_check(*args)
        args=list(correction_fixture());args[4]['counts']['H32_checkpoint']+=1
        with self.assertRaises((AssertionError,ValueError)):a.correction_check(*args)
        args=list(correction_fixture());args[3]['initial_q_input']=args[3]['initial_q_input'].astype(np.float64)
        with self.assertRaises((AssertionError,ValueError)):a.correction_check(*args)

    def test_checkpoint_metadata_and_partial_rejected(self):
        for field in ('endpoint_online','initialization_counts','initialization_counts_scope','status'):
            args=list(correction_fixture())
            if field=='endpoint_online':args[4][field]['eta_online']=1.
            elif field=='initialization_counts':args[4][field]['H32_checkpoint']=0
            elif field=='status':args[4][field]='ITERATION_CAP'
            else:args[4][field]='free setup'
            with self.subTest(field=field),self.assertRaises((AssertionError,ValueError)):a.correction_check(*args)

    def test_fully_paid_aggregate_no_standalone_check(self):
        frame=dict(step=997,auxiliary={'s':dict(counts={'source_returned_matvecs':2}),
            't':dict(counts={'source_returned_matvecs':3})},correction=dict(counts={'H32_checkpoint':1,'H32_krylov':2}),
            extra_counts=a.expected_extra(3,997))
        group=a.aggregate([frame])['all']
        self.assertEqual(group['auxiliary']['source_returned_matvecs'],5)
        self.assertEqual(group['correction']['H32_checkpoint'],1)
        self.assertNotIn('check',group)
        self.assertNotIn('history_persistent_bytes',group['extra'])
        self.assertEqual(group['extra']['seed_to_core_copy_elements'],3)
        omitted=a.expected_extra(3,997);del omitted['seed_to_core_copy_elements']
        with self.assertRaises(ValueError):a.source.counters(omitted,a.expected_extra(3,997),'Missing seed copy')

if __name__=='__main__':unittest.main()
