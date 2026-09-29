"""Frozen arm-specific adapter. No operations at import."""
import hashlib,importlib.util
from pathlib import Path
P=Path(__file__).resolve().parent.parent/'derive.py'
if hashlib.sha256(P.read_bytes()).hexdigest()!='cec553583f5c0550fb363ccf05c0cf674a86d4cbc5324e09bbaf13bfa7273bfe':raise ValueError('Pinned CHO deriver')
s=importlib.util.spec_from_file_location('cho_compile_source',P);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
ABI=6
_config=m.config
def corrected_config(abi):
    if abi!=6:raise ValueError('ABI6-only unprepared source correction')
    out=_config(abi)
    out['prior']=(P.parent.parent/'runtime_control_abi5_v3','qeq-cho105-abi5-full-runtime-v3-20260923','/home/ubuntu/qeq-cho105-abi5-full-20260923-runtime-v3','PASS_CHO105_ABI5_FULL_TERMINAL_READBACK_ONLY')
    return out
m.config=corrected_config
PRIOR_JOB=m.config(ABI)['prior'][1]
PRIOR_NAMESPACE=m.config(ABI)['prior'][2]
def predecessor(receipt):return m.predecessor(receipt,ABI)
def bootstrap_source():return m.bootstrap_source(ABI)
def qualification_paths():
    paths=m.qualification_paths(ABI)
    paths['abi6-predecessor-correction-test-source']=P.parent/'test_abi6_rebind_v3.py'
    paths['abi6-predecessor-correction-test-result']=P.parent/'abi6-rebind-tests-v2/result.json'
    paths['abi6-predecessor-preserved-source']=P.parent/'abi6-before-runtime-v3-rebind/snapshot-manifest.json'
    return paths
