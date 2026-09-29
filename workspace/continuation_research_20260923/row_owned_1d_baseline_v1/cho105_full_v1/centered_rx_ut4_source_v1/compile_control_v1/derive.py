"""Deferred compile-only adapter for the identical RX-UT4 correctness patch."""
import argparse,ast,contextlib,hashlib,importlib.util,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent;CHO=SOURCE.parent
CONFIG={
 'abi6_rx_ut4_source_v1':dict(parent='abi6_uninstrumented_source_v1',tag='abi6-rx-ut4',
  deriver='a8ebb9695b35ff0b84e56e306c34cefbd671812ee5b7b7b7b2165ee094360602',
  receipt='138d60653f92a098bc189bb8b6c29040dc4618edbe2a37fdfcf4239258f25be7',
  status='PASS_COMPILED_CHO105_ABI6_RX_UT4',variant='abi6'),
 'centered_rx_ut4_source_v1':dict(parent='centered_auxiliary_source_v1',tag='centered-rx-ut4',
  deriver='9947a2fab09c0d5661bbd5978dfd93915b8c7a8a77596188b599d4f42b923bce',
  receipt='5146d47744ec9e0f227c4256618aa609cbf97839b67066fcdd43064952db7da8',
  status='PASS_COMPILED_CHO105_CENTERED_RX_UT4',variant='centered')}
V=CONFIG[SOURCE.name];PARENT=CHO/V['parent']/'compile_control_v1';PRIOR=PARENT
PRIOR_RECEIPT=V['receipt'];STATUS=V['status']
JOB='qeq-cho105-'+V['tag']+'-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-cho105-'+V['tag']+'-20260923-compile-v1'
SCHEMA='cho105-'+V['tag']+'-compile-v1'
def need(v,s):
 if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(p):return json.loads(Path(p).read_bytes())
def load(p,name,pin=None):
 raw=Path(p).read_bytes()
 if pin:need(ident(raw)['sha256']==pin,'Pinned module '+str(p))
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;exec(compile(raw,str(p),'exec'),m.__dict__);return m
@contextlib.contextmanager
def bind(name,module):
 old=sys.modules.get(name);sys.modules[name]=module
 try:yield
 finally:
  if old is None:sys.modules.pop(name,None)
  else:sys.modules[name]=old
def parent():return load(PARENT/'derive.py','rx_ut4_parent_'+V['variant'],V['deriver'])
p0=parent();PRIOR_JOB=p0.JOB;PRIOR_NAMESPACE=p0.NAMESPACE;OLD_STATUS=p0.STATUS
CANDIDATE_SHA=ident((SOURCE/'candidate-v1/manifest.json').read_bytes())['sha256'] if (SOURCE/'candidate-v1/manifest.json').is_file() else None

