"""Deferred compile of the isolated ABI6 QFP-removal source; no operations at import."""
import argparse,ast,contextlib,hashlib,importlib.util,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent;CHO=SOURCE.parent
PARENT=CHO/'compile_tools/abi6';PRIOR=PARENT
PINS={'control.py':'b99a33fa7535e2a8633d1cbc2c646f658f9463ba522e7b60ad43f3090076292d',
 'remote.py':'f64afc97557ecde0ab022d1a12f9a93243e8d3d88664d476901817bd877afaf2',
 'lifecycle.py':'011c1f06164bf18ff735df1166d5fa280e8b3897ae8ab48b0e3f08fff5b59c3e',
 'collector.py':'c9228565fd604ceb637b334d8ef03b130d944f57cafc05c941dad14775309d2a',
 'elf_initializers.py':'af710d6d791d173edd4d07eae94702b45d02d6f55ec1715e18fccd5df9135239'}
CANDIDATE_SHA='ba325c014398fae2f67e1a1b45cb9c0a8274136730d66dbfdff1059b7b3037b8'
PARENT_CANDIDATE_SHA='efebf952523537f6e283cb9e55fdac2b38bbb628e3aea7cbc274c1e9cfbbd173'
PRIOR_RECEIPT='3761a879c012e42b6c69374d1a580e0be4a54383f1c9d78109f8172acae63813'
PRIOR_JOB='qeq-cho105-abi6-full-compile-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-cho105-abi6-full-20260923-compile-v1'
JOB='qeq-cho105-abi6-uninstrumented-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-cho105-abi6-uninstrumented-20260923-compile-v1'
SCHEMA='cho105-abi6-uninstrumented-compile-v1'
STATUS='PASS_COMPILED_CHO105_ABI6_UNINSTRUMENTED_SOLVER'
OLD_STATUS='PASS_COMPILED_CHO105_ABI6_FULL_SOLVER'

def need(v,s):
 if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def pinned(path,sha):
 raw=Path(path).read_bytes();need(ident(raw)['sha256']==sha,'Pinned source '+str(path));return raw
