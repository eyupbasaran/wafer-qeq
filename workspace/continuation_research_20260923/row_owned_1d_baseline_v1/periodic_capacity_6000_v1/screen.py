"""Fixed two-sheet structural falsifier. Never evaluates a new H product or solve."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse,hashlib,io,json,platform,time,types
from pathlib import Path
import numpy as np
import scipy
from scipy import sparse
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[1]
OLD=BASE/'mapping_bitset_screen_v1'
SOURCE=ROOT/'continuation_research_20260911/temporal_source_v1'
PRIOR=BASE/'full_p2_host_control_v1'
PINS={
 'parent':(OLD/'screen.py','735a4e676d31ffcc3c85dda3dd3320a1fcb3ad2b2fbcbd6e6920ec82b0ad1354'),
 'schedule':(BASE/'concurrent_halo_feasibility_v1/schedule.py','1564646891d65517ec0e1b263a1d009906d77932e348ca7c65f55e8315a6ee79'),
 'old_plan':(OLD/'plan-v1.json','90311ebb5c0c278ff13e316d771507fd8a62a31d38522613db9207888e34930a'),
 'old_result':(OLD/'result-v1/result.json','a8b47831410b069fd7f40f4758c884e83fe2543e230e050791739cd8edee490d'),
 'old_audit':(OLD/'saved-audit-v1.json','454e3780b7108750b77b660314af292fcd62dc0e39bffe298f2cf7d045a19cf9'),
 'geometric_tables':(OLD/'result-v1/geometric_rcb/tables.npz','eadc108f3b4602dcdd3481dea2a11537eab91246bd630e61acd55b0fb7530541'),
 'raw_export':(SOURCE/'retrieved/exporter/waferqeq_1_997.wqeq','c7b2efb3073987776797c1deae73bc9a53683c8f18aa12eb2577a4f35ba28bd5'),
 'prior_plan':(PRIOR/'plan.json','4e009d3a5d6fbd3b02db618e6da73e628f63f69a336455e0cd08625cf6a43f84'),
 'prior_result':(PRIOR/'cases/fullrow-P2-neumaier-all/result.json','af4186dcf80bc49924b52c4b8012365dd8d20780eddd9400149880a483e75440'),
 'prior_vectors':(PRIOR/'cases/fullrow-P2-neumaier-all/vectors.npz','ab95a9a4527de0c958fbf591f28520d522820f4d67607390cc0c8b7da4b5440d'),
 'prior_audit':(PRIOR/'audit-result-v1.json','b217e7a30626050b7473b2155803f3ff63113610f124c3fd1f29ecd59d1774de'),
}

def need(v,s):
    if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
    p=Path(path);need(p.is_file() and not p.is_symlink(),'Regular input');a=p.stat();need(a.st_size<=64*1024**2,'Bounded input')
    raw=p.read_bytes();b=p.stat();need((a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns) and len(raw)==a.st_size,'Stable input');return raw
def save(path,v):
    with Path(path).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def archive(path,v):
    with Path(path).open('xb') as f:np.savez_compressed(f,**v)
def module(path,sha,name):
    raw=read(path);need(ident(raw)['sha256']==sha,'Pinned helper');m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def versions():return dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)

def raw_zero_pairs(raw,n,expected):
    found=False;ended=False;count=0;zeros=[];previous=(-1,-1)
    for line in io.StringIO(raw.decode('ascii')):
        need(len(line)<=2048,'Bounded export line');line=line.strip()
        if not found:
            if line=='offdiag tag_i tag_j dx dy dz value':found=True
            continue
        if line=='end':ended=True;break
        f=line.split();need(len(f)==6,'Six-field raw edge');i,j=int(f[0])-1,int(f[1])-1
        need(0<=i<j<n and (i,j)>previous,'Unique sorted source pairs');previous=(i,j)
        values=list(map(float,f[2:]));need(np.isfinite(values).all(),'Finite raw edge');count+=1
        if values[-1]==0.:zeros.append((i,j))
    need(found and ended and count==expected,'Complete raw edge inventory')
    return np.asarray(zeros,dtype='i8').reshape(-1,2)

def translation(x,i,j,lengths):
    raw=x[j]-x[i];m=-np.rint(raw/lengths).astype('i8');return raw+m*lengths,m

def lift(h,x,lengths):
    """Preserve source row term order and coefficient bits; only destination IDs change."""
    n=h.shape[0];need(sparse.isspmatrix_csr(h) and h.shape==(n,n) and x.shape==(n,3) and lengths.shape==(3,)
        and h.has_canonical_format and np.isfinite(h.data).all() and np.isfinite(x).all() and np.isfinite(lengths).all()
        and np.all(lengths>0) and np.all((x>=0)&(x<lengths)),'Canonical finite wrapped lift inputs')
    ptr=np.r_[h.indptr,h.indptr[1:]+h.nnz].astype('i4');cols=np.empty(2*h.nnz,dtype='i4')
    vals=np.tile(h.data,2);shiftmax=0
    for i in range(n):
        lo,hi=map(int,h.indptr[i:i+2]);j=h.indices[lo:hi];_,m=translation(x,i,j,lengths)
        need(np.all(np.abs(m)<=1),'Wrapped original image shifts');shiftmax=max(shiftmax,int(np.abs(m).max(initial=0)))
        for t in (0,1):cols[t*h.nnz+lo:t*h.nnz+hi]=j+((t+m[:,0])%2)*n
    out=sparse.csr_matrix((vals,cols,ptr),shape=(2*n,2*n));xyz=np.vstack((x,x+np.asarray([lengths[0],0.,0.])))
    return out,xyz,np.asarray([2*lengths[0],lengths[1],lengths[2]]),shiftmax

def lifted_zero_pairs(zeros,x,lengths):
    n=len(x);out=set()
    for i,j in zeros:
        _,m=translation(x,int(i),int(j),lengths)
        for t in (0,1):
            a=t*n+int(i);b=((t+int(m[0]))%2)*n+int(j);out.add(tuple(sorted((a,b))))
    need(len(out)==2*len(zeros),'Unique lifted zero edges');return np.asarray(sorted(out),dtype='i8').reshape(-1,2)

def complete_support(h,x,lengths,zeros,cutoff,guard=lambda:None,block=128):
    """Every directed pair is examined; temporary storage is O(block*N), not N²."""
    n=len(x);need(sparse.isspmatrix_csr(h) and h.shape==(n,n) and h.has_canonical_format
        and np.isfinite(h.data).all() and np.all(h.data!=0) and x.shape==(n,3) and np.isfinite(x).all()
        and lengths.shape==(3,) and np.isfinite(lengths).all() and 0<cutoff and np.all(lengths>2*cutoff)
        and 0<block<=128,'Unique-image canonical complete support premise')
    need(zeros.dtype==np.dtype('i8') and zeros.ndim==2 and zeros.shape[1]==2 and
        np.all(zeros[:,0]>=0) and np.all(zeros[:,0]<zeros[:,1]) and np.all(zeros[:,1]<n)
        and len({tuple(a) for a in zeros})==len(zeros),'Unique bounded zero-pair inventory')
    zmask=sparse.coo_matrix((np.ones(2*len(zeros),dtype=bool),
        (np.r_[zeros[:,0],zeros[:,1]],np.r_[zeros[:,1],zeros[:,0]])),shape=(n,n)).tocsr()
    support=h.copy();support.data=np.ones(h.nnz,dtype=bool)
    raw_directed=0;nearest=float('inf');minimum=float('inf')
    for lo in range(0,n,block):
        guard();hi=min(n,lo+block);d=x[None,:,:]-x[lo:hi,None,:];d-=np.rint(d/lengths)*lengths
        r2=d[:,:,0]*d[:,:,0]+d[:,:,1]*d[:,:,1];r2=r2+d[:,:,2]*d[:,:,2]
        diagonal=np.arange(lo,hi);r2[np.arange(hi-lo),diagonal]=np.inf
        nearest=min(nearest,float(np.min(np.abs(r2-cutoff*cutoff))));minimum=min(minimum,float(np.min(r2)))
        geometric=r2<=cutoff*cutoff;raw_directed+=int(geometric.sum())
        omitted=zmask[lo:hi].toarray();need(np.all(~omitted|geometric),'Every zero omission is a geometric edge')
        expected=geometric&~omitted;expected[np.arange(hi-lo),diagonal]=True
        need(np.array_equal(expected,support[lo:hi].toarray()),'Complete cutoff support including explicit zero omissions')
    need(nearest>1e-10 and minimum>1e-24 and raw_directed%2==0,'Stable cutoff and noncoincident atoms')
    return dict(unordered_pairs_examined=n*(n-1)//2,raw_half_edges=raw_directed//2,raw_zero_half_edges=len(zeros),
        nearest_cutoff_squared_margin=nearest,minimum_separation_squared=minimum,all_support_checked=True,temporary_pair_block=block)

def check_lift(original,lifted,x,xyz,lengths,biglengths,guard=lambda:None):
    n=len(x);error=0.;distance_error=0.
    need(original.dtype==lifted.dtype==np.dtype('f8'),'H64 lift proof uses actual float64 coefficients')
    need(lifted.nnz==2*original.nnz and np.array_equal(lifted.data.view('u8'),np.tile(original.data,2).view('u8')),'Exact copied H64 coefficient bits')
    for i in range(n):
        if i%64==0:guard()
        a,b=map(int,original.indptr[i:i+2]);j=original.indices[a:b];old,_=translation(x,i,j,lengths)
        for t in (0,1):
            lo,hi=map(int,lifted.indptr[t*n+i:t*n+i+2]);dest=lifted.indices[lo:hi]
            need(np.array_equal(dest%n,j),'Original term order/column identity')
            new,_=translation(xyz,t*n+i,dest,biglengths)
            error=max(error,float(np.abs(new-old).max(initial=0)))
            distance_error=max(distance_error,float(np.abs(np.sum(new*new,axis=1)-np.sum(old*old,axis=1)).max(initial=0)))
    need(error<=1e-11 and distance_error<=1e-11,'Fixed displacement/distance envelope')
    sortedh=lifted.copy();sortedh.sort_indices();transpose=sortedh.T.tocsr();transpose.sort_indices()
    need(np.array_equal(sortedh.indptr,transpose.indptr) and np.array_equal(sortedh.indices,transpose.indices)
        and np.array_equal(sortedh.data.view('u8'),transpose.data.view('u8')),'Bitwise symmetric lifted matrix')
    need(np.array_equal(sortedh.diagonal().view('u8'),np.tile(original.diagonal(),2).view('u8')),'Diagonal unchanged')
    return sortedh,dict(max_displacement_error=error,max_squared_distance_error=distance_error,coefficient_bits_copied=True,symmetry_and_diagonal_exact=True)

def fixed_mapping(p,width,height):
    n=width*height*3;need(p.dtype==np.dtype('i8') and p.shape==(n,) and np.array_equal(np.sort(p),np.arange(n)),'Original geometric bijection')
    out=np.empty((height,2*width,3),dtype='i8');old=p.reshape(height,width,3)
    out[:,:width]=old;out[:,width:]=old+n;return out.reshape(-1)

def link_peak(rx,width,height,rhs):
    loads=[];base=[];row=3*width
    for owner in range(width*height):
        y,x=divmod(owner,width);counts=np.insert(rx[owner].astype('i8'),y,0)
        if x:loads.append(3*x*rhs);base.append(3*x*rhs)
        if x<width-1:loads.append(3*(width-1-x)*rhs);base.append(3*(width-1-x)*rhs)
        for subset in (counts[:y],counts[y+1:]):
            if len(subset):loads.append(int((subset*rhs+(subset>0)).sum()));base.append(len(subset)*row*rhs)
    return dict(total_link_words=sum(loads),max_directed_link_words=max(loads),allgather_max_directed_link_words=max(base),
                maximum_same_link_ratio=max(a/b for a,b in zip(loads,base)),critical_path_cycles_known=False)

def prospective():
    inp={}
    for name,(path,sha) in PINS.items():
        pin=ident(read(path));need(pin['sha256']==sha,'Pinned '+name);inp[name]=dict(path=str(path),identity=pin)
    old=json.loads(read(PINS['old_plan'][0]))
    for name in ('H32','H64','geometry','source_validation','memory','compile_receipt','permutation'):
        item=old['inputs'][name];need(ident(read(item['path']))==item['identity'],'Frozen parent input '+name);inp[name]=item
    prior=json.loads(read(PINS['prior_plan'][0]));item=prior['inputs']['solver-inputs.npz']
    inp['solver_inputs']=dict(path=item['path'],identity={k:item[k] for k in ('bytes','sha256')})
    need(ident(read(item['path']))==inp['solver_inputs']['identity'],'Exact chi/B input')
    names=('PLAN.md','screen.py','test_screen.py','tests-v1/result.json','tests-v1/stdout.txt','tests-v1/stderr.txt')
    src={name:ident(read(HERE/name)) for name in names};need(json.loads(read(HERE/'tests-v1/result.json'))['passed'] is True,'Passed tiny tests')
    return dict(schema='fixed6000-periodic-two-sheet-capacity-v1',geometry=[80,25],source_geometry=[40,25],owned_rows=3,
        wall_seconds=120,cooperative_seconds=110,attempts=1,new_products=0,new_solves=0,new_mapping_searches=0,
        thresholds=dict(link_reduction_both_rhs=.25,extra_code_reserve=4096,static_gate=48128),sources=src,inputs=inp,versions=versions())

def run(plan_path,sha,output):
    started=time.monotonic();pr=read(plan_path);need(ident(pr)['sha256']==sha,'Prospective plan digest');plan=json.loads(pr)
    need(plan==prospective(),'Exact plan/source/input versions');output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Exclusive output');output.mkdir()
    save(output/'intent.json',dict(plan_sha256=sha,plan=plan));stage='admission'
    def guard():need(time.monotonic()-started<110,'Fixed cooperative110s bound')
    try:
        raw={k:read(v['path']) for k,v in plan['inputs'].items()}
        for k,v in raw.items():need(ident(v)==plan['inputs'][k]['identity'],'Input identity '+k)
        parent=module(*PINS['parent'],'capacity_parent');sched=module(*PINS['schedule'],'capacity_schedule')
        source=json.loads(raw['source_validation']);oldresult=json.loads(raw['old_result']);oldaudit=json.loads(raw['old_audit'])
        need(source['status']=='PASS_SOURCE_FRAME' and source['failed_gates']==[] and oldaudit['status']=='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT','Qualified source/structural evidence')
        need(source['inputs']['waferqeq_1_997.wqeq']==dict(size=len(raw['raw_export']),sha256=ident(raw['raw_export'])['sha256']),'Source export validation join')
        for name,key in (('H64','source_hessian_csr.npz'),('geometry','source_vectors.npz')):need(source['outputs'][key]==ident(raw[name]),'Source output join')
        h64=sparse.load_npz(io.BytesIO(raw['H64']));h32=sparse.load_npz(io.BytesIO(raw['H32']))
        need(h64.shape==h32.shape==(3000,3000) and h64.nnz==h32.nnz==1259670 and h64.dtype==np.dtype('f8') and h32.dtype==np.dtype('f4'),'Exact full source matrices')
        need(np.array_equal(h64.indptr,h32.indptr) and np.array_equal(h64.indices,h32.indices) and np.array_equal(h64.data.astype('f4').view('u4'),h32.data.view('u4')),'Exact source64-to-represented32 cast')
        with np.load(io.BytesIO(raw['geometry']),allow_pickle=False) as z:
            xyz=z['raw_atom_values'][:,3:6].copy();ids=z['atom_ids'];cell=z['cell'];origin=z['box_origin'];periodic=z['periodic']
        lengths=np.diag(cell).copy();need(np.array_equal(ids,np.arange(1,3001)) and np.array_equal(cell,np.eye(3)*31.0430456)
            and np.array_equal(origin,np.zeros(3)) and np.all(periodic==1) and np.all((xyz>=0)&(xyz<lengths)),'Exact original periodic geometry')
        stage='complete-original-support';zeros=raw_zero_pairs(raw['raw_export'],3000,628337);need(len(zeros)==2,'Both qualified raw zero edges')
        original_support=complete_support(h64,xyz,lengths,zeros,10.,guard);need(original_support['raw_half_edges']==628337,'Original complete raw inventory')
        stage='lift';lifted,twox,biglengths,_=lift(h64,xyz,lengths);tiled,geometry=check_lift(h64,lifted,xyz,twox,lengths,biglengths,guard)
        tiledzeros=lifted_zero_pairs(zeros,xyz,lengths);stage='complete-tiled-support'
        bigsupport=complete_support(tiled,twox,biglengths,tiledzeros,10.,guard)
        need(bigsupport['raw_half_edges']==2*628337 and len(tiledzeros)==4,'Doubled complete inventory, including omitted zeros')
        tiled32=tiled.astype('f4');t32,_,_,_=lift(h32,xyz,lengths);t32.sort_indices()
        need(np.array_equal(t32.indptr,tiled32.indptr) and np.array_equal(t32.indices,tiled32.indices)
            and np.array_equal(t32.data.view('u4'),tiled32.data.view('u4')),'Lift commutes with exact H64→H32 cast')
        # Source coefficient and repeated-input operand sequences prove only a potential original-order Hq identity.
        prior=json.loads(raw['prior_result']);pa=json.loads(raw['prior_audit'])
        need(prior['vectors']==ident(raw['prior_vectors']) and prior['plan']==ident(raw['prior_plan']) and pa['qualified_case_count']==1
            and pa['status']=='PASS_SINGLE_P2_ALLPRODUCT_OUTCOME_AUDITED' and pa['plan']==ident(raw['prior_plan'])
            and pa['cases'][0]['endpoint_acceptance_proven'] is True
            and pa['cases'][0]['source_case_files']['result.json']==ident(raw['prior_result'])
            and pa['cases'][0]['source_case_files']['vectors.npz']==ident(raw['prior_vectors']),'Saved accepted q provenance')
        with np.load(io.BytesIO(raw['prior_vectors']),allow_pickle=False) as z:
            checkpoints=z['checkpoint_q_after'];need(checkpoints.dtype==np.dtype('f4') and checkpoints.shape==(5,3000)
                and np.isfinite(checkpoints).all(),'All five finite saved q snapshots');qseed=checkpoints[-1].copy()
        with np.load(io.BytesIO(raw['permutation']),allow_pickle=False) as z:seedp=z['new_to_old'];inv=z['old_to_new']
        need(seedp.dtype==inv.dtype==np.dtype('i8') and seedp.shape==inv.shape==(3000,)
            and np.array_equal(np.sort(seedp),np.arange(3000)) and np.array_equal(inv[seedp],np.arange(3000)),'Saved seed0 inverse');q=qseed[inv];qrepeat=np.tile(q,2)
        need(np.array_equal(qrepeat[lifted.indices].view('u4'),np.tile(q[h32.indices],2).view('u4')),'All repeated original-order q operands exact')
        need(np.array_equal(lifted.data.astype('f4').view('u4'),np.tile(h32.data,2).view('u4')),'All original-order coefficient operands exact')
        with np.load(io.BytesIO(raw['solver_inputs']),allow_pickle=False) as z:chi=z['chi'].copy()
        need(chi.dtype==np.dtype('f4') and chi.shape==(3000,) and np.isfinite(chi).all(),'Finite original chi only')
        with np.load(io.BytesIO(raw['geometric_tables']),allow_pickle=False) as z:oldp=z['permutation_new_to_old'].copy()
        geo=next(v for v in oldresult['cases'] if v['name']=='geometric_rcb');need(geo['tables']==ident(raw['geometric_tables']),'Exact fixed geometric mapping')
        p=fixed_mapping(oldp,40,25);mapped,inv=parent.permute(tiled32,p);cap=int(np.diff(mapped.indptr[::3]).max());need(cap==geo['CAP'],'Three-row capacity preserved by exact tile mapping')
        stage='schedule';demand=np.zeros((2000,6000),dtype=bool)
        for owner in range(2000):demand[owner,mapped.indices[mapped.indptr[3*owner]:mapped.indptr[3*owner+3]]]=True
        guard();s=sched.Schedule(demand,80,25);guard();tables,transcode=parent.bitsets(s);guard();dag=sched.dependency_dag(s);guard()
        memory=json.loads(raw['memory']);receipt=json.loads(raw['compile_receipt']);need(receipt['files']['memory.json']==ident(raw['memory']),'Exact retained compiled-memory join')
        base=parent.memory_base(memory);censuses=[]
        for rhs in (1,2):
            c=parent.census(s,transcode['bytes_per_PE'],cap,base,rhs);c['directed_links']=link_peak(tables['incoming_counts'],80,25,rhs)
            need(c['total_link_words']==c['directed_links']['total_link_words'],'Independent directed-link total');censuses.append(c);guard()
        csr=parent.initializers(mapped,cap);compact,proof=parent.compact_initializers(mapped,cap,tables,80,25)
        for a,b in zip(csr,compact):need(a['csr_values']==b['csr_values'] and a['csr_rowptr']==b['csr_rowptr'],'Only column representation changes')
        allgather_projection=base['conservative_other_allocation']+6*cap+16+24000
        lower=base['text_min']+6*cap+16+24000
        eligible=all(c['link_word_reduction']>=.25 for c in censuses) and censuses[0]['proxy_plus4096_exceeds48128']==0 and allgather_projection>48128
        stage='saving';archive(output/'tables.npz',dict(permutation_new_to_old=p,permutation_old_to_new=inv,zero_edges_original=zeros,zero_edges_tiled=tiledzeros,
            q_repeated_original=qrepeat,chi_repeated_original=np.tile(chi,2),**tables))
        save(output/'global-csr-identities.json',csr);save(output/'compact-csr-identities.json',compact)
        # Save mapped coefficient/coordinate bits for independent structural replay, not native input qualification.
        with (output/'mapped-H32.npz').open('xb') as f:sparse.save_npz(f,mapped)
        need(plan==prospective() and ident(read(plan_path))['sha256']==sha,'All sources/inputs remain frozen');guard()
        result=dict(status='PASS_FIXED_SYNTHETIC_TWO_SHEET_CAPACITY_SCREEN',plan_sha256=sha,original_support=original_support,tiled_support=bigsupport,
            geometry=geometry,source_atoms=3000,tiled_atoms=6000,PE_geometry=[80,25],exact_fixed_mapping_copies=2,CAP=cap,nnz=mapped.nnz,
            coefficient_coordinate_identity=parent.csr_id(mapped),original_term_order_operand_identity=True,new_H_products=0,
            retained_code_allgather_projection=allgather_projection,retained_min_text_plus_CSR_replica_lower_model=lower,
            retained_allocation_model=base,geometry_specific_compiled_footprint_known=False,allgather_impossibility_proven=False,
            transcode=transcode,dependency_dag=dag,censuses=censuses,compact_column_proof=proof,passes_fixed_structural_falsifier=eligible,
            artifacts={n:ident(read(output/n)) for n in ('tables.npz','global-csr-identities.json','compact-csr-identities.json','mapped-H32.npz')},
            synthetic_replication_not_new_chemistry=True,tiled_SPD_proven=False,antisymmetric_modes_tested=False,
            native_execution=False,native_admission_automatic=False,RHS2_fit_proven=False,compiled_fit=False,solver_acceptance_proven=False,performance_claimed=False,
            elapsed_seconds_operational=time.monotonic()-started)
        save(output/'result.json',result);print(json.dumps(dict(status=result['status'],structural_eligibility=eligible)))
    except BaseException as exc:
        save(output/'failure.json',dict(error=repr(exc),stage=stage,automatic_retry=False));raise

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--prepare',type=Path);ap.add_argument('--plan',type=Path);ap.add_argument('--plan-sha256');ap.add_argument('--output',type=Path);a=ap.parse_args()
    if a.prepare:need(a.prepare.resolve().parent==HERE,'Owned plan');save(a.prepare,prospective())
    else:run(a.plan,a.plan_sha256,a.output)
