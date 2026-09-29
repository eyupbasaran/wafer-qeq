import re,unittest
import derive as d
class Tests(unittest.TestCase):
    def test_exact_inventory_and_scope(self):
        meta,src,out,edits=d.collect();self.assertEqual(len(src),39);self.assertEqual(meta['abi_version'],6)
        self.assertEqual(len(edits),13);self.assertNotIn(b'qfp_',out);self.assertNotIn(b'<simprint>',out)
    def test_clock_export_and_science_call_lines_unchanged(self):
        _,src,out,_=d.collect();raw=src['kernel.csl']
        for token in (rb'pilot_clock_at\([^;]+;',rb'timestamp\.[^;]+;',rb'@export_symbol\([^;]+;',rb'pilot_reduce\([^;]+;',rb'pilot_launch_h\([^;]+;',rb'pilot_finish\([^;]+;'):
            self.assertEqual(re.findall(token,raw),re.findall(token,out))
    def test_only_print_statements_removed(self):
        _,src,out,edits=d.collect();block=edits[0]['before'].encode();normal=lambda b:re.sub(rb'\s+',b'',b)
        before=src['kernel.csl'].replace(block,b'');before=d.CALL.sub(b'',before)
        self.assertEqual(normal(before),normal(out))
        self.assertIn(b'pilot_math_lib',out);self.assertIn(b'PILOT_ONLINE_TOL',out)
    def test_wrong_parent_or_partial_change_rejected(self):
        raw=(d.PARENT/'source/kernel.csl').read_bytes()
        for bad in (raw+b' ',raw.replace(b'qfp_root(1, 6);',b'')):
            with self.assertRaises(ValueError):d.transform(bad)
if __name__=='__main__':unittest.main(verbosity=2)
