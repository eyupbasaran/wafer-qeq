"""Deferred compile-only variant: exact acknowledged parent compile and component admission."""
import argparse,ast,contextlib,hashlib,importlib.util,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent;CHO=SOURCE.parent
PARENT=CHO/'paired_auxiliary_source_v1/compile_control_v1'
PARENT_SHA='c551c18ecd37206246a129749780c533ca8e4a072d2cf72595627c18f6456fd4'
PRIOR=PARENT
PRIOR_RECEIPT='f9e9115f2f4e8f7c17d45665b505d4b118195b009c8e181a6a54532f8b21ba6e'
PRIOR_JOB='qeq-cho105-paired-auxiliary-compile-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-cho105-paired-auxiliary-20260923-compile-v1'
VARIANTS={
 'centered_auxiliary_source_v1':dict(tag='centered-auxiliary',manifest='8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb',
  schema='cho105-centered-paired-auxiliary-source-v1',status='PASS_COMPILED_CHO105_CENTERED_AUXILIARY',
  kernel='25a61065b1ef7592ea731b0900159129a6290372b5dc26c418d04949e413eb07',policy='centered first-projection cached chi',outlined=False,added=12),
 'outlined_aux_launch_source_v1':dict(tag='outlined-aux-launch',manifest='0cb5d5433f96878d02545f6270a529925b4ff92dd455ba3d7ff0808da30326f4',
  schema='cho105-outlined-uncentered-paired-auxiliary-source-v1',status='PASS_COMPILED_CHO105_OUTLINED_AUX_LAUNCH',
  kernel='ca521d2be6d44e1f57cc819e688202f315f080c1096b355f0e85d0b9b25fe42f',policy='original uncentered chi',outlined=True,added=0)}
V=VARIANTS[SOURCE.name]
CANDIDATE_SHA=V['manifest'];STATUS=V['status']
JOB='qeq-cho105-'+V['tag']+'-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-cho105-'+V['tag']+'-20260923-compile-v1'
SCHEMA='cho105-'+V['tag']+'-compile-v1'
def need(v,s):
 if not bool(v):raise ValueError(s)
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
def base():return load(PARENT/'derive.py','variant_frozen_parent_deriver',PARENT_SHA)
def source_contract():
 p=base();s=p.source_contract();cm=read(SOURCE/'candidate-v1/manifest.json')
 need(ident((SOURCE/'candidate-v1/manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Exact variant candidate')
 s=s.replace('cho105-cold-paired-auxiliary-source-v2',V['schema'])
 old="dict(bytes=51621,sha256='dd9c659be896895f6d02ee65f3aa8e75946b069d27b515be6f32fc3c007d1d94')"
 need(s.count(old)==1,'Exact parent kernel contract')
 s=s.replace(old,repr(cm['sources']['kernel.csl']))
 s=s.replace('Reviewed identifier-corrected ABI8 kernel/layout','Reviewed isolated ABI8 variant kernel/layout')
 s+=("    need(candidate['rhs_policy']=="+repr(V['policy'])+" and candidate['aux_launch_h_outlined'] is "+repr(V['outlined'])+
      " and candidate['added_declared_bytes_per_PE']=="+str(V['added'])+",'Exact isolated variant policy')\n"+
      "    need(candidate['immediate_parent_candidate']['manifest_sha256']=='193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946','Exact uncentered source ancestry')\n")
 return s
def configured():
 p=base()
 for n in ('HERE','SOURCE','CHO','CANDIDATE_SHA','PRIOR_JOB','PRIOR_NAMESPACE','JOB','NAMESPACE','SCHEMA','STATUS'):
  setattr(p,n,globals()[n])
 p.source_contract=source_contract
 return p
def bootstrap_source():return configured().bootstrap_source()
def outputs():
 made=configured().outputs()
 text=made['control.py'].decode()
 old="/cho105_full_v1/paired_auxiliary_source_v1'"
 need(text.count(old)==1,'Exact sibling source path')
 text=text.replace(old,"/cho105_full_v1/"+SOURCE.name+"'")
 need(text.count("directory=CANDIDATE/'candidate-v2'")==1,'Exact candidate root')
 text=text.replace("directory=CANDIDATE/'candidate-v2'","directory=CANDIDATE/'candidate-v1'")
 text=text.replace('# Exact completed and acknowledged q55 predecessor is preserved; this operation only compiles ABI5.',
  '# Exact acknowledged uncentered ABI8 compile and component qualification are preserved; this operation only compiles the isolated variant.')
 made['control.py']=text.encode()
 for name,raw in made.items():
  compile(raw,name,'exec')
  for value in re.findall(rb"['\"]([0-9a-f]{60,66})['\"]",raw):need(len(value)==64,'Exact64-hex constant '+name)
 return made
def predecessor(receipt):
 need(receipt==PRIOR_RECEIPT,'Exact successful parent compile required')
 p=base();stored=read(PARENT/'derivation.json')['predecessor']
 need(p.predecessor(stored['receipt_sha256'])==stored,'Exact qualified paired component ancestry')
 c=load(PARENT/'control.py','variant_parent_compile_control')
 with bind('derive',p):
  files,component=c.payload()
 need(component==stored,'Parent package component proof')
 intent=read(PARENT/'attempt-v1/intent.json')['manifest']
 need(intent['files']=={n:ident(v) for n,v in files.items()},'Exact successful parent package')
 result=read(PARENT/'attempt-v1/result.json')
 need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==receipt,'Closed actual parent compile retrieval')
 proof=c.t.verify_return(PARENT/'attempt-v1/retrieved',intent,PRIOR_JOB,
   dict(job=PRIOR_JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))
 need(proof['receipt_sha256']==receipt and proof['operation_returncode']==0 and proof['operation']['status']=='PASS_COMPILED_CHO105_PAIRED_AUXILIARY','Successful full parent compiler custody')
 ack=read(PARENT/'acknowledgement-v1/result.json')
 want=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=PRIOR_JOB,returncode=0,
  ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,
  acknowledged_operation_status='PASS_COMPILED_CHO105_PAIRED_AUXILIARY',acknowledged_operation_returncode=0,
  acknowledged_runtime_sessions=0,shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None)
 for n,v in want.items():need(type(ack.get(n)) is type(v) and ack[n]==v,'Exact parent ACK '+n)
 retrieved=PARENT/'attempt-v1/retrieved'
 eg=load(retrieved/'elf_gate.py','variant_parent_elf_gate');ig=load(retrieved/'elf_initializers.py','variant_parent_initializer')
 params=dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196)
 need(eg.inspect_build(retrieved/'build',params,fabric_width=14,offset_x=4,offset_y=1)==read(retrieved/'memory.json'),'All parent ELF memory/parameter proof')
 need(ig.inspect_build(retrieved/'build',read(retrieved/'initializer-manifest.json'))==read(retrieved/'initialized-memory.json'),'All parent CSR initializer proof')
 names=('preparation.json','derivation.json','attempt-v1/intent.json','attempt-v1/result.json','attempt-v1/retrieved/retrieval-manifest.json','acknowledgement-v1/result.json')
 return dict(receipt_sha256=receipt,job=PRIOR_JOB,remote_namespace=PRIOR_NAMESPACE,operation_status='PASS_COMPILED_CHO105_PAIRED_AUXILIARY',
  known_terminated=True,exact_ACK_verified=True,component_qualified=True,compiler_succeeded=True,full_solver_science_pass_required=False,
  final_shutdown_requested=False,component_qualification=stored,local_evidence={n:ident((PARENT/n).read_bytes()) for n in names})
