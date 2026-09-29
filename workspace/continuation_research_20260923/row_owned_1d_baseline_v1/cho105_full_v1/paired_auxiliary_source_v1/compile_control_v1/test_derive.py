import importlib.util,json,re,types,unittest
from pathlib import Path
from unittest import mock
import derive as d

def generated():
    made=d.outputs();original=importlib.util.spec_from_file_location
    class Loader:
        def __init__(self,path):self.path=path
        def create_module(self,spec):return None
        def exec_module(self,module):module.__file__=str(self.path);exec(compile(made[self.path.name],str(self.path),'exec'),module.__dict__)
    def spec(name,path,*a,**k):
        path=Path(path)
        if path.parent==d.HERE and path.name in made:return importlib.util.spec_from_loader(name,Loader(path))
        return original(name,path,*a,**k)
    m=types.ModuleType('actual_full_auxiliary_compile');m.__file__=str(d.HERE/'control.py')
    with mock.patch('importlib.util.spec_from_file_location',side_effect=spec),mock.patch('subprocess.run',side_effect=AssertionError('No processes')):
        exec(compile(made['control.py'],m.__file__,'exec'),m.__dict__);regular=m.t.regular_bytes
        def rb(path,*a,**k):
            path=Path(path)
            return made[path.name] if path.parent==d.HERE and path.name in made else regular(path,*a,**k)
        with mock.patch.object(m.t,'regular_bytes',side_effect=rb):paths=m.package_paths()
        modules={}
        for name in ('collector.py','lifecycle.py'):
            z=types.ModuleType('auxiliary_'+name);z.__file__=str(d.HERE/name)
            if name=='lifecycle.py':
                with mock.patch.dict('sys.modules',{'collector':modules['collector.py']}):exec(compile(made[name],z.__file__,'exec'),z.__dict__)
            else:exec(compile(made[name],z.__file__,'exec'),z.__dict__)
            modules[name]=z
    return made,m,paths,modules

class Tests(unittest.TestCase):
    def test_actual_full_candidate_and_package(self):
        made,m,paths,modules=generated();cm=d.read(d.SOURCE/'candidate-v2/manifest.json')
        self.assertEqual(m.ROOT,d.HERE.parents[4]);self.assertEqual(m.CANDIDATE,d.SOURCE);self.assertEqual(m.CANDIDATE_SHA,d.CANDIDATE_SHA)
        self.assertEqual(m.r.CANDIDATE_SHA,d.CANDIDATE_SHA);self.assertEqual(m.r.JOB,d.JOB);self.assertEqual(m.r.NAMESPACE,d.NAMESPACE)
        self.assertEqual(paths['candidate-manifest.json'],d.SOURCE/'candidate-v2/manifest.json')
        self.assertEqual(paths['permutation.npz'],d.SOURCE/'candidate-v2/permutation.npz')
        self.assertEqual(len(paths),46);self.assertEqual({n[7:] for n in paths if n.startswith('source/')},set(cm['sources']))
        for n,pin in cm['carried_parent_files'].items():self.assertEqual(d.ident((d.SOURCE/'candidate-v2'/n).read_bytes()),pin)
        self.assertIs(modules['lifecycle.py'].derive,d)
    def test_every_generated_hash_and_correct_prospective_metadata(self):
        made,_,_,_=generated()
        for n,raw in made.items():
            for value in re.findall(rb"['\"]([0-9a-f]{60,66})['\"]",raw):self.assertEqual(len(value),64,n)
        self.assertNotIn(d.BAD_FIELD.encode(),made['remote.py']);self.assertIn(("input_arrays_sha256='"+d.ARRAY_SHA+"'").encode(),made['remote.py'])
        self.assertIn(b'resident_static_fit_proven=True',made['remote.py']);self.assertIn(d.STATUS.encode(),made['remote.py'])
        self.assertIn(b'compile_seconds=1200',made['remote.py']);self.assertIn(b'--max-parallelism=2',made['remote.py']);self.assertIn(b'<=48128',made['remote.py'])
    def test_component_must_be_qualified_not_just_compiled(self):
        for result in ({'status':'PASS_COMPILED_CHO105_PAIRED_OPERATOR'}, {'status':'FAIL_PAIRED_COMPONENT_EVIDENCE_JOIN'},{}):
            with self.assertRaises(ValueError):d.validate_success(result,'a'*64)
        good=dict(status='PASS_NATIVE_CHO105_PAIRED_COMPONENT',native_execution_proven=True,hardware_execution=False,
            component_qualified=True,all_results_acknowledged=True,complete_gather_verified=True,complete_runtime_matrix_persistence_verified=True,
            runtime_receipt_sha256='a'*64,compile_receipt_sha256='5c9c5c307c30b42731aafd9a1ebf34d460aeeca41203af0a6a1ec81409e07779')
        d.validate_success(good,'a'*64)
        for n,v in [('component_qualified',False),('runtime_receipt_sha256','b'*64),('complete_gather_verified',False)]:
            bad=dict(good);bad[n]=v
            with self.assertRaises(ValueError):d.validate_success(bad,'a'*64)
        with self.assertRaises(FileNotFoundError):d.predecessor('a'*64)
    def test_source_contract_rejects_wrong_abi_or_gates(self):
        made,m,_,_=generated();cm=d.read(d.SOURCE/'candidate-v2/manifest.json');im=d.read(d.SOURCE/'candidate-v2/initializer-manifest.json')
        m.verify_sources_contract(cm,im)
        for n,v in [('abi_version',7),('final_online_eta',1e-6),('max_updates_per_RHS',401)]:
            bad=dict(cm);bad[n]=v
            with self.assertRaises(ValueError):m.verify_sources_contract(bad,im)
        self.assertFalse((d.HERE/'control.py').exists());self.assertFalse((d.HERE/'preparation.json').exists())
    def test_bootstrap_status_and_actual_qualification_paths(self):
        source,contract=d.bootstrap_source()
        self.assertIn(d.STATUS,source);self.assertNotIn('PASS_COMPILED_CHO105_PAIRED_OPERATOR',source)
        for name,path in d.qualification_paths().items():
            if name not in ('tests-v1/result.json','lifecycle.py','collector.py','elf_initializers.py'):
                self.assertTrue(path.is_file(),name)
if __name__=='__main__':unittest.main()
