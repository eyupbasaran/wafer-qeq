"""Offline adapter/source/receipt tests. No network, compiler, SDK or simulator."""
import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import control as c
import derive

PASS='PASS_COMPILED_COMPENSATED_REPEAT_OPERATOR'
STAGES=('FAIL_PREFLIGHT','FAIL_COMPILE','FAIL_MEMORY','FAIL_INITIALIZERS','FAIL_POSTCOMPILE',PASS)

def example(stage=PASS):
    op=dict(status=stage,compile_invocations=0 if stage=='FAIL_PREFLIGHT' else 1,runtime_sessions_requested=0)
    status=dict(status='FAIL_COMMAND' if stage=='FAIL_COMPILE' else 'PASS_COMMAND',
        returncode=2 if stage=='FAIL_COMPILE' else 0,known_terminated=True,timeout=False,
        trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
        monitor_error=None,spawn_error=None,descendants_after_leader_exit=[],termination=None)
    return op,{'logs/compile.status.json':status} if op['compile_invocations'] else {}

def write_json(path,value):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(value),encoding='utf-8')

def synthetic_predecessor(root):
    intended=dict(files={},remote_namespace=c.PRIOR_NAMESPACE)
    operation=dict(status='PASS_PARALLEL_CHECKPOINT_READBACK_ONLY',compile_invocations=0,runtime_sessions_requested=1)
    contents={'package-manifest.json':intended,'operation.json':operation,
              'logs/runtime.status.json':dict(status='PASS_COMMAND',returncode=0,known_terminated=True)}
    retrieved=root/'runtime-v1/retrieved'
    for name,value in contents.items():write_json(retrieved/name,value)
    receipt=dict(job=c.PRIOR_JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False,
        files={n:c.t.item((retrieved/n).read_bytes()) for n in contents},excluded_temporary_files={})
    write_json(retrieved/'retrieval-manifest.json',receipt)
    digest=c.t.sha((retrieved/'retrieval-manifest.json').read_bytes())
    result=dict(status='PASS_COMPLETE_RETRIEVAL',operation_returncode=0,receipt_sha256=digest)
    ack=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=c.PRIOR_JOB,receipt_sha256=digest,
        remote_completion_confirmed=True,all_jobs_received=True,shutdown_timer_cancelled=True,
        final_shutdown_requested=False,final_deadline_uptime=None,
        acknowledged_operation_status=operation['status'],acknowledged_operation_returncode=0)
    write_json(root/'runtime-v1/result.json',result)
    write_json(root/'runtime-v1/intent.json',dict(manifest=intended))
    write_json(root/'acknowledgement-v1/result.json',ack)
    return digest

