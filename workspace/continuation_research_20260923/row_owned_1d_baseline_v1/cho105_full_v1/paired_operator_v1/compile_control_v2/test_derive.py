"""Execute the actual generated package inventory with immutable local inputs."""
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
    module=types.ModuleType('actual_paired_compile_v2');module.__file__=str(d.HERE/'control.py')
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
            m=types.ModuleType('actual_compile_v2_'+name);m.__file__=str(d.HERE/name)
            if name=='lifecycle.py':
                with mock.patch.dict('sys.modules',{'collector':modules['collector.py']}):exec(compile(made[name],m.__file__,'exec'),m.__dict__)
            else:exec(compile(made[name],m.__file__,'exec'),m.__dict__)
            modules[name]=m
    return made,module,paths,modules

class Tests(unittest.TestCase):
    def test_actual_package_inventory_and_inputs(self):
        made,m,paths,_=generated();directory=d.SOURCE/'candidate-v1';cm=json.loads((directory/'manifest.json').read_bytes())
        self.assertEqual(m.ROOT,d.HERE.parents[4]);self.assertEqual(m.CANDIDATE,d.SOURCE)
        self.assertEqual(paths['permutation.npz'],directory/'permutation.npz')
        self.assertEqual(d.ident(paths['permutation.npz'].read_bytes())['sha256'],d.PERMUTATION_SHA)
        expected={'source/'+n for n in cm['sources']}|{'candidate-manifest.json','initializer-manifest.json','permutation.npz',
            'remote.py','process_support.py','elf_gate.py','elf_initializers.py'}
        self.assertEqual(set(paths),expected);self.assertEqual(len(paths),46)
        for n,pin in cm['carried_parent_files'].items():self.assertEqual(d.ident((directory/n).read_bytes()),pin)
        self.assertNotIn('h32_csr.npz',paths);self.assertNotIn('matrix-arrays.npz',paths)
        self.assertNotIn(b'ORIGINAL',made['control.py'])
    def test_package_rejects_wrong_permutation_or_matrix_archive(self):
        made,m,paths,_=generated();ordinary=m.t.regular_bytes
        # Generated helpers stay memory-only; actual immutable inputs are read normally.
        for bad in ('permutation.npz','matrix-arrays.npz','h32_csr.npz'):
            def regular(path,*a,**k):
                path=Path(path)
                if path.parent==d.HERE and path.name in made:return made[path.name]
                raw=ordinary(path,*a,**k)
                return raw+b'bad' if path==d.SOURCE/'candidate-v1'/bad else raw
            with mock.patch.object(m.t,'regular_bytes',side_effect=regular),mock.patch.object(m,'load',return_value=types.SimpleNamespace(verify_manifest=lambda _:None)):
                with self.assertRaisesRegex(ValueError,'Exact carried CHO input'):m.package_paths()
    def test_unchanged_remote_compiler_and_actual_depth(self):
        made,m,_,modules=generated();base=d.parent().outputs()
        for n in made:
            if n!='control.py':self.assertEqual(made[n],base[n])
        self.assertEqual(m.r.JOB,d.JOB);self.assertEqual(m.r.NAMESPACE,d.NAMESPACE)
        remote=made['remote.py'];self.assertIn(b'compile_seconds=1200',remote);self.assertIn(b'--max-parallelism=2',remote)
        self.assertIn(b"memory['stored_compute_images']==35",remote);self.assertIn(b'<=48128',remote)
        self.assertTrue(callable(modules['collector.py'].query))
        self.assertIs(modules['lifecycle.py'].derive,d)
        self.assertEqual(d.PRIOR_JOB,'qeq-naive-hp-subphase-runtime-v3-20260923')
        self.assertEqual(d.PRIOR_NAMESPACE,'/home/ubuntu/qeq-naive-hp-subphase-20260923-runtime-v3')
        self.assertIn(("schema='"+d.SCHEMA+"'").encode(),made['lifecycle.py'])
    def test_source_contract_and_missing_predecessor(self):
        b=d.parent();scope=dict(need=d.need,INITIALIZER_SHA=d.INITIALIZER_SHA);exec(d.source_contract(),scope)
        scope['verify_sources_contract'](json.loads((d.SOURCE/'candidate-v1/manifest.json').read_bytes()),json.loads((d.SOURCE/'candidate-v1/initializer-manifest.json').read_bytes()))
        with self.assertRaises(ValueError):d.predecessor('')
        self.assertFalse((d.HERE/'preparation.json').exists());self.assertFalse((d.HERE/'control.py').exists())
if __name__=='__main__':unittest.main()
