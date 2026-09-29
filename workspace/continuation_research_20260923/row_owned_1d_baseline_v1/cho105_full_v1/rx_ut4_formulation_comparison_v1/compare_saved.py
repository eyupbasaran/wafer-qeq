"""Saved-only corrected CHO105 pair; explicit actual final hashes, no native calls."""
import argparse,copy,hashlib,importlib.util,json,re
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;CHO=HERE.parent
HELPER=CHO/'uninstrumented_formulation_comparison_v1/audit.py'
HELPER_SHA='cbfc8b0989b4ca7f480fa1440bc8a53ab96f88002e0671f652095b46569c3384'
PARITY_SHA='9acec3fc09cebedcacfdd5f27d4d1273787b0039437768afcfc509cef583ffe3'
BINDINGS={'projected':'991ff0e172d9f96d4078ec588d93ddfeba69b369f6f1ae16c5f3ce6fa9aad84d',
 'centered':'779ec68a8d138eafb8b4acdc38d0b23dce509a123d2937da5d446f38368e0268'}
CONFIG={
 'projected':dict(directory='abi6_rx_ut4_source_v1',candidate_sha='980f31d7c4a20cee740cd465c346303b972e4757de79a08359976f21c8aed901',
  contract_sha='afa9e49d15ed5ea30e32d0123f8f23eabc6b6e9807a1426c2282c4801ccd7a75',tag='abi6-rx-ut4',
  runtime_status='PASS_CHO105_ABI6_RX_UT4_TERMINAL_READBACK_ONLY',compile_status='PASS_COMPILED_CHO105_ABI6_RX_UT4',
  accepted='PASS_NATIVE_CHO105_ABI6_RX_UT4_SOLVE'),
 'centered':dict(directory='centered_rx_ut4_source_v1',candidate_sha='0d144491f2bac195065d5154e15337738bdfd18d60cdd9b249f24adc4ed1372a',
  contract_sha='654d2c50d3302bd80af3d335e901ade51145e6083ff25297d10c4422c550812d',tag='centered-rx-ut4',
  runtime_status='PASS_CHO105_CENTERED_RX_UT4_TERMINAL_READBACK_ONLY',compile_status='PASS_COMPILED_CHO105_CENTERED_RX_UT4',
  accepted='PASS_NATIVE_CHO105_ABI8_CENTERED_RX_UT4_AUXILIARY_SOLVE')}
def need(v,s):
 if not bool(v):raise ValueError(s)
