"""Local three-H trace audit; no SDK/compiler/network/solver execution.

Captured native division results are replayed, not replaced by host division.
Their equation errors are diagnostic, not a native scalar accuracy certificate.
The third ordinary Hp has a separate exact gamma112 forward-error audit.
"""
import hashlib
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCA = Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1')
F = np.float32
N = 3000

def need(ok, label):
    if not bool(ok): raise ValueError(label)

def load_module(path, name, sha=None):
    raw = path.read_bytes()
    if sha is not None:
        need(hashlib.sha256(raw).hexdigest() == sha, 'Pinned audit dependency')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module

REDUCE = load_module(ROOT / 'continuation_research_20260916/grid_pilot_v1/native_reduce_model.py',
    'probe_native_reduce', 'e701376c4de265946b06d9fb9d968f95ae4bb9d9de4e55597afdc4cc81b69f40')

def regular(v, label='FP32 arithmetic'):
    a = np.asarray(v)
    need(a.dtype == np.dtype('f4'), label + ': explicit FP32')
    bits = a.copy().view('u4'); mag = bits & np.uint32(0x7fffffff)
    need(np.all((bits & np.uint32(0x7f800000)) != np.uint32(0x7f800000))
         and np.all((mag == 0) | (mag >= np.uint32(0x00800000))), label + ': finite normal/zero')
    return a

def add(a,b): return regular(np.add(a,b,dtype=F))
def sub(a,b): return regular(np.subtract(a,b,dtype=F))
def mul(a,b): return regular(np.multiply(a,b,dtype=F))
def neg(a): return regular(np.negative(a,dtype=F))

def same(a,b,label):
    a,b = np.asarray(a),np.asarray(b)
    need(a.dtype == b.dtype == np.dtype('f4') and a.shape == b.shape
         and np.array_equal(a.view('u4'),b.view('u4')), label + ': bitwise agreement')

def total(v):
    v=regular(v); need(v.shape == (N,), 'All 3000 ordered vector entries')
    lanes=v.reshape(1500,2)
    return REDUCE.native_reduce(add(lanes[:,0],lanes[:,1]))

def kahan(h,q):
    """Canonical per-row products and four separately rounded add/sub operations."""
    need(h.format=='csr' and h.shape==(N,N) and h.dtype==np.dtype('f4')
         and h.has_canonical_format and h.has_sorted_indices, 'Canonical represented FP32 CSR')
    regular(h.data); regular(q)
    sums=np.zeros(N,dtype=F); correction=np.zeros(N,dtype=F); lengths=np.diff(h.indptr)
    for k in range(int(lengths.max())):
        rows=np.flatnonzero(lengths>k); at=h.indptr[rows]+k
        product=mul(h.data[at],q[h.indices[at]])
        adjusted=sub(product,correction[rows]); updated=add(sums[rows],adjusted)
        correction[rows]=sub(sub(updated,sums[rows]),adjusted); sums[rows]=updated
    return sums

def load_problem():
    folder=SCA/'cpu_control997_v1/output'
    pins={'permuted_h32_csr.npz':'86e969d111555d7d55461272cabfa157e30930c9ad9470a157d6940581e1fdf8',
          'permuted_solver_inputs.npz':'1b16ea8fca7d4de497f903ea74a3ce8158705d31feb8c7b1c4f9016d4bc80257'}
    for name,sha in pins.items():
        p=folder/name
        need(p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==sha,
             'Exact reconstructed permuted input: '+name)
    h=sparse.load_npz(folder/'permuted_h32_csr.npz')
    with np.load(folder/'permuted_solver_inputs.npz',allow_pickle=False) as z:
        need(set(z.files)=={'chi','B','w'}, 'Closed vector input')
        chi,B,w=(z[n].copy() for n in ('chi','B','w'))
    same(B,w,'w=B')
    need(h.nnz==1259670 and np.all(B>0), 'Pinned frame997 positive Jacobi inputs')
    return h,chi,B

def check_status(capture,chi,B):
    extents={'pilot_input_bits':4,'pilot_status':24,'pilot_vectors':8,'pilot_scalars':12,'pilot_time':6}
    need(set(capture)==set(extents),'Closed diagnostic capture inventory')
    for name,extent in extents.items():
        need(capture[name].shape==(1500,extent) and capture[name].dtype==np.dtype('u2' if name=='pilot_time' else 'u4'),
             'Exact diagnostic ABI: '+name)
    expected=np.concatenate((chi.reshape(1500,2),B.reshape(1500,2)),axis=1).view('u4')
    need(np.array_equal(capture['pilot_input_bits'],expected),'Exact input echo')
    s=capture['pilot_status']; need(np.all(s==s[-1]),'All-owner terminal counter agreement')
    # SUMs exclude terminal MAX. Counts derive from the explicit phase path.
    fixed={0:1,1:0,2:101,3:3,4:3,5:1,6:5,7:0,8:30,9:1,10:1,11:2,12:1,
           13:1,14:1,15:0,17:1,18:30,19:19,20:3,21:0,22:0,23:2}
    for index,value in fixed.items():
        need(np.all(s[:,index]==value),'Diagnostic terminal status index '+str(index))
    need(int(s[-1,16]) in (16,18),'Diagnostic checkpoint trigger')
    need(np.all(capture['pilot_scalars']==capture['pilot_scalars'][-1]),'Global scalar consensus')
    scalars=regular(capture['pilot_scalars'][-1].copy().view('f4'))
    den,d,rho,_,eta,_,l1,xi=scalars[:8]
    need(den>0 and d>0 and rho>0 and eta>=0 and l1>=0 and xi>=0,'Scalar domains')
    need(eta>F(5e-7) or xi>F(2**-24),'Checkpoint genuinely rejected unchanged acceptance gate')
    return scalars

