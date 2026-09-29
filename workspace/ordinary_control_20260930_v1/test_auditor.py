"""Synthetic ABI32 audit mutation tests; no SDK, solver, reference recomputation."""
import argparse,ast,copy,hashlib,importlib.util,json,sys,types
from pathlib import Path
from unittest.mock import patch
import numpy as np
H=Path(__file__).resolve().parent;R=H.parent
spec=importlib.util.spec_from_file_location('ordinary_terminal_auditor',H/'audit-v1/audit_terminal.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)

def save(p,obj):
    with p.open('x',encoding='utf8') as f:json.dump(obj,f,indent=2,allow_nan=False)
def negative(fn,label):
    try:fn()
    except (ValueError,KeyError):return label
    raise AssertionError('Mutation accepted: '+label)
def binding():
    arm=dict(accumulation_policy=2,source_manifest_sha256=a.CANDIDATE_PINS[2],admission_sha256='a'*64,
        static_audit_sha256='c'*64,source_review_sha256='d'*64,compile_receipt_sha256='0'*64,compile_ack_sha256='1'*64,
        source_pins=a.SOURCE_PINS.copy())
    return dict(schema='cho105-ordinary-prospective-auditor-binding-v1',status='PASS_ROOT_REVIEWED_PRELAUNCH_BINDING',
        audit_source=a.ident(a.read(a.__file__)),parent_audit_sha256=a.PARENT_SHA,portable_contract=a.CONTRACT_IDENTITY,
        local_reference_sha256=a.REFERENCE_SHA,runtime_outcomes_observed=False,policies={'2':arm})

def parent_tests(m):
    p=R/'continuation_research_20260928/selective_audit_v1/test_audit_terminal.py'
    raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='82728b5ee780313b8b28266e24c20376eaebe5dae9d5a3f2b535559d08b4dd3c'
    # Authenticate both the inherited wrapper and its original 21-group test.
    text=raw.decode().replace('import audit_terminal as a','a = CURRENT_AUDITOR',1)
    text=text.split('\ndef main():',1)[0]
    text=text.replace('1+K+C,0,1,30]', '1+K+C,0,1,32]')
    text=text.replace('3*H,H,root,root,30,H,0,0,2+6*H','3*H,H,root,root,32,H,0,0,2+6*H')
    text=text.replace('[0,H,1,1,0,H,1,0] if expected_policy==0 else [1,H,1,1,K,C,0,0]','[2,H,1,0,H,0,0,0]')
    text=text.replace("schema='cho105-sdk-selective-compile-admission-v1',abi=30","schema='cho105-sdk-ordinary-compile-admission-v1',abi=32")
    ns=types.ModuleType('ordinary_inherited_test_functions');ns.__file__=str(Path(__file__).resolve())
    ns.CURRENT_AUDITOR=a
    exec(compile(text,str(p)+'::ABI32-test-wrapper','exec'),ns.__dict__)
    ns.CANDIDATES={2:H/'candidate-v1'}
    return ns.parent_test_module(m,2),hashlib.sha256(raw).hexdigest()

def main():
    out=H/'audit-tests-v2';out.mkdir()
    b=binding();bp=out/'SYNTHETIC-binding.json';save(bp,b);sha=a.ident(a.read(bp))['sha256']
    a.load_binding(bp,sha,2);groups=['explicit_ordinary_only_prospective_binding']
    def functions(text):return {v.name:v for v in ast.parse(text).body if isinstance(v,ast.FunctionDef)}
    before=functions(a.read(a.PARENT).decode());after=functions(a.derived_source())
    names=('regular','add','sub','mul','neg','same','canonical','total','norm','project','exact_hq','quality',
           'fraction_word','product_audit','clock48','delta','clock_audit','operand_binding','conditional_replay')
    for name in names:assert ast.dump(before[name])==ast.dump(after[name]),name
    groups.append('all19_mathematical_operand_clock_functions_AST_identical')
    for value in (0,1,3,-1,True,False,'2',None,2.0):
        groups.append(negative(lambda v=value:a.policy(v),'invalid_policy_'+repr(value)))
    changes=[('wrong_auditor',lambda b:b['audit_source'].update(sha256='9'*64)),
        ('wrong_contract',lambda b:b['portable_contract'].update(sha256='9'*64)),
        ('wrong_reference',lambda b:b.update(local_reference_sha256='9'*64)),
        ('outcome_dependent_binding',lambda b:b.update(runtime_outcomes_observed=True)),
        ('wrong_manifest',lambda b:b['policies']['2'].update(source_manifest_sha256='9'*64)),
        ('wrong_source',lambda b:b['policies']['2']['source_pins'].update({'kernel.csl':'9'*64})),
        ('missing_policy',lambda b:b['policies'].pop('2')),
        ('boolean_policy',lambda b:b['policies']['2'].update(accumulation_policy=True)),
        ('unexpected_policy',lambda b:b['policies'].update({'0':copy.deepcopy(b['policies']['2'])}))]
    for label,mutate in changes:
        bad=copy.deepcopy(b);mutate(bad);path=out/('SYNTHETIC-'+label+'.json');save(path,bad)
        groups.append(negative(lambda:a.load_binding(path,a.ident(a.read(path))['sha256'],2),label))
    groups.append(negative(lambda:a.load_binding(bp,'9'*64,2),'wrong_external_binding_SHA'))
    groups.append(negative(lambda:a.closed_json(b'{"x":1,"x":2}'),'duplicate_JSON_key'))
    m=a.make_auditor(2,b);t,parent_sha=parent_tests(m)
    old_argv=sys.argv[:]
    try:
        sys.argv=[__file__,'--output',str(out/'SYNTHETIC-ordinary')];t.main()
    finally:sys.argv=old_argv
    inherited=json.loads((out/'SYNTHETIC-ordinary/result.json').read_bytes());assert inherited['count']==21
    groups.append('all21_inherited_synthetic_and_mutation_groups')
    c=m.c
    inputs=c.arrays(c.read(H/'candidate-v1/inputs.npz'));matrix=c.arrays(c.read(H/'candidate-v1/matrix-arrays.npz'))
    manifest=c.closed_json(c.read(H/'candidate-v1/manifest.json'));p=m.load_problem(inputs,matrix,manifest)
    cap=t.synthetic_capture(p,inputs,matrix)
    for i in range(8):
        bad={k:v.copy() for k,v in cap.items()};bad['final_arith_status'][6,4,i]^=np.uint32(1)
        groups.append(negative(lambda:m.numerical(bad,p),'arithmetic_census_word_'+str(i)))
    bad={k:v.copy() for k,v in cap.items()};bad['initial_arith_status'][0,0,0]=1
    groups.append(negative(lambda:c.check_capture(bad,inputs,matrix),'dirty_initial_census'))
    result=dict(status='PASS_ABI32_PROSPECTIVE_AUDITOR_SYNTHETIC_TESTS',groups=groups,count=len(groups),
        inherited_groups=21,arithmetic_functions_AST_identical=len(names),solver_executed=False,reference_recomputed=False,
        native_execution=False,network_used=False,synthetic_outputs_not_native_evidence=True,
        audit_source=a.ident(a.read(a.__file__)),test_source=a.ident(a.read(__file__)),parent_wrapper_test_sha256=parent_sha,
        parent_auditor_sha256=a.PARENT_SHA,portable_contract=a.CONTRACT_IDENTITY)
    save(out/'result.json',result);print(json.dumps(result,indent=2))

if __name__=='__main__':
    with patch('subprocess.Popen',side_effect=AssertionError('NO PROCESS')),patch('socket.socket',side_effect=AssertionError('NO NETWORK')):main()
