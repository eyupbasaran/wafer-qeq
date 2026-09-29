"""Tiny synthetic checks only; no frame-997 inputs or solver invocation."""
import ast
import unittest
from pathlib import Path
import numpy as np
import screen as s
import audit

class Tests(unittest.TestCase):
    def test_late_failure_overrides_numerical_status(self):
        for initial in ('ONLINE_CANDIDATE_RETURNED','ITERATION_CAP','FAIL_HOST_SCREEN'):
            result=dict(status=initial)
            s.record_failure(result,TimeoutError('late guard'))
            self.assertEqual(result['status'],'FAIL_HOST_SCREEN')
            self.assertIn('late guard',result['error'])
            with self.assertRaisesRegex(ValueError,'No candidate exception'):
                audit.ledger(result)
        tree=ast.parse((Path(__file__).parent/'screen.py').read_text())
        run=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run')
        handlers=[n for n in ast.walk(run) if isinstance(n,ast.ExceptHandler)]
        self.assertEqual(len(handlers),1)
        call=handlers[0].body[0].value
        self.assertIsInstance(call,ast.Call)
        self.assertEqual(call.func.id,'record_failure')
    def test_error_cannot_coexist_with_accepted_ledger(self):
        with self.assertRaisesRegex(ValueError,'No candidate exception'):
            audit.ledger(dict(status='ONLINE_CANDIDATE_RETURNED',error='late guard'))
    def test_root_owned_association(self):
        red=s.load(s.REDUCE,'screen_test_reduce');a=np.zeros(1000,dtype='f4')
        a[0]=np.float32(1e20);a[1]=np.float32(-1e20);a[39]=1
        self.assertEqual(float(red.native_reduce(a)),0.0)
        a[:]=0;a[39]=np.float32(1e20);a[79]=np.float32(-1e20);a[999]=1
        self.assertEqual(float(red.native_reduce(a)),0.0)
    def test_local_order_and_nonregular(self):
        class Base:
            def __init__(self):
                from collections import Counter
                self.count=Counter()
        captured=[]
        def red(a):captured.append(a.copy());return np.float32(0)
        ops=s.make_ops(Base,None,red,lambda:None,'ordinary-Hp-Neumaier-Hq')();a=np.zeros(3000,dtype='f4')
        a[:3]=[1e20,-1e20,1];ops.sum32(a,'test')
        self.assertEqual(float(captured[0][0]),1.0)
        for word in (1,0x7f800000,0x7fc00000):
            with self.assertRaises(ValueError):s.regular(np.array([word],dtype='u4').view('f4'))
    def test_endpoint_thresholds(self):
        from scipy import sparse
        h=sparse.eye(3,dtype='f8',format='csr');chi=np.array([1,-1,0],dtype='f8');q=-chi
        self.assertTrue(audit.endpoint(h,chi,q,q)['endpoint_joint_pass'])
        self.assertFalse(audit.endpoint(h,chi,q+1e-3,q)['endpoint_joint_pass'])
    def test_ledger_rejects_omitted_H(self):
        result=dict(status='ONLINE_CANDIDATE_RETURNED',policy='ordinary-Hp-Neumaier-Hq',steps=[dict(step=1,completed=True)],
            checkpoints=[dict(step=1,online_candidate=True,restart=False)],
            counts=dict(completed_updates=1,H32_krylov=1,H32_checkpoint=1,global_scalar_reductions_fp32=21),
            H_calls=[dict(index=i+1,purpose=p,arm=a,completed=True,rows=3000,terms=1259670)
                     for i,(p,a) in enumerate([('krylov','naive'),('checkpoint','neumaier')])])
        self.assertEqual(audit.ledger(result)['H_products'],2)
        result['H_calls'].pop()
        with self.assertRaises(ValueError):audit.ledger(result)
    def test_no_reference_load_in_candidate(self):
        tree=ast.parse((Path(__file__).parent/'screen.py').read_text())
        self.assertFalse(any(isinstance(n,ast.Import) and any(a.name=='audit' for a in n.names) for n in ast.walk(tree)))
        source=(Path(__file__).parent/'screen.py').read_text()
        self.assertNotIn('q55',source);self.assertNotIn('reference.npz',source);self.assertNotIn('vectors.npz\'].',source)

if __name__=='__main__':unittest.main()
