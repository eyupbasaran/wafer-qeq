"""Fixed 1D accuracy-only readback ABI; no SDK, computation, or external custody."""
import hashlib
import io
import json
from pathlib import Path
import zipfile
import numpy as np

W,H,N=40,25,3000
CANDIDATE_SHA='f8b1676b7cdabbecae0936ae4f26786a7f35a429f7df3cc4c7518197182caa76'
MATRIX_ARCHIVE_SHA='5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a'
Q_ARCHIVE_ID=dict(bytes=31499,sha256='96eb21d4a629737b18de104b339ade6f3b5be8739832bfbde7a7f84c4f63f5df')
Q55_SHA='91f299b230956943cda304be160f6c5a0ffda9986e9d772410aa09e43147d5aa'
SAMPLES=()  # Eight costly optional replicas intentionally omitted in v2.
COMMON={'input_bits':(3,'u4'),'output_bits':(3,'u4'),'run_config':(2,'u4'),
        'status':(16,'u4'),'time_words':(6,'u2'),'precheck_result':(3,'u4'),
        'ready_result':(3,'u4'),'done_result':(3,'u4')}
PREFIX={'csr_values':(16,'u4'),'csr_columns':(16,'u2'),'csr_rowptr':(4,'u4')}
POISON=np.uint32(0xdeadbeef)

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path,limit):
    path=Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Bounded regular file: '+str(path))
    return path.read_bytes()

def closed_json(raw):
    def pairs(items):
        out={}
        for k,v in items:need(k not in out,'Duplicate JSON key');out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs)

def arrays(raw,names,limit=2*1024**2):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        need(len(entries)==len(names) and {v.filename for v in entries}=={n+'.npy' for n in names},'Closed NPZ keys')
        need(sum(v.file_size for v in entries)<=limit,'Uncompressed NPZ bound')
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {n:z[n].copy() for n in names}

def load_q(path):
    raw=read(path,100000);need(identity(raw)==Q_ARCHIVE_ID,'Exact original three-checkpoint input archive')
    a=arrays(raw,('q48','q54','q55'),40000);q=a['q55']
    need(q.shape==(N,) and q.dtype==np.dtype('<u4') and identity(q.tobytes())['sha256']==Q55_SHA,'Exact q55 words')
    regular(q)
    return q.reshape(H,W,3).copy()

def regular(bits):
    mag=bits&np.uint32(0x7fffffff)
    need(np.all((bits&np.uint32(0x7f800000))!=np.uint32(0x7f800000))
         and np.all((mag==0)|(mag>=np.uint32(0x00800000))),'Finite normal-or-zero FP32 words')

def read_plan():
    out=[]
    def add(stage,name,extent,kind,x=0,y=0,w=W,h=H):
        key=stage+'_'+name if name!='global_q' else 'final_global_q_%02d_%02d'%(x,y)
        out.append(dict(key=key,symbol=name,extent=extent,kind=kind,x=x,y=y,width=w,height=h))
    add('initial','status',16,'u4')
    for n,(e,k) in PREFIX.items():add('initial',n,e,k)
    for n in ('input_bits','run_config','output_bits'):add('prepared',n,*COMMON[n])
    for n,(e,k) in COMMON.items():add('final',n,e,k)
    for n,(e,k) in PREFIX.items():add('final',n,e,k)
    add('final','profile_words',25,'u2')
    for x,y in SAMPLES:add('final','global_q',N,'u4',x,y,1,1)
    return out

PLAN=read_plan()
SPEC={r['key']:r for r in PLAN}

def decode(wire,row):
    e,w,h=row['extent'],row['width'],row['height']
    need(wire.dtype==np.dtype('u4') and wire.shape==(e*w*h,),'Widened wire ABI')
    out=wire.reshape(h,w,e,order='F').copy()
    if row['kind']=='u2':out=(out&np.uint32(65535)).astype('u2')
    return out

def load_prefixes(path,sha):
    raw=read(path,300000);need(identity(raw)['sha256']==sha,'Frozen matrix-prefix fixture')
    p=arrays(raw,PREFIX,200000)
    for n,(e,k) in PREFIX.items():need(p[n].shape==(H,W,e) and p[n].dtype==np.dtype(k),'Prefix fixture ABI '+n)
    need(np.all(p['csr_rowptr'][:,:,0]==0) and np.all(p['csr_rowptr'][:,:,3]<=1310),'Row pointer bounds')
    need(int(p['csr_rowptr'][:,:,3].sum())==1259670,'Frame997 total terms')
    return p

def check_capture(c,q,prefix):
    need(set(c)==set(SPEC),'Closed 19-read capture inventory')
    for n,r in SPEC.items():
        need(c[n].shape==(r['height'],r['width'],r['extent']) and c[n].dtype==np.dtype(r['kind']),'Readback ABI '+n)
    need(q.shape==(H,W,3) and q.dtype==np.dtype('u4'),'Input ABI')
    need(np.all(c['initial_status']==0),'Cold status before first upload')
    config=np.zeros((H,W,2),dtype='u4');config[:,:,0]=1
    need(np.array_equal(c['prepared_input_bits'],q) and np.array_equal(c['final_input_bits'],q),'Exact input upload and final echo')
    need(np.array_equal(c['prepared_run_config'],config) and np.array_equal(c['final_run_config'],config),'Epoch1 mode0')
    need(np.all(c['prepared_output_bits']==POISON),'Prestart poison echo')
    for stage in ('initial','final'):
        for n in PREFIX:need(np.array_equal(c[stage+'_'+n],prefix[n]),'Resident matrix prefix '+stage+' '+n)
    status=np.zeros((H,W,16),dtype='u4')
    status[:]=[1,1,0,5,1,0,1,1,1,3,0,1,0,0,3,1]
    status[:,:,10]=prefix['csr_rowptr'][:,:,3];status[24,39,12:14]=1
    need(np.array_equal(c['final_status'],status),'Exact all-PE success counters')
    for n,v in [('precheck_result',[1.,0.,0.]),('ready_result',[1000.,1000.,0.]),('done_result',[1000.,1000.,0.])]:
        want=np.array(v,dtype='f4').view('u4')
        need(np.all(c['final_'+n]==want),'Exact collective words '+n)
    canonical=q.ravel().copy();canonical[(canonical&np.uint32(0x7fffffff))==0]=0
    for x,y in SAMPLES:need(np.array_equal(c['final_global_q_%02d_%02d'%(x,y)].ravel(),canonical),'Sampled full gather replica')
    import timestamps
    timestamps.intervals(c['final_profile_words'])
    regular(c['final_output_bits']);need(not np.any(c['final_output_bits']==POISON),'No remaining output poison')
    times=c['final_time_words'].copy();root=times[24,39].copy();times[24,39]=0
    need(np.all(times==0),'Timestamps only at bottom-right root')
    t0=sum(int(root[j])<<(16*j) for j in range(3));t1=sum(int(root[j+3])<<(16*j) for j in range(3))
    need(t1>t0,'Positive root interval without observed counter wrap')
    return dict(status='PASS_1D_SAMPLED_PROTOCOL_ONLY',output_words=3000,owners=1000,
        gather_replica_samples=[],gather_replica_reads=0,omitted_optional_replica_reads=8,complete_gather_verified=False,
        complete_runtime_matrix_persistence_verified=False,root_interval_cycles=t1-t0,
        timing_scope='before READY broadcast to before DONE broadcast; includes gather/row dots/finite-vector validation',
        matched_2d_performance_comparison_valid=False,external_receipt_and_ack_required=True,
        independent_numerical_audit_required=True,full_solver_qualified=False)
