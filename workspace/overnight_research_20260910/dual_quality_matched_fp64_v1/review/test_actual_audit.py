"""Synthetic24-row traces test the independent auditor, never actual evidence."""
import argparse
import copy
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
import dual_core as core
from base_contract import CholeskyBlocks
spec=importlib.util.spec_from_file_location('independent_actual_dual',HERE/'audit_actual.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)


def write_json(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2)
def write_npz(path,value):
    with path.open('xb') as f:np.savez_compressed(f,**value)


class Tests(unittest.TestCase):
    def fixture(self,label,case='jacobi',fault=None):
        path=OUT/label;path.mkdir();(path/'trace').mkdir()
        n=24;h=np.diag(np.linspace(3,8,n))
        for i in range(n-1):h[i,i+1]=h[i+1,i]=-.2
        chi=(np.sin(np.arange(n)*.73)+np.arange(n)/13).astype('f8')
        kkt=np.block([[h,np.ones((n,1))],[np.ones((1,n)),np.zeros((1,1))]])
        qref=np.linalg.solve(kkt,np.r_[-chi,0.])[:n];h=sparse.csr_matrix(h);groups=np.arange(n).reshape(-1,3)
        base=CholeskyBlocks(h,groups,case=='jacobi');items=[]
        def save(name,arrays,record):
            arrays={k:v.copy() for k,v in arrays.items()};record=copy.deepcopy(record)
            if name=='pair-0001':
                if fault=='hp':arrays['s_Hp'][0]+=1
                if fault=='lambda':record['lambda_kkt']=-record['lambda_kkt']
                if fault=='count':record['counts']['t_dot_pnorm_diagnostic']+=1
                if fault=='link':arrays['t_x_before'][0]+=1
                if fault=='falsefreeze':record['rhs']['s']['recursive_relative']=1e-13
            npz=path/'trace'/(name+'.npz');js=path/'trace'/(name+'.json')
            write_npz(npz,arrays);write_json(js,dict(record,arrays_sha256=a.sha(npz)))
            items.append(dict(name=name,npz='trace/'+npz.name,json='trace/'+js.name,npz_sha256=a.sha(npz),json_sha256=a.sha(js)))
        endpoint,result,_=core.observe(h,chi,qref,base,checkpoint=save)
        self.assertEqual(result['status'],'PASS_TIGHT_JOINT_GATE')
        self.assertEqual(result['frozen'],{'s':False,'t':False})
        factor=dict(groups=groups,diagonal=h.diagonal())
        if base.lower is not None:factor['cholesky_lower']=base.lower
        write_npz(path/'preconditioner.npz',factor)
        write_npz(path/'endpoint.npz',dict(endpoint,q_error_last_certified=endpoint['q']-qref))
        result.update(checkpoints=items,preconditioner_sha256=a.sha(path/'preconditioner.npz'),endpoint_sha256=a.sha(path/'endpoint.npz'),
                      new_reference_H_calls=0,standard_partition_comparison_complete=False)
        if fault=='milestone':result['milestones']['primary']['pair_round']+=1
        return path,h,chi,qref,groups,case,result

    def test_independent_jacobi_and_block_saved_trace_acceptance(self):
        for case in ('jacobi','strength_greedy_r3'):
            args=self.fixture('good-'+case,case)
            report=a.numerical_trace(*args)
            self.assertGreater(report['pair_rounds'],1)
            self.assertEqual(report['counts']['H_total'],3*report['pair_rounds'])

    def test_mutated_Hp_sign_counts_state_and_milestone_rejected(self):
        for fault in ('hp','lambda','count','link','falsefreeze','milestone'):
            with self.subTest(fault=fault):
                args=self.fixture('bad-'+fault,fault=fault)
                with self.assertRaises(ValueError):a.numerical_trace(*args)

    def test_partial_or_frozen_result_is_not_promoted_to_complete(self):
        args=self.fixture('partial');args[-1]['status']='BREAKDOWN_OR_ERROR'
        with self.assertRaises(ValueError):a.numerical_trace(*args)
        args[-1]['status']='PASS_TIGHT_JOINT_GATE';args[-1]['frozen']['t']=True
        with self.assertRaises(ValueError):a.numerical_trace(*args)

    def test_closed_form_initial_terminal_and_continuation_counts(self):
        initial=a.nofreeze_counts(0,False)
        self.assertEqual((initial['H_total'],initial['B_total_actions'],initial['logical_scalar_reductions']),(0,2,9))
        for k in (1,17,61):
            before=a.nofreeze_counts(k,False);after=a.nofreeze_counts(k,True)
            self.assertEqual((before['H_total'],before['B_total_actions'],before['logical_scalar_reductions']),(3*k,2*k,14*k+7))
            self.assertEqual(after['B_total_actions'],2*k+2)
            self.assertEqual(after['logical_scalar_reductions'],14*k+9)
            self.assertEqual(before['s_H_aux_certificate']+before['t_H_aux_certificate'],0)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);OUT=p.parse_args().output;OUT.mkdir()
    stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
    record=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                auditor_sha256=a.sha(HERE/'audit_actual.py'),test_sha256=a.sha(__file__),maximum_rows=24,
                actual_source_solves=0,actual_source_audits=0,scope='Synthetic complete/negative trace cases only; no actual source evidence read.')
    write_json(OUT/'result.json',record);print(stream.getvalue());print(json.dumps(record,indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 1)
