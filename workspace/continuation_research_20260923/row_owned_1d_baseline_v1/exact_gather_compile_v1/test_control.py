"""Bounded synthetic custody and actual local source/path checks; no preparation or launch."""
import ast
import copy
import json
from pathlib import Path
import types
import unittest
import derive as d

SYNTHETIC_RECEIPT='f'*64
RAW=d.outputs(SYNTHETIC_RECEIPT)

def function(raw,name,scope):
    nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name==name]
    d.need(len(nodes)==1,'Unique function '+name)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'test:'+name,'exec'),scope)
    return scope[name]

def gate_lookup(mutation=None):
    passed=dict(returncode=0,known_terminated=True,passed=True,failure=None)
    synthetic={d.HERE/'tests-v4/result.json':json.dumps(passed).encode(),
        d.HERE/'test_initializers.py':RAW['test_initializers.py']}
    for path in (d.CANDIDATE/'tests-v2/result.json',d.CANDIDATE/'preparation-v1/result.json'):
        synthetic[path]=d.read(path)
    if mutation:
        path,key,value=mutation;r=json.loads(synthetic[path]);r[key]=value;synthetic[path]=json.dumps(r).encode()
    reads=[]
    def regular(path):
        path=Path(path);reads.append(path);return synthetic[path] if path in synthetic else d.read(path)
    scope=dict(HERE=d.HERE,CANDIDATE=d.CANDIDATE,need=d.need,json=json,
        t=types.SimpleNamespace(regular_bytes=regular,item=d.item),prior=lambda receipt:{},package_paths=lambda:{})
    function(RAW['control.py'],'qualification_paths',scope)
    node=next(n for n in ast.parse(RAW['control.py']).body if isinstance(n,ast.FunctionDef) and n.name=='prepare')
    index=next(i for i,n in enumerate(node.body) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='pins' for x in n.targets))
    node.body=node.body[:index]
    exec(compile(ast.Module(body=[node],type_ignores=[]),'qualification-prefix','exec'),scope)
    scope['prepare'](SYNTHETIC_RECEIPT)
    return scope['qualification_paths'](),reads

def custody_fixture(stage='PASS_COMPILED_ROW_OWNED1D_FULL_P2_SOLVER',mutation=None):
    # Execute the actual pinned predecessor's stage validator, with synthetic evidence files.
    source=d.read(d.PRIOR/'control.py');tree=ast.parse(source)
    assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='CUSTODY_SOURCE' for x in n.targets))
    scope={'need':d.need};exec(assignment.value.value,scope)
    stages={'PASS_COMPILED_ROW_OWNED1D_FULL_P2_SOLVER':(1,0),'FAIL_COMPILE':(1,2),'FAIL_MEMORY':(1,2),'FAIL_PREFLIGHT':(0,2)}
    count,rc=stages[stage]
    operation=dict(status=stage,compile_invocations=count,runtime_sessions_requested=0,automatic_retry=False,cleanup=False)
    log=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None,
        timeout=False,trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
        monitor_error=False,spawn_error=False,descendants_after_leader_exit=False)
    if stage=='FAIL_COMPILE':log.update(status='FAIL_COMMAND',returncode=-15,timeout=True,termination={'known_terminated':True})
    receipt_raw=json.dumps(dict(job=d.PRIOR_JOB)).encode();receipt=d.item(receipt_raw)['sha256']
    result=dict(status='PASS_COMPLETE_RETRIEVAL',operation_returncode=rc,receipt_sha256=receipt,returncode=0,ssh_known_terminated=True)
    ack=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=d.PRIOR_JOB,receipt_sha256=receipt,remote_completion_confirmed=True,
        returncode=0,ssh_known_terminated=True,all_jobs_received=True,shutdown_timer_cancelled=True,
        final_shutdown_requested=False,final_deadline_uptime=None,live_compiler_linker_container_simulator=[],
        acknowledged_operation_status=stage,acknowledged_operation_returncode=rc,acknowledged_runtime_sessions=0)
    intent=dict(manifest=dict(remote_namespace=d.PRIOR_NAMESPACE))
    records=dict(result=result,ack=ack,intent=intent,operation=operation,log=log)
    if mutation:
        section,key,value=mutation;records[section][key]=value
    data={d.PRIOR/'attempt-v1/result.json':json.dumps(result).encode(),
        d.PRIOR/'acknowledgement-v1/result.json':json.dumps(ack).encode(),
        d.PRIOR/'attempt-v1/intent.json':json.dumps(intent).encode(),
        d.PRIOR/'attempt-v1/retrieved/retrieval-manifest.json':receipt_raw}
    def regular(path):return data[Path(path)] if Path(path) in data else d.read(path)
    verified=[]
    def verify(*args):
        scope['validate_custody'](operation,lambda name:log)
        expected=0 if stage=='PASS_COMPILED_ROW_OWNED1D_FULL_P2_SOLVER' else 2
        d.need(rc==expected,'Synthetic verifier result exit')
        verified.append(True)
        return dict(receipt_sha256=receipt,operation_returncode=rc,operation=operation)
    ns=dict(need=d.need,t=types.SimpleNamespace(regular_bytes=regular,item=d.item,sha=lambda raw:d.item(raw)['sha256']),
        json=json,PRIOR=d.PRIOR,PRIOR_PINS=d.PRIOR_PINS,PRIOR_JOB=d.PRIOR_JOB,PRIOR_NAMESPACE=d.PRIOR_NAMESPACE,
        EXPECTED_PRIOR_RECEIPT=receipt,load=lambda *args:types.SimpleNamespace(t=types.SimpleNamespace(verify_return=verify)))
    exec(d.PRIOR_FUNCTION,ns)
    result=ns['prior'](receipt);d.need(verified==[True],'Underlying custody verifier used once');return result

