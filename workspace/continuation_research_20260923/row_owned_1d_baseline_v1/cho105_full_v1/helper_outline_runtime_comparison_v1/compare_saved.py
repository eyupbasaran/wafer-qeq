"""Saved-only two-run comparison; canonical qualification flags remain unchanged."""
import argparse,copy,hashlib,importlib.util,json,re,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;CHO=HERE.parent
HELPER=CHO/'uninstrumented_formulation_comparison_v1/audit.py'
HELPER_SHA='cbfc8b0989b4ca7f480fa1440bc8a53ab96f88002e0671f652095b46569c3384'
CENTERED_FINAL_SHA='914c6b87f4ed1e41ce97fbed25c3534e5102412de1ddbc6261bdf8c1b120808d'
STATIC=CHO/'helper_outline_static_comparison_v1/result-B-v1/result.json'
STATIC_SHA='f6119423d534e6b4e16d941cc033121c7723d52cdbf89b392a89cbe0b5a3c6e6'
PREPARED={'centered':'eaf17f425687511f76af2f5eda99db06699b426a38863d98831488a6ae9ad14e',
 'B':'b2c75a9c809231a2294f127c02e065b358d2288c3eb6b3c8ffffd528a732137a'}
B_FIXTURE='9d25e7b3821dd2e3551e8c00606fc2cca11539b6e731c7aef9053a24721c7643'
B_CANDIDATE='75df98194c897b304d81012c5f8f39637b253b9cc601c9d1f1512ead5c3d471e'
B_COMPILE='bd0e333561cd5c659f68ea2a8b659ce25139af6830fc97cb2a2ac6297548c289'
CLOCKS={'aux_time','time_words'}

def need(ok,label):
 if not bool(ok):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def helper():
 raw=HELPER.read_bytes();need(identity(raw)['sha256']==HELPER_SHA,'Pinned saved native-custody/raw-clock helper')
 spec=importlib.util.spec_from_file_location('outlined_saved_native_join',HELPER);a=importlib.util.module_from_spec(spec)
 exec(compile(raw,str(HELPER),'exec'),a.__dict__)
 centered=copy.deepcopy(a.ARMS['centered']);outlined=dict(centered,directory='centered_fpops_outline_source_v1',
  candidate_sha=B_CANDIDATE,contract_sha='aab22dc676c9e466a32320cffdf65c77b837fa2fee6093fdc77f09118b388ad8',
  job='qeq-cho105-centered-fpops-outline-runtime-v1-20260923',namespace='/home/ubuntu/qeq-cho105-centered-fpops-outline-20260923-runtime-v1',
  runtime_status='PASS_CHO105_CENTERED_FPOPS_OUTLINE_TERMINAL_READBACK_ONLY',
  compile_job='qeq-cho105-centered-fpops-outline-compile-v1-20260923',compile_status='PASS_COMPILED_CHO105_CENTERED_FPOPS_OUTLINE',
  accepted='PASS_NATIVE_CHO105_ABI8_CENTERED_FPOPS_OUTLINE_SOLVE')
 a.ARMS={'centered':centered,'B':outlined};return a

