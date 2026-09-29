"""Synthetic 6x6 controls for the independent auditor; no source workload calls."""
from pathlib import Path
import argparse,copy,importlib.util,io,json,sys,unittest
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import solver_core as core
spec=importlib.util.spec_from_file_location('saved_auditor',HERE/'audit_actual_saved.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)

def dump(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
def npz(path,value):
    with path.open('xb') as f:np.savez_compressed(f,**value)

class Tests(unittest.TestCase):
    def fixture(self,jacobi=False,mutate=None):
        root=OUT/self._testMethodName;root.mkdir();(root/'trace').mkdir();rng=np.random.default_rng(13)
        m=rng.standard_normal((6,6));dense=m.T@m+np.diag(np.arange(1,7));h=sparse.csr_matrix(dense)
        chi=np.array([1.,4.,2.,8.,3.,9.]);groups=np.array([[0,2,4],[1,3,5]])
        ref=np.linalg.solve(np.block([[dense,np.ones((6,1))],[np.ones((1,6)),np.zeros((1,1))]]),np.r_[-chi,0.])[:6]
        base=core.CholeskyBlocks(h,groups,jacobi);items=[]
        def save(name,arrays,record):
            aa={k:v.copy() for k,v in arrays.items()};rr=copy.deepcopy(record)
            if mutate and name=='attempt-0001':mutate(aa,rr)
            p=root/'trace'/(name+'.npz');j=root/'trace'/(name+'.json');npz(p,aa);dump(j,dict(rr,arrays_sha256=a.sha(p)))
            items.append(dict(name=name,npz='trace/'+p.name,json='trace/'+j.name,npz_sha256=a.sha(p),json_sha256=a.sha(j)))
        q,result,_=core.observe(h,chi,ref,base,checkpoint=save)
        factors=dict(groups=base.groups,diagonal=base.diagonal)
        if not jacobi:factors['cholesky_lower']=base.lower
        npz(root/'preconditioner.npz',factors);npz(root/'endpoint.npz',dict(q=q,q_error=q-ref))
        result.update(checkpoints=items,preconditioner_sha256=a.sha(root/'preconditioner.npz'),endpoint_sha256=a.sha(root/'endpoint.npz'),extra_reference_H_in_case=0)
        return root,h,chi,ref,groups,'jacobi' if jacobi else 'identity_r3',result
    def test_block_saved_trace_passes(self):
        r=a.audit_trace(*self.fixture());self.assertEqual(r['status'],'PASS_TIGHT_JOINT_GATE');self.assertEqual(r['counts']['H_total'],2*r['updates'])
    def test_diagonal_saved_trace_passes(self):self.assertEqual(a.audit_trace(*self.fixture(True))['status'],'PASS_TIGHT_JOINT_GATE')
    def test_corrupt_gradient_rejected_even_with_refreshed_hashes(self):
        def change(x,r):x['true_gradient'][0]+=1e-4
        with self.assertRaisesRegex(ValueError,'True source gradient'):a.audit_trace(*self.fixture(mutate=change))
    def test_corrupt_charge_metric_rejected(self):
        def change(x,r):r['metrics']['charge_error_max']=0.
        with self.assertRaisesRegex(ValueError,'Certificate charge'):a.audit_trace(*self.fixture(mutate=change))
    def test_missing_certificate_H_count_rejected(self):
        def change(x,r):r['counts']['H_certificate']-=1
        with self.assertRaisesRegex(ValueError,'count ledger'):a.audit_trace(*self.fixture(mutate=change))
    def test_false_first_milestone_rejected(self):
        data=self.fixture();data[-1]['milestones']['primary']['iteration']=1
        with self.assertRaisesRegex(ValueError,'First joint'):a.audit_trace(*data)
    def test_ownership_and_scalar_traffic(self):
        g=np.array([[0,1,2],[3,4,5]]);h=sparse.csr_matrix(np.eye(6)+.1*np.ones((6,6)))
        pos=np.array([[.1,0,0],[3.9,0,0],[0.,0,0],[1.,0,0],[1.,0,0],[1.,0,0]])
        placed,geo=a.independent_place(g[::-1,::-1],pos,np.eye(3)*4,np.zeros(3),2,1)
        np.testing.assert_array_equal(placed,g)
        rows,raw=a.independent_traffic(h,g,2,1)
        self.assertEqual(sum(r['halo_inputs'] for r in rows),6);self.assertEqual(sum(r['local_nnz'] for r in rows),18)
        self.assertEqual(sum(r['unicast_scalar_word_hops'] for r in rows),6);self.assertEqual(int(raw['phase_send_packets'].sum()),2)
    def test_joint_gate_requires_all_metrics(self):
        self.assertFalse(a.gates(dict(true_eta=1e-9,charge_error_max=2e-6,neutrality_abs=0),1e-6))
        self.assertFalse(a.gates(dict(true_eta=1e-9,charge_error_max=0,neutrality_abs=2e-10),1e-6))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();OUT=args.output;OUT.mkdir()
    log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    report=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,errors=len(result.errors),failures=len(result.failures),audit_sha256=a.sha(HERE/'audit_actual_saved.py'),source_trajectories=0,metis_calls=0,maximum_toy_rows=6)
    dump(OUT/'result.json',report)
    with (OUT/'tests.txt').open('x') as f:f.write(log.getvalue())
    print(log.getvalue());print(json.dumps(report,indent=2));raise SystemExit(0 if result.wasSuccessful() else 2)
