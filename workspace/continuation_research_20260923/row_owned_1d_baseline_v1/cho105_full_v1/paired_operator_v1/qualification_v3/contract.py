"""ABI7 fixed input/protocol contract; no scientific product oracle."""
import hashlib, io, json, zipfile
from pathlib import Path
import numpy as np

W,H,N=7,5,105
CANDIDATE_SHA='9b0fb1812b3e11478edfd2344c4ffd295f9d6947c60f24584c75fdaad2c9ba02'
PARAMS=dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196)
POISON=np.uint32(0xdeadbeef)
# Pinned native IDLE literal; DONE publishes this phase before command unblock.
H_TERMINAL_PHASE=5
ABI={'csr_values':(196,'u4'),'csr_columns':(196,'u2'),'csr_rowptr':(4,'u4'),
    'input_bits':(6,'u4'),'run_config':(3,'u4'),'output_bits':(6,'u4'),
    'status':(18,'u4'),'operator_lifecycle':(4,'u4'),'precheck_result':(4,'u4'),
    'ready_result':(4,'u4'),'done_result':(4,'u4'),'global_q':(210,'u4'),
    'sum_input_bits':(2,'u4'),'sum_result_bits':(4,'u4'),'sum_status':(8,'u4')}
CSR=('csr_values','csr_columns','csr_rowptr')
FIXTURE=('input_bits','run_config','sum_input_bits')+CSR
H_READS=('input_bits','run_config','output_bits','status','operator_lifecycle',
    'precheck_result','ready_result','done_result','global_q')
S_READS=('sum_input_bits','sum_result_bits','sum_status','operator_lifecycle')

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path,limit):
    p=Path(path);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Bounded regular file '+str(p));return p.read_bytes()
def closed_json(raw):
    def pairs(items):
        out={}
        for k,v in items:need(k not in out,'Duplicate JSON key');out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs)
def arrays(raw,names,limit=2*1024**2):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows=z.infolist();need(len(rows)==len(names) and {v.filename for v in rows}=={n+'.npy' for n in names},'Closed NPZ keys')
        need(sum(v.file_size for v in rows)<=limit,'Bounded NPZ data')
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {n:z[n].copy() for n in names}
def regular(bits):
    m=np.asarray(bits,dtype='u4')&np.uint32(0x7fffffff)
    need(np.all((m==0)|((m>=0x00800000)&(m<0x7f800000))),'Finite normal or zero words')
def bits(values):return np.asarray(values,dtype='f4').view('u4')
def fixture_arrays(a):
    need(set(a)==set(FIXTURE),'Input-only fixture keys')
    for n in FIXTURE:
        extent,kind=ABI[n];shape=(H,W,extent) if n in CSR else (8,H,W,extent)
        need(a[n].shape==shape and a[n].dtype==np.dtype(kind),'Fixture shape/type '+n)
    for i in range(8):
        mask=(3,2,1,3)[i%4];mode=i//4
        need(np.all(a['run_config'][i]==np.array([i+1,mode,mask],dtype='u4')),'Fixed eight-call sequence')
        for lane in range(2):
            block=a['input_bits'][i,:,:,3*lane:3*lane+3]
            if mask&(1<<lane):regular(block)
            else:need(np.all(block==0x7fc0c0de),'Explicit inactive input poison')
        regular(a['sum_input_bits'][i])
    for offset in (0,4):need(np.array_equal(a['input_bits'][offset],a['input_bits'][offset+3]),'Repeat mask3 inputs')
    return a
def load_fixture(directory,sha):
    p=Path(directory);raw=read(p/'manifest.json',20000);need(identity(raw)['sha256']==sha,'Frozen input manifest')
    m=closed_json(raw);need(m['schema']=='cho105-paired-input-only-v1' and m['candidate_manifest_sha256']==CANDIDATE_SHA
        and m['expected_outputs_included'] is False and m['H_calls']==m['SUM_calls']==8,'Input-only component scope')
    raw=read(p/'driver-inputs.npz',400000);need(identity(raw)==m['archive'],'Frozen input archive')
    a=fixture_arrays(arrays(raw,FIXTURE))
    for n in FIXTURE:need(identity(a[n].tobytes())['sha256']==m['array_sha256'][n],'Input array '+n)
    return a,m
def row(stage,name):
    e,k=ABI[name];return dict(key=stage+'_'+name,symbol=name,extent=e,kind=k,x=0,y=0,width=W,height=H)
