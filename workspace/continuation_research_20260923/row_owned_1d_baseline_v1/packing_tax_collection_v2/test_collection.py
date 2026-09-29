import ast,contextlib,io,json,shutil,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import collect_once as c
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.l,cls.collector=c.verify()
    def test_exact_capture_leaf_only(self):
        raw=c.read(c.CONTROL/'lifecycle.py').decode();old=ast.get_source_segment(raw,next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='collect'))
        self.assertEqual(c.collection_source().replace("else:capture=l.HERE/'retrieval-v2'","else:capture=l.HERE/'retrieval-v1'"),old)
    def test_no_remote_source_change_for_collection(self):
        args=(self.l.remote.JOB,self.l.remote.NAMESPACE,'a'*64,self.l.t.GUARD_SHA,20,False)
        self.assertEqual(c.runtime_collector(self.collector).query(*args),self.collector.query(*args))
    def test_bounded_stderr_retained_without_new_remote_read(self):
        args=(self.l.remote.JOB,self.l.remote.NAMESPACE,'a'*64,self.l.t.GUARD_SHA,0,True)
        old=self.collector.query(*args);new=c.runtime_collector(self.collector,True).query(*args)
        self.assertEqual(new.replace("for line in stderr['complete_lines']:","for line in stderr.pop('complete_lines'):"),old)
        self.assertIn("complete_lines(root/'logs/runtime.stderr',8192)",new);compile(new,'readonly-progress','exec')
    def test_actual_collect_boundary_stub_preserves_failure(self):
        tmp=Path(tempfile.mkdtemp(prefix='packing-readonly-collection-test-',dir=c.HERE));(tmp/'runtime-v1').mkdir()
        shutil.copyfile(c.CONTROL/'runtime-v1/intent.json',tmp/'runtime-v1/intent.json');shutil.copyfile(c.CONTROL/'runtime-v1/package.tar.gz',tmp/'runtime-v1/package.tar.gz')
        shutil.copytree(c.CONTROL/'retrieval-v1',tmp/'retrieval-v1');before=c.sha((tmp/'retrieval-v1/result.json').read_bytes())
        l=types.SimpleNamespace(**self.l.__dict__);l.HERE=tmp;calls=[]
        def stub(command,**kwargs):
            calls.append(command);self.assertEqual(command,self.l.SSH);self.assertEqual(kwargs['timeout'],200)
            self.assertIn("progress_only=False",kwargs['input'].decode());kwargs['stderr'].write(b'SYNTHETIC_NO_RECEIPT\n');return types.SimpleNamespace(returncode=1)
        with mock.patch('subprocess.run',side_effect=stub),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(c.collect(l,self.collector,20),2)
        self.assertEqual(len(calls),1);self.assertEqual(c.sha((tmp/'retrieval-v1/result.json').read_bytes()),before)
        result=json.loads((tmp/'retrieval-v2/result.json').read_text());self.assertEqual(result['status'],'FAIL_READ_ONLY_COLLECTION');self.assertEqual(result['remote_writes'],0)
        self.assertFalse((tmp/'runtime-v1/retrieved').exists())
        with self.assertRaises(ValueError):c.collect(l,self.collector,20)
    def test_bounds_fail_closed(self):
        for wait in (-1,61,True):
            with self.assertRaises(ValueError):c.collect(self.l,self.collector,wait)
        with self.assertRaises(ValueError):c.collect(self.l,self.collector,1,True)
if __name__=='__main__':unittest.main()
