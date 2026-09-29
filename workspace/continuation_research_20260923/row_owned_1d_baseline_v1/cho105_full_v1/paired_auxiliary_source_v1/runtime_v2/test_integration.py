"""Actual receipt/build/fixture preparation locally; no subprocess or SDK."""
import ast,json,sys,unittest
from pathlib import Path
from unittest import mock
import derive as d
import prepare_outer as p
RECEIPT='f9e9115f2f4e8f7c17d45665b505d4b118195b009c8e181a6a54532f8b21ba6e'
FIXTURE='fc34154b0faf1fa3decd24e06db3be80e203a5b399a323ba9345f41d2e20893a'
class Tests(unittest.TestCase):
    def test_actual_driver_preflight_and_exact_metadata_faults(self):
        args=(p.COMPILED/'build',p.COMPILED/'candidate-manifest.json',p.COMPILED/'retrieval-manifest.json',RECEIPT)
        self.assertTrue(p.driver.preflight(*args)['exact_compiled_inventory'])
        original=p.c.closed_json
        for changed in [dict(d.META,extra=1),dict(d.META,params=dict(d.META['params'],nrows='104')),dict(d.META,params={'pcols':'7','prows':'5'}),dict(d.META,colors={'x':1})]:
            def parse(raw):
                obj=original(raw);return changed if obj==d.META else obj
            with mock.patch.object(p.c,'closed_json',side_effect=parse):
                with self.assertRaisesRegex(ValueError,'compiled geometry'):p.driver.preflight(*args)
    def test_source_changes_are_narrow(self):
        for n,b in d.outputs().items():self.assertEqual((d.HERE/n).read_bytes(),b)
        old=ast.parse(d.original('driver.py'));new=ast.parse((d.HERE/'driver.py').read_bytes())
        funcs=lambda t:{n.name:ast.dump(n) for n in t.body if isinstance(n,ast.FunctionDef)}
        a,b=funcs(old),funcs(new);self.assertEqual({n for n in a if a[n]!=b[n]},{'preflight'})
        for n in ('contract.py','check_session.py','finalize.py','prepare_fixture.py','fixture-v1/manifest.json','fixture-v1/driver-inputs.npz'):self.assertEqual((d.HERE/n).read_bytes(),d.original(n))
    def test_full_actual_preparation_same_depth(self):
        staging=p.HERE.parent/'runtime_control_v2_local_staging_v1';self.assertFalse(staging.exists());self.assertFalse(p.OUT.exists())
        original=p.qualification_paths
        def qualifications():
            out=original();out.pop('tests-v2/result.json');return out
        with mock.patch.object(p,'OUT',staging),mock.patch.object(p,'qualification_paths',side_effect=qualifications),mock.patch('subprocess.Popen',side_effect=AssertionError('No process')),mock.patch('subprocess.run',side_effect=AssertionError('No process')):
            report=p.prepare(RECEIPT,1200,FIXTURE)
            self.assertEqual(report['status'],'PASS_LOCAL_CHO105_ABI8_RUNTIME_PREPARATION_ONLY')
            with (staging/'DO_NOT_LAUNCH.txt').open('x') as f:f.write('Local integration staging only. No intent or SDK operation. Never launch.\n')
            old=list(sys.path);sys.path.insert(0,str(staging))
            try:
                launch=p.load(staging/'launch_once.py','ABI8_v2_actual_staging_launch')
                ack=p.load(staging/'acknowledge_once.py','ABI8_v2_actual_staging_ack')
                self.assertEqual(launch.WORKSPACE,p.ROOT);self.assertEqual(launch.TRANSPORT,ack.TRANSPORT)
                launch.prior();files,proof=launch.payload();self.assertEqual(launch.remote.validate_provenance(files),proof)
                self.assertEqual(launch.remote.JOB,p.JOB);compile(launch.bootstrap(),'detached-bootstrap','exec')
                self.assertEqual(report['compile_admission']['receipt_sha256'],RECEIPT)
            finally:sys.path[:]=old
        self.assertFalse(p.OUT.exists());self.assertFalse((staging/'runtime-v1').exists())
if __name__=='__main__':unittest.main(verbosity=2)
