import inspect
import scipy
from scipy.sparse.linalg import minres
from common import HERE,ROOT,sha,read,save
files={}
if scipy.__version__!='1.17.1':raise ValueError('Unqualified SciPy version')
old=read(ROOT/'fsai_dense_gather_20260930_v1/CAMPAIGN_FREEZE.json')
for rel,h in old['files'].items():
    p=ROOT/rel
    if sha(p)!=h:raise ValueError('Parent freeze changed')
    files[str(p)]=h
from pathlib import Path
paths=list(HERE.glob('*.py'))+list(HERE.glob('*.md'))+[HERE/'qualification.json',Path(inspect.getsourcefile(minres)),
    ROOT/'fsai_reuse_decision_20260929_v1/audit.py',ROOT/'fsai_cho_feasibility_20260929_v1/audit.py']
for p in paths:files[str(p)]=sha(p)
save(HERE/'FREEZE.json',dict(files=files,real_frame_solves_before_freeze=0,version='scipy1.17.1'))
print('FROZEN',len(files))
