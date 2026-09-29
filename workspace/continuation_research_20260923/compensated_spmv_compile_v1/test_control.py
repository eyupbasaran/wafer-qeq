"""Offline compile-only control tests; no network, compiler, SDK, or runtime."""
import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
import control as c
import derive

PASS='PASS_COMPILED_COMPENSATED_ORDINARY_OPERATOR'
STAGES=('FAIL_PREFLIGHT','FAIL_COMPILE','FAIL_MEMORY','FAIL_INITIALIZERS','FAIL_POSTCOMPILE',PASS)

def example(stage=PASS):
    op=dict(status=stage,compile_invocations=0 if stage=='FAIL_PREFLIGHT' else 1,runtime_sessions_requested=0)
    status=dict(status='FAIL_COMMAND' if stage=='FAIL_COMPILE' else 'PASS_COMMAND',
        returncode=2 if stage=='FAIL_COMPILE' else 0,known_terminated=True,timeout=False,
        trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
        monitor_error=None,spawn_error=None,descendants_after_leader_exit=[],termination=None)
    return op,{'logs/compile.status.json':status} if op['compile_invocations'] else {}

class Controls(unittest.TestCase):
    def test_exact_pinned_derivation(self):
        self.assertEqual(derive.derive(derive.BASE.read_bytes()),(c.HERE/'control.py').read_bytes())

    def test_all_admitted_stages(self):
        for stage in STAGES:
            op,logs=example(stage);c.validate_custody(op,logs.__getitem__)

    def test_no_runtime_any_stage(self):
        for stage in STAGES:
            for sessions in (1,2,-1,True,False,'0',0.0):
                op,logs=example(stage);op['runtime_sessions_requested']=sessions
                with self.assertRaises(ValueError):c.validate_custody(op,logs.__getitem__)

    def test_compiler_count_stage_contradictions(self):
        for stage in STAGES:
            for count in (-1,2,True,False,1.0,'1',None):
                op,logs=example(stage);op['compile_invocations']=count
                with self.assertRaises(ValueError):c.validate_custody(op,logs.__getitem__)

    def test_no_unresolved_or_failed_compiler_as_success(self):
        for key,value in {'known_terminated':False,'returncode':True,'timeout':True,
                'monitor_error':'bad','termination':{},'status':'FAIL_COMMAND',
                'spawn_error':'bad','descendants_after_leader_exit':[3]}.items():
            op,logs=example();logs['logs/compile.status.json'][key]=value
            with self.assertRaises(ValueError):c.validate_custody(op,logs.__getitem__)

    def test_later_stages_require_clean_compile(self):
        for stage in STAGES[2:]:
            op,logs=example(stage);logs['logs/compile.status.json']['returncode']=2
            with self.assertRaises(ValueError):c.validate_custody(op,logs.__getitem__)

    def test_bootstrap_guard_custody_and_deadline(self):
        code=c.bootstrap();compile(code,'test-bootstrap','exec')
        self.assertIn(c.CUSTODY_SOURCE,code)
        self.assertLess(code.index('validate_custody(operation,'),code.index("guard+['finish'"))
        self.assertLess(code.index("guard+['begin',job]"),code.index('root.mkdir'))
        self.assertIn('time.time()+1500<deadline_epoch',code)
        self.assertIn('child.wait(timeout=1440)',code)
        self.assertIn("started['state']['requested'] is False",code)
        self.assertIn("started['state']['deadline_uptime'] is None",code)
        self.assertIn("get(prior_job,{}).get('receipt_sha256')==prior_receipt",code)
        self.assertIn("'ld.lld'",code)

    def test_one_compiler_no_runtime_source(self):
        tree=ast.parse((c.HERE/'remote.py').read_text())
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='support' and n.func.attr=='command']
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].args[0].value,'compile')
        text=(c.HERE/'remote.py').read_text()
        self.assertIn('max_low_memory_end\']<=48128',text)
        self.assertIn('data.inspect_build(ROOT/\'build\',initializer)',text)
        self.assertIn('--fabric-dims=47,27',text)
        self.assertNotIn('SdkRuntime',text)
        self.assertNotIn('simulator_driver',text)
        self.assertEqual(c.r.BOUNDS['compile_seconds'],1200)
        self.assertLess(c.r.BOUNDS['compile_seconds'],c.r.BOUNDS['runner_seconds'])
        self.assertLess(c.r.BOUNDS['runner_seconds'],c.r.BOUNDS['outer_seconds'])

    def test_launch_has_one_ssh_and_no_retry(self):
        tree=ast.parse((c.HERE/'control.py').read_text())
        f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='launch')
        calls=[n for n in ast.walk(f) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess']
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].func.attr,'run')
        self.assertIn('ConnectionAttempts=1',c.SSH)
        self.assertIn('ubuntu@13.60.34.91',c.SSH)

    def test_ack_exact_new_job_no_shutdown(self):
        code=c.ack_query('a'*64);compile(code,'test-ack','exec')
        self.assertIn(c.CUSTODY_SOURCE,code)
        self.assertIn(c.r.JOB,code);self.assertIn(c.r.NAMESPACE,code)
        self.assertNotIn(c.PRIOR_JOB,code)
        self.assertIn("cmd+['cancel']",code)
        self.assertIn('final_shutdown_requested=False',code)

    def test_frozen_candidate_and_original_initializer_are_distinct(self):
        paths=c.package_paths()
        self.assertEqual(sum(n.startswith('source/') for n in paths),1009)
        cm=json.loads(paths['candidate-manifest.json'].read_bytes())
        im=json.loads(paths['initializer-manifest.json'].read_bytes())
        self.assertNotEqual(cm['sources'],im['sources'])
        self.assertEqual(cm['original_sources'],im['sources'])
        self.assertEqual(sum(n.startswith('source/matrix/') for n in paths),1000)
        self.assertFalse(any('expected' in n or 'outputs.npz' in n or 'driver.py' in n for n in paths))

    def test_previous_ack_and_compiler_flag_observed(self):
        c.prior()
        status=json.loads((c.PRIOR/'attempt-v1/retrieved/logs/compile.status.json').read_bytes())
        self.assertEqual(status['returncode'],0)
        self.assertIn('--max-parallelism=2',status['args'])

class CustodyRoundTrip(unittest.TestCase):
    def test_closed_complete_and_tampered_receipt(self):
        with tempfile.TemporaryDirectory(prefix='test-receipt-',dir=c.HERE) as td:
            root=Path(td);op,logs=example()
            intended=dict(files={'source/example.csl':c.t.item(b'example')})
            raw={'source/example.csl':b'example','operation.json':json.dumps(op).encode(),
                'package-manifest.json':json.dumps(intended).encode(),
                **{n:json.dumps(v).encode() for n,v in logs.items()}}
            for n,b in raw.items():
                p=root/n;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(b)
            manifest=dict(job=c.r.JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False,
                files={n:c.t.item(b) for n,b in raw.items()},excluded_temporary_files={})
            (root/'retrieval-manifest.json').write_text(json.dumps(manifest))
            done={k:manifest[k] for k in ('job','returncode','guard_phase','shutdown_armed')}
            proof=c.t.verify_return(root,intended,c.r.JOB,done)
            self.assertEqual(proof['operation']['runtime_sessions_requested'],0)
            (root/'source/example.csl').write_bytes(b'tampered')
            with self.assertRaises(ValueError):c.t.verify_return(root,intended,c.r.JOB,done)

if __name__=='__main__':unittest.main(verbosity=2)
