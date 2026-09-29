"""Local-only explicit ABI32 ordinary-control extension; no numerical solve."""
import copy, difflib, hashlib, json
from pathlib import Path
H=Path(__file__).resolve().parent; R=H.parent
P=R/'continuation_research_20260928/selective_accumulation_v1/candidate-selective-v1'
PIN='fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18'

def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def save(p,raw):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
def document(x):return (json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def change(s,a,b,n=1):
    assert s.count(a)==n,(a,s.count(a))
    return s.replace(a,b)

def transform(before):
    result=dict(before)
    k=before['kernel.csl'].decode()
    k=change(k,'ABI30 common-scaffold CHO105 accumulation-policy candidate.','ABI32 common-scaffold CHO105 ordinary-control extension.')
    k=change(k,'accumulation_policy == 0 or pilot_status[22] == 1','accumulation_policy == 0 or (accumulation_policy == 1 and pilot_status[22] == 1)')
    k=change(k,'@comptime_assert(accumulation_policy <= 1);','@comptime_assert(accumulation_policy <= 2);')
    for a,b in [('pilot_status[23] = 30;','pilot_status[23] = 32;'),('qfp_root(1, 30);','qfp_root(1, 32);'),('bridge_status[14] = 30;','bridge_status[14] = 32;')]:k=change(k,a,b)
    result['kernel.csl']=k.encode()
    n=before['hypersparse_spmv/pe.csl'].decode()
    n=change(n,'@comptime_assert(accumulation_policy <= 1);','@comptime_assert(accumulation_policy <= 2);')
    n=change(n,'if (accumulation_policy > 1 or logical_purpose > 1','if (accumulation_policy > 2 or logical_purpose > 1')
    n=change(n,'use_compensated = accumulation_policy == 0 or logical_purpose == 1;',
        'use_compensated = accumulation_policy == 0 or (accumulation_policy == 1 and logical_purpose == 1);')
    n=change(n,'((arith_status.*)[2] == 1 and !use_compensated)',
        '((arith_status.*)[2] == 1 and accumulation_policy != 2 and !use_compensated)')
    result['hypersparse_spmv/pe.csl']=n.encode()
    result['layout.csl']=change(before['layout.csl'].decode(),
        'param accumulation_policy: u32; // 0 all-compensated,1 ordinary Hp / accurate Hq',
        'param accumulation_policy: u32; // 0 accurate,1 ordinary Hp / accurate Hq,2 all ordinary').encode()
    return result

def main():
    output=H/'candidate-v1';assert not output.exists()
    raw=(P/'manifest.json').read_bytes();assert ident(raw)['sha256']==PIN
    parent=json.loads(raw);before={n:(P/'source'/n).read_bytes() for n in parent['sources']}
    assert len(before)==44 and {n:ident(v) for n,v in before.items()}==parent['sources']
    after=transform(before)
    assert {n for n in before if before[n]!=after[n]}=={'kernel.csl','hypersparse_spmv/pe.csl','layout.csl'}
    artifacts={n:(P/n).read_bytes() for n in parent['artifacts']}
    assert {n:ident(v) for n,v in artifacts.items()}==parent['artifacts']
    m=copy.deepcopy(parent)
    m.update(schema='cho105-sdk-ordinary-control-source-v1',abi=32,policy_id=2,policy_name='ordinary-Hp-ordinary-Hq',
        operator='SDK-style ordinary FP32 physical mode0 for all Hp and Hq',parent_manifest=ident(raw),
        sources={n:ident(v) for n,v in after.items()},source_changes=['kernel.csl','hypersparse_spmv/pe.csl','layout.csl'],
        generator=ident(Path(__file__).read_bytes()),protocol=ident((H/'PROTOCOL.md').read_bytes()),
        source_files_identical_between_policies=False,policy_selected_only_by_compiler_parameter=True,
        ordinary_Hq_explicitly_authorized_by_policy_2=True,numerical_acceptance_thresholds_unchanged=True,
        all_ordinary_runtime_previously_qualified=False,historical_controls_not_new_matched_replicates=True,
        requires=['same-author exact-source extension review and negative tests','fresh all49 image and all35 initializer audit',
                  'prospective ABI32 census/raw-wire/clock/endpoint auditor and negative tests',
                  'one separately admitted autonomous cold runtime and full custody'])
    m['compiler_params']['accumulation_policy']=2
    diff=''.join(''.join(difflib.unified_diff(before[n].decode().splitlines(True),after[n].decode().splitlines(True),
        fromfile='ABI30/'+n,tofile='ABI32/'+n)) for n in m['source_changes'])
    m['common_diff']=ident(diff.encode())
    for n,b in after.items():save(output/'source'/n,b)
    for n,b in artifacts.items():save(output/n,b)
    save(output/'source-changes.diff',diff.encode());save(output/'manifest.json',document(m))
    save(H/'generation-v1.json',document(dict(status='PASS_LOCAL_UNCOMPILED_ORDINARY_CONTROL',manifest=ident((output/'manifest.json').read_bytes()),
        parent_manifest_sha256=PIN,source_files=44,unchanged_source_files=41,compiler_invocations=0,simulator_sessions=0,
        modified_sources=m['source_changes'],input_and_matrix_bytes_unchanged=True)))
    print((H/'generation-v1.json').read_text())

if __name__=='__main__':main()