def identity(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def helper():
 raw=HELPER.read_bytes();need(identity(raw)['sha256']==HELPER_SHA,'Pinned complete saved comparison helper')
 spec=importlib.util.spec_from_file_location('corrected_pair_saved_helper',HELPER);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
 a.PARENTS=copy.deepcopy(a.ARMS);a.ARMS={}
 for name,extra in CONFIG.items():
  s=copy.deepcopy(a.PARENTS[name]);s.update({k:v for k,v in extra.items() if k!='tag'})
  s.update(job='qeq-cho105-'+extra['tag']+'-runtime-v1-20260923',namespace='/home/ubuntu/qeq-cho105-'+extra['tag']+'-20260923-runtime-v1',
    compile_job='qeq-cho105-'+extra['tag']+'-compile-v1-20260923')
  a.ARMS[name]=s
 return a
def corrected_bytes(old):
 decl=b'const exchange_out_ut = @get_ut_id(2);\n';load=b'.{ .async = true, .activate = RECV_TASK });'
 move=b'@mov32(exchange_dest_dsr_recv, exchange_src1_dsr_recv, .{ .async = true });'
 need(old.count(decl)==1 and old.count(load)==4 and old.count(move)==4 and b'exchange_in_ut' not in old,'Exact original RX resource sites')
 return old.replace(decl,decl+b'const exchange_in_ut = @get_ut_id(4);\n').replace(load,b'.{ .async = true, .activate = RECV_TASK, .ut_id = exchange_in_ut });').replace(move,b'@mov32(exchange_dest_dsr_recv, exchange_src1_dsr_recv, .{ .async = true, .ut_id = exchange_in_ut });')
def source_join(a,rd):
 rd.read(HELPER,HELPER_SHA);rd.read(HERE/'PLAN.md');rows={};manifests={}
 for name,spec in a.ARMS.items():
  base=CHO/spec['directory'];oldspec=a.PARENTS[name];old=CHO/oldspec['directory']/'candidate-v1'
  parent=rd.json(old/'manifest.json',oldspec['candidate_sha']);cm=rd.json(base/'candidate-v1/manifest.json',spec['candidate_sha']);manifests[name]=cm
  need(len(cm['sources'])==39 and set(cm['sources'])==set(parent['sources']) and cm['abi_version']==spec['abi'],'Complete source/ABI')
  for n,pin in cm['sources'].items():
   rd.read(base/'candidate-v1/source'/n,pin)
   if n!='kernel.csl':need(pin==parent['sources'][n],'All38 nonkernel sources unchanged')
  before=rd.read(old/'source/kernel.csl',parent['sources']['kernel.csl']);after=rd.read(base/'candidate-v1/source/kernel.csl',cm['sources']['kernel.csl'])
  need(after==corrected_bytes(before),'Only TX2/RX4 resource correction, no arithmetic/clock edit')
  need(cm['carried_parent_files']==parent['carried_parent_files'],'Original input/matrix artifacts exact')
  for n,pin in cm['carried_parent_files'].items():rd.read(base/'candidate-v1'/n,pin)
  text=after.decode();need('<simprint>' not in text and re.search(r'\bqfp_root\s*\(',text) is None and text.count('timestamp.enable_tsc();')==1,'Uninstrumented single cold clock enable')
  if spec['abi']==8:
   need('timestamp.enable_tsc(); aux_clock_at(0);\n    aux_reduce(100, 0.0, 0.0);' in text and 'aux_clock_at(3); sys_mod.unblock_cmd_stream();' in text,'ABI8 paid startup/terminal boundaries')
  else:need('pilot_clock_at(0);\n    pilot_reduce(100, 0.0);' in text and 'pilot_clock_at(3);\n        sys_mod.unblock_cmd_stream();' in text,'ABI6 paid startup/terminal boundaries')
  binding=rd.json(base/'runtime_v1/source-binding.json',BINDINGS[name]);need(binding['candidate_sha256']==spec['candidate_sha'],'Runtime source binding')
  for n,pin in binding['sources'].items():rd.read(base/'runtime_v1'/n,pin)
  rows[name]=dict(candidate_manifest_sha256=spec['candidate_sha'],parent_manifest_sha256=oldspec['candidate_sha'],
   exact_resource_only_delta=True,source_arithmetic_and_scientific_policy_unchanged=True,source_clock_boundaries_unchanged=True)
 for n in manifests['projected']['sources']:
  if n.startswith(('matrix/','third_party/')):need(manifests['projected']['sources'][n]==manifests['centered']['sources'][n],'Same matrix and SUM association source')
 need(manifests['projected']['carried_parent_files']==manifests['centered']['carried_parent_files'],'Same original105 problem and ownership')
 return dict(arms=rows,root_coordinate=[6,4],same_complete_frame0=True,cold_start=True,
  interval='Root startup-collective-inclusive resident TSC through terminal consensus before unblock',
  local_cold_initialization_included=False,SDK_host_transfers_included=False,unblock_tail_included=False,
  row_arithmetic_policy='naive ordinary products; separately-rounded full-row Neumaier accurate products',
  projected_rhs_width=1,paired_rhs_width_max=2,operator_implementations_byte_identical_across_formulations=False)
def footprint(memory,initialized):
 images={r['file']:r for r in memory['images']};owners=initialized['images']
 need(len(owners)==35 and {r['owner'] for r in owners}==set(range(35)),'Every distinct compute owner')
 rows=[]
 for r in owners:
  q=images[r['file']];need(q['sha256']==r['sha256'] and q['bytes']==r['bytes'],'Initializer/memory same ELF')
  text=[v for v in q['allocated_low_sections'] if v['name']=='.text'];need(len(text)==1 and text[0]['bytes']>0,'One actual compute .text')
  rows.append(dict(owner=r['owner'],file=r['file'],text_bytes=text[0]['bytes'],low_memory_end=q['low_memory_end']))
 return dict(compute_owners=rows,max_compute_text_bytes=max(r['text_bytes'] for r in rows),min_compute_text_bytes=min(r['text_bytes'] for r in rows),
  max_compute_low_memory_end=max(r['low_memory_end'] for r in rows),all_stored_images_max_low_memory_end=memory['max_low_memory_end'],
  includes_all_compute_owners=True,all_image_max_may_include_SDK_helpers=True,dynamic_stack_proven=False,larger_problem_fit_proven=False)
def parent_parity(a,rd,name,final):
 spec=a.ARMS[name];oldspec=a.PARENTS[name];base=CHO/spec['directory'];runtime=base/'runtime_v1';ret=base/'runtime_control_v1/runtime-v1/retrieved'
 binding=rd.json(runtime/'source-binding.json',BINDINGS[name]);old=CHO/oldspec['directory'];prior=rd.json(old/'native-final-audit-v1/result.json',binding['parent_final_sha256'])
 need(prior['native_endpoint_accepted'] is True and prior['all_results_acknowledged'] is True,'Actual accepted parent')
 oldret=old/'runtime_control_v1/runtime-v1/retrieved';receipt=a.complete_receipt(rd,oldret,prior['runtime_receipt_sha256'],oldspec['job'])
 a.ack_join(rd.json(old/'runtime_control_v1/acknowledgement-v1/result.json'),prior['runtime_receipt_sha256'],oldspec['job'],oldspec['runtime_status'],1)
 rd.read(oldret/'output/capture.npz',receipt['files']['output/capture.npz'])
 driver=rd.json(ret/'output/result.json');rd.read(ret/'output/capture.npz',{k:driver['capture'][k] for k in ('bytes','sha256')})
 checker=a.module(rd,runtime/'compare_parent.py',PARITY_SHA,'corrected_'+name+'_parent_parity')
 actual=checker.compare(ret/'output',driver['capture'],runtime)
 need(actual==final['parent_nonclock_comparison'],'Independent exact canonical parent parity replay')
 return actual
def arm(a,rd,name,sha):
 spec=a.ARMS[name];base=CHO/spec['directory'];final=rd.json(base/spec['final']/'result.json',sha)
 row=a.arm(rd,name,sha)
 status=rd.json(base/'runtime_control_v1/runtime-v1/retrieved/logs/runtime.status.json')
 need('simulator_fatal' in status and status['simulator_fatal'] is None,'Explicit fatal-free corrected runtime')
 compile_root=base/'compile_control_v1/attempt-v1/retrieved'
 row['code_footprint']=footprint(rd.json(compile_root/'memory.json'),rd.json(compile_root/'initialized-memory.json'))
 a.clean_command(rd.json(compile_root/'logs/compile.status.json'))
 row['parent_nonclock_parity']=parent_parity(a,rd,name,final)
 row['state']='ACCEPTED_COMPLETE' if row['accepted'] else 'COMPLETE_SCIENTIFIC_NONACCEPTANCE'
 return row
def comparison(rows):
 need([r['arm'] for r in rows]==list(CONFIG),'Fixed two-arm denominator')
 result=dict(arm_denominator=2,accepted_arms=sum(r.get('accepted') is True for r in rows),ratios=[],
  fastest_accepted_arm=None,single_run_per_arm=True,statistical_speedup_established=False,hardware_speedup_claimed=False,
  end_to_end_time=False,general_formulation_ranking=False,canonical_flags_modified=False,whole_native_trajectory_replayed=False)
 if any(r.get('evidence_join_failed') for r in rows):
  result.update(status='NO_COMPARISON_UNRESOLVED_EVIDENCE',state_note='At least one canonical outcome has unresolved or failed evidence; no native ranking or cycle ratio.');return result
 need(rows[0]['input_bits_sha256']==rows[1]['input_bits_sha256'] and rows[0]['matrix_bits_sha256']==rows[1]['matrix_bits_sha256'],'Same cold original input/matrix bits')
 if not all(r['accepted'] for r in rows):
  result.update(status='NO_TWO_ACCEPTED_SOLVE_COMPARISON',state_note='Both outcomes retained, but at least one is not independently accepted; no ratio.');return result
 for r in rows:need(type(r['resident_cycles']) is int and r['resident_cycles']>0 and isinstance(r['work'],dict) and r['work']['counts_are_actual_terminal_census'] is True,'Accepted actual interval/work')
 projected,centered=rows;ratio=centered['resident_cycles']/projected['resident_cycles']
 result.update(status='PASS_DESCRIPTIVE_CORRECTED_NATIVE_PAIR',fastest_accepted_arm=min(rows,key=lambda r:r['resident_cycles'])['arm'],
  ratios=[dict(numerator='centered',denominator='projected',cycle_ratio=ratio,projected_cycle_reduction_fraction=1-projected['resident_cycles']/centered['resident_cycles'])],
  state_note='Both corrected solves accepted. Ratio describes one simulator run per formulation, not a statistical or hardware result.',
  both_parent_nonclock_parities=all(r['parent_nonclock_parity']['all_nonclock_parent_words_equal'] for r in rows))
 return result
def compare(projected_sha,centered_sha,output):
 shas=dict(projected=projected_sha,centered=centered_sha)
 for sha in shas.values():need(type(sha) is str and re.fullmatch('[0-9a-f]{64}',sha) is not None,'Explicit actual new final SHA')
 output=Path(output).resolve();need(output.parent==HERE.resolve() and not output.exists(),'Exclusive local saved comparison')
 a=helper();rd=a.Reader();rd.read(Path(__file__));source=source_join(a,rd);rows=[]
 for name,sha in shas.items():
  spec=a.ARMS[name];finalpath=CHO/spec['directory']/spec['final']/'result.json'
  try:rows.append(arm(a,rd,name,sha))
  except Exception as exc:
   record=dict(arm=name,accepted=False,evidence_join_failed=True,state='UNRESOLVED_EVIDENCE',canonical_final_sha256=sha,error=repr(exc))
   try:
    actual=rd.json(finalpath,sha);record.update(canonical_status=actual.get('status'),canonical_error=actual.get('error'),state='RECORDED_FINAL_UNQUALIFIED')
   except Exception:pass
   rows.append(record)
 cost=comparison(rows);complete=not any(r.get('evidence_join_failed') for r in rows)
 result=dict(status='PASS_TWO_CORRECTED_SAVED_OUTCOMES_JOINED' if complete else 'FAIL_CORRECTED_PAIR_EVIDENCE_JOIN',
  source=source,arms=rows,comparison=cost,input_files=rd.files,new_scientific_runs=0,new_native_sessions=0,network_connections=0,
  timing_benchmark_qualified=False,hardware_execution=False,analysis_source=identity(Path(__file__).read_bytes()))
 rd.finish()
 with output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
 print(json.dumps(cost,indent=2));return 0 if complete else 2
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--projected-final-sha256',required=True);p.add_argument('--centered-final-sha256',required=True);p.add_argument('--output',type=Path,required=True)
 x=p.parse_args();raise SystemExit(compare(x.projected_final_sha256,x.centered_final_sha256,x.output))
