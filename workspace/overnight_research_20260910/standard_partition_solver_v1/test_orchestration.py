"""Fake subprocess and synthetic custody checks; no solver/source preparation."""
from pathlib import Path
import argparse,contextlib,io,json,subprocess,sys,unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import screen as s
import inputs as inp
import solver_core as core

PREP='a'*64
class BatchTests(unittest.TestCase):
    def execute(self,mode='pass',spent=10.,clock=None):
        out=OUT/self._testMethodName;calls=[]
        args=SimpleNamespace(output=out,preparation=OUT/'unread-preparation.json',preparation_sha256=PREP)
        groups={k:np.array([[0,1,2]]) for k in ('jacobi','identity_r3','atom_morton_r3')}
        def fake(argv,**kw):
            name=argv[argv.index('--case-id')+1];calls.append((name,kw['timeout'],kw['env']))
            self.assertEqual(kw['check'],False);self.assertEqual(kw['cwd'],s.HERE)
            self.assertTrue(kw['env']['PYTHONDONTWRITEBYTECODE']=='1')
            if mode=='launch_error':raise OSError('synthetic launch error')
            d=Path(argv[argv.index('--output')+1]);d.mkdir()
            if mode=='timeout':
                (d/'partial.txt').write_text('preserved partial checkpoint')
                raise subprocess.TimeoutExpired(argv,kw['timeout'])
            value=dict(status='PASS_TIGHT_JOINT_GATE',case_id=name,preparation_sha256=PREP)
            if mode=='cap':value['status']='CAP_WITHOUT_TIGHT_GATE'
            if mode=='failed_status':value['status']='BREAKDOWN_OR_ERROR'
            if mode=='wrong_case':value['case_id']='different'
            if mode=='wrong_prep':value['preparation_sha256']='b'*64
            if mode=='missing_identity':del value['preparation_sha256']
            if mode=='nondict':value=[]
            if mode=='malformed':(d/'result.json').write_text('{')
            elif mode!='missing':core.write_json(d/'result.json',value)
            return SimpleNamespace(returncode=2 if mode=='nonzero' else 0)
        timer=iter(clock if clock is not None else range(100))
        with patch.object(s,'load_preparation',return_value=(dict(partition_case_wall_seconds=spent),groups,None,None)),patch.object(s.subprocess,'run',side_effect=fake),patch.object(s.time,'perf_counter',side_effect=lambda:next(timer)):
            error=None;code=None
            try:code=s.run_batch(args)
            except BaseException as exc:error=exc
        return out,calls,code,error
    def assert_stopped(self,mode):
        out,calls,code,error=self.execute(mode)
        self.assertIsNone(error,repr(error));self.assertEqual(code,2);self.assertEqual(len(calls),1)
        data=json.loads((out/'batch.json').read_bytes())
        self.assertNotEqual(data['status'],'COMPLETE_FIXED_ELIGIBLE_SCREEN')
        self.assertEqual(data['shared_budget']['completed_case_ids'],['jacobi'])
        self.assertEqual(data['shared_budget']['local_solver_case_wall_seconds'],1.)
        self.assertEqual(data['unrun_case_ids'],['identity_r3','atom_morton_r3'])
        self.assertTrue((out/'jacobi-capture/stdout.txt').is_file())
        self.assertTrue((out/'jacobi-capture/stderr.txt').is_file())
        self.assertTrue((out/'jacobi-capture/result.json').is_file())
        return out,data
    def test_good_status_identity_and_rc_continue(self):
        out,calls,code,error=self.execute();self.assertIsNone(error);self.assertEqual(code,0);self.assertEqual(len(calls),3)
        for _,_,env in calls:
            for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):self.assertEqual(env[k],'1')
        self.assertEqual(json.loads((out/'batch.json').read_bytes())['shared_budget']['remaining_seconds'],887.)
    def test_completed_cap_is_preserved_and_can_continue(self):
        out,calls,code,error=self.execute('cap');self.assertIsNone(error);self.assertEqual(code,0);self.assertEqual(len(calls),3)
    def test_rc_zero_missing_result_stops(self):self.assert_stopped('missing')
    def test_rc_zero_failure_status_stops(self):self.assert_stopped('failed_status')
    def test_rc_zero_wrong_case_stops(self):self.assert_stopped('wrong_case')
    def test_rc_zero_wrong_preparation_stops(self):self.assert_stopped('wrong_prep')
    def test_rc_zero_missing_identity_stops(self):self.assert_stopped('missing_identity')
    def test_malformed_result_preserved_stop(self):self.assert_stopped('malformed')
    def test_nondict_result_preserved_stop(self):self.assert_stopped('nondict')
    def test_launch_failure_preserves_ledger(self):self.assert_stopped('launch_error')
    def test_nonzero_even_with_good_result_stops(self):self.assert_stopped('nonzero')
    def test_timeout_preserves_partial_and_stops(self):
        out,_=self.assert_stopped('timeout');self.assertEqual((out/'jacobi/partial.txt').read_text(),'preserved partial checkpoint')
    def test_combined_budget_changes_allowance_and_stops(self):
        out,calls,code,error=self.execute(spent=730.,clock=[0.,120.,120.,170.])
        self.assertIsNone(error);self.assertEqual(code,2);self.assertEqual([x[1] for x in calls],[120.,50.])
        data=json.loads((out/'batch.json').read_bytes());self.assertEqual(data['status'],'STOPPED_SHARED_BUDGET')
        self.assertEqual(data['shared_budget']['remaining_seconds'],0.)
        self.assertEqual(data['unrun_case_ids'],['atom_morton_r3'])
    def test_exclusive_output_stops_before_process(self):
        out=OUT/self._testMethodName;out.mkdir()
        args=SimpleNamespace(output=out)
        with patch.object(s.subprocess,'run') as run:
            with self.assertRaises(FileExistsError):s.run_batch(args)
        run.assert_not_called()

