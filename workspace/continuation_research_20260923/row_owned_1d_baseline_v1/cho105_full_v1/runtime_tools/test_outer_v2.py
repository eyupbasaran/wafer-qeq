"""Real nested-file imports with all subprocess creation denied; no SDK/network."""
import contextlib,importlib,sys,unittest
from pathlib import Path
from unittest import mock
import correct_outer_v2 as correction
import test_outer as old
HERE=Path(__file__).resolve().parent
NAMES=old.NAMES+('prepare_outer_v2','finalize_outer_v2','lifecycle','launch_once','acknowledge_once','grid_runtime_transport','grid_runtime_remote','runtime_ack_transport')
@contextlib.contextmanager
def arm(abi):
    saved={n:sys.modules.pop(n,None) for n in NAMES};paths=list(sys.path);sys.path.insert(0,str(HERE/f'abi{abi}'))
    try:yield importlib.import_module('prepare_outer_v2'),importlib.import_module('finalize_outer_v2')
    finally:
        sys.path[:]=paths
        for n in NAMES:
            sys.modules.pop(n,None)
            if saved[n] is not None:sys.modules[n]=saved[n]
class Tests(unittest.TestCase):
    def test_additive_exact_source(self):
        for abi in (5,6):
            for n,raw in correction.outputs(abi).items():self.assertEqual((HERE/f'abi{abi}'/n).read_bytes(),raw)
    def test_actual_nested_generated_imports(self):
        # Each directory is retained as a synthetic-only source snapshot, at the
        # same depth as real controls. It has no preparation/intent/package.
        for abi in (5,6):
            with arm(abi) as (p,f):
                out,scope,files=old.synthetic(p,abi)
                folder=HERE.parent/f'path-smoke-abi{abi}-v2r1';self.assertFalse(folder.exists());folder.mkdir()
                for n,raw in out.items():
                    with(folder/n).open('xb') as h:h.write(raw)
                with(folder/'SYNTHETIC_ONLY.txt').open('x') as h:h.write('Import test only. No actual receipt, preparation, intent, or authorized operation. Never launch.\n')
                paths=list(sys.path);sys.path.insert(0,str(folder))
                for name in ('collector','lifecycle'):sys.modules.pop(name,None)
                try:
                    with mock.patch('subprocess.Popen',side_effect=AssertionError('No subprocess')),mock.patch('subprocess.run',side_effect=AssertionError('No subprocess')):
                        launch=p.load(folder/'launch_once.py',f'cho_nested_launch_{abi}')
                        ack=p.load(folder/'acknowledge_once.py',f'cho_nested_ack_{abi}')
                        collector=p.load(folder/'collector.py',f'cho_nested_collector_{abi}')
                        lifecycle=p.load(folder/'lifecycle.py',f'cho_nested_lifecycle_{abi}')
                        self.assertEqual(launch.WORKSPACE,p.ROOT)
                        self.assertEqual(launch.TRANSPORT,ack.TRANSPORT)
                        self.assertTrue(launch.TRANSPORT.is_file());self.assertTrue(launch.ELF_GATE.is_file())
                        self.assertEqual(launch.COMPILE,p.COMPILE_BASE)
                        self.assertTrue((launch.CANDIDATE/'manifest.json').is_file())
                        self.assertEqual(collector.PARENT,p.BASE/'strict_full_progress_compile_v1/collector.py')
                        query=collector.query(p.JOB,p.NAMESPACE,'a'*64,launch.t.GUARD_SHA,0,True)
                        compile(query,'collector-query','exec');compile(launch.bootstrap(),'bootstrap','exec')
                        self.assertEqual(launch.remote.JOB,ack.JOB);self.assertEqual(launch.remote.NAMESPACE,p.NAMESPACE)
                        self.assertEqual(lifecycle.collect.__globals__['collector'].PARENT,collector.PARENT)
                        self.assertEqual(p.bounds(1200),scope['BOUNDS'])
                        self.assertEqual(scope['validate_provenance'](files)['geometry'],[7,5])
                finally:sys.path[:]=paths
    def test_science_and_admission_unchanged(self):
        for abi in (5,6):
            with arm(abi) as (p,f):
                before=(p.HERE/'prepare_outer.py').read_text();after=(p.HERE/'prepare_outer_v2.py').read_text()
                for name in ('compile_gate','driver_cli','driver_contract','bounds'):
                    self.assertEqual(old.derive.function(before,name),old.derive.function(after,name))
                self.assertIn("'outer-v2-tests-v2/result.json'",after)
                self.assertIn("'cho-v2-path-test-source':",after)
                self.assertNotIn("'cho-v2-path-tests':",after)
                self.assertEqual(p.OUT.name,f'runtime_control_abi{abi}_v2')
                self.assertEqual(p.c.N,105);self.assertEqual(p.driver_contract()['entrypoint_calls'],1)
    def test_source_has_no_network_invocation(self):
        source=(HERE/'correct_outer_v2.py').read_text()
        self.assertNotIn('subprocess.',source);self.assertNotIn('Popen(',source)
if __name__=='__main__':unittest.main(verbosity=2)
