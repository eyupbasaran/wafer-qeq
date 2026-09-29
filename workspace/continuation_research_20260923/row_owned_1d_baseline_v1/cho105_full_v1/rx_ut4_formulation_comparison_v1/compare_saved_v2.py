"""Additive centered runtime-v2 binding; unchanged pinned saved comparison math."""
import argparse, hashlib, types
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE/'compare_saved.py'
PARENT_SHA='1f550e4c58c5888db46fdb4fd992b0bdf79519f8a7291be6561176b2e2e285b0'
CENTERED_BINDING='f20e8a6e8bc7930fa228ab6c9fe2271ffb3271fb36d878086d4d1690d86811c5'
CENTERED_PATHS=dict(runtime='runtime_v2',control='runtime_control_v2',final='native-final-audit-v2',
 job='qeq-cho105-centered-rx-ut4-runtime-v2-20260923',
 namespace='/home/ubuntu/qeq-cho105-centered-rx-ut4-20260923-runtime-v2')

def adapted_source(raw):
 if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Exact preserved comparator source')
 text=raw.decode('utf8')
 # Parameterize only CURRENT arm paths. The accepted original-parent v1 paths
 # deliberately remain literal and are independently authenticated as before.
 edits=[("base/'runtime_v1/source-binding.json'","base/spec['runtime']/'source-binding.json'",1),
        ("base/'runtime_v1'","base/spec['runtime']",2),
        ("base/'runtime_control_v1/runtime-v1/retrieved'","base/spec['control']/'runtime-v1/retrieved'",1),
        ("base/'runtime_control_v1/runtime-v1/retrieved/logs/runtime.status.json'","base/spec['control']/'runtime-v1/retrieved/logs/runtime.status.json'",1)]
 for old,new,count in edits:
  if text.count(old)!=count:raise ValueError('Exact current-path anchor: '+old)
  text=text.replace(old,new)
 return text

def implementation():
 m=types.ModuleType('corrected_pair_v2_pinned_implementation');m.__file__=str(Path(__file__).resolve())
 exec(compile(adapted_source(PARENT.read_bytes()),str(PARENT),'exec'),m.__dict__)
 old_helper=m.helper
 def helper():
  a=old_helper();a.ARMS['centered'].update(CENTERED_PATHS);return a
 m.helper=helper;m.BINDINGS=dict(m.BINDINGS,centered=CENTERED_BINDING)
 original_join=m.source_join
 def joined(a,rd):
  rd.read(PARENT,PARENT_SHA);rd.read(HERE/'V2_BINDING.md')
  result=original_join(a,rd)
  result['comparison_adapter']=dict(parent_sha256=PARENT_SHA,centered_runtime_binding_sha256=CENTERED_BINDING,
    centered_runtime_paths=CENTERED_PATHS,projected_arm_changed=False,scientific_gates_changed=False,
    work_accounting_changed=False,clock_interpretation_changed=False)
  return result
 m.source_join=joined
 return m

def compare(projected_sha,centered_sha,output):
 return implementation().compare(projected_sha,centered_sha,output)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--projected-final-sha256',required=True);p.add_argument('--centered-final-sha256',required=True);p.add_argument('--output',type=Path,required=True)
 a=p.parse_args();raise SystemExit(compare(a.projected_final_sha256,a.centered_final_sha256,a.output))
