"""Tiny structural/arithmetic/ledger checks, with no trajectory execution."""
import unittest
import numpy as np
from scipy import sparse
import audit_saved as s

class Tests(unittest.TestCase):
    def test_center_only_replay_delta(self):
        a,m,calls,text=s.helpers()
        self.assertIn("audit_check(H,z['chi']",text)
        self.assertIn("center_sum=sum32(z['chi'])",text)
        self.assertIn("bs=np.negative(centered_chi",text)
        self.assertIn("rhs=dict(s=bs,t=bt)",text)
        self.assertEqual(calls,[])
        ledger=m.Ledger(105,4239);ledger.prediction();extra=ledger.result()['extra']
        self.assertEqual((extra['centering_logical_SUM'],extra['centering_divisions'],extra['centering_subtractions']),(1,1,105))
    def test_source_sum_center_bits(self):
        a,m,_,_=s.helpers();v=np.full(105,np.float32(7))
        center=a.div(a.sum32(v),np.float32(105));c=a.sub(v,center)
        self.assertEqual(center,np.float32(7));self.assertTrue(np.all(c.view('u4')==0))
        changed=c.copy();changed[1]=np.float32(1)
        with self.assertRaises(ValueError):a.same(c,changed,'reject changed center')
    def test_separate_products_source_order(self):
        a,_,_,_=s.helpers();h=sparse.eye(105,format='csr',dtype='f4');v=np.arange(105,dtype='f4')
        np.testing.assert_array_equal(a.product(h,v,'naive').view('u4'),v.view('u4'))
        np.testing.assert_array_equal(a.product(h,v,'neumaier').view('u4'),v.view('u4'))
    def test_paired_schedule_no_products_lost(self):
        p=s.load(s.OLD/'batched_ledger_v1/schedule.py',s.SCHEDULE_SHA,'toy_schedule')
        g=[dict(round=0,fresh={},solves={
            's':dict(event=1,updates=2,budget=400,initial_H_elided=True,H=[dict(source_H_call=1),dict(source_H_call=2)]),
            't':dict(event=2,updates=1,budget=400,initial_H_elided=True,H=[dict(source_H_call=3)])})]
        c=[dict(round=0,accepted=True,H=dict(source_H_call=4))]
        x=p.build(g,c,range(1,5));self.assertEqual(x['counts']['useful_H_products'],4);self.assertEqual(x['counts']['true_two_RHS_matrix_traversals'],3)
        g[0]['solves']['t']['H'][0]['source_H_call']=1
        with self.assertRaises(ValueError):p.build(g,c,range(1,5))
    def test_no_candidate_or_solver_import(self):
        source=s.Path(s.__file__).read_text()
        self.assertNotIn('import adapter',source);self.assertNotIn('run_frame(',source);self.assertNotIn('np.linalg.solve',source)

if __name__=='__main__':unittest.main(verbosity=2)
