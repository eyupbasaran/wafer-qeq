"""Closed study paths, immutable source loading and evidence utilities."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent; HERE=ROOT/'fsai_dense_gather_20260930_v1'
OLD=ROOT/'continuation_research_20260928/research_redteam_v1'
WATER=ROOT/'fsai_reuse_decision_20260929_v1'
CHO=ROOT/'fsai_cho_feasibility_20260929_v1'
COMPONENTS=('input_load','permutation','jacobi_inverse_setup','factor_conversion',
            'pattern','factor_build','operator_setup','history_predict','solve','history_commit')
ARMS=('jacobi-cubic','original-fixed-cubic','dense-fixed-cubic')

def need(ok, label):
    if not bool(ok): raise ValueError(label)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def save(p,value):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,allow_nan=False)
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def case_info(case):
    if case=='water':
        return dict(base=WATER,n=3000,steps=list(range(997,1017)),
            inputs=ROOT/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1',
            init=ROOT/'continuation_research_20260926/resident_integration_v1/portable-v1/fixture/initialization.npz')
    need(case=='cho','Known case')
    return dict(base=CHO,n=105,steps=list(range(16)),inputs=CHO/'inputs',init=CHO/'inputs/initialization.npz')
def old_candidate(case):
    # Existing modules use a top-level common import. Restore our module afterward.
    base=case_info(case)['base']; previous=sys.modules.get('common'); previous_io=sys.modules.pop('input_io',None)
    sys.modules['common']=load('old_'+case+'_common',base/'common.py');sys.path.insert(0,str(base))
    try:return load('old_'+case+'_candidate',base/'candidate.py')
    finally:
        sys.path.pop(0);sys.modules['common']=previous;sys.modules.pop('input_io',None)
        if previous_io is not None:sys.modules['input_io']=previous_io
def check_freeze():
    f=read(HERE/'FREEZE.json')
    for rel,pin in f['files'].items():need(sha(ROOT/rel)==pin,'Frozen identity '+rel)
    return f
