"""Narrow two-arm runtime rebind; source only, actual new compile remains mandatory."""
import argparse,ast,difflib,hashlib,importlib.util,json,sys,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;CHO=HERE.parent;BASE=CHO.parent
CONFIG={
 'abi6':dict(old='abi6_uninstrumented_source_v1',new='abi6_rx_ut4_source_v1',tag='abi6-rx-ut4',oldtag='abi6-uninstrumented',
  candidate='980f31d7c4a20cee740cd465c346303b972e4757de79a08359976f21c8aed901',
  kernel='f763744c51c773081c3e7a76bb50762a2ae332f944a56065c4c5a3d1281bddde',
  schema='cho105-full-frame0-ABI6-rx-ut4-source-v1',compile_status='PASS_COMPILED_CHO105_ABI6_RX_UT4',
  preparation='5795837194d7939488e4a161d81d7b474b3c70d6d8d95a0e5737f28fcffb9f07',
  final='6484e44ef56503851e35caa63a5cc29fe27365bc6f8009d73f5622878e3a3250'),
 'centered':dict(old='centered_auxiliary_source_v1',new='centered_rx_ut4_source_v1',tag='centered-rx-ut4',oldtag='centered-auxiliary',
  candidate='0d144491f2bac195065d5154e15337738bdfd18d60cdd9b249f24adc4ed1372a',
  kernel='cc9f0876b391fd40148b2dbc47471463456a81f111e37393dd5e76b5197558b9',
  schema='cho105-centered-paired-auxiliary-rx-ut4-source-v1',compile_status='PASS_COMPILED_CHO105_CENTERED_RX_UT4',
  preparation='eaf17f425687511f76af2f5eda99db06699b426a38863d98831488a6ae9ad14e',
  final='914c6b87f4ed1e41ce97fbed25c3534e5102412de1ddbc6261bdf8c1b120808d')}
FATAL_SHA='c74a843328ac598c47d136bf27191659cf063b81e78313f2c9f0b85f793497e2'
FATAL_OUTPUT='b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7'
def need(v,s):
 if not v:raise ValueError(s)
