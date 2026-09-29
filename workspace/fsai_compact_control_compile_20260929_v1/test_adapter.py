"""Prelaunch local adapter checks; does not execute a remote operation."""
from datetime import datetime,timezone
import hashlib,io,json,tarfile,unittest
from pathlib import Path
from compile_once import derive,H,R,CANDIDATE_SHA

class AdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=derive();cls.c=cls.m.load_control()
        cls.p=json.loads((H/'compile-v1/preparation.json').read_bytes())
        cls.manifest=cls.p['manifest']
        with tarfile.open(fileobj=io.BytesIO((H/'compile-v1/package.tar.gz').read_bytes()),mode='r:gz') as t:
            cls.files={f.name:t.extractfile(f).read() for f in t.getmembers()}
    def test_exact_candidate_and_package_closure(self):
        m=self.manifest
        self.assertEqual(m['candidate_manifest_sha256'],CANDIDATE_SHA)
        self.assertEqual(set(self.files),set(m['files'])|{'package-manifest.json'})
        for n,pin in m['files'].items(): self.assertEqual(self.c.ident(self.files[n]),pin,n)
        candidate=json.loads(self.files['candidate-manifest.json'])
        self.assertEqual(len(candidate['sources']),80)
        for n,pin in candidate['sources'].items():self.assertEqual(self.c.ident(self.files['source/'+n]),pin,n)
    def test_only_verbose_changes_remote_supervisor(self):
        old=(R/'fsai_native_compile_20260929_v2/compile-v1/retrieval-v1/retrieved/remote_compile.py').read_bytes()
        self.assertEqual(self.files['remote_compile.py'],old.replace(b"'--max-parallelism=2']",b"'--max-parallelism=2','--verbose']"))
    def test_fresh_job_and_fixed_abi(self):
        m=self.manifest
        self.assertEqual(m['namespace'],'/home/ubuntu/qeq-fsai-cho105-abi31-20260929-compact-compile-v1')
        self.assertEqual(m['job'],'qeq-fsai-cho105-abi31-compact-compile-v1-20260929')
        self.assertEqual(m['boot_id'],self.c.BOOT);self.assertEqual(m['guard_sha256'],self.c.GUARD_SHA)
        self.assertEqual(m['params']['pcols']*m['params']['prows'],35)
        self.assertEqual(m['accumulation_policy'],1);self.assertFalse(m['automatic_retry'])
    def test_stage_and_overall_deadlines(self):
        self.assertEqual(self.m.END,int(datetime.fromisoformat('2026-09-29T23:41:57+00:00').timestamp()))
        self.assertEqual(self.m.FREEZE,int(datetime.fromisoformat('2026-09-29T22:28:57+00:00').timestamp()))
        self.assertEqual(self.m.END-self.m.FREEZE,4380)
        self.assertLess(self.m.END,int(datetime.fromisoformat('2026-09-30T05:00:00+00:00').timestamp()))
        self.assertEqual(self.manifest['compile_seconds'],1200)
    def test_only_terminal_temporary_retention_changes_bootstrap_body(self):
        old=(R/'fsai_native_compile_20260929_v2/compile-v1/bootstrap.py').read_text().split('\nimport base64',1)[1]
        new=(H/'compile-v1/bootstrap.py').read_text().split('\nimport base64',1)[1]
        self.assertEqual(new,old.replace("temporary=name.startswith('tmp/') or any('simfab_traces' in v for v in PurePosixPath(name).parts)",
                                       "temporary=any('simfab_traces' in v for v in PurePosixPath(name).parts)"))
    def test_all_generated_python_parses(self):
        compile((H/'compile-v1/bootstrap.py').read_bytes(),'bootstrap','exec')
        for n in ('remote_compile.py','process_support.py','elf_gate.py'):
            compile(self.files[n],n,'exec')
    def test_prepared_revalidates_exact_bytes_without_network(self):
        self.assertEqual(self.c.prepared(H/'compile-v1'),self.p)
    def test_no_runtime_in_package(self):
        self.assertNotIn('remote_runtime.py',self.files)
        self.assertEqual(self.files['remote_compile.py'].count(b'result.update(status=\'FAIL_COMPILE\',compile_invocations=1)'),1)
        self.assertIn(b'runtime_sessions_requested=0',self.files['remote_compile.py'])
        self.assertIn(b'memory[\'max_low_memory_end\']<=48128',self.files['remote_compile.py'])
    def test_bounded_admission(self):
        a=json.loads((H/'compile-v1/admission.json').read_bytes())
        self.assertEqual(a['max_compile_invocations'],1);self.assertFalse(a['simulator_authorized'])
        self.assertEqual(sum(a[k] for k in ('custody_bound_seconds','local_all_image_audit_seconds','publication_seconds','reserve_seconds')),4380)

if __name__=='__main__':unittest.main(verbosity=2)