def load(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
@contextlib.contextmanager
def bind(name,module):
 old=sys.modules.get(name);sys.modules[name]=module
 try:yield
 finally:
  if old is None:sys.modules.pop(name,None)
  else:sys.modules[name]=old
def parent():
 # The actual prepared parent qualifies this arm-specific deriver and its imports.
 prep=read(PARENT/'preparation.json');pin=prep['local_qualification']['arm-deriver']
 need(ident((PARENT/'derive.py').read_bytes())==pin,'Actual frozen ABI6 arm deriver')
 return load(PARENT/'derive.py','uninstrumented_parent_arm')
def bootstrap_source():
 s,c=parent().bootstrap_source();need(OLD_STATUS in s,'Exact parent bootstrap success classification')
 s=s.replace(OLD_STATUS,STATUS);compile(s,'uninstrumented-compile-bootstrap','exec');return s,c
def replace_assignment(s,name,value):
 nodes=[n for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 need(len(nodes)==1,'Unique assignment '+name);old=ast.get_source_segment(s,nodes[0]);return s.replace(old,name+'='+repr(value),1)
def source_contract(s):
 s=s.replace('cho105-full-frame0-ABI6-source-v1','cho105-full-frame0-ABI6-uninstrumented-source-v1')
 node=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='verify_sources_contract')
 old=ast.get_source_segment(s,node)
 tail="\n    need(candidate['QFP_progress_enabled'] is False and candidate['removed_QFP_calls']==12 and candidate['removed_simprint_imports']==1,'Exact progress-removal policy')\n"
 tail+="    need(candidate['sources']['kernel.csl']==dict(bytes=46397,sha256='175545bcef8d613e413a4bbef711cbb730c4dbfdb43ab7e8104ccb64e974b4bf') and candidate['immediate_parent_candidate']['manifest_sha256']=='"+PARENT_CANDIDATE_SHA+"','Reviewed kernel and ancestry')\n"
 return s.replace(old,old+tail,1)
def outputs():
 made={n:pinned(PARENT/n,pin) for n,pin in PINS.items()}
 for n in ('control.py','remote.py','lifecycle.py'):
  s=made[n].decode().replace(OLD_STATUS,STATUS)
  s=s.replace('cho105-abi6-full-compile-v1',SCHEMA)
  if n=='control.py':
   s=replace_assignment(s,'CANDIDATE',str(SOURCE.resolve()))
   # Keep this value a Path, just like the parent compiler.
   s=s.replace('CANDIDATE='+repr(str(SOURCE.resolve())),'CANDIDATE=Path('+repr(str(SOURCE.resolve()))+')',1)
   s=replace_assignment(s,'CANDIDATE_SHA',CANDIDATE_SHA)
   s=replace_assignment(s,'PRIOR_JOB',PRIOR_JOB);s=replace_assignment(s,'PRIOR_NAMESPACE',PRIOR_NAMESPACE)
   need(s.count("directory=CANDIDATE/'candidate-abi6-v1'")==1,'Exact parent candidate path')
   s=s.replace("directory=CANDIDATE/'candidate-abi6-v1'","directory=CANDIDATE/'candidate-v1'")
   s=s.replace('# Exact completed and acknowledged q55 predecessor is preserved; this operation only compiles ABI5.','# Exact acknowledged instrumented ABI6 source/compiler ancestry is preserved; only the uninstrumented variant is compiled.')
   s=source_contract(s)
   anchor="    gate=load(HERE/'elf_initializers.py','cho_initializer_gate');gate.verify_manifest(im)"
   need(s.count(anchor)==1,'Exact local initializer gate')
   s=s.replace(anchor,"    need(set(cm['carried_parent_files'])=={'h32_csr.npz','matrix-arrays.npz','initializer-manifest.json','permutation.npz'},'Closed carried files')\n    for name,pin in cm['carried_parent_files'].items():need(t.item(t.regular_bytes(directory/name))==pin,'Exact carried artifact '+name)\n"+anchor)
  elif n=='remote.py':
   s=s.replace('One bounded ABI5 full-P2 source compile; no solver runtime.','One bounded uninstrumented ABI6 source compile; no solver runtime.')
   s=replace_assignment(s,'JOB',JOB);s=replace_assignment(s,'NAMESPACE',NAMESPACE)
   s=replace_assignment(s,'CANDIDATE_SHA',CANDIDATE_SHA);s=source_contract(s)
  made[n]=s.encode()
 for n,raw in made.items():
  compile(raw,n,'exec')
  for val in re.findall(rb"['\"]([0-9a-f]{60,66})['\"]",raw):need(len(val)==64,'Exact64-digit SHA '+n)
 return made
def predecessor(receipt):
 need(receipt==PRIOR_RECEIPT,'Exact acknowledged instrumented ABI6 compile required')
 p=parent();c=load(PARENT/'control.py','uninstrumented_ancestor_control')
 with bind('derive',p):files,prior=c.payload()
 intent=read(PARENT/'attempt-v1/intent.json')['manifest']
 need(intent['files']=={n:ident(v) for n,v in files.items()},'Original compile package preserved')
 result=read(PARENT/'attempt-v1/result.json')
 need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==receipt,'Actual closed compile retrieval')
 proof=c.t.verify_return(PARENT/'attempt-v1/retrieved',intent,PRIOR_JOB,dict(job=PRIOR_JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))
 need(proof['receipt_sha256']==receipt and proof['operation_returncode']==0 and proof['operation']['status']==OLD_STATUS,'Successful source-parent compiler custody')
 ack=read(PARENT/'acknowledgement-v1/result.json')
 wanted=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=PRIOR_JOB,returncode=0,
  ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,
  acknowledged_operation_status=OLD_STATUS,acknowledged_operation_returncode=0,acknowledged_runtime_sessions=0,
  shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None)
 for n,v in wanted.items():need(type(ack.get(n)) is type(v) and ack[n]==v,'Exact parent ACK '+n)
 root=PARENT/'attempt-v1/retrieved';eg=load(root/'elf_gate.py','ABI6_parent_elf');ig=load(root/'elf_initializers.py','ABI6_parent_initializer')
 params=dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196)
 need(eg.inspect_build(root/'build',params,fabric_width=14,offset_x=4,offset_y=1)==read(root/'memory.json'),'Complete actual parent ELF proof')
 need(ig.inspect_build(root/'build',read(root/'initializer-manifest.json'))==read(root/'initialized-memory.json'),'Complete actual parent CSR proof')
 names=('preparation.json','attempt-v1/intent.json','attempt-v1/result.json','attempt-v1/retrieved/retrieval-manifest.json','acknowledgement-v1/result.json')
 return dict(receipt_sha256=receipt,job=PRIOR_JOB,remote_namespace=PRIOR_NAMESPACE,operation_status=OLD_STATUS,
  known_terminated=True,exact_ACK_verified=True,compiler_succeeded=True,source_compile_ancestry=True,
  prior_runtime_admission=prior,final_shutdown_requested=False,local_evidence={n:ident((PARENT/n).read_bytes()) for n in names})
