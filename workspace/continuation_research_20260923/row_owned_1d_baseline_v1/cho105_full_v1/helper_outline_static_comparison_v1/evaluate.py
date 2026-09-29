"""Saved-only, matched35-owner static comparison of the two fixed hypotheses.

No compilation, SDK, solver, SSH or subprocess invocation. ELF symbols describe
stored function extents, not instruction-level attribution or dynamic stack use.
"""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;CHO=HERE.parent
CUSTODY=CHO/'outlined_aux_launch_source_v1/static_comparison_v1/audit.py'
CUSTODY_SHA='d3a4744f6848da1be1a9ab25c0b853c907b13bfa793365a5dbd1d4568a8dda4b'
SYMBOLS=CHO/'auxiliary_symbol_diagnosis_v1/audit_symbols.py'
SYMBOLS_SHA='1a8dd0b86385338a9285f8cb0952afec66b8f422af392bb66b1e7cab80b8d9c9'
DERIVER_SHA='0a3919baf267b8442ae13e5c0334ca222ad46d0f537f2949da80f60490a734c9'
PARENT=CHO/'centered_auxiliary_source_v1/compile_control_v1'
PARENT_RECEIPT='5146d47744ec9e0f227c4256618aa609cbf97839b67066fcdd43064952db7da8'
PARENT_CANDIDATE='8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb'
PARENT_STATUS='PASS_COMPILED_CHO105_CENTERED_AUXILIARY'
PLAN=CHO/'auxiliary_symbol_diagnosis_v1/PLAN.md'
PLAN_SHA='ae0eece92e62dd039a3491dc037d52a73f4232de200f0808ba45d2dd3eb865ea'
VARIANTS={
 'A':('centered_checked_outline_source_v1','36d737d626d185d9fe399be65fb95b3023261a8be07757ed74f61c0bcd883f20','PASS_COMPILED_CHO105_CENTERED_CHECKED_OUTLINE',('checked',)),
 'B':('centered_fpops_outline_source_v1','75df98194c897b304d81012c5f8f39637b253b9cc601c9d1f1512ead5c3d471e','PASS_COMPILED_CHO105_CENTERED_FPOPS_OUTLINE',('fp_add','fp_mul'))}
TRACK={}

def need(ok,label):
 if not ok:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def raw(path):
 path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular audit input '+str(path));value=path.read_bytes();pin=identity(value)
 if path in TRACK:need(TRACK[path]==pin,'Stable reread '+str(path))
 TRACK[path]=pin;return value
def read(path):return json.loads(raw(path))
def load(path,name,pin):
 value=raw(path);need(identity(value)['sha256']==pin,'Pinned audit helper '+str(path))
 module=importlib.util.module_from_spec(importlib.util.spec_from_file_location(name,path))
 sys.modules[name]=module;exec(compile(value,str(path),'exec'),module.__dict__);return module

def normalize_command(command):
 result=list(command);need(result.count('-o')==1 and result.index('-o')+1<len(result),'Single explicit compiler output')
 result[result.index('-o')+1]='<build>';return result

def source_difference(parent,child,functions):
 expected=parent
 for name in functions:
  old=('fn '+name+'(').encode();new=b'noinline '+old
  need(expected.count(old)==1 and new not in expected,'One originally inline helper '+name)
  expected=expected.replace(old,new,1)
 need(child==expected,'Only the predeclared noinline qualifier(s) changed')

def classify(rows):
 need(len(rows)==35 and {x['owner'] for x in rows}==set(range(35)),'Exactly35 distinct matched compute owners')
 old=max(x['parent_text_bytes'] for x in rows);new=max(x['variant_text_bytes'] for x in rows)
 need(old==39316,'Prospectively fixed common-parent maximum text')
 saving=old-new
 return dict(parent_max_compute_text_bytes=old,variant_max_compute_text_bytes=new,
  saved_max_compute_text_bytes=saving,saved_max_compute_text_fraction=saving/old,
  required_saved_max_compute_text_bytes=6144,maximum_variant_text_target_bytes=33172,
  preset_static_target_met=saving>=6144,
  parent_max_compute_low_memory_end=max(x['parent_low_memory_end'] for x in rows),
  variant_max_compute_low_memory_end=max(x['variant_low_memory_end'] for x in rows),
  max_same_owner_text_saving_bytes=max(x['parent_text_bytes']-x['variant_text_bytes'] for x in rows),
  min_same_owner_text_saving_bytes=min(x['parent_text_bytes']-x['variant_text_bytes'] for x in rows))

def symbol_changes(parent,child):
 names=sorted(set(parent)|set(child))
 return {name:dict(parent=parent.get(name),variant=child.get(name)) for name in names if parent.get(name)!=child.get(name)}

