"""Saved-checkpoint order diagnostic. No solver, native execution, or new mapping."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import argparse,hashlib,io,json,math,platform,time,types
from pathlib import Path
import numpy as np
import scipy
from scipy import sparse
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PRIOR=BASE/'full_p2_host_control_v1'
CASE=PRIOR/'cases/fullrow-P2-neumaier-all'
MAPPING=BASE/'mapping_bitset_screen_v1'
CPU=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
NAMES=('current_random','original','rcm','geometric_rcb')
ORDERS=('original_term_order','mapped_sorted')
ARMS=('naive','neumaier')
STEPS=(16,32,48,51,52)
PINS={
 'prior_plan':(PRIOR/'plan.json','4e009d3a5d6fbd3b02db618e6da73e628f63f69a336455e0cd08625cf6a43f84'),
 'prior_result':(CASE/'result.json','af4186dcf80bc49924b52c4b8012365dd8d20780eddd9400149880a483e75440'),
 'prior_audit':(PRIOR/'audit-result-v1.json','b217e7a30626050b7473b2155803f3ff63113610f124c3fd1f29ecd59d1774de'),
 'vectors':(CASE/'vectors.npz','ab95a9a4527de0c958fbf591f28520d522820f4d67607390cc0c8b7da4b5440d'),
 'H32':(CPU/'inputs/h32_csr.npz','762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
 'inputs':(CPU/'inputs/solver-inputs.npz','6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331'),
 'seed0':(CPU/'inputs/permutation.npz','0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'),
 'primitives':(BASE.parent/'parallel_checkpoint_screen_v1/compensation_local_v1/model.py','a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612'),
 'mapping_result':(MAPPING/'result-v1/result.json','a8b47831410b069fd7f40f4758c884e83fe2543e230e050791739cd8edee490d'),
 'mapping_audit':(MAPPING/'saved-audit-v1.json','454e3780b7108750b77b660314af292fcd62dc0e39bffe298f2cf7d045a19cf9'),
}

def need(v,s):
    if not bool(v):raise ValueError(s)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def array_id(a):return dict(shape=list(a.shape),dtype=a.dtype.str,sha256=hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest())
def read(path):
    p=Path(path);need(p.is_file() and not p.is_symlink(),'Regular file');a=p.stat();need(a.st_size<=64*1024**2,'Bounded read')
    raw=p.read_bytes();b=p.stat();need((a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns) and len(raw)==a.st_size,'Stable read');return raw
def save(path,v):
    with Path(path).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def archive(path,arrays):
    with Path(path).open('xb') as f:np.savez_compressed(f,**arrays)
def versions():return dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)
def primitives():
    p,sha=PINS['primitives'];raw=read(p);need(identity(raw)['sha256']==sha,'Pinned FP32 primitives')
    m=types.ModuleType('mapping_order_primitives');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m

def inverse(p):
    p=np.asarray(p);n=len(p)
    need(p.dtype==np.dtype('i8') and p.shape==(n,) and np.array_equal(np.sort(p),np.arange(n)),'Permutation bijection')
    out=np.empty(n,dtype='i8');out[p]=np.arange(n);return out

def remap_terms(h,p,sorted_columns):
    """Explicit original row terms; no sparse-index sort is hidden in construction."""
    inv=inverse(p);n=h.shape[0];need(h.shape==(n,n) and len(p)==n and h.dtype==np.dtype('f4'),'Square represented matrix')
    lengths=np.diff(h.indptr)[p];ptr=np.r_[0,np.cumsum(lengths)].astype('i4')
    cols=np.empty(h.nnz,dtype='i4');data=np.empty(h.nnz,dtype='f4')
    for row,oldrow in enumerate(p):
        lo,hi=map(int,h.indptr[oldrow:oldrow+2]);a,b=map(int,ptr[row:row+2])
        mapped=inv[h.indices[lo:hi]];order=np.argsort(mapped,kind='stable') if sorted_columns else np.arange(hi-lo)
        cols[a:b]=mapped[order];data[a:b]=h.data[lo:hi][order]
        need(np.array_equal(p[cols[a:b]],h.indices[lo:hi][order]) and
             np.array_equal(data[a:b].view('u4'),h.data[lo:hi][order].view('u4')),'Every original coefficient/column term retained')
    return sparse.csr_matrix((data,cols,ptr),shape=h.shape),inv

def row_product(h,q,arm,P,guard=lambda:None):
    """Vectorized across rows, explicit left-to-right recurrence within each row."""
    need(h.format=='csr' and h.dtype==np.dtype('f4') and h.shape[0]==h.shape[1],'Explicit square CSR')
    need(q.dtype==np.dtype('f4') and q.shape==(h.shape[1],) and arm in ARMS,'Fixed q/arm')
    need(h.indptr[0]==0 and h.indptr[-1]==len(h.data)==len(h.indices) and np.all(np.diff(h.indptr)>=0)
         and np.all((h.indices>=0)&(h.indices<h.shape[1])),'Complete bounded CSR terms')
    P.regular(h.data);P.regular(q);lengths=np.diff(h.indptr)
    product=P.mul(h.data,q[h.indices]);s=np.zeros(h.shape[0],dtype='f4');c=np.zeros_like(s);counts=np.zeros(h.shape[0],dtype='i4')
    for k in range(int(lengths.max(initial=0))):
        rows=np.flatnonzero(lengths>k);at=h.indptr[rows]+k
        s[rows],c[rows]=P.update(s[rows],c[rows],product[at],arm);counts[rows]+=1
        if k%64==0:guard()
    need(np.array_equal(counts,lengths),'Every row term exactly once')
    return P.finish(s,c,arm)

def project(a):
    a=np.asarray(a,dtype='f8');return a-math.fsum(map(float,a))/len(a)
def norm(a):return math.sqrt(math.fsum(float(x)*float(x) for x in a))
def reference_product(h,q):
    # Same original-coordinate evaluator for every mapping/order/arm.
    products=h.data.astype('f8')*q.astype('f8')[h.indices]
    return np.asarray([math.fsum(map(float,products[h.indptr[r]:h.indptr[r+1]])) for r in range(h.shape[0])],dtype='f8')
def metrics(exact,y,chi,q):
    den=norm(project(chi));need(den>0,'Positive fixed Pchi denominator')
    error=y.astype('f8')-exact;true=norm(project(exact+chi))/den;proxy=norm(project(y.astype('f8')+chi))/den
    epsilon=norm(project(error))/den
    return dict(normalization_Pchi_norm=den,product_max_abs_error=float(np.max(np.abs(error))),product_error_norm=norm(error),
        projected_product_error_relative=epsilon,true_projected_relative_residual=true,host_fp64_proxy_residual=proxy,
        scaled_neutrality=abs(math.fsum(map(float,q)))/max(1.,math.fsum(abs(float(x)) for x in q)),
        reference_lines=dict(online=5e-7,projected_error_budget=5e-7,residual=1e-6),
        margins=dict(proxy_online=5e-7-proxy,projected_error_budget=5e-7-epsilon,true_residual=1e-6-true),
        actual_device_stop_qualified=False,endpoint_charge_gate_evaluated=False)

def compact_proof(h,tables,cap):
    n=h.shape[0];owners=n//3;local=tables['local_masks'];prefix=tables['local_rank_prefix']
    need(local.dtype==np.dtype('<u4') and prefix.dtype==np.dtype('<u2') and local.shape[0]==owners,'Saved compact table ABI')
    bits=np.unpackbits(local.view('u1'),axis=-1,bitorder='little').astype(bool);extent=n//local.shape[1]
    need(not bits[...,extent:].any(),'Zero mask padding');demand=bits[...,:extent].reshape(owners,n)
    need(np.array_equal(np.packbits(demand,axis=1,bitorder='little'),tables['demand_bits_little']),'Saved demand bits')
    records=[];checked=0
    for owner in range(owners):
        columns=np.flatnonzero(demand[owner]);a,b=map(int,(h.indptr[3*owner],h.indptr[3*owner+3]));count=b-a
        expected=np.r_[0,np.cumsum(demand[owner].reshape(local.shape[1],extent).sum(axis=1))]
        need(np.array_equal(prefix[owner],expected),'Exact compact rank prefix')
        need(np.array_equal(np.unique(h.indices[a:b]),columns) and count<=cap,'Unchanged complete demand/CAP')
        slots=np.searchsorted(columns,h.indices[a:b]);need(np.array_equal(columns[slots],h.indices[a:b]),'Every compact address inverse')
        values=np.zeros(cap,dtype='<f4');stored=np.zeros(cap,dtype='<u2');values[:count]=h.data[a:b];stored[:count]=slots
        ptr=(h.indptr[3*owner:3*owner+4]-a).astype('<u4')
        records.append(dict(owner=owner,nnz=count,compact_slots=len(columns),csr_values=array_id(values)['sha256'],
                            csr_columns=array_id(stored)['sha256'],csr_rowptr=array_id(ptr)['sha256']))
        checked+=count
    need(checked==h.nnz,'All compact terms checked')
    return records,dict(terms_checked=checked,compact_slots_total=int(demand.sum()),CAP=cap,CSR_bytes_per_PE=6*cap+16,
                        demand_masks_ranks_storage_unchanged=True,native_unsorted_validator_qualified=False)

def prospective():
    inputs={}
    for name,(p,sha) in PINS.items():
        pin=identity(read(p));need(pin['sha256']==sha,'Pinned '+name);inputs[name]=dict(path=str(p),identity=pin)
    m=json.loads(read(PINS['mapping_result'][0]));need(m['names']==list(NAMES),'Fixed existing mappings')
    for case in m['cases']:
        for filename,key in (('tables.npz','tables'),('compact-csr-identities.json','compact_csr_identities')):
            p=MAPPING/'result-v1'/case['name']/filename;pin=identity(read(p));need(pin==case[key],'Pinned mapping detail')
            inputs[case['name']+'/'+filename]=dict(path=str(p),identity=pin)
    sources={n:identity(read(HERE/n)) for n in ('PLAN.md','screen.py','test_screen.py','tests-v1/result.json','tests-v1/stdout.txt','tests-v1/stderr.txt')}
    need(json.loads(read(HERE/'tests-v1/result.json')).get('passed') is True,'Passed tiny tests')
    return dict(schema='saved-checkpoint-mapping-term-order-v1',names=list(NAMES),orders=list(ORDERS),arms=list(ARMS),steps=list(STEPS),
        planned_products=80,wall_seconds=120,cooperative_seconds=110,new_solves=0,new_mappings=0,inputs=inputs,sources=sources,versions=versions())

def load(plan):
    raw={name:read(v['path']) for name,v in plan['inputs'].items()}
    for name,v in raw.items():need(identity(v)==plan['inputs'][name]['identity'],'Frozen input '+name)
    prior=json.loads(raw['prior_result']);pp=json.loads(raw['prior_plan']);pa=json.loads(raw['prior_audit'])
    need(prior['status']=='ONLINE_CANDIDATE_RETURNED' and prior['vectors']==identity(raw['vectors'])
         and prior['plan']==identity(raw['prior_plan']) and [c['step'] for c in prior['checkpoints']]==list(STEPS),'Full five-checkpoint prior join')
    need(pa['status']=='PASS_SINGLE_P2_ALLPRODUCT_OUTCOME_AUDITED' and pa['qualified_case_count']==1,'Qualified retained trajectory')
    for filename,key in (('result.json','prior_result'),('vectors.npz','vectors')):
        need(pa['cases'][0]['source_case_files'][filename]==identity(raw[key]),'Prior independent audit join')
    for name,key in (('H32','h32_csr.npz'),('inputs','solver-inputs.npz'),('seed0','permutation.npz')):
        need({k:pp['inputs'][key][k] for k in ('bytes','sha256')}==identity(raw[name]),'Prior problem identity')
    need(pp['dependencies']['fp32_primitives']['sha256']==PINS['primitives'][1],'Prior primitive source')
    h=sparse.load_npz(io.BytesIO(raw['H32']));need(h.shape==(3000,3000) and h.dtype==np.dtype('f4') and h.nnz==1259670
        and h.has_sorted_indices and h.has_canonical_format,'Original canonical current matrix')
    with np.load(io.BytesIO(raw['seed0']),allow_pickle=False) as z:p=z['new_to_old'].copy();inv=z['old_to_new'].copy()
    need(np.array_equal(inverse(p),inv),'Exact saved seed0 inverse')
    with np.load(io.BytesIO(raw['vectors']),allow_pickle=False) as z:q=z['checkpoint_q_after'].copy();saved=z['checkpoint_Hq32'].copy()
    need(q.shape==saved.shape==(5,3000) and q.dtype==saved.dtype==np.dtype('f4') and np.isfinite(q).all() and np.isfinite(saved).all(),'All five q/Hq arrays')
    original=q[:,inv].copy();need(np.array_equal(original[:,p].view('u4'),q.view('u4')),'Exact input coordinate roundtrip')
    with np.load(io.BytesIO(raw['inputs']),allow_pickle=False) as z:chi=z['chi'].copy()
    need(chi.shape==(3000,) and chi.dtype==np.dtype('f4') and np.isfinite(chi).all(),'Original chi32')
    mapping=json.loads(raw['mapping_result']);audit=json.loads(raw['mapping_audit'])
    need(audit['status']=='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT' and [c['name'] for c in audit['cases']]==list(NAMES),'Independent four-case structural audit')
    joins={str(Path(k).resolve()):v for k,v in audit['input_files'].items()}
    need(joins[str(PINS['mapping_result'][0].resolve())]==identity(raw['mapping_result']),'Mapping audit exact result join')
    return raw,h,original,saved,p,chi.astype('f8'),mapping

def run(plan_path,sha,output):
    started=time.monotonic();pr=read(plan_path);need(identity(pr)['sha256']==sha,'Explicit prospective plan')
    plan=json.loads(pr);need(plan==prospective(),'Exact fixed plan/sources/inputs/versions')
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Fresh owned output');output.mkdir()
    save(output/'intent.json',dict(plan_sha256=sha,plan=plan));completed=[];completed_products=0;active=None
    def guard():need(time.monotonic()-started<110,'Fixed cooperative110s bound')
    try:
        raw,h,q,saved,seed0,chi,mapping=load(plan);P=primitives();guard()
        refs=np.stack([reference_product(h,x) for x in q]);original_controls={};summaries=[]
        archive(output/'fixed-input-evaluator.npz',dict(q_original=q,reference_products=refs,checkpoint_updates=np.asarray(STEPS,dtype='i4')))
        for case in mapping['cases']:
            active=case['name'];folder=output/active;folder.mkdir();save(folder/'intent.json',dict(name=active,plan_sha256=sha,planned_products=20))
            with np.load(io.BytesIO(raw[active+'/tables.npz']),allow_pickle=False) as z:tables={k:z[k].copy() for k in z.files}
            p=tables['permutation_new_to_old'];inv=inverse(p);need(np.array_equal(inv,tables['permutation_old_to_new']),'Mapping inverse')
            if active=='current_random':need(np.array_equal(p,seed0),'Current random is exact retained trajectory mapping')
            arrays={};rows=[];proofs={}
            for order in ORDERS:
                mapped,gotinv=remap_terms(h,p,order=='mapped_sorted');need(np.array_equal(gotinv,inv),'Coordinate agreement')
                cap=int(np.diff(mapped.indptr[::3]).max());need(cap==case['CAP'],'Unchanged row ownership CSR CAP')
                records,proof=compact_proof(mapped,tables,cap);proofs[order]=proof
                if order=='mapped_sorted':need(records==json.loads(raw[active+'/compact-csr-identities.json']),'Exact sorted compact initializers')
                save(folder/(order+'-compact-csr-identities.json'),records)
                for arm in ARMS:
                    outputs=[]
                    for i,step in enumerate(STEPS):
                        guard();ym=row_product(mapped,q[i,p].copy(),arm,P,guard);y=ym[inv].copy();completed_products+=1
                        if order=='original_term_order':
                            key=(arm,i)
                            if active=='current_random':original_controls[key]=y.copy()
                            else:need(np.array_equal(y.view('u4'),original_controls[key].view('u4')),'Address-only remapping must preserve every product bit')
                        if active=='current_random' and order=='mapped_sorted' and arm=='neumaier':
                            need(np.array_equal(ym.view('u4'),saved[i].view('u4')),'Reproduce all five saved Hq32 products')
                        outputs.append(y);rows.append(dict(mapping=active,order=order,arm=arm,checkpoint_update=step,
                            output_original=array_id(y),**metrics(refs[i],y,chi,q[i])))
                    arrays[order+'__'+arm]=np.stack(outputs)
            need(proofs[ORDERS[0]]==proofs[ORDERS[1]],'Demand and storage invariant across term orders')
            archive(folder/'products-original.npz',arrays)
            row=dict(name=active,products=20,metrics=rows,proofs=proofs,archive=identity(read(folder/'products-original.npz')),
                     original_term_order_native_supported=False)
            save(folder/'result.json',row);summaries.append(row);completed.append(active)
        need(completed_products==80 and completed==list(NAMES),'Complete fixed denominator')
        need(plan==prospective() and identity(read(plan_path))['sha256']==sha,'Unchanged sources/inputs/plan at end');guard()
        result=dict(status='PASS_SAVED_CHECKPOINT_MAPPING_TERM_ORDER_DIAGNOSTIC',plan_sha256=sha,cases=summaries,
            completed_products=80,original_term_order_bit_invariance_all_mappings=True,all_five_saved_random_sorted_neumaier_reproduced=True,
            FP64_evaluator='Original-coordinate represented H32*q32; fsum row product/projection/norm',
            fixed_evaluator_archive=identity(read(output/'fixed-input-evaluator.npz')),new_solver_trajectories=0,new_mappings=0,
            native_execution=False,device_stop_qualified=False,solver_acceptance_inherited=False,performance_claimed=False,
            elapsed_seconds_operational=time.monotonic()-started)
        save(output/'result.json',result);print(json.dumps(dict(status=result['status'],products=completed_products)))
    except BaseException as exc:
        save(output/'failure.json',dict(error=repr(exc),active_mapping=active,completed_mappings=completed,
             completed_products=completed_products,planned_products=80));raise

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--prepare',type=Path);ap.add_argument('--plan',type=Path);ap.add_argument('--plan-sha256');ap.add_argument('--output',type=Path);a=ap.parse_args()
    if a.prepare:
        need(a.prepare.resolve().parent==HERE,'Owned prospective plan');save(a.prepare,prospective())
    else:run(a.plan,a.plan_sha256,a.output)
