"""Small operator hook around the unchanged, authenticated FP32 recurrence."""
import hashlib
import importlib.util
from pathlib import Path
import sys
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
QUALIFIED=ROOT/'continuation_research_20260911/linear_q_v1/candidate'
PINS={
    'core.py':'0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a',
    'kahan_model.py':'79948993a76e8e28dedec9abe7a91325c0e3e4fcdef8ef2f0b06527b70fa4958',
    'blocked_model.py':'6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452'}

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def need(condition,message):
    if not bool(condition):raise ValueError(message)

def qualified_core():
    for name,pin in PINS.items():need(sha(QUALIFIED/name)==pin,'Qualified source '+name)
    for module in ('kahan_model','blocked_model'):
        if module in sys.modules:
            need(Path(sys.modules[module].__file__).resolve()==(QUALIFIED/(module+'.py')).resolve(),
                 'No shadowed qualified module')
    sys.path.insert(0,str(QUALIFIED))
    try:
        spec=importlib.util.spec_from_file_location('fsai_qualified_core',QUALIFIED/'core.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    finally:sys.path.pop(0)
    need(module.PERIOD==16 and module.MAXITER==200 and module.ONLINE_TOL==np.float32(5e-7)
         and module.U32==np.float32(2**-24),'Unchanged solver constants')
    return module

core=qualified_core()
QualifiedOps=core.Ops

class SerialRows:
    """Ascending CSR columns; rounded multiply then left-to-right +0 sum."""
    def __init__(self,A):
        need(A.format=='csr' and A.dtype==np.float32 and A.has_canonical_format
             and A.has_sorted_indices and np.isfinite(A.data).all(),'Canonical finite FP32 factor')
        self.A=A;self.lengths=np.diff(A.indptr);self.groups=[]
        for offset in range(int(np.max(self.lengths,initial=0))):
            rows=np.flatnonzero(self.lengths>offset);ids=A.indptr[rows]+offset
            self.groups.append((rows,A.indices[ids].copy(),A.data[ids].copy()))
    def __call__(self,x):
        need(x.dtype==np.float32 and x.shape==(self.A.shape[1],),'Factor input FP32 shape')
        y=np.zeros(self.A.shape[0],dtype=np.float32)
        for rows,cols,values in self.groups:
            products=np.multiply(values,x[cols],dtype=np.float32)
            y[rows]=np.add(y[rows],products,dtype=np.float32)
        return y

class FSAIOps(QualifiedOps):
    def __init__(self,H,chi,B,original_w,G):
        # Preserve the qualified input/H/SUM setup, including the original B=w
        # check. Only the actual inverse and its resulting w are then replaced.
        super().__init__(H,chi,B,original_w,'kahan_hq')
        need(G.shape==H.shape and np.all(G.diagonal()>0),'Positive factor diagonal')
        need(sparse.triu(G,k=1).nnz==0,'Lower triangular factor')
        self.G=G;self.GT=G.T.tocsr();self.GT.sort_indices()
        need(np.max(np.diff(G.indptr),initial=0)<=32 and np.max(np.diff(self.GT.indptr),initial=0)<=32,
             'Fixed factor row-degree bounds')
        # CSR transpose copies the SAME stored FP32 coefficients; no new values.
        self.g_rows=SerialRows(self.G);self.gt_rows=SerialRows(self.GT)
        self.factor_history=[];self.w=self.inverse(np.ones(H.shape[0],dtype=np.float32),'SETUP_W')
        core.require_numeric(np.isfinite(self.w).all(),'Finite actual FP32 w; components may be negative')
    def inverse(self,x,purpose):
        middle=self.g_rows(x);y=self.gt_rows(middle)
        self.count['factor_products']+=2
        self.count['factor_coefficient_multiplications']+=int(self.G.nnz+self.GT.nnz)
        self.count['factor_scalar_additions']+=int(self.G.nnz+self.GT.nnz)
        self.count['factor_setup_products' if purpose=='SETUP_W' else 'factor_iteration_products']+=2
        self.factor_history.append((purpose,x.copy(),middle.copy(),y.copy()))
        core.require_numeric(np.isfinite(middle).all() and np.isfinite(y).all(),'Finite factor applications')
        return y
    def precondition(self,r,d):
        self.count['base_inverse_actions']+=1
        y=self.inverse(r,'PRECONDITION')
        c=self.div(self.sum32(y,'constraint'),d,'constraint')
        z=self.sub(y,self.mul(self.w,c,'constraint'),'constraint')
        rho=self.dot(r,z,'rho');self.count['constrained_inverse_actions']+=1
        return y,z,rho

def run_with_operator(operator,q_initial,maxiter=200,state=None,guard=None):
    """No recurrence edit: one constructor call receives this already-built op.

    Passing op.w supplies the exact w used by the inherited constrained inverse
    to the original iterate() denominator computation. Its original code, tests,
    checkpoint policy and traces are otherwise untouched. Single-thread only.
    """
    prior=core.Ops;calls=[]
    def once(H,chi,B,w,arm):
        need(not calls and H is operator.H and chi is operator.chi and B is operator.B
             and w is operator.w and arm=='kahan_hq','Exactly one matching constructor hook')
        calls.append(True);return operator
    need(prior is QualifiedOps,'No overlapping operator hook')
    core.Ops=once
    try:
        value=core.iterate(operator.H,operator.chi,operator.B,operator.w,'kahan_hq',
                           q_initial,maxiter=maxiter,state=state,guard=guard)
        need(len(calls)==1,'Constructor hook was used exactly once')
        return value
    finally:core.Ops=prior

def factor_trace(operator):
    if not isinstance(operator,FSAIOps):return {}
    P=operator.count['base_inverse_actions']
    need(operator.count['factor_products']==2*P+2,'All 2P+2 factor products charged')
    return dict(factor_input=np.stack([x for _,x,_,_ in operator.factor_history]),
                factor_middle=np.stack([x for _,_,x,_ in operator.factor_history]),
                factor_output=np.stack([x for _,_,_,x in operator.factor_history]),
                factor_purpose=np.asarray([name for name,_,_,_ in operator.factor_history]),
                actual_w=operator.w.copy())
