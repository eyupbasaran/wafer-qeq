"""Actual corrected package and actual acknowledged failure, without network."""
import importlib.util,json,types,unittest
from pathlib import Path
from unittest import mock
import derive as d

def generated():
    made=d.outputs();original=importlib.util.spec_from_file_location
    class Loader:
        def __init__(self,path):self.path=path
        def create_module(self,spec):return None
        def exec_module(self,module):
            module.__file__=str(self.path);exec(compile(made[self.path.name],str(self.path),'exec'),module.__dict__)
    def spec(name,path,*a,**k):
        path=Path(path)
        if path.parent==d.HERE and path.name in made:return importlib.util.spec_from_loader(name,Loader(path))
        return original(name,path,*a,**k)
    module=types.ModuleType('actual_paired_compile_v3');module.__file__=str(d.HERE/'control.py')
    with mock.patch('importlib.util.spec_from_file_location',side_effect=spec),mock.patch('subprocess.run',side_effect=AssertionError('No process')):
        exec(compile(made['control.py'],module.__file__,'exec'),module.__dict__)
        ordinary=module.t.regular_bytes
        def regular(path,*a,**k):
            path=Path(path)
            if path.parent==d.HERE and path.name in made:return made[path.name]
            return ordinary(path,*a,**k)
        with mock.patch.object(module.t,'regular_bytes',side_effect=regular):paths=module.package_paths()
        modules={}
        for name in ('collector.py','lifecycle.py'):
            m=types.ModuleType('actual_compile_v3_'+name);m.__file__=str(d.HERE/name)
            if name=='lifecycle.py':
                with mock.patch.dict('sys.modules',{'collector':modules['collector.py']}):exec(compile(made[name],m.__file__,'exec'),m.__dict__)
            else:exec(compile(made[name],m.__file__,'exec'),m.__dict__)
            modules[name]=m
    return made,module,paths,modules

class Tests(unittest.TestCase):
    def test_actual_corrected_package_and_depth(self):
        made,m,paths,modules=generated();directory=d.SOURCE/'candidate-v2';cm=json.loads((directory/'manifest.json').read_bytes())
        self.assertEqual(m.ROOT,d.HERE.parents[4]);self.assertEqual(m.CANDIDATE,d.SOURCE)
        self.assertEqual(m.CANDIDATE_SHA,d.CANDIDATE_SHA);self.assertEqual(m.r.CANDIDATE_SHA,d.CANDIDATE_SHA)
        self.assertEqual(m.r.JOB,d.JOB);self.assertEqual(m.r.NAMESPACE,d.NAMESPACE)
        self.assertEqual(paths['permutation.npz'],directory/'permutation.npz')
        self.assertEqual(paths['source/kernel.csl'],directory/'source/kernel.csl')
        self.assertEqual(d.ident(paths['source/kernel.csl'].read_bytes())['sha256'],d.KERNEL_SHA)
        self.assertEqual(set(paths),{'source/'+n for n in cm['sources']}|{'candidate-manifest.json','initializer-manifest.json','permutation.npz','remote.py','process_support.py','elf_gate.py','elf_initializers.py'})
        for n,pin in cm['carried_parent_files'].items():self.assertEqual(d.ident((directory/n).read_bytes()),pin)
        self.assertIs(modules['lifecycle.py'].derive,d)
        self.assertIn(("schema='"+d.SCHEMA+"'").encode(),made['lifecycle.py'])
        self.assertIn(b'compile_seconds=1200',made['remote.py']);self.assertIn(b'--max-parallelism=2',made['remote.py'])
        self.assertIn(b"memory['stored_compute_images']==35",made['remote.py']);self.assertIn(b'<=48128',made['remote.py'])
    def test_actual_preserved_predecessor_and_no_invocation(self):
        with mock.patch('subprocess.run',side_effect=AssertionError('No process')):proof=d.predecessor(d.PRIOR_RECEIPT)
        self.assertEqual(proof['operation_status'],'FAIL_COMPILE');self.assertEqual(proof['runtime_sessions'],0)
        self.assertTrue(proof['failure_preserved']);self.assertTrue(proof['exact_ACK_verified'])
        self.assertFalse(proof['scientific_success_required'])
        with self.assertRaises(ValueError):d.predecessor('0'*64)
    def test_ack_scope_rejects_laundering_or_unresolved_work(self):
        ack=json.loads((d.PRIOR/'acknowledgement-v1/result.json').read_bytes());d.verify_failure_ack(ack,d.PRIOR_RECEIPT)
        for n,v in [('acknowledged_operation_status','PASS_COMPILED_CHO105_PAIRED_OPERATOR'),('acknowledged_runtime_sessions',1),('shutdown_timer_cancelled',False),('live_compiler_linker_container_simulator',[1])]:
            bad=dict(ack);bad[n]=v
            with self.assertRaises(ValueError):d.verify_failure_ack(bad,d.PRIOR_RECEIPT)
    def test_no_generated_controls(self):
        self.assertFalse((d.HERE/'control.py').exists());self.assertFalse((d.HERE/'preparation.json').exists())
if __name__=='__main__':unittest.main()
