"""Image-sharing-specific control regression plus inherited focused custody tests."""
import ast,json,unittest,types
import derive as d

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.made=d.outputs()
    def test_source_only_successor_exact(self):
        m=json.loads((d.CANDIDATE/'candidate-v2/manifest.json').read_bytes())
        old=json.loads((d.CANDIDATE/'candidate-v1/manifest.json').read_bytes())
        self.assertEqual(m['sources'],old['sources']);self.assertEqual(m['changed_host_files'],['driver.py'])
        scope={'need':d.need};exec(d.base.CONTRACT,scope);scope['verify_sources_contract'](m)
        for n,w in m['sources'].items():self.assertEqual(d.ident((d.CANDIDATE/'candidate-v2/source'/n).read_bytes()),w)
    def test_every_stored_image_reserve_gate_retained(self):
        s=self.made['remote.py'].decode();self.assertIn("1<=memory['stored_compute_images']<=1000",s)
        self.assertIn("memory['max_low_memory_end']<=48128",s)
        self.assertIn("elf.inspect_build(ROOT/'build',PARAMS,fabric_width=47,offset_x=4,offset_y=1)",s)
        self.assertNotIn("stored_compute_images']==1000",s)
        expression="1<=memory['stored_compute_images']<=1000 and memory['max_low_memory_end']<=48128"
        for count,expected in ((1,True),(8,True),(1000,True),(0,False),(1001,False)):
            self.assertEqual(eval(expression,{'memory':dict(stored_compute_images=count,max_low_memory_end=20000)}),expected)
        self.assertFalse(eval(expression,{'memory':dict(stored_compute_images=8,max_low_memory_end=48129)}))
    def test_bounds_status_and_one_compiler(self):
        text=self.made['remote.py'].decode();main=d.base.function(text,'main')
        self.assertEqual(main.count('support.command('),1);self.assertIn("'compile_seconds': 600",text)
        self.assertIn('runtime_sessions_requested=0',text);self.assertIn(d.NAMESPACE,text)
        self.assertNotIn('elf_initializers',main)
    def test_complete_qualification_lookup(self):
        text=self.made['control.py'].decode();q=d.qualification_paths()
        for n in ast.walk(ast.parse(d.base.function(text,'prepare'))):
            if isinstance(n,ast.For) and isinstance(n.iter,ast.Tuple):
                for key in ast.literal_eval(n.iter):self.assertIn(key,q)
        self.assertEqual(q['candidate-manifest'],d.CANDIDATE/'candidate-v2/manifest.json')
        self.assertIn("directory=CANDIDATE/'candidate-v2'",text)
    def test_detached_and_ack_preserved(self):
        text,contract=d.bootstrap_source();self.assertEqual(contract['deadline_epoch'],1790190000)
        self.assertIn('child.wait(timeout=840)',text)
        for name in ('ack_query','acknowledge'):
            before=(d.PARENT.parent/'control.py').read_text();after=self.made['control.py'].decode()
            self.assertEqual(d.base.function(before,name),d.base.function(after,name))
    def test_custody_and_actual_predecessor_required(self):
        source=self.made['control.py'].decode();node=next(n.value for n in ast.parse(source).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CUSTODY_SOURCE' for t in n.targets))
        scope={'need':d.need};exec(ast.literal_eval(node),scope)
        with self.assertRaises(ValueError):scope['validate_custody'](dict(compile_invocations=2,runtime_sessions_requested=0,status=d.STATUS),None)
        with self.assertRaises(ValueError):d.predecessor(None)
        self.assertFalse((d.HERE/'preparation.json').exists())
if __name__=='__main__':unittest.main(verbosity=2)
