"""Derive compile-only resident ABI4 controls; never opens a connection."""
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'compensated_repeat_v1/compile_control_v1'
PINS={'control.py':'66c9c2a295e7d99b5693674a1b6b0d3458651fb69598dc60a2b7bd27b28cf302',
      'remote.py':'30ef58b1c0b62c629847f0dc7e1d64564259778dffcc874d9f5e9da69a77671f'}
OLD='8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a'
NEW='2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0'
PAIR='''
def verify_pair(candidate,reference,initializer):
    need(candidate['original_sources']==reference['original_sources']==initializer['sources'],
         'Resident and repeat parent bind the exact original initializer inventory')
    need(candidate['parent_manifest_sha256']==COMPENSATED_SHA
         and candidate['parent_sources']==reference['sources'], 'Exact repeat source parent')
    names=set(candidate['sources'])
    need(len(names)==1009 and names==set(reference['sources'])==set(initializer['sources']),
         'Complete resident source inventories')
    need({n for n in names if candidate['sources'][n]!=reference['sources'][n]}
         =={'layout.csl','kernel.csl'}, 'Only wrapper and ABI differ from repeat operator')
    need({n for n in names if candidate['sources'][n]!=initializer['sources'][n]}
         =={'hypersparse_spmv/pe.csl','layout.csl','kernel.csl'}, 'Exact resident changes from original')
    need(type(candidate['abi_version']) is int and candidate['abi_version']==4
         and candidate['source_parent_manifest_sha256']=='622467f3bc87e408764e30277936c864b8e1413b263e14c155209fff7e0c205c',
         'Exact frozen ABI4 snapshot derivative')
    for name,expected in [('external_starts_max',1),('max_h_epochs',3),('forced_checkpoint_update',1),
                          ('captured_snapshot_words',9),('declared_pilot_total_excluding_pointers_DSD_code_alignment_stack',364)]:
        need(type(candidate[name]) is int and candidate[name]==expected, 'Fixed resident bound '+name)
    need(candidate['logical_H_sequence']==[0,1,0] and candidate['physical_H_sequence']==[0,0,0],
         'Fixed logical Hp/Hq/Hp and compensated ordinary transport')
    for name in ('all1000_matrix_initializers_byte_identical','native_compensated_operator_byte_identical',
                 'routes_ownership_and_allreduce_byte_identical','checkpoint_residual_must_use_actual_Hq'):
        need(candidate[name] is True, 'Preserved source invariant '+name)
    need(candidate['capture_arithmetic_added'] is False and candidate['full_solver_qualified'] is False,
         'Capture-only snapshots and diagnostic scope')
'''

def need(ok,label):
    if not ok:raise ValueError(label)

def once(text,old,new):
    need(text.count(old)==1,'Unique transformation anchor: '+old[:90])
    return text.replace(old,new,1)

def function(text,name,next_name,replacement):
    a=text.index('def '+name+'(');b=text.index('def '+next_name+'(',a)
    return text[:a]+replacement.strip()+'\n\n'+text[b:]

def derive(name,raw):
    need(hashlib.sha256(raw).hexdigest()==PINS[name],'Frozen tested compile controller '+name)
    s=raw.decode()
    s=s.replace('PASS_COMPILED_COMPENSATED_REPEAT_OPERATOR','PASS_COMPILED_RESIDENT_COMPENSATED_PROBE')
    s=s.replace('compensated-repeat-spmv-compile-v1','resident-compensated-probe-compile-v1')
    s=s.replace('qeq-compensated-repeat-spmv-20260923-compile-v1','qeq-resident-compensated-probe-20260923-compile-v1')
    s=once(s,'CANDIDATE_SHA='+repr(OLD),'CANDIDATE_SHA='+repr(NEW))
    s=once(s,"COMPENSATED_SHA='e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7'",'COMPENSATED_SHA='+repr(OLD))
    s=function(s,'verify_pair','package_paths' if name=='control.py' else 'verify_sources',PAIR)
    s=s.replace("=={'hypersparse_spmv/pe.csl','kernel.csl'}","=={'hypersparse_spmv/pe.csl','kernel.csl','layout.csl'}")
    s=s.replace('Only two reviewed source changes','Exactly the reviewed operator/wrapper/ABI changes')
    s=s.replace('Exactly two reviewed PE/kernel files differ from original','Exactly the reviewed operator/wrapper/ABI files differ from original')
    s=s.replace('Exact compensated repeat source manifest','Exact resident ABI4 source manifest')
    s=s.replace('Exact reviewed compensated repeat candidate','Exact reviewed resident ABI4 candidate')
    if name=='control.py':
        s=once(s,'Guarded compensated three-call source compile control.','Guarded resident ABI4 diagnostic source compile control.')
        s=once(s,"COMPENSATED=ROOT/'continuation_research_20260923/compensated_spmv_candidate_v1'",
                 "COMPENSATED=ROOT/'continuation_research_20260923/compensated_repeat_v1/source_tools'")
        s=once(s,"CANDIDATE=ROOT/'continuation_research_20260923/compensated_repeat_v1/source_tools'",
                 "CANDIDATE=ROOT/'continuation_research_20260923/resident_compensated_probe_v1/source_tools'")
        s=s.replace("CANDIDATE/'candidate-v1/","CANDIDATE/'candidate-v2/")
        s=function(s,'qualification_paths','prepare',"""
def qualification_paths():
    return {name:HERE/name for name in ('derive.py','test_control.py','tests-v1/result.json')} | {
        'candidate-source-tests':CANDIDATE/'tests-v1/result.json',
        'candidate-derivation-capture':CANDIDATE/'generation-v1/result.json',
        'candidate-snapshot-tests':CANDIDATE/'snapshot-tests-v1/result.json',
        'candidate-snapshot-capture':CANDIDATE/'snapshot-generation-v1/result.json'}
""")
        s=once(s,"('tests-v1/result.json','candidate-source-tests','candidate-derivation-capture')",
                 "('tests-v1/result.json','candidate-source-tests','candidate-derivation-capture','candidate-snapshot-tests','candidate-snapshot-capture')")
    else:
        s=once(s,'One bounded full 40x25 compensated three-call source compile; no runtime.',
                 'One bounded full 40x25 resident ABI4 diagnostic compile; no runtime.')
    compile(s,name,'exec')
    return s.encode()

def main():
    original={n:(BASE/n).read_bytes() for n in PINS}
    result={n:derive(n,raw) for n,raw in original.items()}
    need(not any((HERE/n).exists() for n in (*result,'changes.diff','derivation.json')),'Fresh controller outputs')
    diff=''.join(''.join(difflib.unified_diff(original[n].decode().splitlines(True),result[n].decode().splitlines(True),
        fromfile='repeat-compile/'+n,tofile='resident-probe-compile/'+n)) for n in PINS).encode()
    for n,raw in {**result,'changes.diff':diff}.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    record=dict(status='PASS_LOCAL_RESIDENT_COMPILE_ADAPTER_ONLY',network_connections=0,compile_invocations=0,
        runtime_invocations=0,parent_sha256=PINS,candidate_manifest_sha256=NEW,
        outputs={n:dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()) for n,raw in result.items()},
        diff_sha256=hashlib.sha256(diff).hexdigest(),requires_actual_matched_runtime_receipt_and_ack=True)
    with (HERE/'derivation.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))

if __name__=='__main__':main()
