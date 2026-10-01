"""Mechanical scope adaptation of the independently checked saved-vector harness."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'neutrality_lattice_probe_20261001_v1'
s=(OLD/'run.py').read_text()
old="changed=np.flatnonzero(v!=q);need(len(changed)==1,'Exactly one changed coordinate')"
new="""changed=np.flatnonzero(v!=q);need(len(changed)>0,'At least one changed coordinate')
                need(changed.tolist()==proposal['changed_indices'],'Exact prefix support')
                for at in changed:
                    direction=np.float32(np.inf if v[at]>q[at] else -np.inf)
                    need(v[at]==np.nextafter(q[at],direction,dtype=np.float32),'Each changed coordinate is one FP32 neighbor')"""
assert s.count(old)==1;s=s.replace(old,new)
s=s.replace("('run.py','candidate.py','PROTOCOL.json')","('run.py','candidate.py','PROTOCOL.json','generate.py')")
with (HERE/'run.py').open('x') as f:f.write(s)
print('CREATED_PREFIX_PROBE_HARNESS')
