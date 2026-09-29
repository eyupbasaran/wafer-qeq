import ast,copy,json,unittest
from unittest.mock import patch
import launch_once as l
import generation as g
r=l.remote
class TransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(l.subprocess,'run',side_effect=AssertionError('No network')):
            cls.files,cls.prior,cls.generated=l.payload(g.HERE/'candidate-v1')
    def test_complete_payload_and_current_predecessor(self):
        self.assertEqual(self.prior['receipt'],r.PRIOR_RECEIPT)
        self.assertEqual(r.SOURCE_RECEIPT,g.PARENT_RECEIPT)
        self.assertEqual(self.generated['output_kernel']['sha256'],r.KERNEL)
        self.assertEqual(self.files['remote_once.py'],(g.HERE/'remote_once.py').read_bytes())
    def test_kernel_native_and_matrix_mutations_even_rehashed_rejected(self):
        for name in ('kernel.csl','hypersparse_spmv/pe.csl','matrix/pe_0519.csl'):
            with self.subTest(name=name):
                files=dict(self.files);m=copy.deepcopy(self.generated)
                key='pilot/source/'+name;files[key]+=b'\n'
                m['source_files'][name]=r.item(files[key])
                if name=='kernel.csl':m['output_kernel']=r.item(files[key])
                files['generation-manifest.json']=json.dumps(m).encode()
                with self.assertRaises(ValueError):r.validate_source(dict(files={k:r.item(v) for k,v in files.items()}),l.PayloadView(files))
    def test_forged_parent_rejected(self):
        files=dict(self.files);parent=json.loads(files['parent-source-inventory.json'])
        parent['kernel.csl']=dict(bytes=0,sha256='0'*64)
        files['parent-source-inventory.json']=json.dumps(parent).encode()
        with self.assertRaises(ValueError):r.validate_source(dict(files={k:r.item(v) for k,v in files.items()}),l.PayloadView(files))
    def test_exact_copy_body_and_scope_flags(self):
        self.assertEqual(r.BEFORE,g.BEFORE);self.assertEqual(r.AFTER,g.AFTER)
        for key,value in (('stub_grid_must_never_run',False),('supported_modes',[0,1])):
            files=dict(self.files);m=copy.deepcopy(self.generated);m[key]=value
            files['generation-manifest.json']=json.dumps(m).encode()
            with self.assertRaises(ValueError):r.validate_source(dict(files={k:r.item(v) for k,v in files.items()}),l.PayloadView(files))
    def test_remote_process_body_unchanged_except_exact_scope_names(self):
        a=(g.PARENT/'remote_once.py').read_text().split('def interrupt(',1)[1]
        a=a.replace('resident-pcg-ordinary-specialized-compile-v1','resident-pcg-arithmetic-engine-compile-v1').replace(
            '/home/ubuntu/qeq-resident-pcg-ordinary-specialized-20260915-compile-v1','/home/ubuntu/qeq-resident-pcg-arithmetic-engine-20260915-compile-v1')
        b=(g.HERE/'remote_once.py').read_text().split('def interrupt(',1)[1]
        self.assertEqual(a.rstrip(),b.rstrip())
    def test_single_compiler_single_transport(self):
        tree=ast.parse((g.HERE/'launch_once.py').read_text())
        self.assertEqual(sum(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name)
            and n.func.value.id=='subprocess' and n.func.attr=='run' for n in ast.walk(tree)),1)
        self.assertEqual(r.BOUNDS['compile_seconds'],240)
        self.assertEqual((g.HERE/'remote_once.py').read_text().count('support.command('),1)
        self.assertNotIn('SdkRuntime',(g.HERE/'remote_once.py').read_text())
    def test_guard_and_deadline_enforced(self):
        s=l.bootstrap()
        self.assertIn("'ld.lld'",s);self.assertIn("guard+['begin',job]",s)
        self.assertIn('All preserved jobs unchanged',s);self.assertNotIn("guard+['received'",s)
        with patch.object(l.time,'time',return_value=l.SESSION_DEADLINE_EPOCH+1):
            with self.assertRaises(ValueError):l.launch(g.HERE/'candidate-v1',g.HERE/'compile-v1')
if __name__=='__main__':unittest.main(verbosity=2)
