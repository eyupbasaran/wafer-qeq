"""All20-frame union communication metadata with per-frame actual CSR capacity."""
import os
for _k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[_k]='1'
import argparse,io,json,time,types
import numpy as np
from scipy import sparse
import prepare as p
def helpers():
 oldp=p.parent();path=p.PRIOR/'run.py';raw=p.read(path);p.need(p.ident(raw)['sha256']==p.RUN_SHA,'Pinned source/counter helpers')
 text=raw.decode();p.need(text.count('import prepare as p')==1,'Exact import adaptation');text=text.replace('import prepare as p','p=_oldp')
 old=types.ModuleType('union_prior_helpers');old.__file__=str(path);old._oldp=oldp;exec(compile(text,str(path),'exec'),old.__dict__)
 return old
def bytes_for(record):
 raw=p.read(record['path']);p.need(p.ident(raw)=={k:record[k] for k in ('bytes','sha256')},'Exact frozen bytes');return raw
def demand(h,owners):
 n=h.shape[0];p.need(n==owners*3,'Three rows/owner');out=np.zeros((owners,n),dtype=bool)
 for i in range(owners):out[i,h.indices[h.indptr[3*i]:h.indptr[3*i+3]]]=True
 return out
def union_update(union,h):
 d=demand(h,len(union));p.need(union.shape==d.shape,'Fixed union shape');union|=d
 return int(np.diff(h.indptr[::3]).max())
def compact_coverage(h,columns,capacity):
 """No coefficient arithmetic: recover every global column in unchanged CSR order."""
 slots=np.empty(h.nnz,dtype='<u2');unused=[]
 for owner,cols in enumerate(columns):
  lo,hi=map(int,(h.indptr[3*owner],h.indptr[3*owner+3]));p.need(hi-lo<=capacity,'Actual frame three-row CAP')
  wanted=h.indices[lo:hi];indices=np.searchsorted(cols,wanted)
  p.need(np.all(indices<len(cols)),'Union has every current column');p.need(np.array_equal(cols[indices],wanted),'All compact addresses invert to exact global columns')
  p.need(np.all(indices<65536),'u16 compact slots');slots[lo:hi]=indices.astype('<u2')
  unused.append(len(cols)-len(np.unique(wanted)))
 return dict(nnz=h.nnz,coefficient_bits=p.ident(h.data.tobytes()),row_pointer_bits=p.ident(h.indptr.tobytes()),
  global_columns=p.ident(h.indices.tobytes()),compact_columns=p.ident(slots.tobytes()),all_compact_addresses_covered=True,
  coefficient_and_term_order_unchanged=True,actual_max_three_row_nnz=int(np.diff(h.indptr[::3]).max()),
  unused_union_compact_slots_per_owner=unused,unused_union_compact_slots_total=sum(unused),
  unused_slots_are_not_an_extra_network_word_count=True)
