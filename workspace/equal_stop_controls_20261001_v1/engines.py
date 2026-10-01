"""Shared every-update FP32 acceptance; no change to the frozen old recurrence."""
import ast
import hashlib
import types
import numpy as np
from scipy import linalg
from common import ROOT,load,need

OLD_CONTROL=ROOT/'standard_minres_control_20260930_v1/control.py'
old=load('previous_minres_control',OLD_CONTROL)

def pcg_source(core):
    path=ROOT/'continuation_research_20260911/linear_q_v1/candidate/core.py'
    raw=path.read_bytes()
    need(hashlib.sha256(raw).hexdigest()=='0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a','Original core identity')
    source=raw.decode();tree=ast.parse(source)
    source=ast.get_source_segment(source,next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='iterate'))
    replacements=[
      ('why = reasons(step, eta, maxiter)', "restart_reasons = reasons(step, eta, maxiter)\n        why = ['ALL_UPDATE_GATE']"),
      ('q, fresh, cp = checkpoint(step, why, eta, q, r)', 'checked_q, fresh, cp = checkpoint(step, why, eta, q, r)'),
      ("return q, dict(status='ONLINE_CANDIDATE_RETURNED', reason='FP32_ONLINE_GATE'), state", "return checked_q, dict(status='ONLINE_CANDIDATE_RETURNED', reason='FP32_ONLINE_GATE'), state"),
      ("return q, dict(status='ITERATION_CAP', reason=why), state", "return checked_q, dict(status='ITERATION_CAP', reason=why), state")]
    for before,after in replacements:
        need(source.count(before)==1,'Unique transformation anchor');source=source.replace(before,after)
    before="""            r = fresh
            save(state, 'replacement_r32', r)
            cp['restart'] = True
            op.count['residual_replacements'] += 1
            op.count['restarts'] += 1
            z, rho = prec(r, 'RESTART', step)
            p = z.copy()
            cp['counts_after_restart'] = dict(op.count)
            state['steps'][-1]['transition'] = 'RESTART'
        else:
"""
    after="""        # Extra failed acceptance probes do not perturb the recurrence.
        # Original PERIOD16 / recursive-trigger residual replacement is retained.
        if restart_reasons:
            q = checked_q
            r = fresh
            save(state, 'replacement_r32', r)
            cp['restart'] = True
            cp['restart_reasons'] = restart_reasons
            op.count['residual_replacements'] += 1
            op.count['restarts'] += 1
            z, rho = prec(r, 'RESTART', step)
            p = z.copy()
            cp['counts_after_restart'] = dict(op.count)
            state['steps'][-1]['transition'] = 'RESTART'
        else:
"""
    need(source.count(before)==1,'Unique restart transformation');source=source.replace(before,after)
    ast.parse(source);return source+'\n'

def pcg(operator,q0,ops,guard=lambda:None,state=None):
    namespace=dict(ops.core.__dict__);calls=[]
    def once(H,chi,B,w,arm):
        need(not calls and H is operator.H and chi is operator.chi and B is operator.B and w is operator.w,'Single matching operator')
        calls.append(True);return operator
    namespace['Ops']=once
    exec(compile(pcg_source(ops.core),'equal-stop-pcg-generated','exec'),namespace)
    q,stop,state=namespace['iterate'](operator.H,operator.chi,operator.B,operator.w,'kahan_hq',q0,state=state,guard=guard)
    need(len(calls)==1,'Used matching operator once')
    return q,stop,state

class Minres(old.Control):
    def callback(self,x):
        self.guard();self.updates+=1;self.callbacks.append(x.copy())
        if self.checkpoint(x,'every_update'):raise old.Accepted()
    def solve(self,q0):
        self.den=self.op.norm(-self.op.project(self.op.chi,'initial_denominator',2),'recursive_denominator')
        x0=np.r_[q0.astype(np.float64),0.];info=None
        ok=self.checkpoint(x0,'initial')
        # Least-squares stationarity multiplier for the actually checked q0.
        # Uses the already paid Hq32+chi vector; no uncounted H product.
        self.lambda_initial=-float(np.mean(self.arrays[0][2].astype(np.float64)))
        self.x_initial=np.r_[self.q.astype(np.float64),self.lambda_initial]
        if not ok:
            try:
                x,info=old.minres(self.A,np.r_[-self.chi,0.],x0=self.x_initial,
                    rtol=1e-10,maxiter=200,M=self.M,callback=self.callback,check=True,show=False,shift=0.)
                # scipy callback already tested every completed update; do not
                # buy a duplicate opportunity when it returns the same iterate.
                if self.callbacks and np.array_equal(x,self.callbacks[-1]):ok=self.checkpoints[-1]['accepted']
                else:ok=self.checkpoint(x,'library_return')
            except old.Accepted:ok=True
        return self.q,dict(status='ONLINE_CANDIDATE_RETURNED' if ok else 'ONLINE_REJECTED',
            library_info=info,updates=self.updates,H64=self.h64,H32_checkpoint=self.op.count['H32_checkpoint'],
            M_products=self.m,lambda_initial=self.lambda_initial,endpoint=self.checkpoints[-1])
    def trace(self):
        result=super().trace();result['x_initial']=self.x_initial.copy();return result

class Direct(old.Control):
    def solve(self,q0):
        self.den=self.op.norm(-self.op.project(self.op.chi,'initial_denominator',2),'recursive_denominator')
        ok=self.checkpoint(np.r_[q0.astype(np.float64),0.],'initial')
        self.direct_q64=np.empty(0,dtype=np.float64);self.lambda_direct=0.
        if not ok:
            self.guard();factor=linalg.cho_factor(self.H.toarray(order='F'),lower=True,check_finite=True)
            ys=linalg.cho_solve(factor,np.column_stack([-self.chi,np.ones(self.n)]),check_finite=True)
            self.lambda_direct=float(np.sum(ys[:,0])/np.sum(ys[:,1]))
            self.direct_q64=ys[:,0]-self.lambda_direct*ys[:,1]
            ok=self.checkpoint(np.r_[self.direct_q64,self.lambda_direct],'direct_return')
        return self.q,dict(status='ONLINE_CANDIDATE_RETURNED' if ok else 'ONLINE_REJECTED',
            direct_factorizations=int(len(self.direct_q64)>0),updates=0,H64=0,
            H32_checkpoint=self.op.count['H32_checkpoint'],endpoint=self.checkpoints[-1])
    def trace(self):
        r=super().trace();r['direct_q64']=self.direct_q64;r['lambda_direct']=np.asarray(self.lambda_direct);return r
