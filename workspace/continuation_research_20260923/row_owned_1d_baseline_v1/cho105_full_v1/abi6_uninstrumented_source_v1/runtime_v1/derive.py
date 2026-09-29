"""Additive uninstrumented ABI6 runtime; no compile, fixture or operation creation."""
import ast,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
CHO=HERE.parents[1]
OLD=CHO/'runtime_tools/abi6'
PREPARATION=CHO/'runtime_control_abi6_v3/preparation.json'
PREPARATION_SHA='a6537bc5c56d3f90b2ed96d8df431a01207ebe16cc03b704b58e977d454da473'
ACCEPTED=CHO/'abi6-native-final-audit-v3/result.json'
ACCEPTED_SHA='904b4c0e7d7e62b7cfa20374dd9a7abeb6de6579647de9f5716ef2ce72cd59cc'
CANDIDATE_SHA='ba325c014398fae2f67e1a1b45cb9c0a8274136730d66dbfdff1059b7b3037b8'
KERNEL_SHA='175545bcef8d613e413a4bbef711cbb730c4dbfdb43ab7e8104ccb64e974b4bf'
NAMES=('audit.py','contract.py','driver.py','check_session.py','prepare_fixture.py','finalize.py',
 'test_audit.py','test_runtime.py','native_reduce_model.py','detached.py','lifecycle.py','collector.py',
 'prepare_outer_v3.py','finalize_outer_v3.py')
def need(v,s):
 if not v:raise ValueError(s)
