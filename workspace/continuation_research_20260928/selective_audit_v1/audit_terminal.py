"""LOCAL ONLY ABI30 audit, derived from the frozen accepted ABI29 audit.

Expected policy and root-authenticated prospective bindings are explicit CLI
inputs. No SDK, solver, reference recomputation, compiler or transport is used.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import types

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PARENT = ROOT/'continuation_research_20260928/cho105_review_v1/audit_terminal.py'
PARENT_SHA = '7bd81f89090f872c3c6404840460fb200c520713b18eda0f7ce7bcace57d462c'
CONTRACT = ROOT/'continuation_research_20260928/selective_portable_v1/contract.py'
CONTRACT_IDENTITY = dict(bytes=12347,sha256='19819a1031d56eb82a52b17a4d9433b746607a4cb4466533f8ca2aa07910f58f')
REFERENCE_SHA = 'bd07f9f3f64cce6c76dbcd5aba246459cadb31dabb027225f936486245d98c3a'
SOURCE_NAMES = {'kernel.csl','hypersparse_spmv/pe.csl',
                'third_party/cerebras_allreduce/pe.csl',
                'third_party/cerebras_allreduce/layout.csl'}
UNCHANGED_SOURCE_PINS = {
    'third_party/cerebras_allreduce/pe.csl': '9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3',
    'third_party/cerebras_allreduce/layout.csl': 'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'}
SOURCE_PINS = dict(UNCHANGED_SOURCE_PINS, **{
    'kernel.csl': '7f8ba52706b16634df6ffb1e86b8ad35df7bbf5212ad69696443b99f85caa730',
    'hypersparse_spmv/pe.csl': 'b3b7118dc0ea2881b327cff3c500dc634a2886a562af37c19ff56e0fa67a8471'})
CANDIDATE_PINS = {
    0: '41a74ad6e31f2936263ad69838aec0be3c266dbb1afa3f095031bc374c3d1f33',
    1: 'fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18'}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    path=Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular local audit input')
    before=path.stat();need(before.st_size<=4*1024**2, 'Bounded local audit input')
    raw=path.read_bytes();after=path.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns), 'Stable local audit input')
    return raw


def ident(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def closed_json(raw):
    def pairs(items):
        obj={}
        for key,value in items:
            need(key not in obj, 'Duplicate binding key');obj[key]=value
        return obj
    def nonfinite(value):
        raise ValueError('Nonfinite binding JSON '+value)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=nonfinite)


def policy(value):
    need(type(value) is int and value in (0,1), 'Explicit integer accumulation policy')
    return value


def hashword(value):
    return isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value) is not None


def load_binding(path, expected_sha, expected_policy):
    policy(expected_policy);need(hashword(expected_sha), 'Explicit root binding SHA')
    raw=read(path);need(ident(raw)['sha256']==expected_sha, 'Exact root-authenticated prelaunch binding')
    b=closed_json(raw)
    need(set(b)=={'schema','status','audit_source','parent_audit_sha256','portable_contract',
                  'local_reference_sha256','runtime_outcomes_observed','policies'}, 'Closed prelaunch binding')
    need(b['schema']=='cho105-selective-prospective-auditor-binding-v1' and
         b['status']=='PASS_ROOT_REVIEWED_PRELAUNCH_BINDING' and b['runtime_outcomes_observed'] is False,
         'Prospective root-owned binding, not returned outcome evidence')
    need(b['audit_source']==ident(read(__file__)) and b['parent_audit_sha256']==PARENT_SHA and
         b['local_reference_sha256']==REFERENCE_SHA, 'Frozen unchanged mathematical audit identities')
    need(set(b['portable_contract'])=={'bytes','sha256'} and
         b['portable_contract']==CONTRACT_IDENTITY==ident(read(CONTRACT)), 'Exact root-pinned portable contract')
    need(set(b['policies'])=={'0','1'}, 'Both matched policies prospectively bound')
    arm_keys={'accumulation_policy','source_manifest_sha256','admission_sha256','static_audit_sha256',
              'source_review_sha256','compile_receipt_sha256','compile_ack_sha256','source_pins'}
    for name,arm in b['policies'].items():
        need(set(arm)==arm_keys and policy(arm['accumulation_policy'])==int(name), 'Closed exact policy binding')
        need(all(hashword(arm[k]) for k in arm_keys-{'accumulation_policy','source_pins'}), 'Exact evidence hash words')
        need(set(arm['source_pins'])==SOURCE_NAMES and all(hashword(x) for x in arm['source_pins'].values()),
             'Closed source arithmetic/protocol pins')
        need(arm['source_pins']==SOURCE_PINS and arm['source_manifest_sha256']==CANDIDATE_PINS[int(name)],
             'Exact independently authored candidate and mathematical source pins')
    need(b['policies']['0']['source_pins']==b['policies']['1']['source_pins'], 'Common selector-scaffold source')
    need(b['policies']['0']['source_manifest_sha256']!=b['policies']['1']['source_manifest_sha256'],
         'Distinct explicit compile-time policy manifests')
    return b,raw


class PolicyContract:
    """Only supply the independently selected policy to the new contract API."""
    def __init__(self, base, expected_policy):
        self.base=base;self.policy=policy(expected_policy)
        self.SOURCE_SHA=base.source_sha(self.policy)
    def __getattr__(self,name):
        return getattr(self.base,name)
    def load_inputs(self,folder):
        return self.base.load_inputs(folder,self.policy)
    def check_admission(self,value):
        return self.base.check_admission(value,self.policy)
    def verify_session(self,value):
        return self.base.verify_session(value,self.policy)


def derived_source():
    raw=read(PARENT);need(ident(raw)['sha256']==PARENT_SHA, 'Authenticated immutable ABI29 auditor')
    code=raw.decode().split("\nif __name__=='__main__':",1)[0]
    changes=[
        ("CONTRACT = ROOT/'continuation_research_20260928/cho105_portable_v1/contract.py'",
         "CONTRACT = ROOT/'continuation_research_20260928/selective_portable_v1/contract.py'"),
        ("CONTRACT_SHA = 'bc8ec32d4b6f4d1c9bf4b00ca8a4dbad6942b7dc16601d5a04b04ddd08d7d05b'",
         "CONTRACT_SHA = ROOT_BINDING['portable_contract']['sha256']"),
        ("REFERENCE = HERE/'reference-LOCAL-ONLY-v1/reference.npz'",
         "REFERENCE = ROOT/'continuation_research_20260928/cho105_review_v1/reference-LOCAL-ONLY-v1/reference.npz'"),
        ("STATIC_SHA = 'd7f78f96fa876fbe8efadd9791a45e56570170a8ca2a6652035409d8c3029fad'",
         "STATIC_SHA = ARM_BINDING['static_audit_sha256']"),
        ("SOURCE_REVIEW_SHA = '5b004a9be2ff3d5e3a7331ce2a8d169e789815caacff41d7fe0195308b587e3e'",
         "SOURCE_REVIEW_SHA = ARM_BINDING['source_review_sha256']"),
        ("c = load_pinned(CONTRACT, 'cho105_portable_contract_local', CONTRACT_SHA)",
         "c = PolicyContract(load_pinned(CONTRACT, 'cho105_selective_portable_contract_local', CONTRACT_SHA), EXPECTED_POLICY)"),
        ("{0:1,1:0,2:101,13:1,23:29}", "{0:1,1:0,2:101,13:1,23:30}"),
        ("bs=[1,0,0,0,H,H,1,H,H,H,3*H,H,isroot,isroot,29,H,0,0,2+6*H,0,3*H,1,H,1]",
         "bs=[1,0,0,0,H,H,1,H,H,H,3*H,H,isroot,isroot,30,H,0,0,2+6*H,0,3*H,1,H,1]"),
        ("raw_files_verified=83", "raw_files_verified=85"),
        ("'Closed83 read plan'", "'Closed85 read plan'"),
        ("'Closed aggregate83 arrays'", "'Closed aggregate85 arrays'"),
        ("'Closed83 raw files'", "'Closed85 raw files'"),
        ("'PASS_LOCAL_CHO105_COLD_ENDPOINT_PENDING_OUTER_CUSTODY'",
         "'PASS_LOCAL_CHO105_SELECTIVE_COLD_ENDPOINT_PENDING_OUTER_CUSTODY'"),
    ]
    for before,after in changes:
        need(code.count(before)==1, 'Unique mathematical-parent adaptation: '+before)
        code=code.replace(before,after,1)
    begin=code.index('SOURCE_PINS = {');end=code.index('\nN, OWNERS = 105, 35',begin)
    code=code[:begin]+"SOURCE_PINS = ARM_BINDING['source_pins']\n"+code[end:]
    return code


def make_auditor(expected_policy,binding):
    expected_policy=policy(expected_policy);arm=binding['policies'][str(expected_policy)]
    m=types.ModuleType('selective_math_policy_'+str(expected_policy));m.__file__=__file__
    m.__dict__.update(ROOT_BINDING=binding,ARM_BINDING=arm,EXPECTED_POLICY=expected_policy,PolicyContract=PolicyContract)
    exec(compile(derived_source(),str(PARENT)+'::abi30-policy', 'exec'),m.__dict__)
    need(m.c.SOURCE_SHA==arm['source_manifest_sha256'], 'Contract and root agree on chosen source policy')
    parent_ledger=m.terminal_ledger
    def terminal_ledger(capture):
        v,result=parent_ledger(capture)
        arith=v['arith_status']
        if result['clean_checkpoint']:
            H,K,C=result['H_products'],result['updates'],result['checkpoints']
            words=([0,H,1,1,0,H,1,0] if expected_policy==0 else [1,H,1,1,K,C,0,0])
            m.need(m.np.all(arith==m.np.asarray(words,dtype='<u4')), 'All35 exact prospective arithmetic-policy census')
            result=dict(result,arithmetic_policy=expected_policy,all35_arithmetic_census_verified=True,
                        arithmetic_census=words,ordinary_H_entries=words[4],accurate_H_entries=words[5])
        else:
            result=dict(result,arithmetic_policy=expected_policy,all35_arithmetic_census_verified=False,
                        nonaccepted_arithmetic_status=arith.tolist())
        return v,result
    m.terminal_ledger=terminal_ledger
    return m


def audit(capture,fixture,admission,admission_sha,binding_path,binding_sha,expected_policy):
    binding,binding_raw=load_binding(binding_path,binding_sha,expected_policy)
    arm=binding['policies'][str(expected_policy)]
    need(admission_sha==arm['admission_sha256'], 'Explicit admission SHA equals root prelaunch arm binding')
    admission_raw=read(admission);need(ident(admission_raw)['sha256']==admission_sha, 'Exact bound actual admission')
    value=closed_json(admission_raw)
    for key in ('source_manifest_sha256','static_audit_sha256','source_review_sha256',
                'compile_receipt_sha256','compile_ack_sha256'):
        need(value[key]==arm[key], 'Actual admission joins root-bound '+key)
    m=make_auditor(expected_policy,binding)
    result=m.audit(capture,fixture,admission,admission_sha)
    need(read(binding_path)==binding_raw and read(admission)==admission_raw, 'Stable root binding and admission')
    return dict(result,accumulation_policy=expected_policy,policy_selected_from_returned_result=False,
                root_prelaunch_binding=ident(binding_raw),parent_auditor_sha256=PARENT_SHA,
                mathematical_acceptance_rules_unchanged=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','fixture','admission','binding','output'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--admission-sha256',required=True);p.add_argument('--binding-sha256',required=True)
    p.add_argument('--accumulation-policy',type=int,choices=(0,1),required=True)
    args=p.parse_args();need(not args.output.exists(), 'Fresh no-clobber local audit output')
    try:
        result=audit(args.capture,args.fixture,args.admission,args.admission_sha256,args.binding,
                     args.binding_sha256,args.accumulation_policy)
    except Exception as exc:
        result=dict(status='FAIL_LOCAL_CHO105_SELECTIVE_AUDIT',error=repr(exc),accumulation_policy=args.accumulation_policy,
                    native_execution_proven=False,online_and_independent_endpoint_pass=False,performance_claimed=False)
    with args.output.open('x',encoding='utf8') as out:
        json.dump(result,out,indent=2,allow_nan=False)
    print(json.dumps(result,allow_nan=False))
    return 0 if result['status'].startswith(('PASS_','AUDITED_')) else 2


if __name__=='__main__':
    raise SystemExit(main())
