"""Focused detached envelope and provisional read-only diagnostics tests."""
import ast,json,stat,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import prepare_outer as p
import finalize_outer as f
import collector,detached

class Tests(unittest.TestCase):
    def sources(self):
        pins=dict(cold_start=True,pilot_abi=6,geometry=[40,25],compile_records=p.RECORDS,nonbuild_files={},
            driver_cli=p.driver_cli('a'*64,'b'*64),driver_contract=p.driver_contract())
        out=p.sources('a'*64,46048,pins,6600)
        scope=dict(__name__='synthetic_remote',__file__='remote_once.py');exec(out['remote_once.py'],scope)
        return out,scope
    def test_fixed_nesting_and_qualified_transport(self):
        for value in (None,True,60,600,5400,6601,7200,6600.0):
            with self.assertRaises(ValueError):p.bounds(value)
        out,s=self.sources();self.assertEqual(s['BOUNDS'],p.bounds(6600))
        source=out['launch_once.py'].decode();tree=ast.parse(source)
        contract=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='TRANSPORT_CONTRACT'))
        self.assertEqual(contract['outer_seconds'],6840);self.assertEqual(contract['deadline_epoch'],1790190000)
        self.assertEqual(contract['publication_margin_seconds'],180)
        bootstrap=ast.literal_eval(next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='bootstrap').body[0].value)
        self.assertIn('child.wait(timeout=6840)',bootstrap);self.assertIn('os.setsid()',bootstrap)
        self.assertIn('DETACHED ',bootstrap);self.assertNotIn("print('EVIDENCE '",bootstrap)
        self.assertIn(b'Closed initial inventory with exact detached transport',out['remote_once.py'])
        self.assertEqual(set(out),{'launch_once.py','remote_once.py','process_support.py','acknowledge_once.py','lifecycle.py','collector.py'})
    def test_actual_receipt_gate_precedes_any_operational_write(self):
        with mock.patch.object(p,'compile_gate',side_effect=ValueError('Absent actual receipt ACK')):
            with self.assertRaisesRegex(ValueError,'actual receipt'):p.prepare('a'*64,6600,'b'*64)
        self.assertFalse(p.OUT.exists())
    def test_one_driver_start_and_27_reads_remain_required(self):
        out,s=self.sources();value=dict(p.driver_contract(),primary_error=None,stop_error=None,
            counters=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,start_launch_calls=1,d2h_calls=27,stop_calls=1))
        s['verify_driver_result'](value)
        value['counters']['d2h_calls']=26
        with self.assertRaises(ValueError):s['verify_driver_result'](value)
        self.assertIn(p.RUNTIME_STATUS.encode(),out['acknowledge_once.py'])
        self.assertIn(b'constraint_residual_update_compile_v1',out['launch_once.py'])
    def test_complete_bounded_log_lines(self):
        scope=dict(stat=stat,json=json,need=p.need)
        exec(collector.PROGRESS,scope)
        # Linux ownership check is mocked only for this pure local file-reader test.
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'log';path.write_bytes(b'old\n@10 QFP R 1 5\n@11 QFP R 2')
            original=path.lstat()
            fixed=types.SimpleNamespace(st_mode=original.st_mode,st_uid=1000,st_size=original.st_size)
            with mock.patch.object(Path,'lstat',return_value=fixed),mock.patch.object(Path,'is_file',return_value=True):
                value=scope['complete_lines'](path,1024)
                self.assertEqual(value['complete_lines'],['old','@10 QFP R 1 5'])
                self.assertGreater(value['trailing_partial_bytes'],0)
                self.assertTrue(value['includes_entire_file_at_observation'])
                value=scope['complete_lines'](path,20)
                self.assertFalse(value['includes_entire_file_at_observation'])
                self.assertNotIn('old',value['complete_lines'])
    def test_progress_read_only_no_compute_or_guard_mutation(self):
        code=collector.query('job','/home/ubuntu/test','a'*64,'b'*64,0,True)
        self.assertIn("str(g),'--dry-run','status']",code)
        for text in ("guard+['begin'","guard+['received'","guard+['cancel'",'Popen(','.unlink(','.mkdir('):self.assertNotIn(text,code)
        self.assertIn('runtime_progress()',code);self.assertIn('finite_absence_is_not_deadlock_proof=True',code)
        for x in (-1,1501,True):
            with self.assertRaises(ValueError):collector.query('j','n','a','b',x)
        with self.assertRaises(ValueError):collector.parse(b'EVIDENCE {}\n')
    def test_retained_terminal_classes_and_no_benchmark_claim(self):
        for verdict,accepted in [('PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT',True),('AUDITED_ITERATION_CAP_OUTCOME',False),('AUDITED_REPORTED_ERROR_OUTCOME',False)]:
            value=dict(status='PASS_LOCAL_RAW_AND_TERMINAL_AUDIT_COMPLETED',native_execution_proven=False,
                exact_compile_and_runtime_custody_join_pending=True,terminal_outcome=verdict,native_endpoint_candidate_pending_custody=accepted,
                numerical=dict(online_and_independent_endpoint_pass=accepted,endpoint=dict(endpoint_joint_pass=True)))
            status,actual=f.classify(value);self.assertEqual(actual,accepted)
            if accepted:self.assertEqual(status,'PASS_NATIVE_ROW_OWNED_CONSTRAINT_RESIDUAL_UPDATE_ABI6_SOLVE')
        self.assertIn('timing_benchmark_qualified=False',(p.HERE/'finalize_outer.py').read_text())
if __name__=='__main__':unittest.main(verbosity=2)
