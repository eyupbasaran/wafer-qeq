"""Independent saved-only structural audit; never imports candidate/schedule code."""
import os
for _name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[_name]='1'
import argparse,hashlib,io,json
from pathlib import Path
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
PLAN_SHA='90311ebb5c0c278ff13e316d771507fd8a62a31d38522613db9207888e34930a'
RESULT_SHA='a8b47831410b069fd7f40f4758c884e83fe2543e230e050791739cd8edee490d'
NAMES=('current_random','original','rcm','geometric_rcb')

def require(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def ahash(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

class Reader:
    def __init__(self):self.files={}
    def read(self,path,wanted=None):
        p=Path(path);require(p.is_file() and not p.is_symlink() and p.stat().st_size<=64*1024**2,'Bounded regular saved evidence')
        raw=p.read_bytes();got=identity(raw)
        if isinstance(wanted,str):require(got['sha256']==wanted,'Exact saved SHA '+str(p))
        elif wanted is not None:require(got==wanted,'Exact saved identity '+str(p))
        key=str(p.resolve());require(key not in self.files or self.files[key]==got,'Stable repeated evidence');self.files[key]=got
        require(sum(v['bytes'] for v in self.files.values())<=256*1024**2,'Bounded evidence total');return raw
    def json(self,path,wanted=None):return json.loads(self.read(path,wanted))
    def finish(self):
        for p,w in list(self.files.items()):self.read(p,w)

def decoded_masks(words,extent):
    require(words.dtype==np.dtype('<u4') and words.ndim==3 and words.shape[2]==(extent+31)//32,'Mask words/type')
    bits=np.unpackbits(words.view('u1'),axis=2,bitorder='little').astype(bool)
    require(not bits[:,:,extent:].any(),'Unused bitset tail is zero');return bits[:,:,:extent]

def scalar_counts(demand,far,rx,tx,cap,rhs,knownbase):
    owners,height,width=demand.shape;row=width;slots=demand.sum(axis=(1,2)).astype('i8')
    tablebytes=height*((row+31)//32)*4+(height+1)*((row+31)//32)*4+(height+1)*2+2*((height-1)+(height+1))
    maxentries=np.maximum(rx.max(axis=1),tx.max(axis=1)).astype('i8')
    exchange=4*rhs*slots+4*((slots+31)//32)+4*rhs*row+16*(1+rhs*maxentries)+128+tablebytes
    actionentries=rx.sum(axis=1).astype('i8');own_y=np.arange(owners)//(row//3)
    initial=tx[np.arange(owners),own_y].astype('i8')+tx[:,-1].astype('i8')
    action=4*rhs*slots+2*slots+4*((slots+31)//32)+4*rhs*row+2*row+initial+6+2*actionentries+4*height+128+16*(1+rhs*maxentries)
    vertical=int(rx.sum());headers=int(np.count_nonzero(rx));horizontal=owners*(row//3-1)*3
    payload=rhs*(vertical+horizontal);allgather=rhs*owners*height*row*(owners-1)//owners
    proxy=knownbase+6*cap+16+exchange
    return dict(slots=slots,tablebytes=tablebytes,exchange=exchange,action=action,actionentries=actionentries,
        vertical=vertical,headers=headers,horizontal=horizontal,payload=payload,allgather=allgather,
        total=payload+headers,reduction=1-(payload+headers)/allgather,proxy=proxy,
        maxentries=maxentries,transit=int(np.sum(np.logical_or(demand,far[:,:height]) & ~demand)))

def link_loads(rx,width,height,lanes,rhs):
    """Exact aggregate words on each directed physical link, not a cycle model."""
    require(rx.shape==(width*height,height-1),'Directed-link count shape');row=width*lanes;links=[];stage_peak=0
    for owner in range(width*height):
        y,x=divmod(owner,width)
        if x:links.append(dict(source=owner-1,destination=owner,axis='horizontal',words=x*lanes*rhs,allgather_words=x*lanes*rhs,packets=x))
        if x+1<width:links.append(dict(source=owner+1,destination=owner,axis='horizontal',words=(width-1-x)*lanes*rhs,allgather_words=(width-1-x)*lanes*rhs,packets=width-1-x))
        incoming=np.insert(rx[owner].astype('i8'),y,0)
        if y:
            vals=incoming[:y];links.append(dict(source=owner-width,destination=owner,axis='vertical',words=int(vals.sum())*rhs+int(np.count_nonzero(vals)),allgather_words=y*row*rhs,packets=int(np.count_nonzero(vals))))
        if y+1<height:
            vals=incoming[y+1:];links.append(dict(source=owner+width,destination=owner,axis='vertical',words=int(vals.sum())*rhs+int(np.count_nonzero(vals)),allgather_words=(height-1-y)*row*rhs,packets=int(np.count_nonzero(vals))))
        for k in range(height-1):
            rows=[sy for sy in (y-k-1,y+k+1) if 0<=sy<height];v=incoming[rows]
            stage_peak=max(stage_peak,int(v.sum())*rhs+int(np.count_nonzero(v)))
    worst=max(links,key=lambda z:z['words']);base=max(a['allgather_words'] for a in links)
    return dict(sum_directed_link_words=sum(a['words'] for a in links),directed_links=len(links),
        maximum_directed_link_words=worst['words'],baseline_maximum_directed_link_words=base,
        ratio_of_maximum_link_loads=worst['words']/base,worst_link=worst,
        maximum_same_link_ratio=max(a['words']/a['allgather_words'] for a in links),
        maximum_two_incoming_vertical_stage_words=stage_peak,
        local_stages=width+height-2,critical_path_cycles_known=False,packing_cycles_known=False,
        throughput_speedup_inferred=False)

def case(rd,folder,saved,plan,h,knownbase):
    name=saved['name'];intent=rd.json(folder/'intent.json')
    require(intent==dict(name=name,case_index=NAMES.index(name),case_denominator=4,plan_sha256=PLAN_SHA),'Fixed per-case intent')
    require(rd.json(folder/'result.json')==saved,'Root/case result exact equality')
    zraw=rd.read(folder/'tables.npz',saved['tables'])
    with np.load(io.BytesIO(zraw),allow_pickle=False) as z:
        require(set(z.files)==set(saved['array_identities'])=={'permutation_new_to_old','permutation_old_to_new','local_masks','farther_masks','local_rank_prefix','incoming_counts','outgoing_counts','demand_bits_little'},'Closed saved table arrays');a={n:z[n].copy() for n in z.files}
    for n,v in a.items():require(dict(dtype=str(v.dtype),shape=list(v.shape),sha256=ahash(v))==saved['array_identities'][n],'Every saved array identity '+n)
    p,inv=a['permutation_new_to_old'],a['permutation_old_to_new']
    require(p.dtype==np.dtype('i8') and inv.dtype==p.dtype and p.shape==inv.shape==(3000,) and np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inv[p],np.arange(3000)),'Permutation/inverse bijection')
    require(ahash(p)==saved['permutation_sha256'] and ahash(inv)==saved['inverse_sha256'],'Permutation hashes')
    if name=='original':require(np.array_equal(p,np.arange(3000)),'Original fixed mapping')
    if name=='current_random':
        with np.load(io.BytesIO(rd.read(plan['inputs']['permutation']['path'],plan['inputs']['permutation']['identity'])),allow_pickle=False) as old:require(np.array_equal(p,old['new_to_old']),'Exact retained random mapping')
    mapped=h[p,:][:,p].tocsr();mapped.sort_indices();back=mapped[inv,:][:,inv].tocsr();back.sort_indices()
    require(np.array_equal(h.indptr,back.indptr) and np.array_equal(h.indices,back.indices) and np.array_equal(h.data.view('u4'),back.data.view('u4')),'Full original coefficient-coordinate roundtrip')
    for n in ('data','indices','indptr'):
        v=getattr(mapped,n);require(dict(dtype=str(v.dtype),shape=list(v.shape),sha256=ahash(v))==saved['canonical_CSR'][n],'Mapped canonical CSR hash')
    counts=np.array([mapped.indptr[3*i+3]-mapped.indptr[3*i] for i in range(1000)],dtype='i8');cap=int(counts.max())
    require(saved['CAP']==cap and saved['group_nnz_min']==int(counts.min()) and saved['group_nnz_mean']==float(counts.mean()) and saved['group_nnz_max']==cap and saved['csr_uniform_bytes_per_PE']==6*cap+16,'Actual candidate CSR/CAP census')
    d=np.zeros((1000,3000),dtype=bool)
    for owner in range(1000):
        d[owner,mapped.indices[mapped.indptr[3*owner]:mapped.indptr[3*owner+3]]]=True;d[owner,3*owner:3*owner+3]=True
    require(np.array_equal(np.unpackbits(a['demand_bits_little'],axis=1,count=3000,bitorder='little'),d),'Actual CSR demand bits')
    local=decoded_masks(a['local_masks'],120);far=decoded_masks(a['farther_masks'],120)
    require(local.shape==(1000,25,120) and far.shape==(1000,26,120) and np.array_equal(local,d.reshape(1000,25,120)),'All local demand bitcasts')
    rank=a['local_rank_prefix'];rx=a['incoming_counts'];tx=a['outgoing_counts']
    require(rank.dtype==rx.dtype==tx.dtype==np.dtype('<u2') and rank.shape==(1000,26) and rx.shape==(1000,24) and tx.shape==(1000,26),'Rank/count storage ABI')
    require(np.array_equal(rank[:,0],np.zeros(1000)) and np.array_equal(rank[:,1:],np.cumsum(local.sum(axis=2),axis=1)),'All compact rank prefixes')
    # Independent geometric union construction: no Schedule or candidate functions imported.
    for x in range(40):
        column=local[np.arange(x,1000,40)]
        for y in range(25):
            owner=y*40+x
            for sy in range(25):
                beyond=column[y+1:,sy] if sy<=y else column[:y,sy]
                expected=np.any(beyond,axis=0) if len(beyond) else np.zeros(120,dtype=bool)
                require(np.array_equal(far[owner,sy],expected),'Exact downstream union mask')
                require(int(tx[owner,sy])==int(expected.sum()),'Downstream payload count')
                if sy!=y:require(int(rx[owner,sy if sy<y else sy-1])==int(np.count_nonzero(local[owner,sy]|expected)),'Incoming local-OR-downstream payload count')
            north=np.any(column[:y,y],axis=0) if y else np.zeros(120,dtype=bool)
            require(np.array_equal(far[owner,25],north) and int(tx[owner,25])==int(north.sum()),'Own-source north mask/count')
    global_rows=rd.json(folder/'global-csr-identities.json',saved['global_csr_identities']);compact_rows=rd.json(folder/'compact-csr-identities.json',saved['compact_csr_identities'])
    require(len(global_rows)==len(compact_rows)==1000,'All1000 stored initializer identities')
    checked=0
    for owner,(g,c) in enumerate(zip(global_rows,compact_rows)):
        require(g['owner']==c['owner']==owner and g['nnz']==c['nnz']==int(counts[owner]),'Initializer owner/nnz')
        lo,hi=map(int,(mapped.indptr[3*owner],mapped.indptr[3*owner+3]));ids=mapped.indices[lo:hi]
        rank_global=np.cumsum(d[owner],dtype='i4')-1;slot=rank_global[ids]
        inverse_global=np.flatnonzero(d[owner]);require(np.array_equal(inverse_global[slot],ids),'Every compact address inversely recovers mapped CSR global coordinate')
        values=np.zeros(cap,dtype='<f4');glob=np.zeros(cap,dtype='<u2');compact=np.zeros(cap,dtype='<u2')
        values[:hi-lo]=mapped.data[lo:hi];glob[:hi-lo]=ids;compact[:hi-lo]=slot
        ptr=(mapped.indptr[3*owner:3*owner+4]-lo).astype('<u4')
        require(g['csr_values']==c['csr_values']==ahash(values) and g['csr_rowptr']==c['csr_rowptr']==ahash(ptr),'All padded coefficient and row-pointer bits')
        require(g['csr_columns']==ahash(glob) and c['csr_columns']==ahash(compact) and c['compact_slots']==len(inverse_global),'Both distinct padded column initializer representations')
        checked+=hi-lo
    require(checked==1259670 and saved['compact_column_proof']['compact_column_entries_checked']==checked and saved['compact_column_proof']['rank_lookup_per_nonzero'] is False and saved['compact_column_proof']['extra_runtime_global_ID_table'] is False,'Compact replacement scope')
    rows=[]
    for rhs,c in zip((1,2),saved['censuses']):
        q=scalar_counts(local,far,rx,tx,cap,rhs,knownbase)
        require(c['rhs']==rhs and c['payload_words']==q['payload'] and c['header_words']==q['headers'] and c['total_link_words']==q['total'] and c['exact_allgather_words']==q['allgather'] and c['link_word_reduction']==q['reduction'],'Independent exact traffic arithmetic')
        require(c['horizontal_messages']==39000 and c['vertical_messages']==q['headers'] and c['all_possible_vertical_messages']==24000 and c['empty_vertical_messages']==24000-q['headers'],'Independent message denominator')
        nonzero=rx[rx>0].astype('f8')
        expected_nonempty=float(np.mean(nonzero/120)) if len(nonzero) else 0.0
        require(np.isclose(c['union_nonempty_mean'],expected_nonempty,rtol=0,atol=1e-14) and np.isclose(c['union_all_possible_mean'],q['vertical']/(24000*120),rtol=0,atol=1e-14) and c['full_source_row_packets']==int(np.count_nonzero(rx==120)),'Downstream union density/full packet statistics')
        require(c['max_bitset_exchange_bytes']==int(q['exchange'].max()) and c['max_action_exchange_bytes']==int(q['action'].max()),'Both encoding maxima, not only mean')
        require(c['proxy_plus4096_max']==int(q['proxy'].max())+4096 and c['proxy_plus4096_exceeds48128']==int(np.count_nonzero(q['proxy']+4096>48128)),'Conservative memory/admission maxima')
        for i,r in enumerate(c['per_PE']):
            require(r==dict(owner=i,compact_slots=int(q['slots'][i]),action_table_exchange_bytes=int(q['action'][i]),bitset_exchange_bytes=int(q['exchange'][i]),uniform_CSR_bytes=6*cap+16,static_proxy=int(q['proxy'][i]),static_proxy_plus4096=int(q['proxy'][i])+4096),'Every PE memory census')
        require(c['stages']==63 and c['global_barriers']==0 and c['compiled_fit'] is False and c['RHS2_fullsolver_fit'] is False,'Structural-only scope')
        selected=[m for m in saved['models'] if m['input_bits_sha256']==saved['models'][2*(rhs-1)]['input_bits_sha256']]
        require(len(selected)==2 and {m['receive_first'] for m in selected}=={False,True},'Both fixed callback completion orders')
        pattern=np.arange(3000*rhs,dtype='u4').reshape(3000,rhs)+np.uint32(0x3f000000);pattern[0]=0x80000000;pattern[-1]=0
        inputhash=ahash(pattern);pattern[(pattern&0x7fffffff)==0]=0
        expected=np.concatenate([pattern[d[i]] for i in range(1000)])
        for m in selected:
            require(m['input_bits_sha256']==inputhash and m['compact_output_sha256']==ahash(expected) and m['all_demanded_bits_equal'] is True and m['finished']==1000 and m['payload_words']==q['payload'] and m['header_words']==q['headers'] and m['scatter_words']==int(q['slots'].sum())*rhs,'Saved model expected output/traffic census')
        links=link_loads(rx,40,25,3,rhs);require(links['sum_directed_link_words']==q['total'],'Directed link sum equals complete traffic')
        rows.append(dict(rhs=rhs,link_word_reduction=q['reduction'],maximum_exchange_bytes=int(q['exchange'].max()),maximum_proxy_plus4096=int(q['proxy'].max())+4096,PEs_above_reserve_gate=int(np.count_nonzero(q['proxy']+4096>48128)),directed_link_load=links))
    admitted=all(q['link_word_reduction']>=.25 for q in rows) and rows[0]['PEs_above_reserve_gate']==0
    require(saved['passes_prospective_structural_admission'] is admitted and saved['native_admission_automatic'] is False,'Unchanged prospective decision')
    require(saved['dependency_dag']['acyclic'] is True and saved['dependency_dag']['message_events']==39000+int(np.count_nonzero(rx)) and saved['dependency_dag']['native_liveness_proven'] is False,'Saved pinned DAG scope/message census')
    return dict(name=name,CAP=cap,all1259670_compact_and_global_column_bits_checked=True,all1000_memory_rows_checked=True,censuses=rows,passes_structural_admission=admitted,compiled_fit=False,native_liveness_proven=False)

def audit(output):
    rd=Reader();plan=rd.json(HERE/'plan-v1.json',PLAN_SHA)
    require(plan['names']==list(NAMES) and plan['thresholds']==dict(minimum_link_word_reduction_both_widths=.25,additional_code_reserve=4096,static_gate=48128),'Prospective four cases and thresholds')
    for n,e in plan['sources_and_tests'].items():rd.read(HERE/n,e)
    inputs={n:rd.read(e['path'],e['identity']) for n,e in plan['inputs'].items()}
    capture=rd.json(HERE/'construction-capture-v1/result.json')
    require(capture['passed'] is True and capture['returncode']==0 and capture['failure'] is None and capture['known_terminated'] is True and capture['limit_seconds']==120,'One bounded completed construction')
    root=HERE/'result-v1';r=rd.json(root/'result.json',RESULT_SHA);intent=rd.json(root/'intent.json')
    require(intent['plan_sha256']==PLAN_SHA and intent['plan']==plan and intent['new_solver_trajectories']==0,'Actual construction intent')
    require(r['status']=='PASS_FIXED_MAPPING_BITSET_HOST_SCREEN_ONLY' and r['names']==list(NAMES) and [c['name'] for c in r['cases']]==list(NAMES) and r['plan_sha256']==PLAN_SHA,'Closed four-case result')
    for key in ('compiled_fit','RHS2_fullsolver_fit','native_execution','performance_claimed'):require(r[key] is False,'No expanded claim '+key)
    h=sparse.load_npz(io.BytesIO(inputs['H32']));h64=sparse.load_npz(io.BytesIO(inputs['H64']))
    require(h.shape==(3000,3000) and h.nnz==1259670 and h.dtype==np.dtype('f4') and np.array_equal(h.indptr,h64.indptr) and np.array_equal(h.indices,h64.indices) and np.array_equal(h.data.view('u4'),h64.data.astype('f4').view('u4')),'Exact original represented matrix cast')
    receipt=json.loads(inputs['compile_receipt']);require(receipt['files']['memory.json']==identity(inputs['memory']),'Actual compile memory byte join')
    memory=json.loads(inputs['memory']);compute=[a for a in memory['images'] if Path(a['file']).parent.as_posix()=='bin'];require(len(compute)==1000,'Compute-only linked memory denominator')
    end=max(max(s['address']+s['bytes'] for s in a['allocated_low_sections']) for a in compute);base=end-12000-(6*1310+16)
    require(r['linked_memory_reference']['conservative_other_allocation']==base and r['linked_memory_reference']['max_current_low_end']==end,'Same conservative maximum-base subtraction')
    rows=[case(rd,root/a['name'],a,plan,h,base) for a in r['cases']]
    rd.finish();result=dict(status='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT',plan_sha256=PLAN_SHA,cases=rows,
        source=identity(Path(__file__).read_bytes()),input_files=rd.files,production_mapping_constructions=0,new_solver_trajectories=0,
        actual_new_code_footprint_known=False,compiled_fit=False,RHS2_fullsolver_fit=False,native_liveness_proven=False,
        RCM_and_geometric_algorithm_not_independently_reexecuted=True,solver_acceptance_inherited=False,performance_claimed=False)
    output=Path(output);require(not output.exists(),'Exclusive audit output')
    with output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({'status':result['status'],'cases':rows},indent=2));return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);audit(p.parse_args().output)
