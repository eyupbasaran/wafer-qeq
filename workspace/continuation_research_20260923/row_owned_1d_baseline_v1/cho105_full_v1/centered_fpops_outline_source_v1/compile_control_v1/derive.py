"""Two fixed centered scalar-helper compiler variants; no runtime or remote action."""
import argparse,ast,contextlib,hashlib,importlib.util,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent;CHO=SOURCE.parent
PARENT=CHO/'centered_auxiliary_source_v1/compile_control_v1'
PARENT_SHA='9947a2fab09c0d5661bbd5978dfd93915b8c7a8a77596188b599d4f42b923bce'
PRIOR=PARENT
PRIOR_RECEIPT='5146d47744ec9e0f227c4256618aa609cbf97839b67066fcdd43064952db7da8'
PRIOR_JOB='qeq-cho105-centered-auxiliary-compile-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-cho105-centered-auxiliary-20260923-compile-v1'
PRIOR_STATUS='PASS_COMPILED_CHO105_CENTERED_AUXILIARY'
CENTERED_MANIFEST='8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb'
TOOLS=CHO/'centered_helper_outline_tools_v1'
VARIANTS={
 'centered_checked_outline_source_v1':dict(tag='centered-checked-outline',variant='A',
  manifest='36d737d626d185d9fe399be65fb95b3023261a8be07757ed74f61c0bcd883f20',
  preview='41f8d13980a846ad4c5e84d8d892498fe9a67881300dc4ed323df57835d42187',
  schema='cho105-centered-checked-outline-source-v1',status='PASS_COMPILED_CHO105_CENTERED_CHECKED_OUTLINE',
  kernel='176eb2bd70a3191fecb80718df8b56822cfdf7f44d3ccc2dd3d555a337fcfb97',functions=['checked']),
 'centered_fpops_outline_source_v1':dict(tag='centered-fpops-outline',variant='B',
  manifest='75df98194c897b304d81012c5f8f39637b253b9cc601c9d1f1512ead5c3d471e',
  preview='ade460e1222b978b2a538a4f7ee83d2cafaae122afb0942a045d48a37386db24',
  schema='cho105-centered-fpops-outline-source-v1',status='PASS_COMPILED_CHO105_CENTERED_FPOPS_OUTLINE',
  kernel='77e56b1be2d6ce56f69869fb27134347acdb3c54a3f3a513340b96b55951b530',functions=['fp_add','fp_mul'])}
V=VARIANTS[SOURCE.name]
CANDIDATE_SHA=V['manifest'];STATUS=V['status']
JOB='qeq-cho105-'+V['tag']+'-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-cho105-'+V['tag']+'-20260923-compile-v1'
SCHEMA='cho105-'+V['tag']+'-compile-v1'
BOUNDS=dict(compile_seconds=600,runner_seconds=780,outer_seconds=840,transport_seconds=1200,deadline_seconds=1800)

def need(value,label):
 if not bool(value):raise ValueError(label)

def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def load(path,name,pin=None):
 raw=Path(path).read_bytes()
 if pin:need(ident(raw)['sha256']==pin,'Pinned source '+str(path))
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
@contextlib.contextmanager
def bind(name,module):
 old=sys.modules.get(name);sys.modules[name]=module
 try:yield
 finally:
  if old is None:sys.modules.pop(name,None)
  else:sys.modules[name]=old

def base():return load(PARENT/'derive.py','helper_outline_frozen_centered_deriver',PARENT_SHA)

def context(module):
 for name in ('HERE','SOURCE','CHO','CANDIDATE_SHA','PRIOR_JOB','PRIOR_NAMESPACE','JOB','NAMESPACE','SCHEMA','STATUS'):
  setattr(module,name,globals()[name])
 module.V=dict(V,policy='centered first-projection cached chi',outlined=False,added=0)
 return module

def source_contract():
 p=context(base());s=p.source_contract()
 old="need(candidate['immediate_parent_candidate']['manifest_sha256']=='193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946','Exact uncentered source ancestry')"
 new="need(candidate['immediate_parent_candidate']['manifest_sha256']=="+repr(CENTERED_MANIFEST)+",'Exact common centered source ancestry')"
 need(s.count(old)==1,'One immediate-parent source constraint');s=s.replace(old,new)
 s+=("    need(candidate['helper_outline_variant']=="+repr(V['variant'])+
     " and candidate['outlined_scalar_helpers']=="+repr(V['functions'])+
     " and candidate['reviewed_preview_manifest_sha256']=="+repr(V['preview'])+",'Exact reviewed qualifier-only hypothesis')\n"+
     "    need(candidate['maximum_compute_text_saving_target_bytes']==6144 and candidate['maximum_variant_count']==2"+
     " and candidate['non_cumulative_same_parent'] is True,'Fixed two-way capacity hypothesis')\n")
 return s

