"""Only tiny synthetic arithmetic and fake custody; no saved source arrays."""
import ast
import copy
import hashlib
from pathlib import Path
import sys
import unittest
import numpy as np
from scipy import sparse

import binary32_oracle as scalar
from independent_association import kahan_rows
from audit_trace import audit_trace, Ledger, true_quality
from trace_contract import trace_inventory, prefix_check
import audit_saved

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import core
from kahan_model import KahanRows
F=np.float32


def scalar_kahan(H,q):
    bits=q.view(np.uint32);values=H.data.view(np.uint32)
    answer=[]
    for row in range(H.shape[0]):
        total=correction=0
        for k in range(H.indptr[row],H.indptr[row+1]):
            product=scalar.mul_bits(int(values[k]),int(bits[H.indices[k]]))
            adjusted=scalar.sub_bits(product,correction)
            updated=scalar.add_bits(total,adjusted)
            correction=scalar.sub_bits(scalar.sub_bits(updated,total),adjusted)
            total=updated
        answer.append(total)
    return np.array(answer,dtype=np.uint32).view(F)


def toy(arm='kahan_hq',n=12,cap=3,zero=False):
    H=sparse.diags(np.linspace(2,70,n,dtype=F),format='csr')
    chi=np.full(n,2,dtype=F) if zero else np.sin(np.arange(n,dtype=F)).astype(F)
    B=np.ones(n,dtype=F)
    _,stop,state=core.iterate(H,chi,B,B.copy(),arm,maxiter=cap)
    record=dict(status=stop['status'],steps=copy.deepcopy(state['steps']),
        checkpoints=copy.deepcopy(state['checkpoints']),
        preconditioner_events=copy.deepcopy(state['preconditioners']),counts=dict(state['counts']))
    return H,chi,B,core.arrays(state),record,state