class Tests(unittest.TestCase):
    def test_parent_pins_and_syntax(self):
        for name,raw in RAW.items():
            compile(raw,name,'exec');self.assertEqual(d.item(d.read(d.BASE/name))['sha256'],d.PINS[name])
            with self.assertRaises(ValueError):d.transform(name,d.read(d.BASE/name)+b' ',SYNTHETIC_RECEIPT)
        for name in ('elf_initializers.py','test_initializers.py'):self.assertEqual(RAW[name],d.read(d.BASE/name))

    def test_every_qualification_lookup_executes(self):
        paths,reads=gate_lookup()
        self.assertEqual(set(paths),{'derive.py','test_control.py','test_initializers.py','tests-v4/result.json','candidate-source-tests','candidate-derivation-capture'})
        for path in paths.values():self.assertIn(path,reads)
        for name in ('tests-v4/result.json','candidate-source-tests','candidate-derivation-capture'):
            self.assertEqual(reads.count(paths[name]),2)

    def test_every_qualification_rejects_bad_capture(self):
        for path in (d.HERE/'tests-v4/result.json',d.CANDIDATE/'tests-v2/result.json',d.CANDIDATE/'preparation-v1/result.json'):
            for key,value in [('returncode',1),('returncode',False),('known_terminated',False),('passed',False),('failure','synthetic')]:
                with self.subTest(path=path,key=key),self.assertRaises(ValueError):gate_lookup((path,key,value))

    def test_exact_candidate_contract_and_all_sources(self):
        raw=d.read(d.CANDIDATE/'candidate-v1/manifest.json');self.assertEqual(d.item(raw)['sha256'],d.CANDIDATE_SHA)
        cm=json.loads(raw);im=json.loads(d.read(d.CANDIDATE/'candidate-v1/initializer-manifest.json'))
        for name in ('control.py','remote.py'):
            scope=dict(need=d.need,INITIALIZER_SHA='da63064fa76b12dffc4ba43d860da480e9c508ee84fb8b783850fde1d3802aab')
            check=function(RAW[name],'verify_sources_contract',scope);check(cm,im)
            for field,value in [('schema','row-owned1d-replicated-vector-source-v1'),('ordinary_mode',1),('epoch',2),
                ('full_solver_implemented',True),('changed_source_files',['kernel.csl','layout.csl'])]:
                bad=copy.deepcopy(cm);bad[field]=value
                with self.assertRaises(ValueError):check(bad,im)
        for name,pin in cm['sources'].items():self.assertEqual(d.item(d.read(d.CANDIDATE/'candidate-v1/source'/name)),pin)
        self.assertEqual(len(cm['sources']),1004)

    def test_completed_pass_failure_and_terminated_timeout_admitted(self):
        for stage in ('PASS_COMPILED_ROW_OWNED1D_FULL_P2_SOLVER','FAIL_COMPILE','FAIL_MEMORY','FAIL_PREFLIGHT'):
            with self.subTest(stage=stage):self.assertEqual(custody_fixture(stage)['operation_status'],stage)

    def test_custody_failure_and_ack_mismatch_rejected(self):
        mutations=[('ack','returncode',1),('ack','ssh_known_terminated',False),('ack','acknowledged_runtime_sessions',1),
            ('ack','acknowledged_operation_status','FAIL_COMPILE'),('ack','shutdown_timer_cancelled',False),
            ('ack','live_compiler_linker_container_simulator',[42]),('result','ssh_known_terminated',False),
            ('result','operation_returncode',False),('operation','compile_invocations',2),('operation','runtime_sessions_requested',1),
            ('operation','automatic_retry',True),('log','known_terminated',False),('log','timeout',True)]
        for mutation in mutations:
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):custody_fixture(mutation=mutation)

    def test_actual_receipt_not_defaulted_or_operationally_generated(self):
        for bad in (None,'','placeholder','0'*63):
            with self.assertRaises(ValueError):d.outputs(bad)
        for name in ('control.py','remote.py','derivation.json','preparation.json','attempt-v1'):
            self.assertFalse((d.HERE/name).exists(),name)

    def test_bootstrap_ack_and_package_paths_execute_locally(self):
        base=d.load(d.BASE/'control.py','exact_compile_synthetic_base')
        remote=dict(__file__=str(d.HERE/'remote.py'),__name__='prospective_remote_no_main')
        exec(RAW['remote.py'],remote)
        scope=dict(base.__dict__);scope.update(HERE=d.HERE,CANDIDATE=d.CANDIDATE,CANDIDATE_SHA=d.CANDIDATE_SHA,
            r=types.SimpleNamespace(**remote))
        assignment=next(n for n in ast.parse(RAW['control.py']).body if isinstance(n,ast.Assign)
            and any(isinstance(x,ast.Name) and x.id=='CUSTODY_SOURCE' for x in n.targets))
        scope['CUSTODY_SOURCE']=assignment.value.value
        code=function(RAW['control.py'],'bootstrap',scope)();compile(code,'prospective-bootstrap','exec')
        code=function(RAW['control.py'],'ack_query',scope)(SYNTHETIC_RECEIPT);compile(code,'prospective-ack','exec')
        reads=[]
        def regular(path):
            path=Path(path);reads.append(path)
            if path.parent==d.HERE and path.name in RAW:return RAW[path.name]
            return base.t.regular_bytes(path)
        helper=d.load(d.BASE/'elf_initializers.py','prospective_package_initializer')
        scope['load']=lambda path,name:helper if Path(path)==d.HERE/'elf_initializers.py' else base.load(path,name)
        scope['t']=types.SimpleNamespace(**{**base.t.__dict__,'regular_bytes':regular})
        function(RAW['control.py'],'verify_sources_contract',scope)
        paths=function(RAW['control.py'],'package_paths',scope)()
        self.assertEqual(len(paths),1011)
        for name,path in paths.items():
            self.assertGreater(len(regular(path)),0,name)
        self.assertEqual(paths['remote.py'],d.HERE/'remote.py')
        self.assertEqual(paths['candidate-manifest.json'],d.CANDIDATE/'candidate-v1/manifest.json')

    def test_bounds_and_zero_runtime(self):
        text=RAW['remote.py'].decode()
        for token in ('compile_seconds=1200','runner_seconds=1380','outer_seconds=1440','transport_seconds=1800',
            'deadline_seconds=2400','--max-parallelism=2',"memory['max_low_memory_end']<=48128",'runtime_sessions_requested=0'):
            self.assertIn(token,text)
        calls=[n for n in ast.walk(ast.parse(text)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='support' and n.func.attr=='command']
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].args[0].value,'compile')
        self.assertIn(d.JOB,text);self.assertIn(d.NAMESPACE,text)
        self.assertNotIn('row-owned1d-spmv-compile-v2',RAW['control.py'].decode()+text)

if __name__=='__main__':
    d.load(d.BASE/'elf_initializers.py','elf_initializers')
    # import helper is side-effect free; make its module visible to the preserved test module.
    import sys
    sys.modules['elf_initializers']=d.load(d.BASE/'elf_initializers.py','elf_initializers')
    old=d.load(d.BASE/'test_initializers.py','exact_gather_initializer_tests')
    old.HERE=d.HERE;old.CANDIDATE=d.CANDIDATE/'candidate-v1'
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(Tests),unittest.defaultTestLoader.loadTestsFromModule(old)])
    raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