def configured():
 p=context(base());p.source_contract=source_contract
 return p

def bootstrap_source():
 raw,contract=configured().bootstrap_source()
 need(contract['outer_seconds']==1440,'Inherited bounded compiler supervisor')
 need(raw.count("'outer_seconds': 1440")==1 and raw.count('child.wait(timeout=1440)')==1,'Exact supervisor bound occurrences')
 raw=raw.replace("'outer_seconds': 1440","'outer_seconds': 840").replace('child.wait(timeout=1440)','child.wait(timeout=840)')
 contract=dict(contract,outer_seconds=840)
 compile(raw,'helper-outline-detached-bootstrap','exec')
 return raw,contract

def outputs():
 made=configured().outputs()
 remote=made['remote.py'].decode()
 for old,new in ((1200,600),(1380,780),(1440,840),(1800,1200),(2400,1800)):
  key={1200:'compile_seconds',1380:'runner_seconds',1440:'outer_seconds',1800:'transport_seconds',2400:'deadline_seconds'}[old]
  need(remote.count(key+'='+str(old))==1,'Exact compiler bound '+key)
  remote=remote.replace(key+'='+str(old),key+'='+str(new),1)
 need(remote.count("'outer_seconds': 1440")==1,'Exact remote supervisor bound')
 remote=remote.replace("'outer_seconds': 1440","'outer_seconds': 840")
 remote=remote.replace('One bounded ABI5 full-P2 source compile; no solver runtime.','One bounded centered ABI8 helper-outline compile; no solver runtime.')
 made['remote.py']=remote.encode()
 life=made['lifecycle.py'].decode()
 need(life.count('time.time()+1440+180')==1,'Exact local deadline reservation')
 made['lifecycle.py']=life.replace('time.time()+1440+180','time.time()+840+180').encode()
 text=made['control.py'].decode().replace(
  '# Exact acknowledged uncentered ABI8 compile and component qualification are preserved; this operation only compiles the isolated variant.',
  '# Exact acknowledged centered ABI8 compile and component qualification are preserved; this operation only compiles one fixed helper-outline variant.')
 made['control.py']=text.encode()
 for name,raw in made.items():
  compile(raw,name,'exec')
  for value in re.findall(rb"['\"]([0-9a-f]{60,66})['\"]",raw):need(len(value)==64,'Exact64-hex constant '+name)
 return made

def predecessor(receipt):
 need(receipt==PRIOR_RECEIPT,'Exact successful centered parent compile required')
 p=base();stored=read(PARENT/'derivation.json')['predecessor']
 need(p.predecessor(stored['receipt_sha256'])==stored,'Preserved uncentered/component ancestry')
 c=load(PARENT/'control.py','helper_outline_parent_control')
 with bind('derive',p):files,ancestry=c.payload()
 need(ancestry==stored,'Actual centered package predecessor')
 intent=read(PARENT/'attempt-v1/intent.json')['manifest']
 need(intent['files']=={name:ident(raw) for name,raw in files.items()},'Exact parent compiled package')
 result=read(PARENT/'attempt-v1/result.json')
 need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==receipt,'Closed centered compile retrieval')
 proof=c.t.verify_return(PARENT/'attempt-v1/retrieved',intent,PRIOR_JOB,
  dict(job=PRIOR_JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))
 need(proof['receipt_sha256']==receipt and proof['operation_returncode']==0 and proof['operation']['status']==PRIOR_STATUS,'Successful centered compiler custody')
 ack=read(PARENT/'acknowledgement-v1/result.json')
 wanted=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=PRIOR_JOB,returncode=0,
  ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,
  acknowledged_operation_status=PRIOR_STATUS,acknowledged_operation_returncode=0,acknowledged_runtime_sessions=0,
  shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None)
 for name,value in wanted.items():need(type(ack.get(name)) is type(value) and ack[name]==value,'Exact centered ACK '+name)
 retrieved=PARENT/'attempt-v1/retrieved'
 eg=load(retrieved/'elf_gate.py','helper_outline_parent_elf');ig=load(retrieved/'elf_initializers.py','helper_outline_parent_csr')
 params=dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196)
 need(eg.inspect_build(retrieved/'build',params,fabric_width=14,offset_x=4,offset_y=1)==read(retrieved/'memory.json'),'Complete centered ELF/memory proof')
 need(ig.inspect_build(retrieved/'build',read(retrieved/'initializer-manifest.json'))==read(retrieved/'initialized-memory.json'),'All35 centered CSR initializer proof')
 names=('preparation.json','derivation.json','attempt-v1/intent.json','attempt-v1/result.json','attempt-v1/retrieved/retrieval-manifest.json','acknowledgement-v1/result.json')
 return dict(receipt_sha256=receipt,job=PRIOR_JOB,remote_namespace=PRIOR_NAMESPACE,operation_status=PRIOR_STATUS,
  known_terminated=True,exact_ACK_verified=True,component_qualified=True,compiler_succeeded=True,full_solver_science_pass_required=False,
  final_shutdown_requested=False,component_qualification=stored,local_evidence={name:ident((PARENT/name).read_bytes()) for name in names})

