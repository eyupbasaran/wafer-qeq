"""Fresh scalar timing fixture derived from the preserved qualified192 case.

No source solves, compiler, SDK or remote calls. Stable per-row local/remote
partition only; exact coefficient/value identities and owner schedule retained.
"""
from pathlib import Path
from fractions import Fraction
import hashlib,json
import numpy as np

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
PARENT=BASE/'generic_spmv_v1/host/evidence-v1/fixture.json'
PARENT_SHA='f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766'
NATIVE=BASE/'sdk_principal192_v1/host/evidence-v1/arrays.npz'
NATIVE_SHA='b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093'
SEQUENCE=((1,0,'s'),(2,1,'s'),(3,1,'t'),(4,1,'s'),(5,1,'t'),(6,0,'s'))
H2D=dict(config=5,run_config=2,owned_bits=3,csr_rowptr=4,csr_split=3,
         csr_value_bits=180,csr_slot_packed=90,send_peer_packed=20,
         send_group_ptr=41,send_entry=75,send_phase_ptr=13,
         recv_group_owner_packed=20,recv_group_start_packed=21,recv_phase_batches=12)
D2H={**{k:(v,'u4') for k,v in dict(staged_bits=105,halo_seen=4,recv_group_seen=2,
       phase_counters=48,status=8,error_history=8,spmv_counts=2,wrapper_status=12,
       time_words=6,cumulative_errors=1).items()},
     **{k:(3,'f4') for k in ('kernel_output','precheck_result','ready_result','done_result','final_collective')}}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def pack16(values,capacity):
    require(len(values)<=capacity and all(0<=int(v)<65536 for v in values),'packing')
    v=list(map(int,values))+[65535]*(2*((capacity+1)//2)-len(values))
    return [v[i]|(v[i+1]<<16) for i in range(0,len(v),2)]
def grid(a,extent,dtype='u4'):
    return np.asarray(a,dtype=dtype).reshape(8,8,extent)
def dyadic(n,e):
    return Fraction(int(n)<<int(e)) if e>=0 else Fraction(int(n),1<<-int(e))

def build():
    require(sha(PARENT)==PARENT_SHA and sha(NATIVE)==NATIVE_SHA,'parent identity')
    old=json.loads(PARENT.read_bytes())
    require(old['source']['device_nnz']==7180,'nnz')
    with np.load(NATIVE,allow_pickle=False) as z:native={k:z[k].copy() for k in z.files}
    static={k:[] for k in H2D if k not in ('owned_bits','run_config')}
    owners=[];expected_counts=[];row_nnz=[]
    for o in old['owners']:
        src=o['device_arrays'];slots=o['csr_combined_slots'];vals=o['csr_values_fp32_bits'];ptr=o['csr_rowptr']
        reordered=[];splits=[];local_count=0
        for row in range(3):
            ids=list(range(ptr[row],ptr[row+1]));local=[j for j in ids if slots[j]<3];remote=[j for j in ids if slots[j]>=3]
            reordered.extend(local+remote);splits.append(ptr[row]+len(local));local_count+=len(local);row_nnz.append(len(ids))
        require(sorted(reordered)==list(range(len(vals))),'every entry once')
        a={k:list(src[k]) for k in static if k!='csr_split'}
        a['csr_split']=splits
        a['csr_value_bits']=[vals[j] for j in reordered]+[0]*(180-len(vals))
        a['csr_slot_packed']=pack16([slots[j] for j in reordered],180)
        for k in static:
            require(len(a[k])==H2D[k],k);static[k].append(a[k])
        owners.append(dict(owner=o['owner'],owned_columns=o['owned_columns'],halo_columns=o['halo_columns'],
                           stable_entry_permutation=reordered,csr_split=splits))
        expected_counts.append([local_count,len(vals)-local_count])
    arrays={'input_'+k:grid(v,H2D[k]) for k,v in static.items()}
    arrays['row_nnz']=np.asarray(row_nnz,dtype='i4')
    arrays['gamma_depth']=np.maximum(34,2*arrays['row_nnz']+1).astype('i4')
    # Exact dyadic oracle is independently qualified by the native-bundle audit.
    for k in ('exact_sum_numerators','abs_sum_numerators','product_grid_exponents','global_rhs_bits'):
        arrays[k]=native[k]
    for label,rhs in (('s',0),('t',1)):
        bits=np.asarray(old['global_rhs_'+label+'_bits'],dtype='u4')
        require(np.array_equal(bits,native['global_rhs_bits'][:,rhs]),'global vector identity')
        arrays['input_owned_'+label]=bits.reshape(8,8,3).copy()
    for epoch,mode,label in SEQUENCE:
        pre=f'epoch_{epoch:02d}_'
        e={k:np.zeros((8,8,n),dtype=dtype) for k,(n,dtype) in D2H.items() if k!='time_words'}
        e['staged_bits'].fill(0xdeadbeef)
        e['kernel_output'].fill(np.float32(-12345.25))
        e['precheck_result'][:]=[epoch,mode,0]
        e['ready_result'][:]=[64,64*epoch,0];e['done_result'][:]=[64,64*epoch,0]
        bits=arrays['input_owned_'+label].ravel();rhs=0 if label=='s' else 1
        for oid,o in enumerate(old['owners']):
            y,x=divmod(oid,8);n,h,ns,ne,nr=o['device_arrays']['config']
            e['staged_bits'][y,x,:3]=bits[o['owned_columns']]
            e['wrapper_status'][y,x]=[1,epoch,2,0,int(x==7 and y==7),int(x==7 and y==7),1,1,1,mode,epoch,epoch]
            e['status'][y,x]=[1,epoch,12 if mode else 0,ns if mode else 0,nr if mode else 0,ne if mode else 0,h if mode else 0,0]
            if mode:
                e['staged_bits'][y,x,3:3+h]=bits[o['halo_columns']]
                for j in range(h):e['halo_seen'][y,x,j//32]|=np.uint32(1<<(j%32))
                for j in range(nr):e['recv_group_seen'][y,x,j//32]|=np.uint32(1<<(j%32))
                e['phase_counters'][y,x]=old['expected_phase_counters'][oid]
                e['spmv_counts'][y,x]=expected_counts[oid]
                expected=np.asarray(old['spmv_reference']['expected_bits']['combined_history'][oid],dtype='u4').reshape(3,2)
                e['kernel_output'][y,x]=expected[:,rhs].copy().view(np.float32)
        if mode:
            # Last phase's collective carries actual batch totals and errors.
            q=11
            totals=np.asarray(old['expected_phase_counters'],dtype='u4').reshape(64,12,4)[:,q,:].sum(axis=0)
            e['final_collective'][:]=[int(totals[1]),int(totals[2]),0]
        for k,v in e.items():arrays[pre+k]=v
        arrays[pre+'run_config']=np.tile(np.asarray([epoch,mode],dtype='u4'),(8,8,1))
    for row in range(192):
        for rhs in range(2):
            exact=dyadic(int(arrays['exact_sum_numerators'][row,rhs]),int(arrays['product_grid_exponents'][row,rhs]))
            scale=dyadic(int(arrays['abs_sum_numerators'][row,rhs]),int(arrays['product_grid_exponents'][row,rhs]))
            k=int(arrays['gamma_depth'][row]);bound=Fraction(k,2**24-k)*scale
            oid,lane=divmod(row,3)
            word=old['spmv_reference']['expected_bits']['combined_history'][oid][2*lane+rhs]
            value=np.asarray([word],dtype='u4').view('f4')[0]
            require(abs(Fraction(float(value))-exact)<=bound,'expected arithmetic violates fixed bound')
    meta=dict(schema='scalar-custom-timing-principal192-v1',status='PASS_OFFLINE_SCALAR_FIXTURE',
       parent_fixture_sha256=PARENT_SHA,native_oracle_arrays_sha256=NATIVE_SHA,
       geometry=dict(width=8,height=8,rows=192,rows_per_pe=3,phases=12),capacities=old['capacities'],
       h2d_extents=H2D,d2h_spec=D2H,sequence=[dict(epoch=e,mode=m,input=l) for e,m,l in SEQUENCE],
       source=old['source'],owners=owners,nnz=7180,
       numerical_contract=dict(bound='Exact dyadic error <= gamma_k times exact sum absolute products; k=max(34,2*row_nnz+1)',
          rationale='Conservative common bound for native gamma34 and scalar split multiply/add paths; no selected posthoc tolerance',
          expected_bits='Diagnostic separate-FP32 split order reference; numerical acceptance uses the exact bound',
          noops='Reset-only sentinel and state checks; no arithmetic result',
          scope='Principal192 diagnostic, no full-source QEq, solver or physical hardware claim'))
    require(sha(PARENT)==PARENT_SHA and sha(NATIVE)==NATIVE_SHA,'input changed')
    return meta,arrays

def main():
    out=HERE/'evidence-v1';out.mkdir()
    meta,arrays=build()
    with (out/'arrays.npz').open('xb') as f:np.savez_compressed(f,**arrays)
    meta.update(arrays_bytes=(out/'arrays.npz').stat().st_size,arrays_sha256=sha(out/'arrays.npz'),
                generator_sha256=sha(Path(__file__)),arrays={k:dict(shape=list(a.shape),dtype=a.dtype.str,raw_bytes=a.nbytes) for k,a in arrays.items()})
    with (out/'manifest.json').open('x') as f:json.dump(meta,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=meta['status'],manifest_sha256=sha(out/'manifest.json'),arrays_sha256=meta['arrays_sha256'],arrays_bytes=meta['arrays_bytes'])))

if __name__=='__main__':main()
