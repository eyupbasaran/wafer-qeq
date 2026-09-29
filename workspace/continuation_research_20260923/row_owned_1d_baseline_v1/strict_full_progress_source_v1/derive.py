"""Add root simulator progress to the exact strict ABI5 source; no SDK invocation."""
import argparse,copy,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'selective_exact_full_source_v1/candidate-v1'
PARENT_SHA='72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34'
KERNEL_SHA='110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626'
PROVEN=HERE.parents[2]/'continuation_research_20260922/checkpoint_trace_v2/candidate-full-v1/source/kernel.csl'
PROVEN_SHA='1a673945e7b90f5cad65bde9636828fbbad3236cc6cc6352212b6ceb81ea024c'
BEGIN='// RESIDENT-PCG-MATH-FRAGMENT-BEGIN\n'
END='// RESIDENT-PCG-MATH-FRAGMENT-END'
SCHEMA='row-owned1d-strict-full-progress-source-v1'
MAX_MARKERS=1603
EVENTS={1:'cold_start_after_clock',2:'H_launch_before_start_operator',3:'H_callback_after_protocol_checks',
 4:'update_completed_before_recursive_norm',5:'checkpoint_decision',6:'checkpoint_eta_low16',
 7:'checkpoint_eta_high16',8:'terminal_requested_before_final_consensus',9:'terminal_pre_unblock'}

def need(ok,label):
 if not bool(ok):raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
 path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<16*1024**2,'Bounded regular source')
 return path.read_bytes()
def helper():
 raw=read(PROVEN);need(ident(raw)['sha256']==PROVEN_SHA,'Pinned previously compiled trace kernel')
 text=raw.decode();start=text.index('// QTR-BEGIN root simulator progress;');end=text.index('// QTR-END root simulator progress.')+len('// QTR-END root simulator progress.')
 old=text[start:end]+'\n'
 new=old.replace('QTR-BEGIN','QFP-BEGIN').replace('QTR-END','QFP-END').replace('qtr_print','qfp_print').replace('qtr_root','qfp_root').replace('"QTR R "','"QFP R "')
 return old,new
def edits():
 _,printer=helper()
 return [
  ('const pilot_math_lib = @import_module("<math>");\n',printer+'const pilot_math_lib = @import_module("<math>");\n'),
  ('    pilot_status[6] = reason;\n','    qfp_root(8, @as(u16, reason));\n    pilot_status[6] = reason;\n'),
  ('    start_operator();\n}\nfn pilot_h_done()',
   '    qfp_root(2, @as(u16, pilot_status[3] * 2 + mode));\n    start_operator();\n}\nfn pilot_h_done()'),
  ('    if (mode == 0) {\n        pilot_status[11] += 1;',
   '    qfp_root(3, @as(u16, epoch * 2 + mode));\n    if (mode == 0) {\n        pilot_status[11] += 1;'),
  ('        pilot_clock_at(3);\n        sys_mod.unblock_cmd_stream();',
   '        pilot_clock_at(3);\n        qfp_root(9, @as(u16, pilot_status[6]));\n        sys_mod.unblock_cmd_stream();'),
  ('            pilot_status[5] += 1;\n            pilot_reduce(13,',
   '            pilot_status[5] += 1;\n            qfp_root(4, @as(u16, pilot_status[5]));\n            pilot_reduce(13,'),
  ('        const xi: f32 = @bitcast(f32, pilot_scalars[7]);\n        if (eta <= PILOT_ONLINE_TOL and xi <= PILOT_NEUTRAL_TOL) { pilot_finish(1); return true; }\n        if (pilot_status[15] != 0) { pilot_finish(4); return true; }\n        if (pilot_status[5] == PILOT_MAX_UPDATES) { pilot_finish(2); return true; }\n        pilot_status[10] += 1;',
   '        const xi: f32 = @bitcast(f32, pilot_scalars[7]);\n'
   '        qfp_root(6, @as(u16, pilot_scalars[4] & 0xffff));\n'
   '        qfp_root(7, @as(u16, pilot_scalars[4] >> 16));\n'
   '        if (eta <= PILOT_ONLINE_TOL and xi <= PILOT_NEUTRAL_TOL) { qfp_root(5, @as(u16, pilot_status[9] * 4 + 1)); pilot_finish(1); return true; }\n'
   '        if (pilot_status[15] != 0) { qfp_root(5, @as(u16, pilot_status[9] * 4 + 3)); pilot_finish(4); return true; }\n'
   '        if (pilot_status[5] == PILOT_MAX_UPDATES) { qfp_root(5, @as(u16, pilot_status[9] * 4 + 2)); pilot_finish(2); return true; }\n'
   '        qfp_root(5, @as(u16, pilot_status[9] * 4));\n        pilot_status[10] += 1;'),
  ('    pilot_clock_at(0);\n    pilot_reduce(100, 0.0);',
   '    pilot_clock_at(0);\n    qfp_root(1, 5);\n    pilot_reduce(100, 0.0);')]
def transform(raw):
 text=raw.decode()
 for old,new in edits():need(text.count(old)==1,'Unique exact source anchor');text=text.replace(old,new,1)
 result=text.encode();need(undo(result)==raw,'Byte-exact reversible instrumentation')
 return result
