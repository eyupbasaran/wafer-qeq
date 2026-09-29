"""Bounded in-memory two-arm detached/receipt/geometry regressions; no SDK."""
import ast,contextlib,copy,hashlib,importlib,json,sys,unittest
from pathlib import Path
from unittest import mock
import derive,outer_derive
HERE=Path(__file__).resolve().parent
NAMES=('contract','driver','detached','collector','prepare_outer','finalize_outer','finalize','check_session')
@contextlib.contextmanager
def arm(abi):
    old={n:sys.modules.pop(n,None) for n in NAMES};oldpath=list(sys.path);sys.path.insert(0,str(HERE/f'abi{abi}'))
    try:yield importlib.import_module('prepare_outer'),importlib.import_module('finalize_outer')
    finally:
        sys.path[:]=oldpath
        for n in NAMES:
            sys.modules.pop(n,None)
            if old[n] is not None:sys.modules[n]=old[n]

def jsonbytes(x):return json.dumps(x,sort_keys=True).encode()
def synthetic(p,abi):
    candidate=(HERE.parent/'source_tools'/f'candidate-abi{abi}-v1/manifest.json').read_bytes();cm=json.loads(candidate)
    files={f'build/test{i}':str(i).encode() for i in range(36)}
    records={'operation.json':dict(status=p.driver.COMPILE_STATUS,compile_invocations=1,runtime_sessions_requested=0,
        scientific_entrypoints=0,stored_compute_images=35,input_arrays_sha256='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'),
        'logs/compile.status.json':dict(known_terminated=True,returncode=0),
        'memory.json':dict(stored_compute_images=35,max_low_memory_end=20000),
        'initialized-memory.json':dict(status='PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS',compute_images=35,logical_elements_checked=13860,matrix_bytes_checked=41720)}
    original={n:jsonbytes(v) for n,v in records.items()};original['candidate-manifest.json']=candidate
    for n in ('elf_gate.py','elf_initializers.py','initializer-manifest.json'):original[n]=b'fixture'
    rec=dict(job=p.COMPILE_JOB,returncode=0,files={n:p.identity(raw) for n,raw in files.items()}|
        {n:p.identity(raw) for n,raw in original.items()}|{'source/'+n:v for n,v in cm['sources'].items()})
    raw=jsonbytes(rec);receipt=p.identity(raw)['sha256'];files['provenance/compile-receipt.json']=raw
    for target,name in p.RECORDS.items():files[target]=original[name]
    files.update({'simulator_driver.py':b'driver','contract.py':b'contract','fixture/manifest.json':b'input','fixture/driver-inputs.npz':b'bits'})
    pins=dict(cold_start=True,pilot_abi=abi,geometry=[7,5],compile_records=p.RECORDS,
        nonbuild_files={n:p.identity(v) for n,v in files.items() if not n.startswith('build/')},
        driver_cli=p.driver_cli(receipt,'b'*64),driver_contract=p.driver_contract())
    out=p.sources(receipt,20000,pins,1200);files['remote_once.py']=out['remote_once.py']
    scope=dict(__name__='synthetic_remote',__file__='remote_once.py');exec(out['remote_once.py'],scope)
    return out,scope,files

