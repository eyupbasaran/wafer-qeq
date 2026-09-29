"""Independent saved-only temporal structural audit. No encoder/producer imports."""
import os
for _n in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[_n]='1'
import argparse,hashlib,io,json,time,types
from pathlib import Path
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
PLAN='d51eaa374af7361c35ce068cb94635396327bceb465939ac32795ae24c035a92'
RESULT='30e4bd6c336b1deb22ca7ee059e365f3fd58e6cbe11be870df9fa433042efe38'
COUNTER='11dba2134113ef9c735b9daeca4bee516b616c310be821734d20dacd84a34820'
NAMES=('geometric_rcb','current_random')
FILES=('audit_saved.py','test_audit_saved.py','AUDIT_PROTOCOL.md')
def need(v,s):
 if not bool(v):raise ValueError(s)
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def ahash(a):return ident(np.ascontiguousarray(a).tobytes())['sha256']
def stats(a):
 a=np.asarray(a,dtype='i8');k,n=np.unique(a,return_counts=True)
 return dict(minimum=int(a.min()),median=float(np.median(a)),maximum=int(a.max()),histogram={str(int(x)):int(y) for x,y in zip(k,n)})
class Reader:
 def __init__(self):self.files={};self.start=time.monotonic()
 def guard(self):need(time.monotonic()-self.start<110,'Fixed110s cooperative audit bound')
 def read(self,path,pin=None):
  self.guard();p=Path(path).resolve();need(p.is_file() and not p.is_symlink() and p.stat().st_size<=64*1024**2,'Bounded regular evidence')
  before=p.stat();raw=p.read_bytes();after=p.stat();got=ident(raw)
  need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Stable read')
  need(pin is None or (got['sha256']==pin if isinstance(pin,str) else got==pin),'Exact evidence identity '+str(p))
  key=str(p);need(key not in self.files or self.files[key]==got,'Repeated evidence stable');self.files[key]=got
  need(sum(x['bytes'] for x in self.files.values())<=512*1024**2,'Bounded evidence inventory');return raw
 def js(self,path,pin=None):return json.loads(self.read(path,pin))
 def finish(self):
  for path,pin in list(self.files.items()):self.read(path,pin)
def arrays(raw):
 with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}
def counter(rd,path):
 raw=rd.read(path,COUNTER);m=types.ModuleType('independent_structural_counter');m.__file__=str(path)
 exec(compile(raw,str(path),'exec'),m.__dict__);return m
def meta(count):
 exact=6*count+1232;aligned=(exact+3)//4*4
 return dict(descriptors=count,descriptor_bytes=6*count,offset_bytes=108,retained_masks=816,rank_incoming_outgoing_u32=308,
  metadata_bytes=exact,metadata_aligned4=aligned,delta_from_old968=exact-968,delta_aligned4_from_old968=aligned-968)
def groups(local,far,prefix,y):
 """Independent set positions and compact ranks, not a run constructor."""
 out=[];own=np.flatnonzero(local[y]);out.append(np.c_[own,np.arange(len(own))+prefix[y]])
 for sy in (y,25):
  ids=np.flatnonzero(far[sy]);out.append(np.c_[ids,np.arange(len(ids))])
 for is_local in (True,False):
  for sy in range(25):
   if sy==y:out.append(np.empty((0,2),dtype='i8'));continue
   source=np.flatnonzero(local[sy]|far[sy]);selected=np.flatnonzero((local if is_local else far)[sy,source])
   out.append(np.c_[selected,np.arange(len(selected))+(prefix[sy] if is_local else 0)])
 return out