def audit(capture,h,chi,B,check_hp=True):
    scalars=check_status(capture,chi,B)
    vectors=capture['pilot_vectors'].copy().view('f4')
    q,r,p,hp=[regular(vectors[:,i:i+2].reshape(N).copy()) for i in (0,2,4,6)]
    quotients=[]
    def quotient(value,numerator,denominator,label):
        need(float(denominator)!=0 and np.isfinite(numerator), 'Division input domain')
        error=abs(float(value)*float(denominator)-float(numerator))
        quotients.append(dict(operation=label,quotient=float(value),numerator=float(numerator),
            denominator=float(denominator),equation_absolute_error=error,
            equation_relative_error=error/abs(float(numerator)) if numerator!=0 else None))
        return value
    residual=add(kahan(h,q),chi)
    for field in (3,8):
        residual=sub(residual,quotient(scalars[field],total(residual),F(N),'fresh residual projection'))
    same(r,neg(residual),'Fresh residual from canonical Kahan Hq')
    same(np.asarray(scalars[1]),np.asarray(total(B)),'Jacobi denominator')
    y=mul(B,r); c=quotient(scalars[9],total(y),scalars[1],'Constrained Jacobi correction')
    z=sub(y,mul(B,c))
    same(np.asarray(scalars[2]),np.asarray(total(mul(r,z))),'Positive restart r dot z')
    restarted=z
    for field in (10,11):
        restarted=sub(restarted,quotient(scalars[field],total(restarted),F(N),'restart p projection'))
    same(p,restarted,'Restart uses z without stale beta recurrence')
    same(np.asarray(scalars[5]),np.asarray(total(q)),'Checkpoint q sum')
    same(np.asarray(scalars[6]),np.asarray(total(np.abs(q))),'Checkpoint q L1')
    hp_result=None
    if check_hp:
        path=ROOT/'continuation_research_20260916/grid_pilot_v1/dynamic_hp_audit.py'
        module=load_module(path,'probe_exact_hp',
            '91703acf609b4e53f15a3570e29358e1298f8538752f448bb957cdb099bc71ed')
        hp_result=module.audit_csr(h.indptr.tolist(),h.indices.tolist(),h.data.view('u4').tolist(),
                                  p.view('u4').tolist(),hp.view('u4').tolist())
        need(hp_result['accepted'],'Third ordinary Hp exact gamma112 audit')
    return dict(status='PASS_RESTART_TRACE_AND_HP_ONLY' if check_hp else 'PASS_RESTART_TRACE_ONLY',
        entries=N,checkpoint_rejected=True,restart_trace_bitwise=True,
        native_division_accuracy_certified=False,division_equation_diagnostics=quotients,
        initial_update_independently_replayed=False,full_solver_qualified=False,
        native_execution_proven=False,performance_claimed=False,hp=hp_result)

def synthetic_fixture(h,chi,B,q):
    """Host-only adversarial test fixture; never native evidence."""
    q=regular(q).copy(); s=np.zeros(12,dtype=F); r=chi.copy()
    for _ in range(2): r=sub(r,F(total(r)/F(N)))
    s[0]=F(np.sqrt(total(mul(r,r)))); s[1]=total(B)
    r=add(kahan(h,q),chi)
    for field in (3,8): s[field]=F(total(r)/F(N)); r=sub(r,s[field])
    r=neg(r); s[4]=F(np.sqrt(total(mul(r,r)))/s[0])
    s[5]=total(q);s[6]=total(np.abs(q));s[7]=F(abs(s[5])/s[6]) if s[6]!=0 else F(0)
    y=mul(B,r);s[9]=F(total(y)/s[1]);z=sub(y,mul(B,s[9]));s[2]=total(mul(r,z));p=z.copy()
    for field in (10,11): s[field]=F(total(p)/F(N)); p=sub(p,s[field])
    hp=np.asarray(h.astype('f8')@p.astype('f8'),dtype=F)
    status=np.array([1,0,101,3,3,1,5,0,30,1,1,2,1,1,1,0,16,1,30,19,3,0,0,2],dtype='u4')
    return {'pilot_input_bits':np.concatenate((chi.reshape(1500,2),B.reshape(1500,2)),axis=1).view('u4'),
            'pilot_status':np.tile(status,(1500,1)),
            'pilot_vectors':np.concatenate(tuple(v.reshape(1500,2) for v in (q,r,p,hp)),axis=1).view('u4'),
            'pilot_scalars':np.tile(s.view('u4'),(1500,1)),
            'pilot_time':np.zeros((1500,6),dtype='u2')}
