import ast
import hashlib
import json
import unittest
import sdk_tools_once as m


class ScopeTests(unittest.TestCase):
    def test_syntax(self):
        for name in ('SUPPORT','PROBE','REMOTE'):
            compile(getattr(m,name),name,'exec')

    def test_help_only_allowlist(self):
        tree=ast.parse(m.PROBE)
        loops={n.target.id:n for n in ast.walk(tree) if isinstance(n,ast.For) and isinstance(n.target,ast.Name)}
        self.assertEqual(ast.literal_eval(loops['name'].iter),('llvm-readelf','llvm-objdump','llvm-dwarfdump'))
        self.assertEqual(ast.literal_eval(loops['option'].iter),('--version','--help'))
        self.assertNotIn('cslc',m.PROBE)
        self.assertNotIn('.o\'',m.PROBE)

    def test_capture_integrity(self):
        b=b'example'
        record=dict(stdout_base64=m.base64.b64encode(b).decode(),stdout_sha256=hashlib.sha256(b).hexdigest())
        self.assertEqual(m.decode(record,'stdout'),b)
        record['stdout_sha256']='0'*64
        with self.assertRaises(ValueError): m.decode(record,'stdout')

    def test_preserved_receipt_and_selection(self):
        p=m.HERE.parent/'outline_reduce_v1/compile-v1/retrieved/retrieval-manifest.json'
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),'175664a38273d0be8f6220c2a569232379a23231b22afc61a9cdd93e51c074c4')
        names=json.loads(p.read_text())['files']
        self.assertEqual(len([n for n in names if n.startswith('objects/pilot/') and n.endswith('.o')]),4)
        self.assertIn("and n.endswith('.o')",m.REMOTE)
        self.assertIn('pilot/source/kernel.csl',names)

    def test_no_retry_or_old_namespace_write(self):
        tree=ast.parse(m.REMOTE)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call)]
        self.assertEqual(len([n for n in calls if isinstance(n.func,ast.Attribute) and n.func.attr=='mkdir']),2)
        self.assertNotIn('received',m.REMOTE.split('def verify_preserved():')[1])
        self.assertIn('ConnectionAttempts=1',m.SSH)
        self.assertIn('StrictHostKeyChecking=yes',m.SSH)
        self.assertIn('start_new_session=True',m.SUPPORT)
        self.assertIn("fault='output_limit'",m.SUPPORT)


if __name__=='__main__': unittest.main()
