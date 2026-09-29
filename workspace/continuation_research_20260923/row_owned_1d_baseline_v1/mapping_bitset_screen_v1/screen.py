"""Fixed four-mapping host feasibility screen. No products, solves or native calls."""
import os
for _key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[_key]='1'
import argparse,hashlib,io,json,platform,sys,types
from pathlib import Path
import numpy as np
import scipy
from scipy import sparse
from scipy.sparse.csgraph import reverse_cuthill_mckee
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[1]
OLD=BASE/'concurrent_halo_feasibility_v1'
CPU=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
SOURCE=ROOT/'continuation_research_20260911/temporal_source_v1/validation_v2/evidence-v1/frame-997'
NAMES=('current_random','original','rcm','geometric_rcb')
PINS={
 'H32':(CPU/'inputs/h32_csr.npz','762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
 'permutation':(CPU/'inputs/permutation.npz','0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'),
 'H64':(SOURCE/'source_hessian_csr.npz','7c86bb624513cacbbeb9a4dfff438d2a5530e6b11117218474bdd55759f43025'),
 'geometry':(SOURCE/'source_vectors.npz','2396bc57d83458453b5bcbb19923f9f82f44c655bbc5b05ef09bd57fcd943946'),
 'source_validation':(SOURCE/'validation.json','97883bd722ca02a89ab440a4f409933b0ca4963d8f7bd13c41fed5145a5166c1'),
 'current_candidate':(BASE/'vector_fill_source_v1/candidate-v1/manifest.json','c5111de19694d375f8fe5c079a6e7875f0bdbac0e29ed627f7fb82a9066e81fd'),
 'current_initializers':(BASE/'vector_fill_source_v1/candidate-v1/initializer-manifest.json','da63064fa76b12dffc4ba43d860da480e9c508ee84fb8b783850fde1d3802aab'),
 'memory':(BASE/'strict_full_progress_compile_v1/attempt-v1/retrieved/memory.json','a7f6a25db604729360f67913ff2de8ca4ef73c582b918363f80b8a6a7016041d'),
 'compile_receipt':(BASE/'strict_full_progress_compile_v1/attempt-v1/retrieved/retrieval-manifest.json','0c12b5d27e3cac11a166db585fd9a83b3ce1dcd3460c7047ef21c7eda5bc5208'),
 'old_result':(OLD/'result-v1/result.json','9b848fe1a4d5fc7e67d5cc8d2306f8fdb8ca508420c6c6ef2a4d7119a8e36e75'),
 'schedule_source':(OLD/'schedule.py','1564646891d65517ec0e1b263a1d009906d77932e348ca7c65f55e8315a6ee79'),
}
SOURCES=('PLAN.md','screen.py','prepare.py','test_screen.py')

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular file')
    a=path.stat();need(a.st_size<=64*1024**2,'Bounded read');raw=path.read_bytes();b=path.stat()
    need((a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns) and len(raw)==a.st_size,'Stable read');return raw
def save(path,obj):
    with Path(path).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n')
def versions():return dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)
def parent():
    path,digest=PINS['schedule_source'];raw=read(path);need(ident(raw)['sha256']==digest,'Pinned schedule source')
    m=types.ModuleType('qualified_schedule');m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m