class CustodyTests(unittest.TestCase):
    def fixture(self,mode='valid'):
        root=OUT/self._testMethodName;root.mkdir();common=s.HERE.parent/'standard_partition_screen_v1/partition_common.py'
        import importlib.util
        spec=importlib.util.spec_from_file_location('test_pure_graph_common',common)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        graph=module.tiny_graph();module.load_graph=lambda *a,**kw:({},graph)
        operation=dict(status='PASS_FIXED_PARTITION_SCREEN',source_cases_started=6,source_case_wall_seconds=21.,local_solver_budget_remaining_seconds=879.,cases=[])
        core.write_json(root/'graph-manifest.json',dict(synthetic=True));core.write_npz(root/'graph.npz',dict(synthetic=np.arange(3)))
        for i,case in enumerate(module.CASES):
            process=dict(status='PASS_PROCESS',returncode=0,wall_seconds=float(i+1))
            operation['cases'].append(dict(case_id=case['case_id'],process=process))
            d=root/'case-output'/case['case_id'];(d/'case').mkdir(parents=True)
            labels=np.array([0,0,0,1,1,1]);core.write_npz(d/'case/original_labels.npz',dict(labels=labels))
            metrics=module.partition_metrics(graph,labels,1000);objective=module.expected_objective(metrics,case)
            record=dict(status='CARDINALITY_INELIGIBLE',case=case,source_metis_calls=1,metis_calls=1,objective_match=True,
                graph_manifest_sha256=inp.GRAPH_MANIFEST_SHA,returned_objective=objective,recomputed_objective=objective,metrics=metrics,
                original_labels=dict(file='case/original_labels.npz',sha256=core.sha(d/'case/original_labels.npz'),bytes=(d/'case/original_labels.npz').stat().st_size))
            if i==0 and mode=='retry':record['source_metis_calls']=2
            if i==0 and mode=='objective':record['returned_objective']+=1
            core.write_json(d/'result.json',record)
        if mode=='order':operation['cases'][0],operation['cases'][1]=operation['cases'][1],operation['cases'][0]
        if mode=='budget':operation['local_solver_budget_remaining_seconds']=900.
        core.write_json(root/'operation.json',operation)
        files={p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=core.sha(p)) for p in root.rglob('*') if p.is_file()}
        if mode=='omission':del files['graph.npz']
        if mode=='escape':files['../outside']={'bytes':0,'sha256':'0'*64}
        custody=root/'custody.json';core.write_json(custody,dict(schema='standard-partition-capture-custody-v1',status='PASS_AUTHENTICATED_RETRIEVAL',files=files))
        digest=core.sha(custody)
        if mode=='mutation':(root/'graph.npz').write_bytes(b'changed')
        fake_spec=SimpleNamespace(loader=SimpleNamespace(exec_module=lambda m:None))
        with patch.object(inp.importlib.util,'spec_from_file_location',return_value=fake_spec),patch.object(inp.importlib.util,'module_from_spec',return_value=module):
            return inp.approved_capture(root,custody,digest)
    def test_synthetic_sealed_six_ineligible_capture_accepted(self):
        groups,cases,spent,pins=self.fixture();self.assertEqual(groups,{});self.assertEqual(len(cases),6);self.assertEqual(spent,21.)
    def test_changed_captured_bytes_rejected(self):
        with self.assertRaisesRegex(ValueError,'identity'):self.fixture('mutation')
    def test_required_file_omission_rejected(self):
        with self.assertRaisesRegex(ValueError,'omitted'):self.fixture('omission')
    def test_escaping_path_rejected(self):
        with self.assertRaisesRegex(ValueError,'path'):self.fixture('escape')
    def test_case_order_rejected(self):
        with self.assertRaisesRegex(ValueError,'order'):self.fixture('order')
    def test_retry_count_rejected(self):
        with self.assertRaisesRegex(ValueError,'retry'):self.fixture('retry')
    def test_wrong_objective_rejected(self):
        with self.assertRaisesRegex(ValueError,'objective'):self.fixture('objective')
    def test_inconsistent_shared_ledger_rejected(self):
        with self.assertRaisesRegex(ValueError,'budget'):self.fixture('budget')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    OUT=args.output;OUT.mkdir();files=[Path(__file__),s.HERE/'screen.py',s.HERE/'inputs.py']
    before={f.name:core.sha(f) for f in files};stream=io.StringIO()
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls) for cls in (BatchTests,CustodyTests))
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    assert before=={f.name:core.sha(f) for f in files}
    with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
    core.write_json(OUT/'result.json',dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),source_hashes=before,actual_child_processes=0,
        actual_source_preparations=0,actual_source_trajectories=0,actual_metis_calls=0))
    print(stream.getvalue());raise SystemExit(0 if result.wasSuccessful() else 1)
