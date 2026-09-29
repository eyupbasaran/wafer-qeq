"""Pinned fatal transform and narrow source qualification; no remote calls."""
import ast,hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
CHO=HERE.parents[1] if HERE.parent.name in ('abi6_rx_ut4_source_v1','centered_rx_ut4_source_v1') else HERE.parent
BASE=CHO.parent
FATAL=BASE/'runtime_fatal_fastfail_v1'
DERIVE_SHA='c74a843328ac598c47d136bf27191659cf063b81e78313f2c9f0b85f793497e2'
OUTPUT_SHA='b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7'
def need(v,s):
 if not v:raise ValueError(s)
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def add_fatal(raw):
 source=(FATAL/'derive.py').read_bytes();need(ident(source)['sha256']==DERIVE_SHA,'Reviewed final-scan fatal adapter')
 need(ident((FATAL/'process_support.py').read_bytes())['sha256']==OUTPUT_SHA,'Actual tested generated fatal helper')
 scope={'__file__':str(FATAL/'derive.py'),'__name__':'fatal_source_only'};exec(compile(source,str(FATAL/'derive.py'),'exec'),scope)
 need(ident(scope['derive']().encode())['sha256']==OUTPUT_SHA,'Exact reviewed helper reproducibility')
 fn=ast.get_source_segment(source.decode(),next(n for n in ast.parse(source) .body if isinstance(n,ast.FunctionDef) and n.name=='derive'))
 body=fn[fn.index('    text = raw.decode()')+len('    text = raw.decode()\n'):]
 exec('def transform(text):\n'+body,scope)
 out=scope['transform'](raw.decode());compile(out,'process_support.py','exec');return out.encode()
def qualification_paths(here):
 here=Path(here);record=json.loads((here/'source-binding.json').read_bytes());arm=record['arm']
 shared=CHO/'rx_ut4_runtime_tools_v1';out={'source-binding':here/'source-binding.json'}
 for n,pin in record['sources'].items():
  p=here/n;need(ident(p.read_bytes())==pin,'Frozen rebound source '+n);out[n]=p
 for n,pin in record['shared_source'].items():
  p=shared/n;need(ident(p.read_bytes())==pin,'Frozen shared adapter '+n);out['shared-'+n]=p
 out['runtime-tests']=shared/'tests-v3/result.json'
 t=json.loads(out['runtime-tests'].read_bytes());need(t['passed'] and t['known_terminated'] and t['returncode']==0 and t['failure'] is None,'Passed source mock tests')
 for n in ('derive.py','process_support.py','tests-v1/result.json','test_fatal.py'):out['fatal-'+n]=FATAL/n
 parent='abi6_uninstrumented_source_v1' if arm=='abi6' else 'centered_auxiliary_source_v1'
 pp=CHO/parent/'runtime_control_v1/preparation.json';need(ident(pp.read_bytes())['sha256']==record['parent_preparation_sha256'],'Accepted parent preparation')
 out['parent-preparation']=pp
 for n,v in json.loads(pp.read_bytes())['local_qualification'].items():
  p=Path(v['path']);need(ident(p.read_bytes())==v['identity'],'Preserved parent qualification');out['parent-'+n]=p
 out['accepted-parent-final']=CHO/parent/'native-final-audit-v1/result.json'
 need(ident(out['accepted-parent-final'].read_bytes())['sha256']==record['parent_final_sha256'],'Accepted parent final')
 out['new-candidate']=here.parent/'candidate-v1/manifest.json'
 need(ident(out['new-candidate'].read_bytes())['sha256']==record['candidate_sha256'],'New source identity')
 return out
