"""Offline control/source/custody tests; no network, compiler or runtime."""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import control as c
import derive

PARENT=c.ROOT/'continuation_research_20260923/compensated_repeat_v1/compile_control_v1/test_control.py'
assert hashlib.sha256(PARENT.read_bytes()).hexdigest()=='37dc9d8f160f392044f9f2ec2a3df71c5ac93fd058794370a9510f97ac3ed17b'
spec=importlib.util.spec_from_file_location('compile_test_parent',PARENT)
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
p.PASS='PASS_COMPILED_ROW_OWNED1D_OPERATOR'
p.STAGES=('FAIL_PREFLIGHT','FAIL_COMPILE','FAIL_MEMORY','FAIL_INITIALIZERS','FAIL_POSTCOMPILE',p.PASS)
original_example=p.example;p.example=lambda stage=p.PASS:original_example(stage)


def write(path,value):
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('x') as f:json.dump(value,f)


def predecessor(root,stage='PASS_RESIDENT_COMPENSATED_PROBE_READBACK_ONLY',mutation=None):
    session=int(stage!='FAIL_PREFLIGHT');rc=0 if stage.startswith('PASS_') else 2
    op=dict(status=stage,compile_invocations=0,runtime_sessions_requested=session,automatic_retry=False,cleanup=False)
    log=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None,
        timeout=False,trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
        monitor_error=None,spawn_error=None,descendants_after_leader_exit=[])
    if stage=='FAIL_RUNTIME':log.update(status='FAIL_COMMAND',returncode=-15,timeout=True,termination=dict(known_terminated=True))
    if mutation:mutation(op,log)
    intended=dict(files={},remote_namespace=c.PRIOR_NAMESPACE)
    contents={'package-manifest.json':intended,'operation.json':op}
    if session:contents['logs/runtime.status.json']=log
    retrieved=root/'runtime-v1/retrieved'
    for n,v in contents.items():write(retrieved/n,v)
    receipt=dict(job=c.PRIOR_JOB,returncode=rc,guard_phase='awaiting_results',shutdown_armed=False,
        files={n:c.t.item((retrieved/n).read_bytes()) for n in contents},excluded_temporary_files={})
    write(retrieved/'retrieval-manifest.json',receipt)
    digest=c.t.sha((retrieved/'retrieval-manifest.json').read_bytes())
    write(root/'runtime-v1/result.json',dict(status='PASS_COMPLETE_RETRIEVAL',operation_returncode=rc,receipt_sha256=digest))
    write(root/'runtime-v1/intent.json',dict(manifest=intended))
    write(root/'acknowledgement-v1/result.json',dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=c.PRIOR_JOB,
        receipt_sha256=digest,remote_completion_confirmed=True,all_jobs_received=True,shutdown_timer_cancelled=True,
        final_shutdown_requested=False,final_deadline_uptime=None,acknowledged_operation_status=stage,
        acknowledged_operation_returncode=rc))
    return digest


