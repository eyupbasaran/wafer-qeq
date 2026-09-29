"""Tiny synthetic equivalence and source-policy tests, never the CHO matrix."""
import ast,copy,hashlib,unittest
import numpy as np
from scipy import sparse
import derive,adapter

def toy(diagonal=False):
    h=sparse.diags(np.linspace(1,2,105,dtype='f4') if diagonal else np.ones(105,dtype='f4'),format='csr')
    chi=np.tile(np.asarray([-1,0,1],dtype='f4'),35)
    v=dict(chi=chi,B=np.ones(105,dtype='f4'),w=np.ones(105,dtype='f4'))
    return h,v

def execute(optimized,diagonal=False,cap=None):
    h,v=toy(diagonal);k,c,calls=adapter.build(derive.source(optimized));events=[]
    if cap is not None:k.MAX_UPDATES=cap
    def emit(kind,label,arrays,metadata):events.append((kind,label,{n:a.copy() for n,a in arrays.items()},copy.deepcopy(metadata)))
    history=np.zeros((4,105),dtype='f4')
    r=k.run_frame(h,v['chi'],v['B'],v['w'],history,history.copy(),c,emit=emit)
    return r,events,calls

def bits_equal(test,a,b,label):
    test.assertEqual(a.dtype,b.dtype,label);test.assertEqual(a.shape,b.shape,label)
    test.assertTrue(np.array_equal(a.view('u4'),b.view('u4')),label)

