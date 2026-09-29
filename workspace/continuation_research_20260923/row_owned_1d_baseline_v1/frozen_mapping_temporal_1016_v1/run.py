"""Fixed temporal structure/descriptor census; no solver or geometry remapping."""
import os
for _k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[_k]='1'
import argparse,io,json,time,types
import numpy as np
from scipy import sparse
import prepare as p
def module(name):
 path,sha=p.PINS[name];raw=p.read(path);p.need(p.ident(raw)['sha256']==sha,'Pinned helper '+name)
 m=types.ModuleType('temporal_'+name);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def arrays(raw):
 with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}
def represented(h,h64):
 p.need(h.dtype==np.dtype('f4') and h64.dtype==np.dtype('f8') and h.shape==h64.shape and h.has_canonical_format and h.has_sorted_indices,'Canonical represented CSR')
 p.need(np.isfinite(h.data).all() and np.array_equal(h.indptr,h64.indptr) and np.array_equal(h.indices,h64.indices)
   and np.array_equal(h.data.view('u4'),h64.data.astype('f4').view('u4')),'Exact source pattern and cast bits')
 p.need((h-h.T).nnz==0,'Symmetric represented matrix')
def frozen_mapping(z,row):
 a=z['permutation_new_to_old'];inv=z['permutation_old_to_new'];n=len(a)
 p.need(a.dtype==inv.dtype==np.dtype('i8') and a.shape==inv.shape==(n,) and np.array_equal(np.sort(a),np.arange(n)) and np.array_equal(inv[a],np.arange(n)),'Frozen inverse bijection')
 for name,v in [('permutation_new_to_old',a),('permutation_old_to_new',inv)]:
  pin=row['array_identities'][name];p.need(dict(dtype=str(v.dtype),shape=list(v.shape),sha256=p.ident(v.tobytes())['sha256'])==pin,'Frozen exact mapping array')
 return a,inv
def adjusted_proxy(census,rows,metadata):
 maximum=max(r['descriptors'] for r in rows);delta=metadata(maximum)['delta_aligned4_from_old968']
 old=np.array([r['static_proxy_plus4096'] for r in census['per_PE']],dtype='i8')
 owner=old+np.array([r['delta_aligned4_from_old968'] for r in rows],dtype='i8');uniform=old+delta
 return dict(rhs=census['rhs'],per_owner_sized_max=int(owner.max()),per_owner_sized_above48128=int((owner>48128).sum()),
  mapping_uniform_max=int(uniform.max()),mapping_uniform_above48128=int((uniform>48128).sum()),
  per_owner_uniform_proxy=uniform.tolist(),compiled_fit=False,RHS1_proxy_is_not_MAX_RHS2_fit=True)