def undo(raw):
 text=raw.decode()
 for old,new in reversed(edits()):need(text.count(new)==1,'Unique reversible instrumentation');text=text.replace(new,old,1)
 return text.encode()
def parent_packet():
 raw=read(PARENT/'manifest.json');need(ident(raw)['sha256']==PARENT_SHA,'Frozen strict full parent')
 parent=json.loads(raw);root=PARENT/'source';paths=list(root.rglob('*'))
 need(not any(p.is_symlink() for p in paths) and {p.relative_to(root).as_posix() for p in paths if p.is_file()}==set(parent['sources']),'Closed source inventory')
 source={n:read(root/n) for n in parent['sources']}
 need(len(source)==1004 and all(ident(v)==parent['sources'][n] for n,v in source.items()),'All1004 parent source identities')
 need(ident(source['kernel.csl'])['sha256']==KERNEL_SHA,'Exact strict kernel')
 extras={n:read(PARENT/n) for n in ('initializer-manifest.json','matrix-arrays.npz','solver_math.csl')}
 for name,key in [('initializer-manifest.json','initializer_manifest'),('matrix-arrays.npz','matrix_array_archive'),('solver_math.csl','solver_math')]:
  need(ident(extras[name])==parent[key],'Parent extra artifact '+name)
 return parent,source,extras,raw
def packet(test_capture):
 parent,source,extras,raw=parent_packet();old=source['kernel.csl'];source['kernel.csl']=transform(old)
 need(source['kernel.csl'].count(BEGIN.encode())==1 and source['kernel.csl'].count(END.encode())==1,'One pilot fragment')
 fragment=source['kernel.csl'].split(BEGIN.encode(),1)[1].split(END.encode(),1)[0]
 need(old.split(BEGIN.encode(),1)[1].split(END.encode(),1)[0]==extras['solver_math.csl'],'Original fragment identity')
 extras['solver_math.csl']=fragment
 diff=''.join(difflib.unified_diff(old.decode().splitlines(True),source['kernel.csl'].decode().splitlines(True),fromfile='strict-parent/kernel.csl',tofile='strict-progress/kernel.csl')).encode()
 record=copy.deepcopy(parent)
 for key in ('source_review_manifest_sha256','source_review_files','reviewed_diffs','freeze_test_source','pre_generation_tests','selective_source_test_capture_sha256','deriver','kernel_template'):
  record.pop(key,None)
 record.update(schema=SCHEMA,status='PASS_LOCAL_SOURCE_GENERATION_ONLY',sources={n:ident(v) for n,v in source.items()},
  source_parent_manifest_sha256=PARENT_SHA,source_parent_sources=parent['sources'],changed_source_files=['kernel.csl'],unchanged_source_file_count=1003,
  solver_math=ident(fragment),generator=ident(read(Path(__file__))),source_test=ident(read(HERE/'test_source.py')),pre_generation_tests=ident(test_capture),
  source_math_byte_identical_except_one_truthful_comment=False,scientific_source_recovers_exact_parent_after_removing_markers=True,
  simulator_progress=dict(prefix='QFP R',root=[39,24],events=EVENTS,maximum_normal_path_markers=MAX_MARKERS,
   maximum_H_calls=400,maximum_completed_updates=200,maximum_checkpoint_decisions=200,
   H_encoding='2*epoch+logical_mode',checkpoint_encoding='4*count+decision;0restart,1online_candidate,2cap,3zero_rhs_nonacceptance',
   eta_encoding='events6/7 contain existing pilot_scalars[4] low/high16 bits; no new FP arithmetic',
   prior_printer_kernel_sha256=PROVEN_SHA,new_numeric_arrays=0,physical_execution_supported=False),
  instrumentation_timing_overhead_unmeasured=True,unmodified_performance_comparison_qualified=False,
  native_execution=False,native_fullsolve_accepted=False,full_solver_qualified=False,performance_claimed=False,fit_proven=False,
  simulator_marker_log_alone_is_not_numerical_acceptance=True,compiled_memory_requires_independent_measurement=True)
 files={'source/'+n:v for n,v in source.items()}|extras|{'changes.diff':diff,'parent-manifest.json':raw}
 files['manifest.json']=(json.dumps(record,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
 return record,files
def generate():
 out=HERE/'candidate-v1';need(not out.exists(),'Exclusive new candidate')
 capture=read(HERE/'tests-v1/result.json');test=json.loads(capture)
 need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Bounded source tests pass')
 record,files=packet(capture);out.mkdir()
 for name,raw in files.items():
  path=out/name;path.parent.mkdir(parents=True,exist_ok=True)
  with path.open('xb') as stream:stream.write(raw)
 need({p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}==set(files),'Closed generated candidate')
 need(all(read(out/n)==v for n,v in files.items()),'Exact saved candidate')
 parent_packet()
 print(json.dumps(dict(status='PASS_STRICT_PROGRESS_SOURCE_ONLY',manifest=ident(files['manifest.json']),sources=1004,changed=['kernel.csl'],
  maximum_normal_path_markers=MAX_MARKERS,compiler_invocations=0,runtime_sessions=0),indent=2))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--generate',required=True,action='store_true');ap.parse_args();generate()