class Tests(unittest.TestCase):
    def test_exact_generated_runtime_and_outer_sources(self):
        for abi in (5,6):
            expected=derive.outputs(abi)|outer_derive.outputs(abi)
            for name,raw in expected.items():self.assertEqual((HERE/f'abi{abi}'/name).read_bytes(),raw,(abi,name))
    def test_frozen_bounds_and_detached_bootstrap(self):
        for abi in (5,6):
            with arm(abi) as (p,f):
                for value in (True,60,1199,1201,6600,1200.0):
                    with self.assertRaises(ValueError):p.bounds(value)
                out,s,files=synthetic(p,abi);self.assertEqual(s['BOUNDS'],p.bounds(1200));self.assertEqual(s['PARAMS'],p.c.PARAMS)
                tree=ast.parse(out['launch_once.py']);contract=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='TRANSPORT_CONTRACT'))
                self.assertEqual(contract['outer_seconds'],1440);self.assertEqual(contract['deadline_epoch'],1790190000)
                self.assertEqual(contract['publication_margin_seconds'],180)
                bootstrap=ast.literal_eval(next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='bootstrap').body[0].value)
                self.assertIn('child.wait(timeout=1440)',bootstrap);self.assertIn('os.setsid()',bootstrap);self.assertNotIn("print('EVIDENCE '",bootstrap)
                self.assertIn(b'==1200',out['lifecycle.py']);self.assertIn(b'==1380',out['lifecycle.py']);self.assertIn(b'==1440',out['lifecycle.py'])
    def test_closed_provenance_and_counts(self):
        for abi in (5,6):
            with arm(abi) as (p,f):
                out,s,files=synthetic(p,abi);proof=s['validate_provenance'](files)
                self.assertEqual(proof['geometry'],[7,5]);self.assertEqual(proof['pilot_abi'],abi)
                for n in ('provenance/compile-receipt.json','candidate-manifest.json','provenance/initialized-memory.json','build/test3'):
                    bad=dict(files);bad[n]+=b' '
                    with self.assertRaises(ValueError):s['validate_provenance'](bad)
                bad=dict(files,unexpected=b'x')
                with self.assertRaises(ValueError):s['validate_provenance'](bad)
                value=dict(p.driver_contract(),primary_error=None,stop_error=None,counters=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,start_launch_calls=1,d2h_calls=27,stop_calls=1))
                s['verify_driver_result'](value);value['counters']['start_launch_calls']=2
                with self.assertRaises(ValueError):s['verify_driver_result'](value)
                self.assertIn(b'fabric_width=14',out['remote_once.py']);self.assertNotIn(b'fabric_width=47',out['remote_once.py'])
                self.assertIn(('compile_tools/abi%d'%abi).encode(),out['launch_once.py'])
    def test_actual_receipt_before_any_control_write(self):
        for abi in (5,6):
            with arm(abi) as (p,f):
                self.assertFalse(p.OUT.exists())
                with mock.patch.object(p,'compile_gate',side_effect=ValueError('No actual compile receipt')):
                    with self.assertRaisesRegex(ValueError,'actual compile'):p.prepare('a'*64,1200,'b'*64)
                self.assertFalse(p.OUT.exists())
                text=(p.HERE/'prepare_outer.py').read_text()
                self.assertIn('control.t.verify_return',text);self.assertIn("scope['expected_launch_intent']",text)
                self.assertNotIn("result.json')['detached_launch_receipt_join_verified']",text)
    def test_no_reference_charge_packaging(self):
        for abi in (5,6):
            with arm(abi) as (p,f):
                text=(p.HERE/'prepare_outer.py').read_text();body=derive.function(text,'prepare')
                self.assertNotIn('represented-reference',body);self.assertNotIn('reference.npz',body)
                self.assertEqual(p.c.H2D_WIRE_BYTES,840);self.assertEqual(p.c.D2H_WIRE_BYTES,33880)
                self.assertEqual(p.c.N,105);self.assertEqual(p.c.AUDITOR_SHA,p.identity((p.HERE/'audit.py').read_bytes())['sha256'])
    def test_terminal_classification_preserves_nonacceptance(self):
        for abi in (5,6):
            with arm(abi) as (p,f):
                for outcome,accepted in [('PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT',True),('AUDITED_ITERATION_CAP_OUTCOME',False),('AUDITED_REPORTED_ERROR_OUTCOME',False),('FAIL_INDEPENDENT_ENDPOINT_GATES',False)]:
                    x=dict(status='PASS_LOCAL_RAW_AND_TERMINAL_AUDIT_COMPLETED',native_execution_proven=False,exact_compile_and_runtime_custody_join_pending=True,
                        terminal_outcome=outcome,native_endpoint_candidate_pending_custody=accepted,numerical=dict(online_and_independent_endpoint_pass=accepted,endpoint=dict(endpoint_joint_pass=True)))
                    status,got=f.classify(x);self.assertIs(got,accepted)
                    if accepted:self.assertEqual(status,'PASS_NATIVE_CHO105_ABI%d_SOLVE'%abi)
                self.assertIn('timing_benchmark_qualified=False',(p.HERE/'finalize_outer.py').read_text())
if __name__=='__main__':unittest.main(verbosity=2)