INITIAL=[row('initial',n) for n in ('status','operator_lifecycle','sum_status')+CSR]
H_PLAN=[[row('h%d'%i,n) for n in H_READS] for i in range(1,9)]
S_PLAN=[[row('s%d'%i,n) for n in S_READS] for i in range(1,9)]
FINAL=[row('final',n) for n in CSR]
PLAN=INITIAL+[r for i in range(8) for group in (H_PLAN[i],S_PLAN[i]) for r in group]+FINAL
SPEC={r['key']:r for r in PLAN}
D2H_WIRE_BYTES=sum(r['extent']*W*H*4 for r in PLAN)
H2D_WIRE_BYTES=8*W*H*(6+3+2)*4
def decode(wire,r):
    need(wire.dtype==np.dtype('u4') and wire.shape==(W*H*r['extent'],),'Exact widened wire extent')
    out=wire.reshape(H,W,r['extent'],order='F').copy()
    return (out&np.uint32(65535)).astype('u2') if r['kind']=='u2' else out
def check_initial(cap,a):
    for n in ('status','operator_lifecycle','sum_status'):need(np.all(cap['initial_'+n]==0),'Cold '+n)
    for n in CSR:need(np.array_equal(cap['initial_'+n],a[n]),'Initial complete CSR '+n)
def check_h(cap,a,i):
    stage='h%d'%(i+1);mask=(3,2,1,3)[i%4];width=2 if mask==3 else 1;mode=i//4
    for n in ('input_bits','run_config'):need(np.array_equal(cap[stage+'_'+n],a[n][i]),'H input echo '+n)
    life=np.array([i+1,i+1,i+1,0],dtype='u4');need(np.all(cap[stage+'_operator_lifecycle']==life),'Sequential retired H lifecycle')
    expected=np.zeros((H,W,18),dtype='u4');expected[:]=[1,1,0,H_TERMINAL_PHASE,i+1,mode,1,1,1,3*width,0,1,0,0,3*width,7,mask,width]
    expected[:,:,10]=a['csr_rowptr'][:,:,3]*width;expected[-1,-1,12:14]=1
    need(np.array_equal(cap[stage+'_status'],expected),'Exact all-PE H counters and guards')
    for n,v in [('precheck_result',[i+1,mode,mask,0]),('ready_result',[35,35*(i+1),35*mask,0]),('done_result',[35,35*(i+1),35*mask,0])]:
        need(np.all(cap[stage+'_'+n]==bits(v)),'All-PE H collective '+n)
    for lane in range(2):
        o=cap[stage+'_output_bits'][:,:,3*lane:3*lane+3]
        if mask&(1<<lane):regular(o)
        else:need(np.all(o==POISON),'Inactive output remains sentinel')
def check_sum(cap,a,i):
    stage='s%d'%(i+1)
    need(np.array_equal(cap[stage+'_sum_input_bits'],a['sum_input_bits'][i]),'SUM input echo')
    e=np.zeros((H,W,8),dtype='u4');e[:]=[1,1,0,i+1,35,0,1,7];e[-1,-1,5]=1
    need(np.array_equal(cap[stage+'_sum_status'],e),'All-PE SUM counters and root callback')
    need(np.all(cap[stage+'_operator_lifecycle']==np.array([i+1,i+1,i+1,0],dtype='u4')),'SUM leaves H lifecycle unchanged')
    o=cap[stage+'_sum_result_bits'];regular(o[:,:,:2]);need(np.all(o[:,:,2:]==bits([35,0])),'SUM census/error lanes')
def check_capture(cap,a):
    fixture_arrays(a);need(set(cap)==set(SPEC),'Closed 113-read capture')
    for n,r in SPEC.items():need(cap[n].shape==(H,W,r['extent']) and cap[n].dtype==np.dtype(r['kind']),'Raw capture ABI '+n)
    check_initial(cap,a)
    for i in range(8):check_h(cap,a,i);check_sum(cap,a,i)
    for n in CSR:need(np.array_equal(cap['final_'+n],a[n]),'Final complete CSR persistence '+n)
    return dict(status='PASS_ABI7_PROTOCOL_ONLY',H_calls=8,SUM_calls=8,all_PE_protocol_words=True,
        complete_CSR_persistence_verified=True,numerical_correctness_proven=False,native_execution_proven=False,
        performance_claimed=False,full_solver_qualified=False)