def program_check(program,offsets,wanted):
 need(program.dtype==np.dtype('<u2') and program.ndim==2 and program.shape[1]==3,'Six-byte saved descriptor triples')
 need(offsets.dtype==np.dtype('<u2') and offsets.shape==(54,) and offsets[0]==0 and offsets[-1]==len(program)
  and np.all(np.diff(offsets.astype('i8'))>=0) and len(wanted)==53,'All53 saved group boundaries')
 for g,want in enumerate(wanted):
  runs=program[int(offsets[g]):int(offsets[g+1])].astype('i8');parts=[]
  for a,b,n in runs:
   need(1<=n<=120 and a+n<=65536 and b+n<=65536,'Descriptor count/index overflow')
   parts.append(np.c_[a+np.arange(n),b+np.arange(n)])
  got=np.concatenate(parts) if parts else np.empty((0,2),dtype='i8')
  need(np.array_equal(got,want),'All source/destination pairs exactly match group '+str(g))
  if len(runs)>1:need(not np.any((runs[:-1,0]+runs[:-1,2]==runs[1:,0])&(runs[:-1,1]+runs[:-1,2]==runs[1:,1])),'Maximal doubly-contiguous saved runs')
def union_check(local,far,rx,tx,width=40):
 owners,height,lanes=local.shape;need(owners==width*height and far.shape==(owners,height+1,lanes),'Complete grid masks')
 need(rx.shape==(owners,height-1) and tx.shape==(owners,height+1),'Complete packet counts')
 for x in range(width):
  column=local[np.arange(x,owners,width)]
  for y in range(height):
   owner=y*width+x
   for sy in range(height):
    beyond=column[y+1:,sy] if sy<=y else column[:y,sy]
    expected=np.any(beyond,axis=0) if len(beyond) else np.zeros(lanes,dtype=bool)
    need(np.array_equal(far[owner,sy],expected) and int(tx[owner,sy])==int(expected.sum()),'Every downstream union/count')
    if sy!=y:need(int(rx[owner,sy if sy<y else sy-1])==int(np.count_nonzero(local[owner,sy]|expected)),'Every incoming union/count')
   north=np.any(column[:y,y],axis=0) if y else np.zeros(lanes,dtype=bool)
   need(np.array_equal(far[owner,height],north) and int(tx[owner,height])==int(north.sum()),'Own-source opposite direction')
def csr_check(h,p,inv,saved):
 n=h.shape[0];need(p.dtype==inv.dtype==np.dtype('i8') and p.shape==inv.shape==(n,) and np.array_equal(np.sort(p),np.arange(n)) and np.array_equal(inv[p],np.arange(n)),'Complete inverse permutation')
 mapped=h[p,:][:,p].tocsr();mapped.sort_indices();back=mapped[inv,:][:,inv].tocsr();back.sort_indices()
 for name in ('indptr','indices'):need(np.array_equal(getattr(h,name),getattr(back,name)),'Every coordinate round-trip')
 need(np.array_equal(h.data.view('u4'),back.data.view('u4')),'Every coefficient bit round-trip')
 for name in ('data','indices','indptr'):
  a=getattr(mapped,name);need(saved[name]==dict(dtype=str(a.dtype),shape=list(a.shape),sha256=ahash(a)),'Complete mapped CSR identity')
 return mapped
def initializers(mapped,cap,demand,global_rows,compact_rows):
 owners=mapped.shape[0]//3;need(len(global_rows)==len(compact_rows)==owners,'Complete initializer denominator')
 for owner,(g,c) in enumerate(zip(global_rows,compact_rows)):
  lo,hi=map(int,(mapped.indptr[3*owner],mapped.indptr[3*owner+3]));ids=mapped.indices[lo:hi];nnz=hi-lo
  need(g['owner']==c['owner']==owner and g['nnz']==c['nnz']==nnz and nnz<=cap,'Exact initializer owner/CAP')
  rank=np.cumsum(demand[owner],dtype='i4')-1;slots=rank[ids];inverse=np.flatnonzero(demand[owner])
  need(np.all(slots>=0) and np.array_equal(inverse[slots],ids),'Every compact address recovers the global term index')
  values=np.zeros(cap,dtype='<f4');glob=np.zeros(cap,dtype='<u2');compact=np.zeros(cap,dtype='<u2')
  values[:nnz]=mapped.data[lo:hi];glob[:nnz]=ids;compact[:nnz]=slots;ptr=(mapped.indptr[3*owner:3*owner+4]-lo).astype('<u4')
  need(g['csr_values']==c['csr_values']==ahash(values) and g['csr_rowptr']==c['csr_rowptr']==ahash(ptr),'Padded coefficient and row-pointer bits/term order')
  need(g['csr_columns']==ahash(glob) and c['csr_columns']==ahash(compact) and c['compact_slots']==len(inverse),'Padded global and compact column identities')