class Tests(unittest.TestCase):
    def test_kahan_against_integer_binary32_oracle(self):
        rows=[[2**24,1,1,-2**24], [1,2**-20,-1,2**-22], [0.,-0.], [], [-2**24,1,2**24]]
        ptr=[0];data=[];col=[]
        for row in rows:
            data.extend(row);col.extend(range(len(row)));ptr.append(len(data))
        H=sparse.csr_matrix((np.array(data,dtype=F),np.array(col),np.array(ptr)),shape=(5,5))
        q=np.array([1,1,-1,1,-0.],dtype=F)
        expected=scalar_kahan(H,q)
        self.assertTrue(np.array_equal(kahan_rows(H,q).view('u4'),expected.view('u4')))
        self.assertTrue(np.array_equal(KahanRows(H)(q).view('u4'),expected.view('u4')))
        for _ in range(2):
            self.assertTrue(np.array_equal(kahan_rows(H,q).view('u4'),expected.view('u4')))

    def test_association_contract_and_cancellation(self):
        H=sparse.csr_matrix(np.array([[2**24,1,1,-2**24],[0,0,0,0],[0,0,2,0],[0,0,0,3]],dtype=F))
        q=np.ones(4,dtype=F)
        self.assertEqual(float(kahan_rows(H,q)[0]),2.)
        self.assertEqual(float((H@q)[0]),0.)
        for bad in (q.astype(np.float64),np.ones(3,dtype=F)):
            with self.assertRaises(AssertionError):kahan_rows(H,bad)
        bad=q.copy();bad[0]=np.inf
        with self.assertRaises(AssertionError):kahan_rows(H,bad)

    def audit_toy(self,case,cap):
        H,chi,B,a,r,state=case
        trace_inventory(a,r,len(chi),'kahan_hq')
        # Analytic constrained diagonal solution; no factorization/solve.
        d=H.diagonal().astype(np.float64); c=chi.astype(np.float64)
        qref=(-c+np.sum(c/d)/np.sum(1/d))/d
        return audit_trace(H,chi,B,B.copy(),'kahan_hq',a,r,maxiter=cap,qref=qref)

    def test_complete_cap_trace_and_all_counters(self):
        case=toy();result=self.audit_toy(case,3)
        self.assertEqual((result['updates'],result['checkpoints']),(3,1))
        self.assertEqual(result['audit_kahan_H_equivalents'],1)
        self.assertEqual(result['audit_only_H_applications'],5)
        self.assertEqual(result['counts']['kahan_products_checkpoint'],1)
        self.assertEqual(result['counts']['kahan_add_sub_operations_checkpoint'],4*case[0].nnz)
        self.assertNotIn('csr_products_checkpoint',result['counts'])
        self.assertIn('joint_pass',result['endpoint_quality'])

    def test_zero_rhs_first_stop_and_restarts(self):
        zero=self.audit_toy(toy(zero=True),3)
        self.assertEqual((zero['updates'],zero['first_online_step']),(0,0))
        case=toy(n=64,cap=17)
        result=self.audit_toy(case,17)
        self.assertEqual((result['updates'],result['checkpoints'],result['restarts']),(17,2,1))

    def test_trace_counter_decision_and_dtype_corruptions_rejected(self):
        original=toy()
        changes=[lambda a,r:a['checkpoint_Hq32'].__setitem__((0,0),F(123)),
                 lambda a,r:a['step_Hp'].__setitem__((0,0),F(123)),
                 lambda a,r:r['counts'].__setitem__('kahan_add_sub_operations_checkpoint',0),
                 lambda a,r:r['checkpoints'][0].__setitem__('online_candidate',True),
                 lambda a,r:a.__setitem__('ordinary_beta_step',a['ordinary_beta_step'].astype(np.int32))]
        for change in changes:
            H,chi,B,a,r,state=original;a=copy.deepcopy(a);r=copy.deepcopy(r);change(a,r)
            with self.assertRaises(AssertionError):self.audit_toy((H,chi,B,a,r,state),3)

    def test_prior_csr_prefix_and_model_setup(self):
        now=toy();old=toy('csr')
        prefix=prefix_check(now[3],now[4],old[3],old[4])
        self.assertEqual(prefix['completed_update_prefix'],3)
        stats=now[5]['op'].kahan.stats
        self.assertEqual(audit_saved.model_setup(stats,now[0]),stats)
        bad=dict(stats,add_sub_operations_per_call=0)
        with self.assertRaises(ValueError):audit_saved.model_setup(bad,now[0])

    def test_scientific_failure_is_not_audit_failure(self):
        for source,joint,expected in [('ONLINE_CANDIDATE_RETURNED',True,'TRUE_ONLINE_ACCEPTANCE'),
             ('ONLINE_CANDIDATE_RETURNED',False,'FALSE_ONLINE_ACCEPTANCE'),
             ('ITERATION_CAP',False,'ITERATION_CAP')]:
            result=audit_saved.disposition(source,{'endpoint_quality':{'joint_pass':joint}})
            self.assertEqual(result['scientific_outcome'],expected)
        with self.assertRaises(ValueError):audit_saved.disposition('UNKNOWN',{})

    def test_helpers_have_no_solver_import_and_primitive_functions_unchanged(self):
        root=Path(__file__).parent
        for name in ('audit_trace.py','independent_association.py','audit_saved.py'):
            text=(root/name).read_text()
            self.assertNotIn('import core',text)
            self.assertNotIn('core.iterate(',text)
        old=ROOT.parents[1]/'continuation_research_20260910/r1_1000_policy_v1/review/audit_trace.py'
        def functions(path):return {n.name:ast.dump(n) for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef)}
        before=functions(old);after=functions(root/'audit_trace.py')
        for name in set(before)-{'audit_trace'}:self.assertEqual(before[name],after[name],name)
        old_oracle=ROOT.parents[1]/'continuation_research_20260910/native192_compensated_v1/review/neumaier_oracle.py'
        self.assertEqual(hashlib.sha256(old_oracle.read_bytes()).hexdigest(),
                         '9ff00ce1a579dd4d09ebfd26f9091499b21e527e83f3f6b4d65f4b1615f86574')
        # apply_patch copied the source with one additional terminal newline;
        # compare normalized terminal whitespace, retaining the original pin.
        self.assertEqual((root/'binary32_oracle.py').read_bytes().rstrip(),old_oracle.read_bytes().rstrip())


if __name__=='__main__':unittest.main()
