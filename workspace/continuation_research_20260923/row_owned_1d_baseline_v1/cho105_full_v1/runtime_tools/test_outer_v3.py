"""Field-qualified geometry and actual main preflight regression; no SDK."""
import ast,contextlib,importlib,inspect,sys,unittest
from pathlib import Path
import correct_outer_v3 as correction
import test_outer as old
import mock_remote_preflight as preflight
HERE=Path(__file__).resolve().parent
@contextlib.contextmanager
def arm(abi):
    names=old.NAMES+('prepare_outer_v3','finalize_outer_v3');saved={n:sys.modules.pop(n,None) for n in names};paths=list(sys.path);sys.path.insert(0,str(HERE/f'abi{abi}'))
    try:yield importlib.import_module('prepare_outer_v3')
    finally:
        sys.path[:]=paths
        for n in names:
            sys.modules.pop(n,None)
            if saved[n] is not None:sys.modules[n]=saved[n]
def synthetic(p,abi):
    # Same pure synthetic provenance fixture, with parseable empty initializer
    # metadata so main can pass the mocked initializer API boundary.
    source=inspect.getsource(old.synthetic);assert source.count("b'fixture'")==1
    scope=dict(old.__dict__);exec(source.replace("b'fixture'","b'{}'"),scope)
    return scope['synthetic'](p,abi)
class Tests(unittest.TestCase):
    def test_generated_source_exact(self):
        for abi in (5,6):
            for n,raw in correction.outputs(abi).items():self.assertEqual((HERE/f'abi{abi}'/n).read_bytes(),raw)
    def test_unix_identity_distinct_from_geometry(self):
        for abi in (5,6):
            with arm(abi) as p:
                out,s,files=synthetic(p,abi);text=out['remote_once.py'].decode()
                self.assertEqual(text.count('os.getuid() == 1000'),1);self.assertNotIn('os.getuid() == 35',text)
                for field in ("operation['stored_compute_images'] == 35","memory['stored_compute_images'] == 35","initialized['compute_images'] == 35","len(actual) >= 35"):
                    self.assertIn(field,text)
                self.assertIn('os.getuid()==1000',out['launch_once.py'].decode())
                self.assertIn('os.getuid()==1000',out['acknowledge_once.py'].decode())
                src=(p.HERE/'prepare_outer_v3.py').read_text()
                self.assertNotIn("('== 1000','== 35')",src);self.assertNotIn("('==1000','==35')",src)
    def test_main_reaches_one_sdk_stub_only_uid1000(self):
        for abi in (5,6):
            with arm(abi) as p:
                out,s,files=synthetic(p,abi)
                rc,result,calls=preflight.exercise(s,files,1000)
                self.assertEqual(rc,2);self.assertEqual(result['status'],'FAIL_RUNTIME');self.assertEqual(result['runtime_sessions_requested'],1)
                self.assertNotIn('error',result);self.assertEqual(len(calls),1);self.assertEqual(calls[0]['limit'],1200)
                rc,result,calls=preflight.exercise(s,files,35)
                self.assertEqual(rc,2);self.assertEqual(result['status'],'FAIL_PREFLIGHT');self.assertEqual(result['runtime_sessions_requested'],0)
                self.assertEqual(calls,[]);self.assertIn('Exact authorized instance and UID',result['error'])
    def test_geometry_is_only_runtime_semantic_change(self):
        for abi in (5,6):
            with arm(abi) as p:
                out,s,files=synthetic(p,abi)
                # Reuse exact prior v2 generator with only scope identities set to
                # v3. Its generated bad UID is the sole remaining remote delta.
                raw=(p.HERE/'prepare_outer_v2.py').read_bytes();scope=dict(__name__='v2_comparison',__file__=str(p.HERE/'prepare_outer_v2.py'))
                exec(raw,scope);scope.update(JOB=p.JOB,NAMESPACE=p.NAMESPACE,SCHEMA=p.SCHEMA)
                prior=scope['sources'](s['COMPILE_RECEIPT_SHA'],20000,s['PINS'],1200)
                self.assertEqual(out['remote_once.py'],prior['remote_once.py'].replace(b'os.getuid() == 35',b'os.getuid() == 1000'))
                for name in ('driver_cli','driver_contract','bounds'):
                    self.assertEqual(old.derive.function((p.HERE/'prepare_outer_v2.py').read_text(),name),old.derive.function((p.HERE/'prepare_outer_v3.py').read_text(),name))
if __name__=='__main__':unittest.main(verbosity=2)
