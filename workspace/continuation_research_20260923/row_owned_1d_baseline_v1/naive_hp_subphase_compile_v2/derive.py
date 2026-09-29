"""Additive deferred predecessor correction; original compile-v1 remains untouched."""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'naive_hp_subphase_compile_v1/derive.py'
PARENT_SHA='e2f0a97b518da1a8fa7e038ca254b390dcbf6bdc590e4778407f28902fae8905'
raw=PARENT.read_bytes()
if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Exact preserved compile-v1 adapter')
spec=importlib.util.spec_from_file_location('profile_compile_v1_parent',PARENT)
b=importlib.util.module_from_spec(spec);sys.modules[spec.name]=b;spec.loader.exec_module(b)
b.HERE=HERE
b.SCHEMA='naive-hp-subphase-compile-v2'
b.JOB='qeq-naive-hp-subphase-compile-v2-20260923'
b.NAMESPACE='/home/ubuntu/qeq-naive-hp-subphase-20260923-compile-v2'
b.PRIOR=HERE.parent/'cho105_full_v1/runtime_control_abi6_v2'
b.PRIOR_JOB='qeq-cho105-abi6-full-runtime-v2-20260923'
b.PRIOR_NAMESPACE='/home/ubuntu/qeq-cho105-abi6-full-20260923-runtime-v2'
PRIOR_JOB=b.PRIOR_JOB;PRIOR_NAMESPACE=b.PRIOR_NAMESPACE
JOB=b.JOB;NAMESPACE=b.NAMESPACE;STATUS=b.STATUS
need=b.need;ident=b.ident;predecessor=b.predecessor;bootstrap_source=b.bootstrap_source
outputs=b.outputs;source_contract=b.source_contract
base_qualification=b.qualification_paths

def qualification_paths():
    return base_qualification()|{'preserved-compile-v1-adapter':PARENT}
b.qualification_paths=qualification_paths

def generate(receipt):return b.generate(receipt)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior-receipt',required=True);generate(p.parse_args().prior_receipt)