def source_join(a,rd):
 raw={};manifests={}
 for name,spec in a.ARMS.items():
  base=CHO/spec['directory'];manifest=rd.json(base/'candidate-v1/manifest.json',spec['candidate_sha']);manifests[name]=manifest
  need(manifest['abi_version']==8 and len(manifest['sources'])==39,'Same complete ABI8 source inventory')
  for file,pin in manifest['sources'].items():rd.read(base/'candidate-v1/source'/file,pin)
  for file,pin in manifest['carried_parent_files'].items():rd.read(base/'candidate-v1'/file,pin)
  raw[name]=rd.read(base/'candidate-v1/source/kernel.csl',manifest['sources']['kernel.csl'])
  text=raw[name].decode();need('<simprint>' not in text and re.search(r'\bqfp_root\s*\(',text) is None,'Uninstrumented source, no QFP')
  need(text.count('timestamp.enable_tsc();')==1 and
   'timestamp.enable_tsc(); aux_clock_at(0);\n    aux_reduce(100, 0.0, 0.0);' in text and
   'aux_clock_at(3); sys_mod.unblock_cmd_stream();' in text,'Identical paid startup and terminal clock boundaries')
  prepared=rd.json(base/'runtime_control_v1/preparation.json',PREPARED[name])
  if name=='B':need(prepared['fixture_manifest_sha256']==B_FIXTURE and prepared['compile_receipt_sha256']==B_COMPILE,'Actual fixed B preparation')
  need(prepared['bounds']['runtime_seconds']==1200,'Matched maximum runtime bound')
 expected=raw['centered']
 for name in ('fp_add','fp_mul'):
  old=('fn '+name+'(').encode();need(expected.count(old)==1 and b'noinline '+old not in expected,'One original inline helper')
  expected=expected.replace(old,b'noinline '+old,1)
 need(raw['B']==expected,'Only the two fixed helper qualifiers differ')
 need(manifests['centered']['abi']==manifests['B']['abi'] and manifests['centered']['carried_parent_files']==manifests['B']['carried_parent_files'],'Identical exported ABI and input artifacts')
 for name in manifests['centered']['sources']:
  if name!='kernel.csl':need(manifests['centered']['sources'][name]==manifests['B']['sources'][name],'All38 other sources equal')
 return dict(two_noinline_qualifiers_only=True,all_other_source_bytes_identical=True,uninstrumented=True,
  root_coordinate=[6,4],whole_interval='Root startup-collective-inclusive TSC through terminal consensus before unblock',
  local_cold_initialization_included=False,host_transfer_or_SDK_time_included=False,unblock_tail_included=False,
  no_cross_PE_absolute_clock_subtraction=True,full_native_trajectory_replay_claimed=False)

def terminal_bits(left,right,terminal_specs):
 need(set(terminal_specs)>CLOCKS,'Both clock exports and nonclock arrays declared')
 records={}
 for name,(extent,kind) in terminal_specs.items():
  if name in CLOCKS:continue
  key='final_'+name
  x,y=left[key],right[key]
  need(x.shape==y.shape==(5,7,extent) and x.dtype==y.dtype==np.dtype(kind),'Same logical terminal shape/dtype '+name)
  records[name]=dict(parent=identity(x.tobytes()),B=identity(y.tobytes()),equal=x.tobytes()==y.tobytes(),
   unequal_words=int(np.count_nonzero(x!=y)),word_count=int(x.size))
 ql=left['final_aux_vectors'].reshape(35,54)[:,6:9].copy().reshape(105)
 qr=right['final_aux_vectors'].reshape(35,54)[:,6:9].copy().reshape(105)
 return dict(all_terminal_nonclock_logical_bits_identical=all(v['equal'] for v in records.values()),
  arrays=records,excluded_clock_arrays=sorted(CLOCKS),SDK_MEMCPY16_upper_padding_compared=False,
  final_q_bits=dict(parent=identity(ql.tobytes()),B=identity(qr.tobytes()),equal=np.array_equal(ql,qr),unequal_words=int(np.count_nonzero(ql!=qr))),
  scalar_bits_identical=records['aux_scalars']['equal'],status_counters_identical=records['aux_status']['equal'],
  phase_counts_identical=records['aux_phase_counts']['equal'],equality_is_descriptive_not_an_acceptance_gate=True)