def run(sha):
 start=time.monotonic();raw=p.read(p.HERE/'plan.json');p.need(p.ident(raw)['sha256']==sha,'Explicit plan SHA');plan=json.loads(raw)
 p.need({k:v for k,v in plan.items() if k!='test_capture'}==p.prospective(),'All20 fixed inputs/source frozen');bytes_for(plan['test_capture'])
 out=p.HERE/'result-v1';p.need(not out.exists(),'Exclusive output');out.mkdir();p.write(out/'intent.json',dict(plan_sha256=sha,plan=plan))
 r=dict(status='FAIL_ALL20_UNION_STRUCTURAL_CHECK',plan_sha256=sha,frame_denominator=20,mapping_denominator=2,frames=[],mappings=[],
  native_execution=False,compiled_fit=False,performance_claimed=False,static_validation_amortization_measured=False,
  CSR_updates_per_frame_still_required=True,data_dependent_finite_checks_amortized=False,compiled_CAP_mechanism_proven=False,new_numerical_products=0,new_solver_runs=0)
 def guard():p.need(time.monotonic()-start<110,'Fixed110s cooperative bound')
 try:
  old=helpers();s=old.module('screen');counter=old.module('counter');md=old.module('metadata');enc=old.module('encoder');route=old.module('schedule')
  original=json.loads(bytes_for(plan['inputs']['mapping_result']));audit=json.loads(bytes_for(plan['inputs']['mapping_audit']))
  p.need(audit['status']=='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT','Actual complete mapping audit')
  mapping={};unions={};caps={};frame_ids={name:[] for name in p.NAMES};geo0=None
  for name in p.NAMES:
   saved=next(x for x in original['cases'] if x['name']==name);raw=bytes_for(plan['inputs'][name]);p.need(p.ident(raw)==saved['tables'],'Frozen mapping archive')
   mapping[name]=old.frozen_mapping(old.arrays(raw),saved);unions[name]=np.zeros((1000,3000),dtype=bool);caps[name]=0
  # First pass: exact source cast + both coordinate roundtrips; union only demand.
  for f in plan['frames']:
   guard();r['active_frame']=f['frame'];h=sparse.load_npz(io.BytesIO(bytes_for(f['H32'])));h64=sparse.load_npz(io.BytesIO(bytes_for(f['H64'])))
   old.represented(h,h64);p.need(h.shape==(3000,3000) and h.nnz==f['nnz'],'Actual complete frame matrix')
   geo=old.arrays(bytes_for(f['geometry']));p.need(np.array_equal(geo['atom_ids'],np.arange(1,3001)),'Complete ordered atom IDs')
   if geo0 is None:geo0={k:geo[k].copy() for k in ('atom_ids','atom_types','cell','box_origin','periodic')}
   for k,v in geo0.items():p.need(np.array_equal(geo[k],v),'All20 stable identities/box '+k)
   p.need(np.all(geo['periodic']==1) and np.isfinite(geo['raw_atom_values'][:,3:6]).all(),'Periodic finite geometry')
   per={}
   for name in p.NAMES:
    mapped,inverse=s.permute(h,mapping[name][0]);p.need(np.array_equal(inverse,mapping[name][1]),'Exact saved inverse')
    cap=union_update(unions[name],mapped);caps[name]=max(caps[name],cap);ident=s.csr_id(mapped);frame_ids[name].append(ident)
    per[name]=dict(actual_max_three_row_nnz=cap,mapped_CSR=ident)
   r['frames'].append(dict(frame=f['frame'],nnz=h.nnz,mappings=per,source_cast_exact=True));guard()
  memory=json.loads(bytes_for(plan['inputs']['memory']));receipt=json.loads(bytes_for(plan['inputs']['memory_receipt']))
  p.need(receipt['files']['memory.json']==p.ident(bytes_for(plan['inputs']['memory'])),'Linked memory receipt')
  base=s.memory_base(memory);p.need(base==original['linked_memory_reference'],'Unchanged conditional memory definition')
  for name in p.NAMES:
   guard();r['active_mapping']=name;folder=out/name;folder.mkdir();p.write(folder/'intent.json',dict(name=name,frames=list(p.FRAMES),plan_sha256=sha))
   union=unions[name];sched=route.Schedule(union,40,25);tables,transcode=s.bitsets(sched);p.need(transcode['bytes_per_PE']==968,'Same bitset ABI')
   columns=[np.flatnonzero(row).astype('<u2') for row in union];coverage=[]
   # Second pass: prove every frame's CSR addresses fit this ONE static union.
   for i,f in enumerate(plan['frames']):
    guard();h=sparse.load_npz(io.BytesIO(bytes_for(f['H32'])));mapped,inverse=s.permute(h,mapping[name][0])
    p.need(s.csr_id(mapped)==frame_ids[name][i] and np.array_equal(inverse,mapping[name][1]),'Mapped bytes stable across coverage pass')
    proof=compact_coverage(mapped,columns,caps[name]);coverage.append(dict(frame=f['frame'],**proof))
   rows=[];programs=[];offsets=[];bases=[0]
   for owner in range(1000):
    guard();q=enc.encode(tables['local_masks'][owner],tables['farther_masks'][owner],tables['local_rank_prefix'][owner],owner);meta=md.metadata(len(q['descriptors']))
    p.need(enc.memory(q,len(columns[owner]))['metadata_native_u32_with_masks']==meta['metadata_bytes'],'All descriptor metadata included')
    rows.append(dict(owner=owner,compact_slots=len(columns[owner]),group_descriptor_counts=np.diff(q['offsets'].astype('i4')).tolist(),**meta));programs.append(q['descriptors']);offsets.append(q['offsets']);bases.append(bases[-1]+len(q['descriptors']))
   counts=[];links=[];proxies=[]
   for rhs in (1,2):
    c=s.census(sched,968,caps[name],base,rhs);z=counter.scalar_counts(union.reshape(1000,25,120),counter.decoded_masks(tables['farther_masks'],120),tables['incoming_counts'],tables['outgoing_counts'],caps[name],rhs,base['conservative_other_allocation'])
    p.need(c['total_link_words']==z['total'] and c['payload_words']==z['payload'] and c['header_words']==z['headers'],'Independent union traffic counters')
    p.need(np.array_equal(np.array([a['static_proxy_plus4096'] for a in c['per_PE']]),z['proxy']+4096),'Every owner memory proxy')
    link=counter.link_loads(tables['incoming_counts'],40,25,3,rhs);p.need(link['sum_directed_link_words']==c['total_link_words'],'Every physical link accounted')
    counts.append(c);links.append(link);proxies.append(old.adjusted_proxy(c,rows,md.metadata))
   with (folder/'union-tables-and-programs.npz').open('xb') as f:np.savez_compressed(f,permutation_new_to_old=mapping[name][0],permutation_old_to_new=mapping[name][1],demand_bits_little=np.packbits(union,axis=1,bitorder='little'),**tables,descriptors=np.concatenate(programs),offsets=np.stack(offsets),owner_descriptor_base=np.array(bases,dtype='<u4'))
   row=dict(name=name,frames=list(p.FRAMES),actual_CSR_CAP_over_all_frames=caps[name],union_CSR_constructed=False,
    union_demand_entries=int(union.sum()),all_frame_coverage=coverage,owners=rows,descriptor_count=md.summary([a['descriptors'] for a in rows]),
    uniform_metadata=md.metadata(max(a['descriptors'] for a in rows)),transcode=transcode,censuses=counts,directed_links=links,descriptor_proxy=proxies,
    conditional_one_RHS_structural_gate=all(c['link_word_reduction']>=.25 for c in counts) and proxies[0]['mapping_uniform_above48128']==0,
    archive=p.ident(p.read(folder/'union-tables-and-programs.npz')))
   p.write(folder/'result.json',row);r['mappings'].append(row)
  guard();p.need(p.prospective()=={k:v for k,v in plan.items() if k!='test_capture'} and p.ident(p.read(p.HERE/'plan.json'))['sha256']==sha,'All20 inputs/source/plan unchanged')
  guard();r.update(status='PASS_ALL20_UNION_STRUCTURE_ONLY',active_frame=None,active_mapping=None,conditional_linked_base=base)
 except Exception as exc:r['error']=repr(exc)
 r['wall_seconds']=time.monotonic()-start;p.write(out/'result.json',r);print(json.dumps({k:r[k] for k in ('status','wall_seconds','frame_denominator','mapping_denominator')}));return r
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--plan-sha256',required=True);v=a.parse_args();raise SystemExit(0 if run(v.plan_sha256)['status'].startswith('PASS_') else 2)
