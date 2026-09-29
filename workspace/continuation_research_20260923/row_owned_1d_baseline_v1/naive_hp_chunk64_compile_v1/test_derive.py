import json,sys,unittest
from unittest import mock
import derive as d
class Tests(unittest.TestCase):
    def test_deferred_no_receipt_or_materialization(self):
        for v in (None,'placeholder'):
            with self.assertRaises(ValueError):d.admit(v,'a'*64)
        self.assertFalse((d.HERE/'control.py').exists());self.assertFalse((d.HERE/'source-bindings.json').exists())
    def test_actual_nested_sources_and_bounds(self):
        with mock.patch('subprocess.Popen',side_effect=AssertionError('No process')),mock.patch('subprocess.run',side_effect=AssertionError('No process')):out=d.outputs('a'*64)
        for n,v in out.items():compile(v,n,'exec')
        r=out['remote.py'].decode()
        for text in ('compile_seconds=1200','--max-parallelism=2',"memory['stored_compute_images']==1000","memory['max_low_memory_end']<=48128",'data.inspect_build','bytes=26696',"candidate['product_chunk_words']==64"):
            self.assertIn(text,r)
        self.assertIn('naive_hp_chunk64_source_v1',out['control.py'].decode());self.assertIn(d.PRIOR_JOB,out['control.py'].decode())
    def test_contract_against_prospective_freezer(self):
        prior=sys.modules.pop('derive',None);sys.path.insert(0,str(d.CANDIDATE))
        try:
            p=d.load(d.FREEZER,'test_prospective_freezer',d.FREEZER_SHA);_,_,cm=p.prepared()
        finally:
            sys.path.pop(0);sys.modules.pop('derive',None)
            if prior is not None:sys.modules['derive']=prior
        b=d.parent('a'*64);scope=dict(need=d.need,INITIALIZER_SHA=b.INITIALIZER_SHA)
        exec(b.source_contract(),scope);ini=json.loads((p.d.PARENT/'initializer-manifest.json').read_bytes())
        scope['verify_sources_contract'](cm,ini)
        for key,value in [('product_chunk_words',32),('native_arithmetic_equivalence_proven',True),('changed_source_files',['kernel.csl','layout.csl'])]:
            bad=dict(cm);bad[key]=value
            with self.assertRaises(ValueError):scope['verify_sources_contract'](bad,ini)
if __name__=='__main__':unittest.main(verbosity=2)