def evaluate(variant,receipt_sha,output):
 need(variant in VARIANTS and re.fullmatch('[0-9a-f]{64}',receipt_sha or '') is not None,'Explicit variant and actual receipt SHA')
 output=Path(output).resolve();need(output.parent==HERE.resolve() and not output.exists(),'Fresh local comparison output only')
 need(identity(raw(PLAN))['sha256']==PLAN_SHA,'Fixed precompile6144-byte plan')
 a=load(CUSTODY,'helper_static_custody',CUSTODY_SHA);s=load(SYMBOLS,'helper_static_symbols',SYMBOLS_SHA)
 directory,candidate,status,functions=VARIANTS[variant];base=CHO/directory/'compile_control_v1'
 d=load(base/'derive.py','helper_static_compiler_derive',DERIVER_SHA)
 need(d.CANDIDATE_SHA==candidate and d.V['variant']==variant,'Explicit compiler/candidate association')
 derivation=read(base/'derivation.json');need(derivation['candidate_manifest_sha256']==candidate,'Generated compiler candidate')
 for name,pin in derivation['outputs'].items():need(identity(raw(base/name))==pin,'Frozen generated compiler source '+name)
 for name,pin in derivation['adapter_qualification'].items():need(identity(raw(base/name))==pin,'Frozen compiler qualification '+name)
 need(d.predecessor(PARENT_RECEIPT)==derivation['predecessor'],'Actual acknowledged common-parent compile lineage')
 c=a.module(base/'control.py','helper_static_current_control')
 with d.bind('derive',d):files,prior=c.payload()
 preparation=read(base/'preparation.json')
 need(prior==derivation['predecessor'],'Exact dispatch predecessor')
 for name,path in d.qualification_paths().items():need(identity(raw(path))==preparation['local_qualification'][name],'Every local qualification '+name)
 intent=read(base/'attempt-v1/intent.json')['manifest']
 need(intent['files']=={name:identity(value) for name,value in files.items()} and intent['predecessor']==prior,'Exact dispatched package')
 need(intent['candidate_manifest_sha256']==candidate and intent['bounds']['compile_seconds']==600 and intent['bounds']['outer_seconds']==840,'Fixed candidate and compile cap')
 proof=c.t.verify_return(base/'attempt-v1/retrieved',intent,d.JOB,
  dict(job=d.JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))
 need(proof['receipt_sha256']==receipt_sha and proof['operation']['status']==status,'Explicit successful returned compile')
 ack=read(base/'acknowledgement-v1/result.json')
 need(ack['job']==d.JOB and ack['ssh_known_terminated'] is True,'Exact acknowledged job')
 old=a.admit(PARENT,PARENT_RECEIPT,PARENT_CANDIDATE,PARENT_STATUS)
 new=a.admit(base,receipt_sha,candidate,status)
 need(normalize_command(old['command'])==normalize_command(new['command']),'Same compiler/options except output path')
 need(set(old['candidate']['sources'])==set(new['candidate']['sources']) and len(new['candidate']['sources'])==39,'Same complete39-source tree')
 changed=[name for name in old['candidate']['sources'] if old['candidate']['sources'][name]!=new['candidate']['sources'][name]]
 need(changed==['kernel.csl'],'Exactly one changed source file')
 source_difference(a.raw(old['root']/'source/kernel.csl'),a.raw(new['root']/'source/kernel.csl'),functions)
 need(old['candidate']['carried_parent_files']==new['candidate']['carried_parent_files'],'Same four matrix/ownership artifact identities')
 for name in ('initializer-manifest.json','permutation.npz'):
  need(a.raw(old['root']/name)==a.raw(new['root']/name),'Same remote matrix artifact '+name)
 old_images={x['file']:x for x in old['memory']['images']};new_images={x['file']:x for x in new['memory']['images']}
 old_owners={x['owner']:x for x in old['initialized']['images']};new_owners={x['owner']:x for x in new['initialized']['images']}
 need(set(old_owners)==set(new_owners)==set(range(35)),'Exact35-owner CSR identity map')
 rows=[]
 for owner in range(35):
  x,y=old_owners[owner],new_owners[owner]
  need((x['authored_x'],x['authored_y'],x['payload_sha256'])==(y['authored_x'],y['authored_y'],y['payload_sha256']),'Same owner coordinates and exact CSR payload')
  ob=a.raw(old['root']/'build'/x['file']);nb=a.raw(new['root']/'build'/y['file'])
  os,ns=a.sections(ob),a.sections(nb);of,nf=s.functions(ob),s.functions(nb)
  sections=sorted(set(os)|set(ns))
  allocated_old=old_images[x['file']]['allocated_low_sections'];allocated_new=new_images[y['file']]['allocated_low_sections']
  need(sum(z['bytes'] for z in allocated_old if z['name']=='.text')==os['.text']['bytes'] and
       sum(z['bytes'] for z in allocated_new if z['name']=='.text')==ns['.text']['bytes'],'Total compute .text agrees with ELF allocation')
  rows.append(dict(owner=owner,authored_xy=[x['authored_x'],x['authored_y']],parent_file=x['file'],variant_file=y['file'],
   parent_text_bytes=os['.text']['bytes'],variant_text_bytes=ns['.text']['bytes'],
   parent_low_memory_end=old_images[x['file']]['low_memory_end'],variant_low_memory_end=new_images[y['file']]['low_memory_end'],
   parent_allocated_low_sections=allocated_old,variant_allocated_low_sections=allocated_new,
   CSR_payload_sha256=x['payload_sha256'],text_payload_bytes_identical=os['.text']['payload_sha256']==ns['.text']['payload_sha256'],
   entire_ELF_bytes_identical=ob==nb,changed_ELF_sections={name:dict(parent=os.get(name),variant=ns.get(name)) for name in sections if os.get(name)!=ns.get(name)},
   parent_function_symbols=of,variant_function_symbols=nf,function_symbol_changes=symbol_changes(of,nf)))
 summary=classify(rows)
 old_status=a.read(old['root']/'logs/compile.status.json');new_status=a.read(new['root']/'logs/compile.status.json')
 result=dict(status='PASS_MATCHED_HELPER_OUTLINE_STATIC_COMPARISON',variant=variant,
  parent_receipt_sha256=PARENT_RECEIPT,variant_receipt_sha256=receipt_sha,
  parent_candidate_manifest_sha256=PARENT_CANDIDATE,variant_candidate_manifest_sha256=candidate,
  source_difference=dict(only_file='kernel.csl',noinline_functions=list(functions),other38sources_unchanged=True),
  source_plan_sha256=PLAN_SHA,compiler_arguments_identical_except_output=True,complete_CSR_identity_verified=True,
  **summary,owners=rows,all35_text_payloads_identical=all(x['text_payload_bytes_identical'] for x in rows),
  all35_entire_ELFs_identical=all(x['entire_ELF_bytes_identical'] for x in rows),
  parent_all_images_max_low_memory_end=old['memory']['max_low_memory_end'],variant_all_images_max_low_memory_end=new['memory']['max_low_memory_end'],
  compiler_process_observations=dict(parent_wall_seconds=old_status.get('wall_seconds'),variant_wall_seconds=new_status.get('wall_seconds'),
   scope='Single bounded compiler orchestration durations; not solver or device speed.'),
  symbol_scope='Stored ELF STT_FUNC extents; absent symbols do not measure duplicated code. No instruction disassembly attribution.',
  dynamic_call_ABI_proven=False,dynamic_stack_safety_proven=False,larger_matrix_capacity_proven=False,
  native_solution_acceptance_proven=False,native_timing_qualified=False,performance_claimed=False,
  eligible_for_separate_dynamic_qualification=summary['preset_static_target_met'],maximum_hypotheses=2,
  compiler_invocations=0,SDK_invocations=0,network_connections=0)
 all_inputs=dict(a.TRACK)
 for path,pin in TRACK.items():
  if path in all_inputs:need(all_inputs[path]==pin,'Consistent tracked input')
  all_inputs[path]=pin
 for path,pin in all_inputs.items():need(identity(path.read_bytes())==pin,'Post-audit immutable input '+str(path))
 result['inputs']={str(path):pin for path,pin in all_inputs.items()}
 output.mkdir()
 with (output/'result.json').open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2)
 text=(f"# Fixed helper-outline {variant}: saved static comparison\n\n"
       f"Maximum compute-PE .text: {summary['parent_max_compute_text_bytes']:,} -> {summary['variant_max_compute_text_bytes']:,} bytes. "
       f"Saving: {summary['saved_max_compute_text_bytes']:,} bytes; fixed target: at least6,144 bytes. Target met: {summary['preset_static_target_met']}.\n\n"
       f"Maximum compute-PE allocated low-memory end: {summary['parent_max_compute_low_memory_end']:,} -> {summary['variant_max_compute_low_memory_end']:,} bytes. "
       "All35 owner payloads and exact compiler options were joined; per-owner sections and stored function symbols are in result.json.\n\n"
       "This is a static code-capacity screen. It does not establish dynamic stack/call safety, a larger problem fitting, numerical acceptance or solver speed. "
       "A passing static candidate requires separate native numerical and timing qualification. The two variants are independent changes to the same parent.\n")
 with (output/'RESULT.md').open('x',encoding='utf8') as stream:stream.write(text)
 print(json.dumps({key:value for key,value in result.items() if key not in ('owners','inputs')},indent=2))
 return result

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--variant',choices=VARIANTS,required=True)
 parser.add_argument('--receipt-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
 args=parser.parse_args();evaluate(args.variant,args.receipt_sha256,args.output)