class Controls(unittest.TestCase):
    def test_frozen_derived_outputs(self):
        for name in derive.PINS:
            parent=derive.ELF if name=='elf_initializers.py' else derive.BASE/name
            self.assertEqual(derive.derive(name,parent.read_bytes()),(c.HERE/name).read_bytes())
            with self.assertRaises(ValueError):derive.derive(name,parent.read_bytes()+b' ')

    def test_actual_closed_package_and_contract(self):
        paths=c.package_paths();cm=json.loads(paths['candidate-manifest.json'].read_bytes())
        im=json.loads(paths['initializer-manifest.json'].read_bytes())
        self.assertEqual(sum(n.startswith('source/') for n in paths),1004)
        self.assertEqual(sum(n.startswith('source/matrix/') for n in paths),1000)
        self.assertLess(sum(x.stat().st_size for x in paths.values()),64*1024**2)
        self.assertFalse(any('driver.py' in n or 'expected' in n or 'outputs.npz' in n for n in paths))
        for verifier in (c.verify_sources_contract,c.r.verify_sources_contract):
            verifier(cm,im)
            for field,value in [('epoch',2),('ordinary_mode',True),('fit_proven',True),('external_starts_max',2),
                                ('source_file_count',1003),('matrix_h2d_operations',1)]:
                bad=copy.deepcopy(cm);bad[field]=value
                with self.assertRaises(ValueError):verifier(bad,im)
        self.assertEqual(set(c.qualification_paths()),{'derive.py','test_control.py','test_initializers.py','tests-v1/result.json',
            'candidate-source-tests','candidate-derivation-capture'})

    def test_one_compiler_bounds_and_new_parameters(self):
        s=(c.HERE/'remote.py').read_text();tree=ast.parse(s)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='support' and n.func.attr=='command']
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].args[0].value,'compile')
        self.assertEqual(c.r.PARAMS,dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_row_group_nnz=1310))
        self.assertEqual([c.r.BOUNDS[k] for k in ('compile_seconds','runner_seconds','outer_seconds','transport_seconds','deadline_seconds')],
            [1200,1380,1440,1800,2400])
        for token in ("memory['stored_compute_images']==1000","memory['max_low_memory_end']<=48128",
            "data.inspect_build(ROOT/'build',initializer)",'--max-parallelism=2','--fabric-dims=47,27'):
            self.assertIn(token,s)
        for token in ('SdkRuntime','simulator_driver','poweroff','sudo'):self.assertNotIn(token,s)
        self.assertEqual(c.PRIOR_JOB,'qeq-resident-compensated-probe-runtime-v1-20260923')
        self.assertEqual(c.r.JOB,'qeq-row-owned1d-spmv-compile-v1-20260923')

    def test_actual_predecessor_can_be_success_or_preserved_failure(self):
        for stage in ('FAIL_PREFLIGHT','FAIL_RUNTIME','FAIL_POSTRUNTIME_CUSTODY','PASS_RESIDENT_COMPENSATED_PROBE_READBACK_ONLY'):
            with tempfile.TemporaryDirectory(dir=c.HERE) as td:
                root=Path(td);receipt=predecessor(root,stage)
                with patch.object(c,'PRIOR',root):
                    result=c.prior(receipt);self.assertEqual(result['operation_status'],stage)
                    self.assertEqual(result['operation_returncode'],0 if stage.startswith('PASS_') else 2)
                    (root/'runtime-v1/retrieved/operation.json').write_bytes(b'tamper')
                    with self.assertRaises(ValueError):c.prior(receipt)

    def test_predecessor_stage_counts_and_unresolved_runtime_fail_closed(self):
        mutations=[lambda op,log:op.update(runtime_sessions_requested=2),lambda op,log:op.update(compile_invocations=True),
            lambda op,log:op.update(status='UNKNOWN'),lambda op,log:op.update(automatic_retry=True),
            lambda op,log:log.update(known_terminated=False),lambda op,log:log.update(returncode=True),
            lambda op,log:log.update(termination=dict(known_terminated=False)),
            lambda op,log:log.update(status='NOT_STARTED')]
        for mutate in mutations:
            with tempfile.TemporaryDirectory(dir=c.HERE) as td:
                root=Path(td);receipt=predecessor(root,'FAIL_RUNTIME',mutate)
                with patch.object(c,'PRIOR',root):
                    with self.assertRaises(ValueError):c.prior(receipt)

    def test_exact_ack_and_shutdown_cancellation_required(self):
        for field,value in [('remote_completion_confirmed',False),('receipt_sha256','a'*64),('job','wrong'),
            ('shutdown_timer_cancelled',False),('final_deadline_uptime',30),('all_jobs_received',False),
            ('final_shutdown_requested',True),('acknowledged_operation_status','wrong')]:
            with tempfile.TemporaryDirectory(dir=c.HERE) as td:
                root=Path(td);receipt=predecessor(root,'FAIL_RUNTIME')
                path=root/'acknowledgement-v1/result.json';v=json.loads(path.read_bytes());v[field]=value;path.write_text(json.dumps(v))
                with patch.object(c,'PRIOR',root):
                    with self.assertRaises(ValueError):c.prior(receipt)


for name in ('test_all_admitted_stages','test_no_runtime_any_stage','test_compiler_count_stage_contradictions',
             'test_no_unresolved_or_failed_compiler_as_success','test_later_stages_require_clean_compile',
             'test_bootstrap_guard_custody_and_deadline','test_launch_has_one_ssh_no_receipt_default_and_no_retry',
             'test_ack_exact_new_job_no_shutdown','test_prior_requires_explicit_receipt_before_any_file_access',
             'test_closed_compile_receipt_and_tamper'):
    setattr(Controls,name,getattr(p.Controls,name))


if __name__=='__main__':
    import test_initializers
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(Controls),
                           unittest.defaultTestLoader.loadTestsFromModule(test_initializers)])
    raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
