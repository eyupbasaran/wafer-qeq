"""Frozen arm-specific adapter. No operations at import."""
import hashlib,importlib.util
from pathlib import Path
P=Path(__file__).resolve().parent.parent/'derive.py'
if hashlib.sha256(P.read_bytes()).hexdigest()!='cec553583f5c0550fb363ccf05c0cf674a86d4cbc5324e09bbaf13bfa7273bfe':raise ValueError('Pinned CHO deriver')
s=importlib.util.spec_from_file_location('cho_compile_source',P);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
ABI=5
PRIOR_JOB=m.config(ABI)['prior'][1]
PRIOR_NAMESPACE=m.config(ABI)['prior'][2]
def predecessor(receipt):return m.predecessor(receipt,ABI)
def bootstrap_source():return m.bootstrap_source(ABI)
def qualification_paths():return m.qualification_paths(ABI)
