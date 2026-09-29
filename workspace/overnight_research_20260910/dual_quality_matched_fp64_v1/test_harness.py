"""Synthetic custody, preparation, child result and budget gates only."""
from pathlib import Path
import argparse,contextlib,copy,io,json,os,subprocess,unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import inputs as inp
import screen as s
import base_contract as b
from test_core import toy

def ledger_fixture():
    adverse=[dict(case_id=str(i),outcome=v) for i,v in enumerate(['CARDINALITY_INELIGIBLE','CARDINALITY_INELIGIBLE',
        'TIMEOUT_NO_RETURNED_MEMBERSHIP','UNRUN_AFTER_TIMEOUT','UNRUN_AFTER_TIMEOUT','UNRUN_AFTER_TIMEOUT'])]
    durations=[1.,2.,3.,inp.SAVED_SPENT-6.]
    budget=dict(partition_source_case_wall_seconds=inp.PARTITION_SPENT,local_solver_case_wall_seconds=inp.SAVED_SPENT,
        remaining_seconds=inp.REMAINING,shared_limit_seconds=900,completed_case_ids=list(inp.PREVIOUS_CASE_IDS))
    prep=dict(status='PASS_PREPARATION_NO_SOLVES',standard_partition_comparison_complete=False,partition_cases=adverse)
    batch=dict(status='COMPLETE_FOUR_SAVED_CONTROL_SCREEN',standard_partition_comparison_complete=False,unrun_case_ids=[],partition_cases=adverse,
        shared_budget=budget,cases=[dict(case_id=n,status='PASS_TIGHT_JOINT_GATE',result_accepted=True,returncode=0,subprocess_wall_seconds=t) for n,t in zip(inp.PREVIOUS_CASE_IDS,durations)])
    audit=dict(status='PASS_INDEPENDENT_FOUR_SAVED_CONTROL_AUDIT',preparation_sha256=inp.PREPARATION_SHA,batch_sha256=inp.BATCH_SHA,
        source_matrix_sha256=inp.MATRIX_SHA,standard_partition_comparison_complete=False,shared_budget=budget.copy())
    return prep,batch,audit

