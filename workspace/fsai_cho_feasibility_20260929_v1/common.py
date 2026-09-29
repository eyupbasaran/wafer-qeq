"""Local evidence utilities; no science or subprocesses on import."""
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
INPUTS = HERE/'inputs'
INIT = INPUTS/'initialization.npz'
OLD = ROOT/'continuation_research_20260928/research_redteam_v1'
QUALIFIED = ROOT/'continuation_research_20260911/linear_q_v1/candidate'
N = 105
STEPS = tuple(range(16))
T0 = '2026-09-29T19:39:54+00:00'
LATEST_LAUNCH = '2026-09-29T20:29:54+00:00'
SCIENCE_END = '2026-09-29T21:19:54+00:00'
PHASE_END = '2026-09-29T21:39:54+00:00'
ARMS = ('jacobi-cold','jacobi-cubic','fixed-cold','fixed-cubic','fresh-cold','fresh-cubic')
COMPONENTS = ('input_load','permutation','jacobi_inverse_setup','factor_conversion',
              'pattern','factor_build','operator_setup','history_predict','solve','history_commit')

def need(ok, message):
    if not bool(ok): raise ValueError(message)

def sha(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def save(path, value):
    with Path(path).open('x',encoding='utf-8') as f:
        json.dump(value,f,indent=2,allow_nan=False); f.write('\n')

def load_module(name, path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def check_freeze(path):
    freeze=json.loads(Path(path).read_bytes())
    for rel,pin in freeze['files'].items(): need(sha(ROOT/rel)==pin,'Frozen identity '+rel)
    return freeze