def qualification_paths():
 paths={n:HERE/n for n in ('derive.py','test_derive.py','test_integration.py','READINESS.md','lifecycle.py','collector.py','elf_initializers.py','tests-v1/result.json')}
 paths['tests-v1/result.json']=HERE/'tests-v3/result.json'
 paths['actual-launch-test-harness']=CHO/'centered_auxiliary_source_v1/compile_control_v1/test_integration.py'
 paths.update({'candidate-manifest':SOURCE/'candidate-v1/manifest.json','candidate-source-tests':SOURCE/'tests-v2/result.json',
  'candidate-prepare-tests':SOURCE/'prepare-tests-v1/result.json','candidate-freeze-capture':SOURCE/'prepare-capture-v1/result.json'})
 for n,pin in read(SOURCE/'candidate-v1/manifest.json')['local_qualification_files'].items():
  path=SOURCE/n;need(ident(path.read_bytes())==pin,'Frozen QFP-removal source '+n);paths['source-'+n]=path
 for n,pin in PINS.items():need(ident((PARENT/n).read_bytes())['sha256']==pin,'Frozen qualified parent '+n);paths['parent-'+n]=PARENT/n
 old=parent().qualification_paths()
 for n in ('qualified-detach-adapter','qualified-detach-parent','real-disconnect-test','abi6-predecessor-correction-test-source','abi6-predecessor-correction-test-result','abi6-predecessor-preserved-source'):paths[n]=old[n]
 if (HERE/'derivation.json').exists():
  proof=read(HERE/'derivation.json')
  for n,pin in proof['adapter_qualification'].items():need(ident((HERE/n).read_bytes())==pin,'Frozen adapter qualification');paths['adapter-'+n]=HERE/n
  paths['generator-admission']=HERE/'derivation.json'
 return paths
def generate(receipt):
 proof=predecessor(receipt);need(ident((SOURCE/'candidate-v1/manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Frozen full source candidate')
 for n in ('tests-v3/result.json','integration-tests-v2/result.json'):
  v=read(HERE/n);need(v['passed'] is True and v['known_terminated'] is True and v['returncode']==0 and v['failure'] is None,'Bounded adapter tests')
 made=outputs();need(not any((HERE/n).exists() for n in (*made,'derivation.json','preparation.json')),'Fresh operational sources')
 for n,raw in made.items():
  with (HERE/n).open('xb') as f:f.write(raw)
 with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_DEFERRED_UNINSTRUMENTED_ABI6_COMPILE_SOURCE_ONLY',
  candidate_manifest_sha256=CANDIDATE_SHA,predecessor=proof,outputs={n:ident(v) for n,v in made.items()},
  adapter_qualification={n:ident((HERE/n).read_bytes()) for n in ('derive.py','test_derive.py','test_integration.py','tests-v3/result.json','integration-tests-v2/result.json')},
  compiler_calls=0,runtime_sessions=0),f,indent=2)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parent-compile-receipt',required=True);generate(p.parse_args().parent_compile_receipt)
