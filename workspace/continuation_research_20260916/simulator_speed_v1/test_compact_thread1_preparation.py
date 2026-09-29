"""Offline factory checks in disposable fixtures; never launch any process."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

HERE=Path(__file__).resolve().parent

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

class PreparationTests(unittest.TestCase):
    def fixture(self,root,verdict='PASS_SINGLE_RUN_SIMULATOR_COMPARISON',ack_receipt='fixture-receipt'):
        # Explicit test-only receipts cannot pass real transport verification.
        for name in ['compact_driver_t1.py','runtime_t1_v1/remote_once.py',
                     'runtime_t1_v1/launch_once.py','runtime_t1_v1/acknowledge_once.py',
                     'runtime_t1_v1/test_launch_once.py']:
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((HERE/name).read_bytes())
        p=root/'comparison-t1-v1/result.json';p.parent.mkdir()
        p.write_text(json.dumps(dict(status=verdict,identical_compiled_build=True,
                                    candidate=dict(receipt_sha256='fixture-receipt'))))
        p=root/'runtime_t1_v1/acknowledgement-v1/result.json';p.parent.mkdir()
        p.write_text(json.dumps(dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=ack_receipt)))
        module=load(HERE/'prepare_compact_transport_t1.py','compact_factory_fixture')
        module.HERE=root
        return module

    def test_exact_generated_sources(self):
        m=load(HERE/'prepare_compact_thread1.py','compact_variant_builder')
        for name,raw in m.sources().items():self.assertEqual((HERE/name).read_bytes(),raw)

    def test_missing_full_reference_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=load(HERE/'prepare_compact_transport_t1.py','missing_reference')
            m.HERE=root
            with self.assertRaises(FileNotFoundError):m.main()
            self.assertFalse((root/'runtime_compact_t1_v1').exists())

    def test_failed_full_reference_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=self.fixture(root,'FAIL_LOCAL_SIMULATOR_COMPARISON')
            with self.assertRaisesRegex(ValueError,'baseline must pass'):m.main()
            self.assertFalse((root/'runtime_compact_t1_v1').exists())

    def test_unrelated_ack_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=self.fixture(root,ack_receipt='wrong-fixture')
            with self.assertRaisesRegex(ValueError,'custody must be closed'):m.main()
            self.assertFalse((root/'runtime_compact_t1_v1').exists())

    def test_generated_transport_keeps_caps_and_reduced_scope(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=self.fixture(root)
            with contextlib.redirect_stdout(io.StringIO()):m.main()
            target=root/'runtime_compact_t1_v1'
            remote=load(target/'remote_once.py','compact_fixture_remote')
            self.assertEqual(remote.BOUNDS['runtime_seconds'],1800)
            self.assertEqual(remote.BOUNDS['transport_seconds'],2280)
            self.assertIn('compact1',remote.NAMESPACE)
            self.assertEqual(remote.DRIVER_SHA,m.sha((root/'compact_driver_t1.py').read_bytes()))
            launch=(target/'launch_once.py').read_text()
            self.assertIn("comparison-t1-v1/result.json",launch)
            self.assertIn("runtime_t1_v1/acknowledgement-v1/result.json",launch)
            self.assertNotIn('comparison-t2-v1',launch)
            self.assertIn('full_capture_qualification_possible=False',(target/'remote_once.py').read_text())
            self.assertIn('d2h_calls=6',(target/'remote_once.py').read_text())
            for path in target.glob('*.py'):compile(path.read_bytes(),str(path),'exec')
            with self.assertRaisesRegex(ValueError,'Fresh compact operation only'):m.main()

if __name__=='__main__':unittest.main()
