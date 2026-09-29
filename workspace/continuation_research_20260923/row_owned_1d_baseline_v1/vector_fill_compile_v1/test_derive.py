import ast,copy,json,sys,types,unittest
from unittest import mock
import derive as d
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch('subprocess.Popen',side_effect=AssertionError('No process')),mock.patch('subprocess.run',side_effect=AssertionError('No process')):cls.out=d.outputs()
    def test_deferred_receipt_and_fixed_queue(self):
        for x in (None,'','placeholder'):
            with self.assertRaises(ValueError):d.predecessor(x)
        self.assertEqual(d.b.PRIOR.name,'runtime_control_v3')
        self.assertIn('paired_operator_v1',str(d.b.PRIOR))
        self.assertIn(d.PRIOR_JOB,self.out['control.py'].decode())
        self.assertFalse((d.HERE/'control.py').exists())
    def test_actual_source_contract_and_mutations(self):
        scope={'need':d.need,'INITIALIZER_SHA':d.b.INITIALIZER_SHA};exec(d.source_contract(),scope)
        cm=json.loads((d.b.CANDIDATE/'candidate-v1/manifest.json').read_bytes())
        im=json.loads((d.b.CANDIDATE/'candidate-v1/initializer-manifest.json').read_bytes())
        scope['verify_sources_contract'](cm,im)
        for field,value in [('source_parent_manifest_sha256','0'*64),('whole_operation_decision_threshold',.1),('all_timing_hooks_unchanged',False)]:
            bad=copy.deepcopy(cm);bad[field]=value
            with self.assertRaises(ValueError):scope['verify_sources_contract'](bad,im)
    def test_all_prepare_gate_lookups_and_remote_bounds(self):
        text=self.out['control.py'].decode();tree=ast.parse(text)
        fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='prepare')
        loop=next(n for n in fn.body if isinstance(n,ast.For))
        names=ast.literal_eval(loop.iter);paths=d.qualification_paths()
        self.assertEqual(names,('tests-v1/result.json','candidate-source-tests','candidate-freezer-tests','candidate-freeze-capture'))
        for n in names:self.assertIn(n,paths)
        for n in names[1:]:
            v=json.loads(paths[n].read_bytes());self.assertTrue(v['passed']);self.assertTrue(v['known_terminated']);self.assertEqual(v['returncode'],0)
        remote=self.out['remote.py'].decode()
        for value in ('compile_seconds=1200','--max-parallelism=2',"memory['stored_compute_images']==1000","memory['max_low_memory_end']<=48128",'data.inspect_build','os.getuid()==1000'):
            self.assertIn(value,remote)
    def test_actual_complete_package_and_permutation(self):
        remote=types.ModuleType('mock_vector_compile_remote');remote.__file__=str(d.HERE/'remote.py')
        exec(compile(self.out['remote.py'],remote.__file__,'exec'),remote.__dict__)
        scope={'__name__':'vector_compile_package_test','__file__':str(d.HERE/'control.py'),'REMOTE':remote}
        text=self.out['control.py'].decode().replace("r=load(HERE/'remote.py','micro_remote')",'r=REMOTE')
        exec(compile(text,scope['__file__'],'exec'),scope)
        actual=scope['t'].regular_bytes;actual_load=scope['load']
        def regular(path,*a,**kw):
            if path==d.HERE/'remote.py':return self.out['remote.py']
            if path==d.HERE/'elf_initializers.py':return self.out['elf_initializers.py']
            return actual(path,*a,**kw)
        def loader(path,name):
            if path==d.HERE/'elf_initializers.py':
                m=types.ModuleType(name);m.__file__=str(path);exec(compile(self.out['elf_initializers.py'],str(path),'exec'),m.__dict__);return m
            return actual_load(path,name)
        scope['load']=loader
        with mock.patch.object(scope['t'],'regular_bytes',side_effect=regular):paths=scope['package_paths']()
        self.assertEqual(len([n for n in paths if n.startswith('source/')]),1004)
        self.assertEqual(len(paths),1011)
        self.assertEqual(d.ident(paths['permutation.npz'].read_bytes())['sha256'],'0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182')
        self.assertEqual(paths['candidate-manifest.json'],d.b.CANDIDATE/'candidate-v1/manifest.json')
if __name__=='__main__':unittest.main(verbosity=2)
