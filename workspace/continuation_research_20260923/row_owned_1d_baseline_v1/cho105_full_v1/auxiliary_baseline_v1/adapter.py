"""Reference-free matched CHO arithmetic injection; fixed policy, no work at import."""
import hashlib,importlib.util,sys,types
from pathlib import Path
import numpy as np
import derive
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
CORE=ROOT/'continuation_research_20260911/linear_q_v1/candidate'
PINS={'core.py':'0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a',
    'blocked_model.py':'6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452',
    'kahan_model.py':'79948993a76e8e28dedec9abe7a91325c0e3e4fcdef8ef2f0b06527b70fa4958'}
MODEL=HERE.parents[1]/'fullrow_solver_screen_v1/model.py'
MODEL_SHA='9d7afb5a1767edc926b191d091df96dffde499dc7475bb201db6313e55ef179b'
SUM=HERE.parent/'source_tools/native_sum.py'
SUM_SHA='c045bd0d482ff8957d796502733ae3265bac0fdcf4bf77d616d8858d453eeae0'

def pin(path,sha):
    raw=path.read_bytes();derive.need(hashlib.sha256(raw).hexdigest()==sha,'Exact matched arithmetic dependency '+str(path));return raw
def module(raw,name,path):
    m=types.ModuleType(name);m.__file__=str(path);sys.modules[name]=m;exec(compile(raw,str(path),'exec'),m.__dict__);return m

def regular(value):
    a=np.asarray(value)
    if a.dtype.kind=='f':
        derive.need(a.dtype==np.dtype('f4') and np.isfinite(a).all()
            and np.all((a==0)|(np.abs(a)>=np.finfo(np.float32).tiny)),
            'Finite normal-or-zero FP32 arithmetic')
    return value

class CheckedNumpy:
    """Module-local checks; no global NumPy mutation or changed rounding."""
    arithmetic=frozenset(('multiply','add','subtract','divide','sqrt','negative'))
    def __getattr__(self,name):
        target=getattr(np,name)
        if name not in self.arithmetic:return target
        def checked(*args,**kwargs):
            for a in args:regular(a)
            return regular(target(*args,**kwargs))
        return checked
def build(kernel_bytes,guard=lambda:None):
    for n in ('blocked_model.py','kahan_model.py'):module(pin(CORE/n,PINS[n]),n[:-3],CORE/n)
    core=module(pin(CORE/'core.py',PINS['core.py']),'cho_aux_core',CORE/'core.py')
    model=module(pin(MODEL,MODEL_SHA),'cho_aux_fullrow',MODEL)
    sums=module(pin(SUM,SUM_SHA),'cho_aux_source_sum',SUM)
    kernel=module(kernel_bytes,'cho_aux_kernel',HERE/'candidate-v1/kernel.py')
    derive.need((kernel.MAX_UPDATES,kernel.MAX_ROUNDS)==(400,8) and kernel.SOURCE_TOL==np.float32(1e-6)
        and kernel.RHO_FRACTION==np.float32(0.01) and core.ONLINE_TOL==np.float32(5e-7)
        and core.U32==np.float32(2**-24),'Unchanged source policy')
    calls=[]
    def product(h,v,arm,purpose):
        guard();row=dict(index=len(calls)+1,purpose=purpose,arm=arm,completed=False);calls.append(row)
        result,counts=model.modeled_spmv(h,v,arm)
        derive.need(result.dtype==np.dtype('f4') and result.shape==(105,) and np.array_equal(counts,np.diff(h.indptr)),
            'Every complete CHO row coefficient once')
        row.update(completed=True,rows_completed=105,coefficient_terms=int(counts.sum()),
            owner_merge=False,accumulation_order='increasing_column',input_bits_sha256=hashlib.sha256(v.tobytes()).hexdigest(),
            output_bits_sha256=hashlib.sha256(result.tobytes()).hexdigest())
        return result
    base=sums.make_ops(core.Ops)
    class MatchedOps(base):
        def __init__(self,h,chi,B,w,arm):
            super().__init__(h,chi,B,w,'csr')
            self.kahan=lambda v:product(self.H,v,'neumaier','fresh_residual')
        def Hproduct(self,v,purpose):
            derive.need(purpose=='checkpoint','Only charge checkpoint in auxiliary core')
            self.count['H32_checkpoint']+=1;self.count['coefficient_multiplications_checkpoint']+=int(self.H.nnz)
            self.count['neumaier_products_checkpoint']+=1
            return product(self.H,v,'neumaier','checkpoint')
    core.Ops=MatchedOps;kernel._matched_sum=sums.sum_rows;kernel._matched_product=product
    kernel.np=CheckedNumpy();core.np=CheckedNumpy()
    return kernel,core,calls

def run(h,v,kernel_bytes,guard=lambda:None,emit=None,state=None):
    """One explicit caller-owned case; no file IO or reference parameter."""
    derive.need(h.shape==(105,105) and h.nnz>0 and h.dtype==np.dtype('f4'),'Complete105-row input shape')
    derive.need(set(v)=={'chi','B','w'},'Only solver vectors')
    for a in v.values():
        derive.need(a.shape==(105,) and a.dtype==np.dtype('f4'),'105 FP32 words');regular(a)
    regular(h.data)
    k,c,calls=build(kernel_bytes,guard);hist=np.zeros((4,105),dtype='f4')
    result=k.run_frame(h,v['chi'],v['B'],v['w'],hist,hist.copy(),c,guard=guard,state=state,emit=emit)
    result['fullrow_model_calls']=calls
    result['source_association']='7x5 owners; local left-fold3; SDK row then column source order'
    result['native_prediction']=False;result['reference_read_by_solver']=False
    return result