def run(sha):
 raw=p.read(p.HERE/'plan.json');p.need(p.ident(raw)['sha256']==sha,'Explicit prospective plan SHA');plan=json.loads(raw)
 current=p.prospective();p.need({k:v for k,v in plan.items() if k!='test_capture'}==current,'Frozen complete source/input plan')
 p.need(plan['test_capture']==p.ident(p.read(p.HERE/'tests-v2/result.json')),'Same test capture')
 out=p.HERE/'result-v1';p.need(not out.exists(),'Exclusive operation');out.mkdir();p.write(out/'intent.json',dict(plan_sha256=sha,plan=plan))
 started=time.monotonic();result=dict(status='FAIL_FROZEN_MAPPING_TEMPORAL_CHECK',plan_sha256=sha,frame=1016,mapping_frame=997,
  mapping_denominator=2,mappings=[],performance_claimed=False,compiled_fit=False,native_execution=False,new_numerical_products=0,new_solver_runs=0,
  statistically_independent=False,old_acceptances_modified=False)
 def guard():p.need(time.monotonic()-started<110,'Fixed cooperative110s deadline')
 try:
  data={n:p.read(v['path']) for n,v in plan['inputs'].items()}
  h=sparse.load_npz(io.BytesIO(data['H32']));h64=sparse.load_npz(io.BytesIO(data['H64']));represented(h,h64)
  p.need(h.shape==(3000,3000) and h.nnz==1259746,'Exact chosen complete frame')
  v=json.loads(data['validation']);rep=json.loads(data['represented']);window=json.loads(data['window_validation'])
  p.need(v['status']=='PASS_SOURCE_FRAME' and v['timestep']==1016 and v['failed_gates']==[] and all(v['gates'].values()),'Complete source frame validation')
  p.need(window['status']=='PASS_TWENTY_TEMPORAL_SOURCE_FRAMES' and next(x for x in window['frames'] if x['timestep']==1016)['validation_sha256']==p.PINS['validation'][1],'Complete temporal window join')
  p.need(rep['status']=='PASS_REPRESENTED_H32_REFERENCE' and rep['timestep']==1016 and rep['failed_gates']==[]
    and rep['source_validation_sha256']==p.PINS['validation'][1] and rep['source_outputs']==v['outputs'],'Represented/source validation join')
  for name,key in [('H64','source_hessian_csr.npz'),('geometry','source_vectors.npz')]:p.need(p.ident(data[name])==v['outputs'][key],'Exact source output '+name)
  p.need(p.ident(data['H32'])==rep['outputs']['solver-only/h32_csr.npz'],'Exact existing H32 output')
  geo=arrays(data['geometry']);oldgeo=arrays(data['geometry997'])
  for key in ('atom_ids','atom_types','cell','box_origin','periodic'):p.need(np.array_equal(geo[key],oldgeo[key]),'Stable identity/box '+key)
  p.need(np.array_equal(geo['atom_ids'],np.arange(1,3001)) and np.all(geo['periodic']==1),'Complete unchanged atom identity')
  p.need(geo['raw_atom_values'].shape[0]==3000 and geo['raw_atom_values'].shape[1]>=6
    and np.isfinite(geo['raw_atom_values'][:,3:6]).all(),'Complete finite source geometry; not remapped')
  old=json.loads(data['mapping_result']);audit=json.loads(data['mapping_audit']);prior=json.loads(data['descriptor_result']);daudit=json.loads(data['descriptor_audit'])
  p.need(audit['status']=='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT' and prior['status']=='PASS_COMPLETE_2000_OWNER_DESCRIPTOR_METADATA_ONLY','Qualified retained structural results')
  p.need(daudit['status']=='PASS_INDEPENDENT_SAVED_2000_OWNER_DESCRIPTOR_AUDIT' and not daudit.get('error'),'Qualified retained descriptor census')
  s=module('screen');counter=module('counter');md=module('metadata');enc=module('encoder');schedule=module('schedule')
  memory=json.loads(data['memory']);receipt=json.loads(data['memory_receipt']);p.need(receipt['files']['memory.json']==p.ident(data['memory']),'Retained linked-memory provenance')
  base=s.memory_base(memory);p.need(base==old['linked_memory_reference'],'Same conditional memory base')
  for name in p.NAMES:
   guard();result['active_mapping']=name;folder=out/name;folder.mkdir();p.write(folder/'intent.json',dict(name=name,index=list(p.NAMES).index(name),denominator=2,plan_sha256=sha))
   oldcase=next(x for x in old['cases'] if x['name']==name);z=arrays(data[name]);p.need(p.ident(data[name])==oldcase['tables'],'Old complete table archive')
   perm,inv=frozen_mapping(z,oldcase);mapped,back=s.permute(h,perm);p.need(np.array_equal(back,inv),'Frozen inverse reused exactly')
   cap=int(np.diff(mapped.indptr[::3]).max());demand=np.zeros((1000,3000),dtype=bool)
   for owner in range(1000):demand[owner,mapped.indices[mapped.indptr[owner*3]:mapped.indptr[owner*3+3]]]=True
   route=schedule.Schedule(demand,40,25);tables,transcode=s.bitsets(route);p.need(transcode['bytes_per_PE']==968,'Unchanged bitset representation')
   globalids=s.initializers(mapped,cap);compactids,compactproof=s.compact_initializers(mapped,cap,tables,40,25)
   p.need(all(a['csr_values']==b['csr_values'] and a['csr_rowptr']==b['csr_rowptr'] for a,b in zip(globalids,compactids)),'Term order/coefficient bits unchanged by compact addresses')
   rows=[];programs=[];offsets=[];bases=[0]
   for owner in range(1000):
    guard();program=enc.encode(tables['local_masks'][owner],tables['farther_masks'][owner],tables['local_rank_prefix'][owner],owner)
    m=md.metadata(len(program['descriptors']));p.need(enc.memory(program,int(tables['local_rank_prefix'][owner,-1]))['metadata_native_u32_with_masks']==m['metadata_bytes'],'Complete descriptor storage equality')
    rows.append(dict(owner=owner,compact_slots=int(tables['local_rank_prefix'][owner,-1]),**m));programs.append(program['descriptors']);offsets.append(program['offsets']);bases.append(bases[-1]+len(program['descriptors']))
   censuses=[];links=[];proxies=[]
   for rhs in (1,2):
    guard();c=s.census(route,968,cap,base,rhs);check=counter.scalar_counts(demand.reshape(1000,25,120),counter.decoded_masks(tables['farther_masks'],120),tables['incoming_counts'],tables['outgoing_counts'],cap,rhs,base['conservative_other_allocation'])
    p.need(c['total_link_words']==check['total'] and c['payload_words']==check['payload'] and c['header_words']==check['headers'],'Independent traffic formula replay')
    p.need(np.array_equal(np.array([x['static_proxy_plus4096'] for x in c['per_PE']]),check['proxy']+4096),'Independent all-owner bitset proxy replay')
    link=counter.link_loads(tables['incoming_counts'],40,25,3,rhs);p.need(link['sum_directed_link_words']==c['total_link_words'],'All directed link totals')
    censuses.append(c);links.append(link);proxies.append(adjusted_proxy(c,rows,md.metadata))
   with (folder/'tables-and-programs.npz').open('xb') as f:np.savez_compressed(f,permutation_new_to_old=perm,permutation_old_to_new=inv,**tables,descriptors=np.concatenate(programs),offsets=np.stack(offsets),owner_descriptor_base=np.array(bases,dtype='<u4'))
   p.write(folder/'global-csr-identities.json',globalids);p.write(folder/'compact-csr-identities.json',compactids)
   priorcase=next(x for x in prior['mappings'] if x['name']==name);maximum=max(r['descriptors'] for r in rows)
   row=dict(name=name,permutation_sha256=oldcase['permutation_sha256'],canonical_CSR=s.csr_id(mapped),CAP=cap,nnz=mapped.nnz,
    coefficient_coordinate_roundtrip=True,within_mapping_term_order_preserved=True,transcode=transcode,compact_column_proof=compactproof,
    owners=rows,descriptor_count=md.summary([r['descriptors'] for r in rows]),uniform_descriptor_capacity=maximum,
    uniform_metadata=md.metadata(maximum),censuses=censuses,directed_links=links,descriptor_proxy=proxies,
    passes_same_conditional_one_RHS_structural_gate=all(c['link_word_reduction']>=.25 for c in censuses) and proxies[0]['mapping_uniform_above48128']==0,
    previous997=dict(CAP=oldcase['CAP'],descriptor_count=priorcase['descriptor_count'],proxy=priorcase['prior_proxy_updated_metadata_only']),
    output_files={n:p.ident(p.read(folder/n)) for n in ('tables-and-programs.npz','global-csr-identities.json','compact-csr-identities.json')})
   p.write(folder/'result.json',row);result['mappings'].append(row)
  guard();p.need(p.prospective()==current and p.ident(p.read(p.HERE/'plan.json'))['sha256']==sha,'All inputs/source/plan unchanged')
  result.update(status='PASS_FROZEN_MAPPING_FRAME1016_STRUCTURAL_CHECK_ONLY',conditional_linked_base=base,active_mapping=None)
 except Exception as exc:result['error']=repr(exc)
 result['wall_seconds']=time.monotonic()-started;p.write(out/'result.json',result)
 print(json.dumps({k:result[k] for k in ('status','wall_seconds','mapping_denominator')},indent=2));return result
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--plan-sha256',required=True);x=a.parse_args();raise SystemExit(0 if run(x.plan_sha256)['status'].startswith('PASS_') else 2)