class Tests(unittest.TestCase):
    def test_full_prior_budget_preserved(self):
        r=inp.validate_ledger(*ledger_fixture());self.assertEqual(r['remaining_seconds'],inp.REMAINING)
    def test_reset_budget_missing_case_and_changed_audit_rejected(self):
        for kind in ('budget','case','audit','metis'):
            prep,batch,audit=ledger_fixture()
            if kind=='budget':batch['shared_budget']['remaining_seconds']=900.
            if kind=='case':batch['cases'].pop()
            if kind=='audit':audit['batch_sha256']='0'*64
            if kind=='metis':batch['standard_partition_comparison_complete']=True
            with self.assertRaises(ValueError):inp.validate_ledger(prep,batch,audit)
    def fake_previous(self):
        h,chi,qref,_,g=toy();groups={n:g.copy() for n in inp.CASE_IDS};ledger=ledger_fixture()
        prior=dict(budget=inp.validate_ledger(*ledger),partition_cases=ledger[1]['partition_cases'],standard_partition_comparison_complete=False,new_reference_H_calls=0)
        return h,chi,qref,groups,prior,{}
    def test_synthetic_prepare_is_exclusive_and_fresh_identity_checked(self):
        out=OUT/self._testMethodName;context=self.fake_previous()
        with patch.object(s,'load_previous',return_value=context),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(s.prepare(SimpleNamespace(output=out)),0)
            digest=b.sha(out/'preparation.json');m,h,chi,qref,groups=s.load_preparation(out/'preparation.json',digest)
            self.assertEqual(tuple(groups),inp.CASE_IDS);self.assertEqual(m['freeze_tolerance'],1e-12)
            with self.assertRaises(ValueError):s.load_preparation(out/'preparation.json','0'*64)
            with self.assertRaises(FileExistsError):s.prepare(SimpleNamespace(output=out))
            (out/'problem.npz').write_bytes(b'mutation')
            with self.assertRaises(ValueError):s.load_preparation(out/'preparation.json',digest)
    def test_tiny_actual_case_writes_complete_traces(self):
        out=OUT/self._testMethodName;h,chi,qref,groups,prior,_=self.fake_previous()
        m=dict(source_inputs={},scripts=s.source_pins(),prior=prior)
        args=SimpleNamespace(output=out,case_id='jacobi',preparation=OUT/'unread.json',preparation_sha256='a'*64,allowance_seconds=120.,batch_output=OUT)
        with patch.object(s,'load_preparation',return_value=(m,h,chi,qref,groups)),patch.object(s,'current_rss',return_value=1024),patch.dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1'),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(s.run_case(args),0)
        r=json.loads((out/'result.json').read_bytes());self.assertEqual(r['status'],'PASS_TIGHT_JOINT_GATE');self.assertFalse(r['standard_partition_comparison_complete'])
        self.assertEqual(r['lambda_kkt'],-r['u']);self.assertEqual(len(r['checkpoints']),r['last_attempted_pair']+1)
        for item in r['checkpoints']:
            self.assertEqual(b.sha(out/item['npz']),item['npz_sha256']);self.assertEqual(b.sha(out/item['json']),item['json_sha256'])
    def batch(self,kind='pass',clock=None):
        out=OUT/(self._testMethodName+'-'+kind);h,chi,qref,groups,prior,_=self.fake_previous();m=dict(prior=prior)
        args=SimpleNamespace(output=out,preparation=OUT/'unread.json',preparation_sha256='a'*64);calls=[]
        def run(argv,**kw):
            name=argv[argv.index('--case-id')+1];calls.append((name,kw['timeout']));d=Path(argv[-1]);d.mkdir()
            if kind=='launch':raise OSError('injected launch failure')
            if kind=='timeout':(d/'partial').write_bytes(b'partial');raise subprocess.TimeoutExpired(argv,kw['timeout'])
            r=dict(status='PASS_TIGHT_JOINT_GATE',case_id=name,preparation_sha256=args.preparation_sha256)
            if kind in ('cap','frozen'):r['status']='CAP_WITHOUT_TIGHT_GATE' if kind=='cap' else 'AUXILIARIES_FROZEN_WITHOUT_JOINT_TARGET'
            if kind=='identity':r['case_id']='unweighted_cut_seed0'
            if kind=='malformed':(d/'result.json').write_text('{')
            elif kind!='missing':b.write_json(d/'result.json',r)
            return SimpleNamespace(returncode=2 if kind=='rc' else 0)
        times=iter(clock or range(100))
        with patch.object(s,'load_preparation',return_value=(m,h,chi,qref,groups)),patch.object(s.subprocess,'run',side_effect=run),patch.object(s.time,'perf_counter',side_effect=lambda:next(times)):
            code=s.run_batch(args)
        return code,calls,json.loads((out/'batch.json').read_bytes()),out
    def test_two_successes_charge_old_and_new_time_once(self):
        code,calls,r,_=self.batch(clock=[0,120,120,240]);self.assertEqual(code,0)
        self.assertEqual(calls,[('jacobi',120.),('strength_greedy_r3',120.)])
        self.assertAlmostEqual(r['shared_budget']['remaining_seconds'],inp.REMAINING-240.)
        self.assertEqual(r['shared_budget']['new_dual_case_seconds'],240.)
        self.assertEqual(len(r['partition_cases']),6);self.assertFalse(r['standard_partition_comparison_complete'])
    def test_all_incomplete_results_stop_second_case_and_preserve_budget(self):
        for kind in ('cap','frozen','identity','malformed','missing','rc','launch','timeout'):
            with self.subTest(kind=kind):
                code,calls,r,out=self.batch(kind);self.assertEqual(code,2);self.assertEqual(len(calls),1)
                self.assertEqual(r['unrun_case_ids'],['strength_greedy_r3']);self.assertEqual(r['shared_budget']['new_dual_case_seconds'],1.)
                self.assertFalse(r['cases'][0]['result_accepted']);self.assertTrue((out/'jacobi-capture/result.json').is_file())
                if kind=='timeout':self.assertEqual((out/'jacobi/partial').read_bytes(),b'partial')
    def test_bad_preflight_does_not_invent_budget_or_launch(self):
        out=OUT/self._testMethodName;args=SimpleNamespace(output=out,preparation=OUT/'unread',preparation_sha256='0'*64)
        with patch.object(s,'load_preparation',side_effect=ValueError('bad pin')),patch.object(s.subprocess,'run') as run:
            self.assertEqual(s.run_batch(args),2)
        run.assert_not_called();r=json.loads((out/'batch.json').read_bytes());self.assertIsNone(r['shared_budget'])
    def test_exact_source_matrix_shape_and_case_inventory_contract(self):
        self.assertEqual(inp.CASE_IDS,('jacobi','strength_greedy_r3'))
        self.assertEqual(inp.SOURCE.name,'source_hessian_csr.npz');self.assertEqual(inp.SOURCE.parents[2].name,'water3000_source_qualification_20260909')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);OUT=p.parse_args().output;OUT.mkdir();stream=io.StringIO()
    files=[Path(__file__)]+[s.HERE/n for n in s.SCRIPTS];before={p.name:b.sha(p) for p in files}
    r=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests));assert before=={p.name:b.sha(p) for p in files}
    with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
    b.write_json(OUT/'result.json',dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),
        source_hashes=before,maximum_test_rows=12,actual_source_preparations=0,actual_source_cases=0,actual_child_processes=0))
    print(stream.getvalue());raise SystemExit(0 if r.wasSuccessful() else 1)
