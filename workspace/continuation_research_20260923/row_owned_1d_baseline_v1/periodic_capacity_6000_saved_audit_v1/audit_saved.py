"""Independent saved structural audit. No producer/schedule, H product or solver."""
import os
for _k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[_k]='1'
import argparse,hashlib,io,json,time,types
from collections import deque
from pathlib import Path
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;SOURCE=BASE/'periodic_capacity_6000_v1'
PLAN_SHA='41e165885a00feab1b92f6364507d7e9bcea6bcb8208cf75d20e3b3e3f188a2d'
RESULT_SHA='7711eae8e802e17c08af8575f06e36f08e6644a6d30720dee5f64a4468f439ee'
PURE=BASE/'mapping_bitset_screen_v1/audit_saved.py'
PURE_SHA='11dba2134113ef9c735b9daeca4bee516b616c310be821734d20dacd84a34820'

def need(v,s):
    if not bool(v):raise ValueError(s)
def identity(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def ahash(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def helper():
    raw=PURE.read_bytes();need(identity(raw)['sha256']==PURE_SHA,'Pinned independent pure audit helper')
    m=types.ModuleType('independent_saved_structural_helpers');m.__file__=str(PURE)
    exec(compile(raw,str(PURE),'exec'),m.__dict__);return m
def arrays(raw):
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}
def permutation(p,inv,n):
    need(p.dtype==inv.dtype==np.dtype('i8') and p.shape==inv.shape==(n,) and
         np.array_equal(np.sort(p),np.arange(n)) and np.array_equal(inv[p],np.arange(n)),'Exact permutation inverse')
def mapping_copy(p,old,width,height):
    n=3*width*height;need(old.dtype==np.dtype('i8') and old.shape==(n,) and np.array_equal(np.sort(old),np.arange(n)),'Old full mapping')
    a=p.reshape(height,2*width,3)
    need(np.array_equal(a[:,:width],old.reshape(height,width,3)) and
         np.array_equal(a[:,width:],old.reshape(height,width,3)+n),'Exact horizontal mapping copies')

def zero_pairs(raw,n,count):
    lines=raw.decode('ascii').splitlines();start=lines.index('offdiag tag_i tag_j dx dy dz value')+1
    previous=(-1,-1);zeros=[];seen=0;ended=False
    for line in lines[start:]:
        if line=='end':ended=True;break
        a=line.split();need(len(a)==6,'Complete raw edge rows');i,j=int(a[0])-1,int(a[1])-1
        need(0<=i<j<n and (i,j)>previous,'Raw sorted unique edge IDs');previous=(i,j)
        v=np.asarray(a[2:],dtype='f8');need(np.isfinite(v).all(),'Finite raw edge');seen+=1
        if v[3]==0.:zeros.append((i,j))
    need(ended and seen==count,'Exact raw edge denominator');return np.asarray(zeros,dtype='i8').reshape(-1,2)

def lifted_rows(original,mapped,p,xyz,lengths,q,guard=lambda:None):
    """Check each saved row in original coordinates, without constructing a lifted CSR."""
    n=original.shape[0];need(original.dtype==mapped.dtype==np.dtype('f4') and original.has_canonical_format and
        mapped.has_canonical_format and mapped.shape==(2*n,2*n) and mapped.nnz==2*original.nnz,'Canonical saved lifted shape')
    need(q.dtype==np.dtype('f4') and q.shape==(2*n,) and np.array_equal(q[:n].view('u4'),q[n:].view('u4')),'Exact repeated q bits')
    max_d=max_r2=0.;checked=0;big=lengths.copy();big[0]*=2
    for row in range(2*n):
        if row%64==0:guard()
        oldrow=int(p[row]);tile,i=divmod(oldrow,n);lo,hi=map(int,mapped.indptr[row:row+2]);cols=p[mapped.indices[lo:hi]]
        source_cols=cols%n;order=np.argsort(source_cols,kind='stable');source_cols=source_cols[order]
        a,b=map(int,original.indptr[i:i+2]);expected=original.indices[a:b]
        need(np.array_equal(source_cols,expected),'Every saved row exactly covers source columns')
        need(np.array_equal(mapped.data[lo:hi][order].view('u4'),original.data[a:b].view('u4')),'Every saved coefficient bit')
        delta=xyz[expected]-xyz[i];shifts=-np.rint(delta/lengths).astype('i8');old_d=delta+shifts*lengths
        need(np.all(np.abs(shifts)<=1),'Unique wrapped source image')
        expected_tiles=(tile+shifts[:,0])%2;dest=cols[order]
        need(np.array_equal(dest//n,expected_tiles),'Every destination sheet parity')
        displacement=delta.copy();displacement[:,0]+=(dest//n-tile)*lengths[0]
        displacement-=np.rint(displacement/big)*big
        max_d=max(max_d,float(np.max(np.abs(displacement-old_d),initial=0)))
        max_r2=max(max_r2,float(np.max(np.abs(np.sum(displacement**2,axis=1)-np.sum(old_d**2,axis=1)),initial=0)))
        need(np.array_equal(q[dest].view('u4'),q[expected].view('u4')),'Every repeated original-order q operand')
        checked+=hi-lo
    need(max_d<=1e-11 and max_r2<=1e-11,'Fixed lifted displacement envelope')
    tr=mapped.T.tocsr();tr.sort_indices()
    need(np.array_equal(mapped.indptr,tr.indptr) and np.array_equal(mapped.indices,tr.indices) and
         np.array_equal(mapped.data.view('u4'),tr.data.view('u4')),'Bitwise symmetric saved CSR')
    need(np.array_equal(mapped.diagonal().view('u4'),original.diagonal()[p%n].view('u4')),'All saved diagonal bits')
    return dict(coefficients_checked=checked,max_displacement_error=max_d,max_squared_distance_error=max_r2,
                original_order_operand_bits_checked=True,no_new_product=True)

def decode_and_union(a,mapped,width,height,pure,guard=lambda:None):
    owners=width*height;row=3*width;n=3*owners
    local=pure.decoded_masks(a['local_masks'],row);far=pure.decoded_masks(a['farther_masks'],row)
    need(local.shape==(owners,height,row) and far.shape==(owners,height+1,row),'Full geometry mask shapes')
    rank,rx,tx=(a[k] for k in ('local_rank_prefix','incoming_counts','outgoing_counts'))
    need(rank.dtype==rx.dtype==tx.dtype==np.dtype('<u2') and rank.shape==(owners,height+1) and
         rx.shape==(owners,height-1) and tx.shape==(owners,height+1),'Exact rank/count ABI')
    demand=np.zeros((owners,n),dtype=bool)
    for o in range(owners):demand[o,mapped.indices[mapped.indptr[3*o]:mapped.indptr[3*o+3]]]=True;demand[o,3*o:3*o+3]=True
    need(np.array_equal(local.reshape(owners,n),demand),'Every local bit equals actual CSR demand')
    need(np.all(rank[:,0]==0) and np.array_equal(rank[:,1:],np.cumsum(local.sum(axis=2),axis=1)),'Every compact rank prefix')
    transit=0
    for x in range(width):
        guard();column=local[x::width]
        for y in range(height):
            o=y*width+x
            for sy in range(height):
                others=column[y+1:,sy] if sy<=y else column[:y,sy]
                want=np.any(others,axis=0) if len(others) else np.zeros(row,dtype=bool)
                need(np.array_equal(far[o,sy],want) and int(tx[o,sy])==int(want.sum()),'Every downstream union and count')
                if sy!=y:
                    union=local[o,sy]|want;need(int(rx[o,sy if sy<y else sy-1])==int(union.sum()),'Every incoming union count')
                    transit+=int(np.count_nonzero(want&~local[o,sy]))
            want=np.any(column[:y,y],axis=0) if y else np.zeros(row,dtype=bool)
            need(np.array_equal(far[o,height],want) and int(tx[o,height])==int(want.sum()),'Own north union and count')
    return local,far,demand,dict(all_action_entries_checked=int(rx.sum()),transit_entries_checked=transit,
        bytes_per_PE=sum(a[k].nbytes//owners for k in ('local_masks','farther_masks','local_rank_prefix','incoming_counts','outgoing_counts')),
        membership_position_bound_per_PE=(height+2)*row,all_transcoded_bits_equal=True,popcount_or_ctz_required=False,superlinear_rank_search=False)

def dependency_summary(local,far,width,height,guard=lambda:None):
    """Build only saved-table message dependencies, no Schedule or data simulation."""
    owners=width*height;graph={};claims={}
    def request(owner,axis,k,send,state):
        y,x=divmod(owner,width)
        if axis==0:
            direction=1 if (send and state==0) or (not send and state==1) else -1
            peer=owner+direction
            if not 0<=x+direction<width:return None
            sx=x-k if send and state==0 else x+k if send else x-k-1 if state==0 else x+k+1
            if not 0<=sx<width:return None
            src,dst=(owner,peer) if send else (peer,owner)
            return (axis,k,src,dst),(y*width+sx)
        direction=1 if (send and state==0) or (not send and state==1) else -1
        peer=owner+direction*width
        if not 0<=y+direction<height:return None
        sy=y-k if send and state==0 else y+k if send else y-k-1 if state==0 else y+k+1
        if not 0<=sy<height:return None
        if send:bits=far[owner,height if sy==y and state==1 else sy]
        else:bits=local[owner,sy]|far[owner,sy]
        if not bits.any():return None
        src,dst=(owner,peer) if send else (peer,owner)
        return (axis,k,src,dst),(sy,np.packbits(bits,bitorder='little').tobytes())
    for owner in range(owners):
        if owner%32==0:guard()
        retired=set()
        for axis,limit in ((0,width-1),(1,height-1)):
            for k in range(limit):
                finished=[]
                for send in (False,True):
                    prior=set(retired)
                    for state in (0,1):
                        req=request(owner,axis,k,send,state)
                        if req is None:continue
                        event,signature=req;record=claims.setdefault(event,{})
                        need(send not in record,'One endpoint per message');record[send]=signature;graph.setdefault(event,set())
                        for predecessor in prior:graph.setdefault(predecessor,set()).add(event)
                        prior={event}
                    finished.append(prior)
                retired=finished[0]|finished[1]
    need(all(set(v)=={False,True} and v[False]==v[True] for v in claims.values()),'All reciprocal exact message sequences')
    degree={v:0 for v in graph};depth={v:1 for v in graph}
    for targets in graph.values():
        for target in targets:degree[target]+=1
    queue=deque(v for v in graph if degree[v]==0);done=0
    while queue:
        v=queue.popleft();done+=1
        if done%4096==0:guard()
        for target in graph[v]:
            depth[target]=max(depth[target],depth[v]+1);degree[target]-=1
            if degree[target]==0:queue.append(target)
    need(done==len(graph),'Saved-table dependency DAG acyclic')
    return dict(acyclic=True,message_events=done,dependency_edges=sum(map(len,graph.values())),
        abstract_longest_message_dependency_chain=max(depth.values(),default=0),graph_is_finite_queue_or_timing_model=False,
        reciprocal_messages_verified=True,global_stage_barriers=0,covers_all_fair_orders_in_atomic_rendezvous_DAG=True,native_liveness_proven=False)

def initializers(mapped,demand,cap,grows,crows,guard=lambda:None):
    owners=len(demand);need(len(grows)==len(crows)==owners,'Every initializer owner');checked=0
    for owner,(g,c) in enumerate(zip(grows,crows)):
        if owner%64==0:guard()
        lo,hi=map(int,(mapped.indptr[3*owner],mapped.indptr[3*owner+3]));nnz=hi-lo;ids=mapped.indices[lo:hi]
        inverse=np.flatnonzero(demand[owner]);slots=np.searchsorted(inverse,ids)
        need(np.all(slots<len(inverse)) and np.array_equal(inverse[slots],ids),'Every compact slot inverse')
        values=np.zeros(cap,dtype='<f4');glob=np.zeros(cap,dtype='<u2');compact=np.zeros(cap,dtype='<u2')
        values[:nnz]=mapped.data[lo:hi];glob[:nnz]=ids;compact[:nnz]=slots
        ptr=(mapped.indptr[3*owner:3*owner+4]-lo).astype('<u4')
        need(g==dict(owner=owner,nnz=nnz,csr_values=ahash(values),csr_columns=ahash(glob),csr_rowptr=ahash(ptr)),'Every global initializer byte hash')
        need(c==dict(owner=owner,nnz=nnz,compact_slots=len(inverse),csr_values=ahash(values),csr_columns=ahash(compact),csr_rowptr=ahash(ptr)),'Every compact initializer byte hash')
        checked+=nnz
    return checked

def audit(output):
    start=time.monotonic();pure=helper();rd=pure.Reader();rd.read(PURE,PURE_SHA)
    def guard():need(time.monotonic()-start<110,'Independent audit cooperative110s bound')
    plan=rd.json(SOURCE/'plan-v1.json',PLAN_SHA);r=rd.json(SOURCE/'result-v1/result.json',RESULT_SHA)
    need(plan['geometry']==[80,25] and plan['source_geometry']==[40,25] and plan['owned_rows']==3 and
         plan['thresholds']==dict(link_reduction_both_rhs=.25,extra_code_reserve=4096,static_gate=48128) and
         plan['attempts']==1 and plan['new_products']==plan['new_solves']==plan['new_mapping_searches']==0,'Fixed prospective scope')
    for k,v in plan['sources'].items():rd.read(SOURCE/k,v)
    raw={k:rd.read(v['path'],v['identity']) for k,v in plan['inputs'].items()}
    rd.read(SOURCE/'ROOT_CONSTRUCTION_DECISION.md')
    caprun=rd.json(SOURCE/'root-run-capture-v1/result.json')
    need(caprun['passed'] is True and caprun['known_terminated'] is True and caprun['failure'] is None and
         caprun['returncode']==0 and caprun['processes']==1 and caprun['limit_seconds']==120,'Preserved single bounded producer')
    args=caprun['command'];need(Path(args[2]).resolve()==(SOURCE/'screen.py').resolve() and args[3]=='--plan' and
         Path(args[4]).resolve()==(SOURCE/'plan-v1.json').resolve() and args[5:7]==['--plan-sha256',PLAN_SHA] and
         args[7]=='--output' and Path(args[8]).resolve()==(SOURCE/'result-v1').resolve(),'Actual producer command join')
    need(rd.json(SOURCE/'result-v1/intent.json')==dict(plan_sha256=PLAN_SHA,plan=plan),'Exact original intent')
    need(r['status']=='PASS_FIXED_SYNTHETIC_TWO_SHEET_CAPACITY_SCREEN' and r['plan_sha256']==PLAN_SHA and
         r['source_atoms']==3000 and r['tiled_atoms']==6000 and r['PE_geometry']==[80,25] and r['new_H_products']==0,'Saved fixed screen result')
    files={k:rd.read(SOURCE/'result-v1'/k,v) for k,v in r['artifacts'].items()}
    need(set(files)=={'tables.npz','global-csr-identities.json','compact-csr-identities.json','mapped-H32.npz'},'Closed artifact set')
    a=arrays(files['tables.npz']);need(set(a)=={'permutation_new_to_old','permutation_old_to_new','zero_edges_original','zero_edges_tiled','q_repeated_original','chi_repeated_original','local_masks','farther_masks','local_rank_prefix','incoming_counts','outgoing_counts'},'Closed table schema')
    validation=json.loads(raw['source_validation']);need(validation['status']=='PASS_SOURCE_FRAME' and validation['failed_gates']==[] and all(validation['gates'].values()),'Complete qualified original source')
    need(validation['inputs']['waferqeq_1_997.wqeq']==dict(size=len(raw['raw_export']),sha256=identity(raw['raw_export'])['sha256']),'Original raw export custody')
    for name,key in (('H64','source_hessian_csr.npz'),('geometry','source_vectors.npz')):need(validation['outputs'][key]==identity(raw[name]),'Original source artifact '+name)
    h64=sparse.load_npz(io.BytesIO(raw['H64']));h32=sparse.load_npz(io.BytesIO(raw['H32']));mapped=sparse.load_npz(io.BytesIO(files['mapped-H32.npz']))
    need(h64.dtype==np.dtype('f8') and h32.shape==h64.shape==(3000,3000) and h32.nnz==h64.nnz==1259670 and
         np.array_equal(h64.indptr,h32.indptr) and np.array_equal(h64.indices,h32.indices) and
         np.array_equal(h64.data.astype('f4').view('u4'),h32.data.view('u4')),'Exact complete source32 cast')
    geometry=arrays(raw['geometry']);xyz=geometry['raw_atom_values'][:,3:6];lengths=np.diag(geometry['cell'])
    need(np.array_equal(geometry['cell'],np.eye(3)*31.0430456) and np.array_equal(geometry['box_origin'],np.zeros(3)) and
         np.all(geometry['periodic']==1) and np.array_equal(geometry['atom_ids'],np.arange(1,3001)) and
         np.all((xyz>=0)&(xyz<lengths)) and np.all(lengths>20),'Unique-image original geometry')
    p,inv=a['permutation_new_to_old'],a['permutation_old_to_new'];permutation(p,inv,6000)
    oldtables=arrays(raw['geometric_tables']);mapping_copy(p,oldtables['permutation_new_to_old'],40,25)
    zeros=zero_pairs(raw['raw_export'],3000,628337);need(np.array_equal(zeros,a['zero_edges_original']) and zeros.shape==(2,2),'Both omitted source zero pairs')
    expected=set()
    for i,j in zeros:
        dx=xyz[j]-xyz[i];mx=int(-np.rint(dx[0]/lengths[0]));need(np.sum((dx-np.rint(dx/lengths)*lengths)**2)<=100,'Omitted zero is an edge')
        for tile in (0,1):expected.add(tuple(sorted((tile*3000+int(i),((tile+mx)%2)*3000+int(j)))))
    need(a['zero_edges_tiled'].dtype==np.dtype('i8') and np.array_equal(a['zero_edges_tiled'],np.asarray(sorted(expected),dtype='i8')) and len(expected)==4,'All four omitted lifted zeros')
    prior=json.loads(raw['prior_result']);pa=json.loads(raw['prior_audit']);pv=arrays(raw['prior_vectors']);seed=arrays(raw['permutation'])
    permutation(seed['new_to_old'],seed['old_to_new'],3000)
    need(prior['vectors']==identity(raw['prior_vectors']) and prior['plan']==identity(raw['prior_plan']) and pa['qualified_case_count']==1 and
         pa['status']=='PASS_SINGLE_P2_ALLPRODUCT_OUTCOME_AUDITED' and pa['plan']==identity(raw['prior_plan']) and pa['cases'][0]['endpoint_acceptance_proven'] is True and
         pa['cases'][0]['source_case_files']['result.json']==identity(raw['prior_result']) and pa['cases'][0]['source_case_files']['vectors.npz']==identity(raw['prior_vectors']),'Prior accepted q custody')
    qold=pv['checkpoint_q_after'];need(qold.dtype==np.dtype('f4') and qold.shape==(5,3000),'Saved five checkpoints')
    need(np.array_equal(a['q_repeated_original'].view('u4'),np.tile(qold[-1][seed['old_to_new']],2).view('u4')),'Saved repeated q exact inverse')
    chi=arrays(raw['solver_inputs'])['chi'];need(np.array_equal(a['chi_repeated_original'].view('u4'),np.tile(chi,2).view('u4')),'Saved repeated original chi bits')
    coefficient_check=lifted_rows(h32,mapped,p,xyz,lengths,a['q_repeated_original'],guard)
    for k in ('data','indices','indptr'):
        v=getattr(mapped,k);need(r['coefficient_coordinate_identity'][k]==dict(dtype=str(v.dtype),shape=list(v.shape),sha256=ahash(v)),'Mapped array identity '+k)
    cap=int(np.diff(mapped.indptr[::3]).max());need(cap==r['CAP']==1327 and mapped.nnz==r['nnz']==2519340,'Exact saved CAP and coefficient census')
    local,far,demand,transcode=decode_and_union(a,mapped,80,25,pure,guard);need(transcode==r['transcode'],'Complete independent bitset transcode census')
    checked=initializers(mapped,demand,cap,json.loads(files['global-csr-identities.json']),json.loads(files['compact-csr-identities.json']),guard)
    need(checked==mapped.nnz==r['compact_column_proof']['compact_column_entries_checked'] and r['compact_column_proof']['extra_runtime_global_ID_table'] is False and
         r['compact_column_proof']['rank_lookup_per_nonzero'] is False,'Compact-coordinate replacement scope')
    dag=dependency_summary(local,far,80,25,guard);need(dag==r['dependency_dag'],'Exact saved-table dependency graph summary')
    mem=json.loads(raw['memory']);receipt=json.loads(raw['compile_receipt']);need(receipt['files']['memory.json']==identity(raw['memory']),'Actual retained memory receipt')
    images=[x for x in mem['images'] if Path(x['file']).parent.as_posix()=='bin'];need(len(images)==mem['stored_compute_images']==1000,'Compute-only memory denominator')
    ends=[max(s['address']+s['bytes'] for s in x['allocated_low_sections']) for x in images]
    sections=[{s['name']:s['bytes'] for s in x['allocated_low_sections']} for x in images]
    base=dict(conservative_other_allocation=max(ends)-12000-(6*1310+16),old_CAP=1310,old_CSR_payload=6*1310+16,old_global_vector=12000,max_current_low_end=max(ends),
              text_min=min(s.get('.text',0) for s in sections),text_max=max(s.get('.text',0) for s in sections),task_bytes_max=max(s.get('.task_table',0) for s in sections))
    need(base==r['retained_allocation_model'],'Every retained allocation term')
    summaries=[];rx,tx=a['incoming_counts'],a['outgoing_counts'];need(len(r['censuses'])==2,'Both RHS outcomes retained')
    for rhs,c in zip((1,2),r['censuses']):
        guard();q=pure.scalar_counts(local,far,rx,tx,cap,rhs,base['conservative_other_allocation'])
        for field,want in dict(rhs=rhs,payload_words=q['payload'],header_words=q['headers'],total_link_words=q['total'],exact_allgather_words=q['allgather'],link_word_reduction=q['reduction'],
            horizontal_messages=158000,vertical_messages=q['headers'],all_possible_vertical_messages=48000,empty_vertical_messages=48000-q['headers'],full_source_row_packets=int(np.count_nonzero(rx==240)),
            stages=103,global_barriers=0,compact_slots_min=int(q['slots'].min()),compact_slots_median=float(np.median(q['slots'])),compact_slots_max=int(q['slots'].max()),
            max_bitset_exchange_bytes=int(q['exchange'].max()),max_action_exchange_bytes=int(q['action'].max()),proxy_plus4096_max=int(q['proxy'].max())+4096,
            proxy_plus4096_exceeds48128=int(np.count_nonzero(q['proxy']+4096>48128)),compiled_fit=False,RHS2_fullsolver_fit=False).items():need(c[field]==want,'Exact census '+field)
        need(np.isclose(c['union_nonempty_mean'],np.mean(rx[rx>0]/240),rtol=0,atol=1e-14) and
             np.isclose(c['union_all_possible_mean'],q['vertical']/(48000*240),rtol=0,atol=1e-14),'Both union denominator means')
        need(len(c['per_PE'])==2000,'Complete PE denominator')
        for owner,row in enumerate(c['per_PE']):need(row==dict(owner=owner,compact_slots=int(q['slots'][owner]),action_table_exchange_bytes=int(q['action'][owner]),bitset_exchange_bytes=int(q['exchange'][owner]),
            uniform_CSR_bytes=6*cap+16,static_proxy=int(q['proxy'][owner]),static_proxy_plus4096=int(q['proxy'][owner])+4096),'Every PE resource row')
        links=pure.link_loads(rx,80,25,3,rhs)
        need(c['directed_links']==dict(total_link_words=links['sum_directed_link_words'],max_directed_link_words=links['maximum_directed_link_words'],allgather_max_directed_link_words=links['baseline_maximum_directed_link_words'],
            maximum_same_link_ratio=links['maximum_same_link_ratio'],critical_path_cycles_known=False),'Every directed-link total/maximum')
        summaries.append(dict(rhs=rhs,maximum_proxy_plus4096=int(q['proxy'].max())+4096,PEs_over48128=int(np.count_nonzero(q['proxy']+4096>48128)),link_word_reduction=q['reduction']))
    replica=base['conservative_other_allocation']+6*cap+16+24000;lower=base['text_min']+6*cap+16+24000
    need(r['retained_code_allgather_projection']==replica and r['retained_min_text_plus_CSR_replica_lower_model']==lower,'Both explicit retained-code projection models')
    eligible=all(s['link_word_reduction']>=.25 for s in summaries) and summaries[0]['PEs_over48128']==0 and replica>48128
    need(r['passes_fixed_structural_falsifier'] is eligible,'Prospective rule unchanged')
    for k in ('geometry_specific_compiled_footprint_known','allgather_impossibility_proven','tiled_SPD_proven','antisymmetric_modes_tested','native_execution','native_admission_automatic','RHS2_fit_proven','compiled_fit','solver_acceptance_proven','performance_claimed'):need(r[k] is False,'No expanded claim '+k)
    need(r['synthetic_replication_not_new_chemistry'] is True and r['original_term_order_operand_identity'] is True and r['exact_fixed_mapping_copies']==2,'Saved narrow scientific scope')
    source_support=validation['independent_reconstruction'];need(source_support['pairs_examined']==4498500 and source_support['raw_pairs']==628337 and
         source_support['raw_zero_values']==2 and source_support['unique_image_premise'] is True and source_support['nearest_cutoff_squared_margin']>1e-10,'Inherited complete original geometry proof')
    need(r['original_support']['raw_half_edges']==628337 and r['tiled_support']['raw_half_edges']==1256674 and r['tiled_support']['raw_zero_half_edges']==4 and
         r['tiled_support']['unordered_pairs_examined']==17997000,'Original producer support census')
    guard();rd.finish();out=dict(status='PASS_INDEPENDENT_SAVED_6000_STRUCTURAL_AUDIT',plan_sha256=PLAN_SHA,result_sha256=RESULT_SHA,
        coefficient_coordinate_check=coefficient_check,all2000_initializer_rows_checked=True,all2000_memory_rows_checked=True,transcode=transcode,dependency_dag=dag,
        censuses=summaries,retained_code_allgather_projection=replica,passes_fixed_structural_falsifier=eligible,
        complete_original_geometry_inherited_from_qualified_validator=True,tiled_completeness_via_unique_image_covering_and_all_saved_edge_parities=True,
        tiled_all_pairs_enumeration_reexecuted=False,new_matrices_constructed=0,new_H_products=0,new_solves=0,
        compiled_fit=False,native_liveness_proven=False,tiled_SPD_proven=False,chemical_generality_proven=False,solver_acceptance_proven=False,performance_claimed=False,
        input_files=rd.files,auditor=identity(Path(__file__).read_bytes()),elapsed_seconds=time.monotonic()-start)
    output=Path(output);need(not output.exists(),'Exclusive audit output')
    with output.open('x',encoding='utf8') as f:json.dump(out,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=out['status'],censuses=summaries)));return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);audit(p.parse_args().output)
