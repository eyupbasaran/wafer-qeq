"""Saved-only all20 union audit; no producer, encoder or route constructor imports."""
import os
for _k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[_k]='1'
import argparse,io,json,types
from pathlib import Path
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
PLAN='756f1123be31e07b1225620f8fa3af26db0271cbb158ee338edcbb297f32eca4'
RESULT='b4c1acc0d73042f00e6a62215dbd57008b0853faa306482a3b3e72e351fec4f9'
PARENT=HERE.parent/'frozen_mapping_temporal_1016_v1/audit_saved.py'
PARENT_SHA='272fea2a8553fb6aeae11ed60b44afe031f7930f24180b92f3c64810805bc86e'
FRAMES=tuple(range(997,1017));NAMES=('geometric_rcb','current_random')
FILES=('audit_saved.py','test_audit_saved.py','AUDIT_PROTOCOL.md')

def helper():
 import hashlib
 raw=PARENT.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Pinned independent saved1016 primitives')
 m=types.ModuleType('union_independent_primitives');m.__file__=str(PARENT)
 exec(compile(raw,str(PARENT),'exec'),m.__dict__);return m

a=helper();need=a.need

def record(rd,r):return rd.read(r['path'],{k:r[k] for k in ('bytes','sha256')})

def require_sequence(records,key,expected):
 need([r[key] for r in records]==list(expected),'Exact fixed complete denominator/order '+key)

def exact_union(saved,observed):
 need(saved.shape==observed.shape and np.array_equal(saved,observed),'Union equals all20 support exactly, not just a superset')