def identity(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def readpin(p,h):
 b=Path(p).read_bytes();need(identity(b)['sha256']==h,'Pinned source '+str(p));return b
def once(s,a,b):need(s.count(a)==1,'Exact anchor '+a[:100]);return s.replace(a,b,1)
def function(s,n):return ast.get_source_segment(s,next(x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name==n))
def replace_function(s,n,new):return once(s,function(s,n),new)
def original(v,n):
 old=CHO/v['old'];p=json.loads(readpin(old/'runtime_control_v1/preparation.json',v['preparation']))
 b=(old/'runtime_v1'/n).read_bytes();records=p['local_qualification']
 matches=[r for r in records.values() if Path(r['path']).resolve()==(old/'runtime_v1'/n).resolve()]
 need(matches and all(r['identity']==identity(b) for r in matches),'Actual prepared parent '+n);return b
def outputs(arm,compile_deriver_sha):
 v=CONFIG[arm];old=CHO/v['old'];target=CHO/v['new'];candidate=json.loads(readpin(target/'candidate-v1/manifest.json',v['candidate']))
 need(candidate['schema']==v['schema'] and candidate['sources']['kernel.csl']['sha256']==v['kernel'],'New candidate truth')
 oldcandidate=json.loads((old/'candidate-v1/manifest.json').read_bytes());old_sha=identity((old/'candidate-v1/manifest.json').read_bytes())['sha256']
 names=['contract.py','driver.py','check_session.py','prepare_fixture.py','finalize.py','prepare_outer.py','finalize_outer.py','validate_actual.py']
 if arm=='abi6':names+=['audit.py','native_reduce_model.py','detached.py','lifecycle.py','collector.py']
 out={n:original(v,n).decode() for n in names}
 out['contract.py']=once(out['contract.py'],old_sha,v['candidate'])
 if arm=='abi6':
  out['audit.py']=once(out['audit.py'],oldcandidate['sources']['kernel.csl']['sha256'],v['kernel'])
  out['contract.py']=once(out['contract.py'],identity(original(v,'audit.py'))['sha256'],identity(out['audit.py'].encode())['sha256'])
 out['driver.py']=once(out['driver.py'],oldcandidate['schema'],v['schema'])
 oldstatus='PASS_COMPILED_CHO105_ABI6_UNINSTRUMENTED_SOLVER' if arm=='abi6' else 'PASS_COMPILED_CHO105_CENTERED_AUXILIARY'
 out['driver.py']=once(out['driver.py'],oldstatus,v['compile_status'])
 p=out['prepare_outer.py']
 p=p.replace(v['oldtag'],v['tag']).replace(v['old']+'/compile_control_v1',v['new']+'/compile_control_v1')
 if arm=='centered':
  p=once(p,oldcandidate['schema'],v['schema'])
  p=once(p,'9947a2fab09c0d5661bbd5978dfd93915b8c7a8a77596188b599d4f42b923bce',compile_deriver_sha)
 # Provenance is source-bound by the actual compile receipt, not a renamed parent ELF.
 p=p.replace('PASS_CHO105_ABI6_UNINSTRUMENTED_TERMINAL_READBACK_ONLY','PASS_CHO105_ABI6_RX_UT4_TERMINAL_READBACK_ONLY').replace('PASS_CHO105_CENTERED_AUXILIARY_TERMINAL_READBACK_ONLY','PASS_CHO105_CENTERED_RX_UT4_TERMINAL_READBACK_ONLY')
 if arm=='abi6':
  needle="deriver=load(COMPILE_BASE/'derive.py','cho_compile_qualified_deriver')"
  p=once(p,needle,"deriver=load(COMPILE_BASE/'derive.py','cho_compile_qualified_deriver',"+repr(compile_deriver_sha)+")")
 q='''def qualification_paths():
    import rebind_support as rb
    paths=rb.qualification_paths(HERE)
    for n in ('derive.py','derivation.json','preparation.json','acknowledgement-v1/result.json','attempt-v1/result.json'):
        paths['actual-compile-'+n]=COMPILE_BASE/n
    return paths'''
 p=replace_function(p,'qualification_paths',q)
 # Apply the reviewed fatal transform after the parent complete source construction.
 anchor='    return result' if arm=='abi6' else '    return made'
 source=function(p,'sources');source=once(source,anchor,"    import rebind_support as rb\n    "+('result' if arm=='abi6' else 'made')+"['process_support.py']=rb.add_fatal("+('result' if arm=='abi6' else 'made')+"['process_support.py'])\n"+anchor)
 p=replace_function(p,'sources',source);out['prepare_outer.py']=p
 f=out['finalize_outer.py'];f=once(f,"def clean_runtime(r):","def clean_runtime(r):\n    p.need('simulator_fatal' in r and r['simulator_fatal'] is None,'Explicit simulator fatal absent')")
 # Comparison is separately recorded; it never substitutes for the new endpoint audit.
 anchor="        p.write(out/'local-terminal-audit.json',local)" if arm=='abi6' else "        p.write(out/'local-terminal-audit.json',local);status,accepted=classify(local)"
 prefix="        import compare_parent\n        result['parent_nonclock_comparison']=compare_parent.compare(retrieved/'output',r['capture'],p.HERE)\n"
 f=once(f,anchor,prefix+anchor)
 f=f.replace('CHO105_ABI6_UNINSTRUMENTED','CHO105_ABI6_RX_UT4').replace('CHO105_ABI8_CENTERED','CHO105_ABI8_CENTERED_RX_UT4')
 out['finalize_outer.py']=f
 out['rebind_support.py']=(HERE/'rebind_support.py').read_text();out['compare_parent.py']=(HERE/'compare_parent.py').read_text()
 out['derive.py']='from pathlib import Path\nimport importlib.util\np=Path(__file__).resolve().parents[2]/"rx_ut4_runtime_tools_v1/derive.py"\ns=importlib.util.spec_from_file_location("rx_runtime_deriver",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\nif __name__=="__main__":m.main()\n'
 # SDK run and raw checker bodies are exactly preserved.
 need(function(out['driver.py'],'run_session')==function(original(v,'driver.py').decode(),'run_session'),'SDK calls unchanged')
 need(out['check_session.py'].encode()==original(v,'check_session.py'),'Raw session unchanged')
 for n,s in out.items():compile(s,n,'exec')
 return {n:s.encode() for n,s in out.items()}
def generate(arm,compile_deriver_sha):
 v=CONFIG[arm];target=CHO/v['new']/'runtime_v1';readpin(target.parent/'compile_control_v1/derive.py',compile_deriver_sha)
 made=outputs(arm,compile_deriver_sha);need(not target.exists(),'Exclusive new runtime source directory');target.mkdir()
 for n,b in made.items():
  with (target/n).open('xb') as f:f.write(b)
 diff=''
 for n,b in made.items():
  try:old=original(v,n).decode()
  except (FileNotFoundError,ValueError):old=''
  diff+=''.join(difflib.unified_diff(old.splitlines(True),b.decode().splitlines(True),fromfile='accepted-parent/'+n,tofile='rx-ut4/'+n))
 (target/'changes.diff').write_text(diff)
 record=dict(status='PASS_RX_UT4_RUNTIME_SOURCE_ONLY',arm=arm,candidate_sha256=v['candidate'],compile_deriver_sha256=compile_deriver_sha,
  parent_preparation_sha256=v['preparation'],parent_final_sha256=v['final'],sources={n:identity(b) for n,b in made.items()},
  shared_source={n:identity((HERE/n).read_bytes()) for n in ('derive.py','rebind_support.py','compare_parent.py','test_rebind.py','PROTOCOL.md')},
  actual_compile_receipt_required=True,SDK_sessions=0,network_connections=0)
 (target/'source-binding.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2));return record
def main():
 p=argparse.ArgumentParser();p.add_argument('--arm',choices=CONFIG,required=True);p.add_argument('--compile-deriver-sha256',required=True);a=p.parse_args();generate(a.arm,a.compile_deriver_sha256)
if __name__=='__main__':main()
