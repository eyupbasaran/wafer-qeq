import importlib.util,json,re,random,unittest
import generation as g
spec=importlib.util.spec_from_file_location('preserved_math_shape',g.RESIDENT/'math_review/test_pilot_math_source.py')
math=importlib.util.module_from_spec(spec);spec.loader.exec_module(math)
SOURCE=g.HERE/'candidate-v1/source/kernel.csl'
class ActualMathSourceTests(math.SourceShapeTests):
    @classmethod
    def setUpClass(cls):cls.source=SOURCE.read_text()
class CopyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=(g.PARENT/'candidate-v1/source/kernel.csl').read_bytes();cls.new=SOURCE.read_bytes()
        cls.calls=re.findall(r'pilot_capture_([uf])\(base, (\d+), &([a-z0-9_]+), (\d+)\);',math.block(cls.new.decode(),'fn pilot_h_done('))
    def test_exact_reversal_and_closed_source(self):
        self.assertEqual(g.reverse(self.new),self.old)
        m,files,_=g.plan();self.assertEqual(files,g.parent().source_tree(g.HERE/'candidate-v1/source'))
    def test_twenty_calls_same_sequence(self):
        self.assertEqual(len(self.calls),20)
        self.assertEqual(math.block(self.new.decode(),'fn pilot_h_done('),math.block(self.old.decode(),'fn pilot_h_done('))
    def test_complete_nonoverlapping_two_epoch_spans(self):
        hits=[]
        for epoch in (1,2):
            for kind,offset,name,size in self.calls:
                start=(epoch-1)*105+int(offset);size=int(size)
                self.assertGreater(size,0);self.assertLessEqual(start+size,epoch*105)
                hits.extend(range(start,start+size))
        self.assertEqual(hits,list(range(210)))
    def test_bit_word_transfer_model(self):
        patterns=[0,0x80000000,0x7f800000,0xff800000,0x7fc00001,0x7f800001,0xdeadbeef,1,0xffffffff]
        rng=random.Random(105);patterns.extend(rng.getrandbits(32) for _ in range(200))
        for epoch in (1,2):
            old=[None]*210;new=[None]*210
            for kind,offset,name,size in self.calls:
                start=(epoch-1)*105+int(offset);n=int(size);a=patterns[int(offset):int(offset)+n]
                for j in range(n):old[start+j]=a[j]
                new[start:start+n]=a
            self.assertEqual(old,new)
    def test_only_two_helpers_use_synchronous_memory_move(self):
        self.assertEqual(g.AFTER.count(b'@mov32(pilot_dst, pilot_src1);'),2)
        self.assertEqual(g.AFTER.count(b'.extent = size'),4)
        self.assertEqual(g.AFTER.count(b'.offset = @as(i16, base + offset)'),2)
        for forbidden in (b'.async',b'@get_dsr',b'fab',b'@fadds',b'@fmuls',b'@activate',b'@bitcast'):
            self.assertNotIn(forbidden,g.AFTER)
        for marker in (b'@get_dsr(dsr_dest, 2)',b'@get_dsr(dsr_src1, 3)'):
            self.assertEqual(self.new.count(marker),self.old.count(marker))
    def test_post_capture_checks_and_source_native_unchanged(self):
        oldtail=self.old.split(b'fn pilot_h_done()',1)[1];newtail=self.new.split(b'fn pilot_h_done()',1)[1]
        self.assertEqual(oldtail,newtail)
        self.assertEqual((g.HERE/'candidate-v1/source/hypersparse_spmv/pe.csl').read_bytes(),(g.PARENT/'candidate-v1/source/hypersparse_spmv/pe.csl').read_bytes())
    def test_new_fragment_embedded_once(self):
        frag=(g.HERE/'candidate-v1/pilot_math.csl').read_bytes();self.assertEqual(self.new.count(frag.rstrip()),1)
        self.assertEqual(g.reverse(frag,g.PARENT_FRAGMENT_SHA),(g.PARENT/'candidate-v1/pilot_math.csl').read_bytes())
    def test_unreviewed_source_rejected(self):
        with self.assertRaises(ValueError):g.reverse(self.new+b'\n')
        with self.assertRaises(ValueError):g.transform(self.old.replace(b'pilot_dot',b'wrong_dot'),g.PARENT_KERNEL_SHA)
    def test_no_old_version_overwrite(self):
        with self.assertRaises(ValueError):g.generate(g.HERE/'candidate-v1')
def load_tests(loader,tests,pattern):
    tests.addTests(loader.loadTestsFromTestCase(math.ConsensusModelTests));return tests
if __name__=='__main__':unittest.main(verbosity=2)