def demand(h):
 need(h.shape[0]==h.shape[1] and h.shape[0]%3==0,'Complete three-row owners')
 out=np.zeros((h.shape[0]//3,h.shape[1]),dtype=bool)
 for i in range(len(out)):out[i,h.indices[h.indptr[3*i]:h.indptr[3*i+3]]]=True
 return out

def source_frame(rd,f,represented_window,source_window):
 step=f['frame'];repraw=record(rd,f['represented']);valraw=record(rd,f['validation'])
 rep=json.loads(repraw);val=json.loads(valraw)
 rr=next(x for x in represented_window['frames'] if x['step']==step);sr=next(x for x in source_window['frames'] if x['timestep']==step)
 need(rr['result_sha256']==a.ident(repraw)['sha256'] and sr['validation_sha256']==a.ident(valraw)['sha256'],'Exact source and represented window joins')
 need(rep['status']=='PASS_REPRESENTED_H32_REFERENCE' and val['status']=='PASS_SOURCE_FRAME' and rep['timestep']==val['timestep']==step
  and not rep['failed_gates'] and not val['failed_gates'] and all(v is True for v in val['gates'].values()),'Qualified exact frame')
 need(rep['source_validation_sha256']==a.ident(valraw)['sha256'] and rep['source_outputs']==val['outputs'],'Full source/preparation join')
 raw32,raw64,rawgeo=(record(rd,f[n]) for n in ('H32','H64','geometry'))
 need(rep['outputs']['solver-only/h32_csr.npz']==a.ident(raw32) and val['outputs']['source_hessian_csr.npz']==a.ident(raw64)
  and val['outputs']['source_vectors.npz']==a.ident(rawgeo),'Exact validated matrix and geometry payloads')
 h=sparse.load_npz(io.BytesIO(raw32));h64=sparse.load_npz(io.BytesIO(raw64));geo=a.arrays(rawgeo)
 need(h.shape==h64.shape==(3000,3000) and h.nnz==f['nnz']==rep['geometry']['nnz'] and h.dtype==np.dtype('f4') and h64.dtype==np.dtype('f8')
  and h.has_canonical_format and h.has_sorted_indices and h64.has_canonical_format and np.isfinite(h.data).all() and np.isfinite(h64.data).all()
  and (h-h.T).nnz==0,'Complete finite canonical represented frame')
 need(np.array_equal(h.indptr,h64.indptr) and np.array_equal(h.indices,h64.indices) and np.array_equal(h.data.view('u4'),h64.data.astype('f4').view('u4')),'Every source-to-H32 coefficient and coordinate bit')
 need(np.array_equal(geo['atom_ids'],np.arange(1,3001)) and np.all(geo['periodic']==1) and np.isfinite(geo['raw_atom_values'][:,3:6]).all(),'Exact atom indexing/periodic finite geometry')
 return h,geo

def compact_check(h,union,cap,saved):
 """Independent cumsum ranks, not producer searchsorted; preserve all term bits."""
 need(union.shape==(h.shape[0]//3,h.shape[1]) and union.dtype==np.dtype(bool),'Full union shape')
 ranks=np.cumsum(union,axis=1,dtype='i4')-1;slots=np.empty(h.nnz,dtype='<u2');unused=[]
 for owner in range(len(union)):
  lo,hi=map(int,(h.indptr[3*owner],h.indptr[3*owner+3]));ids=h.indices[lo:hi]
  need(hi-lo<=cap and np.all(union[owner,ids]),'Actual per-frame CAP and complete union membership')
  inverse=np.flatnonzero(union[owner]);indices=ranks[owner,ids]
  need(np.all(indices>=0) and np.all(indices<65536) and np.array_equal(inverse[indices],ids),'Every term compact address inverses exactly')
  slots[lo:hi]=indices.astype('<u2');unused.append(len(inverse)-len(set(map(int,ids))))
 expected=dict(nnz=h.nnz,coefficient_bits=a.ident(h.data.tobytes()),row_pointer_bits=a.ident(h.indptr.tobytes()),global_columns=a.ident(h.indices.tobytes()),
  compact_columns=a.ident(slots.tobytes()),all_compact_addresses_covered=True,coefficient_and_term_order_unchanged=True,
  actual_max_three_row_nnz=int(np.diff(h.indptr[::3]).max()),unused_union_compact_slots_per_owner=unused,unused_union_compact_slots_total=sum(unused),
  unused_slots_are_not_an_extra_network_word_count=True)
 need(saved==expected,'Full saved coefficient/compact/unused-slot proof');return expected

def linked_base(memory):
 images=[r for r in memory['images'] if Path(r['file']).parent.as_posix()=='bin']
 need(len(images)==memory['stored_compute_images']==1000,'All actual old compute images')
 ends=[max(s['address']+s['bytes'] for s in r['allocated_low_sections']) for r in images]
 texts=[sum(s['bytes'] for s in r['allocated_low_sections'] if s['name']=='.text') for r in images]
 tasks=[sum(s['bytes'] for s in r['allocated_low_sections'] if s['name']=='.task_table') for r in images]
 return dict(conservative_other_allocation=max(ends)-12000-(6*1310+16),old_CAP=1310,old_CSR_payload=6*1310+16,old_global_vector=12000,
  max_current_low_end=max(ends),text_min=min(texts),text_max=max(texts),task_bytes_max=max(tasks))

def saved_mapping(rd,plan,row,original,co):
 name=row['name'];folder=HERE/'result-v1'/name
 need(rd.js(folder/'intent.json')==dict(name=name,frames=list(FRAMES),plan_sha256=PLAN) and rd.js(folder/'result.json')==row,'Exact per-mapping intent/result')
 need(row['frames']==list(FRAMES) and row['union_CSR_constructed'] is False,'Actual-frame CAP, no union matrix')
 old=next(x for x in original['cases'] if x['name']==name);oldraw=record(rd,plan['inputs'][name]);need(a.ident(oldraw)==old['tables'],'Exact frozen997 archive')
 oldz=a.arrays(oldraw);z=a.arrays(rd.read(folder/'union-tables-and-programs.npz',row['archive']))
 need(set(z)=={'permutation_new_to_old','permutation_old_to_new','demand_bits_little','local_masks','farther_masks','local_rank_prefix','incoming_counts','outgoing_counts','descriptors','offsets','owner_descriptor_base'},'Closed union array archive')
 for key in ('permutation_new_to_old','permutation_old_to_new'):
  v=z[key];need(np.array_equal(v,oldz[key]) and dict(dtype=str(v.dtype),shape=list(v.shape),sha256=a.ahash(v))==old['array_identities'][key],'Frozen997 permutation/inverse unchanged')
 p,inv=z['permutation_new_to_old'],z['permutation_old_to_new'];need(p.dtype==inv.dtype==np.dtype('i8') and p.shape==inv.shape==(3000,)
  and np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inv[p],np.arange(3000)),'Exact complete inverse map')
 bits=z['demand_bits_little'];need(bits.dtype==np.dtype('u1') and bits.shape==(1000,375),'Complete3000-bit saved union per owner')
 union=np.unpackbits(bits,axis=1,bitorder='little').astype(bool);local=co.decoded_masks(z['local_masks'],120);far=co.decoded_masks(z['farther_masks'],120)
 need(local.shape==(1000,25,120) and far.shape==(1000,26,120) and np.array_equal(local,union.reshape(1000,25,120)),'Saved union and all padded mask bits')
 rank,rx,tx=(z[n] for n in ('local_rank_prefix','incoming_counts','outgoing_counts'))
 need(rank.dtype==rx.dtype==tx.dtype==np.dtype('<u2') and rank.shape==(1000,26) and np.all(rank[:,0]==0)
  and np.array_equal(rank[:,1:],np.cumsum(local.sum(axis=2),axis=1)),'Every saved rank')
 a.union_check(local,far,rx,tx)
 return dict(row=row,z=z,p=p,inv=inv,union=union,expected=np.zeros_like(union),local=local,far=far,rank=rank,rx=rx,tx=tx,cap=0,terms=0)

def programs_and_counts(state,co,base):
 row,z=state['row'],state['z'];local,far,rank,rx,tx=(state[n] for n in ('local','far','rank','rx','tx'))
 exact_union(state['union'],state['expected'])
 cap=state['cap'];need(row['actual_CSR_CAP_over_all_frames']==cap and row['union_demand_entries']==int(state['union'].sum()),'Maximum actual CSR CAP and exact union population')
 incoming=local|far[:,:25];incoming[np.arange(1000),np.arange(1000)//40]=False
 need(row['transcode']==dict(all_action_entries_checked=int(rx.sum()),transit_entries_checked=int(np.sum(incoming & ~local)),bytes_per_PE=968,
  membership_position_bound_per_PE=3240,all_transcoded_bits_equal=True,popcount_or_ctz_required=False,superlinear_rank_search=False),'All union/transit transcode counts')
 d,off,bases=(z[n] for n in ('descriptors','offsets','owner_descriptor_base'))
 need(d.dtype==np.dtype('<u2') and off.dtype==np.dtype('<u2') and off.shape==(1000,54) and bases.dtype==np.dtype('<u4') and bases.shape==(1001,)
  and bases[0]==0 and bases[-1]==len(d) and np.all(np.diff(bases.astype('i8'))>=0) and len(row['owners'])==1000,'All saved owner programs')
 counts=[]
 for owner,r in enumerate(row['owners']):
  q=d[int(bases[owner]):int(bases[owner+1])];a.program_check(q,off[owner],a.groups(local[owner],far[owner],rank[owner],owner//40));n=len(q);counts.append(n)
  need(r==dict(owner=owner,compact_slots=int(rank[owner,-1]),group_descriptor_counts=np.diff(off[owner].astype('i4')).tolist(),**a.meta(n)),'Every owner descriptor count/fragmentation/metadata')
 need(row['descriptor_count']==a.stats(counts) and row['uniform_metadata']==a.meta(max(counts)),'Uniform worst-owner metadata')
 need(len(row['censuses'])==len(row['directed_links'])==len(row['descriptor_proxy'])==2,'Both widths')
 reports=[]
 for j,rhs in enumerate((1,2)):
  q=co.scalar_counts(local,far,rx,tx,cap,rhs,base['conservative_other_allocation']);c=row['censuses'][j];need(c['rhs']==rhs,'Fixed RHS order')
  a.census_check(c,q,rx,cap);link=co.link_loads(rx,40,25,3,rhs);need(link==row['directed_links'][j] and link['sum_directed_link_words']==q['total'],'Exact directed-link traffic/max')
  proxy=a.proxy_check(row['descriptor_proxy'][j],q,counts,rhs)
  reports.append(dict(rhs=rhs,total_link_words=q['total'],link_word_reduction=q['reduction'],maximum_directed_link_words=link['maximum_directed_link_words'],
   uniform_proxy_max=proxy['mapping_uniform_max'],owners_above48128=proxy['mapping_uniform_above48128']))
 gate=all(c['link_word_reduction']>=.25 for c in reports) and reports[0]['owners_above48128']==0
 need(row['conditional_one_RHS_structural_gate'] is gate,'Unchanged conditional screen criterion')
 return dict(name=row['name'],frames_checked=list(FRAMES),coefficient_terms_checked=state['terms'],owners_checked=1000,descriptor_groups_checked=53000,
  actual_CSR_CAP=cap,union_demand_entries=int(state['union'].sum()),descriptor_counts=a.stats(counts),censuses=reports,conditional_one_RHS_structural_gate=gate)

def audit(output):
 output=Path(output);need(not output.exists(),'Exclusive saved audit output');rd=a.Reader();rd.read(PARENT,PARENT_SHA)
 plan=rd.js(HERE/'plan.json',PLAN);r=rd.js(HERE/'result-v1/result.json',RESULT)
 need(plan['schema']=='all20-fixed997-union-halo-v1' and plan['frame_order']==list(FRAMES) and plan['names']==list(NAMES)
  and plan['geometry']==[40,25] and plan['rows_per_owner']==3 and plan['rhs']==[1,2] and plan['mapping_frame']==997,'Exact frozen scope')
 need(plan['old_metadata_bytes']==968 and plan['unknown_code_reserve']==4096 and plan['static_proxy_ceiling']==48128
  and plan['minimum_link_reduction_both_widths']==.25 and plan['outer_seconds']==120 and plan['cooperative_seconds']==110,'Unchanged policy and bounds')
 require_sequence(plan['frames'],'frame',FRAMES);require_sequence(r['frames'],'frame',FRAMES);require_sequence(r['mappings'],'name',NAMES)
 for n,pin in plan['local_files'].items():rd.read(HERE/n,pin)
 record(rd,plan['test_capture']);capture=rd.js(HERE/'production-capture-v1/result.json')
 need(capture['passed'] is True and capture['known_terminated'] is True and capture['returncode']==0 and capture['failure'] is None
  and capture['limit_seconds']==120 and capture['processes']==1 and len(capture['command'])==5
  and capture['command'][1:]==['-B',str((HERE/'run.py').resolve()),'--plan-sha256',PLAN],'Exact one bounded producer command closed')
 need(rd.js(HERE/'result-v1/intent.json')==dict(plan_sha256=PLAN,plan=plan),'Exact prospective operation intent')
 need(r['status']=='PASS_ALL20_UNION_STRUCTURE_ONLY' and r['plan_sha256']==PLAN and r['frame_denominator']==20 and r['mapping_denominator']==2
  and r['active_frame'] is None and r['active_mapping'] is None and 'error' not in r,'Complete20x2 result, no partial success')
 for key in ('native_execution','compiled_fit','performance_claimed','static_validation_amortization_measured','data_dependent_finite_checks_amortized','compiled_CAP_mechanism_proven'):
  need(r[key] is False,'No expanded scope '+key)
 need(r['CSR_updates_per_frame_still_required'] is True and r['new_numerical_products']==r['new_solver_runs']==0,'Dynamic CSR and no new science')
 inputs={n:record(rd,pin) for n,pin in plan['inputs'].items()};rw=json.loads(inputs['represented_window']);sw=json.loads(inputs['source_window'])
 need(rw['status']=='PASS_TWENTY_REPRESENTED_REFERENCES' and sw['status']=='PASS_TWENTY_TEMPORAL_SOURCE_FRAMES','Qualified windows')
 require_sequence(rw['frames'],'step',FRAMES);require_sequence(sw['frames'],'timestep',FRAMES)
 original=json.loads(inputs['mapping_result']);need(json.loads(inputs['mapping_audit'])['status']=='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT','Original mapping independent audit')
 memory=json.loads(inputs['memory']);receipt=json.loads(inputs['memory_receipt']);need(receipt['files']['memory.json']==a.ident(inputs['memory']),'Actual linked base receipt')
 base=linked_base(memory);need(base==r['conditional_linked_base']==original['linked_memory_reference'],'Exact same conditional base')
 co=a.counter(rd,plan['inputs']['counter']['path']);states={row['name']:saved_mapping(rd,plan,row,original,co) for row in r['mappings']};geo0=None
 for state in states.values():require_sequence(state['row']['all_frame_coverage'],'frame',FRAMES)
 for i,f in enumerate(plan['frames']):
  rd.guard();h,geo=source_frame(rd,f,rw,sw);savedframe=r['frames'][i]
  need(savedframe['nnz']==h.nnz and savedframe['source_cast_exact'] is True and set(savedframe['mappings'])==set(NAMES),'Exact per-frame record')
  if geo0 is None:geo0={k:geo[k].copy() for k in ('atom_ids','atom_types','cell','box_origin','periodic')}
  for k,v in geo0.items():need(np.array_equal(geo[k],v),'All20 stable atom identity/geometry convention '+k)
  for name,state in states.items():
   saved=savedframe['mappings'][name];mapped=a.csr_check(h,state['p'],state['inv'],saved['mapped_CSR']);actual=int(np.diff(mapped.indptr[::3]).max())
   need(saved['actual_max_three_row_nnz']==actual,'Actual three-row CAP for this frame')
   state['expected']|=demand(mapped);state['cap']=max(state['cap'],actual);state['terms']+=h.nnz
   proof=state['row']['all_frame_coverage'][i];compact_check(mapped,state['union'],state['row']['actual_CSR_CAP_over_all_frames'],{k:v for k,v in proof.items() if k!='frame'})
  rd.guard()
 reports=[]
 for state in states.values():rd.guard();reports.append(programs_and_counts(state,co,base))
 for n in FILES:rd.read(HERE/n)
 rd.finish();answer=dict(status='PASS_INDEPENDENT_SAVED_ALL20_UNION_STRUCTURAL_AUDIT',plan_sha256=PLAN,result_sha256=RESULT,
  frame_denominator=20,mapping_denominator=2,mappings=reports,input_files=rd.files,retrospective_offline_all20_union=True,online_future_information_available=False,
  actual_matrix_updates_qualified=False,compiled_CAP_mechanism_proven=False,static_validation_amortization_measured=False,data_dependent_finite_checks_amortized=False,
  compiled_fit=False,native_execution=False,native_liveness_proven=False,performance_claimed=False,statistically_independent=False,old_acceptances_modified=False,
  encoder_calls=0,new_permutations=0,new_numerical_products=0,new_solver_runs=0)
 with output.open('x',encoding='utf8') as f:json.dump(answer,f,indent=2,allow_nan=False)
 print(json.dumps(dict(status=answer['status'],mappings=reports),indent=2));return answer

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);audit(p.parse_args().output)