class Controls(unittest.TestCase):
    def test_exact_pinned_derivation_both_files(self):
        for name in ('control.py','remote.py'):
            self.assertEqual(derive.derive(name,(derive.BASE/name).read_bytes()),(c.HERE/name).read_bytes())
            with self.assertRaises(ValueError):derive.derive(name,(derive.BASE/name).read_bytes()+b' ')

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
        for token in ('time.time()+1500<deadline_epoch','child.wait(timeout=1440)',
            "started['state']['requested'] is False","started['state']['deadline_uptime'] is None",
            "get(prior_job,{}).get('receipt_sha256')==prior_receipt","'ld.lld'",
            "all(v['phase']=='received'","digest(old)==prior_receipt"):
            self.assertIn(token,code)

    def test_one_compiler_no_runtime_and_same_bounds(self):
        text=(c.HERE/'remote.py').read_text();tree=ast.parse(text)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='support' and n.func.attr=='command']
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].args[0].value,'compile')
        for token in ("memory['stored_compute_images']==1000","max_low_memory_end']<=48128",
            "data.inspect_build(ROOT/'build',initializer)",'--fabric-dims=47,27','--max-parallelism=2'):
            self.assertIn(token,text)
        for token in ('SdkRuntime','simulator_driver','sudo','poweroff'):
            self.assertNotIn(token,text)
        parent=c.load(derive.BASE/'remote.py','matched_test_parent_remote')
        self.assertEqual(c.r.BOUNDS,parent.BOUNDS);self.assertEqual(c.r.PARAMS,parent.PARAMS)
        self.assertEqual(c.r.BOUNDS['compile_seconds'],1200)
        self.assertNotEqual(c.r.JOB,parent.JOB);self.assertNotEqual(c.r.NAMESPACE,parent.NAMESPACE)

    def test_launch_has_one_ssh_no_receipt_default_and_no_retry(self):
        text=(c.HERE/'control.py').read_text();tree=ast.parse(text)
        f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='launch')
        calls=[n for n in ast.walk(f) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess']
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].func.attr,'run')
        self.assertIn('ConnectionAttempts=1',c.SSH)
        self.assertNotIn('PRIOR_RECEIPT=',text)
        self.assertIn("'prior_receipt='+repr(contract['receipt_sha256'])",text)
        self.assertIn("prepare(a.prior_receipt)",text)

    def test_ack_exact_new_job_no_shutdown(self):
        code=c.ack_query('a'*64);compile(code,'test-ack','exec')
        self.assertIn(c.CUSTODY_SOURCE,code)
        self.assertIn(c.r.JOB,code);self.assertIn(c.r.NAMESPACE,code)
        self.assertNotIn(c.PRIOR_JOB,code)
        self.assertIn("cmd+['cancel']",code)
        self.assertIn('final_shutdown_requested=False',code)

    def test_actual_package_pair_and_original_inventories(self):
        paths=c.package_paths()
        self.assertEqual(sum(n.startswith('source/') for n in paths),1009)
        cm=json.loads(paths['candidate-manifest.json'].read_bytes())
        im=json.loads(paths['initializer-manifest.json'].read_bytes())
        ref=json.loads(paths['compensated-reference-manifest.json'].read_bytes())
        c.verify_pair(cm,ref,im);c.r.verify_pair(cm,ref,im)
        self.assertEqual(sum(n.startswith('source/matrix/') for n in paths),1000)
        self.assertEqual({n for n in cm['sources'] if cm['sources'][n]!=ref['sources'][n]},
                         {'hypersparse_spmv/pe.csl','kernel.csl'})
        self.assertEqual(cm['original_sources'],im['sources'])
        self.assertFalse(any('expected' in n or 'outputs.npz' in n or 'driver.py' in n for n in paths))
        self.assertLess(sum(p.stat().st_size for p in paths.values()),64*1024**2)

    def test_pair_rejects_extra_changes_or_misbound_reference(self):
        cm=json.loads((c.CANDIDATE/'candidate-v1/manifest.json').read_bytes())
        ref=json.loads((c.COMPENSATED/'candidate-v1/manifest.json').read_bytes())
        im=json.loads((c.ORIGINAL/'initializer-manifest.json').read_bytes())
        for name in ('matrix/pe_0000.csl','hypersparse_spmv/layout.csl'):
            altered=copy.deepcopy(cm);altered['sources'][name]['sha256']='a'*64
            for verifier in (c.verify_pair,c.r.verify_pair):
                with self.assertRaises(ValueError):verifier(altered,ref,im)
        altered=copy.deepcopy(cm);altered['parent_manifest_sha256']='a'*64
        with self.assertRaises(ValueError):c.verify_pair(altered,ref,im)

    def test_no_ordinary_numerical_gate_in_qualification(self):
        names=set(c.qualification_paths())
        self.assertNotIn('directional-model',names);self.assertNotIn('native-microprobe-audit',names)
        text=(c.HERE/'control.py').read_text()
        self.assertNotIn('all_12_cases_pass_screen',text)
        self.assertIn('A matched ordinary numerical rejection remains a valid acknowledged predecessor',text)

    def test_prior_requires_explicit_receipt_before_any_file_access(self):
        for value in (None,'','a'*63,'A'*64,'g'*64,True,64):
            with self.assertRaises(ValueError):c.prior(value)

    def test_prior_validates_actual_receipt_ack_and_all_returned_bytes(self):
        with tempfile.TemporaryDirectory(prefix='test-prior-',dir=c.HERE) as td:
            root=Path(td);receipt=synthetic_predecessor(root)
            with patch.object(c,'PRIOR',root):
                proof=c.prior(receipt)
                self.assertEqual(proof['receipt_sha256'],receipt)
                self.assertEqual(set(proof['files']),{'result','ack','intent','receipt'})
                path=root/'runtime-v1/retrieved/logs/runtime.status.json'
                path.write_text('tamper',encoding='utf-8')
                with self.assertRaises(ValueError):c.prior(receipt)

    def test_prior_missing_or_false_ack_is_rejected(self):
        for change in ({'remote_completion_confirmed':False},{'receipt_sha256':'a'*64},
            {'job':'wrong'},{'final_shutdown_requested':True},{'final_deadline_uptime':123},
            {'all_jobs_received':False},{'shutdown_timer_cancelled':False}):
            with tempfile.TemporaryDirectory(prefix='test-prior-',dir=c.HERE) as td:
                root=Path(td);receipt=synthetic_predecessor(root)
                path=root/'acknowledgement-v1/result.json';value=json.loads(path.read_text());value.update(change)
                write_json(path,value)
                with patch.object(c,'PRIOR',root):
                    with self.assertRaises(ValueError):c.prior(receipt)
        with tempfile.TemporaryDirectory(prefix='test-prior-',dir=c.HERE) as td:
            with patch.object(c,'PRIOR',Path(td)):
                with self.assertRaises((ValueError,OSError)):c.prior('a'*64)

    def test_remote_and_local_pair_implementation_identical(self):
        local=(c.HERE/'control.py').read_text();remote=(c.HERE/'remote.py').read_text()
        pair=derive.PAIR.strip()
        self.assertEqual(local.count(pair),1);self.assertEqual(remote.count(pair),1)
        self.assertIn("identity(root/'compensated-reference-manifest.json')['sha256']==COMPENSATED_SHA",remote)
        self.assertIn("identity(root/'changes.diff')==candidate['diff']",remote)
        self.assertNotIn('matched-changes.diff',remote)


    def test_sequence_and_arithmetic_lineage_are_fixed(self):
        cm=json.loads((c.CANDIDATE/'candidate-v1/manifest.json').read_bytes())
        ref=json.loads((c.COMPENSATED/'candidate-v1/manifest.json').read_bytes())
        im=json.loads((c.ORIGINAL/'initializer-manifest.json').read_bytes())
        for change in ({'sequence':[]},{'extra_declared_data_bytes':True},
            {'arithmetic_reset_status_routing_and_protocol_unchanged':False},
            {'all1000_matrix_initializers_byte_identical':False}):
            altered=copy.deepcopy(cm);altered.update(change)
            for verifier in (c.verify_pair,c.r.verify_pair):
                with self.assertRaises(ValueError):verifier(altered,ref,im)
        self.assertEqual(c.PRIOR_JOB,'qeq-matched-ordinary-checkpoint55-runtime-v1-20260923')
        self.assertEqual(c.CANDIDATE_SHA,'8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a')

    def test_closed_compile_receipt_and_tamper(self):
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
            write_json(root/'retrieval-manifest.json',manifest)
            done={k:manifest[k] for k in ('job','returncode','guard_phase','shutdown_armed')}
            proof=c.t.verify_return(root,intended,c.r.JOB,done)
            self.assertEqual(proof['operation']['runtime_sessions_requested'],0)
            (root/'source/example.csl').write_bytes(b'tampered')
            with self.assertRaises(ValueError):c.t.verify_return(root,intended,c.r.JOB,done)

if __name__=='__main__':unittest.main(verbosity=2)
