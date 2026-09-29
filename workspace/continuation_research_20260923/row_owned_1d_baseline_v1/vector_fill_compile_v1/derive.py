"""Deferred vector-fill compile: exact closed paired-component predecessor only."""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PARENT=ROOT/'naive_hp_subphase_compile_v1/derive.py'
PARENT_SHA='e2f0a97b518da1a8fa7e038ca254b390dcbf6bdc590e4778407f28902fae8905'
V3=ROOT/'naive_hp_subphase_compile_v3/derive.py'
V3_SHA='a408784742b887b79798c63e712df34c1d42f77421cfb7dbb1890d585f337fbd'
raw=PARENT.read_bytes()
if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Pinned original profile compile generator')
spec=importlib.util.spec_from_file_location('vector_profile_compile_parent',PARENT)
b=importlib.util.module_from_spec(spec);sys.modules[spec.name]=b;spec.loader.exec_module(b)
need=b.need;ident=b.ident
b.pin(V3,V3_SHA)
b.HERE=HERE;b.CANDIDATE=ROOT/'vector_fill_source_v1'
b.CANDIDATE_SHA='c5111de19694d375f8fe5c079a6e7875f0bdbac0e29ed627f7fb82a9066e81fd'
b.SCHEMA='vector-fill-profile-compile-v1'
b.JOB='qeq-vector-fill-profile-compile-v1-20260923'
b.NAMESPACE='/home/ubuntu/qeq-vector-fill-profile-20260923-compile-v1'
b.STATUS='PASS_COMPILED_VECTOR_FILL_PROFILE_OPERATOR'
b.PRIOR=ROOT/'cho105_full_v1/paired_operator_v1/runtime_control_v3'
b.PRIOR_JOB='qeq-cho105-paired-operator-runtime-v3-20260923'
b.PRIOR_NAMESPACE='/home/ubuntu/qeq-cho105-paired-operator-20260923-runtime-v3'
PRIOR_JOB=b.PRIOR_JOB;PRIOR_NAMESPACE=b.PRIOR_NAMESPACE
JOB=b.JOB;NAMESPACE=b.NAMESPACE;STATUS=b.STATUS

def predecessor(receipt):
    utility=b.utility();s=utility.function(b.pin(b.UTILITY,b.UTILITY_SHA).decode(),'predecessor')
    s=utility.once(s,'PASS_ROW_OWNED1D_STRICT_FULL_PROGRESS_P2_TERMINAL_READBACK_ONLY','PASS_CHO105_PAIRED_COMPONENT_READBACK_ONLY')
    scope=dict(utility.__dict__);exec(s,scope)
    return scope['predecessor'](receipt)
b.predecessor=predecessor
parent_source_contract=b.source_contract
def source_contract():
    u=b.utility();s=parent_source_contract()
    for a,v in [('row-owned1d-naive-hp-subphase-operator-source-v1','row-owned1d-vector-fill-profile-operator-source-v1'),
        ('efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580','f8b1676b7cdabbecae0936ae4f26786a7f35a429f7df3cc4c7518197182caa76'),
        ("candidate['changed_source_files']==['kernel.csl','layout.csl'] and candidate['unchanged_source_file_count']==1002", "candidate['changed_source_files']==['kernel.csl'] and candidate['unchanged_source_file_count']==1003"),
        ("if n not in ('kernel.csl','layout.csl')","if n!='kernel.csl'"),
        ("dict(bytes=25148,sha256='85be0a2cc321e40897fee25c3deb5278923cc95c9974ae078728db8b0d2a9af8')","dict(bytes=25338,sha256='559c2d3451e41e50a6771756a79d0ee849425886b5d879c2d5ff758326304ca7')"),
        ('3579d777698829fd52a867912342887f64ef1be6fed96a87a1a0390d3a45730a','721ff550dc69fccb1edf6940a2aa0ceaa309cebdb4b32f626880b15d864073c7')]:s=u.once(s,a,v)
    s+='''\n    need(candidate['all_timing_hooks_unchanged'] is True and candidate['all_validation_checks_unchanged'] is True
        and candidate['new_data_array_bytes']==0 and candidate['whole_operation_decision_threshold']==.20,
        'Only fill implementation changed; unchanged full-operation threshold')
'''
    return s
b.source_contract=source_contract
parent_outputs=b.outputs
def outputs():
    out=parent_outputs();u=b.utility()
    s=u.once(out['control.py'].decode(),"CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/naive_hp_subphase_source_v1'",
        "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/vector_fill_source_v1'")
    s=u.assignment(s,'PRIOR',b.PRIOR)
    # assignment(Path) would emit WindowsPath; use an exact portable relative expression.
    s=u.once(s,'PRIOR='+repr(b.PRIOR),"PRIOR=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/cho105_full_v1/paired_operator_v1/runtime_control_v3'")
    out['control.py']=s.encode()
    for n,v in out.items():compile(v,n,'exec')
    return out
b.outputs=outputs
parent_qualification=b.qualification_paths
def qualification_paths():
    return parent_qualification()|{'profile-v1-deriver':PARENT,'profile-v3-path-fix':V3,
        'exact-reviewed-kernel':b.CANDIDATE/'review-v1/kernel.csl'}
b.qualification_paths=qualification_paths
bootstrap_source=b.bootstrap_source
def generate(receipt):return b.generate(receipt)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior-receipt',required=True);generate(p.parse_args().prior_receipt)