def census_check(c,q,rx,cap):
 for key,value in dict(payload_words=q['payload'],header_words=q['headers'],total_link_words=q['total'],exact_allgather_words=q['allgather'],link_word_reduction=q['reduction'],horizontal_messages=39000,vertical_messages=q['headers'],all_possible_vertical_messages=24000,empty_vertical_messages=24000-q['headers']).items():need(c[key]==value,'Exact structural count '+key)
 nonzero=rx[rx>0].astype('f8');mean=float(np.mean(nonzero/120)) if len(nonzero) else 0.0
 need(np.isclose(c['union_nonempty_mean'],mean,rtol=0,atol=1e-14) and np.isclose(c['union_all_possible_mean'],q['vertical']/(24000*120),rtol=0,atol=1e-14) and c['full_source_row_packets']==int(np.count_nonzero(rx==120)),'Union statistics')
 for key,value in dict(max_bitset_exchange_bytes=int(q['exchange'].max()),max_action_exchange_bytes=int(q['action'].max()),proxy_plus4096_max=int(q['proxy'].max())+4096,proxy_plus4096_exceeds48128=int((q['proxy']+4096>48128).sum()),compact_slots_min=int(q['slots'].min()),compact_slots_median=float(np.median(q['slots'])),compact_slots_max=int(q['slots'].max())).items():need(c[key]==value,'Memory/slot extrema '+key)
 need(len(c['per_PE'])==1000,'All owner memory rows')
 for i,row in enumerate(c['per_PE']):need(row==dict(owner=i,compact_slots=int(q['slots'][i]),action_table_exchange_bytes=int(q['action'][i]),bitset_exchange_bytes=int(q['exchange'][i]),uniform_CSR_bytes=6*cap+16,static_proxy=int(q['proxy'][i]),static_proxy_plus4096=int(q['proxy'][i])+4096),'Every owner proxy')
 need(c['stages']==63 and c['global_barriers']==0 and c['compiled_fit'] is False and c['RHS2_fullsolver_fit'] is False,'Structural scope only')
def proxy_check(saved,q,counts,rhs):
 old=q['proxy']+4096;per=old+np.array([meta(int(n))['delta_aligned4_from_old968'] for n in counts]);uniform=old+meta(int(max(counts)))['delta_aligned4_from_old968']
 want=dict(rhs=rhs,per_owner_sized_max=int(per.max()),per_owner_sized_above48128=int((per>48128).sum()),mapping_uniform_max=int(uniform.max()),mapping_uniform_above48128=int((uniform>48128).sum()),per_owner_uniform_proxy=uniform.tolist(),compiled_fit=False,RHS1_proxy_is_not_MAX_RHS2_fit=True)
 need(saved==want,'Complete descriptor metadata and all-owner uniform proxy');return want