def passed(path):
 value=read(path);need(value['passed'] is True and value['known_terminated'] is True and value['returncode']==0 and value['failure'] is None,'Bounded local qualification '+str(path))

def qualification_paths():
 paths={name:HERE/name for name in ('derive.py','test_derive.py','test_integration.py','READINESS.md','lifecycle.py','collector.py','elf_initializers.py','tests-v1/result.json')}
 paths.update({'parent-centered-compile-deriver':PARENT/'derive.py','candidate-manifest':SOURCE/'candidate-v1/manifest.json',
  'candidate-freeze-capture':SOURCE/'prepare-capture-v1/result.json','candidate-freezer':TOOLS/'freeze_reviewed.py',
  'candidate-source-tests':TOOLS/'tests-v1/result.json','candidate-freezer-tests':TOOLS/'freezer-tests-v2/result.json'})
 for path in (TOOLS/'tests-v1/result.json',TOOLS/'freezer-tests-v2/result.json',SOURCE/'prepare-capture-v1/result.json'):passed(path)
 candidate=read(SOURCE/'candidate-v1/manifest.json')
 for name,pin in candidate['local_qualification_files'].items():
  path=SOURCE/name;need(ident(path.read_bytes())==pin,'Exact frozen candidate qualification '+name);paths['variant-'+name]=path
 prior=base().qualification_paths()
 for name in ('qualified-deadline-adapter','qualified-detached-source','actual-disconnect-test','parent-initializer'):paths[name]=prior[name]
 if (HERE/'derivation.json').exists():
  admission=read(HERE/'derivation.json');need(admission['candidate_manifest_sha256']==CANDIDATE_SHA,'Frozen generator candidate')
  for name,pin in admission['adapter_qualification'].items():
   need(ident((HERE/name).read_bytes())==pin,'Frozen adapter qualification '+name);paths['adapter-proof-'+name]=HERE/name
  paths['frozen-generator-admission']=HERE/'derivation.json'
 return paths

def generate(receipt):
 proof=predecessor(receipt)
 for name in ('tests-v1/result.json','integration-tests-v1/result.json'):passed(HERE/name)
 made=outputs()
 need(not any((HERE/name).exists() for name in (*made,'derivation.json','preparation.json')),'Fresh operational compiler controls')
 for name,raw in made.items():
  with (HERE/name).open('xb') as stream:stream.write(raw)
 with (HERE/'derivation.json').open('x') as stream:json.dump(dict(status='PASS_DEFERRED_CENTERED_HELPER_OUTLINE_COMPILE_SOURCE_ONLY',
  candidate_manifest_sha256=CANDIDATE_SHA,predecessor=proof,outputs={name:ident(raw) for name,raw in made.items()},
  adapter_qualification={name:ident((HERE/name).read_bytes()) for name in ('derive.py','test_derive.py','test_integration.py','tests-v1/result.json','integration-tests-v1/result.json')},
  compiler_calls=0,runtime_sessions=0),stream,indent=2)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--parent-compile-receipt',required=True);generate(parser.parse_args().parent_compile_receipt)

