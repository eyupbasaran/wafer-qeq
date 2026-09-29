import copy,unittest
import prepare as p
class Tests(unittest.TestCase):
    def test_reviewed_source_and_new_abi(self):
        files=p.source_files();kernel=files['source/kernel.csl'].decode();layout=files['source/layout.csl'].decode()
        self.assertIn('status[16] = 2;',kernel);self.assertIn('param descriptor_capacity: u16;',layout)
        self.assertIn('@mov32(copy_dst_dsr, copy_src_dsr);',kernel)
        self.assertEqual(set(files),{'source/kernel.csl','source/layout.csl','driver.py','contract.py','scalar_contract.py','audit_saved.py'})
        for n,raw in files.items():
            if n.endswith('.py'):compile(raw,n,'exec')
    def test_manifest_exact_three_parameters_and_input_only(self):
        fixture=dict(descriptor_capacity=17,descriptor_archive={'sha256':'a'*64},scalar_fixture_sha256='b'*64,scalar_input_sha256='c'*64)
        m=p.manifest(p.source_files(),fixture,'d'*64,dict(synthetic=True),{})
        self.assertEqual(m['params'],dict(cases=14,capacity=1276,descriptor_capacity=17))
        self.assertEqual(m['exports']['descriptor_words'],[51]);self.assertEqual(m['exports']['descriptor_offsets'],[54])
        self.assertEqual(m['added_PE_payload_bytes'],210);self.assertEqual((m['SDK_calls'],m['H2D_calls'],m['D2H_calls']),(350,798,2352))
        self.assertFalse(m['native_execution']);self.assertFalse(m['compile_qualified']);self.assertFalse(m['full_solver_fit'])
        self.assertEqual(m['export_types']['descriptor_words'],'u16')
        for capacity in (0,6121,True):
            with self.assertRaises(ValueError):p.manifest(p.source_files(),fixture|dict(descriptor_capacity=capacity),'d'*64,{}, {})
    def test_closed_existing_scalar_evidence_no_encoding(self):
        gate=p.scalar_gate();self.assertEqual(gate['complete_cases'],14);self.assertEqual(gate['complete_entries'],350)
        self.assertEqual(gate['final_result_sha256'],p.SCALAR_FINAL_SHA)
if __name__=='__main__':unittest.main()
