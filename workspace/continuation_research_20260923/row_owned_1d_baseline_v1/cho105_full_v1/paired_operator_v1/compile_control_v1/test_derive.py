import ast,copy,json,unittest
import derive as d
class Tests(unittest.TestCase):
    def test_source_contract(self):
        scope=dict(need=d.need,INITIALIZER_SHA=d.INITIALIZER_SHA);exec(d.source_contract(),scope)
        candidate=json.loads((d.SOURCE/'candidate-v1/manifest.json').read_bytes());init=json.loads((d.SOURCE/'candidate-v1/initializer-manifest.json').read_bytes())
        scope['verify_sources_contract'](candidate,init)
        for key,value in [('abi_version',6),('solver_implemented',True),('capacity',195)]:
            wrong=copy.deepcopy(candidate);wrong[key]=value
            with self.assertRaises(ValueError):scope['verify_sources_contract'](wrong,init)
    def test_sources_and_bounds(self):
        made=d.outputs();self.assertEqual(set(made),{'control.py','remote.py','lifecycle.py','collector.py','elf_initializers.py'})
        remote=made['remote.py'].decode();self.assertIn('compile_seconds=1200',remote);self.assertIn('--max-parallelism=2',remote)
        self.assertIn("os.getuid()==1000",remote);self.assertIn("memory['stored_compute_images']==35",remote)
        self.assertIn('<=48128',remote);self.assertIn('--fabric-dims=14,7',remote);self.assertIn('ROOT=HERE.parents[4]',made['control.py'].decode())
        self.assertEqual(d.ident(made['elf_initializers.py'])['sha256'],d.INITIALIZER_HELPER_SHA)
        for name,raw in made.items():compile(raw,name,'exec')
    def test_no_missing_predecessor(self):
        with self.assertRaises(ValueError):d.predecessor('')
        self.assertFalse((d.HERE/'preparation.json').exists());self.assertFalse((d.HERE/'control.py').exists())
if __name__=='__main__':unittest.main()