def tradeoff(rows,bits,static):
 need([row['arm'] for row in rows]==['centered','B'],'Fixed same-parent two-arm denominator')
 need(rows[0]['input_bits_sha256']==rows[1]['input_bits_sha256'] and rows[0]['matrix_bits_sha256']==rows[1]['matrix_bits_sha256'],'Matched original inputs and exact matrix')
 out=dict(arm_denominator=2,accepted_arms=sum(row['accepted'] for row in rows),single_run_per_arm=True,
  compute_text_saved_bytes=static['saved_max_compute_text_bytes'],compute_text_reduction_fraction=static['saved_max_compute_text_fraction'],
  compute_low_memory_end_saved_bytes=static['parent_max_compute_low_memory_end']-static['variant_max_compute_low_memory_end'],
  larger_problem_fit_proven=False,dynamic_peak_stack_proven=False,statistical_speedup_established=False,
  hardware_speedup_claimed=False,timing_benchmark_qualified=False,canonical_flags_modified=False,
  descriptive_cycle_ratio_B_over_parent=None,descriptive_cycle_change_fraction=None,extra_cycles=None)
 if not all(row['accepted'] for row in rows):
  out['status']='NO_TWO_ACCEPTED_SOLVE_COST_COMPARISON';return out
 old,new=[row['resident_cycles'] for row in rows]
 need(type(old) is int and old>0 and type(new) is int and new>0,'Positive actual accepted root intervals')
 same_work=rows[0]['work']==rows[1]['work']
 out.update(status='PASS_SINGLE_RUN_DESCRIPTIVE_STATIC_CYCLE_TRADEOFF',descriptive_cycle_ratio_B_over_parent=new/old,
  descriptive_cycle_change_fraction=new/old-1,extra_cycles=new-old,actual_work_identical=same_work,
  terminal_nonclock_bits_identical=bits['all_terminal_nonclock_logical_bits_identical'],
  matched_observed_state_and_work=same_work and bits['all_terminal_nonclock_logical_bits_identical'])
 return out

def compare(final_sha,output):
 need(re.fullmatch('[0-9a-f]{64}',final_sha or '') is not None,'Explicit actual B canonical final SHA')
 output=Path(output).resolve();need(output.parent==HERE.resolve() and not output.exists(),'Exclusive additive comparison file')
 a=helper();rd=a.Reader();rd.read(HELPER,HELPER_SHA);rd.read(Path(__file__));rd.read(HERE/'PLAN.md')
 source=source_join(a,rd);static=rd.json(STATIC,STATIC_SHA)
 need(static['variant']=='B' and static['preset_static_target_met'] is True and static['variant_receipt_sha256']==B_COMPILE
  and static['variant_candidate_manifest_sha256']==B_CANDIDATE and static['required_saved_max_compute_text_bytes']==6144,'Fixed actual static gate and compiler')
 for path,pin in static['inputs'].items():rd.read(path,pin)
 rows=[];caps={};specs=None
 for name,sha in (('centered',CENTERED_FINAL_SHA),('B',final_sha)):
  try:
   row=a.arm(rd,name,sha);rows.append(row)
   spec=a.ARMS[name];base=CHO/spec['directory'];ret=base/'runtime_control_v1/runtime-v1/retrieved'
   c=a.module(rd,base/'runtime_v1/contract.py',spec['contract_sha'],'comparison_'+name+'_contract')
   if specs is None:specs=c.TERMINAL
   else:need(specs==c.TERMINAL,'Identical full terminal ABI')
   driver=rd.json(ret/'output/result.json');want={key:driver['capture'][key] for key in ('bytes','sha256')}
   caps[name]=c.arrays(rd.read(ret/'output/capture.npz',want),c.SPEC)
   need(row['compile_receipt_sha256']==(static['parent_receipt_sha256'] if name=='centered' else B_COMPILE),'Runtime used statically compared compile')
  except Exception as exc:
   if rows and rows[-1].get('arm')==name:rows.pop()
   rows.append(dict(arm=name,accepted=False,evidence_join_failed=True,error=repr(exc),canonical_final_sha256=sha))
 complete=not any(row.get('evidence_join_failed') for row in rows)
 bits=terminal_bits(caps['centered'],caps['B'],specs) if complete else None
 cost=tradeoff(rows,bits,static) if complete else dict(status='NO_COMPARISON_UNRESOLVED_EVIDENCE',arm_denominator=2,descriptive_cycle_ratio_B_over_parent=None)
 result=dict(status='PASS_TWO_SAVED_NATIVE_OUTCOMES_JOINED' if complete else 'FAIL_B_NATIVE_EVIDENCE_JOIN',source=source,arms=rows,
  terminal_bit_comparison=bits,tradeoff=cost,static_comparison_identity=identity(rd.read(STATIC,STATIC_SHA)),
  input_files=rd.files,new_scientific_runs=0,new_native_sessions=0,network_connections=0,
  performance_qualification_claimed=False,whole_native_trajectory_replayed=False)
 rd.finish()
 with output.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
 print(json.dumps(cost,indent=2));return 0 if complete else 2

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--B-final-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
 args=parser.parse_args();raise SystemExit(compare(args.B_final_sha256,args.output))
