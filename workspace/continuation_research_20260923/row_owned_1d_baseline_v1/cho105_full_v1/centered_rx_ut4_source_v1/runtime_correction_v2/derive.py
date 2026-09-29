"""Centered-only qualification-schema correction. Never edit active ABI6/shared files."""
import ast,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ARM=HERE.parent;OLD=ARM/'runtime_v1';OUT=ARM/'runtime_v2'
BINDING_SHA='779ec68a8d138eafb8b4acdc38d0b23dce509a123d2937da5d446f38368e0268'
TEST_KEYS=('runtime-tests','fatal-tests-v1/result.json','parent-tests-v1/result.json','parent-terminal-tests',
 'parent-preserved-v1-inner-tests','parent-preserved-v1-outer-tests','parent-preserved-v2-tests','parent-uncentered-actual-preparation-tests',
 'qualification-schema-tests')
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def need(v,s):
 if not v:raise ValueError(s)
def once(s,a,b):need(s.count(a)==1,'Exact correction anchor '+a);return s.replace(a,b,1)
def generated():
 raw=(OLD/'source-binding.json').read_bytes();need(ident(raw)['sha256']==BINDING_SHA,'Preserved centered v1 binding')
 binding=json.loads(raw);made={}
 for n,w in binding['sources'].items():
  b=(OLD/n).read_bytes();need(ident(b)==w,'Preserved v1 source '+n);made[n]=b
 s=made['prepare_outer.py'].decode()
 for a,b in [("OUT=HERE.parent/'runtime_control_v1'","OUT=HERE.parent/'runtime_control_v2'"),
  ("JOB='qeq-cho105-centered-rx-ut4-runtime-v1-20260923'","JOB='qeq-cho105-centered-rx-ut4-runtime-v2-20260923'"),
  ("NAMESPACE='/home/ubuntu/qeq-cho105-centered-rx-ut4-20260923-runtime-v1'","NAMESPACE='/home/ubuntu/qeq-cho105-centered-rx-ut4-20260923-runtime-v2'"),
  ("SCHEMA='cho105-centered-rx-ut4-runtime-v1'","SCHEMA='cho105-centered-rx-ut4-runtime-v2'"),
  ("        if n.endswith('/result.json') or n=='terminal-tests':","        if n in BOUNDED_TEST_KEYS:")]:s=once(s,a,b)
 s=once(s,'need=c.need;identity=c.identity','need=c.need;identity=c.identity\nBOUNDED_TEST_KEYS='+repr(TEST_KEYS))
 s=once(s,"    return paths\ndef prepare", "    correction=HERE.parent/'runtime_correction_v2'\n    for n in ('derive.py','test_correction.py'):\n        paths['qualification-correction-'+n]=correction/n\n    paths['qualification-schema-tests']=correction/'tests-v1/result.json'\n    return paths\ndef prepare")
 # Missing test records must not evade the explicit allowlist.
 s=once(s,'    qualified={}\n    for n,path in qualification_paths().items():',
  "    qualified={}\n    qualifiers=qualification_paths()\n    need(set(BOUNDED_TEST_KEYS).issubset(qualifiers),'All explicit bounded-test qualifications present')\n    for n,path in qualifiers.items():")
 made['prepare_outer.py']=s.encode()
 made['finalize_outer.py']=once(made['finalize_outer.py'].decode(),"out=p.HERE.parent/'native-final-audit-v1'","out=p.HERE.parent/'native-final-audit-v2'").encode()
 s=made['validate_actual.py'].decode().replace('runtime_control_v1_local_staging_v1','runtime_control_v2_local_staging_v1')
 made['validate_actual.py']=s.encode()
 for n,b in made.items():compile(b,n,'exec')
 changed=[n for n,b in made.items() if b!=(OLD/n).read_bytes()]
 need(changed==['prepare_outer.py','finalize_outer.py','validate_actual.py'],'Only local admission/version paths changed')
 binding['status']='PASS_CENTERED_RUNTIME_QUALIFICATION_SCHEMA_CORRECTION_SOURCE_ONLY'
 binding['sources']={n:ident(b) for n,b in made.items()}
 binding['correction']=dict(parent_binding_sha256=BINDING_SHA,scope='Explicit bounded-test proof types; unchanged compile+ACK gate',
  changed=changed,shared_sources_changed=False,science_changed=False,
  correction_sources={n:ident((HERE/n).read_bytes()) for n in ('derive.py','test_correction.py')})
 return made,binding
def generate():
 made,binding=generated();need(not OUT.exists(),'Exclusive centered v2 only');OUT.mkdir()
 for n,b in made.items():
  with (OUT/n).open('xb') as f:f.write(b)
 with (OUT/'source-binding.json').open('x') as f:json.dump(binding,f,indent=2)
 diff=''.join(''.join(difflib.unified_diff((OLD/n).read_text().splitlines(True),b.decode().splitlines(True),fromfile='runtime_v1/'+n,tofile='runtime_v2/'+n)) for n,b in made.items() if b!=(OLD/n).read_bytes())
 with (OUT/'qualification-correction.diff').open('x') as f:f.write(diff)
 return dict(status=binding['status'],source_binding_sha256=ident((OUT/'source-binding.json').read_bytes())['sha256'],network_connections=0)
if __name__=='__main__':print(json.dumps(generate(),indent=2))