class Tests(unittest.TestCase):
    def equivalence(self,diagonal=False,cap=None):
        old,old_events,old_calls=execute(False,diagonal,cap);new,new_events,new_calls=execute(True,diagonal,cap)
        self.assertEqual((old['status'],old['reason'],old['updates'],old['refinement_rounds']),
            (new['status'],new['reason'],new['updates'],new['refinement_rounds']))
        for n in ('s','t','q'):bits_equal(self,old[n],new[n],n)
        self.assertEqual([(k,l) for k,l,_,_ in old_events],[(k,l) for k,l,_,_ in new_events])
        removed=0
        for (kind,label,a,m),(_,_,b,n) in zip(old_events,new_events):
            self.assertEqual(set(a),set(b),label)
            for key in a:
                if kind=='solve' and key=='d' and len(a[key])>1:bits_equal(self,a[key][:-1],b[key][:-1],label+'/'+key)
                elif kind=='solve' and key=='beta' and len(a[key]):bits_equal(self,a[key][:-1],b[key][:-1],label+'/'+key)
                else:bits_equal(self,a[key],b[key],label+'/'+key)
            for key in set(m)-{'counts_before','counts_after'}:self.assertEqual(m[key],n[key],label+'/'+key)
            if kind=='solve' and m['updates']>0:removed+=1
        a=old['counts']['auxiliary'];b=new['counts']['auxiliary']
        skipped=b.get('elided_positive_zero_initial_H_products',0)
        self.assertEqual(len(old_calls)-len(new_calls),skipped)
        self.assertEqual(a.get('initial_H_products',0)-b.get('initial_H_products',0),skipped)
        self.assertEqual(b.get('elided_terminal_direction_updates',0),removed)
        self.assertEqual(a['scalar_divisions']-b['scalar_divisions'],removed)
        self.assertEqual(a['vector_multiplies']-b['vector_multiplies'],105*removed)
        self.assertEqual(a['vector_add_sub']-b['vector_add_sub'],105*removed)
        self.assertEqual(a['logical_sum_reductions'],b['logical_sum_reductions'])
        self.assertEqual(old['counts']['charge'],new['counts']['charge'])
        self.assertEqual(old['counts']['extra'],new['counts']['extra'])
        return new
    def test_first_accepted_equivalence_and_elisions(self):
        self.assertEqual(self.equivalence()['status'],'FIRST_ACCEPTED')
    def test_multistep_synthetic_equivalence(self):
        self.assertEqual(self.equivalence(diagonal=True)['status'],'FIRST_ACCEPTED')
    def test_budget_terminal_equivalence(self):
        self.assertEqual(self.equivalence(diagonal=True,cap=1)['status'],'BOTH_UPDATE_CAP')
    def test_only_positive_zero_is_elided(self):
        text=derive.source(True).decode();self.assertIn('np.all(x.view(np.uint32)==0)',text)
        self.assertFalse(np.all(np.full(105,-0.,dtype='f4').view('u4')==0))
        h,v=toy();h.data[::2]*=-1
        model=adapter.module(adapter.pin(adapter.MODEL,adapter.MODEL_SHA),'zero_model',adapter.MODEL)
        y,_=model.modeled_spmv(h,np.zeros(105,dtype='f4'),'naive')
        self.assertTrue(np.all(y.view('u4')==0))
    def test_matched_matrix_products_and_source_sums(self):
        h,v=toy(True);k,c,calls=adapter.build(derive.source(True));x=np.linspace(-3,4,105,dtype='f4')
        op=c.Ops(h,v['chi'],v['B'],v['w'],'kahan_hq');model=adapter.module(adapter.pin(adapter.MODEL,adapter.MODEL_SHA),'test_model',adapter.MODEL)
        bits_equal(self,k._matched_product(h,x,'naive','krylov_H_products'),model.modeled_spmv(h,x,'naive')[0],'ordinary product')
        bits_equal(self,op.Hproduct(x,'checkpoint'),model.modeled_spmv(h,x,'neumaier')[0],'charge product')
        bits_equal(self,op.kahan(x),model.modeled_spmv(h,x,'neumaier')[0],'fresh auxiliary product')
        self.assertEqual([r['arm'] for r in calls],['naive','neumaier','neumaier'])
        self.assertEqual(op.sum32(x,'test').view('u4'),k._matched_sum(x).view('u4'))
        self.assertEqual(op.count['source_associated_local_FP32_additions'],70)
        with self.assertRaises(ValueError):k._matched_sum(x[:-1])
    def test_frozen_policy_reference_isolation(self):
        for optimized in (False,True):
            raw=derive.source(optimized);k,c,_=adapter.build(raw)
            self.assertEqual((k.MAX_UPDATES,k.MAX_ROUNDS),(400,8));self.assertEqual(k.SOURCE_TOL,np.float32(1e-6))
            self.assertEqual(k.RHO_FRACTION,np.float32(0.01));self.assertEqual(c.ONLINE_TOL,np.float32(5e-7))
            self.assertEqual(c.U32,np.float32(2**-24))
            calls=[n for n in ast.walk(ast.parse(raw)) if isinstance(n,ast.Call)]
            self.assertFalse(any(isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec') for n in calls))
            self.assertNotIn('q_kkt',raw.decode());self.assertNotIn('reference.npz',raw.decode())
    def test_nonfinite_or_subnormal_product_fails(self):
        h,v=toy();k,_,_=adapter.build(derive.source(True))
        for value in (np.float32(np.inf),np.asarray(1,dtype='u4').view('f4')):
            x=v['chi'].copy();x[0]=value
            with self.assertRaises(ValueError):k._matched_product(h,x,'naive','krylov_H_products')
    def test_intermediate_subnormal_is_rejected_without_global_numpy_change(self):
        checked=adapter.CheckedNumpy();tiny=np.float32(np.finfo(np.float32).tiny)
        self.assertTrue(np.multiply(tiny,np.float32(.5),dtype='f4')!=0)
        with self.assertRaises(ValueError):checked.multiply(tiny,np.float32(.5),dtype='f4')
        for name,args in [('multiply',(np.float32(2),np.float32(3))),('add',(np.float32(2),np.float32(-3))),
            ('subtract',(np.float32(2),np.float32(3))),('divide',(np.float32(2),np.float32(3))),
            ('sqrt',(np.float32(2),)),('negative',(np.float32(2),))]:
            self.assertEqual(getattr(checked,name)(*args,dtype='f4').view('u4'),getattr(np,name)(*args,dtype='f4').view('u4'))
        k,c,_=adapter.build(derive.source(True));self.assertIsInstance(k.np,adapter.CheckedNumpy);self.assertIsInstance(c.np,adapter.CheckedNumpy)

if __name__=='__main__':unittest.main(verbosity=2)
