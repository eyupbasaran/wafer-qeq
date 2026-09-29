"""Host-only synthetic/mutation checks; fabricated evidence is never native."""
import argparse
import ast
import copy
import json
from pathlib import Path
import sys
import types
from unittest.mock import patch
import numpy as np
import audit_terminal as a

PARENT_TEST=a.ROOT/'continuation_research_20260928/cho105_review_v1/test_audit_terminal.py'
PARENT_TEST_SHA='73d46c29cf81256c55c1704873347d088d7b0a7055cd5a6a47a9006b86a228a8'
CANDIDATES={p:a.ROOT/'continuation_research_20260928/selective_accumulation_v1'/name
            for p,name in ((0,'candidate-allcomp-v1'),(1,'candidate-selective-v1'))}


def negative(fn,label):
    try:fn()
    except (ValueError,KeyError):return label
    raise AssertionError('Mutation accepted: '+label)


def write_json(path,value):
    with Path(path).open('x',encoding='utf8') as out:json.dump(value,out,indent=2,allow_nan=False)


def synthetic_binding():
    arms={}
    for p in (0,1):
        arms[str(p)]=dict(accumulation_policy=p,source_manifest_sha256=a.CANDIDATE_PINS[p],
                         admission_sha256=('a' if p==0 else 'b')*64,static_audit_sha256='c'*64,
                         source_review_sha256='d'*64,compile_receipt_sha256='0'*64,
                         compile_ack_sha256='1'*64,source_pins=a.SOURCE_PINS.copy())
    return dict(schema='cho105-selective-prospective-auditor-binding-v1',
                status='PASS_ROOT_REVIEWED_PRELAUNCH_BINDING',audit_source=a.ident(a.read(a.__file__)),
                parent_audit_sha256=a.PARENT_SHA,portable_contract=a.CONTRACT_IDENTITY,
                local_reference_sha256=a.REFERENCE_SHA,runtime_outcomes_observed=False,policies=arms)


