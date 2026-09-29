"""Tiny constrained quadratic, ownership and failure-preservation tests only."""
from pathlib import Path
import argparse,io,json,math,unittest
import numpy as np
from scipy import sparse
import solver_core as s
from placement import place,traffic,edge_phase
from screen import BudgetLedger

def toy(n=12):
    # Deterministic small SPD matrix; tests may use dense12x12 references.
    rng=np.random.default_rng(104);v=rng.standard_normal((n,n))
    h=v.T@v+np.diag(np.linspace(.1,2,n))
    chi=np.linspace(-1,2,n)**2-np.linspace(0,1,n)
    kkt=np.block([[h,np.ones((n,1))],[np.ones((1,n)),np.zeros((1,1))]])
    q=np.linalg.solve(kkt,np.r_[-chi,0.])[:n]
    return sparse.csr_matrix(h),chi.astype(np.float64),q,np.arange(n).reshape(-1,3)

class Tests(unittest.TestCase):
    def test_common_cholesky_action_matches_dense_inverse(self):
        h,chi,q,g=toy();g=g[[2,0,3,1]][:,::-1]
        base=s.CholeskyBlocks(h,g);x=np.sin(np.arange(12.))
        expected=np.empty(12)
        for group in g:expected[group]=np.linalg.solve(h[group][:,group].toarray(),x[group])
        np.testing.assert_allclose(base.apply(x),expected,rtol=3e-15,atol=3e-15)
        self.assertFalse(base.info['global_spd_certificate'])
    def test_block_factor_rejects_indefinite_principal_block(self):
        h,chi,q,g=toy();bad=h.toarray();bad[:2,:2]=[[1.,2.],[2.,1.]]
        with self.assertRaises(ValueError):s.CholeskyBlocks(sparse.csr_matrix(bad),g)
    def test_projected_solver_joint_gates_and_dense_kkt(self):
        h,chi,qref,g=toy()
        for jacobi in (False,True):
            records={}
            def save(name,arrays,rec):records[name]=(dict((k,v.copy()) for k,v in arrays.items()),rec)
            q,result,trace=s.observe(h,chi,qref,s.CholeskyBlocks(h,g,jacobi),checkpoint=save)
            self.assertEqual(result['status'],'PASS_TIGHT_JOINT_GATE')
            self.assertLessEqual(np.max(np.abs(q-qref)),1e-8)
            self.assertLessEqual(abs(math.fsum(q)),1e-10)
            steps=result['counts']['completed_updates'];counts=result['counts']
            self.assertEqual(counts['H_krylov'],steps);self.assertEqual(counts['H_certificate'],steps)
            self.assertEqual(counts['H_total'],2*steps)
            self.assertEqual(counts['sum_initial_projection'],1)
            self.assertEqual(counts['sum_certificate_projection'],steps)
            self.assertEqual(counts['sum_operator_projection'],steps)
            self.assertEqual(counts['logical_scalar_reductions'],sum(counts[k] for k in s.REDUCTIONS))
            self.assertEqual(counts['B_setup_actions'],1)
            for key in ('q_reprojections','r_reprojections','p_reprojections','residual_replacements'):self.assertEqual(counts[key],0)
            self.assertLessEqual(result['milestones']['primary']['iteration'],result['milestones']['sensitivity']['iteration'])
            self.assertEqual(len(records),steps+1)
            before=records['initial'][0]['q']
            for step in range(1,steps+1):
                a,r=records[f'attempt-{step:04d}']
                np.testing.assert_array_equal(a['q_before'],before)
                np.testing.assert_array_equal(a['Hp'],h@a['p'])
                np.testing.assert_array_equal(a['q_after'],a['q_before']+r['alpha']*a['p'])
                raw=h@a['q_after']+chi;residual=raw-math.fsum(raw)/12
                np.testing.assert_array_equal(a['true_gradient'],raw)
                np.testing.assert_array_equal(a['true_stationarity'],residual)
                self.assertEqual(r['metrics']['charge_error_max'],float(np.max(np.abs(a['q_after']-qref))))
                before=a['q_after']
    def test_reference_charge_gate_is_required(self):
        self.assertFalse(s.satisfied(dict(true_eta=0.,charge_error_max=1e-3,neutrality_abs=0.),1e-6,1e-6))
        self.assertFalse(s.satisfied(dict(true_eta=0.,charge_error_max=0.,neutrality_abs=2e-10),1e-6,1e-6))
    def test_zero_projected_rhs_has_no_H_application(self):
        h,chi,q,g=toy();chi=np.ones(12);q=np.zeros(12)
        answer,result,trace=s.observe(h,chi,q,s.CholeskyBlocks(h,g))
        self.assertEqual(result['status'],'PASS_TIGHT_JOINT_GATE');self.assertEqual(result['counts']['H_total'],0)
    def test_single_cap_saves_completed_iterate(self):
        h,chi,q,g=toy();records=[]
        answer,result,trace=s.observe(h,chi,q,s.CholeskyBlocks(h,g),maxiter=1,checkpoint=lambda n,a,r:records.append((n,a,r)))
        self.assertEqual(result['status'],'CAP_WITHOUT_TIGHT_GATE');self.assertEqual(result['counts']['completed_updates'],1)
        self.assertEqual(len(records),2);np.testing.assert_array_equal(records[-1][1]['q_after'],answer)
        self.assertNotIn('beta',records[-1][2])
    def test_bound_and_writer_failure_do_not_retry(self):
        h,chi,q,g=toy();calls=[];guards=[]
        def guard():
            guards.append(1)
            if len(guards)>1:raise TimeoutError('fixed test bound')
        answer,result,trace=s.observe(h,chi,q,s.CholeskyBlocks(h,g),guard=guard,checkpoint=lambda n,a,r:calls.append(n))
        self.assertEqual(result['status'],'RESOURCE_OR_TIME_BOUND');self.assertEqual(result['counts']['H_total'],0)
        self.assertEqual(calls,['initial','attempt-0001'])
        calls=[]
        def fail(name,a,r):calls.append(name);raise OSError('synthetic writer failure')
        answer,result,trace=s.observe(h,chi,q,s.CholeskyBlocks(h,g),checkpoint=fail)
        self.assertEqual(result['status'],'BREAKDOWN_OR_ERROR');self.assertEqual(calls,['initial'])
    def test_global_negative_curvature_preserved(self):
        # Positive1x1 Jacobi, globally indefinite H: observed curvature must gate.
        n=6;h=np.ones((n,n))*2;np.fill_diagonal(h,1.)
        chi=np.arange(n,dtype=np.float64);ref=np.zeros(n);groups=np.arange(n).reshape(-1,3);records={}
        answer,result,trace=s.observe(sparse.csr_matrix(h),chi,ref,s.CholeskyBlocks(sparse.csr_matrix(h),groups,True),
            checkpoint=lambda name,a,r:records.update({name:(a,r)}))
        self.assertEqual(result['status'],'BREAKDOWN_OR_ERROR');self.assertEqual(result['counts']['H_krylov'],1)
        self.assertEqual(result['counts']['completed_updates'],0);self.assertIn('Hp',records['attempt-0001'][0])
    def test_invalid_memberships_rejected(self):
        for groups in (np.zeros((4,3),dtype=int),np.arange(12.).reshape(4,3),np.arange(12).reshape(3,4)):
            with self.assertRaises(ValueError):s.canonical_groups(groups,12)
    def test_common_placement_ignores_labels_and_internal_order(self):
        positions=np.array([[i%4+.1,i//4+.2,.5] for i in range(12)],dtype=np.float64)
        groups=np.arange(12).reshape(4,3);cell=np.eye(3)*4;origin=np.zeros(3)
        one,meta=place(groups,positions,cell,origin,2,2)
        two,_=place(groups[[3,1,0,2]][:,::-1],positions,cell,origin,2,2)
        np.testing.assert_array_equal(one,two)
        self.assertTrue(np.all(one[:,1:]>one[:,:-1]))
    def test_periodic_centroid_and_tie_break(self):
        positions=np.array([[.1,0,0],[3.9,0,0],[0.,0,0],[1.,0,0],[1.,0,0],[1.,0,0]],dtype=np.float64)
        groups=np.array([[5,3,4],[2,0,1]])
        g,m=place(groups,positions,np.eye(3)*4,np.zeros(3),2,1)
        np.testing.assert_array_equal(g[0],[0,1,2]);self.assertTrue(min(m['centroid'][0,0],4-m['centroid'][0,0])<1e-14)
    def test_traffic_against_dense_set_reference(self):
        n=12;dense=np.eye(n)
        edges=[(0,3),(1,3),(2,4),(0,9),(1,10),(2,11),(3,6),(4,7),(5,8),(6,9),(7,10),(8,11),(0,6),(1,7),(2,8),(0,1),(3,4),(6,7),(9,10)]
        for i,j in edges:dense[i,j]=dense[j,i]=.125
        groups=np.arange(n).reshape(4,3);report,a=traffic(sparse.csr_matrix(dense),groups,2,2)
        halos=[];hops=0;local=0
        for owner,rows in enumerate(groups):
            halo=set()
            for row in rows:
                for col in range(n):
                    if dense[row,col]:
                        if col in rows:local+=1
                        else:halo.add(col)
            halos.append(halo)
            for col in halo:
                other=col//3;hops+=abs(other%2-owner%2)+abs(other//2-owner//2)
        self.assertEqual(report['summary']['aggregate_unique_halo'],sum(map(len,halos)))
        self.assertEqual(report['summary']['local_nnz'],local)
        self.assertEqual(report['summary']['unicast_scalar_word_hops'],hops)
        self.assertEqual(report['summary']['maximum_halo_inputs'],max(map(len,halos)))
        self.assertIsNone(report['summary']['full_resident_bytes']);self.assertIsNone(report['summary']['device_fit'])
    def test_bitcut_phase_roles_are_disjoint(self):
        for phase in range(20):
            source=set();sink=set()
            for i in range(17):
                for j in range(17):
                    if i!=j and edge_phase(i,j)==phase:source.add(i);sink.add(j)
            self.assertFalse(source&sink)
    def test_shared_budget_includes_partition_and_rejects_reuse(self):
        ledger=BudgetLedger(730.)
        self.assertEqual(ledger.allowance(),120.)
        ledger.record('jacobi',100.)
        self.assertEqual(ledger.allowance(),70.)
        with self.assertRaises(ValueError):ledger.record('jacobi',1.)
        ledger.record('identity_r3',70.)
        self.assertEqual(ledger.allowance(),0.)
        self.assertEqual(ledger.json()['shared_limit_seconds'],900)
        for invalid in (-1.,900.,float('nan'),True):
            with self.assertRaises(ValueError):BudgetLedger(invalid)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir()
    files=[Path(__file__).with_name(name) for name in ('test_core.py','solver_core.py','placement.py','inputs.py','screen.py')]
    before={p.name:s.sha(p) for p in files};stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    assert before=={p.name:s.sha(p) for p in files}
    with (args.output/'tests.txt').open('x') as f:f.write(stream.getvalue())
    s.write_json(args.output/'result.json',dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),source_hashes=before,
        actual_source_trajectories=0,actual_metis_calls=0,maximum_test_matrix_rows=12))
    print(stream.getvalue());raise SystemExit(0 if result.wasSuccessful() else 1)