def qualification_paths():
 paths={n:HERE/n for n in ('derive.py','test_derive.py','test_integration.py','READINESS.md','lifecycle.py','collector.py','elf_initializers.py','tests-v1/result.json')}
 paths.update({'parent-full-compile-deriver':PARENT/'derive.py','candidate-manifest':SOURCE/'candidate-v1/manifest.json',
  'candidate-source-tests':SOURCE/'tests-v1/result.json','candidate-freezer-tests':SOURCE/'prepare-tests-v1/result.json',
  'candidate-freeze-capture':SOURCE/'prepare-capture-v1/result.json','candidate-freezer':SOURCE/'prepare.py'})
 cm=read(SOURCE/'candidate-v1/manifest.json')
 for n,pin in cm['local_qualification_files'].items():
  path=SOURCE/n;need(ident(path.read_bytes())==pin,'Frozen variant qualification '+n);paths['variant-'+n]=path
 prior=base().qualification_paths()
 for n in ('qualified-deadline-adapter','qualified-detached-source','actual-disconnect-test','parent-initializer'):paths[n]=prior[n]
 # The operational generator requires integration PASS and embeds its exact identity.
 # Tests exercise real preparation before their own result exists.
 if (HERE/'derivation.json').exists():
  admission=read(HERE/'derivation.json')
  need(admission['candidate_manifest_sha256']==CANDIDATE_SHA,'Frozen variant generator admission')
  for n,pin in admission['adapter_qualification'].items():
   need(ident((HERE/n).read_bytes())==pin,'Frozen completed adapter qualification '+n)
   paths['adapter-proof-'+n]=HERE/n
  paths['frozen-generator-admission']=HERE/'derivation.json'
 return paths
def generate(receipt):
 proof=predecessor(receipt)
 for name in ('tests-v2/result.json','integration-tests-v2/result.json'):
  v=read(HERE/name);need(v['passed'] is True and v['known_terminated'] is True and v['returncode']==0 and v['failure'] is None,'Bounded actual adapter qualification '+name)
 made=outputs()
 need(not any((HERE/n).exists() for n in (*made,'derivation.json','preparation.json')),'Fresh operational compile controls')
 for n,raw in made.items():
  with (HERE/n).open('xb') as f:f.write(raw)
 with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_DEFERRED_ISOLATED_ABI8_VARIANT_COMPILE_SOURCE_ONLY',
  candidate_manifest_sha256=CANDIDATE_SHA,predecessor=proof,outputs={n:ident(v) for n,v in made.items()},
  adapter_qualification={n:ident((HERE/n).read_bytes()) for n in ('derive.py','test_derive.py','test_integration.py','tests-v2/result.json','integration-tests-v2/result.json')},
  compiler_calls=0,runtime_sessions=0),f,indent=2)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parent-compile-receipt',required=True);generate(p.parse_args().parent_compile_receipt)
