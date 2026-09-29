import json,re,unittest
import prepare as p
class Source(unittest.TestCase):
    def test_exact_token_reversal_and_unchanged_kernel(self):
        m,ss,d=p.derive();self.assertEqual(len(ss),16)
        for name,new in ss.items():
            old=(p.PARENT/'source'/name).read_bytes()
            self.assertEqual(new.replace(b'const ',b'pub const ') if name.startswith('metadata/') else new,old)
        self.assertEqual(sum(v.count(b'const ') for n,v in ss.items() if n.startswith('metadata/')),72)
    def test_accepted_module_declaration_syntax(self):
        path=p.HERE.parent/'exact_gather_operator_v1/candidate-v1/source/matrix/pe_0000.csl'
        self.assertIn(b'const csr_values =',path.read_bytes());self.assertNotIn(b'pub const',path.read_bytes())
        _,ss,_=p.derive()
        for n,b in ss.items():
            if n.startswith('metadata/'):
                self.assertEqual(len(re.findall(rb'^const \w+: \[\d+\]u(?:16|32) = \[\d+\]u(?:16|32)\{[0-9, ]+\};$',b,re.M)),6)
    def test_actual_metadata_initializer_contract_unchanged(self):
        m,ss,_=p.derive();init=json.loads((p.PARENT/'initializer-manifest.json').read_bytes())
        self.assertEqual(len(init['entries']),72);self.assertEqual(init['expected_total_bytes'],624)
        self.assertEqual(p.ident((p.PARENT/'metadata.npz').read_bytes()),m['metadata_archive'])
if __name__=='__main__':unittest.main()