def audit(output):
 rd=Reader();output=Path(output);need(not output.exists(),'Exclusive saved audit output')
 plan=rd.js(HERE/'plan.json',PLAN);result=rd.js(HERE/'result-v1/result.json',RESULT)
 need(plan['schema']=='frozen-997-mappings-frame1016-structure-v1' and plan['names']==list(NAMES) and plan['frame']==1016 and plan['mapping_frame']==997 and plan['n']==3000 and plan['nnz']==1259746,'Exact prospective scope')
 need(plan['policy']==dict(minimum_link_word_reduction_both_widths=.25,static_proxy_ceiling=48128,unknown_code_reserve=4096,descriptor_metadata='aligned4(6D+1232)',old_bitset_metadata=968,capacity='per-mapping uniform maximum'),'Unchanged screen policy')
 for name,pin in plan['local_files'].items():rd.read(HERE/name,pin)
 rd.read(HERE/'tests-v2/result.json',plan['test_capture'])
 capture=rd.js(HERE/'capture-v1/result.json');need(capture['passed'] is True and capture['known_terminated'] is True and capture['returncode']==0 and capture['failure'] is None and capture['limit_seconds']==120,'One bounded producer completed')
 need(rd.js(HERE/'result-v1/intent.json')==dict(plan_sha256=PLAN,plan=plan),'Actual intent joins exact plan')
 need(result['status']=='PASS_FROZEN_MAPPING_FRAME1016_STRUCTURAL_CHECK_ONLY' and result['plan_sha256']==PLAN and result['frame']==1016 and result['mapping_frame']==997 and result['mapping_denominator']==2 and [m['name'] for m in result['mappings']]==list(NAMES) and result['active_mapping'] is None and 'error' not in result,'Closed completed two-map result')
 for key in ('compiled_fit','native_execution','performance_claimed','statistically_independent','old_acceptances_modified'):need(result[key] is False,'No expanded claim '+key)
 need(result['new_numerical_products']==result['new_solver_runs']==0,'No new science')
 inputs={name:rd.read(pin['path'],{k:pin[k] for k in ('bytes','sha256')}) for name,pin in plan['inputs'].items()}
 h=sparse.load_npz(io.BytesIO(inputs['H32']));h64=sparse.load_npz(io.BytesIO(inputs['H64']))
 need(h.dtype==np.dtype('f4') and h64.dtype==np.dtype('f8') and h.shape==h64.shape==(3000,3000) and h.nnz==1259746 and h.has_canonical_format and h.has_sorted_indices and np.isfinite(h.data).all() and (h-h.T).nnz==0,'Complete canonical represented system')
 need(np.array_equal(h.indptr,h64.indptr) and np.array_equal(h.indices,h64.indices) and np.array_equal(h.data.view('u4'),h64.data.astype('f4').view('u4')),'Source H64 pattern/exact FP32 coefficient cast')
 validation=json.loads(inputs['validation']);rep=json.loads(inputs['represented']);window=json.loads(inputs['window_validation'])
 need(validation['status']=='PASS_SOURCE_FRAME' and validation['timestep']==1016 and not validation['failed_gates'] and all(x is True for x in validation['gates'].values()),'Source frame qualified')
 need(window['status']=='PASS_TWENTY_TEMPORAL_SOURCE_FRAMES' and next(x for x in window['frames'] if x['timestep']==1016)['validation_sha256']==ident(inputs['validation'])['sha256'],'Temporal window/source join')
 need(rep['status']=='PASS_REPRESENTED_H32_REFERENCE' and rep['timestep']==1016 and not rep['failed_gates'] and rep['source_validation_sha256']==ident(inputs['validation'])['sha256'] and rep['source_outputs']==validation['outputs'],'Represented preparation join')
 for name,key in (('H64','source_hessian_csr.npz'),('geometry','source_vectors.npz')):need(validation['outputs'][key]==ident(inputs[name]),'Exact source payload')
 need(rep['outputs']['solver-only/h32_csr.npz']==ident(inputs['H32']),'Exact prepared H32')
 geo,geo997=arrays(inputs['geometry']),arrays(inputs['geometry997'])
 for key in ('atom_ids','atom_types','cell','box_origin','periodic'):need(np.array_equal(geo[key],geo997[key]),'Same original atom identity/box')
 need(np.array_equal(geo['atom_ids'],np.arange(1,3001)) and np.all(geo['periodic']==1) and np.isfinite(geo['raw_atom_values'][:,3:6]).all(),'Complete original ordering/periodicity')
 old=json.loads(inputs['mapping_result']);prior=json.loads(inputs['descriptor_result'])
 need(json.loads(inputs['mapping_audit'])['status']=='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT' and json.loads(inputs['descriptor_audit'])['status']=='PASS_INDEPENDENT_SAVED_2000_OWNER_DESCRIPTOR_AUDIT','Retained independently audited mappings/programs')
 receipt=json.loads(inputs['memory_receipt']);need(receipt['files']['memory.json']==ident(inputs['memory']),'Actual linked-memory receipt join')
 memory=json.loads(inputs['memory']);compute=[r for r in memory['images'] if Path(r['file']).parent.as_posix()=='bin'];need(len(compute)==memory['stored_compute_images']==1000,'All compute images only')
 ends=[max(s['address']+s['bytes'] for s in r['allocated_low_sections']) for r in compute];texts=[sum(s['bytes'] for s in r['allocated_low_sections'] if s['name']=='.text') for r in compute];tasks=[sum(s['bytes'] for s in r['allocated_low_sections'] if s['name']=='.task_table') for r in compute]
 base=max(ends)-12000-(6*1310+16);expectedbase=dict(conservative_other_allocation=base,old_CAP=1310,old_CSR_payload=6*1310+16,old_global_vector=12000,max_current_low_end=max(ends),text_min=min(texts),text_max=max(texts),task_bytes_max=max(tasks))
 need(expectedbase==result['conditional_linked_base']==old['linked_memory_reference'],'Exact conditional linked-code/base subtraction')
 co=counter(rd,plan['inputs']['counter']['path']);reports=[]
 for index,saved in enumerate(result['mappings']):
  rd.guard();name=saved['name'];folder=HERE/'result-v1'/name
  need(rd.js(folder/'intent.json')==dict(name=name,index=index,denominator=2,plan_sha256=PLAN) and rd.js(folder/'result.json')==saved,'Exact per-mapping intent/result')
  files=saved['output_files'];need(set(files)=={'tables-and-programs.npz','global-csr-identities.json','compact-csr-identities.json'},'Closed case files')
  z=arrays(rd.read(folder/'tables-and-programs.npz',files['tables-and-programs.npz']))
  need(set(z)=={'permutation_new_to_old','permutation_old_to_new','local_masks','farther_masks','local_rank_prefix','incoming_counts','outgoing_counts','descriptors','offsets','owner_descriptor_base'},'Closed full table/program archive')
  oldcase=next(x for x in old['cases'] if x['name']==name);oldtables=arrays(inputs[name]);need(ident(inputs[name])==oldcase['tables'],'Original fixed mapping archive')
  p,inv=z['permutation_new_to_old'],z['permutation_old_to_new']
  for key,a in (('permutation_new_to_old',p),('permutation_old_to_new',inv)):
   need(np.array_equal(a,oldtables[key]) and dict(dtype=str(a.dtype),shape=list(a.shape),sha256=ahash(a))==oldcase['array_identities'][key],'Frozen997 mapping words unchanged')
  need(saved['permutation_sha256']==oldcase['permutation_sha256']==ahash(p),'Frozen forward permutation pin')
  mapped=csr_check(h,p,inv,saved['canonical_CSR']);counts=np.diff(mapped.indptr[::3]);cap=int(counts.max());need(saved['CAP']==cap and saved['nnz']==h.nnz,'New1016 CAP/nnz')
  demand=np.zeros((1000,3000),dtype=bool)
  for owner in range(1000):demand[owner,mapped.indices[mapped.indptr[3*owner]:mapped.indptr[3*owner+3]]]=True
  local=co.decoded_masks(z['local_masks'],120);far=co.decoded_masks(z['farther_masks'],120);rank=z['local_rank_prefix'];rx=z['incoming_counts'];tx=z['outgoing_counts']
  need(local.shape==(1000,25,120) and far.shape==(1000,26,120) and np.array_equal(local,demand.reshape(1000,25,120)),'All actual local-demand mask bits')
  need(rank.dtype==rx.dtype==tx.dtype==np.dtype('<u2') and rank.shape==(1000,26) and np.array_equal(rank[:,0],np.zeros(1000)) and np.array_equal(rank[:,1:],np.cumsum(local.sum(axis=2),axis=1)),'All compact rank prefixes')
  union_check(local,far,rx,tx)
  globalrows=rd.js(folder/'global-csr-identities.json',files['global-csr-identities.json']);compactrows=rd.js(folder/'compact-csr-identities.json',files['compact-csr-identities.json']);initializers(mapped,cap,demand,globalrows,compactrows)
  need(saved['coefficient_coordinate_roundtrip'] is True and saved['within_mapping_term_order_preserved'] is True,'Term-order claim scope')
  need(saved['compact_column_proof']==dict(compact_column_entries_checked=h.nnz,CSR_column_storage='u16 compact slot, not global column',column_payload_bytes_unchanged=True,extra_runtime_global_ID_table=False,rank_lookup_per_nonzero=False,future_compiled_initializer_proof_required=True),'Complete compact proof fields')
  incoming=local|far[:,:25];incoming[np.arange(1000),np.arange(1000)//40]=False
  need(saved['transcode']==dict(all_action_entries_checked=int(rx.sum()),transit_entries_checked=int(np.sum(incoming & ~local)),bytes_per_PE=968,membership_position_bound_per_PE=3240,all_transcoded_bits_equal=True,popcount_or_ctz_required=False,superlinear_rank_search=False),'Transcode entry counts')
  d=z['descriptors'];off=z['offsets'];bases=z['owner_descriptor_base']
  need(d.dtype==np.dtype('<u2') and off.dtype==np.dtype('<u2') and off.shape==(1000,54) and bases.dtype==np.dtype('<u4') and bases.shape==(1001,) and bases[0]==0 and bases[-1]==len(d) and np.all(np.diff(bases.astype('i8'))>=0),'All saved descriptor owners')
  need(len(saved['owners'])==1000,'Complete metadata owner census');ds=[]
  for owner,row in enumerate(saved['owners']):
   rd.guard();piece=d[int(bases[owner]):int(bases[owner+1])];program_check(piece,off[owner],groups(local[owner],far[owner],rank[owner],owner//40));number=len(piece);ds.append(number)
   need(row==dict(owner=owner,compact_slots=int(rank[owner,-1]),**meta(number)),'Exact every-owner complete metadata')
  need(saved['descriptor_count']==stats(ds) and saved['uniform_descriptor_capacity']==max(ds) and saved['uniform_metadata']==meta(max(ds)),'Whole-mapping uniform descriptor capacity')
  need(len(saved['censuses'])==len(saved['directed_links'])==len(saved['descriptor_proxy'])==2,'Both widths accounted');reported=[]
  for j,rhs in enumerate((1,2)):
   q=co.scalar_counts(local,far,rx,tx,cap,rhs,base);c=saved['censuses'][j];need(c['rhs']==rhs,'Fixed RHS order');census_check(c,q,rx,cap)
   links=co.link_loads(rx,40,25,3,rhs);need(links==saved['directed_links'][j] and links['sum_directed_link_words']==q['total'],'Every directed-link summary/max')
   proxy=proxy_check(saved['descriptor_proxy'][j],q,ds,rhs);reported.append(dict(rhs=rhs,total_link_words=q['total'],link_word_reduction=q['reduction'],maximum_directed_link_words=links['maximum_directed_link_words'],uniform_proxy_max=proxy['mapping_uniform_max'],owners_above48128=proxy['mapping_uniform_above48128']))
  priorcase=next(x for x in prior['mappings'] if x['name']==name);need(saved['previous997']==dict(CAP=oldcase['CAP'],descriptor_count=priorcase['descriptor_count'],proxy=priorcase['prior_proxy_updated_metadata_only']),'Exact old997 comparison rows')
  admitted=all(x['link_word_reduction']>=.25 for x in reported) and reported[0]['owners_above48128']==0
  need(saved['passes_same_conditional_one_RHS_structural_gate'] is admitted,'Unchanged prospective eligibility rule')
  reports.append(dict(name=name,CAP=cap,coefficient_terms_checked=h.nnz,owners_checked=1000,descriptor_groups_checked=53000,descriptor_counts=stats(ds),censuses=reported,conditional_one_RHS_structural_gate=admitted))
 rd.finish();answer=dict(status='PASS_INDEPENDENT_SAVED_FRAME1016_STRUCTURAL_AUDIT',plan_sha256=PLAN,result_sha256=RESULT,mappings=reports,input_files=rd.files,source=ident(Path(__file__).read_bytes()),production_mapping_constructions=0,encoder_calls=0,new_numerical_products=0,new_solver_runs=0,compiled_fit=False,native_execution=False,native_liveness_proven=False,performance_claimed=False,statistically_independent=False,old_metadata_reuse_qualified=False)
 with output.open('x',encoding='utf8') as f:json.dump(answer,f,indent=2,allow_nan=False)
 print(json.dumps(dict(status=answer['status'],mappings=reports),indent=2));return answer
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);audit(a.parse_args().output)