def parent_test_module(m,expected_policy):
    raw=a.read(PARENT_TEST);a.need(a.ident(raw)['sha256']==PARENT_TEST_SHA,'Exact parent test source')
    code=raw.decode().split("\nif __name__=='__main__':",1)[0]
    replacements=[
        ('import audit_terminal as a','a = AUDITOR'),
        ("CANDIDATE=a.ROOT/'continuation_research_20260928/cho105_resident_v1/candidate-v1'",
         'CANDIDATE=POLICY_CANDIDATE'),
        ('1+K+C,0,1,29]', '1+K+C,0,1,30]'),
        ('3*H,H,root,root,29,H,0,0,2+6*H', '3*H,H,root,root,30,H,0,0,2+6*H'),
        ("result=dict(status=c.STATUS,arm='sdk',error=None", "result=dict(status=c.STATUS,arm='sdk',accumulation_policy=EXPECTED_POLICY,error=None"),
        ('d2h=83', 'd2h=85'),
        ("'all83_raw_wire_positive'", "'all85_raw_wire_positive'"),
    ]
    for before,after in replacements:
        a.need(code.count(before)==1,'Unique parent test adaptation '+before)
        code=code.replace(before,after,1)
    t=types.ModuleType('selective_parent_test_'+str(expected_policy));t.__file__=__file__
    t.__dict__.update(AUDITOR=m,EXPECTED_POLICY=expected_policy,POLICY_CANDIDATE=CANDIDATES[expected_policy])
    exec(compile(code,str(PARENT_TEST)+'::abi30-tests','exec'),t.__dict__)
    old_capture=t.synthetic_capture
    def synthetic_capture(p,inputs,matrix):
        cap=old_capture(p,inputs,matrix)
        status=cap['final_pilot_status'][0,0];H,K,C=map(int,status[[3,5,9]])
        cap['final_arith_status'][:]=np.asarray(
            [0,H,1,1,0,H,1,0] if expected_policy==0 else [1,H,1,1,K,C,0,0],dtype='<u4')
        return cap
    t.synthetic_capture=synthetic_capture
    old_admission=t.fake_admission
    def fake_admission(manifest):
        value=old_admission(manifest)
        value.update(schema='cho105-sdk-selective-compile-admission-v1',abi=30,
                     accumulation_policy=expected_policy,compiler_params=m.c.params(expected_policy))
        return value
    t.fake_admission=fake_admission
    return t


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    groups=[];binding=synthetic_binding();binding_path=args.output/'SYNTHETIC-binding.json'
    write_json(binding_path,binding);binding_sha=a.ident(a.read(binding_path))['sha256']
    a.load_binding(binding_path,binding_sha,0);a.load_binding(binding_path,binding_sha,1)
    groups.append('explicit_prospective_binding_both_policies')
    parent_tree=ast.parse(a.read(a.PARENT).decode());derived_tree=ast.parse(a.derived_source())
    parent_functions={n.name:n for n in parent_tree.body if isinstance(n,ast.FunctionDef)}
    derived_functions={n.name:n for n in derived_tree.body if isinstance(n,ast.FunctionDef)}
    unchanged=('regular','add','sub','mul','neg','same','canonical','total','norm','project','exact_hq','quality',
               'fraction_word','product_audit','clock48','delta','clock_audit','operand_binding','conditional_replay')
    for name in unchanged:
        assert ast.dump(parent_functions[name])==ast.dump(derived_functions[name]), name
    groups.append('all19_arithmetic_endpoint_product_operand_clock_functions_AST_identical')
    for value in (True,False,-1,2,'0',None):
        groups.append(negative(lambda v=value:a.policy(v),'invalid_policy_'+repr(value)))
    mutations=[('wrong_auditor_pin',lambda b:b['audit_source'].update(sha256='9'*64)),
               ('wrong_contract_pin',lambda b:b['portable_contract'].update(sha256='9'*64)),
               ('wrong_reference_pin',lambda b:b.update(local_reference_sha256='9'*64)),
               ('runtime_outcome_dependent_binding',lambda b:b.update(runtime_outcomes_observed=True)),
               ('swapped_manifest',lambda b:b['policies']['0'].update(source_manifest_sha256=a.CANDIDATE_PINS[1])),
               ('wrong_kernel_source',lambda b:b['policies']['0']['source_pins'].update({'kernel.csl':'9'*64})),
               ('missing_control_arm',lambda b:b['policies'].pop('0')),
               ('boolean_policy',lambda b:b['policies']['1'].update(accumulation_policy=True))]
    for name,edit in mutations:
        bad=copy.deepcopy(binding);edit(bad);path=args.output/('SYNTHETIC-'+name+'.json');write_json(path,bad)
        groups.append(negative(lambda:a.load_binding(path,a.ident(a.read(path))['sha256'],1),name))
    groups.append(negative(lambda:a.load_binding(binding_path,'9'*64,0),'wrong_external_binding_SHA'))
    groups.append(negative(lambda:a.closed_json(b'{"x":1,"x":2}'),'duplicate_binding_key'))
    for selected in (0,1):
        m=a.make_auditor(selected,binding);t=parent_test_module(m,selected)
        argv=sys.argv[:]
        try:
            sys.argv=[__file__,'--output',str(args.output/('SYNTHETIC-policy-'+str(selected)))]
            t.main()
        finally:sys.argv=argv
        groups.append('policy_'+str(selected)+'_inherited21_synthetic_mutation_groups')
        inputs=m.c.arrays(m.c.read(CANDIDATES[selected]/'inputs.npz'))
        matrix=m.c.arrays(m.c.read(CANDIDATES[selected]/'matrix-arrays.npz'))
        manifest=m.c.closed_json(m.c.read(CANDIDATES[selected]/'manifest.json'))
        p=m.load_problem(inputs,matrix,manifest);cap=t.synthetic_capture(p,inputs,matrix)
        for index in range(8):
            bad={k:v.copy() for k,v in cap.items()};bad['final_arith_status'][6,4,index]^=np.uint32(1)
            groups.append(negative(lambda:m.numerical(bad,p),'policy_'+str(selected)+'_arith_word_'+str(index)))
        bad={k:v.copy() for k,v in cap.items()};bad['initial_arith_status'][0,0,0]=1
        groups.append(negative(lambda:m.c.check_capture(bad,inputs,matrix),'policy_'+str(selected)+'_nonzero_initial_arith'))
        fake=t.fake_admission(manifest);fake['accumulation_policy']=1-selected
        groups.append(negative(lambda:m.c.check_admission(fake),'policy_'+str(selected)+'_opposite_admission'))
        folder=args.output/('SYNTHETIC-policy-'+str(selected))/'SYNTHETIC-capture'
        session=m.c.closed_json(m.c.read(folder/'result.json'));session['accumulation_policy']=1-selected
        groups.append(negative(lambda:m.c.verify_session(session),'policy_'+str(selected)+'_opposite_session'))
        session['accumulation_policy']=bool(selected)
        groups.append(negative(lambda:m.c.verify_session(session),'policy_'+str(selected)+'_boolean_session_policy'))
        assert len(m.c.plan())==85 and sum(35*x['extent'] for x in m.c.plan())==66080
        groups.append('policy_'+str(selected)+'_exact85_reads_66080_raw_words')
    result=dict(status='PASS_LOCAL_ABI30_PROSPECTIVE_AUDITOR_TESTS',groups=groups,count=len(groups),
                inherited_groups_per_policy=21,arithmetic_functions_AST_identical=len(unchanged),
                solver_executed=False,reference_recomputed=False,native_execution=False,network_used=False,
                synthetic_outputs_not_native_evidence=True,audit_source=a.ident(a.read(a.__file__)),
                test_source=a.ident(a.read(__file__)),parent_auditor_sha256=a.PARENT_SHA,
                parent_test_sha256=PARENT_TEST_SHA,portable_contract=a.CONTRACT_IDENTITY)
    write_json(args.output/'result.json',result);print(json.dumps(result,allow_nan=False))


if __name__=='__main__':
    with (patch('subprocess.Popen',side_effect=AssertionError('NO PROCESS')),
          patch('socket.socket',side_effect=AssertionError('NO NETWORK'))):
        main()
