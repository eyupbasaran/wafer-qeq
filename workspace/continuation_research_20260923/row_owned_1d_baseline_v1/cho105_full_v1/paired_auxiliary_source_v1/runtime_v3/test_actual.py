"""Authentic ELF+CSR pre/post remote.main integration, no SDK or SSH."""
import json,sys,unittest
from unittest import mock
import derive as d
import prepare_outer as p
from real_remote_main import exercise
RECEIPT='f9e9115f2f4e8f7c17d45665b505d4b118195b009c8e181a6a54532f8b21ba6e'
FIXTURE='fc34154b0faf1fa3decd24e06db3be80e203a5b399a323ba9345f41d2e20893a'
class Tests(unittest.TestCase):
    def test_only_remote_two_args_and_identity_delta(self):
        for n,b in d.outputs().items():self.assertEqual((d.HERE/n).read_bytes(),b)
        for n in ('driver.py','contract.py','check_session.py','finalize.py','prepare_fixture.py','fixture-v1/manifest.json','fixture-v1/driver-inputs.npz'):self.assertEqual((d.HERE/n).read_bytes(),d.original(n))
    def test_full_actual_remote_pre_and_post_checks(self):
        staging=p.HERE.parent/'runtime_control_v3_local_staging_v2';self.assertFalse(staging.exists());self.assertFalse(p.OUT.exists())
        original=p.qualification_paths
        def qp():out=original();out.pop('tests-v2/result.json');return out
        with mock.patch.object(p,'OUT',staging),mock.patch.object(p,'qualification_paths',side_effect=qp),mock.patch('subprocess.Popen',side_effect=AssertionError('No process')),mock.patch('subprocess.run',side_effect=AssertionError('No process')):
            prepared=p.prepare(RECEIPT,1200,FIXTURE)
            with (staging/'DO_NOT_LAUNCH.txt').open('x') as f:f.write('Local integration staging only. Never launch.\n')
            old=list(sys.path);sys.path.insert(0,str(staging))
            try:
                launch=p.load(staging/'launch_once.py','ABI8_v3_actual_launch_import');ack=p.load(staging/'acknowledge_once.py','ABI8_v3_actual_ack_import')
                self.assertEqual(launch.WORKSPACE,p.ROOT);self.assertEqual(launch.TRANSPORT,ack.TRANSPORT)
                launch.prior();files,proof=launch.payload();self.assertEqual(launch.remote.validate_provenance(files),proof);compile(launch.bootstrap(),'detached-bootstrap','exec')
            finally:sys.path[:]=old
        root=p.HERE/'real-artifact-main-v2';rc,result,calls,loaded=exercise(files['remote_once.py'],files,root,p.SCHEMA)
        self.assertEqual(rc,0,result);self.assertEqual(result['status'],p.RUNTIME_STATUS);self.assertEqual(len(calls),1);self.assertEqual(calls[0]['limit'],1200)
        self.assertEqual(loaded,['screen_elf_gate','screen_elf_initializers'])
        for n in ('preruntime-memory.json','postruntime-memory.json','preruntime-initialized-memory.json'):self.assertTrue((root/n).is_file())
        self.assertEqual(p.read(root/'preruntime-memory.json'),p.read(p.COMPILED/'memory.json'))
        self.assertEqual(p.read(root/'preruntime-initialized-memory.json'),p.read(p.COMPILED/'initialized-memory.json'))
        # Negative control reproduces the missed source-geometry/compiled-params bug.
        broken=files['remote_once.py'].decode()
        for call in ("elf.inspect_build(ROOT/'build', "+repr(d.PARAMS)+", fabric_width=14, offset_x=4, offset_y=1)","elf.recheck(ROOT/'build', memory, "+repr(d.PARAMS)+")"):
            self.assertEqual(broken.count(call),1);broken=broken.replace(call,call.replace(repr(d.PARAMS),'PARAMS'))
        rc,bad,calls,_=exercise(broken.encode(),files,p.HERE/'old-args-negative-v1',p.SCHEMA)
        self.assertEqual(rc,2);self.assertEqual(bad['status'],'FAIL_PREFLIGHT');self.assertIn('Exact parameter key set',bad['error']);self.assertEqual(calls,[])
        self.assertFalse(p.OUT.exists());self.assertFalse((staging/'runtime-v1').exists())
if __name__=='__main__':unittest.main(verbosity=2)