def candidate():
 need(CANDIDATE_SHA is not None,'Actual frozen corrected candidate required')
 m=read(SOURCE/'candidate-v1/manifest.json')
 need(ident((SOURCE/'candidate-v1/manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Frozen corrected candidate identity')
 path=CHO/'cho_rx_ut4_source_v1'
 d=load(path/'derive.py','rx_ut4_source_deriver')
 with bind('derive',d):f=load(path/'freeze_reviewed.py','rx_ut4_freezer')
 expected,files=f.packet(V['variant'],f.REVIEWS[V['variant']])
 expected['freezer_tests']=f.passed(path/'freezer-tests-v1/result.json')
 need(m==expected,'Actual candidate equals complete reviewed deterministic freezer output')
 for n,raw in files.items():need((SOURCE/'candidate-v1'/n).read_bytes()==raw,'Exact candidate file '+n)
 return m
def bootstrap_source():
 text,transport=parent().bootstrap_source()
 need(OLD_STATUS in text,'Actual parent bootstrap status')
 text=text.replace(OLD_STATUS,STATUS);compile(text,'rx-ut4-detached-bootstrap','exec');return text,transport
def assignment(s,name,value):
 ns=[n for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 need(len(ns)==1,'Unique assignment '+name);old=ast.get_source_segment(s,ns[0]);return s.replace(old,name+'='+value,1)
def contract(s,cm,pm):
 n=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='verify_sources_contract')
 old=ast.get_source_segment(s,n);new=old
 for a,b in [(pm['schema'],cm['schema']),(pm['sources']['kernel.csl']['sha256'],cm['sources']['kernel.csl']['sha256']),
             (str(pm['sources']['kernel.csl']['bytes']),str(cm['sources']['kernel.csl']['bytes'])),
             (pm['immediate_parent_candidate']['manifest_sha256'],cm['immediate_parent_candidate']['manifest_sha256'])]:
  need(new.count(a)==1,'Exact source-contract anchor '+a);new=new.replace(a,b)
 new+="\n    need(candidate['microthread_correction']=="+repr(cm['microthread_correction'])+",'Identical RX-UT4 correction only')\n"
 return s.replace(old,new,1)
def outputs():
 cm=candidate();pm=read(CHO/V['parent']/'candidate-v1/manifest.json');prep=read(PARENT/'preparation.json')
 names=('control.py','remote.py','lifecycle.py','collector.py','elf_initializers.py')
 pins={n:(prep['control'] if n=='control.py' else prep['files'][n] if n=='remote.py' else prep['local_qualification'][n]) for n in names}
 made={}
 for n in names:
  raw=(PARENT/n).read_bytes();need(ident(raw)==pins[n],'Actual prepared parent source '+n);s=raw.decode()
  if n in ('control.py','remote.py','lifecycle.py'):
   s=s.replace(OLD_STATUS,STATUS).replace(parent().SCHEMA,SCHEMA)
   s=assignment(s,'CANDIDATE_SHA',repr(CANDIDATE_SHA)) if n in ('control.py','remote.py') else s
   if n=='control.py':
    s=assignment(s,'CANDIDATE','Path('+repr(str(SOURCE.resolve()))+')')
    s=assignment(s,'PRIOR_JOB',repr(PRIOR_JOB));s=assignment(s,'PRIOR_NAMESPACE',repr(PRIOR_NAMESPACE))
    s=contract(s,cm,pm)
   elif n=='remote.py':
    s=assignment(s,'JOB',repr(JOB));s=assignment(s,'NAMESPACE',repr(NAMESPACE));s=contract(s,cm,pm)
  made[n]=s.encode();compile(s,n,'exec')
  for val in re.findall(rb"['\"]([0-9a-f]{60,66})['\"]",made[n]):need(len(val)==64,'64digit identity '+n)
 return made
def predecessor(receipt):
 need(receipt==PRIOR_RECEIPT,'Exact successful corresponding parent compile')
 p=parent();c=load(PARENT/'control.py','rx_parent_control_'+V['variant'])
 with bind('derive',p):files,ancestry=c.payload()
 intent=read(PARENT/'attempt-v1/intent.json')['manifest']
 need(intent['files']=={n:ident(raw) for n,raw in files.items()},'Exact preserved parent package')
 result=read(PARENT/'attempt-v1/result.json')
 need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==receipt,'Actual closed parent retrieval')
 proof=c.t.verify_return(PARENT/'attempt-v1/retrieved',intent,PRIOR_JOB,dict(job=PRIOR_JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))
 need(proof['receipt_sha256']==receipt and proof['operation_returncode']==0 and proof['operation']['status']==OLD_STATUS,'Successful acknowledged source compile')
 ack=read(PARENT/'acknowledgement-v1/result.json')
 wanted=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=PRIOR_JOB,returncode=0,
  ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,
  acknowledged_operation_status=OLD_STATUS,acknowledged_operation_returncode=0,acknowledged_runtime_sessions=0,
  shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None)
 for n,v in wanted.items():need(type(ack.get(n)) is type(v) and ack[n]==v,'Exact parent ACK '+n)
 r=PARENT/'attempt-v1/retrieved';eg=load(r/'elf_gate.py','rx_parent_elf');ig=load(r/'elf_initializers.py','rx_parent_init')
 params=dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196)
 need(eg.inspect_build(r/'build',params,fabric_width=14,offset_x=4,offset_y=1)==read(r/'memory.json'),'All actual parent ELFs')
 need(ig.inspect_build(r/'build',read(r/'initializer-manifest.json'))==read(r/'initialized-memory.json'),'All actual parent CSR initializers')
 names=('preparation.json','attempt-v1/intent.json','attempt-v1/result.json','attempt-v1/retrieved/retrieval-manifest.json','acknowledgement-v1/result.json')
 return dict(receipt_sha256=receipt,job=PRIOR_JOB,remote_namespace=PRIOR_NAMESPACE,operation_status=OLD_STATUS,
  known_terminated=True,exact_ACK_verified=True,compiler_succeeded=True,source_compile_ancestry=True,
  parent_ancestry=ancestry,final_shutdown_requested=False,local_evidence={n:ident((PARENT/n).read_bytes()) for n in names})