def raw_hash(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def csr_id(h):return {n:dict(dtype=str(getattr(h,n).dtype),shape=list(getattr(h,n).shape),sha256=raw_hash(getattr(h,n))) for n in ('data','indices','indptr')}
def permute(h,p):
    n=h.shape[0];need(p.dtype==np.dtype('i8') and p.shape==(n,) and np.array_equal(np.sort(p),np.arange(n)),'Permutation bijection')
    inv=np.empty(n,dtype='i8');inv[p]=np.arange(n)
    out=h[p,:][:,p].tocsr();out.sort_indices();back=out[inv,:][:,inv].tocsr();back.sort_indices()
    need(np.array_equal(h.indptr,back.indptr) and np.array_equal(h.indices,back.indices) and np.array_equal(h.data.view('u4'),back.data.view('u4')),'All coordinate/coefficient bits round-trip')
    return out,inv

def geometric_rcb(xyz,origin,cell,ids,w,h):
    n=w*h*3;need(xyz.shape==(n,3) and ids.shape==(n,) and np.isfinite(xyz).all(),'Geometry shapes/finiteness')
    need(np.array_equal(cell,np.diag(np.diag(cell))) and np.all(np.diag(cell)>0),'Orthorhombic source box')
    f=np.mod((xyz-origin)/np.diag(cell),1.0);out=np.empty(n,dtype='i8')
    def split(rows,x,y,nx,ny):
        need(len(rows)==3*nx*ny,'Balanced geometric atom count')
        if nx==ny==1:
            out[3*(y*w+x):3*(y*w+x+1)]=rows[np.argsort(ids[rows],kind='stable')];return
        axis=int(np.argmax(np.ptp(f[rows],axis=0)))
        ordered=rows[np.lexsort((ids[rows],f[rows,axis]))]
        if nx>=ny and nx>1:
            cut=nx//2;at=3*cut*ny;split(ordered[:at],x,y,cut,ny);split(ordered[at:],x+cut,y,nx-cut,ny)
        else:
            cut=ny//2;at=3*nx*cut;split(ordered[:at],x,y,nx,cut);split(ordered[at:],x,y+cut,nx,ny-cut)
    split(np.arange(n,dtype='i8'),0,0,w,h);return out

def mapping(name,h,oldp,xyz,origin,cell,ids,w,height):
    if name=='current_random':return oldp.copy()
    if name=='original':return np.arange(h.shape[0],dtype='i8')
    if name=='rcm':
        pattern=h.copy();pattern.data=np.ones(pattern.nnz,dtype='i1')
        return reverse_cuthill_mckee(pattern,symmetric_mode=True).astype('i8')
    need(name=='geometric_rcb','Fixed mapping label');return geometric_rcb(xyz,origin,cell,ids,w,height)

def mask(bits):
    a=np.zeros(((len(bits)+31)//32)*32,dtype='u1');a[:len(bits)]=bits
    return np.packbits(a,bitorder='little').view('<u4').copy()
def bit(words,j):return (int(words[j//32])>>(j%32))&1

def scan(local,far,base,values,extent):
    """Ascending membership scan, no popcount/rank search or hardware assumption."""
    incoming=np.bitwise_or(local,far);at=0;rank=int(base);targets=[];kept=[];forward=[]
    for j in range(extent):
        if bit(incoming,j):
            need(at<len(values),'Input packet not truncated')
            if bit(local,j):targets.append(rank);kept.append(values[at].copy())
            if bit(far,j):forward.append(values[at].copy())
            at+=1
        if bit(local,j):rank+=1
    need(at==len(values),'Input packet has no extra words')
    for j in range(extent,len(local)*32):need(not bit(local,j) and not bit(far,j),'Zero bitset tail')
    rhs=values.shape[1]
    return np.asarray(targets,dtype='i4'),np.asarray(kept,dtype='u4').reshape(-1,rhs),np.asarray(forward,dtype='u4').reshape(-1,rhs)

def bitsets(s):
    words=(s.row+31)//32
    local=np.zeros((s.o,s.h,words),dtype='<u4');far=np.zeros((s.o,s.h+1,words),dtype='<u4')
    rank=np.zeros((s.o,s.h+1),dtype='<u2');rx=np.zeros((s.o,s.h-1),dtype='<u2');tx=np.zeros((s.o,s.h+1),dtype='<u2')
    checked=0;transit=0
    for owner in range(s.o):
        y=owner//s.w;counts=s.demand[owner].reshape(s.h,s.row).sum(axis=1)
        rank[owner,1:]=np.cumsum(counts)
        for sy in range(s.h):
            d=s.demand[owner,sy*s.row:(sy+1)*s.row];local[owner,sy]=mask(d)
            f=np.zeros(s.row,dtype=bool)
            if sy!=y:
                columns=s.needsets[owner,sy];a=s.actions[owner,sy]
                f[columns[(a&0x8000)!=0]-sy*s.row]=True
                need(np.array_equal(np.flatnonzero(d|f)+sy*s.row,columns),'Incoming union exactly local OR farther')
                rx[owner,sy if sy<y else sy-1]=len(columns)
                far[owner,sy]=mask(f);tx[owner,sy]=int(f.sum())
                values=np.column_stack((columns.astype('u4')+0x3f000000,columns.astype('u4')+0x40000000))
                targets,kept,forward=scan(local[owner,sy],far[owner,sy],rank[owner,sy],values,s.row)
                useful=(a&0x7fff)!=0;fw=(a&0x8000)!=0
                need(np.array_equal(targets,(a[useful]&0x7fff).astype('i4')-1) and np.array_equal(kept,values[useful]) and np.array_equal(forward,values[fw]),'Bitset rank/scatter/forward equals all action entries')
                checked+=len(a);transit+=int((~useful).sum())
            else:
                for state,index in ((0,sy),(1,s.h)):
                    q=s.request(owner,1,0,True,state);f=np.zeros(s.row,dtype=bool)
                    if q is not None:f[q[2]-sy*s.row]=True
                    far[owner,index]=mask(f);tx[owner,index]=int(f.sum())
        need(int(rank[owner,-1])==len(s.cols[owner]),'Compact final rank')
    arrays=dict(local_masks=local,farther_masks=far,local_rank_prefix=rank,incoming_counts=rx,outgoing_counts=tx)
    size=sum(a.nbytes//s.o for a in arrays.values())
    return arrays,dict(all_action_entries_checked=checked,transit_entries_checked=transit,bytes_per_PE=size,
        membership_position_bound_per_PE=(s.h-1)*s.row+s.row+2*s.row,
        all_transcoded_bits_equal=True,popcount_or_ctz_required=False,superlinear_rank_search=False)

def memory_base(memory):
    records=[r for r in memory['images'] if Path(r['file']).parent.as_posix()=='bin']
    need(len(records)==1000 and memory['stored_compute_images']==1000,'All current full solver compute images')
    rows=[]
    for r in records:
        sec={a['name']:a['bytes'] for a in r['allocated_low_sections']};end=max(a['address']+a['bytes'] for a in r['allocated_low_sections'])
        rows.append(dict(end=end,text=sec.get('.text',0),task=sec.get('.task_table',0)))
    base=max(r['end'] for r in rows)-12000-(6*1310+16)
    return dict(conservative_other_allocation=base,old_CAP=1310,old_CSR_payload=6*1310+16,
        old_global_vector=12000,max_current_low_end=max(r['end'] for r in rows),
        text_min=min(r['text'] for r in rows),text_max=max(r['text'] for r in rows),task_bytes_max=max(r['task'] for r in rows))

def census(s,tablebytes,cap,base,rhs):
    old=s.census(rhs);rows=[]
    for a in old['per_pe']:
        slots=a['compact_slots'];exchange=4*rhs*slots+4*((slots+31)//32)+4*rhs*s.row+16*(1+rhs*a['max_packet_entries'])+128+tablebytes
        proxy=base['conservative_other_allocation']+(6*cap+16)+exchange
        rows.append(dict(owner=a['owner'],compact_slots=slots,action_table_exchange_bytes=a['proposed_exchange_bytes'],
            bitset_exchange_bytes=exchange,uniform_CSR_bytes=6*cap+16,static_proxy=proxy,static_proxy_plus4096=proxy+4096))
    scalar=dict(rhs=rhs,payload_words=old['payload_words'],header_words=old['header_words'],total_link_words=old['total_link_words'],
        exact_allgather_words=old['exact_allgather_payload_words'],link_word_reduction=1-old['link_word_ratio'],
        horizontal_messages=old['horizontal_messages'],vertical_messages=old['vertical_messages'],
        all_possible_vertical_messages=s.w*s.h*(s.h-1),empty_vertical_messages=s.w*s.h*(s.h-1)-old['vertical_messages'],
        union_nonempty_mean=old['vertical_union_fraction_mean'],union_all_possible_mean=(old['payload_words']/rhs-s.row*s.o*(s.w-1)/s.w)/(s.w*s.h*(s.h-1)*s.row),
        full_source_row_packets=old['full_source_row_packets'],stages=old['stages_per_pe'],global_barriers=0,
        compact_slots_min=min(a['compact_slots'] for a in rows),compact_slots_median=float(np.median([a['compact_slots'] for a in rows])),compact_slots_max=max(a['compact_slots'] for a in rows),
        max_bitset_exchange_bytes=max(a['bitset_exchange_bytes'] for a in rows),max_action_exchange_bytes=old['max_exchange_bytes'],
        proxy_plus4096_max=max(a['static_proxy_plus4096'] for a in rows),proxy_plus4096_exceeds48128=sum(a['static_proxy_plus4096']>48128 for a in rows),
        compiled_fit=False,RHS2_fullsolver_fit=False,per_PE=rows)
    return scalar

def initializers(h,cap):
    out=[]
    for owner in range(h.shape[0]//3):
        lo,hi=map(int,(h.indptr[owner*3],h.indptr[owner*3+3]));nnz=hi-lo
        values=np.zeros(cap,dtype='<f4');cols=np.zeros(cap,dtype='<u2');values[:nnz]=h.data[lo:hi];cols[:nnz]=h.indices[lo:hi]
        ptr=(h.indptr[owner*3:owner*3+4]-lo).astype('<u4')
        out.append(dict(owner=owner,nnz=nnz,csr_values=raw_hash(values),csr_columns=raw_hash(cols),csr_rowptr=raw_hash(ptr)))
    return out

def compact_initializers(h,cap,tables,w,height):
    """Replace each existing u16 CSR column by its offline compact-slot index."""
    n=w*height*3;row=w*3;words=(row+31)//32
    masks=tables['local_masks'];prefix=tables['local_rank_prefix']
    need(masks.dtype==np.dtype('<u4') and masks.shape==(w*height,height,words) and
         prefix.dtype==np.dtype('<u2') and prefix.shape==(w*height,height+1),'Compact initializer mask/rank ABI')
    out=[];checked=0
    for owner in range(w*height):
        global_columns=[]
        for sy in range(height):
            need(int(prefix[owner,sy])==len(global_columns),'Each source-row compact rank prefix')
            global_columns.extend(sy*row+j for j in range(row) if bit(masks[owner,sy],j))
            for j in range(row,words*32):need(not bit(masks[owner,sy],j),'Mask tail must be zero')
        need(int(prefix[owner,-1])==len(global_columns),'Final compact rank prefix')
        global_columns=np.asarray(global_columns,dtype='u2')
        lo,hi=map(int,(h.indptr[owner*3],h.indptr[owner*3+3]));columns=h.indices[lo:hi]
        slots=np.searchsorted(global_columns,columns)
        need(np.all(slots<len(global_columns)),'Every CSR column has a compact slot')
        need(np.array_equal(global_columns[slots],columns),'Mask-rank inverse exactly recovers every mapped global CSR column')
        need(hi-lo<=cap and len(global_columns)<=n<65536,'Compact u16/CAP bound')
        values=np.zeros(cap,dtype='<f4');stored=np.zeros(cap,dtype='<u2')
        values[:hi-lo]=h.data[lo:hi];stored[:hi-lo]=slots.astype('<u2')
        ptr=(h.indptr[owner*3:owner*3+4]-lo).astype('<u4');checked+=hi-lo
        out.append(dict(owner=owner,nnz=hi-lo,compact_slots=len(global_columns),
            csr_values=raw_hash(values),csr_columns=raw_hash(stored),csr_rowptr=raw_hash(ptr)))
    need(checked==h.nnz,'Every coefficient has a proven compact address')
    return out,dict(compact_column_entries_checked=checked,CSR_column_storage='u16 compact slot, not global column',
        column_payload_bytes_unchanged=True,extra_runtime_global_ID_table=False,
        rank_lookup_per_nonzero=False,future_compiled_initializer_proof_required=True)

def load_inputs(plan):
    raw={}
    for name,e in plan['inputs'].items():
        b=read(e['path']);need(ident(b)==e['identity'],'Pinned input '+name);raw[name]=b
    h=sparse.load_npz(io.BytesIO(raw['H32']));h64=sparse.load_npz(io.BytesIO(raw['H64']))
    need(h.dtype==np.dtype('f4') and h.shape==(3000,3000) and h.nnz==1259670 and h.has_canonical_format and h.has_sorted_indices and np.isfinite(h.data).all(),'Exact current canonical H32')
    need((h-h.T).nnz==0 and np.array_equal(h.indptr,h64.indptr) and np.array_equal(h.indices,h64.indices) and np.array_equal(h.data.view('u4'),h64.data.astype('f4').view('u4')),'Original represented symmetry/source cast')
    v=json.loads(raw['source_validation']);need(v['status']=='PASS_SOURCE_FRAME' and v['failed_gates']==[],'Qualified source geometry')
    for name,key in (('H64','source_hessian_csr.npz'),('geometry','source_vectors.npz')):need(v['outputs'][key]==ident(raw[name]),'Qualified source output join')
    with np.load(io.BytesIO(raw['geometry']),allow_pickle=False) as z:
        ids=z['atom_ids'].copy();xyz=z['raw_atom_values'][:,3:6].copy();cell=z['cell'].copy();origin=z['box_origin'].copy();periodic=z['periodic'].copy()
    need(ids.dtype==np.dtype('i8') and np.array_equal(ids,np.arange(1,3001)) and xyz.dtype==np.dtype('f8') and xyz.shape==(3000,3) and np.all(periodic==1),'Exact original coordinate IDs/geometry')
    need(np.array_equal(origin,np.zeros(3)) and np.array_equal(cell,np.eye(3)*31.0430456),'Exact fixed periodic box')
    with np.load(io.BytesIO(raw['permutation']),allow_pickle=False) as z:oldp=z['new_to_old'].copy();inv=z['old_to_new'].copy()
    need(np.array_equal(oldp,np.random.Generator(np.random.PCG64(0)).permutation(3000)) and np.array_equal(inv[oldp],np.arange(3000)),'Exact inherited random control')
    current,_=permute(h,oldp);init=json.loads(raw['current_initializers']);candidate=json.loads(raw['current_candidate'])
    need(candidate['source_matrix_sha256']==PINS['H32'][1] and candidate['permutation_sha256']==PINS['permutation'][1] and candidate['initializer_manifest']['sha256']==ident(raw['current_initializers'])['sha256'],'Current native baseline source join')
    tiles=initializers(current,1310);need(len(init['tiles'])==1000,'Full current initializer inventory')
    for a,b in zip(tiles,init['tiles']):
        need(a['owner']==b['owner'],'Current source owner')
        for n in ('csr_values','csr_columns','csr_rowptr'):need(a[n]==b['arrays'][n]['sha256'],'All current baseline coefficient/coordinate bits')
    receipt=json.loads(raw['compile_receipt']);need(receipt['files']['memory.json']==ident(raw['memory']),'Exact compile receipt-memory join')
    return h,oldp,xyz,origin,cell,ids,json.loads(raw['memory']),json.loads(raw['old_result'])

def run(plan_path,plan_sha,output):
    planraw=read(plan_path);need(ident(planraw)['sha256']==plan_sha,'Explicit prospective plan SHA');plan=json.loads(planraw)
    need(plan['versions']==versions() and plan['names']==list(NAMES) and plan['wall_seconds']==120,'Frozen versions/four-case scope')
    for n,e in plan['sources_and_tests'].items():need(ident(read(HERE/n))==e,'Frozen source/test '+n)
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Exclusive local output');output.mkdir()
    save(output/'intent.json',dict(plan_sha256=plan_sha,plan=plan,new_solver_trajectories=0))
    try:
        h,oldp,xyz,origin,cell,ids,memory,oldresult=load_inputs(plan);pm=parent();base=memory_base(memory);cases=[];active_case=None
        for name in NAMES:
            active_case=name;folder=output/name;folder.mkdir()
            save(folder/'intent.json',dict(name=name,case_index=list(NAMES).index(name),case_denominator=4,plan_sha256=plan_sha))
            p=mapping(name,h,oldp,xyz,origin,cell,ids,40,25);mapped,inv=permute(h,p)
            counts=np.diff(mapped.indptr.reshape(-1) [::3]);need(counts.shape==(1000,),'Every three-row group')
            cap=int(counts.max());d=np.zeros((1000,3000),dtype=bool)
            for owner in range(1000):d[owner,mapped.indices[mapped.indptr[owner*3]:mapped.indptr[owner*3+3]]]=True
            s=pm.Schedule(d,40,25);dag=pm.dependency_dag(s);tables,transcode=bitsets(s)
            models=[];censuses=[]
            for rhs in (1,2):
                c=census(s,transcode['bytes_per_PE'],cap,base,rhs);censuses.append(c)
                if name=='current_random':
                    prior=oldresult['censuses'][rhs-1]
                    need(c['total_link_words']==prior['total_link_words'] and c['max_action_exchange_bytes']==prior['max_exchange_bytes'],'Reproduce retained current control structural counts')
                values=np.arange(s.n*rhs,dtype='u4').reshape(s.n,rhs)+np.uint32(0x3f000000);values[0]=0x80000000;values[-1]=0
                for order in (False,True):models.append(pm.Simulation(s,rhs).run(values,1,order))
            arrays=dict(permutation_new_to_old=p,permutation_old_to_new=inv,**tables)
            arrays['demand_bits_little']=np.packbits(s.demand,axis=1,bitorder='little')
            with (folder/'tables.npz').open('xb') as f:np.savez_compressed(f,**arrays)
            csr=initializers(mapped,cap);save(folder/'global-csr-identities.json',csr)
            compact,compactproof=compact_initializers(mapped,cap,tables,40,25)
            for a,b in zip(csr,compact):
                need(a['csr_values']==b['csr_values'] and a['csr_rowptr']==b['csr_rowptr'],'Only column addressing representation changes')
            save(folder/'compact-csr-identities.json',compact)
            promote=all(c['link_word_reduction']>=.25 for c in censuses) and censuses[0]['proxy_plus4096_exceeds48128']==0
            row=dict(name=name,permutation_sha256=raw_hash(p),inverse_sha256=raw_hash(inv),canonical_CSR=csr_id(mapped),
                complete_coefficient_coordinate_equivalence=True,CAP=cap,group_nnz_min=int(counts.min()),group_nnz_mean=float(counts.mean()),group_nnz_max=cap,
                group_nnz_max_over_mean=float(cap/counts.mean()),csr_uniform_bytes_per_PE=6*cap+16,
                tables=ident(read(folder/'tables.npz')),array_identities={n:dict(dtype=str(a.dtype),shape=list(a.shape),sha256=raw_hash(a)) for n,a in arrays.items()},
                global_csr_identities=ident(read(folder/'global-csr-identities.json')),
                compact_csr_identities=ident(read(folder/'compact-csr-identities.json')),compact_column_proof=compactproof,
                transcode=transcode,dependency_dag=dag,models=models,censuses=censuses,
                passes_prospective_structural_admission=bool(promote),native_admission_automatic=False)
            save(folder/'result.json',row);cases.append(row)
        for n,e in plan['sources_and_tests'].items():need(ident(read(HERE/n))==e,'Source/test unchanged at end')
        for e in plan['inputs'].values():need(ident(read(e['path']))==e['identity'],'Input unchanged at end')
        need(ident(read(plan_path))['sha256']==plan_sha,'Plan unchanged at end')
        result=dict(status='PASS_FIXED_MAPPING_BITSET_HOST_SCREEN_ONLY',plan_sha256=plan_sha,names=list(NAMES),cases=cases,linked_memory_reference=base,
            resources={'colors':[0,1,2,3,4,5,6,8],'rx_queues':[2,4,5,6],'tx_queues':[2,3,4,5],'tasks':[14,15,16],'send_DSR':2,'receive_DSR':3,'send_UT':2},
            compiled_fit=False,RHS2_fullsolver_fit=False,native_execution=False,new_solver_trajectories=0,performance_claimed=False)
        save(output/'result.json',result);print(json.dumps({'status':result['status'],'cases':[dict(name=a['name'],CAP=a['CAP'],admission=a['passes_prospective_structural_admission']) for a in cases]}))
    except BaseException as e:
        save(output/'failure.json',dict(status='FAIL_FIXED_MAPPING_HOST_SCREEN',error=repr(e),
            active_case=locals().get('active_case'),completed_cases=[a['name'] for a in locals().get('cases',[])],case_denominator=4));raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--plan-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.plan,a.plan_sha256,a.output)
