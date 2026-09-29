"""Independent saved-output audit. Never import/run the producer or its FP32 model."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import argparse,hashlib,io,itertools,json,math
from pathlib import Path
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
OUT=HERE/'result-v1'
PLAN_SHA='93979d3970ece55ef27884e5862ddfa978022fa5d2c50fd76e005f21b28c041d'
RESULT_SHA='bc0fecebd75467e74112e2c26c25b866a2ab842ed765d07cd7b6446f0a311688'
NAMES=('current_random','original','rcm','geometric_rcb')
ORDERS=('original_term_order','mapped_sorted')
ARMS=('naive','neumaier')
STEPS=(16,32,48,51,52)

def require(ok,label):
    if not bool(ok):raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def arr_id(a):return dict(shape=list(a.shape),dtype=a.dtype.str,sha256=hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest())
def read(path):
    p=Path(path);require(p.is_file() and not p.is_symlink(),'Regular evidence');a=p.stat();require(a.st_size<=64*1024**2,'Bounded evidence')
    raw=p.read_bytes();b=p.stat();require((a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns) and len(raw)==a.st_size,'Stable evidence');return raw
def save(path,obj):
    with Path(path).open('x',encoding='utf8') as f:json.dump(obj,f,indent=2,allow_nan=False)
def unpack(raw):
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}

class Evidence:
    def __init__(self):self.pins={}
    def get(self,path,pin=None,sha=None):
        path=Path(path).resolve();raw=read(path);got=ident(raw)
        require(pin is None or got==pin,'Exact identity '+str(path));require(sha is None or got['sha256']==sha,'Exact digest '+str(path))
        require(str(path) not in self.pins or self.pins[str(path)]==got,'Stable repeated identity')
        self.pins[str(path)]=got;return raw
    def recheck(self):
        for path,pin in self.pins.items():require(ident(read(path))==pin,'Evidence unchanged at end')

def permutation(p):
    require(p.dtype==np.dtype('i8') and p.ndim==1 and np.array_equal(np.sort(p),np.arange(len(p))),'Permutation bijection')
    inv=np.argsort(p).astype('i8');require(np.array_equal(p[inv],np.arange(len(p))),'Inverse direction');return inv

def canonical_fp64(h,q):
    """Scalar Python FP64 products and fsum, always in original canonical CSR order."""
    require(h.dtype==np.dtype('f4') and q.dtype==np.dtype('f4') and q.shape==(h.shape[1],),'Exact represented inputs')
    answer=[]
    for row in range(h.shape[0]):
        answer.append(math.fsum(float(h.data[j])*float(q[h.indices[j]]) for j in range(h.indptr[row],h.indptr[row+1])))
    return np.asarray(answer,dtype='f8')

def fp64_metrics(exact,y,chi,q):
    def projected(values):
        values=list(map(float,values));mean=math.fsum(values)/len(values);return [v-mean for v in values]
    def length(values):return math.sqrt(math.fsum(v*v for v in map(float,values)))
    den=length(projected(chi));require(den>0,'Positive Pchi denominator')
    error=[float(a)-float(b) for a,b in zip(y,exact)]
    true=length(projected([float(v)+float(c) for v,c in zip(exact,chi)]))/den
    proxy=length(projected([float(v)+float(c) for v,c in zip(y,chi)]))/den
    epsilon=length(projected(error))/den
    return dict(normalization_Pchi_norm=den,product_max_abs_error=max(map(abs,error)),product_error_norm=length(error),
        projected_product_error_relative=epsilon,true_projected_relative_residual=true,host_fp64_proxy_residual=proxy,
        scaled_neutrality=abs(math.fsum(map(float,q)))/max(1.,math.fsum(abs(float(v)) for v in q)),
        reference_lines=dict(online=5e-7,projected_error_budget=5e-7,residual=1e-6),
        margins=dict(proxy_online=5e-7-proxy,projected_error_budget=5e-7-epsilon,true_residual=1e-6-true),
        actual_device_stop_qualified=False,endpoint_charge_gate_evaluated=False)

def compare_metrics(record,computed):
    require(set(record)==set(computed),'Closed numerical metric inventory')
    for key,expected in computed.items():
        if isinstance(expected,dict):compare_metrics(record[key],expected)
        elif type(expected) is bool:require(record[key] is expected,'Exact scope flag '+key)
        else:
            got=record[key];require(type(got) in (int,float) and math.isfinite(got),'Finite metric '+key)
            require(math.isclose(float(got),expected,rel_tol=5e-14,abs_tol=5e-20),'Independent FP64 metric '+key)

def compact_records(h,p,tables,cap,order):
    """Independently rebuild padded per-owner data from ORIGINAL coefficient/column terms."""
    require(order in ORDERS,'Fixed term order');n=h.shape[0];owners=n//3;inv=permutation(p)
    mask=tables['local_masks'];prefix=tables['local_rank_prefix'];height=mask.shape[1];rowwidth=n//height
    require(mask.dtype==np.dtype('<u4') and mask.shape[0]==owners and prefix.dtype==np.dtype('<u2') and prefix.shape==(owners,height+1),'Compact table ABI')
    bits=np.unpackbits(mask.view('u1'),axis=-1,bitorder='little').astype(bool)
    require(not bits[...,rowwidth:].any(),'Zero mask tails');demand=bits[...,:rowwidth].reshape(owners,n)
    require(np.array_equal(np.packbits(demand,axis=1,bitorder='little'),tables['demand_bits_little']),'Demand archive bits')
    rows=[];total=0;capacities=[]
    for owner in range(owners):
        globalcols=np.flatnonzero(demand[owner]);ranks={int(c):i for i,c in enumerate(globalcols)}
        counts=demand[owner].reshape(height,rowwidth).sum(axis=1)
        require(np.array_equal(prefix[owner],np.r_[0,np.cumsum(counts)]),'Compact source-band prefixes')
        values=[];columns=[];ptr=[0]
        for newrow in range(3*owner,3*owner+3):
            oldrow=int(p[newrow]);lo,hi=map(int,h.indptr[oldrow:oldrow+2])
            oldcols=h.indices[lo:hi];newcols=inv[oldcols]
            indices=sorted(range(hi-lo),key=lambda j:int(newcols[j])) if order=='mapped_sorted' else range(hi-lo)
            for j in indices:
                c=int(newcols[j]);require(int(p[c])==int(oldcols[j]),'Original coefficient coordinate recovered')
                values.append(h.data[lo+j]);columns.append(c)
            ptr.append(len(values))
        require(len(values)<=cap and np.array_equal(np.unique(columns),globalcols),'Complete owner demand and CAP')
        slots=np.asarray([ranks[c] for c in columns],dtype='<u2')
        require(np.array_equal(globalcols[slots],columns),'Every compact address inverse')
        val=np.zeros(cap,dtype='<f4');col=np.zeros(cap,dtype='<u2');val[:len(values)]=values;col[:len(values)]=slots
        rowptr=np.asarray(ptr,dtype='<u4');total+=len(values);capacities.append(len(values))
        rows.append(dict(owner=owner,nnz=len(values),compact_slots=len(globalcols),csr_values=arr_id(val)['sha256'],
                         csr_columns=arr_id(col)['sha256'],csr_rowptr=arr_id(rowptr)['sha256']))
    require(max(capacities)==cap and total==h.nnz,'Exact dynamic uniform capacity and all coefficients')
    proof=dict(terms_checked=total,compact_slots_total=int(demand.sum()),CAP=cap,CSR_bytes_per_PE=6*cap+16,
               demand_masks_ranks_storage_unchanged=True,native_unsorted_validator_qualified=False)
    return rows,proof

def differences(products):
    """All 28 unordered pairs among eight mapping/orders, for each arm/checkpoint."""
    labels=list(itertools.product(NAMES,ORDERS));out=[]
    for arm in ARMS:
        for i,step in enumerate(STEPS):
            for left,right in itertools.combinations(labels,2):
                a=products[(*left,arm)][i];b=products[(*right,arm)][i]
                out.append(dict(arm=arm,checkpoint_update=step,left=list(left),right=list(right),
                    different_u32_words=int(np.count_nonzero(a.view('u4')!=b.view('u4'))),
                    max_abs_difference=float(np.max(np.abs(a.astype('f8')-b.astype('f8'))))))
    require(len(out)==280,'All fixed pairwise comparisons');return out

def audit():
    e=Evidence();planraw=e.get(HERE/'plan-v1.json',sha=PLAN_SHA);plan=json.loads(planraw)
    result=json.loads(e.get(OUT/'result.json',sha=RESULT_SHA));intent=json.loads(e.get(OUT/'intent.json'))
    require(intent==dict(plan_sha256=PLAN_SHA,plan=plan),'Prospective complete intent')
    require(plan['names']==list(NAMES) and plan['orders']==list(ORDERS) and plan['arms']==list(ARMS) and plan['steps']==list(STEPS)
        and plan['planned_products']==80 and plan['wall_seconds']==120 and plan['new_solves']==plan['new_mappings']==0,'Fixed scope')
    for name,pin in plan['sources'].items():e.get(HERE/name,pin=pin)
    raw={name:e.get(item['path'],pin=item['identity']) for name,item in plan['inputs'].items()}
    require(result['status']=='PASS_SAVED_CHECKPOINT_MAPPING_TERM_ORDER_DIAGNOSTIC' and result['plan_sha256']==PLAN_SHA
        and result['completed_products']==80 and [c['name'] for c in result['cases']]==list(NAMES),'Complete result denominator')
    for flag in ('native_execution','device_stop_qualified','solver_acceptance_inherited','performance_claimed'):require(result[flag] is False,'No unsupported claim')
    prior=json.loads(raw['prior_result']);prioraudit=json.loads(raw['prior_audit']);priorplan=json.loads(raw['prior_plan'])
    require(prior['vectors']==ident(raw['vectors']) and prior['plan']==ident(raw['prior_plan']) and
        [c['step'] for c in prior['checkpoints']]==list(STEPS),'Saved checkpoint/result/plan join')
    require(prioraudit['status']=='PASS_SINGLE_P2_ALLPRODUCT_OUTCOME_AUDITED' and prioraudit['qualified_case_count']==1,'Qualified saved trajectory')
    for filename,key in (('result.json','prior_result'),('vectors.npz','vectors')):
        require(prioraudit['cases'][0]['source_case_files'][filename]==ident(raw[key]),'Prior independent audit source join')
    for filename,key in (('h32_csr.npz','H32'),('solver-inputs.npz','inputs'),('permutation.npz','seed0')):
        require({k:priorplan['inputs'][filename][k] for k in ('bytes','sha256')}==ident(raw[key]),'Original represented problem')
    h=sparse.load_npz(io.BytesIO(raw['H32']));require(h.shape==(3000,3000) and h.nnz==1259670 and h.dtype==np.dtype('f4')
        and h.has_canonical_format and h.has_sorted_indices,'Full original canonical H32')
    trace=unpack(raw['vectors']);seed=unpack(raw['seed0']);p0=seed['new_to_old'];inv0=permutation(p0)
    require(np.array_equal(inv0,seed['old_to_new']),'Seed0 inverse')
    qseed=trace['checkpoint_q_after'];savedH=trace['checkpoint_Hq32']
    require(qseed.shape==savedH.shape==(5,3000) and qseed.dtype==savedH.dtype==np.dtype('f4'),'All five checkpoint arrays')
    qoriginal=np.empty_like(qseed);qoriginal[:,p0]=qseed
    require(np.array_equal(qoriginal,qseed[:,inv0]),'Independent scatter/inverse q join')
    chi=unpack(raw['inputs'])['chi'];require(chi.shape==(3000,) and chi.dtype==np.dtype('f4'),'Original chi32')
    evalu=unpack(e.get(OUT/'fixed-input-evaluator.npz',pin=result['fixed_evaluator_archive']))
    require(set(evalu)=={'q_original','reference_products','checkpoint_updates'},'Closed evaluator archive')
    require(np.array_equal(evalu['q_original'].view('u4'),qoriginal.view('u4')) and np.array_equal(evalu['checkpoint_updates'],STEPS),'Exact saved q/step evaluator join')
    refs=np.stack([canonical_fp64(h,q) for q in qoriginal])
    require(evalu['reference_products'].dtype==np.dtype('f8') and np.array_equal(evalu['reference_products'].view('u8'),refs.view('u8')),'Independent original-coordinate FP64 product reference')
    mapping=json.loads(raw['mapping_result']);mappingaudit=json.loads(raw['mapping_audit'])
    require(mapping['names']==list(NAMES) and mappingaudit['status']=='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT','Prior structural qualification')
    joined={str(Path(k).resolve()):v for k,v in mappingaudit['input_files'].items()}
    require(joined[str(Path(plan['inputs']['mapping_result']['path']).resolve())]==ident(raw['mapping_result']),'Structural audit result join')
    products={};metrics_rows=[];compact_census=[]
    for case,mapcase in zip(result['cases'],mapping['cases']):
        name=case['name'];folder=OUT/name;require(name==mapcase['name'],'Mapping order')
        require(json.loads(e.get(folder/'result.json'))==case and json.loads(e.get(folder/'intent.json'))==dict(name=name,plan_sha256=PLAN_SHA,planned_products=20),'Each saved mapping result/intent')
        arrays=unpack(e.get(folder/'products-original.npz',pin=case['archive']))
        require(set(arrays)=={o+'__'+a for o in ORDERS for a in ARMS},'Closed product archive')
        t=unpack(raw[name+'/tables.npz']);p=t['permutation_new_to_old'];inv=permutation(p)
        require(np.array_equal(inv,t['permutation_old_to_new']),'Each saved permutation inverse')
        if name=='current_random':require(np.array_equal(p,p0),'Retained seed0 mapping control')
        require(ident(raw[name+'/tables.npz'])==mapcase['tables'],'Mapped table identity')
        for order in ORDERS:
            expected,proof=compact_records(h,p,t,mapcase['CAP'],order)
            require(json.loads(e.get(folder/(order+'-compact-csr-identities.json')))==expected,'All padded compact initializer hashes '+name+'/'+order)
            require(case['proofs'][order]==proof,'Demand and storage census')
            if order=='mapped_sorted':require(json.loads(raw[name+'/compact-csr-identities.json'])==expected,'Prior sorted compact initializer identity')
            compact_census.append(dict(mapping=name,order=order,**proof))
        expected_keys=list(itertools.product(ORDERS,ARMS,STEPS));require(len(case['metrics'])==20 and case['products']==20,'All twenty mapping products')
        for record,(order,arm,step) in zip(case['metrics'],expected_keys):
            yall=arrays[order+'__'+arm];require(yall.shape==(5,3000) and yall.dtype==np.dtype('f4') and np.isfinite(yall).all(),'Complete finite product array')
            products[(name,order,arm)]=yall;i=STEPS.index(step);y=yall[i]
            require((record['mapping'],record['order'],record['arm'],record['checkpoint_update'])==(name,order,arm,step),'Exact metric association')
            require(record['output_original']==arr_id(y),'Each of all80 serialized product hashes')
            metadata={'mapping','order','arm','checkpoint_update','output_original'}
            computed=fp64_metrics(refs[i],y,chi,qoriginal[i]);compare_metrics({k:v for k,v in record.items() if k not in metadata},computed)
            metrics_rows.append(dict(mapping=name,order=order,arm=arm,checkpoint_update=step,**computed))
    require(len(metrics_rows)==80 and len(compact_census)==8,'Complete fixed audit coverage')
    for arm in ARMS:
        control=products[('current_random','original_term_order',arm)]
        for name in NAMES:require(np.array_equal(products[(name,'original_term_order',arm)].view('u4'),control.view('u4')),'Original-term order bit invariance for saved products')
    require(np.array_equal(products[('current_random','mapped_sorted','neumaier')][:,p0].view('u4'),savedH.view('u4')),'All five retained seed0 Hq32 products reproduced exactly')
    pairs=differences(products);neums=[v for v in pairs if v['arm']=='neumaier']
    require(result['original_term_order_bit_invariance_all_mappings'] is True and result['all_five_saved_random_sorted_neumaier_reproduced'] is True,'Exact claimed controls')
    e.recheck()
    return dict(status='PASS_INDEPENDENT_SAVED_MAPPING_ARITHMETIC_AUDIT',plan_sha256=PLAN_SHA,result_sha256=RESULT_SHA,
        serialized_products_checked=80,compact_representations_checked=8,compact_coefficient_terms_checked=8*h.nnz,
        original_order_bits_equal_across_all_four_mappings=True,all_five_retained_Hq32_bits_equal=True,
        all_280_pairwise_comparisons=pairs,observed_neumaier_equality_all_eight_mapping_orders_at_each_saved_checkpoint=all(v['different_u32_words']==0 for v in neums),
        metrics=metrics_rows,compact_census=compact_census,input_files=e.pins,FP32_model_reexecuted=False,new_solver_trajectories=0,
        native_order_independence_proven=False,general_Neumaier_order_independence_claimed=False,actual_device_stop_qualified=False,
        engineering_reference_lines_not_physical_error_limits=True,physical_failure_claimed=False,performance_claimed=False,
        independent_metric_tolerance=dict(relative=5e-14,absolute=5e-20))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    require(a.output.resolve().parent==HERE and not a.output.exists(),'Exclusive local saved audit')
    src={n:ident(read(HERE/n)) for n in ('audit_saved.py','test_audit_saved.py','audit-tests-v1/result.json','audit-tests-v1/stderr.txt')}
    require(json.loads(read(HERE/'audit-tests-v1/result.json'))['passed'] is True,'Passed independent tiny tests')
    save(a.output.with_suffix('.intent.json'),dict(sources=src,plan_sha256=PLAN_SHA,result_sha256=RESULT_SHA,FP32_products_to_execute=0))
    try:
        report=audit()
        for name,pin in src.items():require(ident(read(HERE/name))==pin,'Auditor sources unchanged')
        report['audit_sources']=src;save(a.output,report);print(json.dumps(dict(status=report['status'],products=80)))
    except BaseException as exc:
        save(a.output.with_suffix('.failure.json'),dict(error=repr(exc)));raise
