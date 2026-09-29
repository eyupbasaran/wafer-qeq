"""Local-only prepared compiler package checks, before one remote launch."""
from datetime import datetime
import io,json,tarfile,unittest
from compile_once import H,R,CANDIDATE_SHA,derive
class CompileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=derive();cls.c=cls.m.load_control()
        cls.p=json.loads((H/'compile-v1/preparation.json').read_bytes());cls.man=cls.p['manifest']
        with tarfile.open(fileobj=io.BytesIO((H/'compile-v1/package.tar.gz').read_bytes()),mode='r:gz') as a:
            cls.files={v.name:a.extractfile(v).read() for v in a}
    def test_exact_package_closure(self):
        self.assertEqual(set(self.files),set(self.man['files'])|{'package-manifest.json'})
        for n,pin in self.man['files'].items():self.assertEqual(self.c.ident(self.files[n]),pin,n)
        self.assertEqual(self.man['candidate_manifest_sha256'],CANDIDATE_SHA)
        cm=json.loads(self.files['candidate-manifest.json'])
        self.assertEqual(len(cm['sources']),44)
        for n,pin in cm['sources'].items():self.assertEqual(self.c.ident(self.files['source/'+n]),pin)
    def test_only_remote_metadata_gate_changed(self):
        old=(R/'continuation_research_20260928/selective_compile_selective_v1/retrieval-v1/retrieved/remote_compile.py').read_bytes()
        for a,b in [(b'cho105-policy-compile-v1',b'cho105-ordinary-control-compile-v1'),
                    (b'cho105-sdk-resident-accumulation-policy-source-v1',b'cho105-sdk-ordinary-control-source-v1'),
                    (b"candidate['abi']==30",b"candidate['abi']==32"),
                    (b"'accumulation_policy': 1",b"'accumulation_policy': 2"),
                    (b"candidate['policy_id']==m['accumulation_policy']==1",b"candidate['policy_id']==m['accumulation_policy']==2")]:
            self.assertEqual(old.count(a),1);old=old.replace(a,b)
        self.assertEqual(self.files['remote_compile.py'],old)
    def test_full_geometry_no_runtime_payload(self):
        self.assertEqual(self.man['params']['pcols']*self.man['params']['prows'],35)
        self.assertEqual(self.man['accumulation_policy'],2)
        self.assertFalse(self.man['automatic_retry'])
        self.assertNotIn('remote_runtime.py',self.files)
        self.assertNotIn('FACTOR_PAYLOAD.json',self.files)
        self.assertNotIn('host-matrix.npz',self.files)
        self.assertEqual(self.man['namespace'],'/home/ubuntu/qeq-cho105-ordinary-abi32-20260930-compile-v1')
    def test_bounds_and_deadlines(self):
        self.assertEqual(self.m.END-self.m.FREEZE,4380)
        self.assertEqual(self.m.END,int(datetime.fromisoformat('2026-09-30T00:15:00+00:00').timestamp()))
        self.assertEqual(self.man['compile_seconds'],1200)
        a=json.loads((H/'compile-v1/admission.json').read_bytes())
        self.assertEqual(sum(a[k] for k in ('custody_bound_seconds','local_all_image_audit_seconds','publication_seconds','reserve_seconds')),4380)
        self.assertFalse(a['simulator_authorized']);self.assertEqual(a['max_compile_invocations'],1)
    def test_bootstrap_supervision_body_unchanged(self):
        old=(R/'fsai_native_compile_20260929_v2/compile-v1/bootstrap.py').read_text().split('\nimport base64',1)[1]
        new=(H/'compile-v1/bootstrap.py').read_text().split('\nimport base64',1)[1]
        self.assertEqual(new,old)
    def test_prepared_and_generated_python(self):
        self.assertEqual(self.c.prepared(H/'compile-v1'),self.p)
        compile((H/'compile-v1/bootstrap.py').read_bytes(),'bootstrap','exec')
        for n in ('remote_compile.py','elf_gate.py','process_support.py'):compile(self.files[n],n,'exec')
if __name__=='__main__':unittest.main(verbosity=2)
