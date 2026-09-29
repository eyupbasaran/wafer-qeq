"""Tiny independent saved replay tests. Never loads or solves the CHO matrix."""
import copy,unittest
import numpy as np
from scipy import sparse
import adapter,derive,audit_saved as a
def fixture(diagonal=False):
    h=sparse.diags(np.linspace(1,2,105,dtype='f4') if diagonal else np.ones(105,dtype='f4'),format='csr')
    v=dict(chi=np.tile(np.asarray([-1,0,1],dtype='f4'),35),B=np.ones(105,dtype='f4'),w=np.ones(105,dtype='f4'))
    events=[]
    def emit(k,l,arrays,meta):events.append(({n:x.copy() for n,x in arrays.items()},copy.deepcopy(meta)))
    r=adapter.run(h,v,derive.source(True),emit=emit);r['kernel_events']=r.pop('events')
    return h,v,events,r
def replay(data):
    h,v,e,r=data;m,calls=a.helpers();z=np.zeros((4,105),dtype='f4')
    out=m.audit_frame_events(h,v,z,z,e,r)
    m.exact(r['counts'],out['kernel_counts'],'Independent counts');a.need(calls==r['fullrow_model_calls'],'H census')
    for k in ('s','t','q'):a.same(r[k],out['endpoint'][k],k)
    return out
class Tests(unittest.TestCase):
    def test_full_identity_replay(self):
        r=replay(fixture());self.assertEqual(r['status'],'FIRST_ACCEPTED');self.assertTrue(r['all_events_consumed'])
    def test_full_multistep_replay(self):
        r=replay(fixture(True));self.assertEqual(r['status'],'FIRST_ACCEPTED');self.assertGreater(sum(r['updates'].values()),2)
    def test_bad_saved_product_rejected(self):
        d=fixture(True);arr=next(x for x,m in d[2] if m['kind']=='solve');arr['Hd'].view('u4')[0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):replay(d)
    def test_bad_terminal_elision_rejected(self):
        d=fixture(True);arr=next(x for x,m in d[2] if m['kind']=='solve');arr['beta'][-1]=np.float32(1)
        with self.assertRaises(ValueError):replay(d)
    def test_hidden_work_and_extra_event_rejected(self):
        d=fixture();d[3]['counts']['auxiliary']['krylov_H_products']+=1
        with self.assertRaises(ValueError):replay(d)
        d=fixture();d[2].append(copy.deepcopy(d[2][-1]))
        with self.assertRaises(ValueError):replay(d)
    def test_no_candidate_import_in_auditor(self):
        source=a.Path(a.__file__).read_text();self.assertNotIn('import adapter',source);self.assertNotIn('run_frame(',source)
    def test_product_signed_zero_and_source_order(self):
        h=sparse.eye(105,format='csr',dtype='f4');v=np.zeros(105,dtype='f4');v[::2]=-0.
        self.assertTrue(np.all(a.product(h,v,'naive').view('u4')==0))
        x=np.linspace(-1,2,105,dtype='f4');k,c,_=adapter.build(derive.source(True));self.assertEqual(a.sum32(x).view('u4'),k._matched_sum(x).view('u4'))
    def test_saved_correction_residual_commit_and_ledger(self):
        h,v,events,result=fixture();m,calls=a.helpers();arr,meta=next((x,y) for x,y in events if y['kind']=='solve')
        arr=copy.deepcopy(arr);target=a.mul(np.float32(.01),arr['rho'][0]);arr['rho_target']=np.asarray(target,dtype='f4')
        report=m.audit_solve(h,arr['b'],v['B'],arr['x0'],arr,mode='correction',status='INNER_CANDIDATE',remaining=400,updates=1,fresh_target=target)
        self.assertTrue(report['terminal_unused_beta_direction_elision_verified'])
        x=np.full(105,.25,dtype='f4');b=np.ones(105,dtype='f4');r=a.sub(b,x);z=r.copy();rho=a.dot(r,z)
        fresh=dict(x=x,Hx=x.copy(),r=r,z=z,rho0=np.asarray(rho),rho_target=np.asarray(a.mul(np.float32(.01),rho)))
        self.assertFalse(m.audit_residual(h,b,v['B'],x,fresh));self.assertEqual(calls[-1]['purpose'],'fresh_residual')
        bad=copy.deepcopy(fresh);bad['rho_target']=np.asarray(np.float32(1))
        with self.assertRaises(ValueError):m.audit_residual(h,b,v['B'],x,bad)
        zero=np.zeros(105,dtype='f4');delta=np.full(105,.125,dtype='f4')
        commit=dict(s_before=x,t_before=x,delta_s=delta,delta_t=zero,s=a.add(x,delta),t=x.copy())
        self.assertTrue(m.audit_commit(x,x,delta,zero,commit,{'s':True,'t':False}))
        ledger=m.Ledger(105,105);ledger.residual();self.assertEqual(ledger.result()['auxiliary']['neumaier_fresh_residual_products'],1)
        ledger.residual();self.assertEqual(ledger.result()['auxiliary']['neumaier_fresh_residual_products'],2)
if __name__=='__main__':unittest.main(verbosity=2)
