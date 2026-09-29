"""Tiny fake custody tests; no source/policy/reference computation."""
from pathlib import Path
from types import SimpleNamespace
import contextlib
import copy
import io
import json
import tempfile
import unittest
from unittest import mock
import numpy as np
import custody as c


def fresh(prefix):
    return Path(tempfile.mkdtemp(prefix=prefix,dir=Path(__file__).parent))


class CustodyTests(unittest.TestCase):
    def outer_fixture(self):
        d=fresh('outer-test-')
        args=SimpleNamespace(driver=d/'driver.py',bundle=d/'solver-only/manifest.json',
            plan=d/'PLAN.md',case_result=d/'case/result.json',arm='csr',
            bundle_sha256='a'*64,plan_sha256='b'*64)
        intent={'allowance_seconds':120.,'sampled_rss_and_output_limit_bytes':2*1024**3,
                'environment':{k:'1' for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')}}
        command=['python','-B',str(args.driver),'--bundle',str(args.bundle.parent),
                 '--bundle-sha256',args.bundle_sha256,'--plan',str(args.plan),
                 '--plan-sha256',args.plan_sha256,'--arm','csr','--output',str(args.case_result.parent),'--allowance','120']
        outer={'passed':True,'known_terminated':True,'returncode':0,'processes':1,'failure':None,
               'limit_seconds':120.,'wall_seconds':2.,'cpu_seconds':1.,'command':command}
        return outer,args,intent

    def test_clean_outer_and_negative_process_gates(self):
        o,a,i=self.outer_fixture();c.check_outer(o,a,i)
        for key,value in [('passed',False),('known_terminated',False),('returncode',2),('processes',2),
                          ('processes',True),('failure','timeout'),('cpu_accounting_error','missing'),
                          ('wall_seconds',121.),('cpu_seconds',float('nan'))]:
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                c.check_outer({**o,key:value},a,i)

    def test_outer_wrong_arm_duplicate_argument_and_environment(self):
        o,a,i=self.outer_fixture()
        wrong=copy.deepcopy(o);wrong['command'][wrong['command'].index('--arm')+1]='blocked'
        with self.assertRaises(ValueError):c.check_outer(wrong,a,i)
        wrong=copy.deepcopy(o);wrong['command']+=['--arm','csr']
        with self.assertRaises(ValueError):c.check_outer(wrong,a,i)
        wrong=copy.deepcopy(i);wrong['environment']['OMP_NUM_THREADS']='2'
        with self.assertRaises(ValueError):c.check_outer(o,a,wrong)

    def test_case_resources_cannot_exceed_parent_or_samples(self):
        record={'case_wall_seconds':1.,'case_cpu_seconds':.8,
                'peak_sampled_rss_bytes':1,'peak_sampled_output_bytes':1}
        parent={'wall_seconds':2.,'cpu_seconds':1.}
        c.case_resources(record,parent)
        for key,value in [('case_cpu_seconds',1.1),('case_wall_seconds',3.),
                          ('peak_sampled_rss_bytes',2*1024**3+1),('peak_sampled_output_bytes',True)]:
            with self.assertRaises(ValueError):c.case_resources({**record,key:value},parent)

    def test_new_invocation_names_and_exact_types(self):
        record={'case_id':'R1_1000','arm':'csr','status':'ITERATION_CAP','no_reference_inputs':True,
                'performance_result':None,'child_processes_launched':0,'candidate_invocations_started':1}
        c.case_scope(record,'csr')
        for key,value in [('child_processes_launched',1),('candidate_invocations_started',0),
                          ('candidate_invocations_started',True),('status','FAIL_INFRASTRUCTURE_OR_EVIDENCE'),
                          ('no_reference_inputs',False),('arm','blocked')]:
            with self.assertRaises(ValueError):c.case_scope({**record,key:value},'csr')
        wrong=dict(record);del wrong['child_processes_launched'];wrong['scientific_processes_launched']=0
        with self.assertRaises(ValueError):c.case_scope(wrong,'csr')

    def test_scientific_false_acceptance_and_cap_are_not_infrastructure(self):
        fail={'endpoint_quality':{'joint_pass':False}}
        success={'endpoint_quality':{'joint_pass':True}}
        self.assertEqual(c.disposition('ONLINE_CANDIDATE_RETURNED',fail)['scientific_outcome'],'FALSE_ONLINE_ACCEPTANCE')
        self.assertTrue(c.disposition('ONLINE_CANDIDATE_RETURNED',fail)['false_online_candidate'])
        self.assertEqual(c.disposition('ITERATION_CAP',fail)['scientific_outcome'],'ITERATION_CAP')
        self.assertFalse(c.disposition('ITERATION_CAP',success)['scientific_gate_pass'])
        self.assertTrue(c.disposition('ONLINE_CANDIDATE_RETURNED',success)['scientific_gate_pass'])
        with self.assertRaises(ValueError):c.disposition('UNKNOWN',success)

    def test_unverified_partial_is_not_a_complete_trace(self):
        with self.assertRaises(ValueError):c.disposition('NUMERICAL_BREAKDOWN',{})
        result=c.disposition('NUMERICAL_BREAKDOWN',{'breakdown_verified':True})
        self.assertFalse(result['complete_trace_verified'])
        self.assertFalse(result['scientific_gate_pass'])

    def test_json_pin_duplicate_and_nonfinite_rejection(self):
        d=fresh('json-test-');p=d/'good.json';c.write_json(p,{'a':1})
        self.assertEqual(c.read_json(p,c.identity(p)['sha256']),{'a':1})
        with self.assertRaises(ValueError):c.read_json(p,'f'*64)
        for name,text in [('duplicate','{"a":1,"a":2}'),('nonfinite','{"a":NaN}')]:
            q=d/(name+'.json');q.write_text(text)
            with self.assertRaises(ValueError):c.read_json(q)

    def test_archive_inventory_rejects_hidden_reference(self):
        d=fresh('archive-test-');p=d/'vectors.npz'
        with p.open('xb') as f:np.savez(f,chi=np.ones(2,dtype=np.float32),qref=np.zeros(2))
        with self.assertRaises(ValueError):c.archive(p,{'chi'})

    def fake_complete(self,status):
        d=fresh('complete-mock-');prod=d/'producer';prod.mkdir();rev=d/'review';rev.mkdir()
        ref=d/'reference';ref.mkdir();bundle=ref/'solver-only';bundle.mkdir();(ref/'reference').mkdir()
        case=d/'case';case.mkdir()
        args=SimpleNamespace(arm='csr',output=d/'audit')
        for key,name in [('plan','PLAN.md'),('driver','driver.py'),('core','core.py'),('model','blocked_model.py')]:
            p=prod/name;p.write_text('mock '+key);setattr(args,key,p);setattr(args,key+'_sha256',c.identity(p)['sha256'])
        for key,name in [('kernel','audit_trace.py'),('association','independent_association.py'),('contract','trace_contract.py')]:
            p=rev/name;p.write_text('# nonexecuted mock helper');setattr(args,key,p);setattr(args,key+'_sha256',c.identity(p)['sha256'])
        for name in ('h32_csr.npz','solver-inputs.npz'):(bundle/name).write_bytes(b'mock archive '+name.encode())
        manifest={'schema':'r1-1000-fp32-solver-only-v1','case_id':'R1_1000',
                  'files':{n:c.identity(bundle/n)['sha256'] for n in ('h32_csr.npz','solver-inputs.npz')},
                  'n':3000,'nnz':3000,'vector_names':['chi','B','w'],'vector_dtype':'float32'}
        c.write_json(bundle/'manifest.json',manifest);args.bundle=bundle/'manifest.json'
        args.bundle_sha256=c.identity(args.bundle)['sha256']
        rp=ref/'reference/reference-vectors.npz';rp.write_bytes(b'mock no reference computation')
        outputs={name:c.identity(ref/name) for name in c.REFERENCE_OUTPUTS}
        reference={'schema':'r1-1000-represented-h32-reference-v1','case_id':'R1_1000',
                   'status':'PASS_REPRESENTED_H32_REFERENCE','failed_gates':[],'gates':{'mock':True},
                   'outputs':outputs,'source_validation_sha256':'a'*64}
        args.reference_result=ref/'result.json';c.write_json(args.reference_result,reference)
        args.reference_result_sha256=c.identity(args.reference_result)['sha256']
        refaudit={'status':'PASS_INDEPENDENT_REPRESENTED_H32_REFERENCE','case_id':'R1_1000',
                  'result_sha256':args.reference_result_sha256,'solver_only_isolation_passed':True,
                  'audit_factorizations':0,'audit_rhs_solves':0,'reference_outputs':outputs,
                  'source_validation_sha256':'a'*64}
        args.reference_audit=d/'reference-audit.json';c.write_json(args.reference_audit,refaudit)
        args.reference_audit_sha256=c.identity(args.reference_audit)['sha256']
        args.vectors=case/'vectors.npz';args.vectors.write_bytes(b'mock trace, no iterate')
        args.vectors_sha256=c.identity(args.vectors)['sha256']
        scripts={'core.py':args.core_sha256,'blocked_model.py':args.model_sha256,'driver.py':args.driver_sha256}
        record={'case_id':'R1_1000','arm':'csr','status':status,'no_reference_inputs':True,
                'performance_result':None,'child_processes_launched':0,'candidate_invocations_started':1,
                'scripts':scripts,'bundle_sha256':args.bundle_sha256,'plan_sha256':args.plan_sha256,
                'vectors_sha256':args.vectors_sha256,'bundle_manifest':manifest,
                'array_inventory':{},'case_wall_seconds':1.,'case_cpu_seconds':.5,
                'peak_sampled_rss_bytes':1,'peak_sampled_output_bytes':1}
        args.case_result=case/'result.json';c.write_json(args.case_result,record)
        args.case_result_sha256=c.identity(args.case_result)['sha256']
        intent={k:record[k] for k in ('case_id','arm','scripts','bundle_sha256','plan_sha256','no_reference_inputs','performance_result')}
        intent.update(status='FAIL_PREFLIGHT',candidate_invocations_started=0,
                      bundle=str(bundle),plan=str(args.plan),expected_arm_order=list(c.ARMS),
                      root_enforces_cross_process_order=True,allowance_seconds=120.,
                      sampled_rss_and_output_limit_bytes=2*1024**3,
                      environment={k:'1' for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')})
        c.write_json(case/'intent.json',intent)
        command=['python','-B',str(args.driver),'--bundle',str(bundle),'--bundle-sha256',args.bundle_sha256,
                 '--plan',str(args.plan),'--plan-sha256',args.plan_sha256,'--arm','csr',
                 '--output',str(case),'--allowance','120']
        outer={'passed':True,'known_terminated':True,'returncode':0,'processes':1,'failure':None,
               'limit_seconds':120.,'wall_seconds':2.,'cpu_seconds':1.,'command':command}
        args.source_outer=d/'outer.json';c.write_json(args.source_outer,outer)
        args.source_outer_sha256=c.identity(args.source_outer)['sha256']
        for key in ('prefix_result','prefix_vectors','prefix_audit'):setattr(args,key,None)
        H=SimpleNamespace(has_canonical_format=True,has_sorted_indices=True,nnz=3000,data=np.array([1.],dtype=np.float32))
        def fake_archive(path,expected):
            if path.name=='h32_csr.npz':return {'format':np.asarray(b'csr'),'shape':np.array([3000,3000]),'data':H.data}
            if path.name=='solver-inputs.npz':return {k:np.ones(3000,dtype=np.float32) for k in ('chi','B','w')}
            if path.name=='reference-vectors.npz':return {'q_kkt':np.zeros(3000,dtype=np.float64)}
            return {}
        return args,H,fake_archive

    def test_fake_complete_audit_delegates_and_preserves_false_cap_outcomes(self):
        for status,outcome in [('ONLINE_CANDIDATE_RETURNED','FALSE_ONLINE_ACCEPTANCE'),('ITERATION_CAP','ITERATION_CAP')]:
            args,H,archive=self.fake_complete(status)
            kernel=SimpleNamespace(audit_trace=mock.Mock(return_value={'endpoint_quality':{'joint_pass':False},'audit_only_H_applications':0}))
            contract=SimpleNamespace(trace_inventory=mock.Mock(return_value={}))
            with mock.patch.object(c,'CORE_SHA',args.core_sha256),mock.patch.object(c,'MODEL_SHA',args.model_sha256),\
                 mock.patch.object(c,'archive',side_effect=archive),mock.patch.object(c.sparse,'load_npz',return_value=H),\
                 mock.patch.object(c,'load_kernel',return_value=(kernel,contract)):
                result=c.audit(args)
            self.assertEqual(result['status'],'PASS_INDEPENDENT_POLICY_TRACE_AUDIT')
            self.assertEqual(result['scientific_outcome'],outcome)
            self.assertFalse(result['scientific_gate_pass'])
            kernel.audit_trace.assert_called_once();contract.trace_inventory.assert_called_once()

    def test_fake_reference_swap_rejected_before_numerical_kernel(self):
        args,H,archive=self.fake_complete('ITERATION_CAP')
        audit=json.loads(args.reference_audit.read_text());audit['result_sha256']='f'*64
        changed=args.reference_audit.with_name('wrong-reference-audit.json');c.write_json(changed,audit)
        args.reference_audit=changed;args.reference_audit_sha256=c.identity(changed)['sha256']
        with mock.patch.object(c,'CORE_SHA',args.core_sha256),mock.patch.object(c,'MODEL_SHA',args.model_sha256),\
             mock.patch.object(c,'load_kernel') as kernel:
            with self.assertRaises(ValueError):c.audit(args)
            kernel.assert_not_called()

    def test_main_failure_capture_no_clobber_and_no_numerical_import(self):
        d=fresh('main-test-');out=d/'out'
        argv=['--arm','csr','--output',str(out)]
        for name in c.BASE_PATHS:argv+=['--'+name,str(d/name),'--'+name+'-sha256','a'*64]
        with mock.patch.object(c,'load_kernel') as kernel,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(c.main(argv),2);kernel.assert_not_called()
        result=json.loads((out/'result.json').read_text())
        self.assertEqual(result['status'],'FAIL_INDEPENDENT_POLICY_TRACE_AUDIT')
        with self.assertRaises(FileExistsError):c.main(argv)


if __name__=='__main__':unittest.main(verbosity=2)
