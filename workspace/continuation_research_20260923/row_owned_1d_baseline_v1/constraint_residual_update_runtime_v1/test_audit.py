"""Synthetic ABI6 terminal tests only; no saved native audit or solver execution."""
import copy
from pathlib import Path
import sys
import unittest
from unittest import mock
sys.dont_write_bytecode=True
import numpy as np
from scipy import sparse
import audit as a


def fixture(reason=1,zero=False,K=1,C=1):
    n=a.N;o=a.OWNERS;F=np.float32
    permutation=np.arange(n,dtype='i8')[::-1].copy()
    chi=np.tile(np.asarray([1,-1],dtype='f4'),n//2)
    if zero:chi.fill(0)
    q=-chi
    if zero:q.fill(0)
    hq=q.copy();v=np.add(hq,chi,dtype=F);r=np.negative(v,dtype=F)
    p=np.ones(n,dtype='f4')
    inverse=np.argsort(permutation)
    original_chi=chi[inverse].astype('f8')
    prefix=dict(csr_values=np.zeros((o,16),dtype='u4'),csr_columns=np.zeros((o,16),dtype='u2'),
        csr_rowptr=np.tile(np.asarray([0,1,2,3],dtype='u4'),(o,1)))
    problem=dict(h64=sparse.eye(n,format='csr',dtype='f8'),chi=original_chi,
        reference=-original_chi,p=permutation,inverse=inverse,chi32_permuted=chi,
        B32_permuted=np.ones(n,dtype='f4'),prefix=prefix)
    capture={k:np.zeros((o,e),dtype=d) for k,(e,d) in a.SPEC.items()}
    capture['pilot_input_bits'][:]=np.concatenate((chi.reshape(o,3),np.ones((o,3),dtype='f4')),axis=1).view('u4')
    if zero:K=0;C=1
    H=K+C;S=15 if zero else 5*K+12*C+5;D=6 if zero else 4*K+6*C+2;Q=2 if zero else 1+K+C
    trigger=8 if zero else (int(K%16==0)| (4 if K==200 else 2))
    status=np.asarray([1,0,101,H,H,K,reason,0,S,C,0 if zero else C-1,K,C,1,1,int(zero),trigger,K,S,D,Q,0,1,6],dtype='u4')
    capture['pilot_status'][:]=status
    capture['operator_lifecycle'][:]=[H,H,H,0]
    capture['run_config'][:]=[H,0]
    ns=np.asarray([1,1,0,5,H,0,1,1,1,3,3,1,0,0,3,1],dtype='u4')
    capture['status'][:]=ns;capture['status'][-1,12:14]=1
    for name,value in [('precheck_result',[H,0,0]),('ready_result',[o,o*H,0]),('done_result',[o,o*H,0])]:
        capture[name][:]=np.asarray(value,dtype='f4').view('u4')
    for name in prefix:capture[name][:]=prefix[name]
    for name in ('pilot_time','time_words'):capture[name][-1]=[1,0,0,100,0,0]
    capture['pilot_vectors'][:]=np.concatenate(tuple(x.reshape(o,3) for x in (q,r,p,v)),axis=1).view('u4')
    capture['pilot_snapshots'][:]=np.concatenate(tuple(x.reshape(o,3) for x in (p,q,hq)),axis=1).view('u4')
    if zero:capture['pilot_snapshots'][:,:3]=a.POISON
    capture['input_bits'][:]=q.reshape(o,3).view('u4');capture['output_bits'][:]=hq.reshape(o,3).view('u4')
    scalar=np.zeros(12,dtype='f4');scalar[0]=0 if zero else F(np.sqrt(F(n)))
    scalar[1]=n;scalar[2]=0 if zero else 1;scalar[6]=0 if zero else n
    if reason in (2,4):scalar[4]=F(2e-6)
    capture['pilot_scalars'][:]=scalar.view('u4')
    return capture,problem


class TerminalTests(unittest.TestCase):
    def test_accepted_identity_endpoint_and_conditional_replay(self):
        c,p=fixture();r=a.audit_terminal(c,p)
        self.assertEqual(r['status'],'PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT')
        self.assertTrue(r['online_and_independent_endpoint_pass'])
        self.assertEqual(r['endpoint']['true_projected_relative_residual'],0)
        self.assertEqual(r['final_Hq_error']['raw_max_abs_error'],0)
        self.assertFalse(r['native_execution_proven']);self.assertFalse(r['full_solver_qualified'])
        self.assertFalse(r['conditional_replay']['division_accuracy_certified'])
        self.assertFalse(r['whole_trajectory_replayed'])

    def test_cap_is_scientific_nonacceptance_even_when_offline_passes(self):
        c,p=fixture(reason=2,K=200,C=13);r=a.audit_terminal(c,p)
        self.assertEqual(r['status'],'AUDITED_ITERATION_CAP_OUTCOME')
        self.assertTrue(r['endpoint']['endpoint_joint_pass']);self.assertTrue(r['cap_is_not_sdk_failure'])
        self.assertFalse(r['online_and_independent_endpoint_pass'])

    def test_cap_requires_cap_and_failed_reported_online_gate(self):
        c,p=fixture(reason=2)
        with self.assertRaisesRegex(ValueError,'Cap reason'):a.audit_terminal(c,p)
        c,p=fixture(reason=2,K=200,C=13);c['pilot_scalars'][:,4]=np.float32(0).view('u4')
        with self.assertRaisesRegex(ValueError,'Reason agrees'):a.audit_terminal(c,p)

    def test_zero_rhs_acceptance_has_no_hp_snapshot(self):
        c,p=fixture(zero=True);r=a.audit_terminal(c,p)
        self.assertEqual(r['status'],'PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT')
        self.assertIsNone(r['endpoint']['true_projected_relative_residual'])
        self.assertTrue(r['endpoint']['endpoint_joint_pass'])
        c['pilot_snapshots'][0,0]=0
        with self.assertRaisesRegex(ValueError,'No Hp snapshot'):a.audit_terminal(c,p)

    def test_zero_rhs_reason4_preserved_as_nonacceptance(self):
        c,p=fixture(reason=4,zero=True);r=a.audit_terminal(c,p)
        self.assertEqual(r['status'],'AUDITED_ZERO_RHS_CHECKPOINT_FAILURE')
        self.assertTrue(r['completed_scientific_nonacceptance'])
        self.assertFalse(r['online_and_independent_endpoint_pass'])

    def test_error_partial_counters_and_poison_never_become_acceptance(self):
        c,p=fixture(reason=3);c['pilot_status'][:,14]=0
        c['pilot_status'][:,4]=1;c['pilot_status'][:,18]=2
        c['pilot_snapshots'].fill(a.POISON);c['pilot_vectors'].fill(a.POISON)
        r=a.audit_terminal(c,p)
        self.assertEqual(r['status'],'AUDITED_REPORTED_ERROR_OUTCOME')
        self.assertFalse(r['endpoint_acceptance_evaluated'])
        c['pilot_status'][0,3]=401
        with self.assertRaisesRegex(ValueError,'Bounded partial'):a.audit_terminal(c,p)

    def test_clean_counter_trigger_protocol_prefix_faults(self):
        c,p=fixture()
        faults=[('pilot_status',0,8,26),('pilot_status',0,19,17),('pilot_status',0,16,1),
            ('operator_lifecycle',2,3,1),('run_config',0,1,1),('status',1,10,4),
            ('done_result',0,0,0),('csr_values',0,1,123),('pilot_input_bits',0,0,0)]
        for key,y,x,value in faults:
            with self.subTest(key=key,x=x):
                bad=copy.deepcopy(c);bad[key][y,x]=value
                with self.assertRaises(ValueError):a.audit_terminal(bad,p)

    def test_required_snapshot_and_alias_faults(self):
        c,p=fixture()
        for j in range(9):
            bad=copy.deepcopy(c);bad['pilot_snapshots'][0,j]=a.POISON
            with self.subTest(snapshot=j),self.assertRaisesRegex(ValueError,'snapshots overwritten'):a.audit_terminal(bad,p)
        for key in ('input_bits','output_bits'):
            bad=copy.deepcopy(c);bad[key][0,0]^=1
            with self.assertRaisesRegex(ValueError,'aliases'):a.audit_terminal(bad,p)

    def test_conditional_mean_and_gradient_faults(self):
        c,p=fixture()
        for key,y,x,value in [('pilot_scalars',0,3,np.float32(1).view('u4')),('pilot_vectors',0,9,np.float32(1).view('u4'))]:
            bad=copy.deepcopy(c);bad[key][y,x]=value
            with self.assertRaises(ValueError):a.audit_terminal(bad,p)

    def test_endpoint_failure_is_reported_not_reclassified_as_protocol_failure(self):
        c,p=fixture();p['reference']=p['reference']+2e-6
        r=a.audit_terminal(c,p)
        self.assertEqual(r['status'],'FAIL_INDEPENDENT_ENDPOINT_GATES')
        self.assertFalse(r['online_and_independent_endpoint_pass'])

    def test_nontrivial_coordinate_mapping_is_required(self):
        c,p=fixture();p['inverse']=np.arange(a.N,dtype='i8')
        r=a.audit_terminal(c,p)
        self.assertEqual(r['status'],'FAIL_INDEPENDENT_ENDPOINT_GATES')
        self.assertGreater(r['endpoint']['true_projected_relative_residual'],1)

    def test_closed_inventory_shapes_finite_and_root_time(self):
        c,p=fixture()
        bad=copy.deepcopy(c);bad['unexpected']=np.array([1])
        with self.assertRaisesRegex(ValueError,'Closed ABI6'):a.audit_terminal(bad,p)
        bad=copy.deepcopy(c);bad['pilot_time']=bad['pilot_time'].astype('u4')
        with self.assertRaisesRegex(ValueError,'shape/type'):a.audit_terminal(bad,p)
        bad=copy.deepcopy(c);bad['pilot_time'][0,0]=1
        with self.assertRaisesRegex(ValueError,'root-only'):a.audit_terminal(bad,p)
        bad=copy.deepcopy(c);bad['pilot_vectors'][0,0]=0x7fc00000
        with self.assertRaisesRegex(ValueError,'finite normal/zero'):a.audit_terminal(bad,p)

    def test_frozen_source_preview_and_no_q55_loading(self):
        source=a.HERE.parent/'constraint_residual_update_native_v1/candidate-v1/source'
        result=a.authenticate_sources(source)
        self.assertFalse(result['compiled_bytes_verified'])
        self.assertEqual(set(result['files']),set(a.SOURCE_PINS))
        text=Path(a.__file__).read_text();body=text.split('def load_problem():',1)[1].split('\ndef normalize(',1)[0]
        self.assertNotIn("['vectors']",body);self.assertNotIn('q55',body)

    def test_actual_cold_input_helper_interface_only(self):
        problem=a.load_problem()
        self.assertEqual(problem['h64'].shape,(3000,3000))
        self.assertEqual(problem['h64'].nnz,1259670)
        self.assertFalse(problem['cpu_trace_loaded'])
        self.assertEqual(set(problem['source_identities']),{'h32','chi','permutation','reference','reference_audit'})
        self.assertEqual(problem['chi32_permuted'].dtype,np.dtype('f4'))
        self.assertTrue(np.all(problem['B32_permuted']>0))

    def test_reduction_same_collective_bytes_and_explicit_40x25_order(self):
        _,_,red=a.helpers()
        self.assertEqual((red.WIDTH,red.HEIGHT),(40,25))
        for name in ('third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl'):
            self.assertEqual(red.SOURCE_PINS[name],a.SOURCE_PINS[name])
        values=np.zeros((25,40),dtype='f4')
        values[0,[39,0,1]]=[2**25,-2**25,1]
        values[24,39]=2**25;values[1,39]=-2**25
        rows=[]
        for y in range(25):
            s=values[y,39]
            for x in range(39):s=np.add(s,values[y,x],dtype=np.float32)
            rows.append(s)
        s=rows[-1]
        for y in range(24):s=np.add(s,rows[y],dtype=np.float32)
        self.assertEqual(red.native_reduce(values.reshape(1000)).view('u4'),s.view('u4'))
        self.assertEqual(s,0)


if __name__=='__main__':unittest.main(verbosity=2)