def identity(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def readpin(p,h):
 b=p.read_bytes();need(identity(b)['sha256']==h,'Pinned preserved source '+str(p));return b
def original(n):
 r=json.loads(readpin(PREPARATION,PREPARATION_SHA));a=json.loads(readpin(ACCEPTED,ACCEPTED_SHA))
 need(a['status']=='PASS_NATIVE_CHO105_ABI6_SOLVE' and a['all_results_acknowledged'] is True,'Accepted parent ABI6 lineage only')
 b=(OLD/n).read_bytes();need(identity(b)==r['local_qualification'][n]['identity'],'Authenticated accepted runtime '+n);return b
def once(s,a,b):need(s.count(a)==1,'Exact derivative anchor '+a[:90]);return s.replace(a,b,1)
def assignment(s,name,value):
 n=[x for x in ast.parse(s).body if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==name]
 need(len(n)==1,'Single assignment '+name);x=n[0];lines=s.splitlines(True)
 return ''.join(lines[:x.lineno-1])+name+'='+repr(value)+'\n'+''.join(lines[x.end_lineno:])
def function(s,name):return ast.get_source_segment(s,next(x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name==name))
def outputs():
 out={n:original(n).decode() for n in NAMES}
 s=out['audit.py'];s=once(s,"MATRIX=HERE.parents[1]/'source_tools/candidate-abi6-v1/matrix-arrays.npz'","MATRIX=HERE.parent/'candidate-v1/matrix-arrays.npz'")
 s=once(s,'7ce9288dea9049998df6c8dba1a87ad338c811a92eaeff749d557692bfbbf12d',KERNEL_SHA)
 s=once(s,'csr_values=16','csr_values=196');s=once(s,"csr_columns=(16,'u2')","csr_columns=(196,'u2')")
 s=once(s,"a['csr_values'][:,:16].copy()","a['csr_values'].copy()")
 s=once(s,"a['csr_columns'][:,:16].copy()","a['csr_columns'].copy()")
 s=s.replace('Resident initializer prefix ','Complete resident initializer ')
 # The numerical functions and their booleans remain unchanged; the raw/full
 # matrix contract is reported separately, including reported-error outcomes.
 out['audit.py']=s
 s=out['contract.py'];s=assignment(s,'CANDIDATE_SHA',CANDIDATE_SHA);s=assignment(s,'AUDITOR_SHA',identity(out['audit.py'].encode())['sha256'])
 s=once(s,'csr_values=16','csr_values=196');s=once(s,"csr_columns=(16,'u2')","csr_columns=(196,'u2')")
 s=s.replace('cho105-cold-ABI6-input-only-v1','cho105-cold-ABI6-uninstrumented-full-CSR-input-only-v1')
 s=s.replace('Initial CSR prefix ','Initial full CSR ').replace('Final CSR prefix ','Final full CSR ')
 s=once(s,'complete_runtime_matrix_persistence_verified=False','complete_runtime_matrix_persistence_verified=True')
 out['contract.py']=s
 s=out['prepare_fixture.py'].replace('and matrix prefixes','and complete matrix').replace('cho105-cold-ABI6-input-only-v1','cho105-cold-ABI6-uninstrumented-full-CSR-input-only-v1')
 out['prepare_fixture.py']=s
 s=out['driver.py'].replace('PASS_COMPILED_CHO105_ABI6_FULL_SOLVER','PASS_COMPILED_CHO105_ABI6_UNINSTRUMENTED_SOLVER')
 s=once(s,'cho105-full-frame0-ABI6-source-v1','cho105-full-frame0-ABI6-uninstrumented-source-v1')
 out['driver.py']=s
 # Runtime driver only records raw data; its unqualified persistence flag stays false.
 # Complete matrix qualification is exclusively the independent raw audit above.
 out['test_audit.py']=out['test_audit.py'].replace('(o,16)','(o,196)').replace("a.HERE.parents[1]/'source_tools/candidate-abi6-v1/source'","a.HERE.parent/'candidate-v1/source'")
 out['test_runtime.py']=out['test_runtime.py'].replace('33880','134680').replace("HERE.parents[1]/'source_tools/candidate-abi6-v1/manifest.json'","HERE.parent/'candidate-v1/manifest.json'")
 s=out['prepare_outer_v3.py']
 for a,b in [("OUT=HERE.parents[1]/'runtime_control_abi6_v3'","OUT=HERE.parent/'runtime_control_v1'"),
  ("COMPILE_BASE=HERE.parents[1]/'compile_tools/abi6'","COMPILE_BASE=HERE.parent/'compile_control_v1'"),
  ('qeq-cho105-abi6-full-compile-v1-20260923','qeq-cho105-abi6-uninstrumented-compile-v1-20260923'),
  ('/home/ubuntu/qeq-cho105-abi6-full-20260923-compile-v1','/home/ubuntu/qeq-cho105-abi6-uninstrumented-20260923-compile-v1'),
  ('qeq-cho105-abi6-full-runtime-v3-20260923','qeq-cho105-abi6-uninstrumented-runtime-v1-20260923'),
  ('/home/ubuntu/qeq-cho105-abi6-full-20260923-runtime-v3','/home/ubuntu/qeq-cho105-abi6-uninstrumented-20260923-runtime-v1'),
  ('PASS_CHO105_ABI6_FULL_TERMINAL_READBACK_ONLY','PASS_CHO105_ABI6_UNINSTRUMENTED_TERMINAL_READBACK_ONLY'),
  ("SCHEMA='cho105-abi6-full-runtime-v3'","SCHEMA='cho105-abi6-uninstrumented-runtime-v1'")]:s=once(s,a,b)
 anchor="result.update(status='PASS_EXACT_CHO105_COMPILE_AND_ACK'"
 insert="record=read(COMPILE_BASE/'derivation.json')['predecessor']\n    need(deriver.predecessor(record['receipt_sha256'])==record,'Exact uninstrumented source/compiler ancestry')\n    "
 s=once(s,anchor,insert+anchor)
 # Both compile/ELF calls receive the full five-key metadata; no 2-key simplification.
 need("elf.inspect_build(COMPILED/'build',c.PARAMS" in s,'Five-key local ELF replay')
 s=once(s,"\"old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/cho105_full_v1/compile_tools/abi\"+str(ABI)+\"'\"",
  '"old=WORKSPACE/\'continuation_research_20260923/row_owned_1d_baseline_v1/cho105_full_v1/abi6_uninstrumented_source_v1/compile_control_v1\'"')
 s=once(s,"'WORKSPACE=HERE.parents[3]'","'WORKSPACE=HERE.parents[4]'")
 s=once(s,'"COMPILE=HERE.parent/\'compile_tools/abi"+str(ABI)+"\'"','"COMPILE=HERE.parent/\'compile_control_v1\'"')
 s=once(s,'"CANDIDATE=HERE.parent/\'source_tools/candidate-abi"+str(ABI)+"-v1\'"','"CANDIDATE=HERE.parent/\'candidate-v1\'"')
 s=once(s,'"TRANSPORT = HERE.parents[3] /"','"TRANSPORT = HERE.parents[4] /"')
 s=once(s,"b'cho105-abi6-full-runtime-v3'","SCHEMA.encode()")
 # New controls are one directory deeper; the source collector's existing parents[3] is right.
 old="s=replace(s,\"Path(__file__).resolve().parents[3]/'strict_full_progress_compile_v1/collector.py'\",\"Path(__file__).resolve().parents[2]/'strict_full_progress_compile_v1/collector.py'\")"
 s=once(s,old,"need(\"Path(__file__).resolve().parents[3]/'strict_full_progress_compile_v1/collector.py'\" in s,'Same-depth collector path')")
 begin=s.index("    names=('prepare_outer_v3.py'");end=s.index('    qualified={}',begin)
 s=s[:begin]+"    qp=qualification_paths()\n"+s[end:]
 extra='''def qualification_paths():
    import derive
    paths={n:HERE/n for n in ('derive.py','audit.py','contract.py','driver.py','check_session.py','finalize.py','prepare_fixture.py','prepare_outer.py','finalize_outer.py','native_reduce_model.py','detached.py','lifecycle.py','collector.py','test_audit.py','test_runtime.py','test_derivation.py','validate_actual.py','PROTOCOL.md')}
    paths['runtime-tests']=HERE/'tests-v2/result.json'
    paths['all-tests-source']=HERE/'test_all.py'
    paths['actual-ELF-preflight-harness']=HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v3/real_remote_main.py'
    paths['accepted-parent-preparation']=derive.PREPARATION
    paths['accepted-parent-audit']=derive.ACCEPTED
    old=read(derive.PREPARATION)
    for n,record in old['local_qualification'].items():
        path=Path(record['path']);need(identity(path.read_bytes())==record['identity'],'Preserved parent qualification '+n)
        paths['parent-'+n]=path
    for n in ('derive.py','derivation.json','preparation.json','acknowledgement-v1/result.json','attempt-v1/result.json'):
        paths['actual-compile-'+n]=COMPILE_BASE/n
    paths.update(detached.qualification_paths())
    return paths


'''
 s=once(s,'def prepare(receipt,runtime_seconds,fixture_sha):',extra+'def prepare(receipt,runtime_seconds,fixture_sha):')
 out['prepare_outer.py']=s;del out['prepare_outer_v3.py']
 s=out['finalize_outer_v3.py'].replace('import prepare_outer_v3 as p','import prepare_outer as p')
 s=once(s,"out=p.HERE.parents[1]/'abi6-native-final-audit-v3'","out=p.HERE.parent/'native-final-audit-v1'")
 s=s.replace('CHO105_ABI6_', 'CHO105_ABI6_UNINSTRUMENTED_')
 s=once(s,'progress_instrumented=True','progress_instrumented=False')
 s=once(s,'actual_progress_root=[6,4],inherited_source_manifest_progress_root_metadata=[39,24],','QFP_progress_required=False,whole_trajectory_replayed=False,')
 s=once(s,"status,accepted=classify(local)","status,accepted=classify(local)\n        result['complete_runtime_matrix_persistence_verified']=local['session']['complete_runtime_matrix_persistence_verified']")
 s=s.replace('cold ABI6 solve:', 'cold uninstrumented ABI6 solve:')
 out['finalize_outer.py']=s;del out['finalize_outer_v3.py']
 out['lifecycle.py']=out['lifecycle.py'].replace('one_cold_CHO105_ABI6_progress_solve','one_cold_CHO105_ABI6_uninstrumented_solve')
 for n,s in out.items():compile(s,n,'exec')
 return {n:s.encode() for n,s in out.items()}
def generate():
 out=outputs();need(not any((HERE/n).exists() for n in out),'Fresh additive runtime source')
 for n,b in out.items():
  with (HERE/n).open('xb') as f:f.write(b)
 diff=''
 for n,b in out.items():
  oldname={'prepare_outer.py':'prepare_outer_v3.py','finalize_outer.py':'finalize_outer_v3.py'}.get(n,n)
  diff+=''.join(difflib.unified_diff(original(oldname).decode().splitlines(True),b.decode().splitlines(True),fromfile='accepted-ABI6/'+oldname,tofile='uninstrumented/'+n))
 with (HERE/'changes.diff').open('x') as f:f.write(diff)
 result=dict(status='PASS_SOURCE_DERIVATION_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,parent_accepted_audit_sha256=ACCEPTED_SHA,
  sources={n:identity(b) for n,b in out.items()},network_connections=0,SDK_sessions=0,new_fixtures=0)
 with (HERE/'derivation.json').open('x') as f:json.dump(result,f,indent=2)
 print(json.dumps(result,indent=2))
if __name__=='__main__':generate()