def qualification_paths():
 paths={'parent-'+n:p for n,p in parent().qualification_paths().items()}
 # Preserve the parent's prerequisite names expected by its unchanged prepare().
 for n,p in parent().qualification_paths().items():paths[n]=p
 paths.update({n:HERE/n for n in ('derive.py','test_derive.py','test_integration.py','READINESS.md','lifecycle.py','collector.py','elf_initializers.py','tests-v1/result.json')})
 paths['tests-v1/result.json']=HERE/'tests-v2/result.json'
 common=CHO/'cho_rx_ut4_source_v1'
 paths.update({'candidate-manifest':SOURCE/'candidate-v1/manifest.json','candidate-source-tests':common/'tests-v1/result.json',
  'candidate-prepare-tests':common/'freezer-tests-v1/result.json','candidate-freezer-tests':common/'freezer-tests-v1/result.json',
  'candidate-freeze-capture':common/('freeze-'+V['variant']+'-v1/result.json')})
 cm=candidate()
 for index,(n,pin) in enumerate(cm['local_qualification_files'].items()):
  path=Path(n);need(ident(path.read_bytes())==pin,'Frozen source qualification');paths['rx-source-'+str(index)]=path
 if (HERE/'derivation.json').exists():
  record=read(HERE/'derivation.json')
  for n,pin in record['adapter_qualification'].items():need(ident((HERE/n).read_bytes())==pin,'Frozen compiler adapter');paths['rx-adapter-'+n]=HERE/n
  paths['rx-derivation']=HERE/'derivation.json'
 return paths
def generate(receipt):
 proof=predecessor(receipt);candidate()
 for n in ('tests-v2/result.json','integration-tests-v1/result.json'):
  v=read(HERE/n);need(v.get('passed') is True and v.get('known_terminated') is True and v.get('returncode')==0 and v.get('failure') is None,'Bounded actual adapter tests')
 made=outputs();need(not any((HERE/n).exists() for n in (*made,'derivation.json','preparation.json')),'Fresh operational control source paths')
 for n,raw in made.items():
  with (HERE/n).open('xb') as f:f.write(raw)
 record=dict(status='PASS_DEFERRED_CHO_RX_UT4_COMPILE_SOURCE_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,predecessor=proof,
  outputs={n:ident(raw) for n,raw in made.items()},adapter_qualification={n:ident((HERE/n).read_bytes()) for n in ('derive.py','test_derive.py','test_integration.py','tests-v2/result.json','integration-tests-v1/result.json')},
  compiler_calls=0,runtime_sessions=0)
 with (HERE/'derivation.json').open('x') as f:json.dump(record,f,indent=2)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parent-compile-receipt',required=True);generate(p.parse_args().parent_compile_receipt)
